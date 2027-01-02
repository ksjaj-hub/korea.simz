"""검사: 돈, 집, 보증금이 저절로 생기거나 사라지지 않는지 매달 확인한다."""
from dataclasses import replace
from multiprocessing import Pool
import numpy as np
import bands, estate, lab
from base import OWN, RENT, Policy, load
from korea import build, crowd, run, step
from variables import ALL
from variables.answer import pace

homes = load()
n = len(homes["income"])
L27 = lab.policy(Policy(), lab.settle(lab.BASE))                 # 화면의 기준 세계 (v56)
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
         (None, Policy(wolse="off"), None), (("worry", 1.0, 1000), Policy(wolse="slow", gap_ban=False, shock=2, auto_rate=False), None),   # 전세→월세 (v46)
         (None, Policy(numbers="off"), None), (("worry", 1.0, 1000), Policy(numbers="off", coupon=20, min_wage=1.25, pension=0.13, fuel_cut=-25, budget="spend"), None), (("worry", 1.0, 1000), Policy(coupon=20, min_wage=1.25, pension=0.13, prop_x=3, budget="spend"), None), (None, Policy(vat=0.15, elec=30, gas=30, fuel_cut=-25, shock=3, auto_rate=False), None),   # 근거를 찾아 바꾼 숫자 (v48)
         (None, Policy(numbers="v48", min_wage=1.25), None), (("worry", 1.0, 1000), Policy(min_wage=1.4, pension=0.13, shop_aid=1, shock=3, auto_rate=False, budget="spend"), None),   # 인건비가 얹히는 몫, 실업 때 아끼는 몫 (v49)
         (None, Policy(numbers="v60", shock=1, auto_rate=False, edu_credit=15, cgt="relief"), None), (("worry", 1.0, 1000), Policy(shock=1, auto_rate=False, edu_voucher=10, edu_who="half", cgt="relief", dividend="all", vat=0.12), None),   # 근거를 찾아 바꾼 숫자 (v64)
         (None, Policy(credit="off", vat=0.15, pension=0.13), None), (("worry", 1.0, 1000), Policy(vat=0.20, pension=0.20, min_wage=1.3, shock=3, auto_rate=False), None),   # 은행이 대출을 조이는 큰 불황 (v50)
         (None, Policy(invest="off", vat=0.20, pension=0.20), None), (("worry", 1.0, 1000), Policy(vat=0.20, pension=0.20, corp_rate=3, shock=3, auto_rate=False, budget="spend"), None),   # 투자가 주는 큰 불황 (v54)
         (None, Policy(invest="v54", onset="off", vat=0.20, pension=0.20), None),   # 모든 투자가 주던 앞 규칙 (v63)
         (None, Policy(wealth="off"), None), (("worry", 1.0, 1000), Policy(wealth="off", shock=3, auto_rate=False, gap_ban=False, cgt="relief"), None),   # 시작 재산 (v57)
         (None, Policy(hire="off", vat=0.05, corp_rate=-3), None), (("hope", 0.9, 300), Policy(vat=0.0, corp_rate=-3, shock=-2, auto_rate=False, tax_shift=-0.03, budget="spend"), None),   # 매출이 늘어 더 뽑는 호황 (v55)
         (None, Policy(depth="off", vat=0.15, corp_rate=2), None), (("worry", 1.0, 1000), Policy(vat=0.25, pension=0.20, corp_rate=3, shock=3, auto_rate=False), None),   # 불황의 깊이에 따라 줄어드는 일자리 (v60)
         (None, L27, None), (("worry", 1.0, 1000), replace(L27, coupon=20, min_wage=1.25, pension=0.13, tax_shift=0.02, budget="spend"), None), (("hope", 0.9, 300), replace(L27, jongbu="2026", cgt="relief", acq_x=0.5, gap_ban=False, shock=2, auto_rate=False), None),   # 2027년 제도와 13번째 달의 2028년 몫 (v56)
         (None, Policy(auto_rate=False), 2008), (None, Policy(auto_rate=False), 2021)]   # 실제 변수를 모두 켠 해


