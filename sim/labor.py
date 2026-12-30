"""노동(K3): 일하는 사람마다 월급, 시급, 일하는 시간을 정하고 최저임금을 적용한다. 회사는 인건비가 오르면 사람을 덜 쓴다.

Policy.labor가 "off"면 v6처럼 움직인다(60세 미만은 모두, 60세 이상은 40%가 일하고, 근로소득은 분위 평균 비율).
"2026"이면:
1. 일하는 집: 소득 분위마다 일하는 집 몫(EARN)을 정하고, 나이 든 집일수록 덜 일한다. 분위의 근로소득 합계는 조사 그대로 두고 일하는 집에만 나눈다.
   일하는 집의 나머지 소득(사업·재산·공적이전·사적이전)은 그만큼 줄이고, 안 일하는 집은 늘려 집의 총소득은 조사와 같다.
2. 사람: 일하는 집은 주 소득자 한 명, 2인 이상이면 맞벌이 확률(분위가 높을수록 높게)로 배우자도 일한다.
   정기 월급 = 1년 근로소득 / 12 / BONUS. 월급이 2025년 최저임금 월액보다 적으면 PART 확률로 시간제(시급은 최저임금의 1~1.6배, 시간은 월급/시급),
   아니면 주 40시간(월 209시간 유급)으로 시급을 계산한다. 그래서 최저임금보다 적게 받는 사람(미만율)이 생긴다.
3. 최저임금: 2025년 최저임금 이상을 받던 사람(법을 지키는 일터)은 새 최저임금까지 오른다. 그 아래(안 지키는 일터)는 오른 폭의 NONCOMPLY만큼만.
   최저임금보다 조금 위 임금도 오른다(파급, v48): 오른 폭 × (새 최저임금 근처 1 → 새 최저임금의 SPILL배에서 0, 곧게 줄어든다).
   시급이 오른 사람은 근로시간이 준다(v52): 새 시간 = 시간 × (새 시급 / 2026년 시급)^-HOURLOSS. 일자리가 주는 것(5번의 ELAST)과 따로다.
   그만큼 덜 받고, 회사는 그만큼 덜 준다. 물건값과 줄일 사람 수는 시급 기준으로 오른 인건비(w.cost)로 정하므로 시간이 줄어도 그대로다.
4. 회사 부담 국민연금이 오르면 그 SHIFT만큼은 임금이 덜 올라 일하는 사람이 지고, 나머지는 회사 인건비가 된다.
5. 회사: 최저임금이나 회사 부담 보험료로 인건비가 c만큼 오르면 물건값이 PASS × 평균 c만큼 오르고, 회사는 오른 인건비의 BACK을 매출로 되찾는다.
   v48까지는 두 숫자가 하나(0.5)였다. 물건값에는 재료비·수입품 값도 들어 있어, 인건비를 전부 값에 얹어도 값은 인건비 1%에 0.3%쯤만 오른다.
   물건값이 오르면 같은 돈으로 덜 사므로 모든 회사의 실제 매출 수준이 1 + PASS × 평균 c로 나뉜다(물가 대신, K4에서 교체).
   필요한 사람 수를 (1+c)^-ELAST로 줄여 1년에 걸쳐 맞추고, 빈자리가 줄어든 만큼 취업도 어려워진다.
금액은 만원. 시급은 만원/시간 (1.032 = 10,320원).

출처
- 최저임금 2025년 10,030원, 2026년 10,320원(+2.9%), 2027년 10,700원(+3.7%) A (최저임금위원회, 보도)
- 미만율 2025년 12.4% (경제활동인구조사 부가조사 기준, 최저임금위원회 누리집) A
- 영향률(새 최저임금 때문에 임금이 오르는 사람 몫): 2026년 4.5%(78.2만 명, 보도), 2027년 고용형태별 근로실태조사 기준 3.8%(66만 명)·경제활동인구조사 부가조사 기준 13.3%(297.8만 명)
  (고용노동부 고시 보도 2026-07-14) A. v15부터 2026년 4.5%에 맞춰 시간제 일부를 딱 최저임금에 둔다(SPIKE)
- 임금근로자 월 임금 구간 2025년 상반기: 100만 미만 9.6%, 100~200만 9.9%, 200~300만 30.6%, 300~400만 22.4%, 400~500만 11.2%, 500만 이상 16.3%,
  임금근로자 2,241.5만 명 (지역별고용조사, 보도 2025-10-28) A
- 최저임금의 파급: 미국에서 오른 임금의 39.7%가 최저임금보다 위에서 생겼다(Cengiz 외 2019). 한국은 1.07~1.18배까지(진민준 2025 표 5의 차상위 집단
  가운데 시급 8,631 → 10,357원에서 보통 임금이 오른 몫 10~15%를 빼고 셈). 반대 결과도 있다: 뚜렷한 파급 없음(Doh 외 2022) B
- 안 지키는 일터: 최저임금 미만 근로자의 가운데 시급은 2017~2020년 최저임금이 2,120원 오를 때 1,611원(76%) 올랐다(진민준 2025 표 5, 노동패널).
  보통 임금이 오른 몫 10%를 양쪽에서 빼면 70% B−
- 회사 부담 보험료의 임금 전가: 싱가포르 82.5%, 회사별로 임금을 정하는 나라들 84%(Kim·Kim·Koh 2022), 칠레는 거의 전부(Gruber 1997) B
- 인건비 → 물건값: 임금 10%에 생산자물가가 2021년 이후 제조업 2.0%·서비스업 3.0%, 그 전에는 0.1%·1.6% 올랐다(한국은행 이슈노트 2022-44, 요약만).
  임금 상승률 1%p에 개인서비스 물가 0.2%p, 4~6분기 뒤(한국은행 2022-07-25, 보도). 오른 인건비를 전부 값에 얹는다고 놓고 산업연관표로 세면
  평균 임금 1%에 생산자물가 0.28~0.33%(강승복 2015 표 2·3에서 셈, 2006~2011년 표) B
- 오른 인건비를 누가 내나: 헝가리가 최저임금을 가운데 임금의 35%에서 55%로 올렸을 때 75%는 물건값으로 소비자가, 25%는 이익으로 회사 주인이 냈다
  (Harasztosi·Lindner 2019). 한국 숫자로 세도 0.25 / 0.30 = 83% B
- 노동 수요 탄력성 0.25: 한국 최저임금 연구 가운데 숫자를 읽은 10편을 '인건비 1%에 줄어드는 사람 %'로 바꾼 가운데 값(가운데 절반 0.18~0.56). 표준오차가 있는
  5편의 평균도 0.25(95% 0.18~0.33). 뚜렷한 영향이 없다는 4편을 0으로 세면 0.19(가운데 절반 0.03~0.37). 연구별 숫자와 바꾸는 법은 elast_check.py.
  헝가리 회사는 0.16~0.23(Harasztosi·Lindner 2019). 폭 0~0.6은 두 '가운데 절반'을 감싼 것. v50까지 0.3은 해머메시(1993)의 범위(0.15~0.75) 아래쪽 B
- 최저임금에 줄어드는 근로시간 0.12: 한국 연구 6편에서 일자리 몫을 뺀 근로시간 몫을 '시급이 1% 오른 사람의 시간이 주는 %'로 바꾸면 가운데 값 0.14, 뚜렷한 영향이
  없다는 결과 2개를 0으로 세면 0.12. 폭 0~0.6은 가장 작은 값과 큰 값(0, 0.59)을 감싼 것. 독일 2022년은 0.19. 연구별 숫자와 바꾸는 법은 hours_check.py.
  시간은 임금이 오른 달에 바로 준다고 놓는다(D). 주 15시간 아래로 내려가 주휴수당·사회보험을 잃는 일은 넣지 않았다 B−
- 회사 부담 사회보험료: 국민연금 절반, 건강·장기요양 절반, 고용보험 사업주 약 1.15%, 산재보험 평균 약 1.43% (2026) B
"""
import numpy as np
from base import OLD, dice, pick
import law, tax

