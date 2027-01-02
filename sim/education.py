"""사교육비와 교육 지원 정책 (v29, school.py 위에 얹음). Policy.edu가 "off"이거나 손잡이가 모두 기준값이면 아무것도 바꾸지 않는다.
사교육비 자체(학생 502만, 학생 1인당 월 45.8만, 월소득 300만 미만 19.2만·800만 이상 66.2만)는 school.py가 2025년 조사에 맞춰 둔 것을 쓴다.

손잡이 두 개:
1. 학원비 세액공제(Policy.edu_credit, %): 지금은 초중고 학원비가 공제되지 않는다(취학 전·초2 이하 예체능만, 소득세법 59조의4). 초중고 학원비도
   교육비 세액공제에 넣는다고 하고 공제율을 고른다(지금 교육비 공제는 15%, 학생 1명 연 300만 한도). 공제는 낸 세금(w.tax_year)을 넘지 못한다.
   - 학생마다 쓰는 돈이 다르다: 사교육 받는 학생 몫은 소득에 따라 52.8~84.9%(2025년 조사), 받는 학생의 학원비는 평균이 그 집 값인
     감마분포(모양 2, 2024년 조사의 지출 구간에 맞춤, B, v64. v60까지 지수분포 D)라고 본다. 그래서 집마다 "한도(학생 1명 월 25만) 아래에서 쓰는 돈의 몫"과 "학생 1명이 공제받는 학원비 평균"이 나온다.
   - 값 효과: 한도 아래로 쓰는 몫만 마지막 1원이 싸진다. 그 몫은 학원비를 (1 − 공제율)^ε 배로 바꾼다. 세금을 안 내는 집은 그대로.
     ε는 소득 분위마다 −0.6 ~ −0.1(D: 저소득층은 값에 민감하고 고소득층은 거의 반응하지 않는다는 이인성 2025의 방향만 따름. 숫자는 못 찾음).
   - 돌려받는 돈: 1년 학원비로 셈해 다음 해 2월(14번째 달) 연말정산에 한꺼번에 받는다. 집은 이 돈을 미리 알고 평소 소득처럼 본다(D).
   - 학원비가 늘어난 만큼 다른 소비를 줄인다(평소 생활비를 다시 정하면 저절로 그렇게 된다, D).
2. 교육 바우처(Policy.edu_voucher, 학생 1명 월 만원)와 대상(Policy.edu_who): 학원·방과후에만 쓰는 돈.
   - "low50": 교육급여 대상(기준중위소득 50% 이하, 월소득 + 지원금으로 어림), "half": 소득 아래 50% 가구, "all": 모든 학생.
   - 사교육을 안 받던 학생(1 − 참여율)은 바우처만큼 새로 학원에 다닌다(모두 쓴다고 봄, D). 받던 학생은 바우처가 자기 돈을 대신하지만,
     학원비가 바우처보다 적으면 모자란 만큼, 아니면 꼬리표 효과로 LABEL(45%, C, v64. v60까지 30%)만큼 더 쓴다. 남은 몫은 풀린 돈이라 평소 소득처럼 다른 소비로 간다.
   - 정부가 매달 낸다(나라 살림에서 빠지고, budget=spend면 정부 소비가 그만큼 준다).
지금 있는 교육급여(교육활동지원비 연 48.7~76.8만)는 w.other 안에 섞여 있다. 바우처는 그 위에 더 주는 돈이다.

없는 것: 학원 값이 수요에 따라 오르는 몫(공급 반응), 늘봄학교·방과후 확대, 사교육이 성적·소득으로 이어지는 몫(w.learn은 쌓이기만 한다), 대학 등록금.

출처
- 2025년 초중고 사교육비조사(교육부·국가데이터처 2026-03-12): 총액 27.5조(−5.7%), 참여율 75.7%, 참여학생 1인당 60.4만, 전체 학생 1인당 45.8만,
  월소득 800만 이상 66.2만·참여율 84.9%, 300만 미만 19.2만·52.8% A (뉴시스·세계일보 2026-03-12)
- 교육비 세액공제 15%, 초중고 1인당 연 300만(대학생 900만), 취학 전 학원비, 초2 이하 예체능 학원비 (머니투데이 2026-08-05) A
- 사교육 가격 반응: 이인성(2025) 「국내 사교육 소비 현황과 수요 분석: 가구 소득 분위별 가격 탄력성」 학습자중심교과교육연구 25(14), 방향만 B
"""
import numpy as np

