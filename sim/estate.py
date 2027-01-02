"""주택 공급·전세·다주택자·보유세 (v14). Policy.estate가 "off"면 v13처럼 움직인다(세입자의 집주인은 모두 모형 밖, 전세금은 그대로,
보유세 변화 없음, 입주 물량 손잡이 없음).
"2026"이면:
1. 다주택자: 집주인 중 MULTI(26%)가 세 놓는 집을 더 가진다. 세입자 중 집주인 수의 EXTRA(34%)만큼은 모형 안 다주택자의 집에 산다
   (나머지 세입자의 집주인은 공공임대·법인 등 모형 밖). 다주택자는 세입자의 보증금만큼 돌려줄 빚(w.lease)이 있다.
   다주택자는 세 놓은 집을 팔 수 있고(그 집 세입자는 산 사람이 살던 셋집으로 옮긴다), 돈 있는 집주인은 집을 사서 판 사람에게
   전세를 줄 수 있다(갭투자: 판 사람이 그 집에 전세로 남고, 산 사람은 집값 - 전세금만 현금으로 낸다. v46부터 싼 집은 월세로, 5번). 서울은 10·15 대책의
   토지거래허가구역(실거주 2년)으로 갭투자가 막혀 있다(Policy.gap_ban).
2. 전세: 지역마다 전세금 수준 J. 목표는 월세 수준 × (처음 전환율 / 지금 전환율)^JB. 전환율은 대출금리를 따라간다.
   전세 계약은 2년이라 매달 1/24이 다시 계약한다. 전세금이 오르면 세입자가 더 내고(모자라면 전세대출), 내리면 집주인이 돌려준다.
   다주택자가 돌려줄 현금이 모자라면 빚을 내고, 그 세입자를 '보증금 돌려주기 빠듯한 집'으로 센다.
3. 보유세: 재산세(지방교육세·도시지역분 포함)와 종부세를 집마다 2026년 법(또는 2026-12-02 통과한 개정법)으로 계산한다.
   해마다 1월 1일 공시가격(시세 × REAL) 기준, 재산세는 7월·9월 절반씩, 종부세는 12월에 낸다. 모든 금액은 '2026년 법, 처음 집값'
   으로 낸 세금과의 차이다. 그래서 기준 세계의 첫해는 차이가 0이다. 가계는 그해 더(덜) 낼 세금의 1/12만큼 매달 덜(더) 쓴다.
   보유세가 집값의 1%p만큼 늘면 금리 1%p가 오른 것처럼 살 마음이 줄고 팔 마음이 는다(사용자 비용, B/D).
4. 공급: Policy.supply는 2027년 입주 예정 물량에 대한 변화(0.2 = 20% 더). 늘어난 집은 집값을 정하는 수요-공급 차이(housing.step)에
   더해지고, 지은 집이 쌓인 만큼 월세·전세 목표를 RSUP배로 낮춘다.
5. 전세→월세 (v46, Policy.wolse): 전세금 일부를 월세로 돌리고 나머지만 보증금으로 남긴다. v45까지는 갭투자로 산 집을 언제나
   전세로 놓아서 전세 가구가 24개월에 6% 늘었다(실제는 준다).
   (1) 갭투자로 새로 나온 셋집은 전세금이 싼 집부터 FRESH(69%)만큼 월세로 놓는다. 집을 사는 규칙은 그대로라 집값을 정하는 수요는 안 바뀐다.
   (2) 만기가 된 전세는 SPEED의 확률로 월세가 된다. 그중 TURN(55%)은 세입자가 바뀌는 새 계약이라 전세금 대부분(NEW)을, 나머지는
   갱신이라 일부(KEEP)만 월세로 돌린다. 갱신에는 법정 전환율 상한(연 10%와 기준금리 + 2%p 중 낮은 값)을 둔다.
   돌린 전세금은 집주인이 돌려주고, 새로 생긴 월세는 모형 안 집주인이 받는다(korea.household). 월세에서 전세로 되돌아가는 집은 따로
   세지 않고 SPEED가 그만큼 뺀 순수한 속도다. 속도는 금리에 묶지 않는다(연구마다 방향이 달라서. docs/model_spec.md).

출처
- 2025년 주택소유통계(국가데이터처, 2026-11): 주택 소유 가구 1,296.5만(57.6%), 다주택 가구 337.4만(소유 가구의 26.0%),
  소유 가구당 평균 1.34호, 무주택 953만 A
- 2026년 종부세 고지(재정경제부·국세청, 2026-11-26): 주택분 72.6만명 2.3조. 1세대1주택 23.1만명 3,660억(평균 158.6만원),
  다주택자 43.8만명 9,670억, 법인 5.8만명. 서울이 대상자의 63.2% A
- 종부세법 개정(국회 본회의 2026-12-02): 실거주 1주택 공제 12억→14억(비거주 12억), 14억 이하 1주택 비과세, 공정시장가액비율
  60→70%. 세율·다주택 공제는 2026-08 정부안(2027년 1~2주택 과표 6억 초과 1.3~3.5%, 2028년부터 모두 0.5~5.0%, 다주택 공제
  4억+5억×거주 주택 몫, 2028년 서울 다주택·3주택 이상 공정시장가액비율 80%) A/B. 정부 세수 추계 2027년 +0.8조, 2028년 +1.9조(토지·법인 포함) A
- 서울 재산세 주택분 2026년 7월 1조 9,545억(서울시, 2026-07) A. 재산세율·1주택 특례는 지방세법 A
- 2027년 아파트 입주 예정 전국 21.6만, 서울 1.7만(한국부동산원·부동산R114, 2026-02-27) A
- 서울 아파트 전세가율 50.9%(KB, 2026-01) A. 서울 밖 68%는 어림 D. 시장 전월세전환율 전국 5.3%, 서울 4.7%(국토교통부, 2026-05) A
- 역전세 위험가구 2022-01 25.9% → 2023-04 52.4%(한국은행 금융안정보고서 2023-06), 같은 기간 전세가 약 −20%, 주담대 금리 약 +2.5%p.
  JB는 이 시기 전세가 하락을 맞춘 값 C
- 공동주택 공시가격 현실화율 69%(2020년 수준 동결) B
- 인구주택총조사(국가데이터처) 전체 가구 중 전세 2020년 → 2025년: 전국 15.5% → 13.3%, 서울 25.7% → 21.7% A. 24개월 속도로 고르게 나누면
  전세 가구 서울 −6.4%, 그 외 −5.6%. 계약 신고의 월세 비중(+21.7%p/5년)은 신고제와 1년 계약 때문에 부풀어 쓰지 않았다
- 전국 전월세 거래 중 월세 68.6%(국토교통부, 2026년 1~10월) A
- 서울 아파트 전월세 계약 6개월치(국토교통부 실거래가, 2025-02·05·08·11, 2026-02·08): 전세에서 월세로 바뀐 갱신 2,204건은 전세금의 15%를
  월세로 돌렸다. 싼 집일수록 이 몫이 커서 모형의 서울 전세금 분포에 맞추면 16% B
- 평균 월세·보증금을 전세금과 견주면(한국부동산원, 2026년) 월세로 돌린 몫이 서울 70%, 그 외 84% B
- 싼 집일수록 월세로 더 많이 바뀌었다(Lee·Lee 2026, 서울 계약 310만 건) B
- 갱신 때 법정 전환율 상한: 주택임대차보호법 제7조의2, 시행령 제9조 A
"""
import numpy as np
from base import OWN, JEONSE, RENT, SEOUL, dice, fixed, pick, start
import deal, stocks

