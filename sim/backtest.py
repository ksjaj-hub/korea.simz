"""백테스트: 매년 실제 한국에서 다시 출발해 1년 뒤 집값을 맞힌다. 변수를 켜고 꺼서 무엇이 도움이 되는지 본다.
변수 고르기는 2004~2015년으로만 하고, 고른 다음에 시험을 본다."""
from itertools import combinations
import sys
import numpy as np
from base import Policy, Rule, load
from korea import run
from variables import ALL
from variables.answer import gap, grew, pace

STUDY, EXAM = range(2004, 2016), range(2016, 2026)
FRESH = range(101, 131)                                          # 고를 때 쓰지 않은 나라 30개
homes = load()
SEOUL_SHARE = float((homes["region"] == 0).mean())


def guess(year, names, seeds, variables=ALL, sample=None):
    """켠 변수로 1년을 돌린 (전국 집값 변화율, 서울 - 전국 차이). 나라 여러 개의 평균 (%)."""
    sample = homes if sample is None else sample
    on = [variables[n] for n in names]
    out = []
    for s in seeds:
        w = run(sample, 12, s, Policy(auto_rate=False), Rule(), year=year, outside=on)
        begin = run(sample, 0, s, Policy(auto_rate=False), Rule(), year=year, outside=on).price
        out.append(w.price * w.unit / begin - 1)
    seoul, rest = np.mean(out, 0) * 100
    korea = SEOUL_SHARE * seoul + (1 - SEOUL_SHARE) * rest
    return korea, seoul - korea


def table(names, years, seeds):
    return np.array([guess(y, names, seeds) for y in years])


def error(a, b):
    return float(np.abs(np.asarray(a) - b).mean())


def v32_year(year, historical=False, trades=False, participation=False, buyers=False):
    """v32에서 이미 고른 조합을 고정한다. 전체 탐색의 변수 목록은 건드리지 않는다."""
    from variables import pipeline
    names = ("금리", "대출규제", "가격수준", "분위기", "공급예정")
    sample = homes
    if historical:
        from renewal_risk import loan_homes, normal_demand
        sample = loan_homes(homes, align=False)
        sample["search_scale"] = normal_demand(homes, year) / normal_demand(sample, year)
    variables = {**ALL, "공급예정": pipeline}
    if trades:
        from variables import volume
        variables["거래량"] = volume
        names += ("거래량",)
    if participation:
        from variables import participation as market
        variables["매수참여"] = market
        names += ("매수참여",)
    if buyers:
        from variables import buyers as purpose
        variables["매수목적"] = purpose
        names += ("매수목적",)
    return guess(year, names, FRESH, variables, sample)


def base_term_homes(sample):
    """기본 자산과 매수 참여율을 보존하고 실제 모형의 보증금 한도에서 대출을 나눈다."""
    import loans
    result = loans.split(dict(sample, survey_deposit=run(sample, 0).deposit))
    del result["survey_deposit"]
    return dict(result, contract_terms=np.array(True))


def init_homes(mode):
    global homes
    if mode in ("default", "historical"):
        return
    if mode == "base_terms":
        homes = base_term_homes(homes)
        return
    from renewal_risk import survey_homes, loan_homes
    homes = survey_homes(homes) if mode == "survey" else loan_homes(homes, align=mode in ("aligned", "terms"))
    if mode == "terms":
        homes["contract_terms"] = np.array(True)


