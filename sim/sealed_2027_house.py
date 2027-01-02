"""봉인 예측: 2027년 한 해 전국 집값 (백테스트 방식, docs/sealed_2027_house.md와 sim/sealed/house_2027.json을 만든다).

분기 봉인(sealed_2027_v33.py)에서는 모형 집값 경로가 거의 0이라 모형 혼자의 판단이 없었다. 여기서는 백테스트(backtest.py)가
2004~2025년 해마다 쓰던 바로 그 방법으로 2027년을 맞힌다: 2026년 11월 실제 한국에서 출발해 12개월, 공부 구간이 고른 변수
(v32: 금리·대출규제·가격수준·분위기·공급예정), 처음 보는 나라 30개(시드 101~130)의 평균. 백테스트 결과는 공부 2.08, 시험 2.87 (README).

2026년 자료가 엔진에 없어서 이 스크립트 안에서만 채운다(엔진 파일은 바꾸지 않는다):
- 전국 집값 2026년 1~4분기: BIS 2025년 4분기 값에 KB 전국 지수의 분기 평균 변화를 곱해 잇는다. 4분기는 10·11월 평균(12월 미발표) D.
- 명목 GDP 2026·2027년: 정부 계획에서 거꾸로 구한 성장률(2025년 2,662조 → 2027년 1,509.5조 / 48.0% = 3,145조, 해마다 같은 비율) B.
- 가구 수 2026·2027년: 2024→2025년 증가(+20.1만)가 이어진다고 봄 D. 주택 수도 2025년 증가(+31만) D. (엔진은 2025년 뒤를 평평하게 둔다)
불확실성: 같은 방법의 시험 구간(2016~2025년) 오차의 제곱평균제곱근 σ와 시드 흔들림을 합쳐 80% 범위 = 점 예측 ± 1.28σ (정규 가정, D).

실행: python3 sealed_2027_house.py        (json·문서를 쓴다. main에 합쳐진 뒤에는 돌리지 않는다)
      python3 sealed_2027_house.py check  (봉인 파일 해시가 문서와 같은지 확인)
"""
import csv
import hashlib
import json
import os
import sys
import numpy as np
import backtest
from variables import answer, income, lending, people, pipeline
import sealed_2027_v33 as v33

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MADE = "2026-12-13"
NAMES = ("금리", "대출규제", "가격수준", "분위기", "공급예정")   # 백테스트 공부 구간이 고른 변수 (v32, README)
SEEDS = backtest.FRESH                                 # 처음 보는 나라 30개
EXAM = range(2016, 2026)
GROW_PLAN = (1509.5 / 0.480 / (1304.5 / 0.490)) ** 0.5   # 명목 GDP 해마다 배수: 2027 확정 예산 채무·비율 / 2025 결산 B
HOUSE_UP, HOME_UP = 22495 - 22294, 23251 - 22941          # 가구·주택 해마다 증가 (천, 2024→2025) D
SEDAE_AUG = (24266454, 24505258)                          # 주민등록 세대 2025년 8월, 2026년 8월 (행정안전부 자료 정리 글) B
PATH = os.path.join(HERE, "sealed", "house_2027.json")
DOC_PATH = os.path.join(ROOT, "docs", "sealed_2027_house.md")


def kb():
    with open(os.path.join(HERE, "sealed", "kb_house.csv"), encoding="utf-8") as f:
        return {r["month"]: float(r["kb_korea"]) for r in csv.DictReader(line for line in f if not line.startswith("#"))}


