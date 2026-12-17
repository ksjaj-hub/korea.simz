"""검사: 돈, 집, 보증금이 저절로 생기거나 사라지지 않는지 매달 확인한다."""
import numpy as np
from base import JEONSE, OWN, RENT, SEOUL, Policy, load
from dataclasses import replace
import estate
from korea import build, crowd, run, step
from variables import ALL

homes = load()
n = len(homes["income"])


def check_rent():
    # 같은 전세금 3억, 서울 시장 전환율 4.7%, 그 외는 법정 상한 5.25%.
    w = build(homes, 1, Policy(rent_switch=1), None, None)
    i = np.array([np.flatnonzero((w.region == k) & (w.tenure == JEONSE))[0] for k in range(2)])
    w.rent_level[:] = [1.12, 0.93]  # 지수 중복 적용 여부도 확인
    new = np.full(2, 30000.0)
    estate.convert(w, i, new, np.array(estate.CV))
    assert np.allclose(new, 27000)
    assert np.allclose(w.rent_usual[i] * w.rent_level, [11.75, 13.125])
    assert np.isclose(w.first_rents, 11.75 + 13.125) and w.switched == 2
    a = run(homes, 1, 1, Policy(rent_switch=1))
    b = run(homes, 1, 1)
    assert a.switched > 0 and a.reverse == b.reverse, "월세로 돌린 금액이 역전세로 잡혔다"

    for method, expected in zip(estate.RENT_TYPES, (10000, 8000, 10000 + 1000 * estate.RAISE_SHARE)):
        w = build(homes, 1, Policy(rent_switch=1, rent_area="seoul", rent_method=method), None, None)
        t = np.flatnonzero((w.region == SEOUL) & (w.tenure == JEONSE))[:3]
        w.deposit[t] = 10000
        full = np.array([11000., 10000., 7500.])
        new = full.copy()
        estate.convert(w, t, new, np.array(estate.CV))
        assert np.isclose(new[0], expected)
        assert np.allclose(new + w.rent_usual[t] * 1200 / estate.CV[SEOUL], full)
        assert w.switched + w.rent_skipped == 3
        assert w.rent_stats[estate.RENT_TYPES.index(method), 0] == w.switched
        if method == "cut":
            assert np.allclose(new[1:], [8000, 6000])
        else:
            assert w.rent_skipped == 2 and (w.tenure[t[1:]] == JEONSE).all()
    w.policy = replace(w.policy, rent_method="mix")
    assert np.allclose(estate.seoul_terms(w, t[1:], full[1:]), [8000, 6000])


def check_renewal_risk():
    import renewal_risk as risk
    calibrated = risk.survey_homes(homes)
    assert "survey_deposit" not in homes
    assert np.array_equal(calibrated["asset"], homes["asset"])
    assert np.array_equal(calibrated["debt"], homes["debt"])
    assert np.all(calibrated["fin"] <= homes["asset"])
    w = build(calibrated, 1, Policy(), None, None)
    assert np.all(w.cash >= 0)
    for k in (OWN, JEONSE, RENT):
        mask = w.tenure == k
        assert np.isclose(w.deposit[mask].mean(), risk.DEPOSIT[k])
        assert np.isclose(w.fin[mask].mean(), risk.FIN[k])
    for col, target in ((w.deposit, risk.DEP_Q), (w.fin - w.deposit, risk.FIN_Q - risk.DEP_Q)):
        avg = np.array([col[w.rank == k].mean() for k in range(5)])
        assert np.allclose(avg / avg.sum(), target / target.sum())
    # 단순 반환의 경우 세입자의 현금과 보증금, 임대인의 현금과 반환 채무만 바뀐다.
    t = np.flatnonzero((w.lord >= 0) & (w.tenure == JEONSE) & (w.deposit > 0))[0]
    owner, amount = w.lord[t], w.deposit[t]
    before = risk.net_assets(w)
    w.cash[t] += amount
    w.deposit[t] -= amount
    w.cash[owner] -= amount
    w.lease[owner] -= amount
    w.bank_flow = 0.0  # 평소 housing.step에서 여는 이달의 은행 장부
    estate.owe(w, [owner])
    assert np.allclose(before, risk.net_assets(w))
    # 실제 경로에서 동일 금리끼리 비교할 때 가구 분류, 순자산, 적자 차이가 모두 0이다.
    b = risk.path(calibrated, 1, "mix", 3.25)[0]
    for m in risk.MONTHS:
        selected = b[0][0] & b[m]["renewed"]
        same = risk.paired(b[m], b[m], selected)
        assert same["n"] > 0 and same["entered"] == same["exited"] == same["worth"] == 0
        assert risk.paired(b[m], b[m], np.zeros(n, bool)) is None
        assert np.all(b[m]["loan"] >= 0) and np.all(b[m]["refund"] >= 0)
    a = dict(b[6], balance=np.array([0., -1., 1.]))
    c = dict(b[6], balance=np.array([-1., 0., 1.]))
    for obj in (a, c):
        for k in ("late", "renewed", "loan", "refund", "worth"):
            obj[k] = obj[k][:3]
    row = risk.paired(a, c, np.ones(3, bool))
    assert row["entered"] == row["exited"] == 1 and row["n"] == 3


