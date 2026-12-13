"""법인세와 기업 이익 (v13). Policy.corp가 "off"면 v12처럼 움직인다(법인세가 경기·정책에 반응하지 않음).
"2026"이면:
1. 기업 이익(법인세 과세표준)을 산업별로 센다. 2026년 사업연도 과세표준 PROFIT0 = 2027년 법인세 예산 216.7조 / 실효세율 ETR0.
   산업별 몫(SHARE)과 반도체 몫(CHIP)은 어림 D. 이익은 매출보다 크게 움직인다: 산업 매출이 1% 줄면 이익은 LEVER% 준다(고정비, D).
   반도체 이익은 반도체 값(w.chip, 처음 1)에도 비례한다.
2. 낼 때: 12월 결산 법인이 다음 해 3월에 확정신고(그해 세금에서 중간예납을 뺀 나머지), 8월에 중간예납(지난해 세금의 절반).
   그래서 이번 해 이익과 세율의 변화는 다음 해 3월(15번째 달)에 처음 세수에 나타나고, 8월(20번째 달)에 절반이 한 번 더 들어온다.
   정부는 다음 달에 세므로 2월 말(14번째 달)·7월 말(19번째 달)에 정한다(v45. 그전에는 4월·9월에 세어 한 달 늦었다).
   분납으로 3·4·5월, 8·9월에 나뉘어 들어오는 것은 tax_flow.py가 맡는다.
   첫해(1~12번째 달) 세금은 이미 끝난 2026년 이익에 매겨져 정책과 무관하다.
3. 세율(Policy.corp_rate, 모든 구간 %p): 이번 해 이익부터 적용. 투자(money.py의 투자 수요)가 1년에 걸쳐 1%p당 INVEST_CUT만큼 준다.
4. 모든 금액은 2026년 전망 경로와의 차이다. 기준 세계(세율 그대로, 매출 경로 그대로)면 차이는 0이다.

출처
- 2027년 예산안 국세 584.4조, 법인세 216.7조(2026년 추경 101.3조 대비 +115.4조, 반도체 기업 영업이익 증가), 세정일보 2026-09 A
- 2026년 1~10월 국세 432.2조, 1년 새 +101.5조 중 법인세 +51.9조 (MTN 2026-11-30) A
- 법인세율 모든 구간 1%p 환원(최고 25%)의 세수 효과 연 4.3조 (기획재정부, 2025년 세법개정안 보도) A. 2024년 이익 기준이라 지금 이익으로는 더 크다
- 법인세 평균실효세율 1%p 인하 → 상장기업 투자율 +0.2%p (남창우, KDI 정책포럼 264호, 2016, 2002~2014 상장기업) B
- 2023년 반도체 불황 뒤 2024년 법인세 62.5조(2023년 80.4조, −22%) A. 반도체 수출 2023년 −24% A
"""
import numpy as np
import industry

ETR0 = 0.20                 # 법인세 / 과세표준 (실효세율, 어림 B/D)
TAX0 = 216.7                # 2027년에 걷을 법인세 (조, 2026년 이익에 매김), 2027 예산안 A
PROFIT0 = TAX0 / ETR0       # 2026년 사업연도 과세표준 (조)
# 과세표준의 산업별 몫 (산업 순서는 industry.NAMES). 2026년 반도체 호황으로 제조업이 크다 (어림 D)
SHARE = np.array([0.005, 0.60, 0.03, 0.08, 0.25, 0.01, 0.025])
CHIP = 0.45                 # 과세표준 중 반도체 기업 몫 (제조업 안, 어림 D)
LEVER = 3.0                 # 매출 1% 변화에 이익 3% 변화 (영업 레버리지, D)
INVEST_CUT = 1.2            # 법인세율 1%p 인상에 투자 수요 −1.2% (KDI: 투자율 −0.2%p ≈ 기업 투자 −2%, 기업 몫 60%, B/D)
CHIP_BUST = 0.4             # '반도체 불황' 상황의 반도체 이익 배수 (2023년처럼, D)


def on(w):
    return w.policy.corp != "off" and industry.on(w)


def setup(w):
    w.chip = 1.0            # 반도체 값 (처음 1)
    w.profit = 0.0          # 이번 해 쌓인 과세표준 (조)
    w.corp_year = None      # 지난해 법인세의 기준 경로 대비 차이 (조)
    w.corp_interim = 0.0    # 그해 8월에 더(덜) 낸 중간예납 (조, 다음 해 3월 확정신고에서 뺀다)
    w.corp_part = None      # 지난해 법인세 차이 중 세율을 바꿔 생긴 몫 (조). 정부 소비로 돌릴 수 있는 '정책이 만든 세수 차이'
    w.corp_part_interim = 0.0
    w.corp_extra = 0.0      # 이번 달 법인세 차이 (모형 금액, 정부가 다음 달 센다)
    w.corp_gap = 0.0        # 그중 세율 때문에 생긴 몫 (모형 금액). 소득세처럼 경기로 준 세수는 넣지 않는다


def rate(w):
    return ETR0 + w.policy.corp_rate / 100


def invest(w):
    """세율을 바꾼 만큼 투자 수요에 곱하는 값 (1년에 걸쳐)."""
    if not on(w) or w.policy.corp_rate == 0:
        return 1.0
    return 1 - INVEST_CUT / 100 * w.policy.corp_rate * min(w.month, 12) / 12


def level(w):
    """이번 달 기업 이익 수준 (기준 경로 = 1). stocks.py도 쓴다."""
    lv, _ = industry.levels(w)
    move = 1 + LEVER * (lv - 1)
    move[1] = (1 - CHIP / SHARE[1]) * move[1] + CHIP / SHARE[1] * move[1] * w.chip
    import basket, carbon, commodity, labor, oil
    return sum(float(a) * float(b) for a, b in zip(SHARE, move)) - oil.profit(w) - commodity.profit(w) - basket.profit(w) - carbon.profit(w) - labor.profit(w)   # 최저임금·보험료로 떠안은 인건비도 (v38). 탄소 값도 (v31). 전기요금도 (v23). 브라우저(Pyodide)와 끝자리까지 같게 차례로 더한다. 유가가 오르면 에너지 값만큼 이익이 준다 (v17), 곡물·금속도 (v20)


def step(w):
    """money.step 안에서, 환율·수출을 정한 뒤에 부른다."""
    w.corp_extra = w.corp_gap = 0.0
    if not on(w):
        return
    w.profit += PROFIT0 / 12 * level(w)
    m = w.month % 12                                        # 12번째 달 = 12월
    gap = part = 0.0
    if m == 0:                                              # 12월: 한 해 이익이 정해진다. 기준 경로(PROFIT0, ETR0) 대비 세금 차이
        w.corp_year = rate(w) * w.profit - ETR0 * PROFIT0
        w.corp_part = (rate(w) - ETR0) * w.profit
        w.profit = 0.0
    if m == 2 and w.corp_year is not None:                  # 다음 해 3월 확정신고(2월 말에 정해 정부가 3월에 센다). 그해 8월 중간예납에서 이미 더(덜) 낸 만큼 뺀다
        gap, part = w.corp_year - w.corp_interim, w.corp_part - w.corp_part_interim
    if m == 7 and w.corp_year is not None:                  # 8월 중간예납 = 지난해 세금의 절반 (7월 말에 정해 정부가 8월에 센다)
        w.corp_interim = gap = 0.5 * w.corp_year
        w.corp_part_interim = part = 0.5 * w.corp_part
    w.corp_extra = gap * 1e4 / w.scale                      # 조 → 모형 금액
    w.corp_gap = part * 1e4 / w.scale
