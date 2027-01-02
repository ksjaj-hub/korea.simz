"""배당과 배당소득세 (v24). Policy.dividend가 "off"면 v23처럼 움직인다(배당소득세 법 손잡이가 없다).
"2026"이면:
1. 배당: 가계 주식(stocks.py)이 해마다 시가배당률 YIELD만큼 배당을 낸다(4월에 한 번, 12월 결산 기업이 대부분). 배당 자체는
   조사 소득(재산소득)에 이미 들어 있다고 보고 새로 주지 않는다. 법을 바꿔 달라진 세금만 가계가 더(덜) 낸다(보유세·거래세와 같은 방식).
2. 누가 받나: 배당은 주식 값에 비례하지 않고 훨씬 몰려 있다(상장주식 배당의 상위 1%가 58.0%, 2023년 귀속). 그래서 배당만 셀 때
   주식 값^GAMMA에 비례해 나눈다(GAMMA는 상위 1% 몫 58%에 맞춘 값, C). 집 하나에 사람 한 명이 받는다고 본다(D).
3. 세금(지방소득세 10% 포함):
   - 예전 법("old", 2025년까지): 15.4% 떼고, 이자·배당이 1년 2,000만원을 넘으면 넘는 몫을 다른 소득과 합쳐 누진세율(6~45%)로.
     다른 소득의 과세표준은 시장소득의 절반으로 어림(D). 넘는 몫은 그로스업 10%를 더해 세율을 매기고 그만큼 배당세액공제로 뺀다(A).
   - 2026년 법("2026"): 고배당기업(배당성향 40% 이상, 또는 25% 이상이면서 배당 10% 넘게 늘림) 배당은 따로 14%(2,000만 이하)·
     20%(3억 이하)·25%(50억 이하)·30%(그 위). 그 밖 배당은 예전 법. 분리과세 받는 몫 ELIG는 정부 세수 추계에 맞춘 값(C). 2028년까지 한시.
   - "all": 모든 배당에 2026년 분리과세 세율.
4. 법을 바꿔 덜 낸 세금 중 MPC_DIV를 다음 12달에 걸쳐 더 쓴다(스웨덴 금융자산 위 5% 가구의 0.39, B, v64. v60까지 0.2). 나라 살림은 그만큼 준다
   (정책 몫이라 budget=spend면 정부 소비로).
없는 것: 세율이 바뀔 때 기업이 배당을 늘리는 반응(2025년 코스피 배당 +15.5%·배당성향 34.7 → 39.8%에는 법을 앞둔 몫이 섞임), 주가 반응,
외국인·기관 몫, 금융소득 중 이자.

출처
- 배당소득 분리과세: 조세특례제한법 개정 국회 통과 2025-12-02, 14%·20%·25%·30%(50억 초과), 2026-01-01 이후 지급 배당부터 2028년까지,
  고배당기업 요건 배당성향 40% 이상 또는 25% 이상 + 배당 10% 증가 (뉴시스 2025-12-02, KB 2026) A
- 세수 감소: 정부안(최고 35%) 연 2,300억(국회예산정책처), 최고 25%면 2,000억 이하·배당 확대 감안 1,700~1,900억(부총리 2025-11-10) B
- 코스피 12월 결산 현금배당 35.1조(+15.5%), 배당성향 39.83%(2024년 34.74%), 시가배당률 보통주 2.63%; 코스닥 3.1조 (2026-04-20) A
- 배당소득 상위 1% 몫: 전체주식 67.5%, 상장주식 58.0% (2023년 귀속, 뉴스토마토) A. 상위 1% 20.4조 → 전체 약 30.2조
"""
import numpy as np
from base import pick

YIELD = 0.0263           # 시가배당률 (코스피 보통주 2025년, A)
ELIG = 0.055             # 분리과세 받는 배당 몫 (C: 2026년 법의 1년 세수 감소가 정부 추계 약 0.2조가 되게 맞춤. 고배당기업 배당 몫보다 훨씬 작다. 정부 추계 가정이 공개되지 않아 왜 작은지는 모름)
GAMMA = 1.0              # 배당을 나눌 때 주식 값의 거듭제곱 (C, setup에서 상위 1% 58%에 맞춘다)
GROSS = 1.10             # 배당 가산(그로스업) 비율 (소득세법 17조, 2026년 10%, A)
TOP1 = 0.58              # 상장주식 배당의 상위 1% 몫 (A)
MPC_DIV, MPC_DIV_V60 = 0.39, 0.2   # 세금이 줄어 더 받은 배당 중 1년에 쓰는 몫 (v64, B, 폭 0.18~0.6). 스웨덴 모든 가구 자료에서 배당 1에 금융자산 위 5%는 0.39(0.03), 그 아래는 0.51~0.60을 썼다(Di Maggio 외 2020). v60까지 0.2 (D)
PAY_MONTH = 4            # 배당 받는 달
LAWS = ("2026", "old", "all")
SEP = ((2000, .14), (30000, .20), (500000, .25), (np.inf, .30))   # 분리과세 (만원, 지방세 전)


