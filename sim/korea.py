"""대한민국 2만 2,500집. 매달 소문 → 회사 → 정부 → 학교 → 집 → 가계 → 금리 순서로 움직인다.

실행: python3 korea.py            여러 사건을 비교한 표
      from korea import run       다른 코드에서 쓰기
"""
from dataclasses import replace
import numpy as np
import basket, carbon, commodity, company, corp, credit, deal, dividend, foreign, education, seasonal, margin, estate, government, housing, industry, labor, law, money, oil, rate, rumor, school, self_emp, stocks, tax, welfare
from base import OWN, JEONSE, NUMBERS, RULE_V45, RULE_V56, RULE_V59, RULE_V60, RULE_V63, Policy, Rule, World, dice, load, pick

SHARE = np.array([0.95, 0.88, 0.80, 0.72, 0.62])                 # 소득이 낮을수록 번 돈을 많이 쓴다 (가정)
PREC, PREC_V48 = 1.5, 0.5   # 실업률이 평소보다 1%p 높으면 모두 1.5% 덜 쓴다(예비적 저축, v49, B−, 폭 0.7~2.9. v48까지 0.5 D). 평소는 실업률을 천천히(달 3%) 따라간다 (v10)
                    # 1996~2026년에서 큰 위기 넷을 뺀 91분기로 잰 값 1.49(90% 폭 0.72~2.91, macro_backtest.py). 소득이 그대로여도 실업률 1%p에 일하는 집이 0.74%(0.23)
                    # 덜 쓴다는 스페인 연구(Campos·Reggio 2015)보다 큰 까닭: 한국은 잃은 일자리의 30%만 실업률에 잡혀(self_emp.SEEN_U) 같은 1%p가 더 큰 일이다
PREC_LAG = 1 / 3    # 실업률 변화를 알아채는 속도 (달마다 3분의 1, C). 미국 가구는 한 분기에 31%(한 달 12%쯤, Carroll 2003)지만 한국 소비에는 3분의 1이 더 맞다 (v64에 확인)
MPC_Y, MPC_Y_V45 = 0.25, 0.5   # 일하는 사람이 일감이 줄어 덜 번 돈 중 덜 쓰는 몫 (v48, B): 잠깐 준 소득은 9.8%, 오래가는 소득은 47.6%가 소비로 간다(Ahn·Chee·Kim 2021). 일감 감소는 그 사이. v45까지 0.5 (D)
ADJUST = 0.48       # 세금·보험료·지원금이 바뀌거나 물가가 임금보다 더 오를 때, 평소 생활비를 새 실질소득에 맞추는 몫 (v48, B, 폭 0.42~0.8).
                    # 한국 가구는 오래가는 소득 변화의 47.6%만 소비에 옮긴다(Ahn·Chee·Kim 2021, 노동패널). v45까지는 전부(1, D)
MW_ADJUST = 0.48    # 최저임금이 올라 소득이 는 집이 옮기는 몫 (v53, B−, 폭 0~1). 값은 ADJUST와 같고 폭만 넓다: 최저임금 받는 집을 바로 잰 연구가
                    # 한국은 0과 구분이 안 되고 스페인은 0.72, 중국은 1쯤이라 서로 크게 다르다. 셈은 spend_check.py
HOLD_CUT = 0.25     # 더 낼 보유세 중 덜 쓰는 몫 (v48, B−, 폭 0~0.48). 보유세가 늘어도 고령 가구 소비는 그대로고 저축이 줄었다(송헌재 2024). v45까지 전부(1, D)
LOST, LOST_V45 = 0.9, 0.8      # 일자리를 잃은 집의 소비 / 평소 (v48, B−, 폭 0.87~0.93). 노동패널에서 실직 뒤 8~11% 준다(장원영 2017). v45까지 0.8 (D)
RATE_CUT = 0.5      # 기준금리가 올라 더 내는 이자 중 덜 쓰는 몫 (C, 금리 1%p의 소비 효과에 맞춤. v59에서 이름을 붙임)
SETTLE = 0.03       # 회사가 새 매출을, 가계가 새 실업률을 평소로 여기게 되는 속도 (달마다, D. v59에서 이름을 붙임)
# 쿠폰 중 새 소비가 되는 몫(한계소비성향), 소득 1~5분위. 한국은행 이슈노트 제2026-13호(2026-06-10): 전체 0.20,
# 하위 20% 0.25, 상위 20% 0.17. 2~4분위는 원문에 없어 두 끝을 곧게 이은 어림이다.
MPC = np.array([0.25, 0.23, 0.21, 0.19, 0.17])


