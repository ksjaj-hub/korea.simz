"""봉인 예측 v33: 2027년 1~2분기 (docs/sealed_2027_v33.md와 sim/sealed/forecast_v33.json을 만든다).

v9 봉인(sealed_2027.py, 2026-12-09)은 그대로 두고, v31까지 모든 변수가 들어간 엔진으로 같은 시험지를 한 번 더 봉인한다.
두 봉인은 2027년 8월쯤 같은 실제 자료로 함께 채점한다. 정답 자료·상대 예측법·채점 눈금은 v9과 같다(sealed_2027.py에서 가져온다).

v9과 달라진 것
1. 2027년 정책: 최저임금 10,700원, 국민연금 10%에 더해 종부세 2026-12-02 개정법, 기초연금 물가 연동(+2.7%)을 넣는다.
2. 국세 효과: v9은 '나라 살림' 변화의 절반(D)을 국세로 봤다. v33은 달마다 국세만 따로 센다(소득세 + 소비로 달라진 부가세 + 법인세·증권거래세·
   유류세·배당소득세·거래세·보유세 변화). 국민연금 보험료처럼 국세가 아닌 돈은 빠진다.
3. 불확실성 범위: v9의 범위는 '정책 효과가 시드에 따라 흔들리는 폭'뿐이었다. v33은 예측이 틀릴 수 있는 폭(80% 예측 범위)을 따로 낸다:
   σ = √(과거 같은 거리에서 그 지표가 예상 밖으로 움직인 폭² + 시드 폭²), 범위 = 점 예측 ± 1.2816σ (정규분포 가정, D).
4. 봉인 기록: 예측 시점, 엔진 지문(시뮬 파일 전체의 sha256), 입력 자료 파일마다 sha256, 예측 파일 sha256을 남긴다.

실행: python3 sealed_2027_v33.py          (예측을 만들고 json·문서를 쓴다. 봉인 커밋이 main에 합쳐진 뒤에는 돌리지 않는다)
      python3 sealed_2027_v33.py check    (봉인된 json의 sha256이 문서와 같은지, 지금 엔진이 봉인 때와 같은지 확인만 한다)
"""
import glob
import hashlib
import json
import os
import subprocess
import sys
import numpy as np
import lab
import industry
from base import load
from variables.answer import PRICE
import sealed_2027 as v9

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MADE = "2026-12-13"
VERSION = "v33"
SEEDS = range(1, 101)
MONTHS = 6                                   # 엔진의 1번째 달 = 2027년 1월 (corp.py: 15번째 달이 다음 해 3월)
BASIC_2027 = round(34.97 * 1.027, 2)         # 기초연금은 전년 물가만큼 오른다(4월). 2026년 물가 2.7%는 한국은행 전망(B). 모형은 1월부터 준다(작은 과대)
POLICY_2027 = dict(min_wage=1.07, pension=0.10, jongbu="2027", basic=BASIC_2027)
Z80 = 1.2816                                 # 정규분포 10~90% 범위의 반폭 / σ
CI_STEP = 2 * Z80                            # 시드 10~90% 폭을 σ로 바꿀 때 나누는 값
JOINT_NAME = dict(jobless="실업률", cpi="소비자물가", consume="실질 민간소비", house="전국 집값", tax="국세 1~6월")

# 국세 세는 법 (달마다 모형 금액, government.py가 더하는 것과 같은 자리)
EXTRA = ("corp_extra", "stx_extra", "fuel_extra", "div_extra", "deal_extra", "hold_extra", "vat_extra", "co2_extra")

# 국세 예산 오차 (본예산 대비 결산, 조원): 머니투데이 2026-05-17 A. 본예산 국세 총액은 기획재정부 예산 자료(B, 기억 값)
TAX_MISS = {2021: (61.4, 282.8), 2022: (52.5, 343.4), 2023: (-56.4, 400.5), 2024: (-30.8, 367.3), 2025: (-8.5, 382.4)}
COVID = ("2020", "2021")                     # 소비 흔들림에서 뺀 해 (코로나, 본문에 적음)


