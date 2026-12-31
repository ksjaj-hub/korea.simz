"""계절근로(E-8·C-4)와 농산물 값 (v40). Policy.e8(한 해 배정, 천 명)을 2026년 10.9만에서 바꾸면 농어촌 일손이 달라지고,
채소·과일 같은 국산 농산물이 덜(더) 나와 식료품 값과 소비자물가, 소득 분위별 물가(basket.py)가 바뀐다.

Policy.seasonal이 "off"거나 배정이 2026년 값이면 v39와 끝자리까지 같다(차이를 셀 일이 없다).
1. 일손: 들어오는 사람 = min(배정 × UTIL, 농어가가 원하는 사람 CAP). 다섯 달 반씩 머물러 한 해 평균으로는 입국 × 5.5/12명이 일한다.
   배정은 반기마다 정해져 LAG달 뒤부터 들어오고, 한 달에 FOLLOW씩 목표 쪽으로 간다(철마다 오가는 것을 고르게 편 것, D).
   차이(ΔS)를 농림어업 취업자(industry.EMP, 136.6만)로 나눈 x만큼 농산물이 OUT_E × x 덜(더) 나온다(D: 계절근로는 일손이 많이 드는
   채소·과수에 몰려 있어 농업 전체의 노동 몫보다 크게 잡음).
2. 값: 국산 농산물 값 = −PRICE_E × 덜 나온 몫(D: 채소 수요의 값 탄력성 −0.3~−0.7에 수입이 일부 메움). 한 달에 SLOW씩 따라간다.
   식료품 값 = FRESH(식료품 중 국산 농산물 몫) × 농산물 값. 소비자물가 = 평균 식료품 몫(basket, 가계동향조사 A) × 식료품 값.
   이 몫은 곡물(commodity.py)과 함께 w.p_cm에 들어가고, basket.own의 식료품 값에도 더해져 식료품을 많이 사는 1분위의 물가가 더 오른다.
3. 생산: 농림어업 부가가치(GDP의 AGRI_VA) × 덜 나온 몫을 기록한다(공급 쪽, foreign.py의 fw_out처럼 금리 준칙에는 안 넣음).
4. 소비·세금: 계절근로자가 한국에서 쓴 돈(임금의 SPEND_IN)을 가계 소비에, 그 부가세를 나라 살림에 더한다(foreign.spend와 같은 틀).
금액은 만원.

출처
- 2026년 계절근로 배정 109,100명(지자체 94,100 = 농업 87,375 + 어업 6,725, 탄력 15,000), 2025년 배정 95,596명 중 11월까지
  80,617명 입국(운영률 84.3%), 2024년 배정 67,778명 (농림축산식품부, 2025-12) A
- 농림어업 취업자 136.6만 (2026년 10월, industry.EMP) A. 농림어업 부가가치 GDP의 약 1.6% (한국은행 국민계정 2024, 어림) B
- 계절근로자 임금: 최저임금 수준 월 약 220만원 (C)
"""
import numpy as np
import industry, law
from base import pick

E8 = 109.1                                   # 2026년 배정 (천 명/년) A
UTIL = 0.843                                 # 배정 중 실제 입국 (2025년) A
CAP = 0.843 * 109100 * 1.15                  # 농어가가 원하는 입국 (명/년, D: 2026년 배정의 입국을 15% 넘게는 안 원함)
MONTHS = 5.5                                 # 한 사람이 머무는 달 (D)
LAG = 3                                      # 배정을 바꾸고 들어오기까지 (달, D)
FOLLOW = 1 / 3                               # 일손이 목표 쪽으로 가는 속도 (달마다, D)
OUT_E = 0.6                                  # 농림어업 일손 1% → 국산 농산물 0.6% (D)
PRICE_E = 1.5                                # 국산 농산물 1% 덜 나오면 값 +1.5% (D)
SLOW = 1 / 4                                 # 값이 따라가는 속도 (달마다, D)
FRESH, FRESH_V45 = 0.25, 0.3                 # 식료품·비주류음료 중 국산 채소·과일·곡물 몫 (v48, A: 2025년 기준 소비자물가 가중치의 농산물 37.4에서. v45까지 0.3 D)
FOOD_W = 0.15                                # basket이 꺼져 있을 때 쓰는 평균 식료품 몫 (가계동향조사 어림 C)
AGRI_VA = 0.016                              # 농림어업 부가가치 / GDP (B)
WAGE = 220.0                                 # 월 임금 (만원, C)
SPEND_IN = 0.3                               # 임금 중 한국에서 쓰는 몫 (D)
VAT_IN = 0.655 * 0.10 / 1.10                 # 쓴 돈 중 부가세 (foreign.VAT_IN과 같게)


def now(w):
    """기준 배정. 2026년은 처음 10.9만이었다가 11.7만으로 늘었고 2027년도 11.7만이다 (v56)."""
    return law.E8 if law.on(w.policy) else E8


def changed(w):
    return w.policy.seasonal != "off" and w.policy.e8 != now(w) and industry.on(w)


def arrivals(q):
    return min(q * 1000 * UTIL, CAP)


def setup(w):
    """industry.setup 다음에 부른다."""
    w.s8 = 0.0                                 # 정책 - 2026년 제도, 한 해 평균 일하는 계절근로자 (명)
    w.s8_food = 0.0                            # 국산 농산물 값 변화 (몫)
    w.s8_out = 0.0                             # 생산 차이 (GDP 대비 %)
    w.s8_spend = 0.0


def work(w):
    """foreign.work 다음에 부른다. 일손과 농산물 값."""
    if not changed(w):
        return
    target = (arrivals(w.policy.e8) - arrivals(now(w))) * MONTHS / 12 if w.month > LAG else 0.0
    w.s8 += FOLLOW * (target - w.s8)
    x = w.s8 / (industry.EMP[0] * 1000)
    dq = OUT_E * x
    w.s8_food += SLOW * (-PRICE_E * dq - w.s8_food)
    w.s8_out = float(dq * AGRI_VA * 100)
    w.s8_spend = float(w.s8 * WAGE * w.wn)


def cpi(w):
    """농산물 값이 소비자물가를 바꾼 몫 (commodity.step이 w.p_cm에 더한다)."""
    if not changed(w):
        return 0.0
    share = float(w.bshare_avg[0]) if hasattr(w, "bshare_avg") else FOOD_W
    return pick(w, FRESH, FRESH_V45) * share * w.s8_food


def food(w):
    """식료품 값 변화 (basket.own이 쓴다, 평균 식료품 몫에 견준 것과 같은 단위)."""
    return pick(w, FRESH, FRESH_V45) * w.s8_food if changed(w) else 0.0


def spend(w):
    """foreign.spend 다음에. 계절근로자가 쓴 돈을 소비에, 부가세를 나라 살림에."""
    if not changed(w) or not w.s8_spend:
        return
    unit = w.scale * 1e4
    use = w.s8_spend * SPEND_IN
    w.demand += use / unit / w.p / w.total
    w.treasury += use * VAT_IN / unit
