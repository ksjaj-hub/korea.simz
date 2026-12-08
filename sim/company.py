"""회사: 물건이 안 팔리면 사람을 줄이고, 돈이 떨어지면 문을 닫는다."""
import numpy as np
from base import OLD, dice
from government import GOV, HOME

BIG = 5                         # 대기업 수 (가정). 앞의 5개가 대기업
PER_SMALL = 9                   # 중소기업 하나에 평균 9집 (가정). 집 수가 바뀌어도 회사 크기는 같게 둔다


def setup(w):
    w.works = (w.age < OLD) | (dice(7, 0, 120, w.ids) < 0.4)     # 60세 이상은 40%가 일한다고 가정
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
        level = HOME * level + GOV * w.gov_level + (1 - HOME - GOV)
    sales = np.where(w.big, 0.5 + 0.5 * level, level)            # 대기업은 절반을 해외에 판다고 가정
    luck = 1 + (dice(w.seed, w.month, 20, f) - 0.5) * np.where(w.big, 0.05, 0.3)
    w.firm_cash += w.payroll * (1.06 * sales * luck - 1)         # 평소 이익 6%
    w.firm_cash = np.minimum(w.firm_cash, w.payroll * 12)        # 남는 돈은 주인이 가져간다
    bust = (w.firm_cash < 0) & (w.closed == 0) & (w.seats > 0)
    w.closed[bust] = 7
    w.closed[w.closed > 0] -= 1
    reopen = (w.firm_cash < 0) & (w.closed == 0) & (w.seats > 0)
    w.firm_cash[reopen] = 4 * w.payroll[reopen]                  # 6개월 뒤 새 회사가 들어선다

    at = np.maximum(w.firm, 0)
    short = np.maximum(0, 1 - sales)                             # 안 팔린 만큼 사람을 줄인다
    lose = (w.firm >= 0) & ((w.closed[at] > 0) | (dice(w.seed, w.month, 21, w.ids) < r.quit + 0.25 * short[at]))
    look = w.works & (w.firm < 0)
    w.off[look] += 1
    open_ = (w.closed == 0) & (w.seats > 0)
    get = look & (dice(w.seed, w.month, 22, w.ids) < r.find * np.clip(1 - 4 * (1 - level), 0.1, 1.5))
    room = np.where(open_, np.maximum(0.05, w.seats - np.bincount(w.firm[w.firm >= 0], minlength=len(f))), 0)
    pick = np.searchsorted(np.cumsum(room) / room.sum(), dice(w.seed, w.month, 23, np.flatnonzero(get)), side="right")
    w.firm[get], w.off[get] = np.minimum(pick, len(f) - 1), 0
    w.firm[lose], w.off[lose] = -1, 1
    w.jobless = w.works & (w.firm < 0)
    w.bust = int(bust.sum())
    w.earn = w.pay / 12 * np.where(w.jobless, 0, 1 - 0.3 * np.where(w.firm >= 0, short[at] * ~w.big[at], 0))