def check_book(w):
    for part in (w.jeonse_loan, w.credit, w.mortgage, w.other_loan):
        assert np.isfinite(part).all() and part.min() >= -1e-8
    assert np.allclose(w.debt, w.jeonse_loan + w.mortgage + w.credit + w.other_loan, rtol=1e-11, atol=1e-7)
    assert (w.jeonse_loan <= w.deposit + 1e-7).all()
    assert not np.any(w.mortgage[w.tenure != OWN])


def check_loans():
    import housing, loans, renewal_risk as risk
    from korea import payment
    h = risk.loan_homes(homes)
    assert np.array_equal(h["debt"], homes["debt"])
    assert np.count_nonzero(h["credit"]) == round(n * loans.CREDIT_HOLDERS)
    assert np.isclose(h["credit"].mean(), loans.CREDIT_MEAN)
    assert np.all(h["credit"] <= h["debt"])
    assert np.allclose(h["jeonse_loan"] + h["mortgage"] + h["credit"] + h["other_loan"], h["debt"])
    assert np.allclose(risk.normal_demand(h) * h["search_scale"], risk.normal_demand(homes))
    w = build(h, 1, Policy(calib="off"), None, None)
    check_book(w)
    i = np.flatnonzero((w.jeonse_loan > 0) & (w.region == SEOUL) & (w.lord >= 0))[:2]
    assert len(i) == 2
    # 먼저 일정액을 상환하면 매수가능액·한도는 그대로다. 반환액과 대출을 두 번 차감하지 않는다.
    funds, debt = housing.purchase_budget(w, i, SEOUL)
    w.bank_flow = w.deposit_flow = 0.
    before, start = risk.net_assets(w), w.jeonse_loan[i].copy()
    refund = np.array([start[0] / 2, w.deposit[i[1]]])
    paid = np.minimum(start, refund)
    w.cash[i] += refund
    w.deposit[i] -= refund
    loans.settle(w, i, refund)
    assert np.allclose(w.lease_paid[i], paid) and np.isclose(w.bank_flow, -paid.sum())
    assert np.allclose(risk.net_assets(w)[i], before[i])
    assert np.isclose(housing.purchase_budget(w, i, SEOUL)[0][0], funds[0])
    assert np.allclose(housing.purchase_budget(w, i, SEOUL)[1], debt)
    check_book(w)
    # 3종 원금 조각이 각각 0, 1/360, 1/60만큼 줄고 미납은 기타로 간다.
    old, lease, mortgage, credit = w.debt.copy(), w.jeonse_loan.copy(), w.mortgage.copy(), w.credit.copy()
    principal = loans.principal(w)
    unpaid = np.zeros(n)
    unpaid[0] = 1
    assert np.allclose(payment(w), old * w.loan_rate / 1200 + principal)
    loans.amortize(w, unpaid)
    assert np.allclose(w.debt, old - principal + unpaid)
    assert np.array_equal(w.jeonse_loan, lease)
    assert np.allclose(w.mortgage, mortgage - mortgage / 360)
    assert np.allclose(w.credit, credit - credit / 60)
    check_book(w)
    # 일반 매수와 임대 주택 직접 매수. 매도자의 신용대출은 남는다.
    for unit in (False, True):
        w = build(h, 1, Policy(calib="off"), None, None)
        w.bank_flow = w.deposit_flow = w.stock_flow = 0.
        b = i[0]
        price, new_loan = w.deposit[b], w.jeonse_loan[b]
        cash, credit, total = w.cash[b], w.credit[b], w.debt[b]
        if unit:
            estate.sell_unit(w, b, b, price, new_loan)
        else:
            s = np.flatnonzero((w.tenure == OWN) & (w.mortgage > 0) & (w.region == SEOUL) & (w.units == 0) & (w.credit > 0))[0]
            old_credit = w.credit[s]
            housing.swap(w, b, s, price, new_loan)
            assert w.mortgage[s] == 0 and w.credit[s] == old_credit
        assert w.mortgage[b] == w.lease_paid[b] == new_loan
        assert w.jeonse_loan[b] == 0 and w.credit[b] == credit
        assert np.isclose(w.cash[b], cash) and np.isclose(w.debt[b], total)
        check_book(w)
    return h


