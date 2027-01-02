"""가격수준 확인 (v58): 집값을 견주는 '소득'을 명목 GDP에서 가계총처분가능소득으로 바꾼 것(variables/income.py SOURCE)이 맞나.

바꾼 까닭은 점수가 아니라 뜻이다. '집값이 소득에 비해 비싼가'를 보는 자리인데 GDP에는 가계에 안 들어온 돈(반도체 회사 이익 등)이 들어 있다.
그래서 점수로 고르지 않고, 채점하기 전에(2026-12-30) 아래 세 가지 합격 기준을 먼저 정했다. 22년으로는 0.6%p보다 작은 차이를
가려낼 수 없어서(README v47) '더 좋아야 한다'가 아니라 '더 나빠지면 안 된다'로 본다.

  1. 2004~2025년(지금 쓰는 다섯 변수, 처음 보는 나라 30개): 전국 오차와 서울 - 그 외 차이 오차가 GDP일 때보다 0.3%p 넘게 늘지 않는다.
  2. 1990~2003년(집값 시험에 한 번도 안 쓴 해, 가격수준 하나만 켬): 전국 오차가 GDP일 때보다 0.3%p 넘게 늘지 않는다.
  3. 2027년 예측: 2026년 명목 GDP 증가율을 8.7%에서 정부 새 전망 23.8%로 바꿔도 답이 0.5%p 넘게 움직이지 않는다.

결과(나라 30개): 셋 다 합격. 전국 22년 오차 2.541 → 2.436, 2027년 예측은 +11.2%(GDP +23.8%일 때) → +4.4%. 다만 2번은 두 소득 모두 '안 변한다'보다
세 배 넘게 틀려서(22.7, 21.4 대 6.1) 어느 쪽이 나은지 말해 주지 못한다. 가격수준이 1990년대에는 안 통한다는 뜻이다 (README v58).

    python3 level_check.py          # 셋 다, 나라 5개 (4코어 약 2분). 하나라도 불합격이면 끝값 1
    python3 level_check.py full     # 나라 30개 (2번은 10개. 약 7분. README 숫자)
    python3 level_check.py 2 3      # 고른 것만
"""
import csv, os, sys
from multiprocessing import Pool
import numpy as np
import backtest as B
import verdict
from base import Policy, Rule
from korea import run
from variables import ALL, income, lending, level, pipeline
from variables.answer import apart, grew

API = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "api")
WORSE, MOVE = 0.3, 0.5                                          # 합격 기준 (%p)
OLD_YEARS = range(1990, 2004)
# 1986~2003년: 한국은행 ECOS 200Y101 (십억원, 2026-12-30 받음) 10101 명목 GDP, 101051 가계총처분가능소득
OLD_GDP = dict(zip(range(1986, 2004), (105744.5, 125228, 150300.3, 170708.4, 206712.6, 249964.9, 286437.4, 325647.8, 384996.6, 452187.1,
                                       507768.4, 560502, 556786.9, 613069.3, 675732.6, 732723.1, 813225.4, 868110.6)))
OLD_FAMILY = dict(zip(range(1986, 2004), (72587.1, 85479.8, 101466.1, 116101.2, 138292.6, 172341.2, 197603.9, 222144.2, 260457.3, 296898.5,
                                          336403.8, 363774.6, 374848, 392031, 411587, 442357.7, 477349.3, 510078.4)))
CENSUS = ((1985, 1990, 1995, 2000, 2005), (9571, 11355, 12958, 14312, 15887))   # 일반가구 (천). 인구주택총조사, 보건사회연구 45(1) 429쪽 표 1


def series(name, item):
    with open(os.path.join(API, f"ecos_{name}.csv"), encoding="utf-8-sig") as f:
        return {r["TIME"]: float(r["DATA_VALUE"]) for r in csv.DictReader(f) if r["ITEM_CODE1"] == item}


