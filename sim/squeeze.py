"""회사가 떠안은 비용 → 고용·임금 (v34, 업종별 v37). Policy.squeeze가 "off"면 넣기 전처럼 움직인다(이익이 줄어도 법인세·주가만 바뀐다).
"even"이면 v34처럼 모든 회사가 같은 비율로, "2026"(기본)이면 v37처럼 업종마다 다르게 떠안는다(아래 5).

v33까지의 빈틈: 유가·곡물·금속·전기·가스·탄소 값이 올라 회사가 값에 다 얹지 못한 비용은 기업 이익(corp.level)에서만 빠졌다.
그래서 법인세와 주가는 줄었지만, 회사는 사람을 줄이지도 임금을 덜 올리지도 않았다. 탄소세를 1인당 똑같이 돌려주면
회사가 떠안은 몫까지 가계에 돌아가 소비가 오히려 늘었다(v31 약점).

"2026"이면:
1. 떠안은 비용 s = (회사가 값에 못 얹어 이익에서 빠진 돈, 조/년) / 회사가 쓰는 인건비 WAGES. 기준 세계는 0이다.
   이 돈은 이미 각 파일(oil·commodity·basket·carbon.profit)이 계산해 corp.level에서 빼는 바로 그 값이다.
   수요가 줄어 매출이 준 몫(corp.LEVER)은 넣지 않는다: 그건 이미 매출 → 해고·채용 경로(company.step)로 고용에 들어간다.
   반도체 값(w.chip)으로 준 이익도 넣지 않는다: 두 회사의 큰 이익이 줄어드는 것이라 비용 연구를 쓸 수 없다 (2023년 반도체 불황 때 고용은 거의 그대로, D).
   최저임금·회사 부담 보험료로 오른 인건비도 넣지 않는다: 이미 labor.firms가 ELAST로 고용을 줄인다(두 번 세지 않기).
2. 고용: 필요한 사람 수 = 지금 필요한 사람 수 × (1 + s)^−JOBS. 줄이는 속도는 인건비가 올랐을 때와 같다(넘치는 사람의 1/12씩, company.step).
   근거의 범위는 0~0.37이다.
   - 위쪽 끝: 프랑스 제조업 사업장 연구(Marin & Vona)는 에너지 값 10%에 고용 −0.8%. 그곳 에너지 지출은 인건비의 21.7%라
     비용이 인건비의 2.17%만큼 오른 셈 → 인건비 1%당 고용 −0.37%. 사업장 단위라 다른 사업장으로 옮겨 간 일자리를 못 세 위쪽 끝이라고 저자들이 말한다.
   - 아래쪽 끝: 같은 프랑스 자료의 OECD 연구(Dussaux)는 회사 단위로는 에너지 값 10%에 고용 −2.2%지만, 업종 전체로는 일자리가
     에너지를 덜 쓰는 회사로 옮겨 갈 뿐 순고용 변화가 뚜렷하지 않았고(계수 +0.114, 유의하지 않음), 탄소세 톤당 44.6유로(2014~2018)도
     제조업 전체 고용을 바꾸지 않았다. 유럽 탄소세 연구(Metcalf & Stock 2023)도 고용 효과가 뚜렷하지 않다.
   그래서 JOBS는 가운데쯤인 0.15, 모형의 노동 수요 탄력성(labor.ELAST 0.3)의 절반이다 (C). 0과 0.3일 때 결과도 README에 적었다.
   이 모형은 수요가 줄어 생기는 실업(매출 경로)을 따로 세므로, 이 경로는 '비용 때문에 덜 쓰는' 몫만이다.
3. 임금(이익 나누기, rent sharing): 회사의 1인당 부가가치가 1% 줄면 임금이 RENT% 덜 오른다. 부가가치에서 인건비 몫이 LABOR라
   부가가치는 s × LABOR만큼 준다 → 임금 목표 = −RENT × LABOR × s. 임금 협상은 1년에 한 번이라 1년에 걸쳐(WAGE_LAG) 따라간다.
   확인: 같은 프랑스 연구의 임금 반응(에너지 값 10%에 −0.09%, 뚜렷하지 않음)은 인건비 1%당 −0.04%, 이 모형 값은 −0.051%.
   값이 내려가 회사 비용이 줄면(s < 0) 반대로 사람을 더 쓰고 임금이 더 오른다.
4. 임금이 덜 오르면 가계 소비(korea.household의 w.wn)와 회사 인건비(company.step) 모두 따라 줄어든다.
   덜 준 임금만큼 이익이 다시 느는 몫은 기업 이익(corp.level, 법인세·주가)에 넣지 않았다 (작음, D).
5. 업종별 (v37): 비용이 어디서 왔는지(전기·가스·기름·곡물·금속·탄소 네 부문)마다 7개 업종(industry.NAMES)에 나누는 몫(SECT)을 두고,
   업종 k가 떠안은 돈 / 업종 k의 인건비(시작 때 회사 인건비 몫 × WAGES)로 s_k를 정해 그 업종 회사만 (1 + s_k)^−JOBS로 줄인다.
   모든 업종의 합은 v34의 떠안은 비용과 같다. 그래서 에너지를 많이 쓰는 제조업이 더 크게, 사무·돌봄 일은 덜 줄인다.
   임금은 v34처럼 모든 사람에게 같게 둔다(임금 수준 w.wn이 하나라서). v42부터는 아래 6.
6. 업종별 임금 (v42, Policy.split): 업종마다 임금 목표 −RENT × LABOR × s_k를 1년에 걸쳐 따라가고(w.sq_wage_k), 그 업종 회사에서 일하는 사람의
   번 돈(w.earn)에 (1 + 업종 몫) / (1 + 전체 몫)을 곱한다. 인건비로 가중한 평균은 전체 몫(w.wn의 v34 경로)과 같아, 나라 전체 임금은 그대로이고
   업종 사이에서만 나뉜다. 번 돈이 줄면 세금·생계급여·소비(일감이 줄어 덜 번 돈, korea.household의 MPC_Y)가 따라 움직인다.
   회사 현금(company.step)의 인건비는 업종별로 나누지 않았다 (작음, D).
7. 공기업 몫 (v44, Policy.dart): 유가(LNG·석탄 포함) 비용 중 UTIL 0.7은 요금이 묶인 한전·가스공사가 떠안는다고 보고 고용·임금 경로(s)에서 뺀다.
   공기업은 연료비 손실로 사람을 줄이거나 임금을 덜 올리지 않는다(임금은 정부 지침). 법인세·주가(corp.level)에서는 그대로 뺀다.
   근거: 다트 2022년(유가 원화로 +57%) 비금융 상장사(반도체 둘 뺌) 영업이익률이 5.93→4.57%로 떨어져 새 매출 기준 38.4조를 덜 벌었는데,
   한전·가스공사를 빼면 6.38→5.90%, 13.0조뿐이다. 한전 영업이익 −5.9→−32.7조, 가스공사는 손실을 미수금(2022년 약 +8.4조)으로 쌓았다.
   공기업 약 35조 / (35 + 민간 13) ≈ 0.73, 비상장 민간 몫을 생각해 0.7 (C). 기름을 직접 쓰는 회사(운수·석유화학)의 몫은 나머지 0.3에 남는다.
   다시 계산: python3 dart_check.py
   나누는 몫(모두 회사 몫 안에서, 합 1):
   - 전기: 산업용 0.624(2023년 산업용이 전체 판매의 53.2% A, 주택용 몫 14.7%(basket.RES/(RES+BIZ))를 빼고 C) → 제조업,
     농사용 0.047·교육용 0.02(D), 나머지 일반용 0.309 → 서비스 네 업종에 일하는 사람 수대로 (D)
   - 도시가스: 산업용 0.6 → 제조업, 나머지는 서비스 네 업종 (D)
   - 기름: 제조업 0.60(석유화학 원료 납사가 산업 석유의 큰 몫), 운수 0.25, 농림어업·건설 0.05씩, 도소매 0.03, 그 밖 서비스 0.02 (D)
   - 곡물: 제조업(식품) 0.5, 농림어업(축산 사료) 0.3, 도소매·숙박음식(외식) 0.2 (D)
   - 금속: 제조업 0.75, 건설 0.25 (2025년 철강 내수 −8.9%가 건설 침체 때문, 국가지표체계 D)
   - 탄소: 전환(발전) 배출은 전기와 같게, 산업 배출은 제조업 0.94·농림어업 0.03·건설 0.03, 수송 배출(회사 몫)은 운수 0.7·도소매 0.15·제조업 0.1·건설 0.05,
     건물 배출(회사 몫)은 서비스 네 업종에 일하는 사람 수대로 (D)

출처
- 이익 나누기 탄력성: 노동자·회사 연결 자료 연구는 1인당 부가가치에 대한 임금 탄력성 0.05~0.15, 저자들의 대표 범위 0.05~0.10
  (Card, Cardoso, Heining, Kline, Journal of Labor Economics 36(S1), 2018) B → RENT 0.075.
  포르투갈 수출 수요 충격의 10~15%가 임금으로 넘어감, 고용 유지율은 그대로 (Garin & Silvério, Review of Economic Studies 91(3), 2024) B
- 에너지 값 10% 상승 → 고용 −0.8%, 임금 −0.09%(뚜렷하지 않음), 에너지 사용 −5% (Marin & Vona, 프랑스 제조업 사업장 1997~2015,
  LSE Grantham 연구소 Working Paper 330, 2019) B. 같은 연구의 2017년 판: 에너지 지출 / 인건비 = 0.217(표 1) A/B, 사업장 고용 결과는 위쪽 끝
- 에너지 값 10% 상승 → 회사 고용 −2.2%, 업종 순고용 변화는 뚜렷하지 않음(일자리가 회사 사이로 옮겨 감), 탄소세 44.6유로/톤은 제조업 전체 고용에 영향 없음
  (Dussaux, OECD Environment Working Paper 154, 2020) B
- 유럽 탄소세는 고용·성장에 뚜렷한 음의 효과가 없음 (Metcalf & Stock, AEJ: Macroeconomics 15(3), 2023) B
- 국제유가 10% 상승 → 성장률 −0.2%p, 물가 +0.1%p (국회예산정책처 모형 분석, 아시아경제 2022-03-16) B. v34 확인용: 유가 +30% 상황의 실업률
- 2024년 피용자보수 1,231.2조, 영업잉여 542.1조, 피용자보수 비율 67.9% (한국은행 2024년 국민계정 잠정, 경향신문 2025-06-05) A
  → LABOR 0.68, WAGES = 1,231.2조 × 2년 5% 증가 ≈ 1,360조 (C)
"""
import numpy as np
import corp, industry