def build(homes, seed, policy, rule, word, year=None, outside=()):
    policy = policy or Policy()
    w = World(seed, policy, rule or Rule(**(RULE_V45 if policy.numbers == "off" else {}), **(RULE_V56 if policy.wealth == "off" else RULE_V60 if policy.origin == "off" else {}),
                                              **(RULE_V59 if policy.depth == "off" else {}), **(RULE_V63 if policy.numbers in NUMBERS else {})))
    for k, v in homes.items():
        setattr(w, k, v.copy())
    w.n = len(w.income)
    w.scale = 2250 / w.n                                         # 한 집이 실제 몇만 가구인가 (기록은 만 가구·만 건 단위)
    w.ids = np.arange(w.n)
    housing.setup(w); rate.setup(w); money.setup(w); credit.setup(w); basket.init(w); oil.setup(w); carbon.setup(w); commodity.setup(w); rumor.setup(w, word); labor.setup(w); company.setup(w); industry.setup(w); foreign.setup(w); seasonal.setup(w); corp.setup(w); government.setup(w); school.setup(w); estate.setup(w); deal.setup(w)
    labor.wages(w); welfare.setup(w)
    w.pay = getattr(w, "market", w.income + getattr(w, "wage_extra", 0))   # 일해서 버는 돈의 바탕(연). 복지를 켜면 공적이전을 뺀 시장소득
    labor.firms(w); tax.setup(w)
    w.year, w.outside = year, outside                            # 밖에서 들어오는 실제 변수들 (variables 폴더)
    for v in outside:
        v.start(w)
    estate.anchor(w)                                             # 월세·전세 목표의 출발점 (v43)
    w.rank = np.empty(w.n, int)
    w.rank[np.argsort(w.income, kind="stable")] = np.arange(w.n) * 5 // w.n
    w.pay_usual = payment(w)
    money.rescue(w, start=True)                                  # 이미 채무조정 중인 집 (v15)
    education.reset(w)                                           # 학원비 세액공제·교육 바우처 (v29)
    w.usual = habit(w)
    w.firm0 = w.firm.copy()                                      # 처음 직원 (new_year가 인건비를 다시 셀 때, v56)
    w.total = (w.usual + w.fee_usual).sum()
    w.spent = np.zeros(w.n)                                      # 집마다 쓴 돈의 합 (화면의 분위별 영향에 쓴다)
    w.normal = w.demand = w.last_demand = (w.usual * np.where(w.firm < 0, np.where(w.works, pick(w, LOST, LOST_V45), 1), 1) + w.fee_usual).sum() / w.total
    w.debt0, w.pay0 = w.debt.sum(), w.pay.sum()                 # 가계신용 격차의 기준 (money.py)
    w.u_ref, w.fear = None, 0.0                                  # 소비의 경기 반응 (v10)
    basket.setup(w)                                              # 분위마다 품목 몫 (v23)
    stocks.setup(w)                                              # 현금 일부를 주식으로 (v16). 시작 상태는 그대로
    margin.setup(w)                                              # 빚투 계좌 (v26). 시작 상태는 그대로
    self_emp.setup(w)                                            # 가게 주인 집과 가게 (v21). 시작 상태의 소득은 그대로
    dividend.setup(w)                                            # 배당을 나눌 몫 (v24)
    money.risk(w)                                                # 평소 연체 (v61)
    government.start(w)
    if policy.onset != "off":                                    # 평소 실업률은 시작할 때로 잰다 (v63). v60까지는 첫 달이 지난 뒤로 재서, 첫 달에 온 충격으로 는 실업을 평소로 여겼다
        w.jobless = w.works & (w.firm < 0)
        w.u_ref = w.u_norm = self_emp.u_rate(w)
    return w


def habit(w):
    """평소 생활비: 세금·보험료를 뗀 월소득에서 소득 분위별 몫(SHARE)만큼, 빚·월세·학원비를 먼저 낸 나머지 안에서."""
    net = w.pay / 12 * (1 - w.tax_rate) + (w.grant + w.other + basket.voucher(w) + carbon.back(w) if w.policy.welfare != "off" else 0) + education.income(w)   # 에너지바우처를 바꾼 차이도 (v25). 교육 바우처에서 풀린 돈·연말정산 환급 (v29)
    return np.maximum(0.3 * net, np.minimum(SHARE[w.rank] * net, net - w.pay_usual) - w.rent_usual - w.fee_usual)


