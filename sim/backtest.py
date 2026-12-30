"""백테스트: 매년 실제 한국에서 다시 출발해 1년 뒤 집값을 맞힌다. 변수를 켜고 꺼서 무엇이 도움이 되는지 본다.
변수 고르기는 2004~2015년으로만 하고, 고른 다음에 시험을 본다."""
from itertools import combinations
import sys
import numpy as np
import verdict
from base import Policy, Rule, load
from korea import run
from variables import ALL
from variables.answer import apart, gap, grew, pace, paces

STUDY, EXAM = range(2004, 2016), range(2016, 2026)
FRESH = range(101, 131)                                          # 고를 때 쓰지 않은 나라 30개
V32 = ("금리", "대출규제", "가격수준", "분위기", "공급예정")         # v32에서 공부 구간이 고른 조합. 전세 백테스트와 2027 봉인도 이 조합이다
homes = load()
SEOUL_SHARE = float((homes["region"] == 0).mean())


def guess(year, names, seeds):
    """켠 변수로 1년을 돌린 (전국 집값 변화율, 서울 - 전국 차이). 나라 여러 개의 평균 (%)."""
    on = [ALL[n] for n in names]
    out = []
    for s in seeds:
        w = run(homes, 12, s, Policy(auto_rate=False), Rule(), year=year, outside=on)
        begin = run(homes, 0, s, Policy(auto_rate=False), Rule(), year=year, outside=on).price
        out.append(w.price * w.unit / begin - 1)
    seoul, rest = np.mean(out, 0) * 100
    korea = SEOUL_SHARE * seoul + (1 - SEOUL_SHARE) * rest
    return korea, seoul - korea


def table(names, years, seeds):
    return np.array([guess(y, names, seeds) for y in years])


def error(a, b):
    return float(np.abs(np.asarray(a) - b).mean())


