"""자영업(v21): 가게 주인 집마다 가게가 하나 있고, 매출·비용·이자·폐업이 경기·최저임금·금리에 반응한다.

Policy.selfemp가 "off"면 v18처럼 움직인다(사업소득은 일하는 집이면 회사 일감에 따라, 아니면 늘 그대로).
"2026"이면:
1. 가게 주인 집: 실제 자영업자 578.4만 명을 한 집에 한 명으로 보고 2,250만 가구의 25.7%를 고른다. 소득 분위마다 고르는 몫은
   그 분위 소득 중 사업소득 몫에 비례하고(D), 분위 안에서는 사업소득이 많은 집부터 고른다. 이 집들의 사업소득(모형 전체 사업소득의 약 51%)이
   가게 이익이다. 나머지 집에 흩어진 사업소득(부업 같은 것)은 v18처럼 둔다.
   집의 소득 구성(세금·복지·임금)은 하나도 안 바꾼다. 그래서 기준 세계는 v18과 거의 같다.
2. 가게: 산업(비임금근로자 산업 구성), 평소 월 매출 R0, 대출(자영업자의 55%가 빌림)을 정한다.
   이익 = 매출 − 재료·그 밖 비용 − 인건비 − 월세 − 이자.
   - 매출 = R0 × 그 산업의 매출 수준(가계 소비·정부·투자·수출, industry.py) × 물가 중 경기 몫(p_gap) × (1 + 오른 인건비 중 값을 올려 되찾은 몫)
   - 재료·그 밖 비용 = 매출 몫 MAT × 실제 판 양 × 물가 전체(w.p, 유가·수입물가·인건비 전가 포함)
   - 인건비 = 매출 몫 LAB × 임금 수준 × 최저임금으로 오른 소규모 회사 인건비 배수(labor.py)^(1 − 탄력성×1년에 걸친 몫). 사람을 줄여 일부를 되찾는다
   - 월세 = 매출 몫 RENT. 명목으로 고정 (D)
   - 이자 = 대출 × (처음 대출금리 + 변동금리 몫 × 금리 변화) / 12 − 정부 이자 지원(Policy.shop_aid)
   평소 이익(R0 × 이익률 − 이자)이 그 집의 1년 사업소득 / 12 / (1 − 평소 닫힌 몫)이 되게 R0을 정한다. 닫힌 가게는 이익이 없으므로
   평균하면 조사의 사업소득과 같다.
3. 폐업: 달마다 기본 폐업 확률 H0(2025년 개인사업자 폐업률 9.06%/12)에 이익이 평소보다 줄어든 만큼 배수(1 + E × 줄어든 몫)를 곱한다.
   이익은 3달 평균으로 본다. 가게 주인 집이 3달 넘게 빚을 못 내면(연체 90일) 바로 닫는다. 닫힌 가게는 GAP달 뒤 새 가게로 다시 연다(새로 들어오는 가게, D).
   닫을 때 대출은 RECOVER만큼 보증금·설비로 갚고 나머지는 은행이 지운다(w.shop_written). 다시 열 때 같은 크기로 새로 빌린다.
4. 가계: 가게 주인 집이 번 돈(w.earn) 중 사업소득 몫을 가게 이익으로 바꾼다. 그래서 세금·생계급여·소비(일감이 줄어 덜 번 돈, korea.py)가 모두 따라 움직인다.
5. 연체율: 빌린 가게 중 그 집이 이번 달 원리금을 못 낸 가게의 대출 / 전체 대출.
6. 가게 주인의 이동 (v35, Policy.shop_move가 "off"가 아니면). 가게 자리 하나에 주인 한 명. 가게가 닫히면 주인은 세 길 중 하나로 간다:
   - 재창업(RE 26.9%): 지금처럼 GAP달 뒤 다시 연다.
   - 취업(JOB 41.4%): 임금 일자리를 찾는다. 달마다 찾는 확률은 그달 실업자가 일을 찾는 확률(company.py, 빈자리·경기 반영)과 같다.
     찾으면 가게 평소 이익의 ALT배를 임금으로 번다(임금 수준 wn을 따라). 찾는 동안은 번 돈이 없고, 실업자로 센다(아래).
   - 쉼(OUT 31.7%): 일을 안 한다. 번 돈이 없다.
   취업·쉼으로 빈 자리는 새 주인이 연다(창업). 새 주인 대부분은 직장인이고(78.3%), 나머지(NEC 21.7%)는 '임금 일자리를 못 구해서'
   여는 사람이다. 그래서 자리가 다시 차는 확률은 달마다 1/GAP × ((1 − NEC) + NEC / 일자리 구하기 쉬운 정도): 일자리가 귀하면 빨리 찬다.
   집 단위 장부라서 새 주인도 그 자리의 집으로 센다(그 집 번 돈이 다시 가게 이익이 된다). 일하던 전 주인은 그달 그만둔다.
   - 가게가 많으면 나눠 판다(과밀): 매출 × (평소 열린 가게 수 / 지금 열린 가게 수)^CROWD.
   - 실업률: 일을 찾는 전 주인이 평소(미리 돌린 정상 상태)보다 많은 만큼 실업자에 더한다(self_emp.jobless). 평소 몫은 이미 실제 실업률에 있다.
   - 평소에도 전 주인 일부가 임금을 받으므로, 미리 돌린 뒤 매출 규모를 맞출 때 그 임금까지 더해 조사의 사업소득 합이 되게 한다.

출처
- 자영업자 578.4만 명(고용원 있는 148.1만, 없는 430.3만), 비임금근로자 산업 구성 농림어업 19.2%, 도소매 17.6%, 숙박음식 12.6%
  (국가데이터처 2026년 8월 경제활동인구조사 비임금근로 부가조사, 2026-11-04) A. 나머지 산업 몫은 어림 D
- 개인사업자 폐업 89만 곳, 폐업률 9.06% (국세청 2025년 폐업자 현황, 중기부 2026-06-30) A
- 임차 소상공인 평균 매출 2억 1,200만, 영업이익 4,800만, 월세 112만 (2025년 상가건물임대차 실태조사, 2024년 기준, 중기부·소진공 2026-05) A
- 소상공인 사업체당 종사자 1.57명 (2024년 소상공인 실태조사, 중기부 2026-03-13) A. 고용원 연 임금 2,000만은 어림 D
- 자영업자 대출 1,095.5조, 개인사업자대출 차주 320.1만 명, 연체율 2.04%(취약 12.68%, 비취약 0.77%) (한국은행 금융안정보고서 2026-06-24, 2026년 1분기 말) A.
  그중 사업자대출 몫 65%는 어림 D(나머지는 가계대출로 이미 가계 빚에 들어 있다)
- 자영업자 대출 변동금리 몫 65.5% (금융당국·한국은행 추산 보도, 데일리안 2026-08-31) B
- 폐업 소상공인의 그 뒤: 취업했거나 준비 41.4%, 재창업했거나 준비 26.9%, 경제활동 안 함·쉼 29.3% (중기부 폐업 소상공인 조사, 머니투데이방송
  2026-09-30) B. 견줄 것: 한국노동패널 1998~2020 폐업 뒤 5년 누적 임금근로 12.07%·재창업 7.43%·실업·비경활 8.33% → 43:27:30
  (Post-closure Career Paths of Self-Employed Workers, KDI국제정책대학원) B. 나머지 2.4%는 쉼에 넣었다
- 최근 1년 안에 사업을 시작한 자영업자 30.5만 명, 그중 '임금근로 일자리를 구하기 어려워서' 21.7%(1년 새 +3.8%p) (2026년 8월 비임금근로
  부가조사, SBS Biz 2026-11-04) A
"""
import numpy as np
from base import dice, fixed, pick
import industry, labor, tax

