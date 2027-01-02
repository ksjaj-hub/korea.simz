"""회사: 물건이 안 팔리면 사람을 줄이고, 돈이 떨어지면 문을 닫는다."""
import numpy as np
from base import OLD, dice
from government import GOV, HOME
import industry, labor, squeeze

BIG = 5                         # 대기업 수 (가정). 앞의 5개가 대기업
PER_SMALL = 9                   # 중소기업 하나에 평균 9집 (가정). 집 수가 바뀌어도 회사 크기는 같게 둔다
HIRE = 0.5                      # 매출이 평소보다 1% 많으면 늘리는 자리 (%, v55, C, 폭 0~0.75). 1995~2015년 GDP와 취업자, 외환위기 앞뒤 뺌 (hire_check.py)
DEEP = 5.0                      # 생산이 평소보다 이만큼(%) 넘게 적으면 깊은 불황 (v60, D, 폭 3~7). 1995년 뒤 외환위기 말고는 거의 안 닿은 깊이 (depth_check.py)
DEEPER = 1.2                    # 깊은 불황에서 DEEP을 넘은 몫을 (1 + DEEPER)배로 센다 (v60, D, 폭 0~1.75). 외환위기 한 번의 취업자에 맞춤 (depth_check.py)


def setup(w):
    w.works = (w.age < OLD) | (dice(7, 0, 120, w.ids) < 0.4)     # 60세 이상은 40%가 일한다고 가정
    if w.policy.labor != "off":
        w.works = w.earner.copy()                                # 노동(K3): 분위별로 정한 일하는 집 (labor.py)
    staff = np.flatnonzero(w.works)
    small = round(w.n / PER_SMALL)
    n_big = round(0.159 * len(staff))                            # 대기업 비중 15.9% (현대경제연구원)
    noise = -np.log(-np.log(dice(7, 0, 121, staff).clip(1e-12, 1 - 1e-12)))
    lo, hi = 0.0, 10.0                                           # 대기업 소득이 중소기업의 1.7배가 되게 맞춘다
    for _ in range(40):
        mid = (lo + hi) / 2
        rank = np.argsort(-(mid * np.log(w.income[staff]) + noise))
        ratio = w.income[staff[rank[:n_big]]].mean() / w.income[staff[rank[n_big:]]].mean()
        lo, hi = (mid, hi) if ratio < 1.7 else (lo, mid)
    w.wage_ratio = ratio
    w.firm = np.full(w.n, -1)                                    # -1 = 회사에 안 다님
    w.firm[staff[rank[:n_big]]] = (dice(7, 0, 122, staff[rank[:n_big]]) * BIG).astype(int)
    w.firm[staff[rank[n_big:]]] = BIG + (dice(7, 0, 122, staff[rank[n_big:]]) * small).astype(int)
    w.off = np.zeros(w.n, int)                                   # 일을 잃은 지 몇 달째
    f = np.arange(BIG + small)
    w.big = f < BIG
    w.seats = np.bincount(w.firm[w.works], minlength=len(f)).astype(float)
    w.payroll = np.bincount(w.firm[w.works], w.income[w.works] / 12, len(f))
    w.firm_cash = w.payroll * np.where(w.big, 12, 2 + 8 * dice(7, 0, 123, f))   # 몇 달 버틸 돈
    w.closed = np.zeros(len(f), int)
    start_off = w.works & (dice(w.seed, 0, 124, w.ids) < 0.028)  # 실업률 2.8% (2025년)
    w.off[start_off], w.firm[start_off] = 1, -1


