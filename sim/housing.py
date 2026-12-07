"""집: 사고팔면 주인과 세입자가 서로 자리를 바꾼다. 그래서 집의 수는 절대 변하지 않는다."""
import numpy as np
from base import OWN, RENT, SEOUL, dice

PIR = (8.2, 5.8)                # 집값 / 연소득 중앙값 (수도권 8.2, 광역시 5.8을 서울과 그 밖에 빌려 씀. 2025 주거실태조사)
RIR = (0.197, 0.162)            # 월세 / 월소득 (같은 조사)


def setup(w):
    real = np.maximum(w.asset - w.fin, 3000.0)
    w.value = np.zeros(w.n)
    for k in range(2):
        own = (w.tenure == OWN) & (w.region == k)
        w.value[own] = real[own] * PIR[k] / np.median(real[own] / w.income[own])
    share = np.array([0, 0.7, 0.25])[w.tenure]                   # 통계의 금융자산에는 보증금이 들어 있어 떼어낸다 (비율은 가정)
    w.deposit, w.cash = w.fin * share, w.fin * (1 - share)
    w.price, w.price_move, w.rent_level = np.ones(2), np.zeros(2), np.ones(2)
    w.rent_usual = np.where(w.tenure == RENT, w.income / 12 * np.array(RIR)[w.region], 0)
    w.late = np.zeros(w.n, int)                                  # 돈을 못 낸 지 몇 달째
    w.trades = 0
    w.extra = 0.0                                                # 새로 지어 남는 집이 평소보다 얼마나 많나 (집주인 수 대비, 매달)
    w.unit = 1.0                                                 # 시작할 때를 1로 본 소득 수준. 모든 금액은 소득에 견준 값이다


def loan_limit(w, income, debt, worth, k):
    """LTV, 금액 상한, DSR 중 가장 작은 만큼만 빌려준다."""
    i = (w.loan_rate + w.policy.stress[k]) / 1200
    by_income = income / 12 * w.policy.dsr[k] * (1 - (1 + i) ** -360) / i - debt
    cap = np.select([worth <= 150000, worth <= 250000], [60000, 40000], 20000) if k == SEOUL and w.policy.cap else np.inf
    return np.maximum(0, np.minimum(np.minimum(worth * w.policy.ltv[k], cap), by_income))


def step(w):
    r, w.trades, w.forced = w.rule, 0, 0
    w.bank_flow = w.deposit_flow = 0.0
    for k in range(2):
        own = (w.tenure == OWN) & (w.region == k)
        # 사려는 세입자: 기대가 크고, 이자가 싸고, 집값이 싸면 많아진다
        mood = np.exp(2.5 * w.hope - 1.5 * np.maximum(w.worry, 0) - r.rate * (w.loan_rate - 5.51))
        buyer = np.flatnonzero((w.tenure != OWN) & (w.region == k) & ~w.jobless & (dice(w.seed, w.month, 30, w.ids) < r.buy[k] * mood * w.price[k] ** -3))
        broke = own & (w.late >= 3)
        seller = np.flatnonzero(own & (broke | (dice(w.seed, w.month, 31, w.ids) < r.sell * np.exp(-2.5 * w.hope) * w.price[k] ** 2)))
        w.forced += int(broke.sum())
        worth = w.value[seller] * w.price[k]
        # 비싼 집부터 살 돈이 되는 사람과 짝짓는다
        seller, worth = seller[np.argsort(-worth, kind="stable")], np.sort(worth)[::-1]
        power = 0.9 * w.cash[buyer] + w.deposit[buyer]
        free = np.ones(len(buyer), bool)
        typical = np.quantile(w.value[own], 0.3) * w.price[k]    # 보통 첫 집 값을 낼 수 있어야 '살 사람'으로 센다
        able = int((power + loan_limit(w, w.income[buyer], w.debt[buyer], np.full(len(buyer), typical), k) >= typical).sum())
        for s, v in zip(seller, worth):
            loan = loan_limit(w, w.income[buyer], w.debt[buyer], np.full(len(buyer), v), k)
            ok = np.flatnonzero(free & (power + loan >= v))
            if len(ok) == 0:
                continue
            j = ok[np.argmin(power[ok] + loan[ok])]              # 겨우 살 수 있는 사람부터
            free[j] = False
            swap(w, buyer[j], s, v, max(0.0, v - power[j]))
        move = np.clip(r.price * ((able - len(seller)) / own.sum() - w.extra), -0.03, 0.03)
        w.price_move[k] = move
        w.price[k] *= 1 + move
    w.rent_level += 0.05 * (w.price ** 0.5 * (w.loan_rate / 5.51) ** 0.2 - w.rent_level)


def swap(w, b, s, v, loan):
    """b가 s의 집을 v에 산다. s는 b가 살던 셋집으로 간다."""
    repay = min(w.debt[s], v)
    left = v - repay
    new_deposit = min(w.deposit[b], left + w.cash[s])
    w.deposit_flow += w.deposit[b] - new_deposit
    w.bank_flow += loan - repay
    w.cash[b] += w.deposit[b] + loan - v
    w.debt[b] += loan
    w.cash[s] += left - new_deposit
    w.debt[s] -= repay
    w.value[b], w.value[s] = w.value[s], 0.0
    w.deposit[b], w.deposit[s] = 0.0, new_deposit
    w.tenure[b], w.tenure[s] = OWN, w.tenure[b]
    w.rent_usual[s], w.rent_usual[b] = w.rent_usual[b], 0.0
    w.late[s] = 0
    w.trades += 1
