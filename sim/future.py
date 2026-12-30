"""v19 장기 모드 넓히기: 건강보험·장기요양·국가채무·지역, 그리고 24개월 엔진(ABM)과 잇기.

longrun.py(K6, 인구·국민연금)를 그대로 두고 그 위에 얹는다. 한 해씩 2025→2072년.

1. 경제: 일하는 사람 = 성·나이 인구 × 2025년 나이별 고용률(경제활동인구조사, A, 고용률 변화 없음).
   명목 GDP는 2030년까지 정부 전망(PLANS)을 따르고, 2031년부터 일하는 사람 비율 × 생산성(= longrun의 실질 임금 상승,
   1.6% B, v48. v45까지 1.3%→0.8% D) × 물가로 자란다.
2. 건강보험: 지출 = 2025년 102.4조 × (나이별 1인당 진료비 × 인구의 합, 2025 = 1) × 명목 임금 × (1 + 초과 증가율 HI_X)^해.
   보험료 = 2025년 87.3조 × 보험료율/7.09% × 보험료 바탕(아래 ABM 연결) × 명목 임금. 정부지원 = 보험료 × 14.3%(2025 실제),
   보험료율은 2027년 7.19% 동결 뒤 해마다 1%씩(2022~2026년 평균) 올라 법정 상한 8%에서 멈춘다. 준비금 30.2조(2025년 말)에서 수지를 쌓는다.
   HI_X는 기획재정부 제3차 장기재정전망(2025-09)의 2065년 수지(GDP의 −2.99%)에 맞춘 C값. 준비금 소진(전망 2033년)은 점검용.
3. 장기요양: 인정자 = 나이별 인정률(2025년 인정자 123.5만 × 장기요양실태조사 수급자 나이 분포 ÷ 인구, B) × 인구.
   지출 = 2025년 16.9조 × 인정자 비율 × 명목 임금 × (1 + LTC_X)^해. 보험료 = 건강보험료 × 장기요양 몫(2027년 13.90%),
   국고 = 보험료 20%(법), 국가·지자체 부담 = 지출 19.7%(의료급여 수급자 몫). LTC_X는 같은 전망의 2065년 수지(−1.72%)에 맞춘 C값. 2030년 소진은 점검용.
4. 국가채무(D1): 2025년 결산 1,304.5조, 2026·2027 예산 1,413.8·1,509.5조, 2030년 계획 1,723.8조(사이는 직선, PLANS)를 그대로 쓰고,
   2031년부터 채무 = 지난해 − 관리재정수지. 관리재정수지/GDP = 2030년 계획값(−100.8조 ÷ 새 GDP = −2.4%)에서 출발해, 나이 구조로 달라지는
   기초연금·건보 정부지원·장기요양 정부 몫·공무원·군인연금 적자(기재부 전망 −0.41%→−0.84%)·소득세(ABM 연결)만큼 바뀌고,
   이자(국채 금리 × 지난해 채무)가 붙는다. 국민연금·건보·장기요양 기금이 바닥난 뒤의 부족분은 기본으로 나라빚에 넣지 않는다
   (기재부 전망과 같게, 기금 장부에만). fill="debt"면 나라빚에 넣는다.
5. 지역: 통계청 시도별 장래인구추계(2022, 중위, 2052년까지)의 5세 묶음별 시도 몫을 모형의 전국 인구에 곱한다. 2052년 뒤 몫은 그대로(D).
6. ABM과 잇기:
   가. 나이 구조 가중치: 24개월 엔진의 2만 2,500집을 가구주 나이(39세 이하, 40대, 50대, 60~64세, 65세 이상) × 지역(서울, 그 밖)
      10칸으로 나누고, 해마다 칸의 인구(20~39, 40~49, 50~59, 60~64, 65세+) 비율로 집에 가중치를 준다. 그렇게 다시 센
      건강보험료 바탕이 건강·장기요양 보험료 바탕이 되고, 다시 센 소득세 ÷ 일하는 사람이 소득세/GDP를 바꾼다.
   나. 정책 50년 계속: 화면의 24개월 실험이 낸 나라 살림 차이(중앙값)를 받는다. 2년 누적은 2027년 나라빚에 더하고, 둘째 해
      한 해 차이는 정책이 계속된다고 보고 2028년부터 해마다 더한다. 그 크기가 해마다 바뀌는 모양은 정책을 바꾼 정적 계산(세금·지원금 차이)을
      위 10칸 가중치로 다시 센 것(세금은 임금, 지원금은 물가를 따름), 부가세·법인세·거래세·유류세·보유세는 명목 GDP를 따른다.
      금리·LTV·DSR·쿠폰·지원금·상황은 한 번의 충격으로 보고 2년 누적만 옮긴다. 국민연금 보험료율 손잡이로 생긴 몫은 연금 기금 돈이라 뺀다.
7. 외국인 노동자(v36, e9_long.py): 24개월 실험의 E-9 쿼터·체류 상한이 바뀌면 달라진 E-9 노동자 수(ΔF)를 인구에 얹는다.
   일하는 사람 += ΔF, GDP += ΔF × 한 명 부가가치, 건강보험·장기요양 보험료와 건강보험 지출, 2028년부터 소득세·부가세가 따라 바뀐다.
   나라빚(조원)은 이 세금만큼만 달라지고, 나라빚 비율은 GDP가 커진(작아진) 만큼도 달라진다. 2026년 제도면 v35와 같다.
금액은 조원(명목), 인구는 만 명.
"""
import csv
import os
from dataclasses import replace
import numpy as np
import longrun as L
import e9_long as E9L