def national_tax(w):
    """이번 달 국세 (모형 금액 → 조원): 소득세(지방소득세 뺌) + 부가세(가계 소비의 과세 몫) + 세목별 변화."""
    # 집마다 1년 소득세(지방소득세 포함) = (세금+보험료 비율 × 시장소득) − 보험료. w.tax_year는 쓰지 않는다:
    # estate.year()가 같은 이름에 보유세를 덮어써서(종부세 법을 바꾸거나 12번째 달이 지나면) 소득세가 아니게 된다.
    income_tax = w.tax_rate * w.pay - w.insure_year
    share = np.divide(income_tax / 1.1, w.pay, out=np.zeros(w.n), where=w.pay > 0)
    income = float((w.earn * share).sum())
    vat = w.demand * w.p * w.total * industry.TAXABLE * 0.10 / 1.10
    extra = sum(float(getattr(w, k, 0.0)) for k in EXTRA)
    return (income + vat + extra) * w.scale * 1e-4


def runs():
    """2026년 정책 세계와 2027년 정책 세계를 같은 시드로 6개월. 달마다 국세도 센다."""
    H = load()
    step = lab.step
    out = {}
    try:
        for name, c in (("y2026", {}), ("y2027", POLICY_2027)):
            out[name] = []
            for s in SEEDS:
                book = []

                def counted(w, book=book):
                    step(w)
                    book.append(national_tax(w))
                lab.step = counted
                r = lab.world(H, s, {**lab.BASE, **c}, months=MONTHS)["series"]
                r["ntax"] = book
                out[name].append(r)
    finally:
        lab.step = step
    return out


def band(a):
    return [round(float(np.quantile(a, p)), 3) for p in (0.1, 0.5, 0.9)]


def quarter(series, q):
    return np.mean(series[3 * q:3 * q + 3])


def model(r):
    """지표마다 시드 [10%, 중앙값, 90%]. 실업률·물가는 분기 평균의 차이, 소비는 분기 성장률의 차이, 집값은 분기 변화율 자체, 국세는 6달 합의 차이."""
    a, b = r["y2026"], r["y2027"]
    grow = lambda s, q: (quarter(s, q) / (quarter(s, q - 1) if q else 100.0) - 1) * 100
    nation = lambda s: [v9.SEOUL_WEIGHT * p + (1 - v9.SEOUL_WEIGHT) * o for p, o in zip(s["seoul"], s["rest"])]
    out = {}
    for q, name in ((0, "Q1"), (1, "Q2")):
        out[f"jobless_{name}"] = band([quarter(y["jobless"], q) - quarter(x["jobless"], q) for x, y in zip(a, b)])
        out[f"cpi_{name}"] = band([quarter(y["cpi"], q) - quarter(x["cpi"], q) for x, y in zip(a, b)])
        out[f"consume_{name}"] = band([grow(y["demand"], q) - grow(x["demand"], q) for x, y in zip(a, b)])
        out[f"house_{name}"] = band([grow(nation(y), q) for y in b])
    out["tax_H1"] = band([sum(y["ntax"]) - sum(x["ntax"]) for x, y in zip(a, b)])
    out["fiscal_H1_all"] = band([y["fiscal"][-1] - x["fiscal"][-1] for x, y in zip(a, b)])   # 참고: 연금 보험료까지 든 나라 살림
    out["house_base_Q1"] = band([grow(nation(x), 0) for x in a])                               # 참고: 2026년 정책 세계의 집값
    out["house_base_Q2"] = band([grow(nation(x), 1) for x in a])
    return out