COUNT = 578.4                                    # 자영업자 (만 명, 2026-08) A
SECTOR = np.array([0.192, 0.06, 0.07, 0.302, 0.22, 0.066, 0.09])   # industry.NAMES 순서. 농림 0.192, 도소매·숙박음식 0.176+0.126 A, 나머지 D
MARGIN, MARGIN_V60 = 0.185, 4800 / 21200          # 이자 전 이익률 (영업이익 / 매출). v61: 농가가 아닌 가게만. 1년 매출이 SALES가 되게 맞춤 (C). 두 조사 사이다: 소상공인 전체 12.6%(2023년 2,500만/1억 9,900만),
                                                 # 가게를 빌린 소상공인 22.6%(2024년 4,800만/2억 1,200만. v60까지 모두에게 이 값을 썼다)
FARM, FARM_BIZ = 0.293, 1170.7                   # 농가의 이익률(농업소득률)과 농업소득 (만원, 2025년 농가경제조사, KOSIS DT_1EA1201) A (v61)
SALES = 19900                                    # 농가가 아닌 소상공인의 1년 매출 (만원, 2023년 소상공인실태조사. 2024년 조사부터 안 묻는다) A
TILT = 1.505                                     # 사업소득이 적은 집일수록 농가가 되는 정도 (클수록 덜 쏠린다). 농가의 사업소득 평균이 FARM_BIZ가 되게 맞춤 (C, v61)
RENT = 112 * 12 / 21200                          # 월세 / 매출 A
LAB = 0.57 * 2000 / 21200                        # 고용원 인건비 / 매출: 사업체당 고용원 0.57명(1.57 − 주인) × 연 2,000만 (A×D). 고용원 있는 가게에만 몰아 준다
BOSS = 148.1 / 578.4                             # 고용원 있는 자영업자 몫 A
BIND = 0.5                                       # 최저임금이 1% 오를 때 가게 고용원 임금이 오르는 % (가게 고용원은 최저임금 근처가 많다, D)
BORROW = 320.1 / COUNT                           # 대출 있는 가게 몫 A
LOAN, LOAN_V60 = 750.3, 1095.5 * 0.65             # 사업자대출 (조, 2026년 3분기 말, 한국은행 금융안정보고서 2026-12-23) A. v60까지는 자영업자 대출 1,095.5조의 65%로 어림 (D)
VAR = 0.655                                      # 변동금리 몫 B
H0 = 0.0906 / 12 * 0.925                         # 평소 달마다 폐업 확률. 이익이 줄면 늘고 늘면 덜 줄어(아래 E) 평균이 커지므로, 모형 평소 폐업률이 9.06%가 되게 0.925를 곱함 (A×C)
E = 2.0                                          # 이익이 평소보다 10% 줄면 폐업 확률 20% 늘어 (D)
SMOOTH = 1 / 3                                   # 폐업을 정할 때 보는 이익: 3달 평균 (D)
GAP = 6                                          # 닫힌 가게가 새 가게로 다시 열리기까지 (달, D)
LATE = 3                                         # 집이 몇 달 못 내면 가게를 닫나 (연체 90일, A)
RECOVER = 0.5                                    # 닫을 때 대출 중 보증금·설비로 갚는 몫 (D)
RHO = 0.95                                       # 가게마다의 운(매출 몇 %가 평소와 다른가)이 다음 달까지 남는 몫 (D)
SIGMA = 0.3                                      # 가게 운의 표준편차. 평소 자영업 대출 연체율 2.04%에 맞춘 값 (C)
BURN = 120                                       # 처음 상태를 만들려고 미리 돌리는 달 수
CUSHION = 3                                      # 손실 몇 달 치 현금이 없으면 이자를 못 낸다(연체)고 보나 (D)
CLOSED0 = H0 * GAP / (1 + H0 * GAP)              # 평소 닫혀 있는 가게 몫 (약 4.3%)
# 취약 자영업자와 연체 (v27, Policy.fragile)
VULN, VULN_V60 = (2.04 - 0.76) / (12.54 - 0.76), (2.04 - 0.77) / (12.68 - 0.77)   # v61: 2026년 3분기 (전체 2.04, 취약 12.54, 비취약 0.76. 한국은행 2026-12-23) A. 그 전은 1분기
                                                 # 대출 중 취약차주 몫 (연체율 2.04 = 몫 × 12.54 + (1 − 몫) × 0.76, A에서 계산)
