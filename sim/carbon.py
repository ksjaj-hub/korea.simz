"""탄소세와 배출권(K-ETS) 값 (v31). Policy.carbon이 "off"면 넣기 전처럼 움직인다(탄소 값 손잡이가 없다).
"2026"이면:
1. 기준 세계는 2026년 제도 그대로다: 배출권 값 톤당 P0(3만원), 발전 부문 유상할당 PAID(2027년 20%), 탄소세 없음.
   이 값들로 이미 내는 돈은 조사 소득·물가에 들어 있다고 보고, 손잡이를 바꾼 차이만 센다(전기요금·유류세와 같은 방식).
2. 손잡이 셋이 부문마다 더 내는 돈(조/년)을 정한다. 더 내는 돈 = 배출량 × (탄소세 + P0 × (배수 × 새 유상 몫 − 지금 유상 몫)).
   - ctax(원/톤): 새 탄소세. 전환·산업·수송·건물 네 부문의 배출(2024년 잠정, 6.45억 톤)에 모두 매긴다.
   - ets_x(배수): 배출권 값. 돈을 주고 산 몫(유상할당)만큼만 더 낸다. 공짜로 받은 몫(무상할당, 2024년 96.5%)은 안 낸다고 본다.
   - auction(%p): 발전 부문 유상할당 비율 변화 (2030년 50%로 가는 길을 당기거나 늦춘다).
   v35: 배출량이 값에 반응해 줄어든다(Policy.co2_react, 아래 5).
3. 더 낸 돈이 가는 길(oil.py·basket.py와 같은 틀):
   - 가계가 바로 내는 몫(HH): 발전은 주택용 전기 몫(basket.RES / (RES + BIZ)), 수송은 승용차 기름 몫, 건물은 가정 몫.
     배출권 비용은 기후환경요금으로 전기요금에 들어간다고 보고(ELEC_PASS = 1, 한전이 떠안지 않음), 탄소세도 같다고 본다.
     → 첫 달부터 물가 = (가계가 바로 낸 돈) / 가계 소비(oil.HOME).
   - 회사가 내는 몫은 석 달쯤 걸쳐 일부(IND)가 가계 물건 값으로 넘어간다. IND는 basket.py의 전기요금 연구(임슬예 외 2013,
     요금 10%에 물가 +0.22%)에서 회사 몫 중 가계 값으로 넘어간 비율을 그대로 쓴다(≈ 0.17, C).
   - 회사가 못 넘긴 몫 중 수출 값에 얹은 몫(EXPASS)을 뺀 나머지는 기업 이익에서 빠진다(corp.level → 법인세·주가).
   - 품목별: 가계가 바로 낸 수송 몫은 '차 기름', 발전·건물 몫은 '연료비' 값을 올려 소득 분위마다 물가가 다르다(basket.own).
4. 걷힌 돈: 탄소세와 배출권 경매 수입(기후대응기금)은 정부 몫이다(정책이 만든 몫이라 budget=spend면 정부 소비로).
   cback="equal"이면 걷힌 돈을 그달에 1인당 똑같이 돌려준다(탄소배당). 그러면 나라 살림은 그대로고, 돌려받은 돈은
   평소 생활비에도 들어간다(korea.habit). 에너지를 덜 쓰는 아래 분위가 낸 것보다 더 받는다.
5. 배출 감소 (v35, Policy.co2_react가 "off"가 아니면): 부문마다 '한 톤 더 뿜을 때 더 내는 값'(signal)이 오르면 배출이 줄어든다.
   - 값 신호 = 탄소세 + 배출권 값 변화 × 배출권 대상 몫(COVER). 공짜로 받은 배출권도 팔 수 있으니 한 톤 더 뿜는 값은 배출권 값 그대로다
     (기회비용). 그래서 유상할당(auction)만 바꾸면 누가 내는지만 바뀌고 배출은 그대로다.
   - 오래 가면 줄어드는 몫 = 1 − exp(−SEMI × 값 신호 / 유로 값). SEMI는 OECD 회귀(유로 1/톤에 도로 0.44%, 전력 0.45%, 산업 0.37%,
     건물 0.28%)다. 다 줄어드는 데 10년쯤 걸린다고 보고(OECD 논문의 가정) 달마다 남은 길의 ADJ(약 2.5%)만큼 간다. 1년 뒤 약 26%, 2년 뒤 약 45%.
   - 줄어든 배출에는 돈을 안 낸다(세수·배출권 수입이 준다). 대신 줄이는 데 드는 비용(설비·연료 바꾸기)이 있다: 줄인 톤 × 값 신호 ÷ 2
     (감축 비용이 곧게 오른다고 볼 때의 삼각형, 교과서 방식 C). 그래서 회사·가계가 지는 몫 = 남은 배출 × 더 내는 값 + 줄인 몫의 비용.
   - 배출권 값을 내리면(ets_x < 1) 같은 식으로 배출이 조금 는다.

출처
- 2024년 국가 온실가스 잠정배출량 6억 9,158만 톤: 전환 21,834만·산업 28,590만·수송 9,746만·건물 4,359만 톤 (온실가스종합정보센터, 2025-08-20) A
- KAU26 2026-10-19 종가 톤당 30,150원, 1년 새 약 3배 (데일리e뉴스, 한국경제 2026-10) A
- 4차 계획기간(2026~2030) 발전 부문 유상할당 2026년 15%·2027년 20%·2028년 30%·2029년 40%·2030년 50%, 그 밖 비누출 업종 15%,
  철강·석유화학 등 탄소누출 업종 무상 100% (기후에너지환경부, 헤럴드경제 2025-11-10; 한국경제 2025-09-23) A
- 2024년 할당 5억 8,160만 톤 중 무상 96.5%, 유상 2,040만 톤 3.5% (세계일보 2026-02-02) A → 산업 유상 몫 0.03 (C)
- 2026년 유상할당 수입 예산 7,651억원 (기재부, 한국경제 2025-09-23) A
- 탄소세 톤당 5만원이면 생산비용 전산업 +1.17%, 제조업 +1.59%, 서비스업 +0.75% (박종욱, 자원·환경경제연구 33(1), 2024,
  2019년 산업연관표, 모두 값에 얹는다고 가정) B. 이 모형은 1만원에 물가 약 +0.16%로 그 아래(넘기지 못한 몫이 이익에서 빠짐).
- 탄소 값 유로 1/톤에 배출이 오래 가면 도로 −0.439%, 전력 −0.452%, 산업 −0.369%, 건물 −0.282% (D'Arcangelo·Pisu·Raj·van Dender,
  OECD 경제국 워킹페이퍼 1732, 2022, 표 5 제한 표본. 산업·도로만 통계적으로 뚜렷) B·C. 다 줄어드는 데 약 10년 (같은 논문의 시나리오 가정) C
- 원·유로 1,430원 (2026-12-03 달러 1,326원 × 유로 1.08달러, KB국민은행 환율 전망) C
- 배출권 대상: 발전 전부, 산업 90%(배출권거래제가 국가 배출의 약 70%를 덮는 것에 맞춘 어림), 수송·건물 0 (C·D)
- 한국은행(BOK20 DSGE): 2050년 감축 목표용 탄소세는 연 물가 +0.02~0.09%p, 성장률 −0.08~−0.32%p (이투데이 2021) B
"""
import numpy as np
import basket, oil

