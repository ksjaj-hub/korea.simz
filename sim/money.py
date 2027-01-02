"""물가·금리·금융(K4): 물가와 임금이 경기와 인건비에 반응하고, 중앙은행은 실제 자료로 추정한 규칙으로 금리를 정한다.

Policy.money가 "off"면 v7처럼 움직인다(물가 없음, 중앙은행은 예전 규칙 0.5·0.1, 대출은 모두 변동금리, 예금 이자 변화 없음).
"2026"이면:
1. 물가: 모형의 금액은 '2026년 전망대로 오르는 경로'에 견준 값이다. 그래서 물가 p와 임금 wn은 전망 경로보다 얼마나 더(덜) 올랐나를 뜻하고, 처음엔 1이다.
   이번 달 물가 상승률(연율, 전망 대비) = 기대 + KAPPA × 경기 격차(%) - FX × 환율 경로 + 인건비 전가.
   - 경기 격차: 회사 매출 수준(가계·정부·그 밖 수요)이 평소보다 몇 % 많나.
   - 환율 경로: 기준금리가 오르면 원화 값이 올라 수입품이 싸진다. 금리 차이를 반년에 걸쳐 따라간다 (K5에서 수출입과 함께 제대로 넣는다).
   - 인건비 전가: 최저임금·회사 부담 보험료로 오른 인건비의 PASS(labor.py)를 1년에 걸쳐 값에 얹는다.
   - 기대: 지난 1년 물가가 전망보다 높았던 만큼의 ADAPT. 한국의 기대 인플레이션은 목표 근처에 묶여 있어 작게 둔다 (B−).
2. 임금: 기대 물가만큼 따라 오른다 (D). 그래서 물가가 갑자기 오르면 실질 임금이 잠깐 줄어든다.
   가계는 명목 소득(임금 수준)에 맞춰 쓰고, 회사의 실제 매출은 그 돈을 물가로 나눈 만큼이다.
3. 중앙은행(테일러 준칙): 분기마다 목표 금리 = 처음 금리 + 1.38 × (물가 - 전망) + 0.89 × 경기 격차 + 0.18 × 가계신용 격차,
   실제 금리는 지난 금리의 92%와 목표의 8%를 섞은 값을 0.25%p 단위로 반올림한다. 허준영·오형석(2024) 베이지안 추정 A/B.
   투자(v54, Policy.invest): 생산이 평소보다 credit.CALM(1%) 넘게 적으면 더 적은 1%마다 설비투자가 GEAR% 준다(v63). 건설과 지식재산 투자는 안 준다. 투자 전체로는 1.6%다.
   v54~v62는 모든 투자가 SLUMP%씩 줄었고(건설 일자리도 줄었다), v53까지는 불황에도 금리만 내려가 투자가 오히려 조금 늘었다.
   투자가 줄면 생산이 더 줄어 투자도 더 준다(투자는 생산의 19%라 한없이 커지지는 않는다). 생산이 평소보다 많을 때 투자를 더 하는 쪽은 넣지 않았다.
4. 금융:
   - 대출의 FIXED는 고정금리라 처음 금리로 낸다. 나머지는 기준금리를 바로 따라간다.
   - 예금 이자: 기준금리가 처음보다 오르면 현금에 그 차이만큼 이자가 더 붙는다. 반년에 걸쳐 따라간다 (D).
   - 연체율: 이번 달 원리금을 못 낸 집의 빚 / 전체 빚. 불황에 은행이 가계 대출을 줄이는 반응은 credit.py에 있다 (v50).
   - 채무조정·개인회생(v15, Policy.calib): 집이 없는 집이 3달 넘게 못 내면(신용회복위원회 개인워크아웃은 연체 90일부터) 갚을 수 있는 만큼만
     빚으로 남기고 나머지는 은행이 지운다(w.written). 갚을 수 있는 만큼 = (평소 세후 월소득 - 월세 - 생계비) × PLAN달. 개인회생처럼
     생계비는 기준중위소득의 LIVING, 3년(36달) 동안 남는 돈을 갚는다. 집이 있는 집은 지금처럼 3달이면 집을 판다(housing.py).
     v14까지는 갚을 길이 없는 빚(시작부터 원리금이 소득보다 큰 집)이 계속 연체로 남고 못 낸 돈이 빚에 쌓여 연체율이 2.2%였다.

출처
- 소비자물가 2026년 11월 2.7%, 근원 2.9% (국가데이터처, 보도 2026-12-02) A. 한국은행 전망 2026년 2.7%, 2027년 2.4% (2026-11-26) A
- 기준금리 3.25% (2026-11-26 인상) A
- 필립스 곡선 기울기(연 물가 변화 / 전년 GDP 격차) 한국 1988~2003 0.54, 2004~2020 0.06 (자본시장연구원 연구보고서 24-05) B
- 기준금리 1%p 변화의 효과: 1년 성장률 0.27%p (한국은행 통화신용정책보고서 2025-09), 물가 0.1%p (같은 보고서), 0.25%p에 물가 0.1%p (총재 발언 2022-05) B
- 테일러 준칙: 물가 1.38, 성장 격차 0.89, 평활 0.92, 가계신용/GDP 격차 0.18 (허준영·오형석, KDI Journal of Economic Policy 46(1), 2024, 2000~2021 분기) B
- 은행 가계대출 고정금리 비중(잔액) 42.7% (한국은행, 보도 2026-10-11) A
- 신규 저축성수신금리 3.62%, 주담대 4.98% (2026-10, 한국은행 가중평균금리) A
- 가계대출 연체율 은행 0.45% (2026-05 말, 금융위), 금융권 전체 0.98% (2026-2분기, 한국은행 금융안정 상황) A
- 개인회생 신청 2025년 14만 9,147건(역대 최다, 법원행정처 자료, 서울신문 2026-08-10) A. 신용회복위원회 채무조정 신청 2024년 19만 5,032명,
  2025년 상반기 10만 3,317명(신복위 자료, 파이낸셜뉴스 2025-07-14) A. 개인회생은 3년 동안 소득에서 생계비를 뺀 돈을 갚는다 A
- 가계 금융부채 평균 7,009만, 처분가능소득 6,152만 (2026 가계금융복지조사) A
"""
import numpy as np
import basket, carbon, commodity, corp, credit, industry, oil, self_emp, squeeze
from base import OWN, dice, fixed, pick

