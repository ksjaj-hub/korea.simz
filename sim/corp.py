"""법인세와 기업 이익 (v13). Policy.corp가 "off"면 v12처럼 움직인다(법인세가 경기·정책에 반응하지 않음).
"2026"이면:
1. 기업 이익(법인세 과세표준)을 산업별로 센다. 2026년 사업연도 과세표준 PROFIT0 = 2027년 법인세 예산 216.7조 / 실효세율 ETR0.
   산업별 몫(SHARE)과 반도체 몫(CHIP)은 어림 D. 이익은 매출보다 크게 움직인다: 산업 매출이 1% 줄면 이익은 LEVER% 준다(고정비, D).
   반도체 이익은 반도체 값(w.chip, 처음 1)에도 비례한다.
2. 낼 때: 12월 결산 법인이 다음 해 3월에 확정신고(그해 세금에서 중간예납을 뺀 나머지), 8월에 중간예납(지난해 세금의 절반).
   그래서 이번 해 이익과 세율의 변화는 다음 해 3월(15번째 달)에 처음 세수에 나타나고, 8월(20번째 달)에 절반이 한 번 더 들어온다.
   정부는 다음 달에 세므로 2월 말(14번째 달)·7월 말(19번째 달)에 정한다(v45. 그전에는 4월·9월에 세어 한 달 늦었다).
   분납으로 3·4·5월, 8·9월에 나뉘어 들어오는 것은 tax_flow.py가 맡는다.
   첫해(1~12번째 달) 세금은 이미 끝난 2026년 이익에 매겨져 정책과 무관하다. (v44 Policy.dart를 켜면 아래 8: 대기업집단 몫은 그해 8월부터)
3. 세율(Policy.corp_rate, 모든 구간 %p): 이번 해 이익부터 적용. 투자(money.py의 투자 수요)가 1년에 걸쳐 1%p당 INVEST_CUT만큼 준다.
4. 모든 금액은 2026년 전망 경로와의 차이다. 기준 세계(세율 그대로, 매출 경로 그대로)면 차이는 0이다.

출처
- 2027년 예산안 국세 584.4조, 법인세 216.7조(2026년 추경 101.3조 대비 +115.4조, 반도체 기업 영업이익 증가), 세정일보 2026-09 A
- 2026년 1~10월 국세 432.2조, 1년 새 +101.5조 중 법인세 +51.9조 (MTN 2026-11-30) A
- 법인세율 모든 구간 1%p 환원(최고 25%)의 세수 효과 연 4.3조 (기획재정부, 2025년 세법개정안 보도) A. 2024년 이익 기준이라 지금 이익으로는 더 크다
- 법인세 평균실효세율 1%p 인하 → 상장기업 투자율 +0.2%p (남창우, KDI 정책포럼 264호, 2016, 2002~2014 상장기업) B
- 2023년 반도체 불황 뒤 2024년 법인세 62.5조(2023년 80.4조, −22%) A. 반도체 수출 2023년 −24% A

다트 실적으로 맞춤 (v44, Policy.dart). "off"면 v45처럼(반도체 몫 0.45, 레버리지 3.0, 불황 배수 0.4, 8월 중간예납 = 지난해 세금 절반, 3월에 한 번에).
"2026"이면 아래 값을 쓴다. 다시 계산: python3 dart_check.py (data/api/dart_firms.csv·dart_totals.csv·fiscal_national_tax.csv를 읽는다).
5. 반도체 몫 CHIP_DART 0.55: 2026년 삼성전자+SK하이닉스 영업이익 약 680조(1~3분기 실적 91·160·191조 + 4분기 컨센서스 약 240조),
   별도(국내) 세전이익은 연결의 0.8쯤(다트 2018 0.79·2025 0.84) → 약 570조, 실효세율 0.2면 법인세 약 114조 = 2027년 예산 216.7조의 0.53.
   다트·월별 국세 회귀(2015~2025)에서 반도체 세전이익 1조가 법인세를 0.315조 움직여(반도체 경기가 다른 회사 이익도 끌어 올림, 반도체 아닌 상장사는 0.190) 조금 올려 0.55 (C).
   다트로 본 지난 몫: 2025년 이익에 매긴 법인세 71조 중 두 회사 약 0.24, 2023년 거의 0. 반도체가 아닌 산업끼리의 몫(SHARE)은 전 그대로 두고 크기만 줄였다.
6. 영업 레버리지 LEVER_DART 3.2: 다트 비금융 상장사(반도체 둘 뺌) 회사×해 1만 7천여 쌍에서 같은 해 안 회사 사이 차이로 본
   '매출 1% 더 늘면 영업이익 몇 %' (매출 가중, 해 고정효과). 한계 이익률 0.169 / 평균 이익률 0.050 = 3.4, 자르는 기준(0.3·0.5·1.0)에 따라 2.8~3.4,
   회사 묶음 부트스트랩 90% 2.5~4.3 → 3.2 (B). 전의 3.0도 범위 안이다.
7. 반도체 불황 배수 CHIP_BUST_DART 0.3: 두 회사 별도 세전이익 2018→2019 ×0.32, 2022→2023 ×0.29 (연결 영업이익은 ×0.38, ×−0.02) (B).
   역사: 불황 해 이익에 매긴 법인세(그해 8~9월 중간예납 + 다음 해 3~5월 확정)는 2019년 −24%, 2023년 −31%.
8. 내는 때 (월별 국세 2014~2026, 열린재정): 확정신고는 3~5월, 중간예납은 8~9월에 나눠 들어온다
   (원천징수 바닥을 뺀 2016~2026 평균 3·4·5월 0.57·0.23·0.20, 8·9월 0.58·0.42, A). 나눠 내기는 tax_flow.py(v45)가 맡고 여기서는 한 번에 낸다.
   정부가 다음 달에 세므로 2월·7월에 내면 3월·8월 세수가 된다.
   2025 사업연도부터 공시대상기업집단 소속 법인(약 2,600곳)은 중간예납을 그해 상반기 실적(가결산)으로만 낸다(법인세법 개정, 국세청 2026-08) A.
   그래서 이 몫(GROUP)은 그해 1~6월 이익으로 8월에 내고, 나머지는 지난해 세금의 절반을 낸다. 2026년 8~9월 중간예납 76.0조(2025년 28.6조)는
   두 회사 상반기 이익(순이익 약 211조)을 바로 따라갔다. GROUP 0.75 = 반도체 몫 0.55 + 나머지의 절반쯤(상위 0.1% 1,058곳이 법인세의 59%, 2024년 신고, 국세청 자료) (C).
   그래서 이번 해 이익이 바뀌면 그해 8월부터 세수가 움직인다(v45까지는 다음 해 3월부터).
"""
import numpy as np
import industry