def one(job):
    """(소득 이름, 해, 시드) -> (전국, 서울 - 그 외) 1년 집값 변화율 (%)."""
    income.SOURCE, year, seed = job
    korea, side = B.guess(year, B.V32, [seed])
    return korea, side / (1 - B.SEOUL_SHARE)


def old(job):
    """1990~2003년: 가격수준만 켜고 1년. 집값은 KB 전국 지수(1986년~)의 4분기 평균."""
    source, year, seed = job
    kb, money = series("kb_sale", "P63A"), OLD_GDP if source == "GDP" else OLD_FAMILY
    ratio = lambda y: sum(kb[f"{y}{m}"] for m in (10, 11, 12)) / (money[y] / np.interp(y, *CENSUS))

    class start_level:
        def start(w): w.price[:] = ratio(year - 1) / np.mean([ratio(y) for y in range(max(1986, year - level.WINDOW), year)])
        def step(w): pass
    w = run(B.homes, 12, seed, Policy(auto_rate=False), Rule(), year=year, outside=[start_level])
    b = run(B.homes, 0, seed, Policy(auto_rate=False), Rule(), year=year, outside=[start_level]).price
    s, r = (w.price * w.unit / b - 1) * 100
    return B.SEOUL_SHARE * s + (1 - B.SEOUL_SHARE) * r


def next_year(job):
    """2027년 예측. (소득 이름, 2026년 GDP 배수, 2026년 가계 소득 배수, 시드). 나머지 2026년 자료는 봉인 때와 같다(sealed_2027_house.py)."""
    import sealed_2027_house as H
    source, gdp, family, seed = job
    now = lending.ANCHOR, pipeline.SIDE
    H.fill_2026()
    lending.ANCHOR, pipeline.SIDE = now                         # 예측은 지금 방법으로 (v62)
    income.GDP[2026], income.FAMILY[2026], income.SOURCE = income.GDP[2025] * gdp, income.FAMILY[2025] * family, source
    return B.guess(2027, B.V32, [seed])[0]


def average(pool, f, cases, seeds):
    got = pool.map(f, [(*c, s) for c in cases for s in seeds], chunksize=2)
    return [np.mean(got[i * len(seeds):(i + 1) * len(seeds)], 0) for i in range(len(cases))]


def test1(pool, seeds):
    years, src = [*B.STUDY, *B.EXAM], ("GDP", "가계")
    got = {s: np.array(average(pool, one, [(s, y) for y in years], seeds)) for s in src}
    real = np.array([[grew(y), apart(y, B.SEOUL_SHARE)] for y in years])
    print(f"1. 2004~2025년, 다섯 변수, 나라 {len(seeds)}개. 해마다 전국 집값 (%)\n해     실제    GDP   가계")
    for i, y in enumerate(years):
        print(y, f"{real[i, 0]:+6.1f} {got['GDP'][i, 0]:+6.1f} {got['가계'][i, 0]:+6.1f}")
    err = {s: np.abs(got[s] - real) for s in src}
    n = len(B.STUDY)
    for k, t in enumerate(("전국", "서울 - 그 외")):
        for s in src:
            e = err[s][:, k]
            print(f"  {t} 평균 오차, {s:<4} 공부 {e[:n].mean():.2f}  시험 {e[n:].mean():.2f}  22년 {e.mean():.3f}")
    diff = (err["가계"] - err["GDP"])
    draw = np.random.default_rng(0).integers(0, len(years), (10000, len(years)))
    lo, hi = np.quantile(diff[:, 0][draw].mean(1), (0.05, 0.95))
    print(f"  전국 오차 차이(가계 - GDP) {diff[:, 0].mean():+.3f}, 해를 다시 뽑은 90% 범위 {lo:+.2f} ~ {hi:+.2f}, 나아진 해 {(diff[:, 0] < 0).sum()}/22")
    for k, t in enumerate(("전국", "서울 - 그 외")):
        verdict.true(f"2004~2025년 {t} 오차가 GDP를 쓸 때보다 {diff[:, k].mean():+.2f}%p, {WORSE}%p 넘게 늘지 않음", diff[:, k].mean() <= WORSE, "v58이 채점하기 전에 정한 기준")