LOW = 0.3                                        # 저소득 = 소득 하위 30% (한국은행 취약차주 정의) A
DTI_HI = 1.5                                     # 빚이 1년 소득의 1.5배 넘으면 다중채무·고부채 후보로 본다 (D)
V_CUT, N_CUT, CUT_V60 = 0.82, -0.35, (0.82, -0.27)   # 3달 평균 이익이 평소의 이만큼 아래면 원리금을 못 낸다: 취약, 비취약 (C, 새출발기금을 켠 채 연체율 12.54%, 0.76%에 맞춤, v61. 그 전은 12.68%, 0.77%, v28)
LATE_F = 6                                       # 몇 달 연체면 가게를 닫나 (v27. 그 전엔 버티며 연체로 남는다, D)
H0_F, H0_F_V60 = H0 * 0.76, H0 * 0.80            # v27의 평소 폐업 확률 (연체로 닫는 몫을 빼서 v26의 평소 폐업률을 지킨다, C, v28에서 다시)
# 새출발기금 (v28, Policy.fresh·fresh_cut, Policy.fragile이 켜져 있을 때만)
RCUT = 5.2                                       # 중개형(90일 미만 연체): 금리를 낮춰 주는 폭 (%p, 2026년 3월 평균, A)
P_MID, P_BUY = 0.048, 0.031                      # 연체한 가게가 이번 달 신청해 약정하는 확률: 중개형, 매입형 (C, 1년 약정 약 6.1조, 매입형 52%에 맞춤)
# 가게 주인의 이동 (v35, Policy.shop_move)
PATH = np.array([0.269, 0.414, 0.317])           # 닫은 주인이 가는 길: 재창업, 취업, 쉼 (B, 2.4% 모름은 쉼에)
ALT = 0.8                                        # 취업한 전 주인의 임금 / 가게 평소 이익 (D)
NEC = 0.217                                      # 새 주인 중 '일자리를 못 구해서' 여는 몫 (A)
CROWD = 0.5                                      # 열린 가게가 1% 많으면 가게마다 매출이 0.5% 준다 (새 가게가 매출 절반은 새로 만들고 절반은 뺏는다, D)
HOLD = 10 ** 6                                   # 새 주인을 기다리는 빈 자리 표시 (shop_closed)
RE, SEEK, WORK, OUT = 1, 2, 3, 4                 # w.shop_path: 닫힌 자리 주인의 상태 (0 = 가게를 연 상태)
# 실업률 (v48, Policy.numbers)
U0 = 2.8                                         # 평소 실업률 (%, 2025년, company.setup의 출발값과 같다) A
SEEN_U = 0.3                                     # 일자리가 평소보다 하나 줄 때 실업자로 잡히는 몫. 나머지는 구직을 멈춘다(비경제활동). 취업자가 10명 줄 때 실업자는 3명쯤 늘었다
                                                 # (경제활동인구조사 2003~2026, 이번에 잼. 노동패널로는 2명쯤, 고영근·안태현 2018 표 8) B, 폭 0.13~0.44. 외환위기만큼 큰 충격에는 작다(macro_backtest.py)


