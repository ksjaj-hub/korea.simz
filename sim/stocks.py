"""주식·금융자산 (v16). Policy.stocks가 "off"면 v15처럼 움직인다(가계 현금에 주식이 섞여 있고, 주가가 없다).
"2026"이면:
1. 가계 주식: 시작할 때 현금(보증금을 뺀 금융자산) 중 일부를 주식·펀드로 떼어 w.stock(처음 값 기준 양)에 둔다.
   전체 몫 SHARE는 자금순환 2026년 1분기 가계 금융자산 중 '주식·투자펀드 / (전체 − 보험·연금)'. 집마다 갖고 있을 확률은
   금융자산 순위가 높을수록 크고(HOLD), 가진 집은 현금의 같은 몫을 주식으로 둔다 (D). 지금 값 = w.stock × w.kospi.
2. 주가(w.kospi, 처음 1 = 2026년 12월 5,000 언저리): 목표 = 상황(급등·급락, w.k_mood) × 기업 이익 수준(corp.py, 12달 평균)^EPS
   × (1 − RATE% × 기준금리 변화) × 거래세 자본화. 실제 주가는 목표를 한 달에 FOLLOW만큼 따라간다 (D).
3. 자산효과: 주가가 처음보다 올라 생긴 평가이익(잃으면 손실)의 MPC(1년)만큼 더(덜) 쓴다. 평가이익은 한 달에 SEEN만큼 알아챈다 (D).
4. 주식 팔기: 쓸 돈·원리금·보증금·보유세가 모자라면 빚을 내기 전에 주식부터 판다. 집 살 돈(housing.py, estate.py 갭투자)에도
   주식 값이 들어간다(한은: 무주택 가구는 주식 이익의 약 70%를 부동산으로). 판 주식은 모형 밖(외국인·기관)이 사 간다.
   그래서 판 돈(w.stock_flow)만큼 가계 현금이 밖에서 들어온다 (check.py가 센다). 새로 주식을 사는 일은 없다 (D).
5. 증권거래세(농어촌특별세 0.15% 포함, 코스피·코스닥 모두 0.20%로 본다): 1년 거래대금 = TRADE0 × 주가^TURN × 거래비용 반응.
   세율을 바꾸면(Policy.stx, %p) 거래가 (전체 거래비용 비율)^-ELAST만큼 바뀐다. 세수는 거래한 그달에 걷힌다(실제로는 다음 달 신고, 단순화).
   주가가 움직여 달라진 몫은 나라 살림에만(w.stx_extra), 세율을 바꿔 달라진 몫(w.stx_gap)은 budget=spend면 정부 소비로 돌린다 (corp.py와 같은 방식).
6. 모든 금액은 2026년 전망 경로(주가 그대로)와의 차이다. 기준 세계에서도 기업 이익과 금리가 흔들리면 주가가 조금 움직인다.

출처
- 가계·비영리 금융자산 6,417.1조, 예금 42.3%, 주식·투자펀드 28.8%, 보험·연금 25.3% (한국은행 자금순환 2026년 1분기 잠정, 머니투데이 2026-07-07) A
  → 주식·펀드 / (전체 − 보험·연금) = 1,848 / 4,793 = 38.6%. 가계금융복지조사(2026-03 말) 금융자산 1억 4,890만, 저축액 1억 1,044만, 보증금 3,845만 A
- 주식 자산효과: 주가 평가이익 1만원에 소비 약 130원(1.3%), 미국 3.2%, 독일 3.8%, 일본 2.2%. 무주택 가구는 주식 이익의 약 70%를 부동산으로.
  주식 자산 / 처분가능소득 77%(미국 256%) (한국은행 「우리나라 주식 자산효과에 대한 평가」 2026-05-07, 2012~2024 자료) A/B
- 코스피 2024년 말 약 2,400, 2025년 말 4,214.17(+75.6%, 시가총액 3,478조, 일평균 거래대금 16.9조로 2024년의 1.57배), 2026-06-22 9,114.55 최고,
  2026-03-31 5,000 언저리, 2026-11-25 4,697.51, 2026-12-01 5,284.58 (뉴시스 2025-12-30, MTN 2026-11-23·25, 머니투데이 2026-12-01) A
- 코스피 일평균 거래대금 2026년 2월 32.2조, 5월(22일까지) 48.0조(지수 7,848) (2026-05-25 보도) A
- 증권거래세 2026년부터 코스피 0.05%(+농특세 0.15%), 코스닥 0.20% (세정일보, 2025 세법개정) A. 2026년 1~5월 증권거래세 약 5.4조, 농특세 약 7.7조 (SBS Biz 2026-07-02) A
- 거래비용에 대한 거래량 탄력성: 여러 나라 연구에서 대략 −0.5~−1.5 (Matheson 2011 IMF WP/11/54 정리) B
- 기준금리 예상 밖 0.25%p 인하에 미국 주가 약 +1% (Bernanke·Kuttner 2005) B → 1%p에 4%
"""
import numpy as np
from base import dice, pick

