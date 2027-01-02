"""외국인 노동자·고용허가제(E-9, v30): 고용허가 쿼터와 체류 기간을 바꾸면 들어오고 남는 외국인 노동자 수가 달라지고,
그만큼 업종(제조·농림어업·건설·서비스)의 일손, 내국인 일자리·임금, 생산, 소비, 세금이 달라진다.

Policy.foreign이 "off"면 v27과 같다. "2026"이면:
1. 외국인 노동자 수: 업종마다 두 갈래를 같이 센다. 2026년 제도(쿼터 8만, 체류 4년 10개월)의 수(F0)와 정책의 수(F).
   두 갈래 모두 같은 세계의 경기를 보고 움직이므로, 정책을 안 바꾸면 차이(ΔF = F - F0)는 언제나 0이다 → 기준 세계·백테스트는 그대로.
2. 들어오는 사람(한 해) = min(업종 쿼터 + 탄력배정, 회사가 원하는 사람). 회사가 원하는 사람 = 2025년 실제 입국 속도 × 그 업종 매출 수준^DEM_E.
   쿼터는 천장일 뿐이다. 2025년 쿼터 13만 중 실제 발급은 5.3만쯤(11월까지 48,668명)이라, 쿼터를 올려도 회사가 더 원하지 않으면 늘지 않는다.
   쿼터를 정해도 고용허가·입국까지 LAG달 걸린다 (D).
3. 나가는 사람: 매달 X0(2025년 수의 변화와 입국으로 계산)씩. 그중 EXPIRE는 체류 기간이 끝나 나가는 몫이라, 체류 상한을 늘리면 그만큼 덜 나간다 (D).
4. 업종 일손 비율 x = ΔF / 그 업종 취업자. x만큼:
   - 내국인 일자리: 그 업종 회사의 필요한 사람 수 × (1 + EMP_E × x) (KDI 2025: 외국인 1%p 늘면 내국인 근로일수 +0.1%, 보완 관계) B
   - 내국인 저임금 노동자 임금: 그 업종에서 시급이 최저임금의 LOW배보다 적은 사람의 임금 × (1 + WAGE_E × x) (D, 연구마다 −2.2~+0.6)
   - 생산: 외국인 한 명의 부가가치 VA_F (임금·보험료를 노동소득분배율로 나눔, D)를 GDP에 더한다(공급 쪽, 기록만. 금리 준칙의 소비 격차에는 안 넣는다)
   - 소비: 외국인 임금 중 SPEND_IN만 한국에서 쓴다(나머지는 송금과 저축, A). 가계 소비에 더한다
   - 세금: 외국인 임금의 TAX_F(소득세·사회보험, 근로자+회사, 돌려줄 국민연금은 뺌) + 쓴 돈의 부가세를 나라 살림에 더한다 (B−)
금액은 만원.

출처
- 2026년 E-9 쿼터 8만(업종별 제조 5만·농축산 1만·어업 7천·건설 2천·서비스 1천·탄력배정 1만), 2025년 13만(제조 7.2만+조선 2.5천, 탄력 3.2만),
  2025년 11월까지 E-9 사증 발급 48,668명 (외국인력정책위원회 2025-12-22, 뉴시스·일본 JILPT 정리) A
- E-9 입국: 2023년 100,148명, 2024년 78,025명, 2025년 6월 10일까지 28,520명(제조 21,443·농축산 4,031·어업 2,198·건설 513·서비스 264)
  (고용노동부, Korea Times 2025-06-22) A. "쿼터는 상한일 뿐 실제 입국과 다르다"(고용노동부)
- E-9 체류 노동자: 2024년 271,925, 2025년 282,839, 2026년 7월 287,424명(제조 229,844·농축산 33,878·어업 15,441·건설 6,724·서비스 1,410)
  (고용노동부, Korea Times 2026-09-02) A
- 비전문취업 외국인 월 임금: 200~300만 70.8%, 300만 이상 28% (2024년 이민자 체류실태 및 고용조사, 통계청 2025-03-18) A → 평균 280만 어림 (C)
- 내국인 효과: 정영욱(KDI 2025-12, 「외국인 근로자 유입의 경제적 영향과 이주 결정요인 분석」) 취업 목적 외국인 1%p ↑ → 내국인 근로일수 +0.1%,
  소득 유의하지 않음(코로나19 뒤 −2.2%). 한국은행(2024-09-30) 외국인 비중 1% ↑ → 내국인 고용 단기 +1.16%p·임금 +0.64% (청년 늘고 중장년 줄어듦) B
- 외국인 근로자 본국 송금 2024년 34.9억 달러(한국은행, 공식 경로만) B. 한국에서 쓰는 몫 SPEND_IN은 2025년 이민자체류실태및고용조사의 비전문취업 지출 구성 (A, v64)
- 체류 상한 4년 10개월, 회사들이 원하는 체류 기간 평균 6.3년 (중소기업중앙회 조사, Korea Times 2026-12-04) A
"""
import numpy as np
import industry, law
from base import pick

