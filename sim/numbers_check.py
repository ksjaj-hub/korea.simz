"""v48~v55 확인: 논문·통계로 바꾼 숫자(Policy.numbers)를 모두 껐을 때(v45), v49의 셋만 껐을 때(v48), v49의 셋까지 켰을 때(v49), 은행의 대출 조임(Policy.credit)까지 켰을 때(v50), 최저임금에 줄어드는 일자리(labor.ELAST)까지 바꿨을 때(v51), 줄어드는 근로시간(labor.HOURLOSS)까지 넣었을 때(v52), 큰 불황에 줄어드는 투자(Policy.invest)까지 넣었을 때(v54), 매출이 늘면 더 뽑는 회사(Policy.hire)까지 넣었을 때(v55) 같은 실험의 답을 나란히 낸다.
기준 세계와의 차이, 시드 8개 평균. 실행: python3 numbers_check.py (코어 4개로 약 2분)
python3 numbers_check.py range: 새 숫자를 하나씩 폭의 양 끝으로 옮겨, 시드 폭과 숫자 폭을 따로 낸다 (약 16분)"""
import contextlib, functools, sys
from multiprocessing import Pool
from unittest import mock
import numpy as np
import korea, lab
from base import Policy, Rule, load

homes = load()
SEEDS = range(1, 9)
MODES = (("v45", dict(numbers="off", credit="off", invest="off", hire="off")), ("v48", dict(numbers="v48", credit="off", invest="off", hire="off")), ("v49", dict(numbers="v50", credit="off", invest="off", hire="off")), ("v50", dict(numbers="v50", invest="off", hire="off")), ("v51", dict(numbers="v51", invest="off", hire="off")), ("v52", dict(invest="off", hire="off")), ("v54", dict(hire="off")), ("v55", {}))
CASES = {                                                         # 이름: (기준에도 넣는 것, 정책)
    "금리 +1%p (고정)": (dict(auto=False), dict(rate=4.25)), "소득세 +1%p": ({}, dict(tax_shift=0.01)), "국민연금 13%": ({}, dict(pension=0.13)),
    "부가세 12%": ({}, dict(vat=0.12)), "재산세 2배": ({}, dict(prop_x=2.0)), "탄소세 5만원": ({}, dict(ctax=50000.0)), "최저임금 12,000원": ({}, dict(min_wage=1.2)),
    "서울 LTV 70%": ({}, dict(ltv=0.7)), "경기 걱정": ({}, dict(scenario="worry")), "경기 걱정에 쿠폰 20만": (dict(scenario="worry"), dict(coupon=20.0)),
    "수출 급감": ({}, dict(scenario="export")), "반도체 불황": ({}, dict(scenario="chip")), "수출 급증": ({}, dict(scenario="export_up")), "반도체 호황": ({}, dict(scenario="chip_up")), "유가 +30%": ({}, dict(scenario="oil_up"))}
SHOW = (("소비 1년%", "demand", 12), ("소비 2년%", "demand", 24), ("실업 2년%p", "jobless", 24), ("물가 1년%p", "cpi", 12),
        ("서울집값 2년%", "seoul", 24), ("코스피 1년%", "kospi", 12), ("살림 2년 조", "fiscal", 24))
RANGE = (("Rule", "cut", 0.02, 0.15), ("Rule", "calm", 0.7, 0.9), ("korea", "ADJUST", 0.42, 0.8), ("korea", "MW_ADJUST", 0.0, 1.0), ("korea", "HOLD_CUT", 0.0, 0.48), ("korea", "LOST", 0.87, 0.93), ("korea", "MPC_Y", 0.1, 0.48),
         ("self_emp", "SEEN_U", 0.13, 0.44), ("money", "PHI", 0.0, 3.0), ("money", "KAPPA", 0.06, 0.54), ("stocks", "EPS", 0.3, 0.7),
         ("labor", "SPILL", 1.1, 1.4), ("labor", "NONCOMPLY", 0.5, 0.85), ("labor", "SHIFT", 0.56, 1.0),
         ("labor", ("PASS", "BACK"), (0.1, 0.33), (0.33, 1.0)), ("korea", "PREC", 0.7, 2.9), ("labor", "ELAST", 0.0, 0.6), ("labor", "HOURLOSS", 0.0, 0.6),
         ("credit", "LEND", 1.5, 3.2), ("credit", "SPEND", 0.05, 0.28), ("money", "SLUMP", 0.8, 2.9), ("company", "HIRE", 0.0, 0.75), ("industry", "CHIP_JOB", 0.2, 0.5))    # 숫자의 폭: 있는 파일, 이름, 낮은 끝, 높은 끝 (docs/model_spec.md 6장)