def retax(w):
    """첫 달 전에 세금, 복지, 최저임금 정책을 바꿨을 때: 세금·보험료와 지원금을 다시 계산하고, 오래 갈 변화로 보고 평소 생활비도
    바로 새 소득에 맞추되, 달라진 폭의 ADJUST(0.48, 최저임금이 올린 집은 MW_ADJUST)만큼만 옮긴다(v48. v45까지는 전부). 나머지는 저축이 달라진다.
    전체 소비의 기준(w.total, w.normal)은 그대로 두어 소비가 달라진 만큼 회사 매출이 달라진다."""
    labor.wages(w)
    if w.policy.welfare != "off":
        welfare.reset(w)
        w.pay = w.market
    else:
        w.pay = w.income + getattr(w, "wage_extra", 0)
    labor.firms(w); tax.setup(w)
    education.reset(w)                                           # 학원비 세액공제·교육 바우처 (v29)
    new = habit(w)
    k = np.where(getattr(w, "mw_gain", 0) > 0, MW_ADJUST, ADJUST)   # 최저임금으로 번 돈이 는 집은 따로 (v53, 지금은 두 값이 같다)
    w.usual = pick(w, w.usual + k * (new - w.usual), new)


def new_year(w):
    """13번째 달(2028년 1월): 법에 이미 적힌 2028년 제도로 바꾼다 (v56, law.py): 국민연금 +0.5%p, 아동수당 11세 미만, 새 근로장려금.
    지원금은 지금 집 상태에서 두 해 제도로 각각 셈한 차이만 더한다(그사이 이사해서 달라진 몫이 섞이지 않게). 회사 인건비는 처음 직원으로 다시 셈한다."""
    names = ("grant", "counted", "grant_ref", "counted_ref")
    now, usual = [getattr(w, k) for k in names], habit(w)
    w.month = 12
    welfare.reset(w)
    old = [getattr(w, k) for k in names]
    w.month = 13
    w.policy = replace(w.policy, pension=w.policy.pension + law.STEP)
    if w.ref is not None and law.on(w.ref):
        w.ref = replace(w.ref, pension=w.ref.pension + law.STEP)
    firm, w.firm = w.firm, w.firm0
    labor.wages(w); welfare.reset(w)
    w.pay = w.market
    labor.firms(w); tax.setup(w)
    w.firm = firm
    for k, a, b in zip(names, now, old):
        setattr(w, k, np.maximum(0, a + getattr(w, k) - b))
    more = ADJUST * (habit(w) - usual)
    w.usual = w.usual + more
    w.law_dip += more.sum() / w.total


def payment(w):
    return w.debt * (money.loan_rate(w) / 1200 + 1 / 360)        # 이자 + 원금 30년 분할. 물가·금융(K4)을 켜면 고정금리 몫은 처음 금리로