SHARE = 0.386            # 가계 현금 중 주식·펀드 몫 (자금순환 A, 모형 현금에 옮긴 것 C)
HOLD = (0.15, 0.6)       # 주식을 가질 확률 = 0.15 + 0.6 × 금융자산 순위(0~1). 평균 45% (B). 19~34세 가구주 순자산 아래 20%는 18%, 위 20%는 66%가 가짐(2026 한국의 사회동향, v64에 확인. 모형 21%, 69%)
EPS, EPS_V45 = 0.45, 1.0 # 기업 이익 1% 변화에 주가 0.45% (v48, B−, 폭 0.3~0.7). 연말 코스피는 다음 해 영업이익 1%에 0.44%(±0.09) 움직였다(2017~2024년 8년, 이번에 잼. 고를 때 안 본 2009~2016년은 0.32 ±0.37). v45까지 1.0 (D)
RATE = 4.0               # 기준금리 1%p에 주가 −4% (B, 미국)
FOLLOW = 1 / 3           # 주가가 목표를 따라가는 몫 (달마다, D)
MPC = 0.013              # 평가이익 중 1년에 쓰는 몫 (한국은행 2026, A/B)
SEEN = 1 / 3             # 평가이익을 알아채는 속도 (달마다, D)
TAX0 = 0.0020            # 2026년 증권거래세 + 농특세 (코스피 0.05 + 0.15%, 코스닥 0.20%) A
COST = 0.0010            # 세금 말고 거래비용(수수료·호가 차이) (D)
ELAST = 1.0              # 거래비용 1%에 거래대금 −1% (B, 범위 0.5~1.5)
TURN = 1.3               # 주가 1% 오르면 거래대금 1.3% 늘어난다 (2025년 지수 평균 +23%에 거래대금 +57%, 2026년 2월→5월 지수 +45%에 +49%의 가운데, C)
TRADE0 = 36.0 * 250      # 1년 거래대금 (조). 코스피 5,000 언저리였던 2026년 1~2월 코스피 일평균 약 30조 + 코스닥 어림 6조, 250일 (C/D)
DISC = 0.07              # 주식 할인율 (거래세 자본화, D)
SCENARIOS = dict(boom=1.3, crash=0.7)   # 상황: 주가 급등 +30%, 급락 −30% (2026년 한 해에 4,214 → 9,115 → 4,698, D)


def on(w):
    return w.policy.stocks != "off"


def setup(w):
    """build() 끝에서, 복지·세금·소비 습관을 정한 다음 부른다 (그래서 시작 상태는 v15와 같다)."""
    w.kospi, w.k_mood, w.k_profit = 1.0, 1.0, 1.0
    w.k_rate0 = w.rate       # 주가의 기준 금리 = 시작할 때 금리. 실제 변수(백테스트)가 처음 금리를 과거 값으로 바꿔도 그 해 안의 변화만 본다
    w.stock = np.zeros(w.n)
    w.stock_flow = 0.0
    w.gain_seen = np.zeros(w.n)
    w.stx_extra = w.stx_gap = 0.0
    if not on(w):
        return
    rank = np.argsort(np.argsort(w.fin, kind="stable"), kind="stable") / w.n
    hold = dice(7, 0, 160, w.ids) < HOLD[0] + HOLD[1] * rank
    s = SHARE * w.cash.sum() / w.cash[hold].sum()
    w.stock = np.where(hold, s * w.cash, 0.0)
    w.cash = w.cash - w.stock
    w.stock_hold = float(hold.mean())
    w.stock_part = s


def value(w):
    return w.stock * w.kospi


def turn(tau):
    """세율 tau일 때 거래대금 배수 (2026년 세율이면 1)."""
    return ((tau + COST) / (TAX0 + COST)) ** -ELAST


def tau(w):
    return TAX0 + w.policy.stx / 100


def target(w):
    import corp, money
    lv = corp.level(w) if corp.on(w) else 1.0
    w.k_profit += (lv - w.k_profit) / 12                          # 기업 이익은 12달 평균으로 본다
    d = w.rate - w.k_rate0
    cap = 1 - (tau(w) - TAX0) * TRADE0 / 4500 * turn(tau(w)) / DISC   # 거래세가 오르면 앞으로 낼 세금만큼 주가가 낮아진다 (회전율 = 거래대금 / 시가총액 4,500조)
    import margin
    return w.k_mood * max(w.k_profit, 0.05) ** pick(w, EPS, EPS_V45) * (1 - RATE / 100 * d) * cap * margin.push(w)   # 빚투 사고팔기의 가격 압력 (v26)


def step(w):
    """달 첫머리에(소문 다음): 주가를 정하고 증권거래세를 걷는다."""
    w.stock_flow = 0.0
    w.stx_extra = w.stx_gap = 0.0
    if not on(w):
        return
    w.kospi += FOLLOW * (target(w) - w.kospi)
    import margin
    margin.step(w)                                                # 반대매매·신용 규모 (v26)
    t = tau(w)
    trade = TRADE0 / 12 * w.kospi ** TURN                         # 이번 달 거래대금 (조, 세율 2026년일 때)
    w.stx_extra = (t * trade * turn(t) - TAX0 * TRADE0 / 12) * 1e4 / w.scale   # 전망 경로 대비 세수 차이 (모형 금액)
    w.stx_gap = (t * turn(t) - TAX0) * trade * 1e4 / w.scale                    # 그중 세율을 바꿔 생긴 몫
    w.gain_seen += SEEN * (w.stock * (w.kospi - 1) - w.gain_seen)


def wealth(w):
    """평가이익(손실) 때문에 이번 달 더(덜) 쓰는 돈 (집마다)."""
    if not on(w):
        return 0.0
    return MPC / 12 * w.gain_seen


def cover(w, who=None, need=0.0):
    """현금이 need보다 적은 집은 모자란 만큼 주식을 판다(있는 만큼만). 판 돈은 밖에서 들어온다."""
    if not on(w):
        return
    who = np.arange(w.n) if who is None else np.unique(np.atleast_1d(who)) if np.ndim(need) == 0 else np.atleast_1d(who)
    short = np.maximum(0, need - w.cash[who])
    if not short.any():
        return
    v = w.stock[who] * w.kospi
    sold = np.minimum(short, v)
    w.cash[who] += sold
    w.stock[who] = np.where(v > 0, w.stock[who] * (1 - sold / np.where(v > 0, v, 1)), 0.0)
    w.stock_flow += float(sold.sum())