MULTI = 0.26                # 집주인 중 다주택 가구 몫 (A)
EXTRA = 0.34                # 집주인 1가구당 더 가진 집 (1.34호 - 1, A)
JR = (0.51, 0.68)           # 전세가율 (서울 A, 그 외 D)
CV = (4.7, 5.3)             # 전월세전환율 % (A)
JB = 1.6                    # 전환율이 오를 때 전세금이 내리는 정도 (C, v14까지 0.8). v43: JB·PASS·JSPEED 27조합 중 전세 백테스트 공부 구간(2004~2015) 오차가 작고
                            # 금리 +2.5%p 실험이 부동산원 주택종합 전세 2022-01→2024-01(서울 −11.4%, 그 외 −10.1%)과 2%p 안에 드는 것 (jeonse_backtest.py grid)
PASS = 0.25                 # 대출금리 1%p 변화 중 전환율로 가는 몫 (v43, C. v14까지 1. 위 JB 설명)
JSPEED = 0.1                # 새 계약 전세금이 목표를 따라가는 속도 (달마다, v43에서 다시 골라도 그대로, C)
RSUP = 2.0                  # 집이 1% 더 있으면 월세·전세 −2% (B, 폭 1~3). 영국 정부가 모은 연구가 집값과 임대료 −2%쯤(영국 주택부 2018, v64에 확인)
REAL = 0.69                 # 공시가격 / 시세 (B). 재산세에 쓴다
TAIL, TAIL_V56 = (1.0, 1.0), (0.8, 0.6)   # 종부세·거래세에 쓸 때 비싼 집 꼬리를 줄이는 제곱 (서울, 그 외). v57: 집값을 조사에 맞추자 줄일 까닭이 없어져 뺐다.
                            # v56까지는 모형 집값을 실물자산 전체로 만들어 비싼 집이 너무 많았고, 2026년 고지에 맞추려고 줄였다 (C)