CPI0 = 2.4                       # 기준 경로의 물가 상승률 (2027년 한국은행 전망, %)
KAPPA, KAPPA_V45 = 0.25, 0.5     # 경기 격차 1%가 1년 동안 물가를 몇 %p 올리나 (v48, B−, 폭 0.06~0.54). 2004년부터 관계가 약해졌다: 1988~2003년 0.54, 2004~2020년 0.06(아래 자본시장연구원),
                                 # 이번에 잰 값 0.14(±0.16)와 0.44(±0.23)의 가운데쯤. v45까지 0.5 (C, 금리 1%p의 물가 효과에 맞춤)
KAPPA_V8 = 0.2                   # 산업(K5)을 끄면 쓰는 v8 값 (그때는 환율 경로 FX가 따로 있다)
FX = 0.25                        # 기준금리 1%p가 환율을 거쳐 물가 상승률을 몇 %p 낮추나. 금리 1%p의 1년 물가 효과 0.1~0.4%p에 맞춤 (C, money_check.py)
INVEST = 1.0                     # 실질금리 1%p가 투자·그 밖 수요(GDP의 32%)를 몇 % 줄이나. 금리 1%p의 1년 성장률 효과 0.27%p에 맞춤 (C, money_check.py)
SLUMP = 1.5                      # 생산이 credit.CALM보다 1% 더 적을 때마다 투자가 몇 % 주나 (v54, B−, 폭 0.8~2.9). 1993~2023년에 그랬던 분기로 재면 외환위기와 코로나를 뺄 때 1.46(90% 폭 1.27~1.96),
                                 # 외환위기만 2.87, 카드 사태 1.02, 금융위기 1.35, 코로나 0.79 (invest_check.py). 투자가 먼저 줄어 생산이 준 몫도 섞여 있다
SLUMP_LAG = 1 / 3                # 한 달에 따라가는 몫 (D). 실제로는 생산과 같은 분기에 줄었다
GEAR = 5.2                       # 생산이 credit.CALM보다 1% 더 적을 때마다 설비투자가 몇 % 주나 (v63, B−, 폭 1.3~6.1). 1995~2026년에서 외환위기와 코로나를 빼면 5.16(90% 폭 4.44~6.11),
                                 # 위기마다 외환위기 5.4, 카드 사태 5.1, 금융위기 4.2, 코로나 1.3. 건설투자는 −0.3(−1.3~1.6)이라 안 준다고 둔다 (invest_check.py)