def test2(pool, seeds):
    kb = series("kb_sale", "P63A")
    q4 = lambda y: sum(kb[f"{y}{m}"] for m in (10, 11, 12))
    real = np.array([(q4(y) / q4(y - 1) - 1) * 100 for y in OLD_YEARS])
    got = {s: np.array(average(pool, old, [(s, y) for y in OLD_YEARS], seeds[:10])) for s in ("GDP", "가계")}
    print(f"2. 1990~2003년(안 본 해), 가격수준만, 나라 {len(seeds[:10])}개. 해마다 전국 집값 (%)\n해     실제    GDP   가계")
    for i, y in enumerate(OLD_YEARS):
        print(y, f"{real[i]:+6.1f} {got['GDP'][i]:+6.1f} {got['가계'][i]:+6.1f}")
    e = {s: np.abs(v - real).mean() for s, v in got.items()}
    still = np.abs(real).mean()
    print(f"  평균 오차 GDP {e['GDP']:.2f}, 가계 {e['가계']:.2f}, 안 변한다 {still:.2f}")
    if min(e.values()) > still:
        print("  둘 다 '안 변한다'보다 못하다. 합격이어도 어느 소득이 나은지 말해 주지 못한다")
    verdict.true(f"안 본 1990~2003년 오차가 GDP를 쓸 때보다 {e['가계'] - e['GDP']:+.2f}%p, {WORSE}%p 넘게 늘지 않음", e["가계"] - e["GDP"] <= WORSE, "v58이 채점하기 전에 정한 기준")


def test3(pool, seeds):
    q = series("consume", "7012")                                # 가계총처분가능소득 분기 (원계열)
    three = lambda y: sum(q[f"{y}Q{k}"] for k in (1, 2, 3))
    now = three(2026) / three(2025)                              # 2026년 = 2025년 x 1~3분기 증가율 (4분기는 아직 모른다)
    import sealed_2027_house as H
    cases = {f"GDP, 봉인 때 {H.GROW_PLAN * 100 - 100:+.1f}%": ("GDP", H.GROW_PLAN, now), "GDP, 정부 새 전망 +23.8%": ("GDP", 1.238, now),
             f"가계 {now * 100 - 100:+.1f}%, GDP 봉인 때": ("가계", H.GROW_PLAN, now), f"가계 {now * 100 - 100:+.1f}%, GDP +23.8%": ("가계", 1.238, now),
             "가계 +4.0% (2025년만큼만)": ("가계", 1.238, income.FAMILY[2025] / income.FAMILY[2024]), "가계 +0.8% (가계동향조사 3분기 소득)": ("가계", 1.238, 1.008),
             "가계 +10.2% (피용자보수 3분기)": ("가계", 1.238, 1.102)}
    got = average(pool, next_year, list(cases.values()), seeds)
    print(f"3. 2027년 전국 집값 예측 (%, 나라 {len(seeds)}개. 봉인 시험지가 아니라 참고 값)")
    for k, v in zip(cases, got):
        print(f"  {k:<32} {v:+.2f}")
    print(f"  GDP 증가율만 바꿨을 때 움직인 폭: 전 {got[1] - got[0]:+.2f}, 지금 {got[3] - got[2]:+.2f}")
    verdict.true(f"GDP 전망만 바꾸면 2027년 예측이 {got[3] - got[2]:+.2f}%p, {MOVE}%p 넘게 움직이지 않음", abs(got[3] - got[2]) <= MOVE, "v58이 채점하기 전에 정한 기준")


if __name__ == "__main__":
    seeds = B.FRESH if "full" in sys.argv else B.FRESH[:5]
    pick = [a for a in sys.argv[1:] if a != "full"] or ["1", "2", "3"]
    with Pool() as pool:
        for k in pick:
            {"1": test1, "2": test2, "3": test3}[k](pool, seeds)
    verdict.done()