def check_buyers():
    import contracts, housing
    from backtest import base_term_homes
    from variables import buyers
    data = base_term_homes(homes)
    w = build(data, 2, Policy(calib="off"), None, None, outside=(buyers,))
    assert w.policy.gap_ban
    w.year, w.month = 2025, 10  # 9월
    buyers.step(w)
    assert not w.policy.gap_ban
    w.month += 1
    buyers.step(w)
    assert w.policy.gap_ban
    contracts.step(w)
    w.bank_flow = w.deposit_flow = w.stock_flow = 0.
    w.moved = []
    # 월별로 직접 계산한 첫해 원리금과 신규 한도, 신용대출 차감액이 맞는다.
    import loans
    assert loans.principal_factor(0.) == loans.LONG
    rate = (w.offer + w.policy.stress[SEOUL]) / 1200
    costs = 1 / loans.LONG + rate * (1 - np.arange(12) / loans.LONG)
    maximum = loans.income_limit(w, 6000, 0., SEOUL)
    assert np.isclose(maximum * costs.sum(), 6000 * w.policy.dsr[SEOUL])
    i = np.flatnonzero((w.credit > 0) & (w.tenure != OWN))[:10]
    rest = w.debt[i] - w.jeonse_loan[i] - w.credit[i]
    service = w.credit[i] * (1 / loans.SHORT + (w.credit_coupon[i] + w.credit_shift[i]) / 1200)
    assert np.allclose((loans.buyer_debt(w, i, SEOUL) - rest) * costs.mean(), service)
    # 생애최초만 우대받는다. 서울, 대출 한도가 소득보다 담보가치로 결정되는 예.
    assert np.allclose(housing.loan_limit(w, 100000, 0, 50000, SEOUL, np.array([True, False])), [35000, 20000])
    b = np.flatnonzero(w.first & (w.region == SEOUL) & (w.jeonse_loan > 0) & (w.lord < 0))[0]
    s, t = np.flatnonzero((w.tenure == OWN) & (w.region == SEOUL) & (w.mortgage > 0)
                          & (w.units == 0) & (w.credit > 0))[:2]
    # 같은 달 두 매매. 첫 집 담보대출은 매각 때 갚고 신용대출은 유지한다.
    price = max(w.deposit[b], w.mortgage[s])
    w.cash[b] += price
    second = w.mortgage[t]
    old, credit, lease = w.mortgage[s], w.credit[s], w.jeonse_loan[b]
    housing.swap(w, b, s, price, 0.)
    buyers.record(w, b, SEOUL, buyers.FIRST, price, 0.)
    assert not w.first[b] and w.mortgage[s] == 0 and w.jeonse_loan[b] == 0
    assert np.isclose(w.bank_flow, -old - lease)
    w.income[s] = 100000
    power, _ = housing.purchase_budget(w, np.array([s]), SEOUL)
    new = power[0] + min(100., power[0] / 2)
    sold = np.zeros(1, bool)
    args = (w, SEOUL, [s], np.array([t]), np.array([new]), np.zeros(1, int), sold)
    assert buyers.replace_home(*args) == 1 and sold[0]
    assert buyers.replace_home(*args) == 0
    assert np.isclose(w.mortgage[s], new - power[0]) and w.home_left[s] == 360
    assert w.credit[s] == credit and not w.first[s]
    assert np.array_equal(w.buy_count[SEOUL], [1, 0, 1, 0])
    assert np.isclose(w.bank_flow, -old - lease + w.mortgage[s] - min(new, second))
    check_book(w)
    return data