GEAR_LAG = 1 / 2                 # 한 달에 따라가는 몫 (v63, C/D). 1/3, 1/2, 1의 오차가 7.12, 6.98, 7.08로 거의 같다
PHI, PHI_V45 = 2.0, 1.0          # 실업률이 평소보다 1%p 높으면 명목임금 상승률이 1년에 몇 %p 낮아지나 (v48, B−, 폭 0~3). 생산이 1% 줄 때 임금 상승률이 0.21~0.22%p 낮아졌다
                                 # (2011~2025년, 이번에 잼). 실업자로 잡히는 몫(self_emp.SEEN_U)과 같이 쓰면 엔진에서 0.28%p다. v45까지 1.0 (D, K5부터)
ADAPT = 0.3                      # 지난 1년 물가가 전망보다 높았던 만큼 중 기대에 들어가는 몫 (B−, 폭 0.15~0.52). 기대가 지난 물가를 따라가는 몫 0.19~0.52(정규철 2021), 물가 1%p에 임금 0.3~0.4%p(한국은행 2022-07) (v64에 확인)
TAYLOR = (1.38, 0.89, 0.18)      # 물가, 경기 격차, 가계신용 격차에 대한 반응 (B)
SMOOTH = 0.92                    # 분기 금리 평활 (B)
DEBT_GDP = 85.0                  # 가계신용 / GDP (%) 2026년 1분기 85.3% (한국은행) A
FIXED = 0.427                    # 고정금리 대출 몫 (A)
DEPOSIT, DEPOSIT_V60 = 1 / 3, 1 / 6   # 예금 금리가 기준금리 변화를 한 달에 따라가는 몫 (v64, B, 폭 0.25~0.5). 은행 총수신금리(잔액)로 2020~2026년을 재면 0.38, 2017~2021년 0.30, 2021~2026년 0.46. v60까지 1/6 (D)
DEP_PASS = 0.66                  # 오래 지나면 기준금리 변화 중 예금 금리로 가는 몫 (v64, B, 폭 0.58~0.78). 같은 자료. 이자를 거의 안 주는 요구불예금이 섞여서 다 따라가지 않는다. v60까지 1
RESCUE_AFTER = 3                 # 몇 달 못 내면 채무조정·개인회생에 들어가나 (개인워크아웃 연체 90일 A, v15)
PLAN = 36                        # 개인회생 변제 기간 3년 (A, v15)
LIVING = 0.6                     # 생계비 = 기준중위소득의 60% (개인회생 생계비 기준 A, v15)
# v61 (Policy.origin): 빚마다 다른 갚는 방법 (due). 아래 몫은 빚 금액의 몫이고, 2026년 가계금융복지조사의 담보 5,776만·신용 901만·그 밖 332만(합 7,009만)과
# 갚는 방법(KOSIS DT_1HDAAC03·08)에서 셈했다 A: 이자만 내는 빚 = 담보 중 만기일시 30.7% + 신용 중 만기일시·마이너스통장 73.7%, 짧게 갚는 빚 = 신용 중 나눠 갚는 26.3% + 카드·할부, 나머지는 길게 나눠 갚는 빚
JEONSE_LOAN = 0.135 * 5776 / 7009                # 전월세 보증금 마련용 담보대출 (모두 세입자 몫이고 이자만 낸다)
ONLY = ((0.307 - 0.135) * 5776 + 0.737 * 901) / (7009 - 0.135 * 5776)            # 그 밖의 빚 중 이자만 내는 몫
SHORT = (0.263 * 901 + 332) / (7009 - 0.135 * 5776)                              # 짧게 갚는 몫
LIFE, QUICK = 30, 5                              # 길게 나눠 갚는 빚의 만기 (년, D. 해마다 고르게 빌렸다면 남은 만기도 0~30년에 고르다), 짧은 빚의 만기 (년, 신용대출 DSR 산정 만기 A)
# v61: 연체 (arrears)
LATE = dict(all=3.35, own=2.01, low=5.45, second=4.38, shop=4.47)   # 빚 있는 집 중 연체가 있는 집 (%): 전체, 자가, 소득 1분위, 2분위, 자영업 (한국은행 가구DB, 2026-09-07) A
LATE_PART = 0.25                                 # 연체한 집의 빚 중 연체된 몫. 금융권 전체 가계대출 연체율 1.01%(2026년 3분기 말, 한국은행 2026-12-23)에 맞춤 (C)
LATE_RATE = 0.36                                 # 대출금리가 1%p 오르면 연체 가구가 몇 배 느나 (.36 = 36%). 0.25%p에 12달 뒤 3.35% → 3.62%(같은 보고서) B
LATE_JOB = 0.303                                 # 연체 까닭 중 소득 감소 (2026년 가계금융복지조사 A). 이 몫은 실업률에 비례한다고 본다 (D)