SPREAD_L, SPREAD_L_V56 = 6.0, 3.0    # 다주택자를 고를 때 자산 순위에 섞는 운 (클수록 자산과 덜 엮인다, D). v57: 키우면 종부세 대상이 고지에, 줄이면 역전세 때 빚내는 집주인이 실제에 가까워 그 가운데
C1, C1_V56 = 0.2, 0.4       # 1주택자 종부세 고령·장기보유 세액공제 평균 몫 (D, 고지 평균세액에 맞춤)
# v61 (Policy.origin): 종부세는 사람마다 매긴다
REAL_TOP = 0.753            # 시세 15억 이상 공동주택의 공시가격 / 시세 (2020년 수준으로 동결, 국토교통부 2022-11-22 A)
SPLIT = 0.515               # 두 사람 넘게 사는 다주택 가구 중 집을 부부가 나눠 가진 몫 (C). 집을 둘 넘게 가진 가구는 337.4만인데 사람은 242.1만 명이다 (주택소유통계 2025 A)
JOINT = 0.255               # 두 사람 넘게 사는 1주택 가구 중 공동명의인 몫 (C). 집 가진 사람이 모두 1,630.6만 명이 되게 (같은 통계 A)
TREND = 0.024              # 전망 경로의 연 물가 상승률 (money.CPI0)
GROW = (0.053, 0.014)       # 최근 2년 전세금 연 상승률 (서울, 그 외). 부동산원 주택종합 전세지수 2024-10→2026-10 (A, v43. v14까지 5%·2% D)
DONE = (17197, 216323 - 17197)   # 2027년 아파트 입주 예정 (가구, A)
# 전세→월세 (v46, 위 5번)
FRESH = 0.686               # 갭투자로 새로 나온 셋집 중 월세로 놓는 몫 (숫자는 전국 전월세 거래의 월세 몫 A, 갭투자 집에 그대로 쓰는 건 C)
SPEED = {"2026": (0.035, 0.060), "slow": (0.0135, 0.029)}   # 만기가 된 전세가 월세로 바뀔 확률 (서울, 그 외, C). 24개월 뒤 전세 가구가 총조사의
                            # 전세 '비중' 속도(서울 −6.4%, 그 외 −5.6%)만큼, slow는 전세 가구 '수' 속도(−4.5%, −2.6%)만큼 줄게 맞춤 (estate_check.py 4)
SPEED_V56 = {"2026": (0.037, 0.069), "slow": (0.0155, 0.037)}
TURN, TURN_V60 = 0.55, 0.5  # 그중 세입자가 바뀌는 새 계약의 몫 (v64, B, 폭 0.45~0.65). 서울 아파트 전월세 신고에서 갱신이 아닌 계약은 2025년 62%, 2026년 55%(data/api/apt_rent_monthly.csv, A). 서울 밖은 서울에서 옮김. v60까지 0.5 (D)
NEW = (0.70, 0.84)          # 새 계약에서 전세금 중 월세로 돌리는 몫 (서울, 그 외, B)
KEEP = 0.16                 # 갱신에서 전세금 중 월세로 돌리는 몫 (서울 B, 그 외는 서울에서 옮긴 C)
# 종부세 세율표: (과표 구간 끝 만원, 세율)
T26 = ((30000, .005), (60000, .007), (120000, .010), (250000, .013), (500000, .015), (940000, .020), (np.inf, .027))
T26M = ((30000, .005), (60000, .007), (120000, .010), (250000, .020), (500000, .030), (940000, .040), (np.inf, .050))   # 3주택 이상
T27 = ((30000, .005), (60000, .007), (120000, .013), (250000, .015), (500000, .020), (940000, .027), (np.inf, .035))
T28 = T26M[:2] + ((120000, .013),) + T26M[3:]
JONGBU = ("2026", "2027", "none")


def on(w):
    return w.policy.estate != "off"