def score_v32(mode="default", trades=False, participation=False, buyers=False):
    from multiprocessing import Pool
    years = [*STUDY, *EXAM]
    from functools import partial
    calculate = partial(v32_year, historical=mode == "historical", trades=trades, participation=participation, buyers=buyers)
    with Pool(3, initializer=init_homes, initargs=(mode,)) as pool:
        pred = []
        for year, (national, _) in zip(years, pool.imap(calculate, years)):
            pred.append(national)
            print(f"{year} 실제 {grew(year):+.6f} 모형 {national:+.6f}", flush=True)
    real = np.array([grew(y) for y in years])
    diff = np.abs(pred - real)
    n = len(STUDY)
    if participation or buyers:
        print(f"2021년 제외 21년 {diff[np.array(years) != 2021].mean():.6f}%p")
    print(f"v32 고정 조합, 시드 101~130. 공부 {diff[:n].mean():.6f}, 시험 {diff[n:].mean():.6f}, 22년 {diff.mean():.6f}%p")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--v32"]:
        import argparse
        parser = argparse.ArgumentParser()
        parser.add_argument("--v32", action="store_true")
        parser.add_argument("--homes", choices=("default", "survey", "split", "aligned", "historical", "terms", "base_terms"), default="default")
        parser.add_argument("--trades", action="store_true", help="전년 9월까지의 지역별 주택 매매 건수 반영")
        parser.add_argument("--participation", action="store_true", help="지역별 주택 재고와 개인 매수로 탐색 참여율 조정")
        parser.add_argument("--buyers", action="store_true", help="생애최초·재진입·갈아타기·투자 구분")
        args = parser.parse_args()
        mode = args.homes
        if args.trades:
            print("지역별 매매 거래량 적용", flush=True)
        if mode != "default":
            print("가구 자료", mode, flush=True)
        if args.participation:
            print("지역별 매수 참여율 적용", flush=True)
        if args.buyers:
            print("매수 목적 분리", flush=True)
        score_v32(mode, args.trades, args.participation, args.buyers)
        sys.exit()
    real = {p: np.array([grew(y) for y in p]) for p in (STUDY, EXAM)}
    sets = [c for k in range(len(ALL) + 1) for c in combinations(ALL, k)]
    from multiprocessing import Pool                             # 조합마다 따로 계산해 코어 여러 개에 나눈다 (결과는 같다)
    with Pool() as pool:
        study = dict(zip(sets, pool.starmap(table, [(c, STUDY, range(1, 9)) for c in sets])))
        study = {c: error(v[:, 0], real[STUDY]) for c, v in study.items()}
        best = min(study, key=study.get)
        exam = dict(zip(sets, pool.starmap(table, [(c, EXAM, range(1, 9)) for c in sets])))   # 고른 뒤에 확인만 한다
        exam = {c: error(v[:, 0], real[EXAM]) for c, v in exam.items()}

    print("변수를 켜면 전국 집값 오차가 얼마나 변하나 (%p, 빼기면 도움. 괄호는 32가지 조합 중 도움 된 수)")
    for n in ALL:
        diff = lambda e: [e[tuple(x for x in ALL if x in c or x == n)] - e[c] for c in sets if n not in c]
        print(f"  {n:<8}" + "   ".join(f"{t} {np.mean(diff(e)):+5.2f} ({sum(x < 0 for x in diff(e))})" for t, e in (("공부", study), ("시험", exam))))
    print("고른 변수:", ", ".join(best) or "없음", f"(오차 {study[best]:.2f})")

    pick = {"금리만 (지난번)": ("금리",), "고른 변수": best, "변수 전부": tuple(ALL)}
    with Pool() as pool:
        got = pool.starmap(table, [(v, p, FRESH) for v in pick.values() for p in (STUDY, EXAM)])
    answers = {k: {p: got[2 * i + j] for j, p in enumerate((STUDY, EXAM))} for i, k in enumerate(pick)}
    print(f"\n{'전국 집값 평균 오차 (%p)':<22}{'공부 04~15':>10}{'시험 16~25':>10}{'방향':>7}")
    for k, v in answers.items():
        ok = int((np.sign(v[EXAM][:, 0]) == np.sign(real[EXAM])).sum())
        print(f"{k:<22}{error(v[STUDY][:, 0], real[STUDY]):>10.2f}{error(v[EXAM][:, 0], real[EXAM]):>10.2f}{ok:>6}/10")
    for k, f in {"안 변한다": lambda y: 0.0, "늘 평균만큼 오른다": lambda y: real[STUDY].mean(), "지난 분기 속도 그대로": lambda y: 4 * pace(y)}.items():
        print(f"{k:<22}{error([f(y) for y in STUDY], real[STUDY]):>10.2f}{error([f(y) for y in EXAM], real[EXAM]):>10.2f}")

    far = np.array([gap(y) for y in EXAM])
    print("\n새 시험지, 서울이 전국보다 더 오른 정도 2016~2025년 (한 번도 안 본 자료)")
    for k, v in answers.items():
        g = v[EXAM][:, 1]
        print(f"{k:<22}오차 {error(g, far):.2f}, 서울이 더 오를지 덜 오를지 {int((np.sign(g) == np.sign(far)).sum())}/10")
    print(f"{'차이 없다':<22}오차 {error(0, far):.2f}")
    print("\n해    실제  " + "  ".join(answers) + "  | 서울 차이: 실제  " + "  ".join(answers))
    for i, y in enumerate(EXAM):
        print(y, f"{real[EXAM][i]:+6.1f}", *(f"{v[EXAM][i, 0]:+6.1f}" for v in answers.values()), " | ", f"{far[i]:+6.1f}", *(f"{v[EXAM][i, 1]:+6.1f}" for v in answers.values()))