def household(w):
    """번 돈에서 빚과 월세를 먼저 내고, 남은 돈으로 학원비와 생활비를 쓴다."""
    money.rescue(w)                                              # 3달 넘게 못 낸 집은 채무조정·개인회생 (v15)
    pay, rent = payment(w), w.rent_usual * w.rent_level[w.region]
    more = money.rate_part(w)                                    # 기준금리가 처음과 달라져 더(덜) 내는 이자 (K4를 끄면 0)
    if w.policy.replan != "off" and w.moved:                     # 집을 사고판 집은 새 원리금을 평소로 삼는다 (v11). v10까지는 산 사람만
        i = np.array(w.moved)                                    # 늘어난 원리금의 절반만큼 덜 쓰고 판 사람은 줄어든 만큼 더 쓰지 않아,
        w.pay_usual[i] = (pay - more)[i]                         # 아무 일 없어도 소비가 2년에 1.7% 줄었다. 전세를 월세로 돌린 집주인도 같다 (v46)
    richer = np.where(w.tenure == OWN, w.rule.richer * (w.price[w.region] - 1), 0)          # 집값이 오르면 조금 더 쓴다
    mood = 1 - np.where(w.worry > 0, w.rule.cut, w.rule.cut / 2) * w.worry + richer
    save = (w.p / w.wn) ** pick(w, 1 - ADJUST, 0.0)              # 물가가 임금보다 더 오르면 그 폭의 ADJUST만큼만 실제로 덜 산다. 나머지는 저축을 줄여 메운다 (v48)
    want = w.usual * w.wn * save * mood * np.where(w.jobless, pick(w, LOST, LOST_V45), 1) - 0.5 * np.maximum(0, pay - more - w.pay_usual) - RATE_CUT * more   # 임금 수준(w.wn, K4)에 맞춰 명목으로 쓴다
    if w.policy.prudence != "off":                               # 소비의 경기 반응 (v10)
        u = self_emp.u_rate(w)                                   # 일을 찾는 가게 전 주인이 평소보다 많은 만큼도 (v35)
        if w.u_ref is None:
            w.u_ref = u
        w.fear += PREC_LAG * ((u - w.u_ref) - w.fear)            # 실업률이 평소보다 얼마나 높은지 천천히 알아챈다
        w.u_ref += SETTLE * (u - w.u_ref)                          # 평소 수준도 천천히 따라간다
        short = np.where(w.jobless, 0, w.pay / 12 * w.wn - w.earn)   # 일하는 사람이 일감이 줄어 덜 번 돈
        want = want * (1 - pick(w, PREC, PREC_V48, 49) / 100 * w.fear) - pick(w, MPC_Y, MPC_Y_V45) * short
    if estate.on(w):                                             # 그해 더(덜) 낼 보유세의 HOLD_CUT만큼 덜(더) 쓴다 (v14, v48)
        want = want - pick(w, HOLD_CUT, 1.0) * w.hold_cut
    want = want + stocks.wealth(w)                               # 주가 평가이익의 일부를 쓴다 (v16)
    want = want + dividend.spend(w)                              # 배당소득세가 바뀌어 더(덜) 받은 배당의 일부 (v24)
    tight = credit.cut(w)
    want = want - tight                                          # 불황에 은행이 대출을 조여 못 빌린 만큼 덜 쓴다 (v50)
    want = np.maximum(want, 0.3 * w.usual) + w.fee + MPC[w.rank] * w.coupon   # 쿠폰의 일부만 새 소비가 된다
    w.net = w.net + money.interest(w)                            # 예금 금리가 달라진 만큼의 이자 (K4)
    t = np.flatnonzero(w.converted & (w.lord >= 0))              # 전세에서 바뀐 월세는 모형 안 집주인이 받는다 (v46). 처음부터 있던 월세는 집주인의 소득에 이미 들어 있다
    np.add.at(w.net, w.lord[t], rent[t])
    stocks.cover(w, None, pay + rent + want - w.net)             # 현금이 모자라면 주식부터 판다 (v16)
    have = w.cash + w.net - pay - rent
    unpaid = np.maximum(0, -have)                                # 못 낸 돈은 빚이 된다
    w.late = np.where(unpaid > 0, w.late + 1, 0)
    spend = np.minimum(want, np.maximum(have, 0))
    w.learn += np.minimum(w.fee, spend)
    w.spent += spend
    w.spent_real += spend / basket.own(w)                        # 그 집 물가로 나눈 실제 양 (v23, 화면의 분위별 소비)
    w.vat_extra = industry.vat_gap(w, spend)                     # 부가세율을 바꿔 더(덜) 걷는 돈 (K5, 정부가 다음 달 센다)
    w.cash = np.maximum(have, 0) - spend
    w.debt = np.maximum(0, w.debt - w.debt / 360) + unpaid
    back = credit.repay(w, tight)                                # 그만큼 빚도 덜 남는다 (v50)
    w.last_demand, w.demand = w.demand, spend.sum() / w.p / w.total   # 실제로 산 양 = 쓴 돈 / 물가 (K4를 끄면 물가 1)
    w.normal += SETTLE * (w.demand - w.normal)                     # 새 매출 수준에 천천히 익숙해진다
    w.flow = (w.net - pay - rent - spend + unpaid).sum() - back