MW_2025, MW_2026 = 1.003, 1.032                  # 만원/시간
HOURS = 209                                      # 주 40시간 + 주휴 = 월 209시간 유급
EARN = np.array([0.544, 0.535, 0.746, 0.888, 1.0])   # 분위별 일하는 집 몫. 임금 구간 분포와 일하는 집 1,690만에 맞춘 값 (C)
DUAL_TILT = 0.485                                # 맞벌이 확률 = 48.6% × (1 + 기울기 × (분위-3)/2), 같은 맞춤 (C)
BONUS = 1.15                                     # 조사의 1년 근로소득 / (정기 월급 × 12). 상여금 등. 두 조사의 평균 차이로 어림 (C)
PART = 0.5585                                     # 최저임금 월액보다 적게 받는 사람 중 시간제 몫. 미만율 12.4%에 맞춤 (C, fit()이 다시 찾는다)
SPIKE = 0.1243                                   # 최저임금을 지키는 시간제 중 딱 최저임금을 받는 몫(최저임금에 몰림). 2026년 영향률 4.5%에 맞춤 (C, v15, fit_spike()가 다시 찾는다)
NONCOMPLY, NONCOMPLY_V45 = 0.7, 0.5              # 최저임금을 안 지키는 일터가 올려 주는 몫 (v48, B−, 폭 0.5~0.85. v45까지 0.5 D)
SPILL = 1.2                                      # 새 최저임금의 몇 배까지 임금이 따라 오르나 (v48, B, 폭 1.1~1.4. v45까지 파급 없음 D). 오른 임금 중 최저임금보다 위 몫이 36%가 된다
PASS, PASS_V48 = 0.25, 0.5                       # 인건비가 1% 오를 때 물건값이 몇 % 오르나 (v49, B−, 폭 0.1~0.33. v48까지 0.5 D). 전부 얹어도 0.3쯤이라 옛 값은 너무 컸다
BACK, BACK_V48 = 0.75, 0.5                       # 회사가 값을 올려 되찾는 몫 / 오른 인건비. 나머지는 이익에서 낸다 (v49, B, 폭 0.33~1. v48까지 PASS와 같은 0.5 D)
SHIFT, SHIFT_V45 = 0.75, 0.5                     # 회사 부담 보험료가 오르면 그중 이만큼은 임금이 덜 올라 일하는 사람이 진다 (v48, B, 폭 0.56~1. v45까지 0.5 D)
HOURLOSS = 0.12                                  # 최저임금 때문에 시급이 1% 오른 사람의 근로시간이 몇 % 주나 (v52, B−, 폭 0~0.6. v51까지 0). 셈은 hours_check.py
ELAST, ELAST_V50 = 0.25, 0.3                     # 노동 수요 탄력성: 인건비가 1% 오르면 필요한 사람이 몇 % 주나 (v51, B, 폭 0~0.6. v50까지 0.3 B). 셈은 elast_check.py
EMPLOYER = 0.0407 + 0.0115 + 0.0143              # 회사 부담: 건강·장기요양 절반, 고용보험, 산재. 국민연금 절반은 Policy.pension/2로 더한다
CORP_NONIND = 0.71                               # 개인사업체가 아닌 일터(회사법인·회사이외법인·비법인단체) 종사자 중 회사법인 몫 (v42).
                                                 # 2021년 회사법인 약 1,144만 / (1,144만 + 회사이외법인 약 419만(+15.5만 = +3.7%에서 거꾸로 셈) + 비법인단체 어림 50만) (A에서 셈 C/D)