def on(w):
    return getattr(w.policy, "selfemp", "off") != "off"


def setup(w):
    """build() 끝에서 (세금·복지·임금을 정한 뒤) 부른다. 시작 상태의 집 소득은 바꾸지 않는다."""
    w.shop_n = 0
    w.shop_level = w.shut_rate = w.shop_late = w.shop_late_v = w.shop_late_n = 0.0
    w.shut = 0
    w.shop_written = 0.0
    w.fresh_mid = w.fresh_buy = w.fresh_off = 0.0                        # 이번 달 새출발기금 약정 (중개형 채무, 매입형 채무, 감면액; 조, v28)
    w.shop_gap = w.shop_extra = 0.0
    w.shop_seek0, w.shop_new = 0.0, 0                                    # 평소 구직하는 전 주인 수, 이번 달 새로 연 자리 (v35)
    if not on(w):
        return
    q = np.empty(w.n, int)
    q[np.argsort(w.income, kind="stable")] = np.arange(w.n) * 5 // w.n
    biz = w.income * (w.share[:, 1] if hasattr(w, "share") else tax.SHARE[q, 1])
    tilt = tax.SHARE[:, 1] / tax.SHARE[:, 1].mean() * COUNT / 2250        # 분위마다 가게 주인 몫 (D)
    shop = np.zeros(w.n, bool)
    for k in range(5):
        idx = np.flatnonzero(q == k)
        shop[idx[np.argsort(-biz[idx], kind="stable")[:round(tilt[k] * len(idx))]]] = True
    s = np.flatnonzero(shop)
    w.shop_ids = s
    w.shop_n = len(s)
    w.shop_biz = biz[s]                                                   # 1년 사업소득 (조사 기준)
    w.shop_frac = np.divide(biz[s], w.pay[s], out=np.zeros(len(s)), where=w.pay[s] > 0)   # 번 돈 중 사업소득 몫
    w.shop_sector = np.minimum(np.searchsorted(np.cumsum(SECTOR), dice(7, 0, 400, s), side="right"), 6)
    w.shop_margin = np.full(len(s), MARGIN_V60)                          # 가게마다 이익률
    if fixed(w):                                                         # v61: 사업소득이 적은 집부터 농가로 두고, 농가와 그 밖의 이익률을 나눈다
        u = dice(7, 0, 400, s)
        score = np.argsort(np.argsort(w.shop_biz, kind="stable"), kind="stable") / len(s) + TILT * u
        farm = np.zeros(len(s), bool)
        farm[np.argsort(score, kind="stable")[:round(SECTOR[0] * len(s))]] = True
        rest = np.cumsum(SECTOR[1:]) / SECTOR[1:].sum()
        w.shop_sector = np.where(farm, 0, 1 + np.minimum(np.searchsorted(rest, dice(7, 0, 402, s), side="right"), 5))
        w.shop_margin = np.where(farm, FARM, MARGIN)
    margin = w.shop_margin
    borrow = dice(7, 0, 401, s) < BORROW
    r0 = w.loan_rate / 1200
    goal = w.shop_biz / 12 / (1 - CLOSED0)                               # 열린 가게의 평소 이익 (월)
    # 대출 = lam × 1년 매출 (빌린 가게만). R0 = 이익 / (이익률 − lam × 12 × 금리). 전체 대출이 LOAN이 되게 lam을 찾는다
    want = (LOAN if fixed(w) else LOAN_V60) * 1e8 / w.scale / 1e4    # 조 → 만원, 모형 집 단위
    lo, hi = 0.0, margin.min() / (12 * r0) * 0.9
    for _ in range(50):
        lam = (lo + hi) / 2
        r = goal / (margin - borrow * lam * 12 * r0)
        lo, hi = (lam, hi) if (borrow * lam * 12 * r).sum() < want else (lo, lam)
    w.shop_lam = lam
    w.shop_R0 = goal / (margin - borrow * lam * 12 * r0)
    w.shop_loan0 = borrow * lam * 12 * w.shop_R0
    w.shop_loan = w.shop_loan0.copy()
    w.shop_goal = goal
    w.shop_r0 = w.loan_rate
    w.shop_lab = np.where(dice(7, 0, 405, s) < BOSS, LAB / BOSS, 0.0)    # 가게마다 인건비 / 매출
    w.shop_mat = 1 - margin - RENT - w.shop_lab                          # 가게마다 재료·그 밖 비용 / 매출
    w.shop_due = np.zeros(len(s), int)                                   # 가게 대출 이자를 못 낸 달 수
    w.shop_closed = np.zeros(len(s), int)                                # 닫힌 채 남은 달
    w.shop_sm = np.ones(len(s))                                          # 3달 평균 이익 / 평소
    w.shop_vuln = np.zeros(len(s), bool)                                 # 취약 자영업자 (v27)
    w.shop_rcut = np.zeros(len(s))                                       # 새출발기금 중개형으로 낮춘 금리 (%p, v28)
    w.shop_fresh = np.zeros(len(s), int)                                 # 0 아직, 1 중개형, 2 매입형 (v28)
    w.shop_path = np.zeros(len(s), int)                                  # 닫힌 자리 주인의 상태 (v35)
    w.shop_open0 = len(s)
    if fragile(w):
        # 빌린 가게 중 저소득(하위 30%)이거나 빚이 소득의 DTI_HI배 넘는 집에서, 다중채무인 몫(주사위)을 골라 대출의 VULN이 되게 (C)
        rank = np.argsort(np.argsort(w.income, kind="stable"), kind="stable")[s] / w.n
        cand = (w.shop_loan0 > 0) & ((rank < LOW) | (w.debt[s] > DTI_HI * np.maximum(w.income[s], 1)))
        u = dice(7, 0, 408, s)
        lo, hi = 0.0, 1.0
        for _ in range(40):
            q = (lo + hi) / 2
            share = w.shop_loan0[cand & (u < q)].sum() / w.shop_loan0.sum()
            lo, hi = (q, hi) if share < (VULN if fixed(w) else VULN_V60) else (lo, q)
        w.shop_vuln = cand & (u < q)
    burn_in(w)
    w.shop_loan = np.where(w.shop_closed > 0, 0.0, w.shop_loan)
    w.shop_profit = np.where(w.shop_closed > 0, 0.0, w.shop_R0 * (w.shop_margin + (1 - w.shop_mat) * w.shop_z) - w.shop_loan * (w.shop_r0 - w.shop_rcut) / 1200)