def check_participation():
    from variables import participation as p, volume
    stocks, purchases = p.inputs()
    assert set(stocks) == set(range(2005, 2025))
    assert set(purchases) == set(volume.read())
    # 2015년 이후 소급 개정한 재고가 이전 시점으로 들어가지 않아야 한다.
    assert np.array_equal(stocks[2010], [3399800, 17672100 - 3399800])
    assert np.array_equal(stocks[2014], [3603800, 19428600 - 3603800])
    assert p.window(2007, stocks, purchases) is None
    assert np.array_equal(p.turnover(2007), [0, 0])
    assert np.allclose(p.turnover(2008), np.array([226893, 801036]) / [3102200, 12520400])
    # 출발 뒤 집계되는 자료와 중간 월 누락을 구분한다.
    end = volume.month_key(202409)
    known = {m: v for m, v in purchases.items() if m <= end}
    past = {y: v for y, v in stocks.items() if y <= 2022}
    stock, bought = p.window(2025, past, known)
    assert np.array_equal(stock, [3839800, 18397100])
    assert np.array_equal(bought, [83297, 519130])
    assert np.allclose(bought / stock, p.turnover(2025))
    incomplete, gap = dict(known), dict(past)
    del incomplete[end - 1], gap[2022]
    for s, m in ((past, incomplete), (gap, known)):
        try:
            p.window(2025, s, m)
        except ValueError:
            pass
        else:
            raise AssertionError("누락된 월 또는 재고를 중립 처리했다")
    scaled = dict(homes, search_scale=np.array([0.6, 0.7]))
    w = build(scaled, 1, None, None, None, year=2025, outside=(p,))
    assert np.allclose(w.search_scale, scaled["search_scale"] * (1 - bought / stock))
    assert np.array_equal(scaled["search_scale"], [0.6, 0.7])
    assert not hasattr(build(homes, 1, None, None, None), "search_scale")
    assert run(homes, 12, 1, year=2007, outside=(p,)).log == run(homes, 12, 1, year=2007).log


def check_contracts(h):
    import contracts, loans
    from korea import payment
    from variables import volume
    rows = volume.read()
    assert len(rows) == 250 and max(rows) - min(rows) == 249
    assert volume.windows(2008) is None
    end = volume.month_key(202009)
    old, new = volume.windows(2021, {k: v for k, v in rows.items() if k <= end})
    assert np.allclose(volume.ratio(2021), new / old)
    assert new.sum() > old.sum()
    assert np.all(volume.ratio(2023) < 1)
    h = dict(h, contract_terms=np.array(True))
    early = build(h, 2, Policy(calib="off"), None, None, year=2004)
    assert early.asof == 200309 and np.allclose(early.credit_coupon, early.quotes["household"])
    w = build(h, 2, Policy(calib="off"), None, None)
    assert w.asof == 202610 and w.quotes["fixed_home"] == 60.5
    assert np.allclose(payment(w), loans.principal(w) + contracts.interest(w))
    assert np.all((1 <= w.lease_due) & (w.lease_due <= contracts.LEASE))
    w.rate += 1
    due = w.lease_due.copy()
    for month in range(1, contracts.RESET + 1):
        w.month = month
        contracts.step(w)
        assert np.array_equal(w.lease_renewing, due == month)
        assert np.all(w.home_shift[w.home_fixed] == 0)
        assert np.all(w.credit_shift[w.credit_fixed] == 0)
        if month == 1:
            assert np.all(w.home_shift[w.home_left % contracts.RESET != 0] == 0)
            assert np.all(w.lease_shift[due == 1] == w.rate - w.quotes["base"])
        before, cost = w.debt.copy(), loans.principal(w)
        loans.amortize(w, np.zeros(w.n))
        assert np.allclose(before - cost, w.debt)
        check_book(w)
    assert np.allclose(w.home_shift[~w.home_fixed], w.rate - w.quotes["base"])
    assert np.allclose(w.credit_shift[~w.credit_fixed], w.rate - w.quotes["base"])
    i = np.flatnonzero((w.tenure == JEONSE) & (w.jeonse_loan > 0))[0]
    w.bank_flow = 0.
    loans.purchase(w, i, w.deposit[i], 360.)
    w.debt[i] += 360.
    assert w.home_left[i] == loans.LONG and w.home_shift[i] == w.rate - w.quotes["base"]
    assert np.isclose(w.offer, 4.98 + w.rate - w.quotes["base"])
    for m in range(1, loans.LONG + 1):
        loans.amortize(w, np.zeros(w.n))
        if m == loans.SHORT:
            assert not w.credit.any()
        if m == loans.LONG - 1:
            assert np.isclose(w.mortgage[i], 1.)
    assert not w.mortgage.any()
    check_book(w)
    return h