def on(w):
    return w.policy.money != "off"


def setup(w):
    """rate.setup 다음에 부른다."""
    w.p, w.wn = 1.0, 1.0                     # 물가, 임금 수준 (기준 경로 = 1)
    w.p_gap = 1.0                            # 물가 중 경기·환율·기대로 움직인 부분 (인건비 전가는 따로)
    w.p_path = [1.0]                         # 지난 12달 물가 (1년 상승률 계산용)
    w.expect = 0.0                           # 기대 물가 상승률 (전망 대비 %p)
    w.fx = 0.0                               # 환율 경로가 따라간 금리 차이 (%p)
    w.dep = 0.0                              # 예금 금리가 따라간 금리 차이 (%p)
    w.rate0 = w.rate                         # 처음 기준금리. 화면이 금리를 바꿔도 그대로 (고정금리 대출, 환율, 예금의 기준)
    w.loan0 = w.loan_rate
    w.shadow = None                          # 테일러 준칙이 평활한 금리 (첫 분기에 정한다)
    w.cpi = CPI0
    w.level = 1.0
    w.overdue = 0.0
    w.slip = 1.0                             # 연체 가구 비율이 처음의 몇 배인가 (v61)
    w.written = 0.0                          # 채무조정·개인회생으로 지운 빚의 합 (은행 손실, v15)
    w.rescued = 0                            # 이번 달 채무조정에 들어간 집 수
    w.rescued_all = 0
    w.push = 0.0
    w.u_norm = None                          # 평소 실업률 (천천히 익숙해진다)
    w.inv = 0.0                              # 투자가 따라간 실질금리 차이 (%p)
    w.slump = 0.0                            # 큰 불황에 덜 하는 설비투자 (%, v63. v54면 모든 투자)
    w.invest = 1.0                           # 투자·그 밖 수요 수준
    w.gear = 0.0                             # 그중 설비투자만 따로 달라진 몫 (v63, industry.levels)
    squeeze.setup(w)                         # 회사가 떠안은 비용 → 고용·임금 (v34)


def loan_rate(w):
    """원리금을 낼 때 쓰는 금리: 고정금리 몫은 처음 금리, 나머지는 지금 금리."""
    if not on(w):
        return w.loan_rate
    return FIXED * w.loan0 + (1 - FIXED) * w.loan_rate


def due(w):
    """집마다 한 해에 약정대로 갚을 원리금 (v61). 빚은 집마다 한 종류로 본다: 이자만, 길게 나눠(남은 만기 1~LIFE년), 짧게(QUICK년).
    약정보다 천천히 줄어드는 만큼은 새로 빌려 메운다고 보므로(korea.payment) 나가는 현금은 이 값이 아니라 payment다. 원리금 부담을 통계와 견줄 때 쓴다."""
    u, tenant = dice(7, 0, 145, w.ids), w.tenure != OWN
    wide = JEONSE_LOAN * w.debt.sum() / max(w.debt[tenant].sum(), 1e-9)          # 세입자 빚 중 전월세 보증금 대출
    only = np.where(tenant, wide + (1 - wide) * ONLY, ONLY)
    short = np.where(tenant, (1 - wide) * SHORT, SHORT)
    r, left = w.loan0 / 1200, 12 * np.maximum(1, LIFE * dice(7, 0, 146, w.ids))
    long = 12 * r / ((1 + r) ** left - 1)                                        # 원리금이 같은 상환에서 첫해에 갚는 원금
    return w.debt * (loan_rate(w) / 100 + np.where(u < only, 0, np.where(u < only + short, 1 / QUICK, long)))


