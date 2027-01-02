"""세금과 사회보험(K1): 가구 소득을 원천별로 나누고, 2026년 소득세법과 4대 보험료율로 집마다 세금과 보험료를 계산한다.

Policy.tax가 "flat"이면 예전처럼 모든 집에 같은 비율(1 - 6152/7587)을 쓴다(v4와 결과가 같다).
"2026"이면 이 파일의 규칙을 쓴다. 금액은 만원/년. 사람 단위는 집마다 일하는 사람 최대 둘(주 소득자, 배우자)이다.

출처(모두 A, 따로 적은 것 제외)
- 소득 원천 비율: 2026년 가계금융복지조사, 소득원천별 소득5분위별 가구소득(KOSIS DT_1HDAAB04, 2026-12-03, 2025년 소득)
- 세율표, 근로소득공제, 근로소득세액공제: 국세청 누리집(2026-12 확인) = 소득세법 제55조, 제47조, 제59조
- 보험료율(근로자 몫): 국민연금 9.5%의 절반(2026-01, 복지부), 건강보험 7.19%의 절반(2025-08-28 건정심),
  장기요양 0.9448%의 절반(2026년), 고용보험 0.9%
"""
from dataclasses import replace
import numpy as np
import law
from base import FIFTY, dice

FLAT = 1 - 6152 / 7587                       # v4까지의 세금·보험료 비율: 평균 소득과 처분가능소득의 차이 (2026년 가계금융복지조사)

# 소득 1~5분위의 원천별 평균 (만원/년): 근로, 사업, 재산, 공적이전, 사적이전
SOURCE = np.array([[380, 129, 130, 766, 169],
                   [1879, 560, 274, 743, 152],
                   [3454, 1136, 383, 799, 89],
                   [5905, 1603, 581, 801, 63],
                   [12277, 3194, 1713, 716, 33]], float)
SHARE = SOURCE / SOURCE.sum(1, keepdims=True)

BRACKET = np.array([1400, 5000, 8800, 15000, 30000, 50000, 100000, np.inf])
RATE = np.array([0.06, 0.15, 0.24, 0.35, 0.38, 0.40, 0.42, 0.45])
BASIC = 150                                  # 기본공제 1인당
STANDARD = (13, 7)                           # 표준세액공제: 근로자 13만, 그 밖 7만 (특별공제를 안 받는다고 단순화)
DUAL = 0.486                                 # 유배우 가구 중 맞벌이 48.6% (2025 하반기 지역별고용조사). 2인 이상 가구에 그대로 씀 (B)
SECOND = 0.415                               # 맞벌이 집에서 배우자 몫의 근로소득. 성별 임금 비 0.71을 0.71/1.71로 (B, OECD 2024 한국 성별 임금 격차 29%)
PENSION_CAP = 637 * 12                       # 국민연금 기준소득월액 상한 637만원 (2025-07~2026-06) (B, 원문 확인 필요)
HEALTH, CARE, JOB = 0.0719, 0.009448, 0.009  # 건강보험, 장기요양(소득 대비), 고용보험(근로자)
# 위에 없는 공제(신용카드·주택자금 소득공제, 보험료·의료비·교육비·자녀·연금계좌 세액공제, 비과세 급여)를 소득의 일정 몫을
# 더 빼 주는 것으로 뭉뚱그렸다. 근로소득세 / 총급여가 실제 6.46%가 되도록 맞춘 값이다 (C. 2024년 귀속: 근로소득세 61.0조,
# 연말정산 2,107.9만 명 × 평균 4,477만원 = 943.7조). 사업소득에도 같은 몫을 쓴다 (D)
REPORTED = 0.5                               # 사업소득 중 세금·보험료가 붙는 몫 (B−). 국세청 신고 140조 / 가계금융복지조사 262조 = 0.53 (2022년 귀속, v64에 확인). 가계 조사의 사업소득을 그대로 쓰면 지역가입자 보험료가
                                             # 실제(대략 연금 8조, 건보 12조)의 두 배가 된다. 종합소득세·지역가입자 통계로 바꿀 것
OTHER_V6 = 0.0988                            # 노동(K3)을 끄면 쓰는 v5~v6 값
OTHER = 0.0792                               # fit_other()로 찾은 값 (2만 2,500집, 노동 K3 반영, 2026-12-08)


def income_tax(base, shift=0.0):
    """과세표준 → 산출세액. shift는 모든 구간 세율을 똑같이 올리는 정책 손잡이(%p/100)."""
    lo = np.concatenate([[0], BRACKET[:-1]])
    return (np.clip(base[:, None] - lo, 0, BRACKET - lo) * (RATE + shift)).sum(1)


def wage_deduction(g):
    """근로소득공제 (총급여 → 공제액), 한도 2,000만원."""
    d = np.select([g <= 500, g <= 1500, g <= 4500, g <= 10000],
                  [0.7 * g, 350 + 0.4 * (g - 500), 750 + 0.15 * (g - 1500), 1200 + 0.05 * (g - 4500)], 1475 + 0.02 * (g - 10000))
    return np.minimum(d, 2000)