WAGES = 1360.0       # 2026년 피용자보수 (조/년, 2024년 1,231.2조에 해마다 5%, C)
LABOR = 0.68         # 부가가치 중 인건비 몫 (2024년 피용자보수 비율 67.9%, A)
RENT = 0.075         # 1인당 부가가치 1%에 임금 몇 % (Card 외 2018 대표 범위 0.05~0.10의 가운데, B)
JOBS = 0.15          # 떠안은 비용(인건비 대비 %)에 고용 몇 % (근거 범위 0~0.37의 가운데쯤, labor.ELAST의 절반, C)
WAGE_LAG = 1 / 12    # 임금이 목표를 따라가는 몫, 한 달에 (1년에 한 번 협상, D)
UTIL = 0.7           # 유가 비용 중 요금이 묶인 공기업(한전·가스공사)이 떠안는 몫 (v44, 다트 2022, C)

# 업종별로 나누는 몫 (v37). 업종 순서: 농림어업, 제조업, 건설, 도소매·숙박음식, 운수·정보통신·금융·전문, 공공·교육·보건복지, 예술·개인서비스
_svc = np.r_[0, 0, 0, industry.EMP[3:] / industry.EMP[3:].sum()]          # 서비스 네 업종, 일하는 사람 수대로
_elec = np.r_[0.047, 0.624, 0, 0, 0, 0.02, 0] + 0.309 * _svc
SECT = dict(elec=_elec,
            gas=np.r_[0, 0.6, 0, 0, 0, 0, 0] + 0.4 * _svc,
            oil=np.r_[0.05, 0.60, 0.05, 0.03, 0.25, 0, 0] + 0.02 * _svc,
            grain=np.r_[0.3, 0.5, 0, 0.2, 0, 0, 0],
            metal=np.r_[0, 0.75, 0.25, 0, 0, 0, 0],
            co2=np.array([_elec,                                              # 전환(발전)
                          [0.03, 0.94, 0.03, 0, 0, 0, 0],                     # 산업
                          [0, 0.10, 0.05, 0.15, 0.70, 0, 0],                  # 수송
                          _svc]))                                             # 건물