HERE = L.HERE
YEARS, START = L.YEARS, L.START
T = len(YEARS)

# 1. 경제 ─ 2025년 연간 고용률 (경제활동인구조사, KOSIS DT_1DA7012S, 2026-12-10 읽음) A
EMP = [(15, 0.061), (20, 0.436), (25, 0.718), (30, 0.809), (35, 0.806), (40, 0.796), (45, 0.802), (50, 0.792), (55, 0.758),
       (60, 0.650), (65, 0.538), (70, 0.418), (75, 0.257)]
# 2030년까지의 명목 GDP·국가채무·관리재정수지 (조원). 사이의 해는 이어 붙이고(GDP는 같은 비율로, 채무·수지 비율은 직선), 2031년부터 모형이 굴린다. 두 벌이 있다:
# "2027" (v56, 기본): 반도체 값이 올라 커진 명목 GDP와 확정 예산.
#   GDP: 2025년 2,676.7조(한국은행 잠정) A, 2026년 +23.8%, 2027년 +8.7%(재정경제부 2027년 경제정책방향, 2026-12-22) A → 3,602조. 2027→2030년은 예산정책처
#        중기 전망의 증가율(2027년 3,504조 → 2030년 1,711.4조 ÷ 42.5% = 4,027조, 해마다 4.7%)을 이어 4,140조 B
#   채무: 2025년 결산 1,304.5, 2026년 예산 1,413.8, 2027년 확정 예산 1,509.5(국회 2026-12-02, 정부안 1,519.8) A. 2030년 계획 1,734.1에서 국회가 줄인 10.3을 뺀 1,723.8 B
#   수지: 2025년 결산 −104.2, 2026년 −106.9(예산 −3.9%), 2027년 확정 예산 −7.8, 2030년 계획 −100.8 (2026~2030 국가재정운용계획) A
#   정부가 예산서에 쓴 2027년 비율 48.0%는 GDP가 커지기 전 전망으로 나눈 값이고, 41.9%는 새 전망 3,602조로 나눈 값이다.
# "v54": 넣기 전. GDP를 예산안의 채무와 비율에서 거꾸로 구했다(2025년 1,304.5 ÷ 49.0%, 2027년 1,519.8 ÷ 48.3%, 2030년 1,734 ÷ 48.5%). 반도체 값이 되돌아가 GDP가
#   옛 전망대로가 되는 경우이기도 하다(future_check.py). HI_X·LTC_X도 2025-09 기재부 전망에 맞춘 값이라 이 GDP로 맞춘다(fit).
GDP_V54 = 1304.5 / 0.490
GDP25, GDP27 = 2676.7, 2676.7 * 1.238 * 1.087
GDP30 = GDP27 * (1711.4 / 0.425) / (2676.7 * 1.22 * 1.073)
PLANS = {"2027": dict(gdp={2025: GDP25, 2026: GDP25 * 1.238, 2027: GDP27, 2030: GDP30},
                      debt={2025: 1304.5, 2026: 1413.8, 2027: 1509.5, 2030: 1723.8},
                      bal={2025: -104.2 / GDP25, 2026: -106.9 / (GDP25 * 1.238), 2027: -7.8 / GDP27, 2030: -100.8 / GDP30}),
         "v54": dict(gdp={2025: GDP_V54, 2027: 1519.8 / 0.483, 2030: 1734.0 / 0.485},
                     debt={2025: 1304.5, 2026: 1413.8, 2027: 1519.8, 2030: 1734.0},
                     bal={2025: -104.2 / GDP_V54, 2026: -0.039, 2027: -0.001, 2030: -0.029})}