def wage_credit(tax, g):
    """근로소득세액공제와 한도."""
    c = np.where(tax <= 130, 0.55 * tax, 71.5 + 0.3 * (tax - 130))
    cap = np.select([g <= 3300, g <= 7000, g <= 12000],
                    [74, np.maximum(66, 74 - (g - 3300) * 0.008), np.maximum(50, 66 - (g - 7000) / 2)], np.maximum(20, 50 - (g - 12000) / 2))
    return np.minimum(c, cap)


def person(wage, biz, people, young, policy):
    """한 사람의 1년 소득세(지방소득세 포함)와 사회보험료. wage 총급여, biz 사업소득(필요경비 뺀 값), people 기본공제 인원."""
    pension_rate = policy.pension / 2
    cap, care = (law.CAP, law.CARE) if law.on(policy) else (PENSION_CAP, CARE)   # 2027년 제도 (v56)
    pension = np.where(young, np.minimum(wage, cap) * pension_rate + np.minimum(biz, cap) * policy.pension, 0)
    health = wage * (HEALTH + care) / 2 + biz * (HEALTH + care)                # 직장은 절반, 지역(사업소득)은 전부
    job = wage * JOB
    insure = pension + health + job
    earned = np.maximum(0, wage - wage_deduction(wage)) + biz
    other = OTHER if policy.labor != "off" else OTHER_V6
    base = np.maximum(0, earned * (1 - other) - BASIC * people - pension - wage * (HEALTH + care) / 2 - job)
    tax = income_tax(base, policy.tax_shift)
    tax = np.maximum(0, tax - wage_credit(tax, wage) * (wage > 0) - np.where(wage > 0, STANDARD[0], STANDARD[1]) * (earned > 0))
    return tax * 1.1, insure                                                    # 지방소득세 = 소득세의 10%


def setup(w):
    """집마다 1년 세금(w.tax_year), 보험료(w.insure_year), 그리고 매달 번 돈에 곱할 비율(w.tax_rate)을 정한다.
    w.tax_rate0은 2026년 제도 그대로일 때의 비율이다. 정책으로 세수가 얼마나 달라졌나 셀 때 쓴다(government.py).
    w.tax_rate_ref는 기준 세계의 제도일 때의 비율이다(v56. w.ref가 없으면 2026년 제도)."""
    w.tax_rate, w.tax_year, w.insure_year = rates(w, w.policy)
    w.tax_rate0 = rates(w, replace(w.policy, law="2026", tax_shift=0.0, pension=0.095))[0]
    r = w.ref
    w.tax_rate_ref = w.tax_rate0 if r is None else rates(w, replace(w.policy, law=r.law, tax_shift=r.tax_shift, pension=r.pension))[0]


def rates(w, policy):
    if policy.tax == "flat":
        return np.full(w.n, FLAT), np.zeros(w.n), np.zeros(w.n)
    w1, w2, biz, dual, people, young = split(w)
    t1, i1 = person(w1, biz * REPORTED, people - dual, young, policy)                      # 주 소득자가 나머지 가족을 기본공제
    t2, i2 = person(w2, np.zeros(w.n), np.ones(w.n), young, policy)
    t, i = np.where(dual, t1 + t2, t1), np.where(dual, i1 + i2, i1)
    pay = w.pay                                                                          # 복지(K2)를 켜면 세금은 시장소득에서 뗀다 (공적이전은 비과세로 단순화, D)
    return (t + i) / pay, t, i


def split(w):
    """집의 근로소득을 주 소득자와 배우자에게 나눈다: (주 소득자 급여, 배우자 급여, 사업소득, 맞벌이 여부, 기본공제 인원, 59세 이하)."""
    people = np.array([1, 2, 3, 4])[w.size]
    if hasattr(w, "share"):                                                  # 노동(K3): 일하는 사람마다의 근로소득 + 최저임금으로 오른 몫
        return (w.wage1 + w.raised[0], w.wage2 + w.raised[1], w.income * w.share[:, 1], w.dual, people, w.age <= FIFTY)
    q = np.empty(w.n, int)
    q[np.argsort(w.income, kind="stable")] = np.arange(w.n) * 5 // w.n
    part = w.income[:, None] * SHARE[q]
    wage, biz = part[:, 0], part[:, 1]
    dual = (people >= 2) & (dice(7, 0, 140, w.ids) < DUAL)
    return np.where(dual, wage * (1 - SECOND), wage), np.where(dual, wage * SECOND, 0), biz, dual, people, w.age <= FIFTY


def wage_rate(w):
    """근로소득세(지방소득세 빼고) / 총급여. OTHER를 맞출 때 쓴다."""
    w1, w2, biz, dual, people, young = split(w)
    zero = np.zeros(w.n)
    t1, _ = person(w1, zero, people - dual, young, w.policy)
    t2, _ = person(w2, zero, np.ones(w.n), young, w.policy)
    return (t1 + t2).sum() / 1.1 / (w1 + w2).sum()


def fit_other(w, target=0.0646):
    """OTHER를 실제 근로소득세 실효세율에 맞춘다. tax_check.py가 다시 찾아서 지금 값과 같은지 보여준다."""
    global OTHER
    lo, hi = 0.0, 0.5
    for _ in range(40):
        OTHER = (lo + hi) / 2
        lo, hi = (OTHER, hi) if wage_rate(w) > target else (lo, OTHER)
    return OTHER
