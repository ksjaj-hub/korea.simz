"""K6 장기 모드: 인구와 국민연금 기금을 한 해씩 2072년까지 굴린다.

인구는 코호트 요인법이다. 성·나이(0~100세 이상)별 인구에서 한 해마다
  죽는 사람(성·나이별 사망률) → 한 살 더 먹음 → 태어난 아이(여성 15~49세 × 나이별 출산율) → 국제 이동(내국인은 나이별 비율, 외국인은 나이 모양 고정)
을 계산한다. 출발점과 가정(출산율·사망률·이동)은 통계청 장래인구추계 2022 중위 값이다(sim/people/*.csv).
손대지 않으면 통계청 중위 추계를 그대로 다시 그리는지 longrun_check.py가 확인한다.

국민연금은 기금 하나의 장부다(조원, 명목).
  보험료 = 보험료율 × 가입자(18~59세 인구 × 가입 비율) × 1인당 기준소득(명목 임금 따라 오름)
  급여   = 수급 나이 이상 인구 × 1인당 급여(받는 사람 평균 지수 × 성숙도: 가입 기간이 긴 세대가 은퇴하며 오름)
           새로 받는 사람의 연금은 그해 임금에 맞춰지고, 이미 받는 사람의 연금은 물가만 따라 오른다(국민연금법 제51조, v48). v45까지는 모두 임금을 따랐다
  기금   = 지난해 기금 + 보험료 − 급여 + 운용수익(수익률 × 연중 평균 기금)
성숙도 곡선(MATURE, TAU)은 국회예산정책처 2026년 6월 수정 전망(2030년 급여 81.9조, 기금 정점 2049년, 소진 2069년)에 맞춘 C값.
기초연금은 65세 이상 인구 × 1인당 금액(물가 따라 오름)으로 같이 셈한다.

건강보험·장기요양·국가채무·지역과 24개월 ABM과의 연결은 future.py(v19)가 이 모듈 위에 얹는다.
v36: 24개월 엔진의 E-9 고용허가 쿼터·체류 상한(c의 e9, e9_stay)을 바꾸면 달라진 E-9 노동자 수를 인구에 얹고(e9_long.py),
국민연금에는 그들의 보험료와 반환일시금을 따로 셈한다. 기본값(8만, 4.83년)이면 v35와 같다.
v48: 실질 임금 상승률과 받는 연금의 오르는 방식을 고쳤다. c의 numbers가 "off"면 v45처럼(24개월 엔진의 Policy.numbers와 같은 스위치).
"""
import csv
import os
import numpy as np
import e9_long as E9L

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "people")
START, END = 2025, 2072
YEARS = np.arange(START, END + 1)
AGES = 101                                   # 0~99세 한 살씩, 100은 100세 이상
BOYS = 105 / 205                             # 출생 성비 105 (B)

# 국민연금 (조원, 명목). 출처: 국회예산정책처 「국민연금 재정 수정전망」(2026-06), 「2026~2030 중기 재정전망」
FUND0 = 1458.0                               # 2025년 말 적립금 (A)
SUBSCRIBERS0 = 2181.0                        # 2025년 가입자 (만 명, A)
BENEFICIARIES0 = 768.0                       # 2025년 수급자 (만 명, A)
CONTRIB0 = 63.9                              # 2025년 보험료 수입 (A)
SPEND0 = 49.7                                # 2025년 급여 지출 (A)
RETURN = 0.046                               # 기금 운용수익률 2026~ (예산정책처 가정, B)
CPI = {2026: 2.7, 2027: 2.4, 2028: 2.2, 2029: 2.0}            # 그 뒤 2.0 (예산정책처, B)
WAGE = {2026: 3.2, 2027: 6.5, 2028: 4.7, 2029: 3.3, 2030: 3.2}  # 명목 임금 상승률 (예산정책처 중기, B)
REAL_WAGE, REAL_WAGE_V45 = (1.6, 1.6), (1.3, 0.8)   # 2031년 실질 임금 상승률 → 2072년 (v48, B, 폭 1.4~1.9: 예산정책처 2022~2070 장기 전망 표 8의 명목 임금 3.2~3.7%에서
                                             # 물가 1.8~1.9%를 뺀 값). v45까지 1.3에서 0.8로 줄어듦 (D: 생산성 둔화 어림)
MATURE, TAU = 0.93, 19.0                     # 수급자 1인당 급여의 성숙: (1 + MATURE×(1−e^(−t/TAU))) (C, 예산정책처 경로에 맞춤. v48에서 받는 연금 규칙을 고치며 다시 맞춤)
MATURE_V45, TAU_V45 = 1.14, 29.5             # v45까지 (받는 연금도 임금을 따른다고 볼 때 맞춘 값)
PAST = 1.02 / 1.035                          # 2025년에 이미 받던 사람: 한 해 먼저 받기 시작할 때마다 연금이 이만큼 낮다 (그동안 임금 3.5%, 물가 2.0%씩 올랐다고 봄, D)
BASIC0 = 24.1                                # 2025년 기초연금 지출 (조원, A)