SMALL = 116.4 / 276                              # 최저임금이 올라 늘어난 인건비 중 개인사업체(5인 미만 일터로 어림) 몫 (v42). 2024년 최저임금 미만 근로자 276만 중
                                                 # 5인 미만 116.4만(미만율 29.7%, 근로자 392.3만), 300인 이상 미만율 2.5% (경총 분석, 경제활동인구조사 부가조사 원자료,
                                                 # 브릿지경제 2025-05-11) A → 0.42 (C). 최저임금 근처 일자리가 작은 가게에 몰려 있어 근로자 몫(17.7%)보다 훨씬 크다
BILL_IND = 392.3 * 230 * 12 / 1e4                # 개인사업체(5인 미만 일터로 어림) 임금 합 (조/년): 근로자 392.3만(2024, A) × 월 230만(어림 D) ≈ 108조 (v42)
CORP = 0.56                                      # 인건비 중 회사법인이 내는 몫 (v38, Policy.split="off"일 때). 2021년 전국사업체조사 회사법인 종사자 약 1,144만(+10.3만 = +0.9%에서 거꾸로 셈) /
                                                 # 임금근로자 약 2,050만(종사자 2,499만 − 개인사업체 주인·가족 어림 450만) (A에서 셈 C). 정부·비영리·개인사업체 몫은 법인세가 없다