def setup(w):
    """housing.setup, rate.setup 다음에 부른다."""
    n = w.n
    w.lord = np.full(n, -1)                       # 세입자의 집주인 (모형 안 다주택자, -1은 모형 밖)
    w.units = np.zeros(n, int)                    # 세 놓은 집 수
    w.unit_value = np.zeros(n)                    # 세입자가 사는 집의 값 (처음 집값 기준, 모형 안 집주인일 때만)
    w.lease = np.zeros(n)                         # 다주택자가 돌려줄 보증금
    w.J = np.ones(2)                              # 전세금 수준
    # 전세금 / J (계약할 때). 지금 계약들은 0~24개월 전에 맺어 그때 전세금이 지금보다 GROW만큼 쌌다
    w.jbase = w.deposit * (1 + np.array(GROW)[w.region]) ** (dice(7, 0, 143, w.ids) * 2) if on(w) else w.deposit.copy()
    w.supply_extra, w.built, w.built_step = np.zeros(2), np.zeros(2), np.zeros(2)
    w.hold_extra = w.hold_gap = w.tax_flow = 0.0
    w.reverse = w.stuck = 0.0
    w.converted = np.zeros(n, bool)               # 전세에서 바뀐 월세에 사는 집 (v46)
    w.dtau = np.zeros(2)                          # 집 한 채 살 때 보유세 차이 (집값 대비, 연)
    w.dtau_add = np.zeros(2)                      # 다주택자가 집을 하나 더 가질 때 보유세 차이 (다주택자 평균, 집값 대비, 연)
    w.dtau_i = np.zeros(n)                        # 집마다 보유세 차이 (집값 대비, 연)
    w.hold_cut = np.zeros(n)                      # 그해 더 낼 보유세 / 12 (가계가 덜 쓰는 몫)
    w.gap_trades = w.unit_sales = 0
    if not on(w):
        return
    for k in range(2):
        own = np.flatnonzero((w.tenure == OWN) & (w.region == k))
        ren = np.flatnonzero((w.tenure != OWN) & (w.region == k))
        score = np.log(w.asset[own]) + start(w, SPREAD_L, SPREAD_L_V56) * (dice(7, 0, 140, own) - 0.5) * 2
        lords = own[np.argsort(-score, kind="stable")[:round(MULTI * len(own))]]
        t = ren[np.argsort(dice(7, 0, 141, ren), kind="stable")[:min(len(ren), round(EXTRA * len(own)))]]
        first = min(len(lords), len(t))
        w.lord[t[:first]] = lords[:first]
        cum = np.cumsum(w.asset[lords])
        rest = t[first:]
        w.lord[rest] = lords[np.minimum(np.searchsorted(cum, dice(7, 0, 142, rest) * cum[-1]), len(lords) - 1)]
    t = np.flatnonzero(w.lord >= 0)
    jr, cv = np.array(JR)[w.region[t]], np.array(CV)[w.region[t]]
    w.unit_value[t] = (w.deposit[t] + 12 * w.rent_usual[t] / (cv / 100)) / jr
    w.units = np.bincount(w.lord[t], minlength=n)
    w.lease = np.bincount(w.lord[t], weights=w.deposit[t], minlength=n)
    w.mid = [float(np.median(w.value[(w.tenure == OWN) & (w.region == k)])) for k in range(2)]
    reset(w)


def reset(w):
    """첫 달 전에 정책을 바꿨을 때 (lab.py): 입주 물량과 그해 보유세를 다시 정한다."""
    if not on(w):
        return
    owners = np.array([((w.tenure == OWN) & (w.region == k)).sum() for k in range(2)]) * 1e4 * w.scale   # 실제 집주인 가구
    homes = np.array([(w.region == k).sum() for k in range(2)]) * 1e4 * w.scale
    w.supply_extra = w.policy.supply * np.array(DONE) / owners / 12   # housing.step의 수요-공급 차이에 더한다 (집주인 수 대비, 매달)
    w.built_step = w.policy.supply * np.array(DONE) / homes / 12      # 지은 집이 전체 집에서 차지하는 몫 (매달)
    w.T0 = taxes(w, "2026", np.ones(2), 1, False)                     # 2026년 법, 처음 집값
    year(w)


def bands(base, table):
    out, low = np.zeros_like(base), 0.0
    for top, r in table:
        out += r * np.clip(base - low, 0, top - low)
        low = top
    return out