def surprise():
    """지표마다 '과거에 같은 거리에서 예상 밖으로 움직인 폭' σ (지표 단위). 어떻게 셌는지 글도 같이 낸다."""
    jl = {r["period"]: float(r["jobless"]) for r in v9._csv("unemployment.csv")}
    cpi = {r["month"]: float(r["cpi_yoy"]) for r in v9._csv("cpi.csv")}
    con = {r["quarter"]: float(r["consume_qoq"]) for r in v9._csv("consume.csv")}
    jd = [jl[f"{y}Q{q}"] - jl[f"{y - 1}Q{q}"] for y in range(2018, 2027) for q in (1, 2)]
    out = dict(jobless=(float(np.std(jd, ddof=1)), f"지난해 같은 분기에서 바뀐 폭의 표준편차, 2018~2026년 1·2분기 {len(jd)}개"))
    for n, months in ((1, ("01", "02", "03")), (2, ("04", "05", "06"))):
        d = [np.mean([cpi[f"{y}-{m}"] for m in months]) - cpi[f"{y - 1}-11"] for y in range(2018, 2027)]
        out[f"cpi{n}"] = (float(np.std(d, ddof=1)), f"전년 11월 값에서 {n}분기 평균까지 바뀐 폭의 표준편차, 2018~2026년 {len(d)}개")
    c = [v for k, v in con.items() if not k.startswith(COVID)]
    out["consume"] = (float(np.std(c, ddof=1)), f"전기 대비 증감률의 표준편차, 2010Q1~2026Q3 중 2020·2021년(코로나) 뺀 {len(c)}개")
    h = [(PRICE[y][q] / (PRICE[y][q - 1] if q else PRICE[y - 1][3]) - 1) * 100 for y in range(2004, 2026) for q in range(4)]
    out["house"] = (float(np.std(h, ddof=1)), f"전국 집값(BIS) 분기 변화율의 표준편차, 2004~2025년 {len(h)}개")
    miss = [m / b for m, b in TAX_MISS.values()]
    out["tax"] = (float(np.sqrt(np.mean(np.square(miss)))), f"국세 본예산 대비 결산 오차율의 제곱평균제곱근, 2021~2025년 {len(miss)}개 (비율)")
    return out


def forecasts(m, s):
    """v9과 같은 예측법 표에 80% 예측 범위를 더한다. 모형 = 기관 전망(또는 지난해 같은 분기) + 정책 효과, 집값은 모형 경로."""
    rows = v9.forecasts(m)
    for k, r in rows.items():
        kind, q = k.split("_")
        seed_sd = (m[k][2] - m[k][0]) / CI_STEP
        hist = s["cpi" + q[1]] if kind == "cpi" else s[kind]
        h = hist[0] * r["model"] if kind == "tax" else hist[0]
        sd = float(np.sqrt(h ** 2 + seed_sd ** 2))
        r["seed_band"] = r.pop("band")
        r["range80"] = [r["model"] - Z80 * sd, r["model"] + Z80 * sd]
        r["sigma"] = sd
    return rows


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def engine_print():
    """엔진 지문: sim 아래 .py·.csv 파일(봉인 폴더 sealed/와 봉인 스크립트 sealed_2027*.py 빼고)을 이름순으로 이어 붙인 sha256."""
    files = sorted(p for p in glob.glob(os.path.join(HERE, "**", "*"), recursive=True)
                   if os.path.isfile(p) and p.endswith((".py", ".csv")) and "__pycache__" not in p
                   and os.path.join(HERE, "sealed") + os.sep not in p and not os.path.basename(p).startswith("sealed_2027"))
    h = hashlib.sha256()
    for p in files:
        h.update(os.path.relpath(p, HERE).encode() + b"\0" + open(p, "rb").read())
    return h.hexdigest(), len(files)


def commit():
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=HERE, capture_output=True, text=True).stdout.strip() or None
    except OSError:
        return None