def setup(w):
    """일하는 집, 사람, 시급을 정한다. company.setup보다 먼저 부른다."""
    if w.policy.labor == "off":
        return
    q = np.empty(w.n, int)
    q[np.argsort(w.income, kind="stable")] = np.arange(w.n) * 5 // w.n
    w.q = q
    people = np.array([1, 2, 3, 4])[w.size]
    score = dice(7, 0, 160, w.ids) + np.where(w.age == OLD, 0.6, 0)     # 60세 이상은 덜 일한다 (D)
    earner = np.zeros(w.n, bool)
    for k in range(5):
        idx = np.flatnonzero(q == k)
        earner[idx[np.argsort(score[idx], kind="stable")[:round(EARN[k] * len(idx))]]] = True
    w.earner = earner
    s = np.zeros(w.n)
    for k in range(5):
        a = q == k
        s[a & earner] = tax.SHARE[k, 0] * w.income[a].sum() / w.income[a & earner].sum()
    s = np.minimum(s, 0.97)
    rest = tax.SHARE[q, 1:] / (1 - tax.SHARE[q, :1])
    w.share = np.column_stack([s, rest * (1 - s)[:, None]])              # 집마다 근로, 사업, 재산, 공적이전, 사적이전 몫
    chance = np.clip(tax.DUAL * (1 + DUAL_TILT * (q - 2) / 2), 0, 1)
    w.dual = earner & (people >= 2) & (dice(7, 0, 140, w.ids) < chance)
    wage = w.income * s
    w.wage1 = np.where(w.dual, wage * (1 - tax.SECOND), wage)             # 1년 근로소득 (조사 기준)
    w.wage2 = np.where(w.dual, wage * tax.SECOND, 0)
    w.hourly = np.zeros((2, w.n))
    w.hours = np.zeros((2, w.n))
    for j, yearly in enumerate((w.wage1, w.wage2)):
        month = yearly / 12 / BONUS
        low = (yearly > 0) & (month < MW_2025 * HOURS)
        part = low & (dice(7, 0, 161 + j, w.ids) < PART)
        rate = np.where(part, MW_2025 * (1 + 0.6 * dice(7, 0, 163 + j, w.ids)), month / HOURS)
        if w.policy.calib != "off":                                     # v15: 시간제 중 SPIKE는 딱 최저임금을 받는다. 실제 임금은 최저임금에 몰려 있어
            rate = np.where(part & (dice(7, 0, 165 + j, w.ids) < SPIKE), MW_2025, rate)   # 영향률(오르는 사람 몫)이 v14 2.2%로 실제 4.5%의 절반이었다
        w.hourly[j] = np.where(yearly > 0, rate, 0)
        w.hours[j] = np.where(yearly > 0, month / np.maximum(rate, 1e-9), 0)
    w.raised = np.zeros((2, w.n))
    w.wage_extra = np.zeros(w.n)


def rates(w, mw):
    """최저임금 mw(만원/시간)일 때 새 시급 (주 소득자, 배우자)."""
    got, more = np.zeros((2, w.n)), max(0.0, mw - MW_2026)
    spill = pick(w, more, 0.0)                                   # 최저임금보다 위 임금의 파급 (v48). 2026년까지의 인상은 이미 받은 임금이라 새로 오른 폭에만
    for j in range(2):
        h = w.hourly[j]
        legal = h >= MW_2025
        above = np.maximum(mw, h + spill * np.clip((SPILL * mw - h) / (SPILL * mw - MW_2026), 0, 1)) if spill else np.maximum(h, mw)
        got[j] = np.where(legal, above, h + pick(w, NONCOMPLY, NONCOMPLY_V45) * more)
    return got


def raise_to(w, mw):
    """최저임금 mw(만원/시간)일 때, 일하는 시간이 그대로면 1년 근로소득이 얼마나 늘어나나 (주 소득자, 배우자)."""
    return np.where(w.hourly > 0, (rates(w, mw) - w.hourly) * w.hours * 12 * BONUS, 0)


def lost_hours(w, mw):
    """최저임금이 2026년보다 올라 시급이 오른 사람의 근로시간이 줄어드는 몫 (0~1, v52). 2026년까지의 인상은 조사된 시간에 이미 들어 있다."""
    k = pick(w, HOURLOSS, 0.0, 52)
    if k == 0 or mw <= MW_2026:
        return np.zeros((2, w.n))
    ratio = np.divide(rates(w, mw), rates(w, MW_2026), out=np.ones((2, w.n)), where=w.hourly > 0)
    return 1 - ratio ** -k


def employer(p):
    """회사가 임금 위에 더 내는 사회보험료율. 2027년 제도면 오른 장기요양의 절반도 (v56)."""
    return EMPLOYER + p.pension / 2 + ((law.CARE - tax.CARE) / 2 if law.on(p) else 0.0)