def fragile(w):
    return on(w) and w.policy.fragile != "off"


def limit(w):
    """3달 평균 이익이 평소의 이만큼 아래면 원리금을 못 낸다 (가게마다, v27)."""
    v, n = (V_CUT, N_CUT) if fixed(w) else CUT_V60
    return np.where(w.shop_vuln, v, n)


def move(w):
    return on(w) and getattr(w.policy, "shop_move", "off") != "off"


def tight(w):
    """일자리 구하기 쉬운 정도: 그달 실업자가 일을 찾는 확률 / 평소 (company.step이 남긴다). 1 = 평소."""
    return max(getattr(w, "find_now", w.rule.find) / w.rule.find, 0.1)


def jobless(w):
    """실업자에 더할 수 (모형 집 단위): 일을 찾는 전 주인이 평소보다 많은 만큼 (v35). 끄면 0."""
    if not move(w):
        return 0.0
    return float((w.shop_path == SEEK).sum()) - w.shop_seek0


def u_rate(w):
    """실업률 (%): 회사 실업자 + 늘어난 전 주인 구직자 (v35). v48부터 평소(U0)보다 는 몫은 SEEN_U만 실업자로 잡힌다."""
    raw = (w.jobless.sum() + jobless(w)) / w.works.sum() * 100
    return pick(w, U0 + SEEN_U * (raw - U0), raw)


def wage(w):
    """취업한 전 주인이 버는 임금 (월, 만원, 가게 자리마다)."""
    return np.where(w.shop_path == WORK, ALT * np.maximum(w.shop_goal, 0) * getattr(w, "wn", 1.0), 0.0)


def moves(w, shut, month, find, t=1.0):
    """v35: 이번 달 닫은 가게 주인의 길을 정하고, 전 주인의 취업·실직, 빈 자리의 새 주인(창업)을 돌린다. 새 주인이 든 자리는 shop_closed를 0으로 둔다(그 뒤 step이 다시 연 가게로 센다)."""
    s = w.shop_ids
    # 전 주인의 일자리: 찾거나 잃는다 (이번 달 닫은 주인은 다음 달부터)
    u = dice(w.seed, month, 411, s)
    got = (w.shop_path == SEEK) & (u < find)
    lost = (w.shop_path == WORK) & (u < w.rule.quit)
    w.shop_path[got], w.shop_path[lost] = WORK, SEEK
    # 빈 자리에 새 주인이 든다 (재창업 길은 GAP달 뒤 shop_closed가 0이 되어 연다)
    wait = (w.shop_path >= SEEK) & (w.shop_closed > 0)
    fill = wait & (dice(w.seed, month, 412, s) < ((1 - NEC) + NEC / t) / GAP)
    w.shop_closed[fill] = 0
    w.shop_new = int(fill.sum())
    # 이번 달 닫은 가게 주인의 길
    u = dice(w.seed, month, 410, s)
    path = np.where(u < PATH[0], RE, np.where(u < PATH[0] + PATH[1], SEEK, OUT))
    w.shop_path[shut] = path[shut]
    w.shop_closed[shut & (w.shop_path != RE)] = HOLD