def score_2027(actual):
    """actual: {지표 키: 실제 값}. 2027년 8월에 v9과 함께 한 번만 돌린다.
    v9과 같은 평균 오차·변화 없음을 이긴 수에 더해, 80% 예측 범위 안에 든 지표 수와 v9 모형보다 가까운 지표 수를 낸다."""
    f = json.load(open(os.path.join(HERE, "sealed", "forecast_v33.json"), encoding="utf-8"))["rows"]
    old = json.load(open(os.path.join(HERE, "sealed", "forecast.json"), encoding="utf-8"))["rows"]
    out = {}
    for way in ("model", "same", "average", "pace", "institution"):
        errs = [abs(f[k][way] - actual[k]) / v9.SCALE[k.split("_")[0]] for k in f if f[k].get(way) is not None and k in actual]
        out[way] = dict(n=len(errs), mean=float(np.mean(errs)) if errs else None)
    errs9 = [abs(old[k]["model"] - actual[k]) / v9.SCALE[k.split("_")[0]] for k in old if k in actual]
    out["v9_model"] = dict(n=len(errs9), mean=float(np.mean(errs9)) if errs9 else None)
    out["model_wins_vs_same"] = sum(abs(f[k]["model"] - actual[k]) < abs(f[k]["same"] - actual[k]) for k in actual)
    out["inside_range80"] = sum(f[k]["range80"][0] <= actual[k] <= f[k]["range80"][1] for k in actual)
    out["closer_than_v9"] = sum(abs(f[k]["model"] - actual[k]) < abs(old[k]["model"] - actual[k]) for k in actual)
    out["n"] = len(actual)
    return out


def write(rows, m, s):
    digest_engine, n_files = engine_print()
    inputs = {os.path.relpath(p, ROOT): sha(p) for p in sorted(glob.glob(os.path.join(HERE, "sealed", "*.csv")))}
    payload = dict(made=MADE, version=VERSION, engine_commit=commit(), engine_sha256=digest_engine, engine_files=n_files,
                   policy_2027=POLICY_2027, seeds=len(SEEDS), months=MONTHS, inputs=inputs,
                   surprise={k: dict(sigma=v[0], how=v[1]) for k, v in s.items()}, rows=rows, model_effects=m)
    text = json.dumps(payload, ensure_ascii=False, indent=1, default=float)
    path = os.path.join(HERE, "sealed", "forecast_v33.json")
    open(path, "w", encoding="utf-8").write(text)
    return hashlib.sha256(text.encode()).hexdigest(), payload


def table(rows, m):
    f = lambda x: "—" if x is None else f"{x:.2f}"
    old = json.load(open(os.path.join(HERE, "sealed", "forecast.json"), encoding="utf-8"))["rows"]
    lines = ["| 지표 | 모형 v33 | 80% 예측 범위 | v9 봉인 | 변화 없음 | 과거 평균 | 지난 분기 속도 | 기관 전망 |", "|---|---|---|---|---|---|---|---|"]
    for k, r in rows.items():
        inst = f(r["institution"]) + (f" (예산정책처 {r['nabo']:.1f})" if "nabo" in r else "")
        lines.append(f"| {r['name']} | **{f(r['model'])}** | {f(r['range80'][0])} ~ {f(r['range80'][1])} | {f(old[k]['model'])} | {f(r['same'])} | {f(r['average'])} | {f(r['pace'])} | {inst} |")
    eff = ["| 지표 | v33 정책 효과 또는 모형 경로 [시드 10~90%] |", "|---|---|"]
    unit = dict(jobless="실업률 (%p)", cpi="물가 (%p)", consume="민간소비 성장률 (%p)", house="전국 집값 분기 변화 (%, 모형 경로 자체)", tax="국세 1~6월 (조원)")
    for k in rows:
        a, b, c = m[k]
        eff.append(f"| {unit[k.split('_')[0]]} {k.split('_')[1]} | {b:+.3f} [{a:+.3f} ~ {c:+.3f}] |")
    return "\n".join(lines), "\n".join(eff)