def on(w):
    import stocks
    return w.policy.dividend != "off" and stocks.on(w)


def bands(x, table):
    out, low = np.zeros_like(x, dtype=float), 0.0
    for top, r in table:
        out += r * np.clip(x - low, 0, top - low)
        low = top
    return out


def fit_gamma(v):
    """주식 값 v의 GAMMA제곱으로 나눌 때 상위 1% 몫이 TOP1이 되는 GAMMA."""
    v = v[v > 0]
    lo, hi = 1.0, 6.0
    for _ in range(40):
        g = (lo + hi) / 2
        x = np.sort(v ** g)[::-1]
        share = x[:max(1, round(0.01 * len(x)))].sum() / x.sum()
        lo, hi = (lo, g) if share > TOP1 else (g, hi)
    return (lo + hi) / 2


def setup(w):
    """stocks.setup 다음에 부른다. 집마다 1년 배당 몫(처음 주가 기준)."""
    w.div_extra = w.div_gap = w.div_flow = 0.0
    w.div_spend = np.zeros(w.n)                   # 이번 달부터 12달 동안 더 쓸 돈 (달마다)
    w.div_left = 0
    w.div_tax = 0.0                               # 마지막으로 걷은 배당소득세 (조원, 확인용)
    if not on(w):
        return
    v = w.stock
    w.div_g = fit_gamma(v) if v.any() else 1.0
    x = np.where(v > 0, np.maximum(v, 0) ** w.div_g, 0.0)
    w.div_w = x / x.sum() * v.sum() if x.sum() > 0 else x      # 배당을 나눌 몫 (주식 값 합은 그대로)


def tax(w, d, law):
    """1년 배당 d(만원, 집마다)에 대한 배당소득세 + 지방세 (만원)."""
    import tax as T
    other = np.maximum(w.pay, 0) * 0.5                          # 다른 소득의 과세표준 (D)

    def old(x):                                                 # 예전 법: 15.4%, 2,000만 넘으면 종합과세 (분리과세한 배당은 2,000만에 안 셈)
        over = np.maximum(x - 2000, 0)
        comp = T.income_tax(other + GROSS * over) - T.income_tax(other) - (GROSS - 1) * over   # 그로스업 10%를 더하고 배당세액공제로 뺀다
        return (0.14 * (x - over) + np.maximum(comp, 0.14 * over)) * 1.1
    if law == "old":
        return old(d)
    sep = d if law == "all" else ELIG * d
    return bands(sep, SEP) * 1.1 + (old(d - sep) if law != "all" else 0.0)


def step(w):
    """housing.step·estate.step 다음, 가계 바로 앞: 4월에 배당소득세 차이를 내고, 그 뒤 12달 동안 더(덜) 쓴다."""
    w.div_extra = w.div_gap = w.div_flow = 0.0
    if not on(w):
        return
    if w.div_left > 0:
        w.div_left -= 1
    else:
        w.div_spend[:] = 0.0
    if w.month % 12 != PAY_MONTH:
        return
    import stocks
    d = YIELD * w.div_w * w.kospi                                 # 1년 배당 (만원)
    t26 = tax(w, d, "2026")
    w.div_tax = float(t26.sum()) * w.scale * 1e-4
    if w.policy.div_law == "2026":
        return
    t = tax(w, d, w.policy.div_law)
    more = t - t26                                                # 2026년 법보다 더 내는 세금
    stocks.cover(w, None, more)
    short = np.maximum(0, more - np.maximum(w.cash, 0))
    w.debt += short
    w.bank_flow += float(short.sum())
    w.cash += short - more
    w.div_flow = float(more.sum())
    w.div_extra = w.div_gap = float(more.sum())
    w.div_spend = -pick(w, MPC_DIV, MPC_DIV_V60, 64) * more / 12
    w.div_left = 11


def spend(w):
    """가계가 이번 달 더(덜) 쓰는 돈."""
    if not on(w):
        return 0.0
    return w.div_spend