check_rent()
check_renewal_risk()
check_participation()
buyer_sample = check_buyers()
separated = check_loans()
contract_sample = check_contracts(separated)
cases = [(None, None, None), (("hope", 0.9, 300), None, None), (("worry", 1.0, 1000), Policy(benefit=False), None), (("hope", -1.0, 1000), Policy(coupon=20), None),
         (None, Policy(shock=3, auto_rate=False), None), (None, Policy(ltv=(0.9, 0.9), dsr=(0.9, 0.9)), None),
         (None, Policy(tax="flat"), None), (("worry", 0.9, 300), Policy(tax_shift=0.03, pension=0.13), None),
         (None, Policy(welfare="off", spend="off"), None), (("worry", 0.9, 300), Policy(basic=50, child=30, eitc=2, floor=0.4, budget="spend"), None),
         (("worry", 1.0, 1000), Policy(aid=50, aid_who="low70", coupon=20, benefit=False), None), (None, Policy(aid=30, aid_who="old", tax_shift=-0.03, budget="spend"), None),
         (None, Policy(labor="off"), None), (None, Policy(money="off"), None), (None, Policy(industry="off"), None), (("worry", 0.9, 300), Policy(vat=0.13, budget="spend"), None), (("worry", 1.0, 1000), Policy(shock=-2, min_wage=1.25, dsr=(0.6, 0.6)), None), (("worry", 0.9, 300), Policy(min_wage=1.3, pension=0.13, budget="spend"), None),
         (None, Policy(estate="off"), None), (("worry", 1.0, 1000), Policy(calib="off"), None), (("hope", 0.9, 300), Policy(supply=0.5, jongbu="2027", gap_ban=False), None), (("hope", -1.0, 1000), Policy(shock=3, auto_rate=False, jongbu_x=3, prop_x=2), None),
         (None, Policy(jongbu="none", prop_x=0.5, supply=-0.5, gap_ban=False), None),
         (None, Policy(stocks="off"), None), (("worry", 1.0, 1000), Policy(stx=0.1, shock=2, auto_rate=False, budget="spend"), None), (("hope", 0.9, 300), Policy(stx=-0.2, ltv=(0.8, 0.8)), None),
         (None, Policy(oil="off"), None), (None, Policy(commodity="off"), None), (("worry", 1.0, 1000), Policy(fuel_cut=-25, budget="spend"), None), (None, Policy(fuel_cut=15, shock=1, auto_rate=False), None),
         (None, Policy(selfemp="off"), None), (("worry", 1.0, 1000), Policy(shop_aid=2, shock=2, auto_rate=False, budget="spend"), None), (None, Policy(min_wage=1.3, shop_aid=-1), None),
         (None, Policy(deal="off"), None), (("hope", 0.9, 300), Policy(cgt="relief", acq_x=0.5, gap_ban=False), None), (("hope", -1.0, 1000), Policy(acq_x=3, shock=2, auto_rate=False, budget="spend"), None), (("worry", 1.0, 1000), Policy(cgt="relief", acq_x=2, jongbu_x=3), None),
         (None, Policy(basket="off"), None), (("worry", 1.0, 1000), Policy(elec=30, budget="spend"), None), (None, Policy(elec=-10, shock=1, auto_rate=False), None), (None, Policy(gas=30, voucher=3, budget="spend"), None), (("worry", 1.0, 1000), Policy(gas=-10, voucher=0), None), (None, Policy(basket="off", gas=20, voucher=2), None), (None, Policy(mcap=2.0, mfloor=1.8, shock=1), None), (("worry", 1.0, 1000), Policy(mcap=0.0), None), (None, Policy(margin="off", mcap=0.5), None), (None, Policy(fragile="off"), None), (None, Policy(fresh=3, fresh_cut=0.9, shock=2, auto_rate=False), None), (("worry", 1.0, 1000), Policy(fresh=0), None), (("worry", 1.0, 1000), Policy(shock=2, shop_aid=1.0, auto_rate=False), None),
         (None, Policy(dividend="off"), None), (("worry", 1.0, 1000), Policy(div_law="old", budget="spend"), None), (("hope", 0.9, 300), Policy(div_law="all", stx=-0.1), None),
         (None, Policy(foreign="off"), None), (("worry", 1.0, 1000), Policy(e9=0, e9_stay=9.8, budget="spend"), None), (None, Policy(e9=20, e9_stay=3, min_wage=1.2, industry="off"), None), (("hope", 0.9, 300), Policy(e9=10, shock=2, auto_rate=False), None),   # 외국인 노동자
         (None, Policy(edu_credit=30, edu_voucher=20, edu_who="half"), None), (("worry", 1.0, 1000), Policy(edu_voucher=30, edu_who="all", budget="spend"), None), (None, Policy(edu="off", edu_credit=15), None),
         (None, Policy(carbon="off", ctax=50000), None), (("worry", 1.0, 1000), Policy(ctax=50000, cback="equal", budget="spend"), None), (None, Policy(ets_x=3, auction=30, shock=1, auto_rate=False), None), (("hope", 0.9, 300), Policy(ctax=-10000, ets_x=0, auction=-20, cback="equal"), None),
         (None, Policy(squeeze="off", ctax=50000, elec=20), None), (("worry", 1.0, 1000), Policy(ctax=80000, elec=30, gas=30, budget="spend"), None), (None, Policy(elec=-20, gas=-20, ctax=-20000, min_wage=1.2), None), (None, Policy(squeeze="even", ctax=50000, gas=20), None), (None, Policy(industry="off", ctax=50000), None), (None, Policy(mw_profit="off", min_wage=1.2), None), (None, Policy(split="off", min_wage=1.2, ctax=50000), None), (("worry", 1.0, 1000), Policy(split="2026", min_wage=1.25, pension=0.11, elec=20, budget="spend"), None), (("worry", 1.0, 1000), Policy(min_wage=1.3, pension=0.15, budget="spend"), None),   # 회사가 떠안은 비용 → 고용·임금 (v34, 업종별 v37)
         (None, Policy(shop_move="off"), None), (("worry", 1.0, 1000), Policy(shock=2, auto_rate=False, shop_aid=1.0), None), (None, Policy(co2_react="off", ctax=50000, ets_x=2), None), (("hope", 0.9, 300), Policy(ctax=100000, ets_x=3, cback="equal"), None),   # 배출 감소·가게 주인의 이동 (v35)
         (None, Policy(paid="off", vat=0.12, corp_rate=2, budget="spend"), None), (("worry", 1.0, 1000), Policy(vat=0.08, corp_rate=-2, tax_shift=0.02, cgt="relief", budget="spend"), None),   # 세금이 들어오는 달 (v45)
         (None, Policy(dart="off"), None), (("worry", 1.0, 1000), Policy(dart="off", corp_rate=2, ctax=50000, budget="spend"), None), (("hope", 0.9, 300), Policy(corp_rate=-3, oil="off", budget="spend"), None),   # 다트로 맞춘 기업 이익·법인세 (v44)
         (None, Policy(rent_switch=0.2), None), (None, Policy(rent_switch=1, shock=2.5, gap_ban=False), None),
         (None, Policy(rent_switch=0.078, rent_area="seoul"), None),
         (None, Policy(rent_switch=0.078, rent_area="seoul", rent_method="mix"), None),
         (None, Policy(rent_switch=1, rent_area="seoul", rent_method="mix", shock=2.5, auto_rate=False), None),
         (None, Policy(auto_rate=False), 2008), (None, Policy(auto_rate=False), 2021)]   # 실제 변수를 모두 켠 해