DOC = """# 봉인 예측 v33: 2027년 1~2분기

**박제한 날:** {made} (모형 {version}, v31까지 모든 변수). 이 문서와 `sim/sealed/forecast_v33.json`(sha256 `{digest}`)이 **main에 합쳐진 커밋이 봉인**이다.
합치기 전에 main의 엔진이 바뀌었으면 main을 받아 `python3 sim/sealed_2027_v33.py`를 한 번 다시 돌려 숫자와 해시를 새로 쓰고 합친다(봉인은 합치는 시점 main 기준).
합친 뒤에는 실제 자료가 나와도 고치지 않는다. `python3 sim/sealed_2027_v33.py check`로 봉인 파일이 그대로인지 확인한다.
**채점하는 날:** 2027년 8월쯤 한 번만, v9 봉인(`docs/sealed_2027.md`)과 같은 날 같은 실제 자료로. `sealed_2027_v33.score_2027(actual)`.

**v9 봉인은 그대로 둔다.** 두 봉인 모두 채점해서 엔진을 키운 것(v9 → v33)이 예측을 낫게 했는지도 본다.

## 봉인 기록
| 항목 | 값 |
|---|---|
| 예측 만든 날 | {made} |
| 엔진 커밋 (만들 때 HEAD, main을 합친 상태) | `{commit}` |
| 엔진 지문 (sim 아래 .py·.csv {files}개의 sha256, 봉인 파일 빼고) | `{engine}` |
| 시드·기간 | 시드 {seeds}개, 엔진 1~{months}번째 달 = 2027년 1~6월 |
| 예측 파일 sha256 | `{digest}` |
{inputs}

## 1. 무엇을 맞히나
v9과 같다(`docs/sealed_2027.md` 1절): 실업률(원계열 분기 평균), 소비자물가(전년동월비 분기 평균), 실질 민간소비(한국은행 속보 전기 대비), 전국 주택종합 매매가격(한국부동산원 분기 평균의 전분기 대비), 국세수입 1~6월 누계.

## 2. 예측
{table}

- **모형 v33** = 기관 전망 경로(실업률은 지난해 같은 분기) + v31 엔진이 계산한 2027년 정책 변화의 효과. 전국 집값만 모형 자신의 경로(서울 30% + 그 밖 70%).
- **80% 예측 범위**: 실제 값이 이 안에 들 확률이 80%가 되게 잡은 폭. σ = √(과거 흔들림² + 시드 흔들림²), 범위 = 모형 ± 1.28σ. 과거 흔들림은 아래 3절. 정규분포라고 가정했다(D).
- **v9 봉인**: 2026-12-09 v9 엔진이 낸 모형 값(바꾸지 않음).
- 변화 없음·과거 평균·지난 분기 속도·기관 전망은 v9과 같은 값이다(같은 자료, 같은 계산).

## 3. 불확실성은 어떻게 잡았나
| 지표 | 과거 흔들림 σ | 어떻게 셌나 |
|---|---|---|
{surprise}

이 폭은 '과거에 이만큼 예상 밖으로 움직였다'는 뜻이다. 물가는 2022년 급등이 들어 있어 넓고, 소비는 코로나 2년을 뺐다(그런 충격이 오면 범위 밖이다). 국세는 5년밖에 안 되고 1년 전체 오차라 반년 오차로는 조금 넓을 수 있다.

## 4. 모형이 더한 것 (2026년 정책 세계와 2027년 정책 세계, 같은 시드끼리 짝지은 차이)
{effects}

2027년 정책으로 넣은 것: 최저임금 10,320원 → 10,700원(1월), 국민연금 보험료율 9.5% → 10%(1월), 종부세 2026-12-02 국회 통과 개정법, 기초연금 34.97만 → {basic}만(전년 물가 2.7%, 한국은행 전망 B. 실제는 4월부터인데 모형은 1월부터).
그대로 둔 것(2026년 제도 = 기준 세계): 기준금리 3.25%에서 중앙은행이 테일러 준칙으로 움직임, 유류세 인하(휘발유 15%·경유 25%)가 1월 31일 뒤에도 이어진다고 봄(D, 연장 여부 미정), E-9 쿼터 8만(2027년 쿼터 아직 미발표), 배출권 발전 유상할당 20%(2027년 계획, 이미 기준에 있음), 양도세 중과·배당 분리과세 2026년 법.
넣지 못한 것: 아동수당 10세 미만 확대(나이 손잡이가 없음, 1년 지출 약 +1조라 소비 효과는 0.01%p보다 작다), 고용보험료 인상(2027 확정 예산 +1.6조, 보험료 손잡이 없음).
국세 효과는 v9처럼 '나라 살림의 절반'(D)이 아니라 달마다 국세만 셌다: 소득세(지방소득세 뺌) + 가계 소비의 과세 몫에 붙는 부가세 + 법인세·증권거래세·유류세·배당소득세·거래세·보유세 변화. 연금 보험료 인상은 국세가 아니라 빠지고, 보험료가 소득공제되어 소득세가 조금 준다. 국세 효과는 v9 +0.16조, v33 {tax}조.
참고: 연금 보험료까지 든 나라 살림 6달 변화는 {fiscal}조.

**솔직한 한계**
- 정책 효과가 작아서 실업률·물가·소비·국세의 모형 예측은 기관 전망(또는 지난해 같은 분기)과 거의 같다. v9과 마찬가지로 이 네 지표는 사실상 "기관 전망 + 작은 정책 효과"를 시험한다.
- **집값도 이제 모형의 판단이 거의 없다.** v11에서 기준 세계 집값이 저절로 흔들리지 않게 고쳐서, 2026년 정책 세계의 집값은 1·2분기 {base1}% · {base2}%로 거의 0이다. 그래서 모형 집값 예측({h1}%, {h2}%)은 '변화 없음'(0)과 사실상 같다. v9의 −0.23%·−0.28%는 그때(v10·v11 수리 전) 기준 세계가 스스로 움직이던 몫이 컸다.
- 2026년 국세 급증(반도체 법인세)은 예산에 들어 있고, 모형의 법인세는 첫해(2027년 1~12번째 달)에는 이미 끝난 2026년 이익에 매겨져 정책과 무관하다.
- 2027 확정 예산(2026-12-02 국회 통과)의 국세 확정치는 못 찾았다. 총수입은 정부안보다 +1.0조(고용보험료 +1.6조를 빼면 −0.6조)라 정부안 국세 584.4조를 그대로 썼다. 차이는 채점 눈금 10조보다 훨씬 작다.

## 5. 채점 규칙 (지금 정해 둔다)
- v9 규칙 그대로: 지표마다 |예측 − 실제|를 눈금(실업률 0.3%p, 물가 0.5%p, 소비 0.5%p, 집값 0.5%, 국세 10조)으로 나눠 평균. **합격:** 모형 평균 오차가 '변화 없음'과 '지난 분기 속도'보다 작고, 9개 중 5개 이상에서 '변화 없음'보다 가깝다.
- **범위 시험:** 9개 중 80% 예측 범위 안에 든 지표 수. 7개 안팎이면 범위가 정직하고, 5개 이하면 범위가 너무 좁았다, 9개 모두면 너무 넓었을 수 있다.
- **v9과 비교:** v33 모형이 v9 모형보다 가까운 지표 수와 평균 오차. 엔진을 키운 것이 예측에 도움이 됐는지 본다.
- 결과가 나쁘면 그대로 적는다. 그 뒤 모형을 고쳐도 이 시험의 점수는 바뀌지 않는다.

## 6. 출처 (v9 문서 5절에 더해)
- 실질 민간소비 2010Q1~2026Q3: 한국은행 ECOS 200Y102 항목 10122(최신 개정치) → `sim/sealed/consume.csv`
- 국세 본예산 대비 오차 2021~2025년(+61.4, +52.5, −56.4, −30.8, −8.5조): https://www.mt.co.kr/economy/2026/05/17/2026051517201285487 . 본예산 국세 총액(282.8, 343.4, 400.5, 367.3, 382.4조)은 기획재정부 예산 자료 기억 값(B)
- 2027 예산 국회 통과(총지출 825조, 총수입 881.7조, 고용보험료 인상분 1.6조): https://www.koreancenter.or.kr/news/articleView.html?idxno=1448594 , https://www.segye.com/newsView/20261202521497
- 아동수당 2026년 9세 미만에서 해마다 1세씩 13세까지: https://www.newsis.com/view/NISX20260423_0003602912
- E-9 2026년 쿼터 8만, 2027년 쿼터 논의 중: https://www.koreatimes.co.kr/southkorea/20261204/small-businesses-urge-govt-to-maintain-foreign-worker-quota-despite-steep-cuts
"""