ETR0 = 0.20                 # 법인세 / 과세표준 (실효세율, 어림 B/D). 2025년 신고 전체 법인 16.9%, 2026년 이익부터 세율 +1%p (v64에 확인)
TAX0 = 216.7                # 2027년에 걷을 법인세 (조, 2026년 이익에 매김), 2027 예산안 A
PROFIT0 = TAX0 / ETR0       # 2026년 사업연도 과세표준 (조)
# 과세표준의 산업별 몫 (산업 순서는 industry.NAMES). 2026년 반도체 호황으로 제조업이 크다 (어림 D)
SHARE = np.array([0.005, 0.60, 0.03, 0.08, 0.25, 0.01, 0.025])
CHIP = 0.45                 # 과세표준 중 반도체 기업 몫 (제조업 안, 어림 D)
LEVER = 3.0                 # 매출 1% 변화에 이익 3% 변화 (영업 레버리지, D)
INVEST_CUT = 1.2            # 법인세율 1%p 인상에 투자 수요 −1.2% (KDI: 투자율 −0.2%p ≈ 기업 투자 −2%, 기업 몫 60%, B−). 한국 회사 자료로는 짧게 0.46%, 길게 2.56% (김학수 2017, v64에 확인)
CHIP_BUST = 0.4             # '반도체 불황' 상황의 반도체 이익 배수 (2023년처럼, D)
# 다트로 맞춘 값 (v44, Policy.dart "2026", 위 5~8)
CHIP_DART = 0.55            # 2026년 과세표준 중 반도체 두 회사 몫 (C)
LEVER_DART = 3.2            # 매출 1%에 영업이익 3.2% (다트 회사 패널, B)
CHIP_BUST_DART = 0.3        # 반도체 불황 때 두 회사 세전이익 배수 (다트 2019·2023, B)
GROUP = 0.75                # 중간예납을 그해 상반기 실적으로 내는 몫 (공시대상기업집단, C)
_NONCHIP = SHARE - CHIP * (np.arange(7) == 1)                               # 반도체 아닌 몫 (합 0.55)
SHARE_DART = _NONCHIP * (1 - CHIP_DART) / _NONCHIP.sum() + CHIP_DART * (np.arange(7) == 1)