# 2. 건강보험 (조원). 2025년 결산(현금 기준, 건보공단 2026-01-28) A
HI_SPEND0, HI_PREM0, HI_SUB0, HI_IN0, HI_RES0 = 102.36, 87.28, 12.49, 102.86, 30.22
HI_RATE = {2025: 0.0709, 2026: 0.0719, 2027: 0.0719}   # 보험료율 A (2027년 동결, 건정심 2026-09-08)
HI_STEP = 0.01                              # 2028년부터 보험료율 연 인상률 (2022~2026년 평균 0.97%, B)
HI_CAP = 0.08                               # 법정 상한 8% (국민건강보험법 제73조) A
HI_X = 0.002                                # 1인당 진료비가 임금보다 빨리 느는 정도 (C: 기재부 2065년 건강보험 수지 −2.99%/GDP에 맞춤, fit())
# 나이별 1인당 진료비 모양 (5세 묶음 0~4 … 80~84, 85+). 2025년 건강보험통계연보의 65세 미만 162만·65세 이상 576만(A)에 맞추고,
# 묶음 안의 모양은 생애 의료비 연구(78세 정점, 건강보험연구원 2026-01)를 본뜬 어림 (D)
CLAIM_SHAPE = [1.0, 0.6, 0.45, 0.45, 0.5, 0.55, 0.65, 0.75, 0.85, 0.95, 1.15, 1.4, 1.75, 0.8, 0.98, 1.15, 1.25, 1.25]

# 3. 장기요양 (조원)
LTC_SPEND0 = 16.9                           # 2025년 지출 (건보공단 전망, 뉴시스 2025-10-21) B
LTC_PREM0 = 11.16                           # 2025년 보험료 징수 (2025 노인장기요양보험통계연보) A
LTC_SUB = 0.20                              # 국고지원 = 예상 보험료 수입의 20% (법 제58조, 2025 예산 2.27조 ≈ 19.9%) A
LTC_GOV = 0.197                             # 국가·지자체 부담금 / 지출 (의료급여 수급자 몫, 2025 예산 3.35/16.95) B
LTC_RES0 = 5.0                              # 2025년 말 준비금 (2024-09 4.9조, 2025년 수지 거의 0) B
LTC_SHARE = {2025: 0.1295, 2026: 0.1314, 2027: 0.1390}   # 장기요양보험료 / 건강보험료 A (2027년 0.9994%, 2026-10-30)
LTC_X = 0.0005                              # 인정자 1인당 지출이 임금보다 빨리 느는 정도 (C: 기재부 2065년 장기요양 수지 −1.72%/GDP에 맞춤, fit())
# 인정률(나이별 인정자 / 인구): 2025년 인정자 1,235,045명(A) × 수급자 나이 분포(2025 장기요양실태조사: 85세+ 47.3%, 75~84세 37.6%,
# 80세+ 71.4%, A)를 2025년 인구로 나눈 값. 65세 미만 4%·65~74세 11.1%는 나머지를 나눈 어림 (B/D)
LTC_RATE = [(40, 0.0024), (65, 0.022), (75, 0.092), (80, 0.222), (85, 0.513)]

# 4. 국가채무 (조원). 2030년까지는 위 PLANS
DEBT_RATE = 0.03                            # 국채 평균 금리 (2025년 이자 30.3조 / 국고채 1,159조 = 2.6%, 2026년 조달금리 2.8~3.9%) B
CIVIL = (-0.0041, -0.0084)                  # 공무원·군인연금 수지 / GDP, 2025년 → 2065년 (기재부 제3차 장기재정전망) B
ANCHOR = 2030                               # 이 해의 관리재정수지를 계획값에 맞춘다

DEFAULT = dict(hi_cap=HI_CAP, hi_sub=HI_SUB0 / HI_PREM0, care_share=LTC_SHARE[2027], debt_rate=DEBT_RATE, fill="none", plan="2027")
PERMANENT_GDP = ("vat", "corp", "stx", "fuel", "prop_x", "jongbu", "cgt", "acq", "div", "voucher", "ctax", "ets", "auction", "cback")    # 명목 GDP를 따라 계속되는 정책
MICRO = ("tax_shift", "basic", "child", "min_wage")                     # 집마다 세금·지원금으로 다시 셀 수 있는 정책
BANDS = [(20, 40), (40, 50), (50, 60), (60, 65), (65, 101)]             # ABM 가구주 나이 칸의 인구 범위