SECTORS = (0, 1, 2, 3)                                        # 농림어업, 제조업, 건설, 도소매·숙박음식(서비스) (industry.NAMES)
QUOTA = np.array([17000, 50000, 2000, 1000], float)           # 2026년 업종별 쿼터 (농축산 1만 + 어업 7천) A
FLEX = 10000.0                                                # 2026년 탄력배정 A (모자란 업종에 나눔)
Q2026 = QUOTA.sum() + FLEX                                    # 8만
WANT = np.array([6229, 21443, 513, 264], float) / 28449 * 53100   # 회사가 원하는 입국(한 해): 2025년 상반기 업종 몫 × 한 해 발급 5.31만 (C)
F_START = np.array([33878 + 15441, 229844, 6724, 1410], float)    # 2026년 7월 체류 노동자 A
X0 = 0.0127                                                   # 매달 나가는 몫: 2025년 271,925 → 282,839, 입국 5.3만이면 한 해 4.2만(15.2%) 나감 (C)
STAY0 = 4.83                                                  # 체류 상한 4년 10개월 A (Policy.e9_stay 기본값과 같게)
EXPIRE = 0.5                                                  # 나가는 사람 중 체류 기간이 끝나 나가는 몫 (D)
LAG = 3                                                       # 쿼터를 바꾸고 고용허가·입국까지 (달, D)
DEM_E = 3.0                                                   # 회사가 원하는 입국의 업종 매출 탄력성 (D. 2023→2025 입국이 반으로 준 것은 경기만으로 설명이 안 돼 크게 잡지 않음)
EMP_E = 0.1                                                   # 외국인 1%p ↑ → 내국인 일자리 +0.1% (B, KDI 2025)
WAGE_E = -0.5                                                 # 외국인 1%p ↑ → 같은 업종 저임금 내국인 임금 −0.5% (D, 연구 범위 −2.2~+0.6의 가운데쯤)
LOW = 1.5                                                     # 최저임금의 1.5배보다 시급이 적으면 저임금 (D)
WAGE_F = 280.0                                                # 외국인 노동자 월 임금 (만원, B. 2025년 조사에서 200~300만 68.9%, 300만 넘게 30.5%라 가운데 277만쯤, v64에 확인)
EMPLOYER_F = 0.10                                             # 회사 부담 보험료·숙식 등 (임금 대비, D)
LABOR_SH = 0.62                                               # 노동소득분배율 (B, 2024년 약 62%) → 부가가치 = 인건비 / 0.62
SPEND_IN, SPEND_IN_V60 = 0.32, 0.4                            # 임금 중 한국에서 쓰는 몫 (v64, A). 2025년 이민자체류실태조사에서 비전문취업자는 번 돈의 생활비 20.3, 주거비 3.0, 그 밖 8.5%를 쓰고 송금 56.5, 저축 11.6%였다. v60까지 0.4 (D)
TAX_F, TAX_F_V60 = 0.125, 0.15                                # 임금 중 나라에 남는 소득세·사회보험(근로자+회사) (v64, B−, 폭 0.11~0.2). 세법과 요율로 소득세 2.0 + 건강보험·요양 8.1 + 고용·산재 1.7%. 국민연금 9.5%는 나갈 때 대부분 돌려주니 안 돌려주는 1%쯤만 셈. v60까지 0.15 (D)
VAT_IN = 0.655 * 0.10 / 1.10                                  # 쓴 돈 중 부가세 (industry.TAXABLE 몫에 10%)
GDP_M = 2557e8 / 12                                           # 2025년 명목 GDP 2,557조원의 한 달 (만원) B


