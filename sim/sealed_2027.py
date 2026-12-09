"""봉인 예측: 2027년 1~2분기 (docs/sealed_2027.md를 만든다).

2026-12-09에 알 수 있던 자료와 정책만 써서 예측을 적고 git에 커밋해 둔다. 실제 자료가 나오면(2027년 8월쯤)
score_2027()로 한 번만 채점하고, 그 뒤로 이 숫자를 보고 모형을 다시 맞추지 않는다.

모형 예측을 만드는 규칙(지표마다 같은 원칙):
  기관 전망 경로(한국은행 2026-11 전망, 정부 2027 예산) + 모형이 계산한 '2027년에 이미 정해진 정책 변화'의 효과.
  정책 변화: 최저임금 10,320원 → 10,700원, 국민연금 보험료율 9.5% → 10%. 중앙은행은 추정한 테일러 준칙으로 움직인다.
  집값만 기관 전망이 없어 모형 자신의 경로를 그대로 쓴다(백테스트와 같은 방식).
같은 시드 100개로 2027년 정책 세계와 2026년 정책 세계를 6개월 돌리고 짝지은 차이의 중앙값과 80% 범위를 낸다.
이 범위는 '정책 효과가 운에 따라 얼마나 흔들리나'일 뿐, 예측이 얼마나 틀릴 수 있나(예측 구간)가 아니다.

실행: python3 sealed_2027.py   (문서와 sim/sealed/forecast.json을 다시 쓴다. 봉인 커밋 뒤에는 돌리지 않는다)
"""
import csv
import hashlib
import json
import os
import numpy as np
import lab
from base import load
from variables.answer import PRICE

HERE = os.path.dirname(os.path.abspath(__file__))
SEEDS = range(1, 101)
POLICY_2027 = dict(min_wage=1.07, pension=0.10)
SEOUL_WEIGHT = 0.3                      # 전국 집값 = 서울 30% + 그 밖 70% (D, 한국부동산원 가중치 대신 어림)

# 기관 전망과 이미 나온 숫자 (출처는 문서에 적는다)
BOK_CPI_2027 = 2.4                      # 한국은행 2026-11-26 수정 경제전망, 2027년 소비자물가
BOK_CONSUME_2027 = 2.4                  # 같은 전망, 2027년 민간소비 증가율(연)
TAX_2026_H1 = 223.0                     # 2026년 1~6월 국세수입(조원), 기획재정부 6월 국세수입 현황
TAX_2026_YEAR = 478.6                   # 2026년 국세수입 재추계(2026-09, 조원)
TAX_2027_BUDGET = 584.4                 # 2027년 예산안 국세수입(조원)
TAX_2027_NABO = 593.7                   # 국회예산정책처 2027년 국세수입 전망(조원)
TAX_GROWTH_2026_TO_OCT = 30.7           # 2026년 1~10월 국세수입 전년 대비 증가율(%)
TAX_SHARE = 0.5                         # 모형 '나라 살림' 변화 중 국세(소득세·부가세) 몫 (D, 나머지는 사회보험료)
CONSUME_2026 = {"Q2": 0.4, "Q3": -0.2}  # 실질 민간소비 전기 대비(%), 한국은행 속보


def _csv(name):
    with open(os.path.join(HERE, "sealed", name), encoding="utf-8") as f:
        return list(csv.DictReader(line for line in f if not line.startswith("#")))


def runs():
    """2026년 정책 세계와 2027년 정책 세계, 같은 시드로 6개월."""
    H = load()
    out = {}
    for name, c in (("y2026", {}), ("y2027", POLICY_2027), ("wage_only", dict(min_wage=1.07))):
        out[name] = [lab.world(H, s, {**lab.BASE, **c}, months=6)["series"] for s in SEEDS]
    return out


def band(a):
    return [round(float(np.quantile(a, p)), 3) for p in (0.1, 0.5, 0.9)]


def quarter(series, q):
    return np.mean(series[3 * q:3 * q + 3])


def model(r):
    """지표마다 [10%, 중앙값, 90%]. 실업률·물가는 분기 평균의 차이, 소비는 분기 성장률의 차이, 집값은 분기 변화율 자체."""
    a, b, w = r["y2026"], r["y2027"], r["wage_only"]
    out = {}
    for q, name in ((0, "Q1"), (1, "Q2")):
        out[f"jobless_{name}"] = band([quarter(y["jobless"], q) - quarter(x["jobless"], q) for x, y in zip(a, b)])
        out[f"cpi_{name}"] = band([quarter(y["cpi"], q) - quarter(x["cpi"], q) for x, y in zip(a, b)])
        grow = lambda s, q: (quarter(s, q) / (quarter(s, q - 1) if q else 100.0) - 1) * 100
        out[f"consume_{name}"] = band([grow(y["demand"], q) - grow(x["demand"], q) for x, y in zip(a, b)])
        nation = lambda s: [SEOUL_WEIGHT * p + (1 - SEOUL_WEIGHT) * o for p, o in zip(s["seoul"], s["rest"])]
        out[f"house_{name}"] = band([grow(nation(y), q) for y in b])
    out["tax_H1"] = band([(y["fiscal"][5] - x["fiscal"][5]) * TAX_SHARE for x, y in zip(a, w)])
    return out