def fill_2026():
    """엔진의 변수 자료에 2026·2027년 값을 넣는다(이 실행 안에서만). 넣은 값을 돌려준다."""
    income.SOURCE = "GDP"                                # 봉인할 때 엔진은 명목 GDP를 소득 대신 썼다. 그 숫자가 다시 나오게 그대로 둔다 (v58)
    lending.ANCHOR = False                               # 봉인할 때 엔진은 대출 규제를 늘 2026년 규제와 견줬다 (v62)
    pipeline.SIDE = 0                                    # 봉인할 때 공급예정은 전국 값 하나였다 (v62)
    k = kb()
    q = lambda y, ms: np.mean([k[f"{y}-{m:02d}"] for m in ms if f"{y}-{m:02d}" in k])
    base = q(2025, (10, 11, 12))
    p26 = tuple(answer.PRICE[2025][3] * q(2026, ms) / base for ms in ((1, 2, 3), (4, 5, 6), (7, 8, 9), (10, 11, 12)))
    answer.PRICE[2026] = p26
    income.GDP[2026] = income.GDP[2025] * GROW_PLAN
    income.GDP[2027] = income.GDP[2025] * GROW_PLAN ** 2
    pipeline.SEDAE[2026] = pipeline.SEDAE[2025] + SEDAE_AUG[1] - SEDAE_AUG[0]   # 2026년 말 세대 = 2025년 말 + 8월끼리 1년 증가 (B/D)
    if people.YEAR[-1] == 2025:
        for y in (2026, 2027):
            people.YEAR.append(y)
            people.HOUSEHOLD.append(people.HOUSEHOLD[-1] + HOUSE_UP)
            people.HOME.append(people.HOME[-1] + HOME_UP)
    return dict(price_2026=[round(x, 4) for x in p26], gdp_2026=income.GDP[2026], gdp_2027=income.GDP[2027],
                households_2026_2027=people.HOUSEHOLD[-2:], homes_2026_2027=people.HOME[-2:], sedae_2026=pipeline.SEDAE[2026],
                pipeline_gap_2027=float(pipeline.gap(2027)))


def per_seed(year):
    """시드마다 전국 집값 1년 변화율 (%). backtest.guess와 같은 계산을 시드별로."""
    return [backtest.guess(year, NAMES, [s])[0] for s in SEEDS]


def forecast():
    filled = fill_2026()
    seeds = per_seed(2027)
    exam = {y: float(np.mean(per_seed(y))) for y in EXAM}
    real = {y: answer.grew(y) for y in EXAM}
    err = [exam[y] - real[y] for y in EXAM]
    point = float(np.mean(seeds))
    seed_sd = float(np.std(seeds, ddof=1)) / np.sqrt(len(seeds))      # 30개 평균의 흔들림
    hist = float(np.sqrt(np.mean(np.square(err))))
    sd = float(np.sqrt(hist ** 2 + seed_sd ** 2))
    grew26 = answer.grew(2026)
    avg = float(np.mean([answer.grew(y) for y in range(2004, 2026)]))
    rows = dict(model=point, range80=[point - v33.Z80 * sd, point + v33.Z80 * sd], sigma=sd,
                same=0.0, average=avg, pace=4 * answer.pace(2027), last_year=grew26,
                seed_band=[float(np.quantile(seeds, p)) for p in (0.1, 0.5, 0.9)])
    parts = {",".join(n) or "없음": float(backtest.guess(2027, n, range(101, 111))[0])
             for n in [()] + [(x,) for x in NAMES] + [NAMES]}
    keep = income.GDP[2026], income.GDP[2027]
    income.GDP[2026], income.GDP[2027] = income.GDP[2025] * 1.05, income.GDP[2025] * 1.05 ** 2
    parts["모두 켜고 명목 GDP를 해마다 5%로 두면"] = float(backtest.guess(2027, NAMES, range(101, 111))[0])
    income.GDP[2026], income.GDP[2027] = keep
    from variables import level
    ratio = level.ratio(2026) / np.mean([level.ratio(y) for y in range(2017, 2027)])
    return dict(made=MADE, parts=parts, level_ratio=float(ratio), method="backtest.guess, 변수 " + "·".join(NAMES), seeds=f"{SEEDS.start}~{SEEDS.stop - 1}",
                engine_commit=v33.commit(), engine_sha256=v33.engine_print()[0],
                inputs={"sim/sealed/kb_house.csv": v33.sha(os.path.join(HERE, "sealed", "kb_house.csv"))},
                filled=filled, exam={str(y): dict(model=exam[y], real=real[y]) for y in EXAM},
                exam_mae=float(np.mean(np.abs(err))), exam_rmse=hist, row=rows)