def on(w):
    import money
    return w.policy.squeeze != "off" and money.on(w)


def setup(w):
    w.sq = 0.0          # 이번 달 떠안은 비용 / 인건비 (s)
    w.sq_k = np.zeros(7)  # 업종마다 s (v37)
    w.sq_wage_k = np.zeros(7)  # 업종마다 임금이 덜(더) 오른 몫 (v42)
    w.sq_wage = 0.0     # 이익 나누기로 임금이 덜(더) 오른 몫 (처음 0)


def private(w):
    """유가 비용 중 민간 회사가 떠안는 몫 (v44). Policy.dart가 꺼져 있으면 1 (v43처럼 모두)."""
    return 1 - UTIL if corp.dart(w) else 1.0


def absorbed(w):
    """회사가 값에 못 얹어 이익에서 빠진 비용 (조/년). corp.level에서 빼는 값과 같다 (v44부터 공기업이 떠안는 유가 몫은 뺀다)."""
    import basket, carbon, commodity, oil
    return (oil.profit(w) * private(w) + commodity.profit(w) + basket.profit(w) + carbon.profit(w)) * corp.PROFIT0


def sources(w):
    """비용이 온 곳마다 회사가 떠안은 돈 (조/년, 7개 업종). 합은 absorbed(w)와 같게 맞춘다."""
    import basket, carbon, commodity, oil
    v = np.zeros(7)
    if oil.on(w):
        v += SECT["oil"] * oil.profit(w) * private(w) * corp.PROFIT0
    if commodity.on(w):
        for n in commodity.KINDS:
            v += SECT[n] * commodity.firm(w, n) * (1 - commodity.KINDS[n].expass)
    if basket.on(w) and (w.policy.elec or w.policy.gas):
        d, g = w.policy.elec / 100, w.policy.gas / 100
        v += SECT["elec"] * (basket.BIZ * d - w.el_slow * d * oil.HOME) * (1 - basket.EXPASS)
        v += SECT["gas"] * (basket.BIZ_G * g - w.g_slow * g * oil.HOME) * (1 - basket.EXPASS)
    if carbon.on(w) and carbon.moved(w.policy):
        firm = (1 - carbon.HH) * carbon.cost(w.policy)                      # 부문마다 회사가 더 낸 돈
        tot = float(firm.sum())
        keep = firm - (w.co2_slow * firm / tot if tot else 0.0)             # 가계 값에 얹은 몫은 부문 몫대로 뺀다
        v += keep * (1 - carbon.EXPASS) @ SECT["co2"]
    total, want = float(v.sum()), absorbed(w)
    return v * (want / total) if total else v