extra = [(None, Policy(auto_rate=False), None),
         (None, Policy(rent_switch=1, rent_area="seoul", rent_method="mix", shock=2.5, gap_ban=False), None),
         (None, Policy(auto_rate=False), 2023)]
for seed in range(1, 6):
    for data, (word, policy, year) in [(homes, c) for c in cases] + [(sample, c) for sample in (separated, contract_sample, buyer_sample) for c in extra]:
        outside = tuple(ALL.values()) if year else ()
        if data is buyer_sample:
            from variables import buyers, participation, volume
            outside += (volume, participation, buyers) if year else (buyers,)
        w = build(data, seed, policy, None, word and (*word[:2], crowd(n, word[2], seed)), year, outside)
        homes_of = lambda: [((w.tenure == OWN) & (w.region == k)).sum() + ((w.lord >= 0) & (w.region == k)).sum() for k in range(2)]
        owners = homes_of()                                          # 사는 집 + 다주택자가 세 놓은 집 (v14)
        stock = lambda: np.sort(np.concatenate([w.value[w.value > 0], w.unit_value[w.lord >= 0]]))
        worth = stock()
        for _ in range(12 if year else 60):
            cash, dep, lease = w.cash.sum(), w.deposit.sum(), w.lease.sum()
            before = w.switched
            if data is buyer_sample:
                counts = w.buy_count.copy()
            step(w)
            if data is buyer_sample:
                delta = w.buy_count - counts
                assert delta.sum() == w.trades == w.bought.sum()
                assert delta[:, buyers.INVEST].sum() == w.gap_trades
                assert (w.buy_loan <= w.buy_value + 1e-7).all() and (w.buy_loan >= 0).all()
                assert not w.buy_loan[:, buyers.INVEST].any()
                if w.policy.gap_ban:
                    assert not delta[SEOUL, buyers.INVEST]
            if data is not homes:
                check_book(w)
            assert w.switched >= before
            assert (w.first_rents > 0) == (w.switched > 0)
            if w.policy.rent_area == "seoul":
                assert (w.region[w.converted] == SEOUL).all()
            if w.policy.rent_switch:
                count, delta, rent = w.rent_stats.T
                assert count.sum() == w.switched and np.isclose(rent.sum(), w.first_rents)
                assert delta[0] == 0 and delta[1] <= 0 <= delta[2]
            assert ((w.tenure[w.converted] == RENT) & (w.rent_usual[w.converted] > 0)).all()
            assert homes_of() == owners, "집 수가 변했다"
            assert np.array_equal(stock(), worth), "집이 생기거나 사라졌다"
            assert np.isclose(w.cash.sum(), cash + w.flow + w.bank_flow + w.deposit_flow + w.lease.sum() - lease - w.tax_flow + w.stock_flow - w.deal_flow - w.div_flow), "현금이 안 맞는다"
            t = w.lord >= 0                                          # 다주택자의 보증금 빚 = 그 집 세입자들의 보증금 (v14)
            assert np.allclose(w.lease, np.bincount(w.lord[t], weights=w.deposit[t], minlength=w.n)), "보증금 빚이 안 맞는다"
            assert np.array_equal(w.units, np.bincount(w.lord[t], minlength=w.n)), "세 놓은 집 수가 안 맞는다"
            assert (w.tenure[t] != OWN).all(), "집주인이 셋집에 산다"
            assert np.isclose(w.deposit.sum(), dep - w.deposit_flow), "보증금이 안 맞는다"
            assert min(w.cash.min(), w.debt.min(), w.deposit.min(), w.fee.min(), w.stock.min()) >= -1e-6, "음수 돈이 생겼다"
            assert ((w.firm >= 0) <= w.works).all() and all(np.isfinite(v) for v in w.log[-1].values())
        assert (w.switched > 0) == bool(w.policy.rent_switch)