def step(w):
    w.month += 1
    if w.month == 13 and law.on(w.policy) and w.policy.welfare != "off" and w.policy.labor != "off":
        new_year(w)                                              # 2028년에 바뀌는 제도 (v56)
    for v in w.outside:
        v.step(w)
    rumor.step(w); stocks.step(w); company.step(w); foreign.work(w); seasonal.work(w); self_emp.step(w); government.step(w); school.step(w); housing.step(w); estate.step(w); dividend.step(w); household(w); foreign.spend(w); seasonal.spend(w); money.step(w); rate.step(w)
    w.log.append(dict(month=w.month, demand=w.demand * 100, jobless=self_emp.u_rate(w), rate=w.rate,
                      seoul=w.price[0] * 100, rest=w.price[1] * 100, trades=w.trades * w.scale, bust=w.bust * w.scale,
                      crisis=int((w.late >= 3).sum()) * w.scale, fiscal=w.treasury * w.scale * 1e-4, corp=getattr(w, "corp_extra", 0.0) * w.scale * 1e-4, fee=w.fee.sum() / w.kids.sum(), help=w.spent_help * w.scale,
                      output=w.level * 100, jeonse=w.J[0] * 100, jeonse_rest=w.J[1] * 100, reverse=w.reverse, stuck=w.stuck,
                      own=float((w.tenure == OWN).mean() * 100), jeonse_share=float((w.tenure == JEONSE).mean() * 100), gap=w.gap_trades * w.scale, deal=w.deal_sum * w.scale * 1e-4, kepco=w.kepco, kogas=w.kogas, margin=margin.balance(w), mcall=w.mcall, listed=float(w.listed[0]) * w.scale, hold=w.hold_extra * w.scale * 1e-4, kospi=w.kospi * 100, stx=w.stx_extra * w.scale * 1e-4, cpi=w.cpi, overdue=w.overdue, rescued=w.rescued * w.scale, shop=w.shop_level, shut=w.shut_rate, shop_late=w.shop_late, shop_late_v=getattr(w, "shop_late_v", 0.0), fresh=w.fresh_mid + w.fresh_buy, shop_new=w.shop_new * w.scale, co2=w.co2 / carbon.E.sum() * 100, fw=w.fw_n, fw_out=w.fw_out, worried=int((np.abs(w.worry) >= 0.15).sum()) * w.scale, hopeful=int((np.abs(w.hope) >= 0.15).sum()) * w.scale))


def run(homes, months=24, seed=1, policy=None, rule=None, word=None, year=None, outside=()):
    w = build(homes, seed, policy, rule, word, year, outside)
    for _ in range(months):
        step(w)
    return w


def crowd(n, k, seed):
    """소문을 처음 들을 실제 k만 가구를 아무나 고른다. 집 수(n)가 바뀌어도 같은 비율이 듣는다 (전국 약 2,250만 가구)."""
    return np.argsort(dice(seed, 0, 99, np.arange(n)))[:round(k * n / 2250)]


def compare(homes, name, word=None, policy=None, base=None, seeds=range(1, 21), months=24):
    """같은 나라에서 사건 하나만 바꿔 24개월을 비교한다. 나라 20개의 평균."""
    rows = []
    for s in seeds:
        said = None if word is None else (*word[:2], crowd(len(homes["income"]), word[2], s))
        a, b = run(homes, months, s, base).log, run(homes, months, s, policy or base, word=said).log
        d = {k: np.array([y[k] - x[k] for x, y in zip(a, b)]) for k in a[0]}
        big = lambda v: v[np.argmax(np.abs(v))]
        rows.append([big(d["demand"]), big(d["jobless"]), d["seoul"][-1], d["rest"][-1], d["crisis"].max(), big(d["fee"])])
    m = np.mean(rows, 0)
    print(f"{name:<26}{m[0]:>+8.1f}%p{m[1]:>+9.1f}%p{m[2]:>+9.1f}%{m[3]:>+9.1f}%{m[4]:>+9.1f}만{m[5]:>+9.1f}만원")
    return m


if __name__ == "__main__":
    homes, P = load(), Policy
    print("사건 하나만 바꿨을 때, 바꾸지 않은 나라와의 차이 (24개월, 나라 20개 평균)")
    print(f"{'':<26}{'소비 최대':>8}{'실업률 최대':>9}{'서울 집값':>8}{'그 외 집값':>8}{'위기 가구':>8}{'학원비 최대':>8}")
    compare(homes, "집값 오른대 (300만 가구)", ("hope", 0.9, 300))
    compare(homes, "집값 떨어진대 (300만 가구)", ("hope", -0.9, 300))
    compare(homes, "경기 나빠진대 (300만 가구)", ("worry", 0.9, 300))
    compare(homes, " └ 실업급여가 없는 나라", ("worry", 0.9, 300), base=P(benefit=False))
    compare(homes, " └ 1인당 쿠폰 20만원", ("worry", 0.9, 300), policy=P(coupon=20))
    compare(homes, "금리 갑자기 +1%p", policy=P(shock=1, auto_rate=False), base=P(auto_rate=False))
    compare(homes, "금리 갑자기 -1%p", policy=P(shock=-1, auto_rate=False), base=P(auto_rate=False))
    compare(homes, "서울 대출 한도 40→70%", policy=P(ltv=(0.7, 0.7)))