def crowd(w, open_):
    """과밀: 열린 가게가 평소보다 많으면 가게마다 덜 판다 (v35)."""
    if not move(w):
        return 1.0
    return (w.shop_open0 / max(int(open_.sum()), 1)) ** CROWD


def relief(w, open_, month, count=True):
    """새출발기금 (v28): 연체 90일 미만이면 중개형(금리 RCUT%p 인하), 90일 넘으면 매입형(원금 fresh_cut 감면). 한 가게에 한 번씩."""
    k = w.policy.fresh
    if not fragile(w) or k <= 0:
        return
    s = w.shop_ids
    u = dice(w.seed, month, 409, s)
    has = open_ & (w.shop_loan > 0)
    mid = has & (w.shop_due >= 1) & (w.shop_due < LATE) & (w.shop_fresh == 0) & (u < min(1.0, P_MID * k))
    buy = has & (w.shop_due >= LATE) & (w.shop_fresh < 2) & (u < min(1.0, P_BUY * k))
    w.shop_rcut[mid] = RCUT
    w.shop_fresh[mid] = 1
    cut = w.shop_loan[buy] * w.policy.fresh_cut
    if count:
        unit = w.scale * 1e-4
        w.fresh_mid = float(w.shop_loan[mid].sum()) * unit
        w.fresh_buy = float(w.shop_loan[buy].sum()) * unit
        w.fresh_off = float(cut.sum()) * unit
        w.shop_written += float(cut.sum())                                   # 감면한 원금은 은행·기금이 진다 (나라 살림 밖)
    w.shop_loan[buy] -= cut
    w.shop_fresh[buy] = 2
    w.shop_due[mid | buy] = 0


def burn_in(w, months=BURN):
    """평소 경기(매출 수준 1)에서 가게 운과 폐업·재개업을 미리 돌려 처음 상태를 정상 상태로 만든다. 안 그러면 운 나쁜 가게가 먼저 닫히고
    새 가게는 보통 운으로 시작해 아무 일 없어도 가게 이익이 2년에 3~4% 오른다. 이 동안의 연체는 보지 않는다.
    끝에 매출 규모(R0)를 한꺼번에 곱해 열린 가게의 이익 합이 사업소득 합 / 12가 되게 맞춘다 (집마다는 운만큼 다르다)."""
    s = w.shop_ids
    w.shop_z = SIGMA * normal(w.seed, 0, 406, s)
    interest0 = w.shop_loan0 * w.shop_r0 / 1200
    seek0 = open0 = 0.0
    for m in range(months):
        w.shop_z = RHO * w.shop_z + SIGMA * np.sqrt(1 - RHO ** 2) * normal(w.seed, 1000 + m, 407, s)
        open_ = w.shop_closed == 0
        interest = w.shop_loan * (w.shop_r0 - w.shop_rcut) / 1200                # 새출발기금으로 줄어든 이자 (v28. 없으면 처음 이자 그대로)
        ratio = (w.shop_R0 * (w.shop_margin + (1 - w.shop_mat) * w.shop_z) - interest) / w.shop_goal
        w.shop_sm = np.where(open_, w.shop_sm + SMOOTH * (ratio - w.shop_sm), 1.0)
        if fragile(w):                                                   # v27: 연체도 미리 돌린다 (안 그러면 첫 해에 연체율이 0에서 올라간다)
            owe = open_ & (w.shop_loan0 > 0) & (w.shop_sm < limit(w))
            w.shop_due = np.where(owe, w.shop_due + 1, 0)
            relief(w, open_, 1000 + m, count=False)                       # v28: 새출발기금도 미리 돌린다
            shut = open_ & ((dice(w.seed, 1000 + m, 404, s) < (H0_F if fixed(w) else H0_F_V60) * np.clip(1 + E * (1 - w.shop_sm), 0.2, 10)) | (w.shop_due >= LATE_F))
            w.shop_due[shut] = 0
        else:
            shut = open_ & (dice(w.seed, 1000 + m, 404, s) < H0 * np.clip(1 + E * (1 - w.shop_sm), 0.2, 10))
        w.shop_closed[shut] = GAP + 1
        if move(w):                                                      # v35: 주인의 길과 새 주인도 미리 돌린다
            moves(w, shut, 1000 + m, w.rule.find)
        w.shop_closed[w.shop_closed > 0] -= 1
        back = (w.shop_closed == 0) & ~open_
        w.shop_path[back] = 0
        w.shop_sm[back], w.shop_z[back] = 1.0, 0.0
        w.shop_due[back] = 0
        if move(w) and m >= months - 36:                                 # 평소 구직자 수, 열린 가게 수 (마지막 3년 평균)
            seek0 += (w.shop_path == SEEK).sum() / 36
            open0 += (w.shop_closed == 0).sum() / 36
        w.shop_loan[back], w.shop_rcut[back], w.shop_fresh[back] = w.shop_loan0[back], 0.0, 0   # 새 가게는 새 대출
    open_ = w.shop_closed == 0
    interest = w.shop_loan * (w.shop_r0 - w.shop_rcut) / 1200
    gross = w.shop_R0 * (w.shop_margin + (1 - w.shop_mat) * w.shop_z)
    job = w.shop_path == WORK                                            # v35: 취업한 전 주인의 임금(ALT × 평소 이익)도 사업소득 자리에서 나온다
    k = (w.shop_biz.sum() / 12 + interest[open_].sum() + ALT * interest0[job].sum()) / (gross[open_].sum() + ALT * (w.shop_R0 * w.shop_margin)[job].sum())
    w.shop_R0 = w.shop_R0 * k                                            # 대출은 그대로, 매출 규모만 맞춘다
    w.shop_goal = w.shop_R0 * w.shop_margin - interest0            # 운이 보통일 때 열린 가게의 평소 이익 (폐업 판단의 기준, 처음 이자로)
    w.shop_norm = w.shop_biz.sum() / 12
    if move(w):
        w.shop_seek0, w.shop_open0 = seek0, open0
        w.shop_norm = w.shop_norm - wage(w).sum()                         # 평소 열린 가게 이익 합 = 사업소득 합 − 전 주인 임금 (v35)