DOC = """# 봉인 예측: 2027년 한 해 전국 집값 (백테스트 방식)

**박제한 날:** {made}. 이 문서와 `sim/sealed/house_2027.json`(sha256 `{digest}`)이 **main에 합쳐진 커밋이 봉인**이다. 분기 봉인(`docs/sealed_2027_v33.md`)과 같은 규칙: 합치기 전에 main 엔진이 바뀌었으면 다시 돌려 해시를 새로 쓰고 합치며, 합친 뒤에는 고치지 않는다. 확인은 `python3 sim/sealed_2027_house.py check`.
**채점하는 날:** 2028년 1월쯤(KB 2027년 12월 지수가 나온 뒤) 한 번만.

## 왜 따로 봉인하나
분기 봉인에서 모형의 집값 경로는 거의 0이라 '변화 없음'과 같았다(기준 세계를 안정되게 맞췄기 때문). 모형이 집값을 스스로 판단하는 방법은 백테스트다: 실제 한국에서 출발해 1년을 돌리고, 밖에서 들어오는 변수(v32에서 고른 금리·대출규제·가격수준·분위기·공급예정)가 방향을 정한다. 2004~2025년을 이 방법으로 맞혀 왔으니, 처음 보는 해(2027년)도 같은 방법으로 맞혀 본다.

## 무엇을 맞히나
2027년 전국 집값 변화율(%) = KB 주택매매가격지수 전국 총지수(한국은행 ECOS 901Y062, P63A) **2027년 4분기 평균 / 2026년 4분기 평균 − 1**. 백테스트의 정답(BIS 전국 지수 4분기끼리)과 같은 꼴이다. BIS 값이 나오면(2028년 봄) 참고로 같이 본다.

## 예측
| 예측법 | 2027년 전국 집값 (%) |
|---|---|
| **모형 (백테스트 방식)** | **{model:+.2f}** |
| 80% 예측 범위 | {lo:+.2f} ~ {hi:+.2f} |
| 변화 없음 | 0.00 |
| 과거 평균 (2004~2025년) | {average:+.2f} |
| 지난 분기 속도 × 4 (2026년 3→4분기) | {pace:+.2f} |
| 작년 상승률 (2026년, 4분기 일부 추정) | {last_year:+.2f} |

- 시드 30개(101~130)의 평균. 시드 10~90%: {s10:+.2f} ~ {s90:+.2f}.
- 80% 범위: σ = √(시험 구간 2016~2025년 오차의 제곱평균제곱근 {rmse:.2f}² + 평균의 시드 흔들림²), 범위 = 모형 ± 1.28σ.
- 같은 방법의 시험 구간 평균 절대 오차는 {mae:.2f}%p다(README의 시험 오차와 같은 계산, 이번 실행 값).

## 넣은 자료와 가정
| 무엇 | 값 | 근거 |
|---|---|---|
| 전국 집값 2026년 1~4분기 (BIS 꼴, 2010=100) | {p26} | BIS 2025년 4분기 143.69 × KB 분기 평균 변화. 4분기는 10·11월 평균 (D) |
| 명목 GDP 2026·2027년 (십억원) | {g26:,.0f} · {g27:,.0f} | 2025년 IMF 값 × 정부 계획 성장 배수 {grow:.4f}/년 (B) |
| 가구 2026·2027년 (천) | {hh} | 2024→2025년 +20.1만이 이어진다 (D) |
| 주민등록 세대 2026년 말 | {sedae:,} | 2025년 말 + 2025·2026년 8월끼리 증가 (B/D, https://wikidocs.net/blog/@sinnake_town/30219/) |
| 주택 2026·2027년 (천) | {hm} | 2025년 +31만이 이어진다 (D) |
| 대출규제 | 2025-10 대책 그대로 (서울 LTV 40%, 스트레스 금리 3.0%p, 금액 상한) | variables/lending.py. 2026년 새 규제는 엔진에 없음 |
| 엔진 | 커밋 `{commit}`(만들 때 HEAD), 지문 `{engine}` | 분기 봉인과 같은 지문 계산 |
| 입력 `sim/sealed/kb_house.csv` sha256 | `{kbsha}` | ECOS 2026-12-13 |

## 무엇이 이 숫자를 만들었나 (설명용: 시드 101~110로 따로 돌린 값, 봉인 숫자가 아니다)
| 켠 변수 | 2027년 전국 집값 (%) |
|---|---|
{parts}

- 2026년 4분기 집값/소득은 지난 10년 평균의 {ratio:.3f}배다(1보다 작으면 모형은 집이 싸다고 본다). 명목 GDP가 2년 동안 해마다 {growp:.1f}% 는다는 정부 계획 역산에 기댄다.
- 공급예정: 2027년에 남는 집(2024·2025년 인허가 평균 − 2026년 새 세대)이 평소보다 {pgap:+.0f}천 호.
- 금리는 2026년 11월 3.25%가 1년 이어진다고 본다(엔진 표에 앞으로 바꿀 값이 없음, D).

## 채점 규칙 (지금 정해 둔다)
- |모형 − 실제|가 '변화 없음'·'과거 평균'·'지난 분기 속도 × 4'·'작년 상승률' 각각의 오차보다 작은가. 넷 모두 이기면 합격, 둘 이상 이기면 보통, 그 아래는 불합격.
- 실제가 80% 범위 안에 들었나. 방향(오르나 내리나)을 맞혔나.
- 한 해 하나라 운이 크다. 결과가 나쁘면 그대로 적고, 그 뒤 모형을 고쳐도 점수는 바뀌지 않는다.

## 솔직한 한계
- 백테스트 시험 구간 오차는 '금리만'(2.89)과 거의 같은 수준이다(v32 2.87). 2021년 같은 큰 해는 여전히 다 못 따라간다.
- 2026년 4분기 집값, 2026·2027년 GDP·가구, 2026년 말 세대는 추정이다. 특히 2026년 4분기는 '분위기'(지난 분기 속도)와 '가격수준'에 바로 들어간다.
- 2026년에 새로 나온 대출 규제나 공급 대책은 엔진 변수에 없다.
"""