def step(w):
    r, f = w.rule, np.arange(len(w.big))
    level = w.demand / w.normal                                  # 회사가 익숙해진 매출과 비교한다
    if w.policy.spend != "off":                                  # 가계 소비 49%, 정부 소비 19%, 그 밖 32% (government.py)
        level = HOME * level + GOV * w.gov_level / w.p + (1 - HOME - GOV) * w.invest   # 정부가 쓰는 돈도 물가로 나눈 만큼 산다. 투자는 실질금리에 반응 (K4)
    w.level = level
    if w.policy.labor != "off" and w.policy.money == "off":
        level = level / w.prices                                 # 인건비를 값에 얹은 만큼 실제로 덜 팔린다 (labor.py)
    if industry.on(w):                                           # K5: 산업마다 가계·정부·투자·수출에서 오는 일감이 다르다 (industry.py)
        lv, level = industry.levels(w)
        w.level = level
        sales = lv[w.sector]
    else:
        sales = np.where(w.big, 0.5 + 0.5 * level, level)        # 대기업은 절반을 해외에 판다고 가정
    luck = 1 + (dice(w.seed, w.month, 20, f) - 0.5) * np.where(w.big, 0.05, 0.3)
    if w.policy.money != "off":                                  # K4: 값은 1년에 걸쳐 올리고, 경기·환율로 움직인 물가(p_gap)만큼 더 받는다. 인건비는 임금 수준(wn)만큼
        cost, bill, ramp = getattr(w, "cost", 1.0), getattr(w, "bill", 1.0), min(w.month, 12) / 12   # bill: 근로시간이 준 만큼 덜 내는 인건비 (v52)
        w.firm_cash += w.payroll * (1.06 * sales * luck * (1 + labor.back(w) * (cost - 1) * ramp) * w.p_gap - bill * w.wn)
    elif w.policy.labor == "off":
        w.firm_cash += w.payroll * (1.06 * sales * luck - 1)     # 평소 이익 6%
    else:                                                        # 인건비가 c배가 되면 오른 몫의 BACK만큼 값을 올려 되찾는다 (labor.py)
        w.firm_cash += w.payroll * (1.06 * sales * luck * (1 + labor.back(w) * (w.cost - 1)) - w.bill)
    w.firm_cash = np.minimum(w.firm_cash, w.payroll * 12)        # 남는 돈은 주인이 가져간다
    bust = (w.firm_cash < 0) & (w.closed == 0) & (w.seats > 0)
    w.closed[bust] = 7
    w.closed[w.closed > 0] -= 1
    reopen = (w.firm_cash < 0) & (w.closed == 0) & (w.seats > 0)
    w.firm_cash[reopen] = 4 * w.payroll[reopen]                  # 6개월 뒤 새 회사가 들어선다

    at = np.maximum(w.firm, 0)
    need = sales - industry.chip_gap(w)[w.sector] if w.policy.hire != "off" and industry.on(w) else sales   # 반도체는 같은 매출에 사람이 적게 든다 (v55)
    short = np.maximum(0, 1 - need)                              # 안 팔린 만큼 사람을 줄인다
    seats = w.seats
    extra = 0.0
    if w.policy.labor != "off":                                  # 인건비가 오른 회사는 필요한 사람 수(target)로 1년에 걸쳐 줄인다
        seats = w.target * w.fw_seat * squeeze.jobs(w)           # 외국인 노동자가 늘면 함께 일할 내국인 자리도 조금 는다 (foreign.py). 회사가 떠안은 비용만큼 덜 쓴다 (v34)
        if w.policy.hire != "off":                               # 더 팔린 만큼 자리를 늘린다 (v55). 자리는 실업자가 일을 찾는 빠르기(아래 find_now)로 채워지고, 매출이 돌아오면 1년에 걸쳐 준다(extra)
            seats = seats * (1 + HIRE * np.maximum(0, need - 1))
        filled = np.bincount(w.firm[w.firm >= 0], minlength=len(f))
        extra = (np.maximum(0, filled - seats) / np.maximum(filled, 1) / 12)[at]
    k = r.okun if w.policy.labor != "off" else 1.0               # 오쿤 계수에 맞춘 반응 크기 (labor_check.py)
    hole = (1 - level) * 100
    if w.policy.labor != "off" and w.policy.depth != "off" and hole > DEEP:   # 깊은 불황이면 DEEP을 넘은 몫만큼 일자리가 더 준다 (v60)
        k *= 1 + DEEPER * (1 - DEEP / hole)
    lose = (w.firm >= 0) & ((w.closed[at] > 0) | (dice(w.seed, w.month, 21, w.ids) < r.quit + 0.25 * k * short[at] + extra))
    look = w.works & (w.firm < 0)
    w.off[look] += 1
    open_ = (w.closed == 0) & (w.seats > 0)
    vacancy = 1.0
    if w.policy.labor != "off":                                  # 빈자리가 줄면 취업도 그만큼 어렵다: 2026년 제도의 빈자리 대비 지금 빈자리
        gap0 = np.maximum(0, w.seats - filled)[open_].sum()
        vacancy = np.maximum(0, seats - filled)[open_].sum() / gap0 if gap0 > 0 else 1.0
    w.find_now = r.find * vacancy * float(np.clip(1 - 4 * k * (1 - level), 0.1, 1.5))   # 실업자가 이번 달 일을 찾는 확률 (가게 전 주인도 같은 확률, v35)
    get = look & (dice(w.seed, w.month, 22, w.ids) < w.find_now)
    room = np.where(open_, np.maximum(0.05, seats - np.bincount(w.firm[w.firm >= 0], minlength=len(f))), 0)
    pick = np.searchsorted(np.cumsum(room) / room.sum(), dice(w.seed, w.month, 23, np.flatnonzero(get)), side="right")
    w.firm[get], w.off[get] = np.minimum(pick, len(f) - 1), 0
    w.firm[lose], w.off[lose] = -1, 1
    w.jobless = w.works & (w.firm < 0)
    w.bust = int(bust.sum())
    w.earn = w.pay / 12 * w.wn * np.where(w.jobless, 0, 1 - 0.3 * np.where(w.firm >= 0, short[at] * ~w.big[at], 0))
    w.earn = w.earn * squeeze.wage_k(w)                          # 떠안은 비용이 큰 업종은 임금이 더 덜 오른다 (v42, 업종별이 아니면 1)