def taxes(w, law, price, yr, knob=True):
    """집마다 한 해 보유세 (재산세, 종부세), 만원. price는 공시가격을 정할 때의 집값 수준, yr은 1(2027년) 또는 2(2028년)."""
    own = np.where(w.tenure == OWN, w.value * price[w.region], 0.0)
    t = np.flatnonzero(w.lord >= 0)
    unit = w.unit_value[t] * price[w.region[t]]
    rent_total = np.bincount(w.lord[t], weights=unit, minlength=w.n)
    homes = (own > 0) + w.units
    # 재산세: 과표 = 공시가격 × 공정시장가액비율. 1주택은 특례 비율(43~45%), 공시 9억 이하면 특례 세율
    g = official(w, own) if fixed(w) else gong(w, own, price)
    one = homes == 1
    ratio = np.where(one, np.select([g <= 30000, g <= 60000], [0.43, 0.44], 0.45), 0.60)
    b = g * ratio
    std = bands(b, ((6000, .001), (15000, .0015), (30000, .0025), (np.inf, .004)))
    low = bands(b, ((6000, .0005), (15000, .001), (30000, .002), (np.inf, .0035)))
    prop = np.where(one & (g <= 90000), low, std) * 1.2 + 0.0014 * b
    bu = official(w, unit) * 0.60                 # 세 놓은 집은 싼 집이라 꼬리를 줄이지 않는다
    prop = prop + np.bincount(w.lord[t], weights=bands(bu, ((6000, .001), (15000, .0015), (30000, .0025), (np.inf, .004))) * 1.2 + 0.0014 * bu, minlength=w.n)
    prop = prop * (homes > 0)
    if fixed(w):
        jong = persons(w, law, price, yr)[0]
        return (prop * w.policy.prop_x, jong * w.policy.jongbu_x) if knob else (prop, jong)
    # 종부세: v60까지는 집 단위로 집값 합계
    G = gong(w, own + rent_total, price)
    multi = homes >= 2
    if law == "none":
        jong = np.zeros(w.n)
    elif law == "2026":
        base = np.where(multi, G - 90000, G - 120000).clip(0) * 0.60
        jong = np.where(homes >= 3, bands(base, T26M), bands(base, T26))
    else:                                         # 2026-12-02 개정
        share = np.divide(own, own + rent_total, out=np.zeros(w.n), where=own + rent_total > 0)
        lived = (own > 0) & ~multi
        one_base = np.where(G <= 140000, 0, G - np.where(lived, 140000, 120000))
        heavy = (homes >= 3) | (multi & (w.region == SEOUL))
        fair = np.where(heavy & (yr >= 2), 0.80, 0.70)
        base = np.where(multi, G - 40000 - 50000 * share, one_base).clip(0) * fair
        jong = bands(base, T28) if yr >= 2 else np.where(homes >= 3, bands(base, T26M), bands(base, T27))
    if law != "none":
        jong = np.maximum(0, jong - 0.0024 * base) * np.where(multi, 1, 1 - start(w, C1, C1_V56)) * (homes > 0)
    if knob:
        return prop * w.policy.prop_x, jong * w.policy.jongbu_x
    return prop, jong