DEFAULT = dict(tfr=None, migrate=1.0, life=1.0, nps_rate=0.13, nps_age=65, nps_return=RETURN, prod=0.0, e9=E9L.E9, e9_stay=E9L.STAY, e74=E9L.E74, e8=E9L.V.E8, stu=E9L.V.STU, stu_stay=E9L.V.STU_STAY, mar=E9L.R.MAR, f5=E9L.R.F5, numbers="2026")   # numbers: 근거를 찾아 바꾼 숫자(v48), "off" v45처럼. prod: 2031년 뒤 실질 임금(생산성) 상승률에 더하는 %p (v19). e9·e9_stay: E-9 쿼터(천 명/년)·체류 상한(년), e74: E-7-4 숙련 전환 쿼터(천 명/년) (v36), e8: 계절근로 배정(천 명/년)·stu: 신규 유학생(만 명/년)·stu_stay: 졸업생 정착(%) (v39), mar: 외국인 배우자와의 혼인(천 건/년)·f5: 새 영주권(천 명/년) (v41)


def _read(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return [r for r in csv.reader(line for line in f if not line.startswith("#"))]


def load():
    """통계청 장래인구추계 2022(중위)를 성·한 살 단위 표로 펼친다."""
    head, *rows = _read("by_age.csv")
    group = np.zeros((2, 21))
    for sex, age, *v in rows:
        group[0 if sex == "m" else 1, int(age) // 5] = float(v[0])   # 2025년, 5세 묶음
    pop = np.zeros((2, AGES))
    for s in range(2):
        g = group[s, :20] / 5
        for k in range(20):                                   # 묶음 합은 지키고 이웃 묶음 쪽으로 기울여 한 살씩 나눔
            lo, hi = g[max(k - 1, 0)], g[min(k + 1, 19)]
            slope = (hi - lo) / (10 if 0 < k < 19 else 5)
            slope = np.clip(slope, -0.35 * g[k], 0.35 * g[k])
            pop[s, 5 * k:5 * k + 5] = g[k] + slope * (np.arange(5) - 2)
        pop[s, 100] = group[s, 20]
    head, *rows = _read("mortality.csv")
    anchor = [int(h[1:]) for h in head[2:]]
    logm = np.zeros((2, AGES, len(anchor)))
    for sex, age, *v in rows:
        logm[0 if sex == "m" else 1, int(age)] = np.log(np.maximum(np.array(v, float), 0.5) / 1e5)
    mort = np.stack([np.exp(np.array([[np.interp(y, anchor, logm[s, a]) for a in range(AGES)] for s in range(2)]))
                     for y in YEARS])                         # [해, 성, 나이], 사이 해는 로그 직선
    head, *rows = _read("fertility.csv")
    fert = np.zeros((len(YEARS), AGES))
    for r in rows:
        y = int(r[0])
        if START <= y <= END:
            for i, a in enumerate(range(15, 50, 5)):
                fert[y - START, a:a + 5] = float(r[1 + i]) / 5 / 1e4
    head, *rows = _read("migration.csv")
    shape, korean = np.zeros((2, AGES)), np.zeros((2, AGES))
    for age, m, f, km, kf in rows:
        a = int(age)
        shape[0, a:a + 5], shape[1, a:a + 5] = float(m) / 5, float(f) / 5
        korean[0, a:a + 5], korean[1, a:a + 5] = float(km) / 5, float(kf) / 5
    shape /= shape.sum()
    head, *rows = _read("components.csv")
    comp = {int(r[0]): [float(x) for x in r[1:]] for r in rows}
    net = np.array([comp[y][3] * 1000 for y in YEARS])
    return dict(pop=pop, mort=mort, fert=fert, shape=shape, korean=korean, net=net, comp=comp)


def ramp(y, a=2026, b=2040):
    return min(max((y - a) / (b - a), 0.0), 1.0)


def people(d, c):
    """인구를 2025→2072 굴린다. c: tfr(2040년 합계출산율, None이면 중위), migrate(순이동 배수), life(사망률 배수).
    v36: e9·e9_stay(E-9 쿼터·체류 상한)를 바꾸면 달라진 E-9를 얹고(코호트 밖), e74(E-7-4 쿼터)나 E-9가 바뀌어 정착하는 숙련 외국인이
    달라지면 그 사람과 가족을 코호트에 넣어 다시 굴린다(나이 먹고 아이 낳음)."""
    out = _roll(d, c)
    out["e9"] = E9L.path(YEARS, out["pop"], c)                # 쿼터·체류 정책으로 달라진 E-9 노동자와 정착 (2026년 제도면 0)
    if out["e9"]["settle"] is not None:
        out = {**_roll(d, c, out["e9"]["settle"], out["e9"]["wives"]), "e9": out["e9"]}
    out["pop"] = out["pop"] + out["e9"]["pop"]
    return out


def _roll(d, c, inject=None, wives=None):
    """코호트 요인법 한 벌. inject: [해, 성, 나이] 그해 들어와 머무는 사람(v36 정착 차이).
    wives: [해, 나이] 그중 결혼이민 아내(v41). 따로 나이 먹여 두고 출산율을 E9L.R.FERT_M배로 셈한다."""
    base_tfr = d["fert"][2040 - START].sum()
    pop = d["pop"].copy()
    out = dict(pop=[], births=[], deaths=[], age=[])
    mig = np.zeros(AGES)                                      # v41: 코호트 안의 결혼이민 아내 차이
    for i, y in enumerate(YEARS):
        f = d["fert"][i]
        if c["tfr"] is not None:
            f = f * (1 + (c["tfr"] / base_tfr - 1) * ramp(y))
        m = d["mort"][i] * (1 + (c["life"] - 1) * ramp(y))
        births = float(f @ pop[1])
        if wives is not None:
            births += (E9L.R.FERT_M - 1) * float(f @ mig)
        dead = pop * np.minimum(m, 1.0)                     # 중앙 사망률 × 연앙 인구
        out["pop"].append(pop.copy())
        out["births"].append(births)
        out["deaths"].append(float(dead.sum()))
        if i + 1 == len(YEARS):
            break
        live = pop - dead
        nxt = np.zeros_like(pop)
        nxt[:, 1:] = live[:, :-1]
        nxt[:, 100] += live[:, 100]
        nxt[:, 0] = births * np.array([BOYS, 1 - BOYS]) * np.exp(-0.5 * m[:, 0])
        home = d["korean"] * pop                              # 내국인 순이동 (비율)
        nxt += home + d["shape"] * (d["net"][i] - home.sum()) * c["migrate"]   # 외국인 순이동 (전체에 맞춘 나머지, migrate배)
        if inject is not None:
            nxt += inject[i + 1]
        if wives is not None:
            mig = np.r_[0.0, (mig * (1 - np.minimum(m[1], 1.0)))[:-1]] + wives[i + 1]
        pop = np.maximum(nxt, 0)
    out["pop"] = np.array(out["pop"])                         # [해, 성, 나이]
    return out


def pension_age(y, final):
    """법정 수급 나이: 2028년 64세, 2033년 65세. final이 65보다 크면 그 뒤 5년마다 1세씩."""
    a = 63 if y < 2028 else 64 if y < 2033 else 65
    if final > 65 and y >= 2033:
        a = min(int(final), 65 + (y - 2033) // 5)
    return a


def contrib_rate(y, final):
    """보험료율: 2025년 9%, 2026년부터 해마다 0.5%p씩 final(법은 13%)까지."""
    if y <= 2025:
        return 0.09
    step = 0.09 + 0.005 * (y - 2025)
    return min(step, final) if final >= 0.09 else final


def index(prod=0.0, numbers="2026"):
    """물가와 명목 임금 지수 (2025 = 1). 2030년까지 예산정책처 가정, 그 뒤 물가 2% + 실질 임금(REAL_WAGE) + prod(%p)."""
    price, wage, path = [1.0], [1.0], REAL_WAGE_V45 if numbers == "off" else REAL_WAGE
    for y in YEARS[1:]:
        p = CPI.get(y, 2.0)
        real = np.interp(y, [2031, 2072], path) + (prod if y >= 2031 else 0.0)
        price.append(price[-1] * (1 + p / 100))
        wage.append(wage[-1] * (1 + WAGE.get(y, p + real) / 100))
    return np.array(price), np.array(wage)


def paid(pop, price, wage, final):
    """받는 사람 1인당 연금이 따르는 지수 (2025 = 1, v48): 새로 받는 사람은 그해 임금 수준에서 시작하고, 이미 받는 사람은 물가만큼만 오른다."""
    age, first = np.arange(AGES), pension_age(START, final)
    level, out = np.where(age >= first, PAST ** (age - first), 0.0), []
    for i, y in enumerate(YEARS):
        if i:
            level = np.r_[0.0, level[:-1]] * price[i] / price[i - 1]         # 한 살 더 먹고 물가만큼 오른다
        a = pension_age(y, final)
        level = np.where((age >= a) & (level == 0), wage[i], level)          # 올해 받기 시작한 사람
        out.append(pop[i, a:] @ level[a:] / pop[i, a:].sum())
    return np.array(out) / out[0]


def pension(d, c, pp=None):
    """국민연금 기금을 2025→2072 굴린다. 돌려주는 값은 해마다 조원."""
    pp = pp or people(d, c)
    pop = (pp["pop"] - pp["e9"]["pop"]).sum(axis=1)           # [해, 나이] 얹은 E-9는 빼고 따로 셈 (v36)
    work = pop[:, 18:60].sum(axis=1)
    cover = SUBSCRIBERS0 * 1e4 / work[0]
    off = c.get("numbers") == "off"
    price, wage = index(c.get("prod", 0.0), c.get("numbers", "2026"))
    level = wage if off else paid(pop, price, wage, c["nps_age"])   # 1인당 급여가 따르는 지수 (v48)
    mature, tau = (MATURE_V45, TAU_V45) if off else (MATURE, TAU)
    per_sub = CONTRIB0 / 0.09 / SUBSCRIBERS0                  # 가입자 1인당 기준소득 (조원/만 명)
    old0 = pop[0, pension_age(START, 65):].sum()
    per_old = SPEND0 / old0                                   # 수급 나이 이상 1인당 급여 (2025년)
    rates = np.array([contrib_rate(y, c["nps_rate"]) for y in YEARS])
    e9_in, e9_back = E9L.pension(pp["e9"], rates, wage)       # v36: E-9 보험료 차이, 반환일시금 차이 (조원)
    fund, out = FUND0, dict(e9_in=[], e9_back=[], year=[], fund=[], contrib=[], spend=[], income=[], cost=[], basic=[], subs=[], old=[])
    for i, y in enumerate(YEARS):
        subs = cover * work[i] / 1e4
        old = pop[i, pension_age(y, c["nps_age"]):].sum()
        contrib = contrib_rate(y, c["nps_rate"]) * subs * per_sub * wage[i]
        t = y - START
        spend = per_old * old * level[i] * (1 + mature * (1 - np.exp(-t / tau))) / (1 + mature * (1 - np.exp(0)))
        if i == 0:
            contrib, spend = CONTRIB0, SPEND0
        else:
            e9 = e9_in[i] - e9_back[i]                         # 0이면 더해도 끝자리까지 같다
            gain = c["nps_return"] * (fund + 0.5 * (contrib - spend) + 0.5 * e9)
            fund = fund + contrib - spend + gain + e9
        out["year"].append(int(y))
        out["fund"].append(float(fund))
        out["contrib"].append(float(contrib))
        out["spend"].append(float(spend))
        out["income"].append(float(contrib + (c["nps_return"] * fund if i else 0)))
        out["cost"].append(float(spend / (subs * per_sub * wage[i]) * 100))   # 부과방식 비용률 (%)
        out["basic"].append(float(BASIC0 * pop[i, 65:].sum() / pop[0, 65:].sum() * price[i]))
        out["subs"].append(float(subs))
        out["old"].append(float(old / 1e4))
        out["e9_in"].append(float(e9_in[i]))
        out["e9_back"].append(float(e9_back[i]))
    f = np.array(out["fund"])
    gone = np.nonzero(f < 0)[0]
    out["empty"] = int(YEARS[gone[0]]) if len(gone) else None   # 기금 소진 해 (없으면 2072년 너머)
    out["peak"] = int(YEARS[np.argmax(f)])
    return out


def run(c=None, d=None):
    """화면용: 인구와 연금 경로를 한 번에. 금액은 조원, 인구는 만 명."""
    c = {**DEFAULT, **(c or {})}
    d = d or load()
    pp = people(d, c)
    pn = pension(d, c, pp)
    pop = pp["pop"].sum(axis=1)
    total = pop.sum(axis=1)
    return dict(year=pn["year"],
                total=[float(x / 1e4) for x in total],
                kids=[float(x / 1e4) for x in pop[:, :15].sum(axis=1)],
                work=[float(x / 1e4) for x in pop[:, 15:65].sum(axis=1)],
                old=[float(x / 1e4) for x in pop[:, 65:].sum(axis=1)],
                old_share=[float(x) for x in pop[:, 65:].sum(axis=1) / total * 100],
                births=[float(x / 1e4) for x in pp["births"]],
                fund=pn["fund"], contrib=pn["contrib"], spend=pn["spend"], cost=pn["cost"], basic=pn["basic"],
                empty=pn["empty"], peak=pn["peak"])


if __name__ == "__main__":
    import json, sys
    c = {}
    for a in sys.argv[1:]:
        k, v = a.split("=")
        c[k] = None if v == "none" else float(v)
    r = run(c)
    print(json.dumps({k: (v if not isinstance(v, list) else [round(x, 1) for x in v[::5]]) for k, v in r.items()}, ensure_ascii=False))