def jobs(w):
    """필요한 사람 수에 곱하는 값 (company.step이 쓴다). 꺼져 있으면 1. 업종별(v37)이면 회사마다 다른 값(배열)."""
    if not on(w):
        return 1.0
    if w.policy.squeeze == "even" or not industry.on(w):
        return (1 + w.sq) ** -JOBS
    return ((1 + w.sq_k) ** -JOBS)[w.sector]


def wage_k(w):
    """일하는 사람마다 번 돈에 곱하는 값 (v42, company.step이 쓴다). 업종별이 아니면 1."""
    if not on(w) or w.policy.squeeze == "even" or w.policy.split == "off" or not industry.on(w):
        return 1.0
    at = np.maximum(w.firm, 0)
    return np.where(w.firm >= 0, ((1 + w.sq_wage_k) / (1 + w.sq_wage))[w.sector[at]], 1.0)


def step(w):
    """money.step 안에서, 기업 이익(corp.step) 다음, 임금을 정하기 전에 부른다. 임금 수준에 곱할 배수를 돌려준다."""
    if not on(w):
        return 1.0
    w.sq = absorbed(w) / WAGES
    if w.policy.squeeze != "even" and industry.on(w):                      # 업종마다 떠안은 돈 / 그 업종 인건비 (v37)
        if not hasattr(w, "sq_pay"):
            w.sq_pay = np.bincount(w.sector, w.payroll, 7) / w.payroll.sum()   # 시작 때 회사 인건비의 업종별 몫
        w.sq_k = sources(w) / (WAGES * np.maximum(w.sq_pay, 1e-9)) if w.sq else np.zeros(7)
    if w.policy.split != "off":
        w.sq_wage_k += WAGE_LAG * (-RENT * LABOR * w.sq_k - w.sq_wage_k)      # 업종별 임금 (v42)
    old = w.sq_wage
    w.sq_wage += WAGE_LAG * (-RENT * LABOR * w.sq - w.sq_wage)
    return (1 + w.sq_wage) / (1 + old)