def risk(w):
    """집마다 평소 연체가 있을 확률 (%, v61). 자가·소득 분위·자영업마다 배수를 두고, 빚 있는 집의 묶음별 평균이 모두 LATE가 되게 번갈아 맞춘다. korea.build 끝에서 한 번 부른다."""
    shop = np.zeros(w.n, bool)
    if w.policy.selfemp != "off":
        shop[w.shop_ids] = True
    owe, p = w.debt > 0, np.full(w.n, LATE["all"])
    for _ in range(100):
        for who, goal in ((w.tenure == OWN, "own"), (w.rank == 0, "low"), (w.rank == 1, "second"), (shop, "shop")):
            if (who & owe).any():
                p[who] *= LATE[goal] / p[who & owe].mean()
        rest = (w.tenure != OWN) & (w.rank >= 2) & ~shop
        p[rest] *= max(0.1, 1 + (LATE["all"] - p[owe].mean()) * owe.sum() / p[rest & owe].sum())
    w.risk = p


def arrears(w):
    """연체 (v61): (집마다 연체가 있을 확률 %, 빚 금액의 연체율 %). 이번 달 현금이 모자라 못 낸 집은 모두 연체다. 통계일 뿐 돈은 안 움직인다."""
    p = w.risk * w.slip
    bad = np.where(w.late > 0, 100.0, np.minimum(p * LATE_PART, 100))
    return np.where(w.late > 0, 100.0, np.minimum(p, 100)) * (w.debt > 0), float((w.debt * bad).sum() / max(w.debt.sum(), 1e-9))


def rate_part(w):
    """원리금 중 기준금리가 처음과 달라져 더(덜) 내는 이자 (집마다, 이번 달). 가계는 늘든 줄든 그 절반만큼 덜(더) 쓴다."""
    if not on(w):
        return 0.0
    return w.debt * (1 - FIXED) * (w.loan_rate - w.loan0) / 1200


def interest(w):
    """예금 금리가 처음보다 달라져 현금에 더(덜) 붙는 이자 (집마다, 이번 달)."""
    if not on(w):
        return 0.0
    return w.cash * w.dep / 1200


def step(w):
    """가계가 쓰고 난 뒤, 금리를 정하기 전에."""
    if not on(w):
        return
    d = w.rate - w.rate0
    w.fx += (d - w.fx) / 6
    w.dep += pick(w, DEPOSIT, DEPOSIT_V60, 64) * (pick(w, DEP_PASS, 1.0, 64) * d - w.dep)
    w.inv += (d - w.expect - w.inv) / 6                            # 투자는 실질금리를 반년쯤 늦게 따라간다 (D)
    if industry.on(w) and w.policy.invest != "off":                # 생산이 평소보다 1% 넘게 적으면 투자도 준다 (v54)
        size, lag = (SLUMP, SLUMP_LAG) if w.policy.invest == "v54" else (GEAR, GEAR_LAG)   # v63부터 설비투자만 준다
        w.slump += lag * (size * max(0.0, (1 - w.level) * 100 - credit.CALM) - w.slump)
    w.invest = (1 - (INVEST * w.inv + w.slump * (1 if w.policy.invest == "v54" else industry.GEAR_PART)) / 100) * corp.invest(w)   # 법인세율을 바꾸면 기업 투자도 (v13)
    if w.policy.invest == "2026":
        w.gear = -w.slump / 100 * corp.invest(w)
    gap = (w.level - 1) * 100
    industry.step(w)                                               # 환율과 수출 (K5)
    oil.step(w)                                                    # 국제유가와 유류세 (v17)
    commodity.step(w)                                              # 곡물·금속 값 (v20)
    basket.step(w)                                                 # 전기요금 (v23)
    carbon.step(w)                                                 # 탄소세·배출권 (v31)
    corp.step(w)                                                   # 기업 이익과 법인세 (v13)
    fx = 0.0 if industry.on(w) else FX * w.fx                      # K5를 켜면 환율 경로는 수입물가(w.p_imp)로 들어간다
    pi = w.expect + (pick(w, KAPPA, KAPPA_V45) if industry.on(w) else KAPPA_V8) * gap - fx           # 전망 대비 물가 상승률 (연율 %p)
    w.p_gap *= 1 + pi / 1200
    ramp = min(w.month, 12) / 12                                   # 인건비 전가는 1년에 걸쳐
    w.p = w.p_gap * (1 + w.push * ramp) * w.p_imp * industry.vat(w) * w.p_oil * w.p_cm * w.p_el * w.p_co2   # 탄소 값은 v31, 수입물가와 부가세는 K5, 유가·유류세는 v17, 곡물·금속은 v20, 전기요금은 v23
    w.p_path = (w.p_path + [w.p])[-13:]
    year_ago = w.p_path[0] if len(w.p_path) == 13 else 1.0
    w.cpi = CPI0 + (w.p / year_ago - 1) * 100
    w.expect += (ADAPT * (w.cpi - CPI0) - w.expect) / 12
    slack = 0.0
    if industry.on(w):                                             # K5부터: 실업률이 평소보다 높으면 임금이 덜 오른다 (임금 필립스 곡선)
        u = self_emp.u_rate(w)                                     # 가게 전 주인 구직자도 (v35)
        w.u_norm = u if w.u_norm is None else w.u_norm + 0.03 * (u - w.u_norm)
        slack = pick(w, PHI, PHI_V45) * (w.u_norm - u)
    w.wn *= 1 + (w.expect + slack) / 1200                          # 임금은 기대 물가를 따라간다
    w.wn *= squeeze.step(w)                                        # 회사가 떠안은 비용만큼 임금이 덜 오른다 (v34, 꺼져 있으면 1)
    w.overdue = float(w.debt[w.late > 0].sum() / max(w.debt.sum(), 1e-9) * 100)
    if fixed(w):
        more = (1 + LATE_RATE * (w.loan_rate - w.loan0)) * (1 + LATE_JOB * (self_emp.u_rate(w) / self_emp.U0 - 1))
        w.slip += (max(more, 0.0) - w.slip) / 6                    # 반년쯤 늦게 (D)
        w.overdue = arrears(w)[1]