# PASS와 BACK은 같은 일(인건비를 값에 얹기)의 두 얼굴이라 같이 옮긴다


def key(c):
    return tuple(sorted(c.items()))


def moved(place, name, value):
    """이 안에서만 숫자 하나를 바꾼다. 이름과 값이 묶음이면 같이 바꾼다."""
    if place == "Rule":
        return mock.patch.object(korea, "Rule", functools.partial(Rule, **{name: value}))
    return mock.patch.multiple(sys.modules[place], **(dict(zip(name, value)) if isinstance(name, tuple) else {name: value}))


def one(args):
    c, mode, seed, *change = args
    korea.Policy = functools.partial(Policy, **dict(mode))        # lab.world가 만드는 기본 정책의 스위치만 바꾼다
    with moved(*change) if change else contextlib.nullcontext():
        s = lab.world(homes, seed, {**lab.BASE26, **dict(c)})["series"]
    return [s[k][m - 1] for _, k, m in SHOW]                      # 첫 칸이 한 달 뒤


def spans():
    """실험마다: 평균, 시드 폭(8개의 최소~최대), 숫자 폭(RANGE의 23가지를 하나씩 폭의 양 끝으로 옮긴 46개 평균의 최소~최대)과 그 끝을 만든 숫자."""
    changes = [()] + [(place, name, v) for place, name, *ends in RANGE for v in ends]
    worlds = list(dict.fromkeys(key(c) for b, p in CASES.values() for c in (b, {**b, **p})))
    with Pool(4) as pool:
        got = np.array(pool.map(one, [(c, (), s, *x) for x in changes for c in worlds for s in SEEDS], chunksize=4)).reshape(len(changes), len(worlds), len(SEEDS), -1)
    for title, (b, p) in CASES.items():
        d = got[:, worlds.index(key({**b, **p}))] - got[:, worlds.index(key(b))]
        print(title)
        for i, (name, _, _) in enumerate(SHOW):
            m = d[:, :, i].mean(1)
            lo, hi = m.argmin(), m.argmax()
            print(f"  {name:<12}{m[0]:+8.2f}   시드 폭 {d[0, :, i].min():+.2f} ~ {d[0, :, i].max():+.2f}   숫자 폭 {m[lo]:+.2f} ({' '.join(map(str, changes[lo][1:]))}) ~ {m[hi]:+.2f} ({' '.join(map(str, changes[hi][1:]))})")


if __name__ == "__main__":
    if sys.argv[1:] == ["range"]:
        sys.exit(spans())
    need = list(dict.fromkeys((key(c), key(mode)) for b, p in CASES.values() for c in (b, {**b, **p}) for _, mode in MODES))
    with Pool(4) as pool:
        got = np.array(pool.map(one, [(c, mode, s) for c, mode in need for s in SEEDS], chunksize=1)).reshape(len(need), len(SEEDS), -1)
    got = dict(zip(need, got))
    print("기준 세계      " + "  ".join(f"{n}" for n, _, _ in SHOW))
    for name, mode in MODES:
        print(f"  {name}        " + "  ".join(f"{v:>{len(n) + 2}.2f}" for v, (n, _, _) in zip(got[key({}), key(mode)].mean(0), SHOW)))
    print("\n정책·상황 하나만 바꿨을 때 차이")
    for title, (b, p) in CASES.items():
        for name, mode in MODES:
            d = (got[key({**b, **p}), key(mode)] - got[key(b), key(mode)]).mean(0)
            print(f"  {title if name == 'v45' else '':<16}{name}  " + "  ".join(f"{n} {v:+.2f}" for v, (n, _, _) in zip(d, SHOW)))