def wages(w):
    """정책 최저임금에 맞춰 사람마다 오른 1년 근로소득(w.raised)을 정한다. 2026년 인상(10,030 → 10,320원)은 기준 세계에도 들어간다."""
    if w.policy.labor == "off":
        return
    mw = max(w.policy.min_wage, MW_2026)                         # 최저임금을 내려도 이미 받던 임금은 안 깎는다 (D)
    w.raised = raise_to(w, mw)
    w.hours_cut = lost_hours(w, mw)
    de = (w.policy.pension - 0.095) / 2                          # 회사 부담 국민연금 변화
    if de:
        for j, yearly in enumerate((w.wage1, w.wage2)):
            w.raised[j] -= pick(w, SHIFT, SHIFT_V45) * de / (1 + employer(w.policy)) * (yearly + w.raised[j])
    lost = w.hours_cut * (np.array((w.wage1, w.wage2)) + w.raised)   # 근로시간이 줄어 덜 받는 1년 근로소득 (v52)
    w.raised = w.raised - lost
    w.wage_lost = lost.sum(0)
    w.wage_extra = w.raised.sum(0)


def firms(w):
    """회사마다 인건비가 2026년 제도보다 몇 배인지(w.cost: 일하는 시간이 그대로일 때, w.bill: 준 시간을 빼고 실제로 내는 돈)와
    맞출 사람 수(w.target)를 정한다. w.pay를 정한 뒤 부른다."""
    if w.policy.labor == "off":
        return
    wage = w.wage1 + w.wage2
    base = raise_to(w, MW_2026).sum(0)
    e0, e = EMPLOYER + 0.095 / 2, employer(w.policy)
    cost0 = (wage + base) * (1 + e0)
    cost = (wage + w.wage_extra + w.wage_lost) * (1 + e)                   # 시급이 오른 만큼. 일자리 탄력성(ELAST)과 물건값(PASS)은 이걸로 잰다
    staff = w.firm >= 0
    f = np.maximum(w.firm, 0)
    n = len(w.big)
    w.cost = np.bincount(f[staff], cost[staff], n) / np.maximum(np.bincount(f[staff], cost0[staff], n), 1e-9)
    w.cost[w.cost == 0] = 1.0
    w.bill = w.cost - np.bincount(f[staff], (w.wage_lost * (1 + e))[staff], n) / np.maximum(np.bincount(f[staff], cost0[staff], n), 1e-9)   # 실제로 내는 인건비 (v52)
    w.target = w.seats * w.cost ** -elast(w)
    w.push = pick(w, PASS, PASS_V48, 49) * (np.average(w.cost, weights=w.payroll) - 1)   # 물가에 얹을 몫. K4를 켜면 money.py가 1년에 걸쳐 물가에 넣는다
    w.prices = 1 + w.push                                                  # K4를 끄면(v7) 값을 올린 만큼 바로 덜 산다
    w.employer, w.employer0 = e, e0
    w.employer_ref = e0 if w.ref is None else employer(w.ref)          # 기준 세계의 회사 부담 (v56)
    mw = raise_to(w, max(w.policy.min_wage, MW_2026)).sum(0) - base   # 최저임금만으로 오른 1년 임금 (보험료 몫 빼고, v42)
    w.mw_gain = mw                                                   # 집마다 (korea.retax가 쓴다, v53)
    w.mw_up = float(mw.sum() / max((wage + base).sum(), 1e-9))       # 그 돈 / 2026년 제도의 임금 합 (self_emp.labor_cost가 쓴다)
    w.mw_cut = float(w.wage_lost.sum() / max((wage + base).sum(), 1e-9))   # 근로시간이 줄어 덜 주는 임금 / 같은 합 (v52)
    w.wage_frac = np.divide(wage + w.wage_extra, w.pay, out=np.zeros(w.n), where=w.pay > 0)    # 번 돈 중 회사에서 받는 임금 몫


def elast(w):
    """인건비가 1% 오르면 필요한 사람이 몇 % 주나 (firms, self_emp.step이 같이 쓴다)."""
    return pick(w, ELAST, ELAST_V50, 51)


def back(w):
    """회사가 오른 인건비 중 값을 올려 되찾는 몫 (company.step, self_emp.step, profit이 같이 쓴다)."""
    return pick(w, BACK, BACK_V48, 49)


