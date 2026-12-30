"""전세 백테스트 (v43): 매년 실제 한국에서 다시 출발해 1년 동안 전세금이 얼마나 변할지 맞힌다.

정답은 한국부동산원 R-ONE 주택종합 전세가격지수(data/api/rone_house_jeonse.csv, 2003-11~), 12월끼리 비교.
'그 외'는 전국 = 서울 몫 × 서울 + (1 - 서울 몫) × 그 외 로 풀었다. 서울 몫은 집값 백테스트(backtest.py)와 같은 가구 몫이다.
변수는 집값 백테스트가 고른 조합을 그대로 쓴다. 전세 손잡이(estate.JB, PASS, JSPEED)는 27조합 중 금리 +2.5%p 실험의 2년 전세
변화가 2022~23년 실제(SHOCK)와 2%p 안에 드는 것 가운데 공부 구간(2004~2015, 시드 1~8) 오차가 가장 작은 것으로 고른다.
공부 구간에는 금리가 크게 오른 해가 없어 공부 오차만으로 고르면 금리 반응이 실제의 3분의 1이 된다(sim/README.md).
시험(2016~2025)과 처음 보는 나라 30개는 고른 뒤에 확인한다. 2022~23년이 시험 구간 안이라 시험지를 일부 본 셈이다. 모형의 전세금은 집값 백테스트처럼 그대로(소득 수준 w.unit을
곱해) 명목 변화로 본다.
전세 가구 수(v46): 같은 나라들의 1년 전세 가구 수 변화를 인구주택총조사 전세 비중의 5년 변화와 견준다. 모형은 가구 수가 그대로라 비중에
견준다. 전환 속도(estate.SPEED)는 2020→2025년에 맞춘 값이라 그 칸은 시험이 아니고, 앞의 세 칸(2005→2020년)이 안 본 시기다.

    python3 jeonse_backtest.py          # 고른 손잡이로 22년 × 30나라 × 규칙 둘 (4코어 약 4분)
    python3 jeonse_backtest.py grid     # 손잡이 고르기 (4코어 약 15분)
"""
import csv, os, sys
from itertools import product
from multiprocessing import Pool
import numpy as np
from base import JEONSE, Policy, Rule, load
from korea import run
import estate
import verdict
from variables import ALL
from variables.answer import grew

STUDY, EXAM = range(2004, 2016), range(2016, 2026)
YEARS = range(2004, 2026)
FRESH = range(101, 131)
SHOCK = (-11.4, -10.1)      # 부동산원 주택종합 전세 2022-01→2024-01 (서울, 그 외 %). 기준금리 1.25→3.50%
PICK = ("금리", "대출규제", "가격수준", "분위기", "공급예정")       # 집값 백테스트(v32)가 고른 변수
CENSUS = {2005: 3557 / 15887, 2010: 3766 / 17340, 2015: 2961 / 19113, 2020: 3252 / 20927, 2025: 2998 / 22495}   # 전체 가구 중 전세 (A).
                            # 2005~2020년 통계청 「센서스 100년, 한국의 주택」 표 6-1, 2025년 국가데이터처 2025 인구주택총조사 표본 집계
FILE = os.path.join(os.path.dirname(__file__), "..", "data", "api", "rone_house_jeonse.csv")
homes = load()
SEOUL_SHARE = float((homes["region"] == 0).mean())


def real():
    """해마다 (서울, 그 외) 전세 변화율 (%, 12월끼리)."""
    v = {}
    with open(FILE, encoding="utf-8-sig") as f:
        for x in csv.DictReader(f):
            if x["region"] in ("전국", "서울"):
                v[(x["region"], int(x["month"]))] = float(x["value"])
    out = {}
    for y in YEARS:
        s = v[("서울", y * 100 + 12)] / v[("서울", (y - 1) * 100 + 12)] * 100 - 100
        k = v[("전국", y * 100 + 12)] / v[("전국", (y - 1) * 100 + 12)] * 100 - 100
        out[y] = (s, (k - SEOUL_SHARE * s) / (1 - SEOUL_SHARE))
    return out