E = np.array([218.34, 285.90, 97.46, 43.59])  # 전환, 산업, 수송, 건물 배출 (백만 톤, 2024년 잠정 A)
P0 = 30000.0                                  # 배출권 값 (원/톤, 2026-10 A)
PAID = np.array([0.20, 0.03, 0.0, 0.0])       # 유상할당 몫 (발전 2027년 계획 A, 산업 C, 수송·건물은 배출권 밖 D)
HH = np.array([basket.RES / (basket.RES + basket.BIZ), 0.0, 0.5, 0.6])   # 가계가 바로 내는 몫 (발전 C, 산업 0, 승용차 D, 가정 D)
IND = (basket.TOTAL * oil.HOME - basket.RES) / basket.BIZ   # 회사 비용 중 결국 가계 물건 값으로 넘어가는 몫 (≈ 0.17, C)
LAG = 1 / 3              # 회사 몫이 값에 얹히는 속도 (달마다, basket.LAG와 같은 D)
EXPASS = 0.3             # 회사가 수출 값에 얹는 몫 (oil.EXPASS와 같은 D)
# 배출 감소 (v35, Policy.co2_react)
SEMI = np.array([0.452, 0.369, 0.439, 0.282]) / 100   # 유로 1/톤에 오래 가면 줄어드는 배출 몫: 전환, 산업, 수송(도로), 건물 (OECD 2022, B·C)
EUR = 1430.0             # 원/유로 (2026-12, C)
ADJ = 1 - 0.05 ** (1 / 120)   # 달마다 남은 감소의 몫만큼 간다: 10년에 95% (OECD 가정, C)
COVER = np.array([1.0, 0.9, 0.0, 0.0])                  # 배출권 대상 몫 (발전 A, 산업 C, 수송·건물 D)