from base import pick

EPS = np.array([-0.6, -0.4, -0.3, -0.2, -0.1])   # 학원비의 값 탄력성, 소득 1~5분위 (D, 방향만 이인성 2025)
LIMIT = 300.0              # 교육비 세액공제 한도, 학생 1명 1년 (만원, A)
LABEL, LABEL_V60 = 0.45, 0.3   # 바우처가 자기 돈을 대신할 때도 학원비로 더 쓰는 몫 (꼬리표 효과, v64, C, 폭 0.1~0.6). 미국 식료품 지원(SNAP)은 50~60%가 식료품으로, 현금은 10%쯤만 갔고(Hastings·Shapiro 2017), 영국 난방비 지원은 47% 대 3%였다(Beatty 외 2014). 학원비로 잰 연구가 아니라 C. v60까지 0.3 (D)
P_LOW, P_HIGH = 0.528, 0.849   # 사교육 참여율, 월소득 300만 미만·800만 이상 (2025년, A). 사이는 곧게 이음 (D)
REFUND_MONTH = 14          # 연말정산 환급 달 (다음 해 2월)
WHO = ("low50", "half", "all")


def on(w):
    p = w.policy
    return p.edu != "off" and (p.edu_credit != 0.0 or p.edu_voucher != 0.0)


def setup(w):
    """school.setup 끝에서 부른다. 손잡이가 기준값이면 아무것도 바꾸지 않는다."""
    w.edu_inc = 0.0                    # 평소 소득처럼 보는 돈 (월, 만원, habit이 씀)
    w.edu_mult = 1.0                   # 세액공제로 바뀐 학원비 배수
    w.edu_v = np.zeros(w.n)            # 집마다 받는 바우처 (월)
    w.edu_paid = np.zeros(w.n)         # 공제 셈에 쓸 올해 자기 돈으로 낸 학원비 (바우처로 낸 몫은 공제 안 됨)
    w.edu_last = np.zeros(w.n)         # 지난해 낸 학원비
    w.edu_cost = 0.0                   # 정부가 쓴 돈의 합 (만원, 모형 단위)
    w.edu_refund = 0.0                 # 연말정산으로 돌려준 돈 (만원, 모형 단위)
    w.fee_base = w.fee_usual.copy()    # 정책 전 평소 학원비
    t = np.clip((w.income / 12 - 300) / 500, 0, 1)
    w.edu_P = P_LOW + (P_HIGH - P_LOW) * t   # 사교육 받는 학생 몫 (school.py와 같은 소득 눈금)


def target(w, who):
    """바우처를 받는 집 (True/False)."""
    import welfare
    if who == "all":
        return w.kids > 0
    if who == "half":
        return (w.kids > 0) & (np.argsort(np.argsort(w.income, kind="stable"), kind="stable") < w.n / 2)
    have = w.pay / 12 + getattr(w, "grant", 0.0) + getattr(w, "other", 0.0)
    return (w.kids > 0) & (have <= 0.5 * welfare.median(w, w.policy))