def one(year, seed, knobs, wolse="2026"):
    """1년 돌린 (전국 집값, 서울 전세, 그 외 전세, 전세 가구 수) 변화율 (%)."""
    for k, v in knobs.items():
        setattr(estate, k, v)
    w = run(homes, 12, seed, Policy(auto_rate=False, wolse=wolse), Rule(), year=year, outside=[ALL[n] for n in PICK])
    p = w.price * w.unit / w.jp0 - 1
    return [(SEOUL_SHARE * p[0] + (1 - SEOUL_SHARE) * p[1]) * 100, *((w.J * w.unit - 1) * 100),
            ((w.tenure == JEONSE).sum() / (homes["tenure"] == JEONSE).sum() - 1) * 100]


def shock(seed, knobs):
    """2026년에서 기준금리 +2.5%p (중앙은행 고정), 24개월 뒤 (서울, 그 외) 전세 차이 (%)."""
    for k, v in knobs.items():
        setattr(estate, k, v)
    a, b = run(homes, 24, seed, Policy(auto_rate=False)), run(homes, 24, seed, Policy(shock=2.5, auto_rate=False))
    return [b.log[-1]["jeonse"] - a.log[-1]["jeonse"], b.log[-1]["jeonse_rest"] - a.log[-1]["jeonse_rest"]]


def table(years, seeds, knobs, pool, wolse="2026"):
    got = pool.starmap(one, [(y, s, knobs, wolse) for y in years for s in seeds])
    return np.array(got).reshape(len(years), len(seeds), 4).mean(1)


def error(a, b):
    return np.abs(np.asarray(a) - np.asarray(b)).mean(0)