def raised_share(w):
    """최저임금·회사 부담 보험료로 오른 인건비 / 회사 인건비 (인건비로 가중한 평균, 기준 = 0). self_emp.labor_cost도 쓴다 (v42)."""
    if w.policy.labor == "off" or not hasattr(w, "cost"):
        return 0.0
    c = w.cost - 1
    if not c.any():
        return 0.0
    return float((w.payroll * c).sum() / w.payroll.sum())


def profit(w):
    """최저임금·회사 부담 보험료로 회사가 떠안은 인건비: 기업 이익 수준에서 빼는 몫 (v38, corp.level이 쓴다. 기준 = 0).
    v42(Policy.split): 개인사업체가 진 몫(최저임금 몫의 SMALL 0.42, 보험료 몫의 개인사업체 임금 몫)을 빼고 나머지의 회사법인 몫(CORP_NONIND 0.71)만. v38은 전체의 CORP 0.56.
    회사마다 오른 인건비(w.cost − 1) 중 값을 올려 되찾지 못한 몫(1 − BACK × 1년에 걸친 몫, company.step과 같다)을 인건비로 가중해 평균하고,
    회사 인건비 squeeze.WAGES(1,360조)를 곱해 조/년으로, 그중 회사법인 몫 CORP만 법인세 과세표준(corp.PROFIT0)에서 뺀다.
    v37까지는 이 돈이 회사 현금(company.step)에서만 빠지고 법인세·주가에는 안 들어갔다. 고용은 이미 ELAST로 줄이므로 손대지 않는다.
    근로시간이 줄어 아낀 인건비는 뺀다(v52). 사람을 줄여 아낀 인건비와, 덜 판 몫은 넣지 않는다(매출로 준 이익은 corp.LEVER가 센다)."""
    if w.policy.labor == "off" or w.policy.mw_profit == "off":
        return 0.0
    c = w.cost - 1
    if not c.any():
        return 0.0
    import corp, money, squeeze
    got = back(w) * (min(w.month, 12) / 12 if money.on(w) else 1.0)
    less = float((w.payroll * (w.cost - w.bill)).sum() / w.payroll.sum()) * squeeze.WAGES / corp.PROFIT0   # 근로시간이 줄어 아낀 인건비 (v52)
    share = float((w.payroll * c).sum() / w.payroll.sum()) * (1 - got)
    if w.policy.split == "off":
        return CORP * share * squeeze.WAGES / corp.PROFIT0 - CORP * less
    # v42: 최저임금 근처 일자리는 개인사업체에 몰려 있다. 최저임금 몫(w.mw_up)의 SMALL(0.42)과 보험료 몫의 개인사업체 임금 몫(BILL_IND / WAGES)은
    # 개인사업체가 진다(법인세 없음, 모형의 가게는 self_emp.labor_cost로 그 비율만큼 가게 주인 소득에서). 남은 돈 중 회사법인 몫(CORP_NONIND)만 법인세에서 뺀다
    r = share / (1 - got) if got < 1 else 0.0                          # 값에 얹기 전 오른 인건비 몫
    ind = SMALL * w.mw_up + BILL_IND / squeeze.WAGES * (r - w.mw_up)
    return CORP_NONIND * (r - ind) * (1 - got) * squeeze.WAGES / corp.PROFIT0 - CORP_NONIND * (1 - SMALL) * less


def fit(w):
    """PART를 미만율 12.4%에 다시 맞춘다. labor_check.py가 부른다."""
    global PART
    lo, hi = 0.0, 1.0
    for _ in range(30):
        PART = (lo + hi) / 2
        setup(w)
        lo, hi = (PART, hi) if below(w) > 0.124 else (lo, PART)
    return round(PART, 4)


def impact(w, lo=MW_2025, hi=MW_2026):
    """영향률(고용형태별 근로실태조사 방식에 가깝게): 최저임금을 지키는 사람(lo 이상) 중 hi보다 적게 받아 오르는 사람 몫."""
    h = w.hourly[w.hourly > 0]
    return ((h >= lo) & (h < hi)).sum() / (h >= lo).sum()


def fit_spike(w, target=0.045):
    """SPIKE를 2026년 영향률 4.5%에 다시 맞춘다. labor_check.py가 부른다."""
    global SPIKE
    lo, hi = 0.0, 1.0
    for _ in range(30):
        SPIKE = (lo + hi) / 2
        setup(w)
        lo, hi = (SPIKE, hi) if impact(w) < target else (lo, SPIKE)
    return round(SPIKE, 4)


def below(w, mw=MW_2025):
    h = w.hourly[w.hourly > 0]
    return (h < mw).mean()