def doc(digest, payload, m, main_table, eff_table):
    sur = "\n".join(f"| {JOINT_NAME.get(k.rstrip('12'), k)}{' ' + k[-1] + '분기' if k.startswith('cpi') else ''} | {v['sigma']:.3f}{'(비율)' if k == 'tax' else ''} | {v['how']} |"
                    for k, v in payload["surprise"].items())
    inputs = "\n".join(f"| 입력 `{p}` sha256 | `{h}` |" for p, h in payload["inputs"].items())
    text = DOC.format(made=MADE, version=VERSION, digest=digest, commit=payload["engine_commit"], files=payload["engine_files"],
                      engine=payload["engine_sha256"], seeds=len(SEEDS), months=MONTHS, inputs=inputs, table=main_table,
                      surprise=sur, effects=eff_table, basic=BASIC_2027, fiscal=f"{m['fiscal_H1_all'][1]:+.2f}",
                      base1=f"{m['house_base_Q1'][1]:+.2f}", base2=f"{m['house_base_Q2'][1]:+.2f}",
                      h1=f"{m['house_Q1'][1]:+.2f}", h2=f"{m['house_Q2'][1]:+.2f}", tax=f"{m['tax_H1'][1]:+.2f}")
    open(os.path.join(ROOT, "docs", "sealed_2027_v33.md"), "w", encoding="utf-8").write(text)