def forecasts(m):
    """지표 9개 × 예측법 5개. 모형 = 기관 전망 + 모형의 정책 효과(집값은 모형 경로)."""
    jl = {r["period"]: float(r["jobless"]) for r in _csv("unemployment.csv")}
    cpi = {r["month"]: float(r["cpi_yoy"]) for r in _csv("cpi.csv")}
    hs = {r["month"]: float(r["korea"]) for r in _csv("houses.csv")}
    same = lambda q: [jl[f"{y}Q{q}"] for y in range(2017, 2027)]
    q_bok = ((1 + BOK_CONSUME_2027 / 100) ** 0.25 - 1) * 100
    last3 = np.mean([cpi["2026-09"], cpi["2026-10"], cpi["2026-11"]])
    prev3 = np.mean([cpi["2026-06"], cpi["2026-07"], cpi["2026-08"]])
    hist = [cpi[k] for k in cpi if "2017-01" <= k <= "2026-11"]
    house_avg = ((PRICE[2025][3] / PRICE[2004][3]) ** (1 / 84) - 1) * 100
    house_pace = (hs["2026-10"] / hs["2026-07"] - 1) * 100
    tax_inst = TAX_2027_BUDGET * TAX_2026_H1 / TAX_2026_YEAR
    rows = {}
    for i, q in ((0, "Q1"), (1, "Q2")):
        n = i + 1
        rows[f"jobless_{q}"] = dict(
            name=f"실업률 2027년 {n}분기 (원계열 분기 평균, %)",
            model=jl[f"2026Q{n}"] + m[f"jobless_{q}"][1], band=[jl[f"2026Q{n}"] + x for x in m[f"jobless_{q}"][::2]],
            same=jl[f"2026Q{n}"], average=float(np.mean(same(n))),
            pace=jl[f"2026Q{n}"] + (jl["2026Q3"] - jl["2025Q3"]), institution=None)
        rows[f"cpi_{q}"] = dict(
            name=f"소비자물가 2027년 {n}분기 (전년동월비 분기 평균, %)",
            model=BOK_CPI_2027 + m[f"cpi_{q}"][1], band=[BOK_CPI_2027 + x for x in m[f"cpi_{q}"][::2]],
            same=cpi["2026-11"], average=float(np.mean(hist)), pace=last3 + (last3 - prev3) * n, institution=BOK_CPI_2027)
        rows[f"consume_{q}"] = dict(
            name=f"실질 민간소비 2027년 {n}분기 (전기 대비 %, 한국은행 속보)",
            model=q_bok + m[f"consume_{q}"][1], band=[q_bok + x for x in m[f"consume_{q}"][::2]],
            same=CONSUME_2026["Q3"], average=None, pace=CONSUME_2026["Q3"], institution=q_bok)
        rows[f"house_{q}"] = dict(
            name=f"전국 주택종합 매매가격 2027년 {n}분기 (분기 평균의 전분기 대비 %, 한국부동산원)",
            model=m[f"house_{q}"][1], band=m[f"house_{q}"][::2], same=0.0, average=house_avg, pace=house_pace, institution=None)
    rows["tax_H1"] = dict(
        name="국세수입 2027년 1~6월 누계 (조원)",
        model=tax_inst + m["tax_H1"][1], band=[tax_inst + x for x in m["tax_H1"][::2]],
        same=TAX_2026_H1, average=None, pace=TAX_2026_H1 * (1 + TAX_GROWTH_2026_TO_OCT / 100), institution=tax_inst,
        nabo=TAX_2027_NABO * TAX_2026_H1 / TAX_2026_YEAR)
    return rows


SCALE = dict(jobless=0.3, cpi=0.5, consume=0.5, house=0.5, tax=10.0)   # 오차를 견줄 때 쓰는 눈금(대략 한 분기 보통 움직임)


def score_2027(actual):
    """actual: {지표 키: 실제 값}. 2027년 8월에 한 번만 돌린다. 예측법마다 눈금으로 나눈 평균 오차와, 모형이 변화 없음을 이긴 지표 수를 낸다."""
    f = json.load(open(os.path.join(HERE, "sealed", "forecast.json"), encoding="utf-8"))["rows"]
    out = {}
    for way in ("model", "same", "average", "pace", "institution"):
        errs = [abs(f[k][way] - actual[k]) / SCALE[k.split("_")[0]] for k in f if f[k].get(way) is not None and k in actual]
        out[way] = dict(n=len(errs), mean=float(np.mean(errs)) if errs else None)
    out["model_wins_vs_same"] = sum(abs(f[k]["model"] - actual[k]) < abs(f[k]["same"] - actual[k]) for k in actual)
    return out


def write(rows, m):
    payload = dict(made="2026-12-09", version="v9", policy_2027=POLICY_2027, seeds=len(SEEDS), rows=rows, model_effects=m)
    text = json.dumps(payload, ensure_ascii=False, indent=1, default=float)
    path = os.path.join(HERE, "sealed", "forecast.json")
    open(path, "w", encoding="utf-8").write(text)
    return hashlib.sha256(text.encode()).hexdigest()


if __name__ == "__main__":
    m = model(runs())
    rows = forecasts(m)
    digest = write(rows, m)
    f = lambda x: "—" if x is None else f"{x:.2f}"
    for k, r in rows.items():
        print(f"{r['name']}: 모형 {f(r['model'])} [{f(r['band'][0])}~{f(r['band'][1])}] | 변화 없음 {f(r['same'])} | 과거 평균 {f(r['average'])} | 지난 속도 {f(r['pace'])} | 기관 {f(r['institution'])}")
    print("sha256", digest)