if __name__ == "__main__":
    real = {p: np.array([grew(y) for y in p]) for p in (STUDY, EXAM)}
    from multiprocessing import Pool                             # 조합마다 따로 계산해 코어 여러 개에 나눈다 (결과는 같다)
    best = None
    if sys.argv[1:] != ["score"]:                                # score면 변수 고르기(40분 넘게)를 건너뛰고 점수와 판정만 낸다 (6분쯤)
        sets = [c for k in range(len(ALL) + 1) for c in combinations(ALL, k)]
        with Pool() as pool:
            study = dict(zip(sets, pool.starmap(table, [(c, STUDY, range(1, 9)) for c in sets])))
            study = {c: error(v[:, 0], real[STUDY]) for c, v in study.items()}
            best = min(study, key=study.get)
            exam = dict(zip(sets, pool.starmap(table, [(c, EXAM, range(1, 9)) for c in sets])))   # 고른 뒤에 확인만 한다
            exam = {c: error(v[:, 0], real[EXAM]) for c, v in exam.items()}

        print(f"변수를 켜면 전국 집값 오차가 얼마나 변하나 (%p, 빼기면 도움. 괄호는 나머지 변수 조합 {2 ** (len(ALL) - 1)}가지 중 도움 된 수)")
        for n in ALL:
            diff = lambda e: [e[tuple(x for x in ALL if x in c or x == n)] - e[c] for c in sets if n not in c]
            print(f"  {n:<8}" + "   ".join(f"{t} {np.mean(diff(e)):+5.2f} ({sum(x < 0 for x in diff(e))})" for t, e in (("공부", study), ("시험", exam))))
        print("고른 변수:", ", ".join(best) or "없음", f"(오차 {study[best]:.2f})")

    pick = {"금리만 (지난번)": ("금리",), "v32 조합": V32, **({"고른 변수": best} if best else {}), "변수 전부": tuple(ALL)}
    with Pool() as pool:
        got = pool.starmap(table, [(v, p, FRESH) for v in pick.values() for p in (STUDY, EXAM)])
    answers = {k: {p: got[2 * i + j] for j, p in enumerate((STUDY, EXAM))} for i, k in enumerate(pick)}
    print(f"\n{'전국 집값 평균 오차 (%p)':<22}{'공부 04~15':>10}{'시험 16~25':>10}{'방향':>7}")
    for k, v in answers.items():
        ok = int((np.sign(v[EXAM][:, 0]) == np.sign(real[EXAM])).sum())
        print(f"{k:<22}{error(v[STUDY][:, 0], real[STUDY]):>10.2f}{error(v[EXAM][:, 0], real[EXAM]):>10.2f}{ok:>6}/10")
    for k, f in {"안 변한다": lambda y: 0.0, "늘 평균만큼 오른다": lambda y: real[STUDY].mean(), "지난 분기 속도 그대로": lambda y: 4 * pace(y)}.items():
        print(f"{k:<22}{error([f(y) for y in STUDY], real[STUDY]):>10.2f}{error([f(y) for y in EXAM], real[EXAM]):>10.2f}")

    side = {p: np.array([apart(y, SEOUL_SHARE) for y in p]) for p in (STUDY, EXAM)}                 # 전국 점수에는 안 보이는 서울과 그 외의 차이 (v47)
    print(f"\n{'서울 - 그 외 평균 오차 (%p)':<22}{'공부 04~15':>10}{'시험 16~25':>10}{'방향':>7}")
    for k, v in answers.items():
        g = {p: v[p][:, 1] / (1 - SEOUL_SHARE) for p in side}                                       # 서울 - 전국을 서울 - 그 외로
        ok = int((np.sign(g[EXAM]) == np.sign(side[EXAM])).sum())
        print(f"{k:<22}{error(g[STUDY], side[STUDY]):>10.2f}{error(g[EXAM], side[EXAM]):>10.2f}{ok:>6}/10")
    quick = lambda y: np.subtract(*paces(y, SEOUL_SHARE))                                           # 지난 분기에 서울이 그 외보다 더 오른 정도
    line = np.polyfit([quick(y) for y in STUDY], side[STUDY], 1)
    for k, f in {"차이 없다": lambda y: 0.0, "지난 분기 속도 차이 그대로": lambda y: 4 * quick(y), "공부로 맞춘 직선": lambda y: np.polyval(line, quick(y))}.items():
        print(f"{k:<22}{error([f(y) for y in STUDY], side[STUDY]):>10.2f}{error([f(y) for y in EXAM], side[EXAM]):>10.2f}")

    far = np.array([gap(y) for y in EXAM])
    print("\n새 시험지, 서울이 전국보다 더 오른 정도 2016~2025년 (한 번도 안 본 자료)")
    for k, v in answers.items():
        g = v[EXAM][:, 1]
        print(f"{k:<22}오차 {error(g, far):.2f}, 서울이 더 오를지 덜 오를지 {int((np.sign(g) == np.sign(far)).sum())}/10")
    print(f"{'차이 없다':<22}오차 {error(0, far):.2f}")
    print("\n해    실제  " + "  ".join(answers) + "  | 서울 차이: 실제  " + "  ".join(answers))
    for i, y in enumerate(EXAM):
        print(y, f"{real[EXAM][i]:+6.1f}", *(f"{v[EXAM][i, 0]:+6.1f}" for v in answers.values()), " | ", f"{far[i]:+6.1f}", *(f"{v[EXAM][i, 1]:+6.1f}" for v in answers.values()))
    model = answers["v32 조합"]                                       # 화면과 봉인이 쓰는 조합
    for p, span in ((STUDY, "2004~2015"), (EXAM, "2016~2025")):
        m, calm = error(model[p][:, 0], real[p]), error(0, real[p])
        verdict.true(f"1년 뒤 전국 집값 {span}: 오차 {m:.2f} < 안 변한다 {calm:.2f}", m < calm, "국제결제은행 집값. 아무것도 안 하는 예측보다는 나아야 한다")
    m, calm = error(model[EXAM][:, 1] / (1 - SEOUL_SHARE), side[EXAM]), error(0, side[EXAM])
    verdict.true(f"서울 - 그 외 2016~2025: 오차 {m:.2f} < 차이 없다 {calm:.2f}", m < calm, "한국부동산원")
    verdict.within("전국 집값 방향 2016~2025 (10번 중)", (np.sign(model[EXAM][:, 0]) == np.sign(real[EXAM])).sum(), 7, 10, "동전 던지기로 7번 넘게 맞힐 확률은 17%")
    verdict.done()