def persons(w, law, price, yr):
    """종부세를 사람마다 셈해 집마다 더한다 (v61): (세액, 내는 사람 수). 다주택 가구의 SPLIT은 세 놓은 집을 부부가 나눠 갖고(집 수의 절반까지), 1주택 가구의 JOINT는 공동명의다.
    공동명의 1주택은 1세대1주택 특례와 '9억씩 따로' 중 덜 내는 쪽을 고른다. 2027년 법의 다주택 공제는 사는 집을 가진 사람만 9억(4억 + 5억 × 사는 집의 몫), 배우자는 4억이다."""
    own = np.where(w.tenure == OWN, w.value * price[w.region], 0.0)
    t = np.flatnonzero(w.lord >= 0)
    let = np.bincount(w.lord[t], weights=official(w, w.unit_value[t] * price[w.region[t]]), minlength=w.n)
    own = official(w, own)
    homes = (own > 0) + w.units
    pair = (w.size > 0) & (dice(7, 0, 144, w.ids) < np.where(homes >= 2, SPLIT, JOINT))
    nb = np.where(pair & (homes >= 2), homes // 2, 0)            # 배우자 몫의 집 수
    Gb = np.divide(let * nb, w.units, out=np.zeros(w.n), where=w.units > 0)
    Ga, na = own + let - Gb, homes - nb
    sole = homes == 1                                            # 1세대1주택
    a = bill(w, law, yr, Ga, na, own, sole & (own > 0))
    b = bill(w, law, yr, Gb, nb, np.zeros(w.n), np.zeros(w.n, bool))
    half = bill(w, law, yr, Ga / 2, na, own / 2, np.zeros(w.n, bool))
    each = sole & pair & (2 * half < a)
    a, b = np.where(each, half, a), np.where(each, half, b)
    return (a + b) * (homes > 0), ((a > 0) * 1 + (b > 0)) * (homes > 0)


def bill(w, law, yr, G, n, lived, sole):
    """한 사람의 종부세: 공시가격 합 G, 집 수 n, 그중 사는 집의 값 lived, 1세대1주택인가 sole."""
    if law == "none":
        return np.zeros(w.n)
    if law == "2026":
        base = np.maximum(0, G - np.where(sole, 120000, 90000)) * 0.60
        tax = np.where(n >= 3, bands(base, T26M), bands(base, T26))
    else:                                                        # 2026-12-02 개정
        share = np.divide(lived, G, out=np.zeros(w.n), where=G > 0)
        heavy = (n >= 3) | ((n >= 2) & (w.region == SEOUL))
        base = np.maximum(0, G - np.where(sole, 140000, 40000 + 50000 * share)) * np.where(heavy & (yr >= 2), 0.80, 0.70)
        tax = bands(base, T28) if yr >= 2 else np.where(n >= 3, bands(base, T26M), bands(base, T27))
    return np.maximum(0, tax - 0.0024 * base) * np.where(sole, 1 - start(w, C1, C1_V56), 1)


def official(w, v):
    """공시가격 = 시세 × REAL. v61부터 시세 15억 이상은 REAL_TOP."""
    return v * (np.where(v >= 150000, REAL_TOP, REAL) if fixed(w) else REAL)


def gong(w, v, price):
    """종부세용 공시가격: 중간값은 REAL, 꼬리는 TAIL제곱으로 줄인다 (v57부터 1이라 줄이지 않는다)."""
    m = np.array(w.mid)[w.region] * price[w.region]
    return REAL * m * (np.maximum(v, 0) / m) ** np.array(start(w, TAIL, TAIL_V56))[w.region]


def year(w):
    """해가 바뀔 때(첫 달 전, 12번째 달 뒤): 그해 보유세와 그 차이를 정한다. 공시가격은 그때 집값."""
    yr = 1 if w.month < 12 else 2
    price = w.price.copy()
    pol = taxes(w, w.policy.jongbu, price, yr)
    law26 = taxes(w, "2026", price, yr, False)
    w.hold_year = pol[0] + pol[1]                                 # 보유세 (w.tax_year는 소득세라 이름을 나눔, v32)
    w.tax_gap = w.hold_year - (law26[0] + law26[1])               # 법을 바꿔 생긴 몫
    r = w.ref
    w.tax_split = pol, law26 if r is None or r.jongbu == "2026" else taxes(w, r.jongbu, price, yr, False)   # 정책, 기준 세계의 법 (v56)
    worth = np.where(w.tenure == OWN, w.value * price[w.region], 0.0) + np.bincount(w.lord[w.lord >= 0], weights=(w.unit_value * price[w.region])[w.lord >= 0], minlength=w.n)
    w.dtau_i = np.divide(w.tax_gap, worth, out=np.zeros(w.n), where=worth > 0)
    for k in range(2):                            # 한 채만 가진 집주인의 평균 (집 한 채를 사려는 세입자가 보는 값)
        one = (w.tenure == OWN) & (w.region == k) & (w.units == 0)
        w.dtau[k] = w.tax_gap[one].sum() / max(worth[one].sum(), 1e-9)
        many = (w.region == k) & (w.units > 0)
        w.dtau_add[k] = w.tax_gap[many].sum() / max(worth[many].sum(), 1e-9)
    w.hold_cut = (w.hold_year - (w.T0[0] + w.T0[1])) / 12


def pay(w):
    """이번 달 낼 보유세: (2026년 법·처음 집값과의 차이, 그중 기준 세계의 법과 다른 몫). 재산세 7·9월, 종부세 12월."""
    m = w.month % 12
    (p, j), (p0, j0) = w.tax_split
    if m in (7, 9):
        return 0.5 * (p - w.T0[0]), 0.5 * (p - p0)
    if m == 0:
        return j - w.T0[1], j - j0
    return None, None


def step(w):
    """housing.step 다음, 가계보다 먼저. 전세 재계약과 보유세."""
    w.tax_flow = 0.0
    w.hold_extra = w.hold_gap = 0.0
    if not on(w):
        return
    # 전세금 수준
    cv = np.array(CV) + PASS * (w.loan_rate - w.jl0)
    w.built += w.built_step
    w.J += JSPEED * (rent_goal(w) * (np.array(CV) / cv) ** JB - w.J)
    # 재계약 (전세, 매달 1/24)
    i = np.flatnonzero((w.tenure == JEONSE) & (dice(w.seed, w.month, 150, w.ids) < 1 / 24))
    new = w.jbase[i] * w.J[w.region[i]]
    # 역전세: 새 전세금이 2년 전 계약보다 낮은 재계약의 몫. 모형 금액은 전망대로 오르는 경로에 견준 값이라, 실제 돈으로는
    # 2년 전 계약이 그동안의 물가(TREND)만큼 덜 오른 것으로 보고 비교한다
    w.reverse = float((new * (1 + TREND) ** 2 < w.deposit[i]).mean() * 100) if len(i) else 0.0
    swap = renew(w, i, new, cv) if w.policy.wolse != "off" else 0.0
    diff = new - w.deposit[i]
    up = diff > 0
    # 오르면: 세입자가 현금으로, 모자라면 전세대출
    a = i[up]
    stocks.cover(w, a, diff[up])                   # 주식이 있으면 먼저 판다 (v16)
    borrow = np.maximum(0, diff[up] - w.cash[a])
    w.cash[a] += borrow - diff[up]
    w.debt[a] += borrow
    w.bank_flow += borrow.sum()
    # 내리면: 집주인이 돌려준다
    d = i[~up]
    w.cash[d] -= diff[~up]
    w.deposit[i] = new
    w.deposit_flow -= diff.sum()
    inside = w.lord[i] >= 0
    lords, back = w.lord[i][inside], diff[inside]
    np.add.at(w.lease, lords, back)
    np.add.at(w.cash, lords, back)                 # 받은 전세금은 현금으로, 돌려줄 때는 현금에서
    w.stuck = float((w.cash[lords] < 0).sum() * w.scale)     # 돌려줄 현금이 모자라 빚을 낸 집주인의 세입자 (만 가구)
    w.debt0 += min(owe(w, lords), swap)            # 전세금이 은행 빚으로 바뀐 것뿐이라 가계신용 격차(money.want)의 기준도 같이 올린다 (v46, D)
    # 보유세
    if w.month == 13:
        year(w)
    extra, gap = pay(w)
    if extra is not None:
        stocks.cover(w, None, extra)
        short = np.maximum(0, extra - np.maximum(w.cash, 0))     # 현금이 모자라면 나머지는 빚
        w.debt += short
        w.bank_flow += short.sum()
        w.cash += short - extra
        w.tax_flow = float(extra.sum())
        w.hold_extra, w.hold_gap = float(extra.sum()), float(gap.sum())


def to_rent(w, t, full, part, annual):
    """셋집 t를 전세에서 월세로 바꾼다 (v46). 전세금 full 중 part만큼을 연 annual%의 월세로 돌리고, 남는 보증금을 돌려준다."""
    w.rent_usual[t] = full * part * annual / 1200 / w.rent_level[w.region[t]]     # 가계가 지역 월세 수준을 곱하므로 미리 나눈다
    w.tenure[t], w.converted[t] = RENT, True
    return full * (1 - part)


def renew(w, i, new, cv):
    """만기가 된 전세 i 중 SPEED만큼을 월세로 바꾸고, 그 집의 새 보증금(new)을 낮춘다 (v46). 모형 안 집주인이 월세로 돌린 전세금의 합을 돌려준다."""
    take = np.flatnonzero((dice(w.seed, w.month, 250, i) < np.array(start(w, SPEED, SPEED_V56)[w.policy.wolse])[w.region[i]]) & (new >= 1))     # 1만원 미만은 계산 찌꺼기라 브라우저와 파이썬이 다를 수 있다
    t = i[take]
    k = w.region[t]
    turn = dice(w.seed, w.month, 253, t) < pick(w, TURN, TURN_V60, 64)    # 세입자가 바뀌는 새 계약. 아니면 갱신이라 법정 상한이 있다
    full = new[take]
    new[take] = to_rent(w, t, full, np.where(turn, np.array(NEW)[k], KEEP), np.where(turn, cv[k], np.minimum(cv[k], min(10.0, w.rate + 2.0))))
    inside = w.lord[t] >= 0
    w.moved += w.lord[t][inside].tolist()          # 집주인은 늘어난 원리금을 새 월세로 내므로 그 원리금을 평소로 삼는다 (v11과 같은 규칙)
    return float((full - new[take])[inside].sum())


def let(w, k, s):
    """갭투자로 새로 나온 셋집 s 중 전세금이 싼 집부터 FRESH만큼을 월세로 놓는다 (v46). 집주인은 덜 받는 보증금만큼 돈을 더 댄다."""
    s = s[w.deposit[s] >= 1]                       # 전세금을 못 낸(0) 집은 그대로 둔다. 1만원 미만은 계산 찌꺼기
    s = s[np.argsort(w.deposit[s], kind="stable")][:int(FRESH * len(s) + dice(w.seed, w.month, 254, k))]
    full, L = w.deposit[s], w.lord[s]
    w.deposit[s] = to_rent(w, s, full, NEW[k], CV[k] + PASS * (w.loan_rate - w.jl0))
    w.jbase[s] = w.deposit[s] / w.J[k]
    back = full - w.deposit[s]
    w.cash[s] += back
    np.add.at(w.cash, L, -back)
    np.add.at(w.lease, L, -back)
    w.deposit_flow += back.sum()
    w.debt0 += owe(w, L)
    w.moved += L.tolist()


def anchor(w):
    """밖의 변수(백테스트의 실제 금리·가격수준)를 넣은 다음에 부른다. 월세·전세 목표는 출발할 때의 집값·대출금리에 견준다.
    전에는 2026년 대출금리(5.51%)와 집값 1에 견줘서, 금리가 낮던 해를 백테스트하면 출발하자마자 전세가 수십 % 뛰었다 (v43).
    보통 실험(2026년 출발)에서는 둘이 같아 결과가 그대로다."""
    w.jp0, w.jl0 = w.price.copy(), w.loan_rate


def rent_goal(w):
    """월세·전세가 따라가는 목표 (출발 = 1): 집값의 0.5제곱, 대출금리의 0.2제곱, 쌓인 입주 물량."""
    return (w.price / w.jp0) ** 0.5 * (w.loan_rate / w.jl0) ** 0.2 * (1 - RSUP * w.built)


def owe(w, who):
    """현금이 모자란 집은 모자란 만큼 빚을 낸다 (보증금을 돌려줄 때). 낸 빚의 합을 돌려준다."""
    who = np.unique(np.atleast_1d(who))
    stocks.cover(w, who)
    short = np.maximum(0, -w.cash[who])
    w.debt[who] += short
    w.cash[who] += short
    w.bank_flow += short.sum()
    return float(short.sum())


def sell_unit(w, j, t, v, loan):
    """세입자 j가 다주택자 L이 t에게 세 놓은 집을 v에 산다. t는 j가 살던 셋집으로 옮기고 보증금·계약은 그대로 가져간다."""
    L, lj, dt, dj = w.lord[t], w.lord[j], w.deposit[t], w.deposit[j]
    w.cash[j] += dj + loan - v
    w.debt[j] += loan
    w.bank_flow += loan
    w.cash[L] += v - dt                          # 판 돈에서 t의 보증금을 돌려준다
    w.lease[L] -= dt
    w.units[L] -= 1
    w.value[j] = w.unit_value[t]
    w.basis[j], w.got[j] = v, w.month                             # 산 값과 산 달 (v22)
    if j == t:                                   # 사는 집을 그대로 산다
        w.deposit_flow += dt
    else:
        if lj >= 0:                              # j의 집주인은 j의 보증금을 돌려주고 t의 보증금을 받는다
            w.cash[lj] += dt - dj
            w.lease[lj] += dt - dj
        w.deposit_flow += dj
        w.lord[t], w.unit_value[t] = lj, w.unit_value[j]
        w.ubasis[t], w.ugot[t] = w.ubasis[j], w.ugot[j]
        w.adj[t], w.adj[j] = w.adj[j], w.adj[t]                  # 집과 함께 옮긴다 (v22)
        w.jbase[t] = dt / w.J[w.region[t]]
    w.lord[j], w.unit_value[j] = -1, 0.0
    w.ubasis[j] = 0.0
    w.deposit[j] = 0.0
    w.tenure[j], w.rent_usual[j], w.first[j], w.converted[j] = OWN, 0.0, False, False
    owe(w, [L] + ([lj] if lj >= 0 and j != t else []))
    w.moved += [j]
    w.trades += 1
    w.unit_sales += 1


def gap(w, k, seller, worth, stock):
    """갭투자: 이번 달 팔리지 않은 집을 돈 있는 집주인이 사서 판 사람에게 전세를 준다. 사려는 마음은 세입자와 같은 규칙에
    Rule.gap을 곱한다. 사려는 사람이 살 수 있는 집의 몫을 돌려준다 (집값을 정하는 수요에 더한다)."""
    r = w.rule
    if not on(w) or (k == SEOUL and w.policy.gap_ban):
        return 0.0
    jr = JR[k]
    mood = np.exp(r.hope * w.hope - r.fear * np.maximum(w.worry, 0) - r.rate * (w.loan_rate - 5.51 + 100 * w.dtau_add[k]))
    inv = np.flatnonzero((w.tenure == OWN) & (w.region == k) & ~w.jobless & (w.late == 0) & (dice(w.seed, w.month, 33, w.ids) < r.gap * mood * w.price[k] ** -r.pull))
    if len(inv) == 0:
        return 0.0
    power = 0.9 * (w.cash[inv] + stocks.value(w)[inv])
    able = float(np.searchsorted(stock, power / (1 - jr), side="right").sum() / len(stock))
    free, sold = np.ones(len(inv), bool), []
    for s, v in zip(seller, worth):
        dep = min(jr * v, max(0.0, v - min(w.debt[s], v) + w.cash[s]))     # 판 사람이 낼 수 있는 전세금 (현금이 모자란 달이면 0, housing.swap과 같다)
        ok = np.flatnonzero(free & (power >= v - dep + deal.acq_more(w, v, inv, s)) & (inv != s))   # 취득세를 더 내야 하면 (v22)
        if len(ok) == 0:
            continue
        x = ok[np.argmin(power[ok])]
        free[x] = False
        I = inv[x]
        deal.trade(w, I, s, v, s, 2)             # 거래세 (v22)
        repay = min(w.debt[s], v)
        w.cash[s] += v - repay - dep
        w.debt[s] -= repay
        w.bank_flow -= repay
        w.cash[I] += dep - v
        stocks.cover(w, I)                       # 모자란 돈은 바로 주식을 팔아 채운다 (v16). 안 그러면 같은 달 I가 파는 쪽이 될 때 현금이 음수
        w.lease[I] += dep
        w.units[I] += 1
        w.unit_value[s], w.value[s] = w.value[s], 0.0
        w.ubasis[s], w.ugot[s], w.basis[s] = v, w.month, 0.0      # 산 값과 산 달 (v22)
        w.tenure[s], w.deposit[s], w.lord[s] = JEONSE, dep, I
        w.jbase[s] = dep / w.J[k]
        w.deposit_flow -= dep
        w.late[s] = 0
        sold += [s]
        w.trades += 1
        w.gap_trades += 1
    w.moved += sold
    if w.policy.wolse != "off" and sold:
        let(w, k, np.array(sold))
    return able