def normal(seed, month, what, ids):
    """표준정규 주사위 (박스-뮬러)."""
    a = np.clip(dice(seed, month, what, ids), 1e-12, 1)
    b = dice(seed, month, what + 50, ids)
    return np.sqrt(-2 * np.log(a)) * np.cos(2 * np.pi * b)


def sales_levels(w):
    """산업마다 실제 판 양의 수준 (처음 = 1)."""
    if industry.on(w):
        return industry.levels(w)[0]
    return np.full(7, getattr(w, "level", 1.0))


def labor_cost(w):
    """가게 고용원 인건비 배수 (1 = 2026년 제도): 최저임금이 오른 %의 BIND만큼 임금이 오르고, 회사 부담 보험료 변화도 진다.
    v42(Policy.split): 최저임금으로 나라 전체에서 오른 임금(w.mw_up × 1,360조) 중 개인사업체 몫 labor.SMALL(0.42)을
    개인사업체 임금 합 labor.BILL_IND로 나눈 비율만큼 오른다(BIND 어림 대신 labor.py의 사람마다 최저임금 계산과 자료로). 회사 부담 보험료는
    임금에 비례하므로 v21처럼 같은 비율로 진다."""
    if w.policy.labor == "off":
        return 1.0
    if w.policy.split != "off":
        import squeeze
        ins = (1 + getattr(w, "employer", 0.0)) / (1 + getattr(w, "employer0", 0.0))
        r = getattr(w, "mw_up", 0.0)
        if r == 0.0:
            return ins
        return (1 + labor.SMALL * r * squeeze.WAGES / labor.BILL_IND) * ins
    up = 1 + BIND * max(0.0, w.policy.min_wage / labor.MW_2026 - 1)
    return up * (1 + getattr(w, "employer", 0.0)) / (1 + getattr(w, "employer0", 0.0))


def hours_saved(w):
    """최저임금이 올라 가게 고용원의 근로시간이 준 만큼 덜 내는 인건비 / 2026년 제도의 인건비 (v52). labor_cost와 같은 몫(SMALL)을 쓴다."""
    cut = getattr(w, "mw_cut", 0.0)
    if w.policy.labor == "off" or cut == 0.0 or w.policy.split == "off":
        return 0.0
    import squeeze
    return labor.SMALL * cut * squeeze.WAGES / labor.BILL_IND * (1 + w.employer) / (1 + w.employer0)