def spread(w, m):
    """참여 학생의 학원비가 평균 m(월)인 감마분포(모양 2, v64)라고 볼 때: 한도 L 아래에서 쓰는 돈의 몫, 학생 1명이 공제받는 학원비 평균 E[min(x, L)].
    모양 2는 2024년 사교육비조사의 지출 구간(참여 학생 중 20만 미만 16%, 100만 이상 14%)에 맞춘 값이다(B). 지수분포(v60까지, D)는 20만 미만이 30%나 된다."""
    L = LIMIT / 12
    r = np.divide(L, m, out=np.full_like(m, 1e3), where=m > 0)
    r = np.minimum(r, 1e3)
    if pick(w, False, True, 64):                                                # v60까지: 지수분포
        return 1 - np.exp(-r) * (1 + r), np.where(m > 0, m * (1 - np.exp(-r)), 0.0)
    e = np.exp(-2 * r)
    below = 1 - e * (1 + 2 * r + 2 * r ** 2)
    used = np.where(m > 0, m * below + L * e * (1 + 2 * r), 0.0)
    return below, used


def per_kid(w, f):
    """학원비 f(집마다, 월)를 사교육 받는 학생 1명이 쓰는 돈으로."""
    return np.divide(f, w.kids * w.edu_P, out=np.zeros(w.n), where=w.kids > 0)


def reset(w):
    """첫 달 전에 정책을 바꿨을 때 (korea.retax가 평소 생활비를 다시 정하기 직전에 부른다)."""
    w.fee_usual = w.fee_base.copy()
    w.edu_inc, w.edu_mult, w.edu_v = 0.0, 1.0, np.zeros(w.n)
    if not on(w):
        return
    p = w.policy
    f = w.fee_base
    inc = np.zeros(w.n)
    c = p.edu_credit / 100
    if c:
        below, _ = spread(w, per_kid(w, f))
        w.edu_mult = np.where(w.tax_year > 0, 1 + below * ((1 - c) ** EPS[w.rank] - 1), 1.0)   # 한도 아래에서 쓰는 몫만 값이 싸진다
        f = f * w.edu_mult
        inc = inc + back(w, f, c) / 12
    if p.edu_voucher:
        v = np.where(target(w, p.edu_who), p.edu_voucher, 0.0)                 # 학생 1명 바우처
        m = per_kid(w, f)
        new = w.kids * ((1 - w.edu_P) * v + w.edu_P * np.maximum(v - m, pick(w, LABEL, LABEL_V60, 64) * v))   # 안 다니던 학생은 바우처만큼 새로, 다니던 학생은 모자란 만큼 또는 꼬리표 몫
        w.edu_v = v * w.kids
        f = f + new
        inc = inc + (w.edu_v - new)                                           # 풀린 자기 돈
    w.fee_usual = f
    w.edu_inc = inc


def back(w, f, c):
    """학원비 f(월, 자기 돈)로 1년에 돌려받는 세금 (만원). 낸 세금을 넘지 못한다."""
    _, used = spread(w, per_kid(w, f))
    return np.minimum(c * 12 * w.kids * w.edu_P * used, np.maximum(w.tax_year, 0))


def income(w):
    """평소 생활비를 정할 때 소득에 더하는 돈 (월). 기준이면 0."""
    return w.edu_inc


def step(w):
    """government.step 다음(school.step 안): 바우처를 주고, 2월에는 지난해 학원비로 연말정산 환급을 준다. 나라 살림에서 뺀다."""
    if not on(w):
        return
    p = w.policy
    pay = w.edu_v.copy()
    if (w.month - 1) % 12 == 0:                                               # 1월: 올해 셈을 새로 시작
        w.edu_last, w.edu_paid = w.edu_paid, np.zeros(w.n)
    w.edu_paid += np.maximum(w.fee - w.edu_v, 0)
    if p.edu_credit and w.month % 12 == REFUND_MONTH % 12 and w.month > 12:
        got = back(w, w.edu_last / 12, p.edu_credit / 100)
        pay += got
        w.edu_refund += float(got.sum())
    cost = float(pay.sum())
    w.net = w.net + pay
    w.spent_help += cost
    w.edu_cost += cost
    w.treasury -= cost
    w.gap -= cost
    if getattr(w, "g0", 0) and p.budget == "spend":
        w.gov -= cost
        w.gov_level = w.gov / w.g0