if __name__ == "__main__":
    R = real()
    truth = {p: np.array([R[y] for y in p]) for p in (STUDY, EXAM)}
    with Pool() as pool:
        if sys.argv[1:] == ["grid"]:
            found = []
            for jb, ps, sp in product((0.8, 1.2, 1.6), (0.25, 0.5, 0.75), (0.1, 0.2, 0.5)):
                knobs = dict(JB=jb, PASS=ps, JSPEED=sp)
                e = error(table(STUDY, range(1, 9), knobs, pool)[:, 1:3], truth[STUDY])
                hit = np.median(pool.starmap(shock, [(s, knobs) for s in range(1, 9)]), 0)
                ok = bool(np.all(np.abs(hit - SHOCK) <= 2))
                found.append((float(e.mean()), ok, knobs))
                print(f"JB {jb:.2f} PASS {ps:.2f} JSPEED {sp:.2f}  공부 오차 서울 {e[0]:.2f} 그 외 {e[1]:.2f}"
                      f"  | 금리 +2.5%p 2년 전세 서울 {hit[0]:+.1f} 그 외 {hit[1]:+.1f}{'  (2022~23년과 맞음)' if ok else ''}", flush=True)
            print("공부 오차만으로:", min(found, key=lambda x: x[0]))
            print("2022~23년과 맞는 것 중:", min([f for f in found if f[1]], key=lambda x: x[0]))
            sys.exit()
        knobs = dict(JB=estate.JB, PASS=estate.PASS, JSPEED=estate.JSPEED)
        got = {p: table(p, FRESH, knobs, pool) for p in (STUDY, EXAM)}
        before = {p: table(p, FRESH, knobs, pool, "off") for p in (STUDY, EXAM)}
    print(f"손잡이 JB {estate.JB}, PASS {estate.PASS}, JSPEED {estate.JSPEED}, 처음 보는 나라 {len(FRESH)}개")
    print(f"{'전세 평균 오차 (%p)':<24}{'공부 서울':>9}{'그 외':>7}{'시험 서울':>11}{'그 외':>7}")
    rows = {"모형": {p: got[p][:, 1:3] for p in got},
            "모형 (전세→월세 끔)": {p: before[p][:, 1:3] for p in got},
            "안 변한다": {p: np.zeros_like(truth[p]) for p in got},
            "늘 공부 평균만큼": {p: np.tile(truth[STUDY].mean(0), (len(p), 1)) for p in got},
            "작년 변화 그대로": {p: np.array([R[y - 1] if y - 1 in R else (0, 0) for y in p]) for p in got}}
    for k, v in rows.items():
        a, b = error(v[STUDY], truth[STUDY]), error(v[EXAM], truth[EXAM])
        print(f"{k:<24}{a[0]:>9.2f}{a[1]:>7.2f}{b[0]:>11.2f}{b[1]:>7.2f}")
    ok = (np.sign(got[EXAM][:, 1:3]) == np.sign(truth[EXAM])).sum(0)
    print(f"시험 구간 오르내림 방향: 서울 {ok[0]}/10, 그 외 {ok[1]}/10")
    for k, v in (("", got), (" (전세→월세 끔)", before)):
        e = {p: np.abs(v[p][:, 0] - [grew(y) for y in p]) for p in v}
        print(f"같이 돈 집값 오차{k}: 공부 {e[STUDY].mean():.2f}, 시험 {e[EXAM].mean():.2f}, 22년 {np.concatenate([e[STUDY], e[EXAM]]).mean():.3f}")

    homes_of = lambda v: dict(zip(YEARS, np.concatenate([v[STUDY][:, 3], v[EXAM][:, 3]])))
    on, off = homes_of(got), homes_of(before)
    print("\n전세 가구 수, 1년에 몇 % 변하나 (v46)   총조사   모형   전세→월세 끔")
    rows = []
    for a, b in zip(list(CENSUS)[:-1], list(CENSUS)[1:]):
        rows.append([((CENSUS[b] / CENSUS[a]) ** (1 / (b - a)) - 1) * 100, *(np.mean([v[y] for y in range(a + 1, b + 1)]) for v in (on, off))])
        print(f"{a} → {b}{' (맞춘 시기)' if b == 2025 else ' (안 본 시기)'}      " + "".join(f"{x:>+12.1f}" for x in rows[-1]))
    r = np.array(rows)[:-1]
    print(f"안 본 세 시기 평균 오차: 모형 {error(r[:, 1], r[:, 0]):.1f}, 끔 {error(r[:, 2], r[:, 0]):.1f}, 안 변한다 {error(0, r[:, 0]):.1f}")
    total = lambda i: (np.prod([1 + x[i] / 100 for x in rows]) ** 5 - 1) * 100
    print(f"2005 → 2025년 20년 통째로: 총조사 {total(0):+.0f}%, 모형 {total(1):+.0f}%, 끔 {total(2):+.0f}%")
    for p, span in ((STUDY, "2004~2015"), (EXAM, "2016~2025")):
        for k, name in ((0, "서울"), (1, "그 외")):
            m, calm = error(got[p][:, 1:3], truth[p])[k], error(np.zeros_like(truth[p]), truth[p])[k]
            verdict.true(f"1년 뒤 전세 {name} {span}: 오차 {m:.2f} < 안 변한다 {calm:.2f}", m < calm, "부동산원 전세가격지수. 아무것도 안 하는 예측보다는 나아야 한다")
    for k, name in ((0, "서울"), (1, "그 외")):
        verdict.within(f"1년 뒤 전세 {name} 방향 2016~2025 (10번 중)", ok[k], 7, 10, "동전 던지기로 7번 넘게 맞힐 확률은 17%")
    verdict.true(f"안 본 세 시기 전세 가구 수: 오차 {error(r[:, 1], r[:, 0]):.1f} < 안 변한다 {error(0, r[:, 0]):.1f}", error(r[:, 1], r[:, 0]) < error(0, r[:, 0]), "인구주택총조사 2005~2020년",
                 known="다섯 해마다 빨랐다 느렸다 한 것을 못 맞힌다 (v46 시험 불합격)")
    print("\n해    서울 실제  모형   그 외 실제  모형")
    for p in (STUDY, EXAM):
        for i, y in enumerate(p):
            print(y, f"{R[y][0]:+9.1f} {got[p][i, 1]:+6.1f} {R[y][1]:+11.1f} {got[p][i, 2]:+6.1f}")
    verdict.done()
