"""v34·v37·v42 확인: 회사가 떠안은 비용 → 고용·임금. 실험마다 경로를 껐을 때, 모든 회사 같게(v34, squeeze="even"), 업종별(v37)을
업종별 임금(v42)을 같은 시드로 비교하고, 업종마다 일자리가 어떻게 바뀌는지 본다 (코어 4개로 약 6분).

python3 squeeze_check.py
"""
from dataclasses import replace
from multiprocessing import Pool
import numpy as np
from base import load
import commodity, industry, korea, lab, oil, squeeze
import verdict

H = load()
SEEDS = range(1, 21)
CASES = [("탄소세 5만원", dict(ctax=50000.0)), ("탄소세 5만원 + 탄소배당", dict(ctax=50000.0, cback="equal")),
         ("전기요금 +10%", dict(elec=10.0)), ("유가 급등 (+30%, 상황)", dict(scenario="oil_up")), ("금속 급등 (+30%, 상황)", dict(scenario="metal_up"))]
MODES = (("  경로 없음 (v33)", "off", "off"), ("  └ 모든 회사 같게 (v34)", "even", "off"), ("  └ 업종별 일자리 (v37)", "2026", "off"), ("  └ + 업종별 임금 (v42)", "2026", "2026"))


def build(c, seed, mode, split="2026"):
    """lab.world처럼 정책·상황을 넣은 나라 (업종별 일자리를 보려고 직접 돌린다)."""
    w = korea.build(H, seed, None, None, None)
    sc = c.get("scenario", "none")
    if sc in oil.SCENARIOS:
        w.oil_mood = oil.SCENARIOS[sc]
    elif sc in commodity.SCENARIOS:
        commodity.scenario(w, sc)
    w.policy = replace(w.policy, squeeze=mode, split=split, ctax=c.get("ctax", 0.0), cback=c.get("cback", "none"), elec=c.get("elec", 0.0))
    if c.get("cback", "none") != "none":
        korea.retax(w)                                            # lab.world처럼 탄소배당은 평소 생활비를 다시 정한다
    return w


def one(args):
    c, seed, mode, split = args
    w = build(c, seed, mode, split)
    for _ in range(24):
        korea.step(w)
    d, u = [x["demand"] for x in w.log], [x["jobless"] for x in w.log]
    at = w.firm >= 0
    jobs = np.bincount(w.sector[w.firm[at]], minlength=7)                # 24번째 달 업종별 일하는 사람
    return [np.mean(d[:12]), np.mean(d[12:]), np.mean(u[:12]), np.mean(u[12:])], jobs


def diff(c, mode, split, pool):
    b = pool.map(one, [({}, s, mode, split) for s in SEEDS])
    p = pool.map(one, [(c, s, mode, split) for s in SEEDS])
    macro = np.median([np.subtract(y[0], x[0]) for x, y in zip(b, p)], 0)
    sector = np.median([(y[1] - x[1]) / x[1] * 100 for x, y in zip(b, p)], 0)
    return macro, sector


if __name__ == "__main__":
    print("회사가 떠안은 비용 → 고용·임금. 기준 세계와의 차이, 시드 20개 중앙값 (소비 %, 실업률 %p)")
    print(f"{'':<26}{'소비 1년':>8}{'2년째':>7}{'실업 1년':>8}{'2년째':>7} │ 24개월 뒤 업종별 일자리 % ({' · '.join(n[:4] for n in industry.NAMES)})")
    with Pool(4) as pool:
        for name, c in CASES:
            w = build(c, 1, "2026")
            for _ in range(12):
                korea.step(w)
            print(f"{name}: 떠안은 비용 {squeeze.absorbed(w):.1f}조/년 (인건비의 {w.sq * 100:.2f}%), 업종별 s % " + " ".join(f"{x * 100:.2f}" for x in w.sq_k)
                  + " │ 12번째 달 업종별 임금 % " + " ".join(f"{x * 100:+.3f}" for x in w.sq_wage_k))
            verdict.true(f"{name}: 떠안은 비용이 0보다 큼", squeeze.absorbed(w) > 0, "값에 다 못 얹은 몫")
            if "탄소세" in name:
                verdict.true(f"{name}: 제조업이 가장 많이 떠안음", np.argmax(w.sq_k) == industry.NAMES.index("제조업"), "배출 자료: 산업 부문이 가장 크고 거의 제조업")
            worst = []
            for label, mode, split in MODES:
                m, s = diff(c, mode, split, pool)
                worst.append(m[3])
                print(f"{label:<26}{m[0]:>+8.2f}{m[1]:>+7.2f}{m[2]:>+8.2f}{m[3]:>+7.2f} │ " + " ".join(f"{x:+.2f}" for x in s))
            verdict.true(f"{name}: 경로를 넣으면 2년째 실업률이 안 내림", worst[-1] >= worst[0], "비용을 떠안은 회사가 사람을 더 뽑지는 않는다")
    verdict.done()