def write(payload):
    text = json.dumps(payload, ensure_ascii=False, indent=1, default=float)
    open(PATH, "w", encoding="utf-8").write(text)
    digest = hashlib.sha256(text.encode()).hexdigest()
    r, fl = payload["row"], payload["filled"]
    open(DOC_PATH, "w", encoding="utf-8").write(DOC.format(
        made=MADE, digest=digest, model=r["model"], lo=r["range80"][0], hi=r["range80"][1], average=r["average"], pace=r["pace"],
        last_year=r["last_year"], s10=r["seed_band"][0], s90=r["seed_band"][2], rmse=payload["exam_rmse"], mae=payload["exam_mae"],
        p26=" · ".join(f"{x:.2f}" for x in fl["price_2026"]), g26=fl["gdp_2026"], g27=fl["gdp_2027"], grow=GROW_PLAN,
        sedae=fl["sedae_2026"], hh=" · ".join(f"{x:,}" for x in fl["households_2026_2027"]), hm=" · ".join(f"{x:,}" for x in fl["homes_2026_2027"]),
        parts="\n".join(f"| {k.replace(',', ' + ')} | {v:+.2f} |" for k, v in payload["parts"].items()),
        ratio=payload["level_ratio"], growp=(GROW_PLAN - 1) * 100, pgap=fl["pipeline_gap_2027"],
        commit=payload["engine_commit"], engine=payload["engine_sha256"], kbsha=payload["inputs"]["sim/sealed/kb_house.csv"]))
    return digest


def check():
    digest = hashlib.sha256(open(PATH, encoding="utf-8").read().encode()).hexdigest()
    print("집값 봉인 sha256", digest, "문서와 같음" if digest in open(DOC_PATH, encoding="utf-8").read() else "문서와 다름! 봉인이 깨졌다")


if __name__ == "__main__":
    if sys.argv[1:] == ["check"]:
        check()
        sys.exit()
    p = forecast()
    d = write(p)
    print(json.dumps(p["row"], ensure_ascii=False), "\nexam", {y: (round(v["model"], 2), round(v["real"], 2)) for y, v in p["exam"].items()},
          "\nmae", round(p["exam_mae"], 2), "rmse", round(p["exam_rmse"], 2), "\nfilled", p["filled"], "\nsha256", d)