def _rows(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return list(csv.reader(line for line in f if not line.startswith("#")))


def regions_data():
    """통계청 시도별 장래인구추계(중위, 2025~2052년 일부 해). 5세 묶음 17개(80+는 하나) × 지역."""
    head, *rows = _rows("regions.csv")
    years = [int(y) for y in head[2:]]
    out = {}
    for r, age, *v in rows:
        out.setdefault(r, []).append([float(x) for x in v])
    head, *rows = _rows("sido.csv")
    sido = {}
    for r, k, *v in rows:
        sido.setdefault(r, {})[k] = np.array([float(x) for x in v])
    return years, {k: np.array(v) for k, v in out.items()}, sido


def bands17(pop):
    """[해, 나이] → [해, 17] (0~4 … 75~79, 80+)."""
    out = np.stack([pop[:, 5 * k:5 * k + 5].sum(1) for k in range(16)] + [pop[:, 80:].sum(1)], 1)
    return out


def regions(pop, R):
    """모형의 전국 인구(성 합, [해, 나이])를 시도 몫으로 나눈다. 돌려주는 값: 서울·인천·경기 [해, 17] (명)과 시도 표."""
    years, data, sido = R
    nat = bands17(pop)
    share = {}
    for r in ("서울", "인천", "경기"):
        s = data[r] / data["전국"]                                  # [17, 7해]
        share[r] = np.stack([[np.interp(y, years, s[k]) for k in range(17)] for y in YEARS])
    reg = {r: nat * share[r] for r in share}
    total = pop.sum(1)
    old = pop[:, 65:].sum(1)
    table = {}
    for r, v in sido.items():
        if r == "전국":
            continue
        t = np.array([np.interp(y, years, v["T"] / sido["전국"]["T"]) for y in YEARS]) * total
        o = np.array([np.interp(y, years, v["O"] / sido["전국"]["O"]) for y in YEARS]) * old
        table[r] = (t, o)
    return reg, table


# 6가. ABM과 잇기: 10칸 장부 ──────────────────────────────────────────────
_CACHE = {}


def micro(homes, c=None):
    """24개월 엔진의 첫 달 전 가구 장부를 10칸(가구주 나이 5 × 지역 2)으로 모은다. c는 화면 정책(lab.BASE 형식)으로, 세금·복지 정책만 쓴다.
    돌려주는 값(칸마다, 조원/년): tax 소득세(지방세 포함), insure 근로자 보험료, grant 규칙 지원금, hbase 건강보험료 바탕(급여 + 신고 사업소득), pay 시장소득."""
    import korea, tax
    import lab as Lab
    from base import OLD
    knobs = ("law", "tax_shift", "pension", "basic", "child", "min_wage")
    key = None if c is None else tuple(c[k] for k in knobs)
    if (id(homes), key) in _CACHE:
        return _CACHE[(id(homes), key)]
    w = korea.build(homes, 1, None, None, None)
    if c is not None:
        w.policy = replace(w.policy, **{k: v for k, v in Lab.settle({k: c[k] for k in knobs}).items()})
        korea.retax(w)
    w1, w2, biz, *_ = tax.split(w)
    head = np.where(w.age < OLD, w.age, np.where(w.old65 > 0, 4, 3))           # 0 ≤39, 1 40대, 2 50대, 3 60~64, 4 65+
    cell = head * 2 + (w.region > 0)                                           # × 지역 (0 서울, 1 그 밖)
    k = w.scale * 1e-4
    sums = lambda x: np.bincount(cell, weights=x, minlength=10) * k
    out = dict(tax=sums(w.tax_year), insure=sums(w.insure_year), grant=sums(w.grant * 12), hbase=sums(w1 + w2 + tax.REPORTED * biz),
               pay=sums(w.pay), boss=sums((w1 + w2) * w.policy.pension / 2), homes=np.bincount(cell, minlength=10))   # boss: 회사가 내는 국민연금
    _CACHE[(id(homes), key)] = out
    return out


def weights(pop, reg):
    """해마다 칸 가중치 [해, 10]: 칸 인구 / 2025년 칸 인구. 서울은 시도 몫, 그 밖은 전국 − 서울."""
    def band(p17, lo, hi):
        return p17[:, lo // 5:(hi // 5 if hi < 80 else 16)].sum(1) + (p17[:, 16] if hi > 80 else 0)
    nat, seoul = bands17(pop), reg["서울"]
    f = np.zeros((T, 10))
    for a, (lo, hi) in enumerate(BANDS):
        s = band(seoul, lo, hi)
        r = band(nat, lo, hi) - s
        f[:, 2 * a], f[:, 2 * a + 1] = s / s[0], r / r[0]
    return f


# 5·6나. 해마다 계산 ─────────────────────────────────────────────────────────
def economy(pop, prod=0.0, numbers="2026", plan="2027"):
    """일하는 사람(만 명), 실질 GDP 지수, 명목 GDP(조원), 물가·임금 지수."""
    price, wage = L.index(prod, numbers)
    emp = np.zeros(101)
    for i, (a, r) in enumerate(EMP):
        emp[a:(EMP[i + 1][0] if i + 1 < len(EMP) else 101)] = r
    workers = pop @ emp / 1e4
    prod = wage / price                                                        # 실질 임금 = 생산성
    real = workers / workers[0] * prod
    nominal = real * price
    path = PLANS[plan]["gdp"]
    ys = sorted(path)
    plan = np.exp(np.interp(YEARS, ys, np.log([path[y] for y in ys])))
    i = ys[-1] - START
    gdp = np.where(YEARS <= ys[-1], plan, plan[i] * nominal / nominal[i])      # 2030년까지 정부 계획, 그 뒤 모형 성장률
    real = np.where(YEARS <= ys[-1], plan / price / (plan[0] / price[0]), gdp / price / (plan[0] / price[0]))
    return workers, real, gdp, price, wage


def hi_rate(y, cap):
    if y in HI_RATE:
        return HI_RATE[y]
    return min(HI_RATE[2027] * (1 + HI_STEP) ** (y - 2027), max(cap, HI_RATE[2027]))


def funds(pop, base, wage, c, hi_x=None, ltc_x=None, dF=None):
    """건강보험과 장기요양 기금. base: 건강보험료 바탕 지수(2025 = 1). dF: 정책으로 달라진 E-9 노동자(명, v36)."""
    hi_x = HI_X if hi_x is None else hi_x
    ltc_x = LTC_X if ltc_x is None else ltc_x
    p17 = bands17(pop)
    p18 = np.concatenate([p17[:, :16], pop[:, 80:85].sum(1, keepdims=True), pop[:, 85:].sum(1, keepdims=True)], 1)
    shape = np.array(CLAIM_SHAPE)
    under, over = p18[0, :13], p18[0, 13:]
    shape = np.concatenate([shape[:13] * 162.4 / (shape[:13] @ under / under.sum()), shape[13:] * 576.1 / (shape[13:] @ over / over.sum())])
    need = p18 @ shape
    rate = np.zeros(101)
    for i, (a, r) in enumerate(LTC_RATE):
        rate[a:(LTC_RATE[i + 1][0] if i + 1 < len(LTC_RATE) else 101)] = r
    who = pop @ rate                                                           # 장기요양 인정자 (명)
    t = YEARS - START
    hr = np.array([hi_rate(y, c["hi_cap"]) for y in YEARS])
    share = np.array([LTC_SHARE.get(y, c["care_share"]) for y in YEARS])
    other = (HI_IN0 - HI_PREM0 - HI_SUB0) / HI_PREM0                         # 그 밖 수입(이자·부담금 등) / 보험료
    hi = dict(spend=HI_SPEND0 * need / need[0] * wage * (1 + hi_x) ** t, prem=HI_PREM0 * hr / hr[0] * base * wage)
    lt = dict(spend=LTC_SPEND0 * who / who[0] * wage * (1 + ltc_x) ** t)
    lt["prem"] = LTC_PREM0 * (hr * share) / (hr[0] * share[0]) * base * wage
    if dF is not None and dF.any():                                           # v36: E-9 보험료와 진료비 (20~44세 1인당 진료비 × USE_F)
        young = sum(v * shape[a // 5] for a, v in E9L.AGE_SHAPE)
        hp, lp, hs = E9L.health(dF, hr, share, wage, HI_SPEND0 * young / need[0])
        hi["prem"], lt["prem"], hi["spend"] = hi["prem"] + hp, lt["prem"] + lp, hi["spend"] + hs * (1 + hi_x) ** t
    hi["sub"] = hi["prem"] * np.where(YEARS == START, HI_SUB0 / HI_PREM0, c["hi_sub"])
    hi["inc"] = hi["prem"] * (1 + other) + hi["sub"]
    lt["sub"] = LTC_SUB * lt["prem"]
    lt["gov"] = LTC_GOV * lt["spend"]
    lt["inc"] = lt["prem"] + lt["sub"] + lt["gov"]
    for f, res0 in ((hi, HI_RES0), (lt, LTC_RES0)):
        res = [res0]
        for i in range(1, T):
            res.append(res[-1] + f["inc"][i] - f["spend"][i])
        f["res"] = np.array(res)
        gone = np.nonzero(f["res"] < 0)[0]
        f["empty"] = int(YEARS[gone[0]]) if len(gone) else None
    hi["need"] = hi["spend"] / (hi["prem"] / hr * (1 + other + c["hi_sub"]))   # 한 해 수지를 맞추는 보험료율
    lt["who"] = who
    return hi, lt, hr


def carry(lab, cells, f, price, wage, gdp):
    """24개월 실험의 나라 살림 차이를 50년으로 옮긴다. 돌려주는 값: (2027년 말 채무 변화, 해마다 관리재정수지 변화 조원)."""
    flow = np.zeros(T)
    if not lab:
        return 0.0, flow
    import lab as Lab
    c, fiscal = Lab.full(lab["c"]), lab["fiscal"]
    once = -fiscal[min(23, len(fiscal) - 1)]                                  # 2년 누적(살림이 나아지면 채무가 준다)
    year2 = fiscal[23] - fiscal[11] if len(fiscal) >= 24 else 0.0
    keep = [k for k in MICRO + PERMANENT_GDP if c[k] != Lab.BASE[k]]
    if not keep and c["pension"] == Lab.BASE["pension"]:
        return once, flow
    homes = lab["homes"]
    b = micro(homes, Lab.BASE)
    p = micro(homes, c)
    nopen = micro(homes, {**c, "pension": Lab.BASE["pension"]})
    d_tax = (p["tax"] + p["insure"]) - (b["tax"] + b["insure"])
    d_tax0 = (nopen["tax"] + nopen["insure"]) - (b["tax"] + b["insure"])
    d_grant = nopen["grant"] - b["grant"]
    static, static0 = d_tax.sum() - d_grant.sum(), d_tax0.sum() - d_grant.sum()
    nps = static - static0 + (p["boss"] - b["boss"]).sum()                     # 국민연금 보험료(근로자 + 회사)는 연금 기금 돈이라 뺀다 (2년 누적에서도)
    if abs(nps) > 1e-6:
        year2 -= nps
        once += 2 * nps
    i27 = 2027 - START
    shape_micro = (f @ d_tax0 * wage / wage[i27] - f @ d_grant * price / price[i27])
    gdp_kind = any(c[k] != Lab.BASE[k] for k in PERMANENT_GDP)
    micro_kind = abs(static0) > 1e-6
    if micro_kind and gdp_kind:
        flow = shape_micro + (year2 - static0) * gdp / gdp[i27]          # 세금·지원금 몫은 정적 계산 크기, 나머지는 GDP를 따른다
    elif micro_kind:
        flow = shape_micro / static0 * year2
    elif gdp_kind:
        flow = year2 * gdp / gdp[i27]
    flow = np.where(YEARS >= 2028, flow, 0.0)
    return once, flow


def debt(gdp, extra, c, carry_once, carry_flow, start=None):
    """국가채무 경로(조원)와 관리재정수지/GDP(%).
    extra: 기준 해(2030) 대비 늘어난 나이 관련 적자(조원, + = 적자). carry_once·carry_flow: 24개월 정책을 옮긴 것(채무 +, 수지 +).
    start=(해, 채무/GDP, 관리재정수지/GDP)면 계획 대신 그 해에서 출발한다(기재부 전망과 같은 출발점으로 맞대 보기)."""
    r = c["debt_rate"]
    if start:
        anchor, ratio, bal = start
        plan = ratio * gdp
        bals = np.full(T, bal)
    else:
        p = PLANS[c["plan"]]
        anchor, bal = ANCHOR, p["bal"][ANCHOR]
        ys = sorted(p["debt"])
        plan = np.interp(YEARS, ys, [p["debt"][y] for y in ys])
        bals = np.interp(YEARS, ys, [p["bal"][y] for y in ys])                # 결산·예산·계획 A
    i0 = anchor - START
    prim0 = bal + r * plan[max(i0 - 1, 0)] / gdp[i0]                          # 기준 해의 이자 뺀 수지
    out, offset = [], 0.0
    bal_out = []
    for i, y in enumerate(YEARS):
        if y <= anchor:
            prev = offset
            offset = offset * (1 + r) - carry_flow[i] + (carry_once if y == 2027 else 0.0)
            out.append(plan[i] + offset)
            bal_out.append(bals[i] + (carry_flow[i] - r * prev) / gdp[i])       # 2년 누적(carry_once)은 수지 그림에 안 넣고 채무에만
        else:
            b = prim0 - (extra[i] - carry_flow[i]) / gdp[i] - r * out[-1] / gdp[i]
            out.append(out[-1] - b * gdp[i])
            bal_out.append(b)
    return np.array(out), np.array(bal_out)


def run(c=None, d=None, cells=None, lab=None, R=None, hi_x=None, ltc_x=None, start=None):
    """화면용: 인구·국민연금(longrun) + 건강보험·장기요양·국가채무·지역. cells는 micro(homes) (없으면 보험료·소득세 바탕을 일하는 사람 수로 어림).
    lab = {"c": 화면 정책, "fiscal": 24개월 나라 살림 차이 중앙값(조원, 달마다), "homes": 가구}이면 그 정책을 50년 계속한다."""
    c = {**L.DEFAULT, **DEFAULT, **(c or {})}
    d = d or L.load()
    R = R or regions_data()
    if lab and "e9" in lab["c"]:                                              # v36: 24개월 실험의 E-9 쿼터·체류 상한을 50년 계속
        c["e9"], c["e9_stay"] = float(lab["c"]["e9"]), float(lab["c"].get("e9_stay", E9L.STAY))
    if lab and "e8" in lab["c"]:                                              # v40: 계절근로 배정도 24개월 실험 손잡이를 따른다
        c["e8"] = float(lab["c"]["e8"])
    pp = L.people(d, c)
    pn = L.pension(d, c, pp)
    e9 = E9L.changed(c)
    dF = pp["e9"]["dF"]
    pop_all = pp["pop"].sum(axis=1)                                           # 얹은 E-9 포함 (인구·지역 그림)
    pop = pop_all - pp["e9"]["pop"].sum(axis=1)                                # 내국인 쪽 (고용률·세금·보험 바탕)
    out = L.run(c, d)
    workers, real, gdp, price, wage = economy(pop, c["prod"], c["numbers"], c["plan"])
    gdp_nat, workers_nat = gdp, workers
    if e9:
        ev = pp["e9"]
        add = E9L.gdp(dF, wage) + ev["dVA"] * wage                            # v39: 계절근로·일하는 유학생 몫
        workers, real, gdp = workers + (dF + ev["dW"]) / 1e4, real * (gdp + add) / gdp, gdp + add
    reg, table = regions(pop_all, R)
    if cells is not None:
        reg = regions(pop, R)[0] if e9 else reg
        f = weights(pop, reg)
        base = f @ cells["hbase"] / cells["hbase"].sum()
        taxes = f @ cells["tax"] / cells["tax"].sum()
    else:
        f = None
        base = taxes = workers_nat / workers_nat[0]
    hi, lt, hr = funds(pop, base, wage, c, hi_x, ltc_x, dF if e9 else None)
    # 2030년 대비 늘어나는 나이 관련 적자 (조원, 명목)
    tax0 = cells["tax"].sum() if cells is not None else 99.3                   # ABM 2026년 소득세(지방세 포함) 조원
    income_tax = tax0 * taxes * wage                                           # 나이 구조로 다시 센 소득세
    civil = np.interp(YEARS, [2025, 2065], CIVIL) * gdp_nat
    gov = np.array(pn["basic"]) + hi["sub"] + lt["sub"] + lt["gov"] - civil - income_tax
    fill = np.zeros(T)
    if c["fill"] == "debt":                                                   # 기금이 바닥난 뒤의 부족분을 나라빚으로
        for res in (np.array(pn["fund"]), hi["res"], lt["res"]):
            fill += np.maximum(0, -res) - np.maximum(0, -np.r_[res[0], res[:-1]])
    i_a = (start[0] if start else ANCHOR) - START
    extra = gov + fill - (gov[i_a] / gdp_nat[i_a]) * gdp_nat
    if e9:
        extra = extra - E9L.fiscal(YEARS, dF, wage) - np.where(YEARS >= E9L.FLOW_FROM, pp["e9"]["dTax"] * wage, 0.0)   # E-9 소득세·부가세, v39 계절근로·유학생 부가세 (2028년부터)
    once, flow = carry(lab, cells, f, price, wage, gdp_nat) if lab and cells is not None else (0.0, np.zeros(T))
    dbt, bal = debt(gdp_nat, extra, c, once, flow, start=start)               # 빚(조원)은 내국인 쪽 GDP로 굴리고, 비율만 E-9 몫을 더한 GDP로 나눈다
    if e9:
        bal = bal * gdp_nat / gdp
    seoul = reg["서울"].sum(1)
    capital = seoul + reg["인천"].sum(1) + reg["경기"].sum(1)
    cap_old = reg["서울"][:, 13:].sum(1) + reg["인천"][:, 13:].sum(1) + reg["경기"][:, 13:].sum(1)
    total, old = pop.sum(1), pop[:, 65:].sum(1)
    i52 = 2052 - START
    sido = sorted(((r, float(o[i52] / t[i52] * 100), float(t[i52] / 1e4)) for r, (t, o) in table.items()), key=lambda x: -x[1])
    rnd = lambda a: [float(x) for x in a]
    out.update(gdp=rnd(gdp), growth=rnd(np.r_[real[1] / real[0], real[1:] / real[:-1]] * 100 - 100),
               workers=rnd(workers), debt=rnd(dbt), debt_ratio=rnd(dbt / gdp * 100), balance=rnd(bal * 100),
               hi_res=rnd(hi["res"]), hi_spend=rnd(hi["spend"]), hi_inc=rnd(hi["inc"]), hi_bal_gdp=rnd((hi["inc"] - hi["spend"]) / gdp * 100),
               hi_rate=rnd(hr * 100), hi_need=rnd(hi["need"] * 100), hi_empty=hi["empty"],
               ltc_res=rnd(lt["res"]), ltc_spend=rnd(lt["spend"]), ltc_who=rnd(lt["who"] / 1e4), ltc_bal_gdp=rnd((lt["inc"] - lt["spend"]) / gdp * 100), ltc_empty=lt["empty"],
               seoul=rnd(seoul / 1e4), capital_share=rnd(capital / total * 100), capital_old=rnd(cap_old / capital * 100),
               rest_old=rnd((old - cap_old) / (total - capital) * 100), sido_2052=sido, carry=rnd(flow), carry_once=float(once))
    if e9:                                                                     # v36: 정책으로 달라진 E-9 (만 명)와 그 돈 (조원)
        out.update(e9=rnd(dF / 1e4), e9_now=rnd(pp["e9"]["F"] / 1e4), e9_base=rnd(pp["e9"]["F0"] / 1e4),
                   e9_nps=rnd(np.array(pn["e9_in"]) - np.array(pn["e9_back"])), e9_tax=rnd(E9L.fiscal(YEARS, dF, wage)),
                   e9_gdp=rnd((gdp / gdp_nat - 1) * 100), e9_c=[c["e9"], c["e9_stay"], c["e74"]],
                   e74=rnd(pp["e9"]["dC"] / 1e4), e74_now=rnd(pp["e9"]["C"] / 1e4), e74_base=rnd(pp["e9"]["C0"] / 1e4))   # E-7-4 전환 (만 명/년)
        v = pp["e9"]["v"]
        if v is not None:                                                      # v39: 계절근로(인년 차이)·유학생(체류 차이)·남는 졸업생(명/년), 만 명
            out.update(e8=rnd(v["d8"] / 1e4), stu=rnd(v["stock"] / 1e4), stu_settle=rnd(v["grad"] / 1e4), visa_c=[c["e8"], c["stu"], c["stu_stay"]])
        r = pp["e9"]["r"]
        if r is not None:                                                      # v41: 머무는 결혼이민자·영주권 덕에 남는 사람(가족 포함) 차이, 만 명/년
            out.update(mar=rnd(r["dM"] / 1e4), f5=rnd(r["dP"] / 1e4), res_c=[c["mar"], c["f5"]])
    return out


def fit(cells=None, hi=-0.0299, ltc=-0.0172):
    """HI_X, LTC_X를 기재부 제3차 장기재정전망(2025-09)의 2065년 수지/GDP(건강보험 −2.99%, 장기요양 −1.72%)에 맞춘다(이분법).
    준비금 소진 해(2033년, 2030년)는 맞춘 값이 아니라 점검용이다."""
    c = {**L.DEFAULT, **DEFAULT}
    d, R = L.load(), regions_data()
    pop = L.people(d, c)["pop"].sum(axis=1)
    workers, real, gdp, price, wage = economy(pop, plan="v54")                # 2025-09 전망과 같은 잣대: 반도체 값이 오르기 전 GDP
    reg, _ = regions(pop, R)
    base = weights(pop, reg) @ cells["hbase"] / cells["hbase"].sum() if cells is not None else workers / workers[0]
    i = 2065 - START
    found = []
    for k, target in ((0, hi), (1, ltc)):
        lo, up = -0.03, 0.06
        for _ in range(40):
            x = (lo + up) / 2
            f = funds(pop, base, wage, c, *((x, None) if k == 0 else (None, x)))[k]
            lo, up = (x, up) if (f["inc"][i] - f["spend"][i]) / gdp[i] > target else (lo, x)
        found.append(round((lo + up) / 2, 4))
    return found
