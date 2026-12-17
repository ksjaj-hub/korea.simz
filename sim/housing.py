"""집: 사고팔면 주인과 세입자가 서로 자리를 바꾼다. 그래서 집의 수는 절대 변하지 않는다."""
import numpy as np
import deal, estate, stocks, loans
from base import OWN, RENT, SEOUL, dice

# 2025년도 주거실태조사(국토교통부, 2026-11-17 발표). 서울은 서울 값, 그 외는 광역시 등 값을 빌려 씀
PIR = (11.7, 5.8)               # 집값 / 연소득 중앙값, 자가가구 (v2까지는 서울에도 수도권 8.2를 써서 서울 집이 너무 쌌다)
RIR = (0.234, 0.162)            # 월세 / 월소득, 임차가구
FIRST = 0.33                    # 생애최초로 집을 사는 사람 몫. 2025-10 집합건물 매수자 중 32.8% (등기 통계 보도)


def setup(w):
    real = np.maximum(w.asset - w.fin, 3000.0)
    w.value = np.zeros(w.n)
    for k in range(2):
        own = (w.tenure == OWN) & (w.region == k)
        w.value[own] = real[own] * PIR[k] / np.median(real[own] / w.income[own])
    share = np.array([0, w.rule.jeonse, 0.25])[w.tenure]                   # 통계의 금융자산에는 보증금이 들어 있어 떼어낸다 (비율은 가정)
    if hasattr(w, "survey_deposit"):  # 별도 금리 비교 실험만 사용한다
        w.deposit = w.survey_deposit.copy()
        w.cash = w.fin - w.deposit
    else:
        w.deposit, w.cash = w.fin * share, w.fin * (1 - share)
    w.price, w.price_move, w.rent_level = np.ones(2), np.zeros(2), np.ones(2)
    w.rent_usual = np.where(w.tenure == RENT, w.income / 12 * np.array(RIR)[w.region], 0)
    w.late = np.zeros(w.n, int)                                  # 돈을 못 낸 지 몇 달째
    w.first = (w.tenure != OWN) & (dice(7, 0, 125, w.ids) < FIRST)   # 집을 산 적이 없는 세입자 (생애최초 LTV를 받는다)
    w.trades, w.moved = 0, []
    w.extra = 0.0                                                # 새로 지어 남는 집이 평소보다 얼마나 많나 (집주인 수 대비, 매달)
    w.unit = 1.0                                                 # 시작할 때를 1로 본 소득 수준. 모든 금액은 소득에 견준 값이다


def loan_limit(w, income, debt, worth, k, first):
    """LTV, 금액 상한, DSR 중 가장 작은 만큼만 빌려준다. 생애최초는 LTV가 더 높을 수 있다."""
    by_income = loans.income_limit(w, income, debt, k)
    cap = np.select([worth <= 150000, worth <= 250000], [60000, 40000], 20000) if k == SEOUL and w.policy.cap else np.inf
    return np.maximum(0, np.minimum(np.minimum(worth * np.where(first, max(w.policy.ltv[k], w.policy.first[k]), w.policy.ltv[k]), cap), by_income))


def reach(w, power, income, debt, k, first):
    """가진 돈(power)과 빌릴 수 있는 돈으로 살 수 있는 가장 비싼 집 값. loan_limit과 같은 LTV, 금액 상한, DSR을 쓴다 (v12)."""
    by_income = np.maximum(0, loans.income_limit(w, income, debt, k))
    ltv = np.where(first, max(w.policy.ltv[k], w.policy.first[k]), w.policy.ltv[k])
    top = np.minimum(power / (1 - ltv), power + by_income)
    if not (k == SEOUL and w.policy.cap):
        return top
    t1 = np.minimum(np.minimum(top, power + 60000), 150000)          # 15억 이하: 6억까지
    t2 = np.minimum(np.minimum(top, power + 40000), 250000)          # 25억 이하: 4억까지
    t3 = np.minimum(top, power + 20000)                              # 그 위: 2억까지
    return np.maximum(t1, np.maximum(np.where(t2 > 150000, t2, 0), np.where(t3 > 250000, t3, 0)))


def purchase_budget(w, buyer, k):
    power = 0.9 * (w.cash[buyer] + stocks.value(w)[buyer]) + w.deposit[buyer]
    if hasattr(w, "jeonse_loan"):
        return power - w.jeonse_loan[buyer], loans.buyer_debt(w, buyer, k)
    return power, w.debt[buyer]


