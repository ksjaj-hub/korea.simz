"""서울과 그 외의 집값 차이 확인 (v62): 1년 동안 서울이 그 외보다 얼마나 더 오를지를 '차이 없다'보다 잘 맞히나.

왜 고쳤나: 차이의 오차가 v47 3.01%p에서 v58 3.31%p로 나빠져 '차이 없다'(3.29)에 졌다. 스위치를 하나씩 꺼 보면 v57(시작할 때 집값과 전세금) 하나 때문이다.
지난 해의 대출 규칙을 2026년 규칙과 견주고 있어서, 오래전부터 그대로이던 규칙도 해마다 서울을 더 올렸다 (variables/lending.py).

점수를 보기 전에(2027-01-02, 커밋 3557b23) 정한 것
  후보 넷: 대출 규제의 기준을 출발할 때 규제로 / 지난 규제의 평균(반감기 18달)으로, 공급예정을 전국 값 하나로 / 서울과 그 외 따로(세기 0.5는 서울을 뺀 시·도에서 잼).
           공부 구간(2004~2015) 차이 오차가 가장 작은 것을 쓴다 → '출발할 때 규제 + 서울과 그 외 따로'(2.18. 나머지 셋 2.24~2.56, v61 3.36. 나라 8개).
  합격: 1. 22년 차이 오차가 '차이 없다'보다 작고, 공부·시험 두 구간 모두 v61 방식보다 작다.
        2. 출발 달을 2·5·8월로 옮긴 66구간에서도 v61 방식보다 작고, 해를 다시 뽑은 90% 범위가 0 아래다.
        3. 정답을 한국부동산원 지수로 바꿔도 v61 방식보다 작다.
        4. 전국 집값 오차가 0.3%p 넘게 늘지 않는다.
        5. 집값 차이 시험에 한 번도 안 쓴 1987~2003년(국민은행 서울, 분위기와 공급예정만 켬)에서 '차이 없다'보다 작다. 딱 한 번 채점한다.
           지역별 공급예정을 넣어서 이 점수가 0.3%p 넘게 나빠지면 그것은 뺀다.
  미리 알던 것: '대출규제'를 아예 빼면 차이 오차가 2.6쯤이라는 것은 v47·v58에서 이미 봤다. 그래서 1~3은 안 본 시험이 아니다.
결과: 모두 합격. 다만 좋아진 것은 거의 대출 규제 덕이다. 지역별 공급예정은 공부 구간(2.60 → 2.23)과 옮긴 66구간(2.64 → 2.51)에서는 돕고
  시험 구간(2.86 → 3.03)과 1987~2003년(2.24 → 2.31)에서는 조금 해쳐서, 돕는다고 확인된 것은 아니다. 그것을 빼면 기준 2의 90% 범위가 -1.10 ~ +0.09로 0을 걸친다.
  나빠진 잣대도 있다: 아파트 실거래로 재면 2016~2025년 오차가 늘어난다. 국민은행 조사가 실거래보다 덜 움직이고(2017년 서울 - 전국이 조사 +3.6, 실거래 +10.0),
  v61은 늘 서울을 더 올리던 쏠림 덕에 맞았다(2007~2015년 실거래로는 v62가 낫다). 지난 규제의 평균을 기준으로 삼아도 나아지지 않아 그대로 둔다.
  5번 시기에는 대출 한도 규제가 거의 없어 v62의 대출 규제 고치기는 시험하지 못한다.

    python3 region_check.py          # 시·도 자료, 22년(나라 5개), 안 본 해 (4코어 약 1분)
    python3 region_check.py full     # 나라 30개와 옮긴 66구간까지 (약 7분. README 숫자)
"""
import csv, os, sys
from collections import defaultdict
from multiprocessing import Pool
import numpy as np
import backtest as B
import verdict
from base import Policy, Rule
from korea import run
from variables import ALL, answer, calendar_, income, lending, level, mood, pipeline, rate
from variables.answer import apart, grew

API = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "api")
SHARE, YEARS, OLD_YEARS = B.SEOUL_SHARE, [*B.STUDY, *B.EXAM], range(1987, 2004)
METHOD = {"v61": (False, 0.0), "규제만": (True, 0.0), "v62": (True, pipeline.SIDE)}      # 출발할 때 규제를 기준으로 삼나, 지역별 공급예정의 세기
NEAR = ("부산", "대구", "인천", "광주", "대전", "울산", "세종", "경기", "강원", "충북", "충남", "전북", "전남", "경북", "경남", "제주")      # 서울을 뺀 시·도
NAME = dict(zip(("부산광역시", "대구광역시", "인천광역시", "광주광역시", "대전광역시", "울산광역시", "세종특별자치시", "경기도", "강원특별자치도", "충청북도",
                 "충청남도", "전북특별자치도", "전라남도", "경상북도", "경상남도", "제주특별자치도"), NEAR))


