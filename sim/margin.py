"""빚투(신용거래융자)와 반대매매 (v26). Policy.margin이 "off"면 v25처럼 움직인다.
"2026"이면:
1. 증권사에서 돈을 빌려 산 주식(신용융자)을 가계 주식(stocks.py) 위에 따로 얹는다. 빚 w.mloan(만원)과 그 빚으로 산 주식을 포함해
   담보로 잡힌 주식 w.mstock(처음 값 기준 양)을 집마다 둔다. 시작할 때 잔고는 2026년 12월 수준(24.6조, A). 주식을 가진 집 중
   N_ACC만큼이 빚투를 한다(D). 담보비율 = 주식 값 / 빚은 집마다 다르고(로그정규, 가운데 R_MID·퍼짐 R_SIG, 1.5 아래는 없음),
   2026년 7월 폭락(코스피 고점에서 −43.9%)에 잔고가 38.6조 → 28.9조(−25%)로 준 것에 맞췄다(C).
2. 반대매매: 주가가 내려 담보비율이 담보유지비율(Policy.mfloor, 2026년 대부분 증권사 140%) 아래로 내려가면, 그 비율로 돌아갈 만큼
   주식을 팔아 빚을 갚는다(반대매매와 그 직전 스스로 판 몫을 합친 것). 주식 값이 빚보다 작아지면 다 팔고 남은 빚은 가계 빚(w.debt)으로.
3. 판 주식은 모형 밖(외국인·기관)이 산다. 시장이 받아 주는 힘이 약해서(비탄력 시장, Gabaix·Koijen 2021: 주식에 들어오고 나가는 돈
   1%에 주가 약 5%) 판 금액 / 시가총액 × IMPACT만큼 주가가 바로 내리고, 그 몫은 달마다 DECAY만큼만 남는다(D). 그래서 폭락 때
   반대매매가 주가를 더 끌어내리고, 그게 또 반대매매를 부른다.
4. 신용융자 규모(Policy.mcap, 2026년 잔고의 배수): 1보다 작으면 여섯 달에 걸쳐 주식을 팔아 빚을 갚고(규제로 줄이기),
   크면 담보비율은 그대로 두고 자리를 키운다(빚과 보증금을 같이 늘려 산다. 2026년 6월 최고 38.6조는 1.57배). 보증금은 모형 밖 돈으로
   본다(D). 사고판 돈도 같은 방식으로 주가를 움직인다.
5. 빚과 그 빚으로 산 주식은 가계 소득·현금 흐름에 넣지 않는다(이자 연 약 2조는 조사 소비에 이미 있다고 본다, D). 그래서 반대매매가
   없는 기준 세계는 v25와 끝자리까지 같다. 빚투 계좌의 평가손익은 자산효과에 넣지 않는다(약점). 주가가 움직인 효과는 모든 주식에 간다.

출처
- 신용거래융자 잔고: 2026-06-24 38조 6,328억(사상 최대), 2026-07-31 28조 9,350억, 2026-09-30 33조 3,901억, 2026-10-31 29조 886억,
  2026-11-25 25조 4,122억, 2026-12-07 24조 6,115억 (금융투자협회; SBS Biz, 뉴시스 2026-08-04, CEO스코어데일리, 서울경제TV 2026-12-08) A
- 2026년 7월 코스피 장중 9,384.59(7-19) → 5,262.77(7-29), −43.9%, 7월 반대매매 약 1조 (뉴시스 2026-08-04) A
- 신용융자 보증금률 45 → 50% (KB·한국투자·키움·대신 2026-11~12월) A. 담보유지비율 140%(업계 관행) B
- 비탄력 시장: 주식시장에 1% 돈이 더 들어오면 주가 약 5% (Gabaix·Koijen 2021, NBER WP 28967, 미국) B
"""
import numpy as np
from base import dice

BALANCE = 24.6           # 시작 잔고 (조, 2026-12-07, A)
N_ACC = 50.0             # 빚투 하는 집 (만 가구, D)
R_MID, R_SIG = 2.8, 0.4  # 담보비율 가운데와 퍼짐 (C, 2026년 7월 −43.9%에 잔고 −25%)
R_MIN = 1.5              # 가장 낮은 담보비율 (D)
IMPACT = 5.0             # 판 금액 / 시가총액 1%에 주가 −5% (B, 미국)
DECAY = 0.95             # 가격 압력이 다음 달에 남는 몫 (D)
MCAP = 4500.0            # 시가총액 (조, 주가 1일 때, stocks.target과 같은 값)
PHASE = 1 / 6            # 신용융자 규모를 바꿀 때 한 달에 따라가는 몫 (D)