def step(w):
    r, w.trades, w.forced = w.rule, 0, 0
    by_purpose = hasattr(w, "buy_count")
    if by_purpose:
        from variables import buyers
    w.moved = []                                                 # 이번 달 집을 사고판 집 (v11)
    w.bank_flow = w.deposit_flow = 0.0
    w.gap_trades = w.unit_sales = 0
    deal.month_start(w)                                          # 거래세 장부, 양도세 법이 바뀌면 내놓을 마음 (v22)
    tax = np.exp(r.rate * 100 * w.dtau_i)                        # 보유세가 늘면 팔 마음이 는다 (v14, estate.py. 끄면 1)
    for k in range(2):
        own = (w.tenure == OWN) & (w.region == k)
        # 사려는 세입자: 기대가 크고, 이자가 싸고, 집값이 싸면 많아진다. 보유세 차이(집값 대비)는 금리처럼 본다 (v14)
        mood = np.exp(r.hope * w.hope - r.fear * np.maximum(w.worry, 0) - r.rate * (w.loan_rate - 5.51 + 100 * w.dtau[k]))
        buy = r.buy[k] * w.search_scale[k] if hasattr(w, "search_scale") else r.buy[k]
        if by_purpose:
            movers = []
        buyer = np.flatnonzero((w.tenure != OWN) & (w.region == k) & ~w.jobless & (dice(w.seed, w.month, 30, w.ids) < buy * mood * w.price[k] ** -r.pull))
        broke = own & (w.late >= 3)
        seller = np.flatnonzero(own & (broke | (dice(w.seed, w.month, 31, w.ids) < r.sell * np.exp(-r.hope * w.hope) * w.price[k] ** r.push * tax * w.lock_own)))   # 양도세 동결효과 (v22, 기준이면 1)
        w.forced += int(broke.sum())
        w.listed[k] = len(seller)                                # 내놓은 집 (v22, 세 놓은 집은 아래에서 더한다)
        worth = w.value[seller] * w.price[k]
        kind = np.zeros(len(seller), int)                        # 0 사는 집, 1 다주택자가 세 놓은 집 (팔면 세입자가 옮긴다)
        if estate.on(w):
            t = np.flatnonzero((w.lord >= 0) & (w.region == k))
            L = w.lord[t]
            t = t[dice(w.seed, w.month, 32, t) < r.sell * np.exp(-r.hope * w.hope[L]) * w.price[k] ** r.push * tax[L] * (w.lock_unit[t] if np.ndim(w.lock_unit) else 1.0)]
            seller, worth = np.concatenate([seller, t]), np.concatenate([worth, w.unit_value[t] * w.price[k]])
            kind = np.concatenate([kind, np.ones(len(t), int)])
            w.listed[k] += len(t)
        # 비싼 집부터 살 돈이 되는 사람과 짝짓는다
        order = np.argsort(-worth, kind="stable")
        seller, worth, kind = seller[order], worth[order], kind[order]
        power, debt = purchase_budget(w, buyer, k)
        free = np.ones(len(buyer), bool)
        stock = np.sort(w.value[own]) * w.price[k]
        if w.policy.afford != "off":                                 # v12: 사려는 사람마다 지금 있는 집 중 몇 %를 살 수 있는지 더한다
            top = reach(w, power, w.income[buyer], debt, k, w.first[buyer])
            if deal.on(w) and w.policy.acq_x != 1.0:                 # 취득세가 늘면 그만큼 싼 집만 살 수 있다 (v22)
                top = top / (1 + (w.policy.acq_x - 1) * deal.acq(deal.real(w, top, k), 1, w.adj[buyer], False) / np.maximum(top, 1))
            able = float(np.searchsorted(stock, top, side="right").sum() / len(stock))
        else:                                                        # v11까지: '보통 첫 집'(아래에서 30%) 값을 낼 수 있는 사람 수
            typical = np.quantile(w.value[own], r.typical) * w.price[k]
            able = int((power + loan_limit(w, w.income[buyer], debt, np.full(len(buyer), typical), k, w.first[buyer]) >= typical).sum())
        sold = np.zeros(len(seller), bool)
        for x, (s, v) in enumerate(zip(seller, worth)):
            loan = loan_limit(w, w.income[buyer], debt, np.full(len(buyer), v), k, w.first[buyer])
            fit = free & (power + loan >= v + deal.acq_more(w, v, buyer, s))   # 취득세를 더 내야 하면 (v22, 기준이면 0)
            if kind[x]:
                if w.lord[s] < 0:                                # 이번 달 그 세입자가 이미 집을 사서 나갔다
                    continue
                fit &= buyer != w.lord[s]
            elif by_purpose:
                fit &= w.lord[buyer] != s
            ok = np.flatnonzero(fit)
            if len(ok) == 0:
                continue
            j = ok[np.argmin(power[ok] + loan[ok])]              # 겨우 살 수 있는 사람부터
            free[j] = False
            sold[x] = True
            if by_purpose:
                purpose = buyers.FIRST if w.first[buyer[j]] else buyers.RETURN
                buyers.record(w, buyer[j], k, purpose, v, max(0., v - power[j]))
                if not kind[x] and not broke[s] and not w.jobless[s] and not w.units[s]:
                    movers.append(s)
            if kind[x]:
                deal.trade(w, buyer[j], w.lord[s], v, s, 1)      # 거래세 (v22, 2026년 법과의 차이만 낸다)
                estate.sell_unit(w, buyer[j], s, v, max(0.0, v - power[j]))
            else:
                deal.trade(w, buyer[j], s, v, s, 0)
                swap(w, buyer[j], s, v, max(0.0, v - power[j]))
            stocks.cover(w, buyer[j])                            # 모자란 돈은 바로 주식을 판다 (v16)
        if by_purpose:
            able += buyers.replace_home(w, k, movers, seller, worth, kind, sold)
        able += estate.gap(w, k, seller[~sold & (kind == 0)], worth[~sold & (kind == 0)], stock)   # 갭투자 (v14)
        move = np.clip(r.price * ((able - len(seller)) / own.sum() - w.extra - w.supply_extra[k]), -0.03, 0.03)
        w.price_move[k] = move
        w.price[k] *= 1 + move
    deal.month_end(w)
    w.rent_level += 0.05 * (estate.rent_goal(w) - w.rent_level)