def ledger(seed, i, draw=None):
    """i번째 나라를 돌리며 매달 장부를 맞춰 본다. draw면 규칙 숫자도 새로 뽑는다(v59): 숫자를 폭 끝까지 옮겨도 돈이 새면 안 된다."""
    word, policy, year = cases[i]
    with bands.moved(bands.draw(draw) if draw else {}) as rule:
        w = build(homes, seed, policy, rule, word and (*word[:2], crowd(n, word[2], seed)), year, tuple(ALL.values()) if year else ())
        homes_of = lambda: [((w.tenure == OWN) & (w.region == k)).sum() + ((w.lord >= 0) & (w.region == k)).sum() for k in range(2)]
        owners = homes_of()                                          # 사는 집 + 다주택자가 세 놓은 집 (v14)
        stock = lambda: np.sort(np.concatenate([w.value[w.value > 0], w.unit_value[w.lord >= 0]]))
        worth = stock()
        for _ in range(12 if year else 60):
            cash, dep, lease = w.cash.sum(), w.deposit.sum(), w.lease.sum()
            step(w)
            assert homes_of() == owners, "집 수가 변했다"
            assert np.array_equal(stock(), worth), "집이 생기거나 사라졌다"
            assert np.isclose(w.cash.sum(), cash + w.flow + w.bank_flow + w.deposit_flow + w.lease.sum() - lease - w.tax_flow + w.stock_flow - w.deal_flow - w.div_flow), "현금이 안 맞는다"
            t = w.lord >= 0                                          # 다주택자의 보증금 빚 = 그 집 세입자들의 보증금 (v14)
            assert np.allclose(w.lease, np.bincount(w.lord[t], weights=w.deposit[t], minlength=w.n)), "보증금 빚이 안 맞는다"
            assert np.array_equal(w.units, np.bincount(w.lord[t], minlength=w.n)), "세 놓은 집 수가 안 맞는다"
            assert (w.tenure[t] != OWN).all(), "집주인이 셋집에 산다"
            assert (w.tenure[w.converted] == RENT).all(), "월세가 아닌 집에 바뀐 월세 표시가 있다"
            assert np.isclose(w.deposit.sum(), dep - w.deposit_flow), "보증금이 안 맞는다"
            assert min(w.cash.min(), w.debt.min(), w.deposit.min(), w.fee.min(), w.stock.min()) >= -1e-6, "음수 돈이 생겼다"
            assert ((w.firm >= 0) <= w.works).all() and all(np.isfinite(v) for v in w.log[-1].values())


JOBS = [(seed, i) for seed in range(1, 6) for i in range(len(cases))] + [(6, i, i % bands.DRAWS + 1) for i in range(len(cases))]
with Pool() as pool:                                              # 나라마다 따로라 코어에 나눠도 결과는 같다
    pool.starmap(ledger, JOBS, chunksize=4)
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
for year in (2003, 2021):                                        # 분위기: 지역마다 지난 분기 상승률로 시작하고, 합치면 전국 값이다. 서울 자료가 없는 해(2003)는 둘 다 전국 값 (v47)
    w = build(homes, 1, None, None, None, year, (ALL["분위기"],))
    seoul, rest = (np.unique(w.hope[w.region == k]) / w.rule.memory for k in range(2))
    assert len(seoul) == len(rest) == 1 and np.isclose(w.hope.mean() / w.rule.memory, pace(year)), "지역 기대를 합쳐도 전국 값이 아니다"
    assert np.isclose(seoul[0], rest[0]) == (year == 2003), "지역 기대가 안 나뉘었거나, 자료 없는 해에 나뉘었다"
w = run(homes, 1, 1)                                             # 현금이 모자란 달에 집을 갭투자로 팔아도 새 전세금은 음수가 아니다 (v46)
s = np.argmin(np.where((w.tenure == OWN) & (w.region == 1), w.value, np.inf))
v, w.cash[s], w.debt[s] = w.value[s], -1000, w.value[s]
estate.gap(w, 1, np.array([s]), np.array([v]), np.array([v]))
assert w.lord[s] >= 0 and w.deposit[s] >= 0, "갭투자로 판 집의 전세금이 음수다"
a, b = run(homes, 24, 3).log, run(homes, 24, 3).log
assert a == b, "같은 나라인데 결과가 다르다"
assert a == run(homes, 24, 3, word=("worry", 0.9, crowd(n, 0, 3))).log, "아무도 못 들었는데 달라졌다"
print(f"통과: {len(JOBS)}가지 나라를 (그중 {len(cases)}가지는 규칙 숫자도 새로 뽑아) 12~60개월씩, 매달 돈·집·보증금을 검사했어요")