def check():
    doc = open(os.path.join(ROOT, "docs", "sealed_2027_v33.md"), encoding="utf-8").read()
    path = os.path.join(HERE, "sealed", "forecast_v33.json")
    text = open(path, encoding="utf-8").read()
    digest = hashlib.sha256(text.encode()).hexdigest()
    sealed = json.loads(text)
    now, _ = engine_print()
    print("예측 파일 sha256", digest, "문서와 같음" if digest in doc else "문서와 다름! 봉인이 깨졌다")
    print("입력 자료", "모두 같음" if all(sha(os.path.join(ROOT, p)) == h for p, h in sealed["inputs"].items()) else "바뀐 파일 있음")
    print("엔진", "봉인 때와 같음" if now == sealed["engine_sha256"] else "봉인 뒤에 바뀜 (정상: 봉인 숫자는 그대로 두고 채점한다)")


if __name__ == "__main__":
    if sys.argv[1:] == ["check"]:
        check()
        sys.exit()
    m = model(runs())
    s = surprise()
    rows = forecasts(m, s)
    digest, payload = write(rows, m, s)
    main_table, eff_table = table(rows, m)
    doc(digest, payload, m, main_table, eff_table)
    print(main_table)
    print(eff_table)
    print("참고 나라 살림(연금 포함) 6달", m["fiscal_H1_all"], "| 2026년 정책 세계 집값", m["house_base_Q1"], m["house_base_Q2"])
    for k, v in s.items():
        print("σ", k, round(v[0], 4), v[1])
    print("engine", payload["engine_sha256"], payload["engine_files"], payload["engine_commit"])
    for p, h in payload["inputs"].items():
        print("input", p, h)
    print("sha256", digest)
