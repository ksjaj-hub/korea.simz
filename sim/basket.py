"""소비 품목과 소득 계층별 물가, 전기요금 (v23). Policy.basket이 "off"면 v22처럼 움직인다(모든 집이 같은 물가, 전기요금 손잡이 없음).
"2026"이면:
1. 품목 셋을 따로 본다: 식료품(식료품·비주류음료), 차 기름(운송기구연료), 연료비(전기·가스·난방). 소득 분위마다 소비 중 이 품목 몫이
   다르다(가계동향조사, 1분위는 식료품 22.5%·연료비 4.6%, 5분위는 13.5%·2.1%). 품목 값이 나머지보다 더 오르면, 그 품목을 많이
   사는 집의 물가가 더 오른다. 집마다 물가 = 나라 물가 × (1 + Σ (그 분위 몫 − 평균 몫) × 품목 값 변화).
   - 식료품 값 변화 = 곡물이 소비자물가를 올린 몫(commodity.py) / 평균 식료품 몫.
   - 차 기름 값 변화 = 유가·유류세가 소비자물가를 올린 몫(oil.py) / 석유류 몫(oil.W).
   - 연료비 값 변화 = 전기요금 변화 × 연료비 중 전기 몫(ELEC_IN).
   가계가 쓰는 돈(명목)은 그대로 두고, 화면의 '소득 분위별 소비'를 그 집 물가로 나눈 실제 양으로 센다. 나라 전체 물가와 경기는
   이 계산 때문에 바뀌지 않는다(평균 몫으로 나눠서).
2. 전기요금(Policy.elec, %): 가정과 회사 요금을 같이 바꾼다. 소비자물가는 가정용 전기 몫(W_E)만큼 바로 오르고, 회사가 늘어난
   전기값을 물건 값에 얹은 몫(간접)이 석 달쯤 걸쳐 오른다. 둘을 합하면 요금 10%에 물가 +0.22%(임슬예·송태호·유승훈 2013,
   2011년 산업연관표 가격모형, B). 회사가 다 못 넘긴 몫(수출 값에 얹은 몫 빼고)은 기업 이익에서 빠진다(oil.py와 같은 틀).
   더 걷힌 요금은 한전 몫(w.kepco, 조원 누적)이고 정부 살림에는 넣지 않는다(공기업, 2025년 부채 206조).

출처
- 2025년 3분기 가계동향조사: 1분위 소비지출 138.6만원, 식료품·비주류음료 22.5%, 주거·수도·광열 18.0%, 음식·숙박 13.4%;
  5분위 497.3만원, 음식·숙박 16.6%, 식료품 13.5% (국가데이터처, 대한민국 정책브리핑) A. 2~4분위는 두 끝을 곧게 이은 어림 D
- 2025년 4분기 가계동향조사: 1분위 연료비 월 7.5만원·주유비 약 3만원, 5분위 연료비 12.5만원·주유비 18.8만원 (세계일보 2026-03-15) A.
  4분기는 난방철이라 1년 평균은 0.85배로 줄임 D
- 한전 2025년 별도 매출 95.5조, 전기 판매단가 +4.6%, 연결 부채 206조 (한전 공시, 뉴시스 2026-02-26) A.
  주택용 몫 약 15%(14조)는 어림 C
- 전기요금 10% 인상의 물가 효과 0.2196% (임슬예·송태호·유승훈, 에너지공학 22(4), 2013) B
"""
import numpy as np

Q_FOOD = np.array([22.5, 20.25, 18.0, 15.75, 13.5]) / 100                  # 식료품·비주류음료 몫 (1·5분위 A, 가운데 D)
Q_FUEL = np.linspace(3.0 / 138.6, 18.8 / 497.3, 5)                            # 차 기름 몫 (1·5분위 A, 가운데 D)
Q_POWER = np.linspace(7.5 / 138.6, 12.5 / 497.3, 5) * 0.85                    # 연료비 몫 (4분기 A × 0.85 D)
ELEC_IN = 0.6            # 연료비 중 전기 몫 (D, 나머지는 도시가스·지역난방·등유)
TOTAL = 0.022            # 전기요금 1%에 물가 % (직접 + 간접, B)
LAG = 1 / 3              # 간접 몫이 따라가는 속도 (달마다, D)
RES, BIZ = 14.0, 81.5    # 한전 판매수익 중 가정용, 회사용 (조/년, C)
EXPASS = 0.3             # 회사가 늘어난 전기값을 수출 값에 얹는 몫 (oil.EXPASS와 같은 D)


def on(w):
    import money
    return w.policy.basket != "off" and money.on(w)


def init(w):
    """money.setup 다음에: 전기요금 값 (corp.level이 처음부터 쓴다)."""
    w.p_el, w.el_slow, w.kepco = 1.0, 0.0, 0.0


def setup(w):
    """처음 상태: 분위마다 품목 몫과 소비로 가중한 평균 몫. korea.build의 w.rank·w.usual 뒤에 부른다."""
    w.spent_real = np.zeros(w.n)
    if not on(w):
        return
    c = np.bincount(w.rank, weights=w.usual, minlength=5)
    w.bshare = np.stack([Q_FOOD, Q_FUEL, Q_POWER])                                # [품목, 분위]
    w.bshare_avg = w.bshare @ c / c.sum()


def direct(w):
    """가정용 전기 몫 (소비자물가 중)."""
    return float(w.bshare_avg[2]) * ELEC_IN


def profit(w):
    """전기요금이 기업 이익 수준에서 빼는 몫 (corp.level이 쓴다. 기준 = 0)."""
    if not on(w) or not w.policy.elec:
        return 0.0
    import corp, oil
    d = w.policy.elec / 100
    firm = (BIZ * d - w.el_slow * d * oil.HOME) * (1 - EXPASS)                   # 회사가 더 낸 전기값 - 가계 물건 값에 얹은 몫 (조/년)
    return firm / corp.PROFIT0


def step(w):
    """money.step 안에서, 곡물·금속(commodity.step) 다음, 기업 이익(corp.step) 앞에 부른다."""
    if not on(w) or not w.policy.elec:
        return
    d = w.policy.elec / 100
    w.el_slow += LAG * ((TOTAL - direct(w)) - w.el_slow)                            # 간접 몫 (요금 1%당 물가 %)
    w.p_el = 1 + (direct(w) + w.el_slow) * d
    w.kepco += (RES + BIZ) * d / 12


def own(w):
    """집마다 물가 (나라 물가 × 품목 몫 차이). 품목 셋의 값 변화는 나라 물가에 견준 것."""
    if not on(w):
        return w.p
    import commodity, oil
    food = commodity.passed(commodity.GRAIN, w.grain_cpi) / w.bshare_avg[0] if commodity.on(w) else 0.0
    fuel = (w.p_oil - 1) / oil.W if oil.on(w) else 0.0
    power = w.policy.elec / 100 * ELEC_IN
    move = np.array([food, fuel, power])
    tilt = (w.bshare - w.bshare_avg[:, None]).T @ move                            # 분위마다
    return w.p * (1 + tilt[w.rank])