def rescue(w, start=False):
    """채무조정·개인회생 (v15). household()가 원리금을 계산하기 전에 부른다. 현금은 안 움직이고 빚만 줄어든다(은행이 진다).
    start=True면 build()가 시작할 때 한 번 부른다: 집이 없는데 평소 원리금이 세후 소득에서 월세를 뺀 것보다 큰 집(약 9만 가구, 빚의 2.8%)은
    갚을 길이 없으니 이미 채무조정 중인 집으로 보고 처음부터 빚을 줄인다. 실제로 개인회생(1년 약 15만 건, 3년 변제)과 채무조정은 늘 수십만 명이 진행 중이다.
    안 그러면 첫 몇 달에 한꺼번에 연체됐다 지워져(약 36조) 기준 세계가 흔들린다."""
    w.rescued = 0
    if w.policy.calib == "off":
        return
    import welfare
    if start:
        net = w.pay / 12 * (1 - w.tax_rate) + (w.grant + w.other if w.policy.welfare != "off" else 0)
        who = np.flatnonzero((w.tenure != OWN) & (w.debt > 0) & (w.pay_usual > net - w.rent_usual))
    else:
        who = np.flatnonzero((w.late >= RESCUE_AFTER) & (w.tenure != OWN) & (w.debt > 0))
    if not len(who):
        return
    net = w.pay[who] / 12 * w.wn * (1 - w.tax_rate[who])
    if w.policy.welfare != "off":
        net = net + w.grant[who] + w.other[who]
    rent = w.rent_usual[who] * w.rent_level[w.region[who]]
    spare = np.maximum(0, net - rent - LIVING * welfare.median(w, w.policy)[who])
    keep = np.minimum(w.debt[who], PLAN * spare)
    w.written += float((w.debt[who] - keep).sum())
    w.debt[who] = keep
    w.late[who] = 0
    w.pay_usual[who] = w.debt[who] * (loan_rate(w) / 1200 + 1 / 360)   # 새 원리금을 평소로 삼는다
    if start:
        w.written = 0.0
        w.rescued_start = len(who)
        return
    w.rescued = len(who)
    w.rescued_all += len(who)


def want(w):
    """테일러 준칙 목표 금리."""
    a, b, c = TAYLOR
    credit = (w.debt.sum() / w.debt0 * w.pay0 / (w.pay.sum() * w.wn) - 1) * DEBT_GDP
    return w.policy.start_rate + a * (w.cpi - CPI0) + b * (w.level - 1) * 100 + c * credit