for mood, p in ((0.4, Policy()), (0.4, Policy(mfloor=1.8, mcap=1.5)), (1.6, Policy(mcap=0.25))):   # 주가 폭락·급등과 빚투 (v26)
    w = build(homes, 5, p, None, None)
    w.k_mood = mood
    for _ in range(24):
        cash, lease = w.cash.sum(), w.lease.sum()
        step(w)
        assert np.isclose(w.cash.sum(), cash + w.flow + w.bank_flow + w.deposit_flow + w.lease.sum() - lease - w.tax_flow + w.stock_flow - w.deal_flow - w.div_flow), "현금이 안 맞는다 (주가)"
        assert min(w.mloan.min(), w.mstock.min(), w.debt.min()) >= -1e-6, "빚투 계좌에 음수"
        has = w.mloan > 1e-9
        assert (w.mstock[has] * w.m_k >= p.mfloor * w.mloan[has] * (1 - 1e-9) - 1e-6).all(), "반대매매 뒤에도 담보가 모자란다"
    assert w.mcall >= 0
a, b = run(homes, 24, 3).log, run(homes, 24, 3).log
assert a == b, "같은 나라인데 결과가 다르다"
assert a == run(homes, 24, 3, word=("worry", 0.9, crowd(n, 0, 3))).log, "아무도 못 들었는데 달라졌다"
print(f"통과: {(len(cases) + 3 * len(extra)) * 5}가지 나라를 12~60개월씩, 매달 돈·집·보증금을 검사했어요")