def step(w):
    """company.step 다음, government.step 앞에서 부른다 (가게 이익을 번 돈에 넣는다)."""
    if not on(w):
        return
    s = w.shop_ids
    lv = sales_levels(w)[w.shop_sector]
    c = labor_cost(w)
    w.shop_z = RHO * w.shop_z + SIGMA * np.sqrt(1 - RHO ** 2) * normal(w.seed, w.month, 407, s)
    luck = 1 + w.shop_z
    ramp = min(w.month, 12) / 12
    p_gap = getattr(w, "p_gap", 1.0) if w.policy.money != "off" else 1.0
    p = getattr(w, "p", 1.0) if w.policy.money != "off" else 1.0
    wn = getattr(w, "wn", 1.0)
    R0 = w.shop_R0
    open_ = w.shop_closed == 0
    paid = c ** (1 - labor.elast(w) * ramp)                              # 사람을 줄인 뒤 실제로 내는 인건비 배수
    paid = paid * (1 - hours_saved(w) / c)                               # 근로시간이 준 만큼도 덜 낸다 (v52)
    more = pick(w, paid, c, 49) - 1                                      # 되찾는 몫 BACK은 실제로 더 낸 인건비에 건다 (v49. v48까지는 사람을 줄이기 전 값에 걸었다)
    sales = R0 * lv * luck * p_gap * (1 + labor.back(w) * w.shop_lab * more * ramp) * crowd(w, open_)   # 과밀(v35)
    cost = R0 * (w.shop_mat * lv * luck * p + w.shop_lab * wn * paid + RENT)
    rate = w.shop_r0 + VAR * (w.loan_rate - w.shop_r0) - w.policy.shop_aid - w.shop_rcut   # 새출발기금 중개형 인하 (v28)
    interest = w.shop_loan * rate / 1200
    aid = w.shop_loan * w.policy.shop_aid / 1200
    profit = np.where(open_, sales - cost - interest, 0.0)
    w.shop_profit = profit
    # 가게 주인 집이 번 돈 중 사업소득 몫을 가게 이익으로 바꾼다. 닫힌 가게의 전 주인이 취업했으면 임금 (v35)
    w.earn[s] = w.earn[s] * (1 - w.shop_frac) + profit + (wage(w) if move(w) else 0.0)
    # 폐업
    ratio = profit / np.maximum(w.shop_goal, 1e-9)
    w.shop_sm = np.where(open_, w.shop_sm + SMOOTH * (ratio - w.shop_sm), 1.0)
    hazard = H0 * np.clip(1 + E * (1 - w.shop_sm), 0.2, 10)
    if fragile(w):                                                       # v27: 3달 평균 이익이 평소의 V_CUT(취약)·N_CUT(비취약) 아래면 못 낸다
        owe = open_ & (w.shop_loan > 0) & (w.shop_sm < limit(w))
        late, h = LATE_F, (H0_F if fixed(w) else H0_F_V60) * np.clip(1 + E * (1 - w.shop_sm), 0.2, 10)
    else:                                                                # 연체: 이번 달 손실이 나고 그 집 현금이 손실 CUSHION달 치보다 적으면 가게 대출 이자를 못 낸다
        owe = open_ & (w.shop_loan > 0) & (profit < 0) & (w.cash[s] < -CUSHION * profit)
        late, h = LATE, hazard
    w.shop_due = np.where(owe, w.shop_due + 1, 0)
    w.fresh_mid = w.fresh_buy = w.fresh_off = 0.0
    relief(w, open_, w.month)                                            # 새출발기금 (v28)
    stuck = w.shop_due >= late
    shut = open_ & ((dice(w.seed, w.month, 404, s) < h) | stuck)
    w.shop_written += float((w.shop_loan[shut] * (1 - RECOVER)).sum())
    w.shop_loan[shut] = 0.0
    w.shop_closed[shut] = GAP + 1
    if move(w):                                                          # v35: 주인의 길, 전 주인의 취업, 새 주인(창업)
        moves(w, shut, w.month, getattr(w, "find_now", w.rule.find), tight(w))
    w.shop_closed[w.shop_closed > 0] -= 1
    back = (w.shop_closed == 0) & ~open_                                 # 이번 달 다시 연 가게
    w.shop_path[back] = 0
    w.shop_loan[back] = w.shop_loan0[back]
    w.shop_rcut[back], w.shop_fresh[back] = 0.0, 0
    w.shop_sm[back] = 1.0
    w.shop_z[back] = 0.0                                                 # 새 가게는 보통 운에서 시작
    w.shop_due[shut | back] = 0
    w.shut = int(shut.sum())
    n_open = max(int(open_.sum()), 1)
    w.shut_rate = w.shut / n_open * 1200                                 # 연율 폐업률 (%)
    w.shop_level = float(profit.sum() / w.shop_norm * 100)              # 가게 이익 합 / 평소(조사의 사업소득 합, v35부터 전 주인 임금을 뺀) (%)
    w.shop_late = float(w.shop_loan[w.shop_due > 0].sum() / max(w.shop_loan.sum(), 1e-9) * 100)
    v = w.shop_vuln & (w.shop_loan > 0)
    w.shop_late_v = float(w.shop_loan[v & (w.shop_due > 0)].sum() / max(w.shop_loan[v].sum(), 1e-9) * 100)   # 취약 (v27)
    w.shop_late_n = float(w.shop_loan[~v & (w.shop_due > 0)].sum() / max(w.shop_loan[~v & (w.shop_loan > 0)].sum(), 1e-9) * 100)
    w.shop_gap = w.shop_extra = -float(aid[open_].sum())                 # 이자 지원은 나라 살림에서 나간다 (정책 몫)