def on(w):
    import stocks
    return w.policy.margin != "off" and stocks.on(w)


def setup(w):
    """stocks.setup 다음에 부른다."""
    w.mloan = np.zeros(w.n)
    w.mstock = np.zeros(w.n)
    w.k_push = 0.0                  # 빚투 사고팔기로 주가가 밀린 몫 (로그)
    w.mcall = w.mflow = 0.0         # 이번 달 반대매매로 판 금액, 규모를 바꾸려고 사고판 금액 (조)
    w.margin_wipe = 0.0             # 담보보다 빚이 커서 가계 빚으로 넘어간 돈 (조, 누적)
    w.m_k = 1.0
    if not on(w):
        return
    hold = np.flatnonzero(w.stock > 0)
    if not len(hold):
        return
    p = min(1.0, N_ACC / (len(hold) * w.scale))
    who = hold[dice(w.seed, 0, 430, w.ids[hold]) < p]
    z = np.sqrt(2) * _erfinv(2 * dice(w.seed, 0, 431, w.ids[who]) - 1)
    ratio = np.maximum(R_MID * np.exp(R_SIG * z), R_MIN)
    loan = BALANCE * 1e4 / w.scale / max(len(who), 1)
    w.mloan[who] = loan
    w.mstock[who] = ratio * loan     # 주가 1일 때 값 = 양
    w.mloan0 = w.mloan.copy()


def _erfinv(y):
    """표준정규 분위수용 (numpy만으로, 끝자리까지 브라우저와 같게)."""
    y = np.clip(y, -0.999999, 0.999999)
    a = 0.147
    ln = np.log(1 - y * y)
    t = 2 / (np.pi * a) + ln / 2
    return np.sign(y) * np.sqrt(np.sqrt(t * t - ln / a) - t)


def balance(w):
    """신용융자 잔고 (조)."""
    return float(w.mloan.sum()) * w.scale * 1e-4 if on(w) else 0.0


def push(w):
    """주가 목표에 곱할 몫 (stocks.target이 쓴다)."""
    if not on(w) or w.k_push == 0.0:
        return 1.0
    return float(np.exp(w.k_push))


def step(w):
    """stocks.step 안에서 주가를 정한 바로 다음: 규모 바꾸기, 반대매매, 주가 압력."""
    w.mcall = w.mflow = 0.0
    if not on(w):
        return
    if w.k_push != 0.0:
        w.k_push *= DECAY
    k = w.m_k = w.kospi                                           # 반대매매를 정한 주가 (검사용)
    sold = 0.0                                                    # 이번 달 판 금액 (만원, 사면 −)
    p = w.policy
    if p.mcap != 1.0:                                             # 규제로 줄이거나 늘리기
        goal = p.mcap * w.mloan0
        has = w.mloan0 > 0
        d = np.where(has, PHASE * (goal - w.mloan), 0.0)         # +면 빚을 더 내 산다, −면 팔아 갚는다
        d = np.maximum(d, -w.mloan)
        ratio = np.divide(w.mstock * k, w.mloan, out=np.zeros(w.n), where=w.mloan > 0)
        buy = np.where(d > 0, d * ratio, d)                      # 늘릴 때는 담보비율 그대로 자리를 키우고(보증금도 같이), 줄일 때는 판 돈으로 갚는다
        w.mloan += d
        w.mstock += buy / k
        w.mflow = -float(buy.sum()) * w.scale * 1e-4
        sold -= float(buy.sum())
    v = w.mstock * k
    low = (w.mloan > 0) & (v < p.mfloor * w.mloan)
    if low.any():
        x = np.where(low, (p.mfloor * w.mloan - v) / (p.mfloor - 1), 0.0)   # 담보유지비율로 돌아갈 만큼 판다
        x = np.minimum(x, v)
        w.mloan -= x
        w.mstock -= x / k
        bad = low & (w.mloan > 0) & (w.mstock * k <= 1e-9)
        if bad.any():                                             # 주식을 다 팔아도 빚이 남으면 가계 빚으로 (깡통)
            w.debt[bad] += w.mloan[bad]
            w.margin_wipe += float(w.mloan[bad].sum()) * w.scale * 1e-4
            w.mloan[bad] = 0.0
        w.mstock = np.maximum(w.mstock, 0.0)
        w.mcall = float(x.sum()) * w.scale * 1e-4
        sold += float(x.sum())
    if sold != 0.0:
        hit = -IMPACT * sold * w.scale * 1e-4 / (MCAP * k)       # 판 돈 / 시가총액
        w.k_push += hit
        w.kospi = k * float(np.exp(hit))