def read(name):
    with open(os.path.join(API, name), encoding="utf-8-sig") as f:
        yield from csv.DictReader(f)


def quarters(rows):
    """(이름, 해*4+분기) -> 그 분기 평균. rows는 (이름, 연월, 값)."""
    out = defaultdict(list)
    for n, m, v in rows:
        out[n, int(m) // 100 * 4 + (int(m) % 100 - 1) // 3].append(float(v))
    return {k: np.mean(v) for k, v in out.items()}


KB = quarters((n, r["TIME"], r["DATA_VALUE"]) for r in read("ecos_kb_sale.csv") if (n := {"P63A": "전국", "P63AD": "서울", "P63AC": "전국 아파트", "P63ACA": "서울 아파트"}.get(r["ITEM_CODE1"])))
RONE = quarters((r["region"].split(">")[-1], r["month"], r["value"]) for r in read("rone_house_sale.csv")
                if r["value"] and (r["region"] in ("전국", "서울", *NEAR) or r["region"] in ("전남광주>광주", "전남광주>전남")))


def up(table, name, i, n=4):
    return (table[name, i + n] / table[name, i] - 1) * 100


def side_of(table, i, n=4):
    """i분기부터 n분기 동안 서울이 그 외보다 더 오른 정도 (%p). 그 외는 전국에서 거꾸로 푼다."""
    return (up(table, "서울", i, n) - up(table, "전국", i, n)) / (1 - SHARE)


# ---- 출발 분기 옮기기 (score-check/code/recheck4.py, house-level-v58/shift.py와 같은 방법). SHIFT 0이면 원래대로 ----
SHIFT = [0]
price = lambda i: answer.PRICE[i // 4][i % 4] if i // 4 in answer.PRICE else KB["전국", i] * answer.PRICE[2025][3] / KB["전국", 2025 * 4 + 3]
first = lambda year: (year - 1) * 4 + 3 + SHIFT[0]               # 출발 분기 (작년 4분기 + 옮긴 만큼)
mix = lambda f, y: f(y) if SHIFT[0] == 0 else (1 - SHIFT[0] / 4) * f(y) + SHIFT[0] / 4 * f(y + 1)
keep = dict(when=calendar_.when, paces=mood.paces, ratio=level.ratio, permits=(pipeline.PERMIT, pipeline.PERMIT_SEOUL))


def shift(s):
    SHIFT[0] = s
    rate.when = lending.when = lambda y, m: keep["when"](y, m + 3 * s)
    if s == 0:
        mood.paces, level.ratio, pipeline.PERMIT, pipeline.PERMIT_SEOUL = keep["paces"], keep["ratio"], *keep["permits"]
        return
    def paces(year, share):
        i = first(year)
        k, seoul = (price(i) / price(i - 1) - 1) * 100, up(KB, "서울", i - 1, 1)
        return seoul, (k - share * seoul) / (1 - share)
    mood.paces = paces
    level.ratio = lambda y: price(y * 4 + 3 + s) / mix(income.per_home, y)
    pipeline.PERMIT, pipeline.PERMIT_SEOUL = ({y: (1 - s / 4) * p[y] + s / 4 * p[min(y + 1, 2025)] for y in p} for p in keep["permits"])


def one(job):
    """(방법, 해, 옮긴 분기, 시드) -> 1년 집값 변화 (전국, 서울 - 그 외) %."""
    name, year, s, seed = job
    lending.ANCHOR, pipeline.SIDE = METHOD[name]
    shift(s)
    w = run(B.homes, 12, seed, Policy(auto_rate=False), Rule(), year=year, outside=[ALL[n] for n in B.V32])
    p = (w.price * w.unit / w.jp0 - 1) * 100
    return SHARE * p[0] + (1 - SHARE) * p[1], p[0] - p[1]


def old(job):
    """1987~2003년: 분위기(국민은행 서울·전국 직전 분기)와, 있으면 공급예정만 켜고 1년 -> 서울 - 그 외 %."""
    supply, year, seed = job
    i = (year - 1) * 4 + 3
    korea, seoul = up(KB, "전국", i - 1, 1), up(KB, "서울", i - 1, 1)

    class start_mood:
        def start(w): w.hope[:] = np.clip(w.rule.memory * np.where(w.region == 0, seoul, (korea - SHARE * seoul) / (1 - SHARE)), -1, 1)
        def step(w): pass
    pipeline.SIDE = METHOD["v62"][1] if supply == "지역" else 0.0
    w = run(B.homes, 12, seed, Policy(auto_rate=False), Rule(), year=year, outside=[start_mood, *([pipeline] if supply != "없음" and year >= 1997 else [])])   # 공급예정의 '평소'는 1994년부터라 세 해는 있어야 한다
    return (w.price[0] - w.price[1]) * 100


def push(job):
    """엔진의 세기: 서울에만 상승세나 남는 집을 더 줬을 때 1년 뒤 서울 - 그 외 (%p)."""
    kind, seed = job
    split = np.array([1 - SHARE, -SHARE])                        # 전국 평균은 그대로 두고 둘의 차이를 1로

    class nudge:
        def start(w):
            if kind == "상승세": w.hope[:] = w.rule.memory * split[w.region]
            if kind == "공급": w.extra = split / 100 / (w.tenure == 0).mean() / 12
        def step(w): pass
    w = run(B.homes, 12, seed, Policy(auto_rate=False), Rule(), outside=[nudge])
    return (w.price[0] - w.price[1]) * 100


def table(pool, name, seeds, years=YEARS, s=0):
    got = pool.map(one, [(name, y, s, k) for y in years for k in seeds], chunksize=3)
    return np.array(got).reshape(len(years), len(seeds), 2).mean(1)


def spread(diff, years):
    """해를 다시 뽑은 평균의 90% 범위."""
    draw = np.random.default_rng(0).integers(0, years, (10000, years))
    return np.quantile(diff[draw].mean(1), (0.05, 0.95))


def outside_seoul(pool, seeds):
    """서울을 뺀 시·도 16곳: 직전 분기에 더 오른 곳이, 남는 집이 더 적은 곳이 다음 1년에 더 오르나."""
    permit, house = defaultdict(dict), defaultdict(dict)
    for r in read("kosis_permits.csv"):
        if r["C1_NM"] in NEAR and r["DT"]:
            permit[r["C1_NM"]][int(r["PRD_DE"])] = float(r["DT"])
    for r in read("kosis_sedae.csv"):
        if r["C1_NM"] in NAME:
            house[NAME[r["C1_NM"]]][int(r["PRD_DE"])] = float(r["DT"])
    left = lambda n, y: ((permit[n][y - 2] + permit[n][y - 3]) / 2 - house[n][y - 1] + house[n][y - 2]) / house[n][y - 1] * 100
    blocks = []
    for y in range(2005, 2026):
        rows, i = [], (y - 1) * 4 + 3
        for n in NEAR:
            past = [left(n, t) for t in range(max(1994, y - pipeline.WINDOW), y) if {t - 2, t - 3} <= permit[n].keys() and {t - 1, t - 2} <= house[n].keys()]
            if len(past) >= 3 and (n, i - 1) in RONE:
                rows.append((up(RONE, n, i), up(RONE, n, i - 1, 1), left(n, y) - np.mean(past)))
        blocks.append(np.array(rows) - np.mean(rows, 0))         # 그해 시·도 평균과의 차이
    solve = lambda b: np.linalg.lstsq((x := np.concatenate(b))[:, 1:], x[:, 0], rcond=None)[0]
    pace, supply = solve(blocks)
    draw = np.random.default_rng(0)
    lo, hi = np.quantile([solve([blocks[j] for j in draw.integers(0, len(blocks), len(blocks))]) for _ in range(2000)], (0.05, 0.95), axis=0)
    got = np.array(pool.map(push, [(k, s) for k in ("없음", "상승세", "공급") for s in seeds], chunksize=2)).reshape(3, -1).mean(1)
    a, b = got[1] - got[0], (got[2] - got[0]) * pipeline.SIDE
    print("1. 서울을 뺀 시·도 16곳, 2005~2025년 (부동산원). 다음 1년에 다른 곳보다 더 오른 정도 (%p)")
    print(f"  직전 분기에 1%p 더 오른 곳        자료 {pace:+.2f} (90% {lo[0]:+.2f} ~ {hi[0]:+.2f}), 엔진 {a:+.2f}")
    print(f"  남는 집이 가구의 1%p 더 많은 곳    자료 {supply:+.2f} (90% {lo[1]:+.2f} ~ {hi[1]:+.2f}), 엔진 {b:+.2f} (SIDE {pipeline.SIDE})")
    verdict.within("지역 상승세 1%p의 1년 뒤 효과 (%p)", a, lo[0], hi[0], "서울을 뺀 시·도 16곳, 해를 다시 뽑은 90% 범위")
    verdict.within("지역 공급 가구 1%p의 1년 뒤 효과 (%p)", b, lo[1], hi[1], "서울을 뺀 시·도 16곳, 해를 다시 뽑은 90% 범위")


def history(pool, seeds, full):
    real = np.array([[grew(y), apart(y, SHARE)] for y in YEARS])
    rone = np.array([side_of(RONE, (y - 1) * 4 + 3) for y in YEARS])
    got = {n: table(pool, n, seeds) for n in METHOD}
    n = len(B.STUDY)
    print(f"\n2. 2004~2025년, 나라 {len(seeds)}개. 서울 - 그 외 (%p)\n해     실제    v61  규제만    v62  | 전국 실제   v61  규제만    v62")
    for i, y in enumerate(YEARS):
        print(y, " | ".join(" ".join(f"{v[i, c]:+6.1f}" for v in (real, *got.values())) for c in (1, 0)))
    got["그대로"] = np.zeros_like(real)                          # 차이 없다, 안 변한다
    err = {k: np.abs(v - real) for k, v in got.items()}
    for c, t in ((1, "서울 - 그 외"), (0, "전국")):
        for k, e in err.items():
            print(f"  {t} 평균 오차, {k:<6} 공부 {e[:n, c].mean():.2f}  시험 {e[n:, c].mean():.2f}  22년 {e[:, c].mean():.3f}  방향 {int((np.sign(got[k][:, c]) == np.sign(real[:, c])).sum())}/22  치우침 {(got[k] - real)[:, c].mean():+.2f}")
    diff = err["v62"] - err["v61"]
    lo, hi = spread(diff[:, 1], 22)
    print(f"  차이 오차 v62 - v61 {diff[:, 1].mean():+.2f} (해를 다시 뽑은 90% {lo:+.2f} ~ {hi:+.2f}), 나아진 해 {(diff[:, 1] < 0).sum()}/22")
    other = {k: np.abs(got[k][:, 1] - rone).mean() for k in got}
    print("  정답을 부동산원으로:", ", ".join(f"{k} {v:.2f}" for k, v in other.items()))
    print("  아파트로 재면 (서울 - 전국, 2007년부터)     2016년  2017년 | 07~15년 오차 v61 → v62 | 16~25년 v61 → v62")
    late = YEARS[3:]                                             # 실거래 지수는 2007년부터
    survey = lambda a, b: np.array([up(KB, a, (y - 1) * 4 + 3) - up(KB, b, (y - 1) * 4 + 3) for y in late])
    for t, r in {"국민은행, 주택 전체": survey("서울", "전국"), "국민은행, 아파트": survey("서울 아파트", "전국 아파트"), "실거래, 아파트": np.array([answer.gap(y) for y in late])}.items():
        a, b = (np.abs(got[k][3:, 1] * (1 - SHARE) - r) for k in ("v61", "v62"))
        print(f"    {t:<18} {r[9]:+18.1f} {r[10]:+7.1f} | {a[:9].mean():.2f} → {b[:9].mean():.2f} | {a[9:].mean():.2f} → {b[9:].mean():.2f}")
    new, was, calm = (err[k][:, 1] for k in ("v62", "v61", "그대로"))
    rule = "v62가 점수를 보기 전에 정한 기준"
    verdict.true(f"서울 - 그 외 22년 오차 {new.mean():.2f} < 차이 없다 {calm.mean():.2f}", new.mean() < calm.mean(), rule)
    verdict.true(f"공부 {was[:n].mean():.2f} → {new[:n].mean():.2f}, 시험 {was[n:].mean():.2f} → {new[n:].mean():.2f}: 둘 다 줄었다", new[:n].mean() < was[:n].mean() and new[n:].mean() < was[n:].mean(), rule)
    verdict.true(f"정답을 부동산원으로 바꿔도 {other['v61']:.2f} → {other['v62']:.2f}", other["v62"] < other["v61"], rule)
    verdict.true(f"전국 오차 {err['v61'][:, 0].mean():.2f} → {err['v62'][:, 0].mean():.2f}: 0.3%p 넘게 늘지 않음", diff[:, 0].mean() <= 0.3, rule)
    if not full:
        return
    far = []
    for s in (1, 2, 3):
        i = np.array([(y - 1) * 4 + 3 + s for y in YEARS])
        truth = np.array([side_of(KB, j) for j in i])
        nation = np.array([up(KB, "전국", j) for j in i])
        a, b = (table(pool, k, seeds[:4], YEARS, s) for k in ("v61", "v62"))
        far.append(np.c_[np.abs(a[:, 1] - truth), np.abs(b[:, 1] - truth), np.abs(truth), np.abs(a[:, 0] - nation), np.abs(b[:, 0] - nation), np.abs(nation)])
    far = np.mean(far, 0)                                        # 해마다 세 구간 평균 (서로 겹치므로 해로 묶어 다시 뽑는다)
    lo, hi = spread(far[:, 1] - far[:, 0], 22)
    m = far.mean(0)
    print(f"\n3. 출발 달을 2·5·8월로 옮긴 66구간: 차이 오차 v61 {m[0]:.2f} → v62 {m[1]:.2f} (90% {lo:+.2f} ~ {hi:+.2f}), 차이 없다 {m[2]:.2f} | 전국 {m[3]:.2f} → {m[4]:.2f}, 안 변한다 {m[5]:.2f}")
    verdict.true(f"옮긴 66구간 {m[0]:.2f} → {m[1]:.2f}, 90% 범위가 0 아래", hi < 0, rule)


def unseen(pool, seeds):
    real = np.array([side_of(KB, (y - 1) * 4 + 3) for y in OLD_YEARS])
    got = {k: np.array(pool.map(old, [(k, y, s) for y in OLD_YEARS for s in seeds], chunksize=3)).reshape(len(OLD_YEARS), -1).mean(1) for k in ("없음", "전국", "지역")}
    got["차이 없다"] = np.zeros(len(real))
    quick = lambda y: side_of(KB, (y - 1) * 4 + 2, 1)
    line = np.polyfit([quick(y) for y in B.STUDY], [apart(y, SHARE) for y in B.STUDY], 1)
    got["공부로 맞춘 직선"] = np.array([np.polyval(line, quick(y)) for y in OLD_YEARS])
    label = {"없음": "분위기만", "전국": "+ 전국 공급예정", "지역": "+ 지역 공급예정 (v62)"}
    print(f"\n4. 1987~2003년(v62에서 처음 봄), 나라 {len(seeds)}개. 서울 - 그 외 (%p, 국민은행)\n해     실제  " + "  ".join(label.get(k, k) for k in got))
    for i, y in enumerate(OLD_YEARS):
        print(y, f"{real[i]:+6.1f}  " + "  ".join(f"{v[i]:+6.1f}" for v in got.values()))
    e = {k: np.abs(v - real) for k, v in got.items()}
    for k, v in e.items():
        print(f"  {label.get(k, k):<22} 평균 오차 {v.mean():.2f}, 1997~2003년만 {v[10:].mean():.2f}, 방향 {int((np.sign(got[k]) == np.sign(real)).sum())}/{len(real)}")
    lo, hi = spread(e["지역"] - e["차이 없다"], len(real))
    print(f"  모형(v62) - 차이 없다 {(e['지역'] - e['차이 없다']).mean():+.2f} (해를 다시 뽑은 90% {lo:+.2f} ~ {hi:+.2f})")
    verdict.true(f"1987~2003년 오차 {e['지역'].mean():.2f} < 차이 없다 {e['차이 없다'].mean():.2f}", e["지역"].mean() < e["차이 없다"].mean(), "v62가 채점하기 전에 정한 기준. 이제 본 시험지다")
    verdict.true(f"지역별 공급예정이 1987~2003년 오차를 {e['지역'].mean() - e['전국'].mean():+.2f}%p 바꿈, 0.3%p 넘게 늘리지 않음", e["지역"].mean() - e["전국"].mean() <= 0.3, "v62가 채점하기 전에 정한 기준")


if __name__ == "__main__":
    with Pool() as pool:
        full = "full" in sys.argv
        seeds = B.FRESH if full else B.FRESH[:5]
        outside_seoul(pool, seeds)
        history(pool, seeds, full)
        unseen(pool, seeds)
    verdict.done()