def on(w):
    return w.policy.corp != "off" and industry.on(w)


def dart(w):
    """다트로 맞춘 값을 쓰나 (v44)."""
    return getattr(w.policy, "dart", "off") != "off"


def bust(w):
    """'반도체 불황' 상황의 반도체 이익 배수 (industry.scenario가 쓴다)."""
    return CHIP_BUST_DART if dart(w) else CHIP_BUST


def setup(w):
    w.chip = 1.0            # 반도체 값 (처음 1)
    w.profit = 0.0          # 이번 해 쌓인 과세표준 (조)
    w.corp_year = None      # 지난해 법인세의 기준 경로 대비 차이 (조)
    w.corp_interim = 0.0    # 그해 8월에 더(덜) 낸 중간예납 (조, 다음 해 3월 확정신고에서 뺀다)
    w.corp_part = None      # 지난해 법인세 차이 중 세율을 바꿔 생긴 몫 (조). 정부 소비로 돌릴 수 있는 '정책이 만든 세수 차이'
    w.corp_part_interim = 0.0
    w.corp_extra = 0.0      # 이번 달 법인세 차이 (모형 금액, 정부가 다음 달 센다)
    w.corp_gap = 0.0        # 그중 세율 때문에 생긴 몫 (모형 금액). 소득세처럼 경기로 준 세수는 넣지 않는다
    w.corp_settle = (0.0, 0.0)  # 12월에 정한 확정신고 (차이, 세율 몫) (조, v44)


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
    share, chip, lever = (SHARE_DART, CHIP_DART, LEVER_DART) if dart(w) else (SHARE, CHIP, LEVER)
    move = 1 + lever * (lv - 1)
    move[1] = (1 - chip / share[1]) * move[1] + chip / share[1] * move[1] * w.chip
    import basket, carbon, commodity, labor, oil
    return sum(float(a) * float(b) for a, b in zip(share, move)) - oil.profit(w) - commodity.profit(w) - basket.profit(w) - carbon.profit(w) - labor.profit(w)   # 최저임금·보험료로 떠안은 인건비도 (v38). 탄소 값도 (v31). 전기요금도 (v23). 브라우저(Pyodide)와 끝자리까지 같게 차례로 더한다. 유가가 오르면 에너지 값만큼 이익이 준다 (v17), 곡물·금속도 (v20)


def step(w):
    """money.step 안에서, 환율·수출을 정한 뒤에 부른다."""
    w.corp_extra = w.corp_gap = 0.0
    if not on(w):
        return
    w.profit += PROFIT0 / 12 * level(w)
    m = w.month % 12                                        # 12번째 달 = 12월
    if dart(w):
        _pay(w, m)
        return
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


def _pay(w, m):
    """v44: 6월 말에 중간예납을, 12월에 확정신고를 정하고 7월·2월에 낸다(정부가 다음 달 세어 8월·3월 세수)."""
    r = rate(w)
    gap = part = 0.0
    if m == 6:                                              # 6월 말: 그해 중간예납. 대기업집단(GROUP)은 상반기 실적, 나머지는 지난해 세금의 절반
        last, last_part = (w.corp_year, w.corp_part) if w.corp_year is not None else (0.0, 0.0)
        w.corp_interim = GROUP * (r * w.profit - ETR0 * PROFIT0 / 2) + (1 - GROUP) * 0.5 * last
        w.corp_part_interim = GROUP * (r - ETR0) * w.profit + (1 - GROUP) * 0.5 * last_part
    if m == 7:
        gap, part = w.corp_interim, w.corp_part_interim
    if m == 0:                                              # 12월: 한 해 이익이 정해진다. 미리 낸 중간예납을 빼고 다음 해 2월에 낸다
        w.corp_year = r * w.profit - ETR0 * PROFIT0
        w.corp_part = (r - ETR0) * w.profit
        w.corp_settle = (w.corp_year - w.corp_interim, w.corp_part - w.corp_part_interim)
        w.corp_interim = w.corp_part_interim = 0.0
        w.profit = 0.0
    if m == 2:
        gap, part = w.corp_settle
        w.corp_settle = (0.0, 0.0)
    w.corp_extra = gap * 1e4 / w.scale                      # 조 → 모형 금액
    w.corp_gap = part * 1e4 / w.scale