def swap(w, b, s, v, loan):
    """b가 s의 집을 v에 산다. s는 b가 살던 셋집으로 간다."""
    repay = loans.sale(w, s, v)
    left = v - repay
    new_deposit = min(w.deposit[b], left + w.cash[s])
    w.deposit_flow += w.deposit[b] - new_deposit
    w.bank_flow += loan - repay
    w.cash[b] += w.deposit[b] + loan - v
    if hasattr(w, "jeonse_loan"):
        loans.purchase(w, b, w.deposit[b], loan)
    w.debt[b] += loan
    w.cash[s] += left - new_deposit
    w.debt[s] -= repay
    w.value[b], w.value[s] = w.value[s], 0.0
    w.basis[b], w.got[b], w.basis[s] = v, w.month, 0.0          # 산 값과 산 달 (v22)
    w.first[b] = False
    lord = w.lord[b]                                             # 집주인이 모형 안 다주택자면 보증금 차이를 주고받는다 (v14)
    if lord >= 0:
        w.cash[lord] += new_deposit - w.deposit[b]
        w.lease[lord] += new_deposit - w.deposit[b]
    w.lord[s], w.lord[b] = lord, -1
    w.unit_value[s], w.unit_value[b] = w.unit_value[b], 0.0
    w.ubasis[s], w.ubasis[b], w.ugot[s] = w.ubasis[b], 0.0, w.ugot[b]
    w.adj[s], w.adj[b] = w.adj[b], w.adj[s]                      # 집과 함께 옮긴다 (v22)
    if hasattr(w, "contract_terms"):
        import contracts
        contracts.new_lease(w, s)
    w.jbase[s] = new_deposit / w.J[w.region[s]]
    w.deposit[b], w.deposit[s] = 0.0, new_deposit
    w.tenure[b], w.tenure[s] = OWN, w.tenure[b]
    w.rent_usual[s], w.rent_usual[b] = w.rent_usual[b], 0.0
    w.converted[s], w.converted[b] = w.converted[b], False
    w.late[s] = 0
    w.moved += [b, s]
    w.trades += 1