def on(w):
    return w.policy.foreign != "off" and industry.on(w) and w.policy.labor != "off"


def quota(p):
    """기준 쿼터 (합, 그중 탄력배정). 2027년은 업종별 7만이 그대로이고 탄력배정만 5천으로 준다 (v56)."""
    return law.E9 if law.on(p) else (Q2026, FLEX)


def changed(w):
    return w.policy.e9 != quota(w.policy)[0] / 1000 or w.policy.e9_stay != STAY0


def setup(w):
    """industry.setup 다음에 부른다."""
    w.fw = np.zeros(4)                                        # 정책 - 기준 쿼터 (명)
    w.fw_out = 0.0                                            # 생산 차이 (GDP 대비 %)
    w.fw_n = 0.0                                              # 차이 합 (만 명)
    w.fw_seat = 1.0
    w.fw_spend = 0.0
    if not on(w):
        return
    w.fw_f = F_START.copy()                                   # 정책
    w.fw_f0 = F_START.copy()                                  # 2026년 제도


def arrivals(want, q, now):
    """업종마다 한 달 입국. 쿼터 q 안에서 원하는 만큼, 넘치면 탄력배정을 넘친 만큼 나눈다. now는 기준 쿼터 (합, 탄력배정)."""
    flex = now[1] * q / now[0]
    q = QUOTA * q / now[0]
    take = np.minimum(want, q)
    over = np.maximum(want - q, 0)
    if over.sum() > 0:
        take = take + over * min(1.0, flex / over.sum())
    return take / 12


def work(w):
    """company.step 다음, self_emp.step 앞에서 부른다. 수를 셈하고 일자리·임금 효과를 낸다."""
    if not on(w):
        return
    lv = industry.levels(w)[0][list(SECTORS)]
    want = WANT * np.maximum(lv, 0.1) ** DEM_E
    p = w.policy
    now = quota(p)
    q = p.e9 * 1000 if w.month > LAG else now[0]
    stay = p.e9_stay if w.month > LAG else STAY0
    out = X0 * (1 - EXPIRE + EXPIRE * STAY0 / max(stay, 0.5))
    w.fw_f = w.fw_f * (1 - out) + arrivals(want, q, now)
    w.fw_f0 = w.fw_f0 * (1 - X0) + arrivals(want, now[0], now)
    w.fw = w.fw_f - w.fw_f0
    if not changed(w):                                        # 정책을 안 바꾸면 차이는 정확히 0
        w.fw = np.zeros(4)
    w.fw_n = float(w.fw.sum() / 1e4)
    x = np.zeros(7)
    x[list(SECTORS)] = w.fw / (industry.EMP[list(SECTORS)] * 1000)
    w.fw_x = x
    w.fw_out = float(w.fw.sum() * WAGE_F * (1 + EMPLOYER_F) / LABOR_SH * w.wn / GDP_M * 100)
    if not w.fw.any():
        w.fw_seat, w.fw_spend = 1.0, 0.0
        return
    w.fw_seat = 1 + EMP_E * x[w.sector]                       # 회사마다 필요한 내국인 수의 배수 (company.step이 다음 달 씀)
    staff = w.firm >= 0
    s = np.where(staff, w.sector[np.maximum(w.firm, 0)], 0)
    low = staff & (np.max(w.hourly, 0) < LOW * max(p.min_wage, 1.032))
    cut = np.where(low, WAGE_E * x[s] * w.wage_frac, 0.0)
    w.earn = w.earn * (1 + cut)
    w.fw_spend = float(w.fw.sum() * WAGE_F * w.wn)            # 외국인 노동자 임금 차이 (만원, 실제)


def spend(w):
    """household 다음, money.step 앞에서 부른다. 외국인이 한국에서 쓴 돈을 소비에, 세금을 나라 살림에 더한다."""
    if not on(w) or not w.fw_spend:
        return
    unit = w.scale * 1e4                                      # 모형의 집 하나 = 실제 몇 가구
    use = w.fw_spend * pick(w, SPEND_IN, SPEND_IN_V60, 64)
    w.demand += use / unit / w.p / w.total
    w.treasury += (w.fw_spend * pick(w, TAX_F, TAX_F_V60, 64) + use * VAT_IN) / unit
