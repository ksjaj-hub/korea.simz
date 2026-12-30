"""v39 다른 외국인 비자도 장기 모드에: 계절근로(E-8)와 유학생(D-2·D-4) 졸업 뒤 정착. e9_long.path가 부른다.

E-9(v36)·E-7-4(v36b)처럼 통계청 외국인 순이동은 그대로 두고, 손잡이를 기준 제도에서 바꿨을 때의 차이만 더한다. 기본값이면 0.

1. 계절근로(E-8·C-4, 손잡이 e8 = 한 해 배정, 천 명): 들어오는 사람 = min(배정 × UTIL, 농어가가 원하는 사람 × 일할 나이 인구 부족^SHORT_E).
   2026년 배정 10.9만(지자체 9.41만 + 탄력 1.5만), 2025년 배정 95,596명 중 11월까지 80,617명 입국(운영률 84.3%) (농식품부 2025-12 A).
   다섯 달 반쯤 머물고(D: E-8 5개월 + 연장 3개월) 해마다 바뀌므로, 사람 수가 아니라 '한 해 머문 사람(인년)'만큼 인구·일손에 얹는다.
   정착은 없다. 생산은 한 명 부가가치(임금 220만, 최저임금 수준 C), 세금은 한국에서 쓴 돈 30%의 부가세만 (D).
2. 유학생(손잡이 stu = 한 해 새로 들어오는 유학생, 만 명; stu_stay = 졸업생 중 한국에 남아 정착하는 몫, %):
   2025년 신규 입학 117,333명, 2026년 4월 유학생 307,464명(교육부 A) → 평균 2.6년 머묾(C).
   졸업생 = 들어온 사람 × GRAD(0.3, 2019~2025년 졸업 152,107명에 맞춘 어림 C), 3년 뒤(D).
   남는 몫 20%(C: 2026년 3월 졸업생 중 학사 71.8%·석사 71.3%·박사 81.3%가 완전 출국, 전문학사는 26.4%만, 법무부 A → 가운데 어림).
   유학생 자체는 인구에 얹고(20~29세 D, 18%가 일함: 유학생 취업자가 외국인 취업자 110.9만의 5.0%, 고용정보원 2026 A → C),
   남는 졸업생은 25~29세로 코호트에 들어가 나이 먹고 아이 낳고 내국인처럼 일하고 세금·보험료를 낸다.
3. 방문취업(H-2)은 손잡이를 두지 않는다. 2026년 2월 개편으로 재외동포(F-4)로 합쳐지는 중이라(H-2 81,447 → 7월 31,186명, 54% 전환,
   법무부 2026-08 A) 따로 셀 정책이 남지 않았고, F-4 동포는 통계청 순이동 안에 이미 있다.
금액은 조원(명목, 2025년 값에 명목 임금 지수를 곱해 씀), 사람은 명.
"""
import numpy as np
import law

E8 = law.E8                                  # 2027년 계절근로 배정 (천 명/년, v56. v54까지 2026년 처음 배정 109.1) A
UTIL = 0.843                                 # 배정 중 실제 입국 (2025년 운영률) A
CAP8 = 0.843 * 109100 * 1.15                 # 농어가가 원하는 입국의 지금 수준 (명/년, D: 2025→2026 배정 +14%를 보고 15% 여유)
MONTHS8 = 5.5                                # 한 사람이 머무는 달 (D)
WAGE8 = 220.0                                # 월 임금 (만원, 최저임금 수준 C)
STU = 11.7                                   # 2025년 신규 유학생 (만 명/년) A
STU_STAY = 20.0                              # 졸업생 중 남아 정착하는 몫 (%, C)
STAY_S = 2.6                                 # 유학생이 머무는 평균 햇수 (307,464 ÷ 117,333, C)
GRAD = 0.3                                   # 들어온 유학생 중 학위를 마치는 몫 (C)
LAG_S = 3                                    # 들어와서 졸업까지 (년, D)
WORK_S = 0.18                                # 유학생 중 일하는 몫 (C)
WAGE_S = 100.0                               # 일하는 유학생 월 임금 (만원, 시간제 D)
LABOR_SH, EMPLOYER = 0.62, 0.10              # 부가가치 = 임금 × (1 + 회사 부담) ÷ 노동소득분배율 (foreign.py와 같게)
SPEND8, SPEND_S = 0.3, 0.8                   # 임금 중 한국에서 쓰는 몫 (D)
VAT_IN = 0.655 * 0.10 / 1.10                 # 쓴 돈 중 부가세 (foreign.VAT_IN과 같게)
FAM_S = 0.2                                  # 남는 졸업생 한 명당 함께 들어오는 가족 (D)


def changed(c):
    return c.get("e8", E8) != E8 or c.get("stu", STU) != STU or c.get("stu_stay", STU_STAY) != STU_STAY


def _band(lo, hi, male):
    s = np.zeros((2, 101))
    s[0, lo:hi], s[1, lo:hi] = male / (hi - lo), (1 - male) / (hi - lo)
    return s


def path(years, short, c):
    """short: 해마다 (2025년 15~64세 ÷ 그해 15~64세)^SHORT_E. 돌려주는 값: 얹을 인구, 코호트에 넣을 정착, 일손·부가가치·세금 차이."""
    T = len(years)
    on = np.asarray(years) >= 2026
    # 1. 계절근로
    q = c.get("e8", E8) * 1000
    arr = lambda qq: np.minimum(qq * UTIL, CAP8 * short)
    d8 = np.where(on, arr(q) - arr(E8 * 1000), 0.0) * MONTHS8 / 12          # 인년 차이
    # 2. 유학생
    n, n0 = c.get("stu", STU) * 1e4, STU * 1e4
    d_in = np.where(on, n - n0, 0.0)                                         # 들어오는 유학생 차이 (명/년)
    stock = np.zeros(T)
    for i in range(1, T):
        stock[i] = stock[i - 1] * (1 - 1 / STAY_S) + d_in[i]
    grad = np.r_[np.zeros(LAG_S), d_in[:-LAG_S]] * GRAD                       # 졸업생 차이 (명/년)
    stay, stay0 = c.get("stu_stay", STU_STAY) / 100, STU_STAY / 100
    grad_all = np.r_[np.full(LAG_S, n0), np.where(on, n, n0)[:-LAG_S]] * GRAD   # 정책 쪽 졸업생 (그 전 입학생은 2025년 수준)
    grad_all = np.where(on, grad_all, 0.0)                                   # 남는 몫은 2026년 졸업생부터 바뀜
    d_settle = grad_all * stay - (grad_all - grad) * stay0                   # 남는 졸업생 차이 (명/년)
    pop = d8[:, None, None] * _band(25, 55, 0.8)[None] + stock[:, None, None] * _band(20, 30, 0.5)[None]
    settle = d_settle[:, None, None] * (1 + FAM_S) * _band(25, 30, 0.5)[None]
    unit = 12 / 1e8 * (1 + EMPLOYER) / LABOR_SH
    return dict(pop=pop, settle=settle if np.abs(d_settle).max() > 1e-9 else None,
                d8=d8, stock=stock, grad=d_settle,
                dW=d8 + WORK_S * stock,                                       # 일하는 사람 차이 (명)
                dVA=(d8 * WAGE8 + WORK_S * stock * WAGE_S) * unit,            # 부가가치 차이 (조원, 2025년 값)
                dTax=(d8 * WAGE8 * SPEND8 + WORK_S * stock * WAGE_S * SPEND_S) * 12 / 1e8 * VAT_IN)