def on(w):
    import money
    return w.policy.carbon != "off" and money.on(w)


def setup(w):
    w.p_co2, w.co2_slow = 1.0, 0.0
    w.co2_extra = w.co2_gap = 0.0
    w.co2_cut = np.zeros(4)                       # 부문마다 줄어든 배출 몫 (v35)
    w.co2 = float(E.sum())                        # 이번 달 배출 (백만 톤/년)


def react(p):
    return getattr(p, "co2_react", "off") != "off"


def signal(p):
    """부문마다 한 톤 더 뿜을 때 2026년 제도보다 더 내는 값 (원/톤). 유상할당은 안 들어간다(기회비용)."""
    return p.ctax + P0 * (p.ets_x - 1) * COVER


def goal(p):
    """값 신호가 오래 가면 줄어드는 배출 몫 (v35)."""
    if not react(p):
        return np.zeros(4)
    return 1 - np.exp(-SEMI * signal(p) / EUR)


def unit(p):
    """부문마다 남은 배출 한 톤에 더 내는 돈 (원/톤)."""
    paid = PAID.copy()
    paid[0] = min(max(paid[0] + p.auction / 100, 0.0), 1.0)
    return p.ctax + P0 * (p.ets_x * paid - PAID)


def cost(p, cut=0.0):
    """부문마다 2026년 제도보다 더 지는 돈 (조/년): 남은 배출에 내는 돈 + 줄인 몫의 감축 비용(삼각형, v35). cut = 0이면 v31 그대로."""
    if np.all(np.asarray(cut) == 0):
        return E * unit(p) / 1e6
    return E * ((1 - cut) * unit(p) + 0.5 * cut * signal(p)) / 1e6


def paid(p, cut=0.0):
    """부문마다 정부가 더 걷는 돈 (조/년): 남은 배출에만 낸다."""
    return E * (1 - cut) * unit(p) / 1e6


def moved(p):
    return bool(p.ctax or p.ets_x != 1.0 or p.auction)


def revenue(w):
    """이번 달 더 걷힌 탄소세·경매 수입 (모형 금액)."""
    if not on(w) or not moved(w.policy):
        return 0.0
    return float(paid(w.policy, w.co2_cut).sum()) / 12 * 1e4 / w.scale


def back(w):
    """탄소배당: 집마다 이번 달 돌려받는 돈 (만원). government.step이 지원금에 더하고 korea.habit이 평소 생활비에 넣는다."""
    if not on(w) or w.policy.cback != "equal" or not moved(w.policy):
        return 0.0
    return revenue(w) * w.people / w.people.sum()


def profit(w):
    """기업 이익 수준에서 빼는 몫 (corp.level이 쓴다. 기준 = 0)."""
    if not on(w) or not moved(w.policy):
        return 0.0
    import corp
    c = cost(w.policy, w.co2_cut)
    firm = float(((1 - HH) * c).sum())
    return (firm - w.co2_slow) * (1 - EXPASS) / corp.PROFIT0


def items(w):
    """품목 셋(식료품, 차 기름, 연료비)의 값 변화 (basket.own이 쓴다)."""
    if not on(w) or not moved(w.policy):
        return 0.0
    c = HH * cost(w.policy, w.co2_cut) / oil.HOME                                         # 가계가 바로 낸 몫 / 가계 소비
    return np.array([0.0, c[2] / w.bshare_avg[1], (c[0] + c[3]) / w.bshare_avg[2]])


def step(w):
    """money.step 안에서, 전기요금(basket.step) 다음, 기업 이익(corp.step) 앞에 부른다."""
    w.co2_extra = w.co2_gap = 0.0
    if not on(w) or not moved(w.policy):
        return
    w.co2_cut = w.co2_cut + ADJ * (goal(w.policy) - w.co2_cut)                 # 배출이 천천히 줄어든다 (v35)
    w.co2 = float((E * (1 - w.co2_cut)).sum())
    c = cost(w.policy, w.co2_cut)
    w.co2_slow += LAG * (IND * float(((1 - HH) * c).sum()) - w.co2_slow)     # 회사가 가계 값에 얹은 돈 (조/년)
    w.p_co2 = 1 + (float((HH * c).sum()) + w.co2_slow) / oil.HOME
    w.co2_extra = w.co2_gap = revenue(w)
