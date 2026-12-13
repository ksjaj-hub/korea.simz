"""v34 확인: 회사가 떠안은 비용 → 고용·임금. 실험마다 v34 경로를 껐을 때와 켰을 때를 같은 시드로 비교한다 (코어 4개로 약 2분).

python3 squeeze_check.py
"""
from multiprocessing import Pool
import numpy as np
from base import load
import korea, lab, squeeze

H = load()
ON = squeeze.on
SEEDS = range(1, 21)
CASES = [("탄소세 5만원", dict(ctax=50000.0)), ("탄소세 5만원 + 탄소배당", dict(ctax=50000.0, cback="equal")),
         ("전기요금 +10%", dict(elec=10.0)), ("유가 급등 (+30%, 상황)", dict(scenario="oil_up")), ("금속 급등 (+30%, 상황)", dict(scenario="metal_up"))]


def one(args):
    c, seed, path = args
    squeeze.on = ON if path else (lambda w: False)               # 끄면 Policy.squeeze="off"와 같다 (일꾼 프로세스를 다시 쓰므로 매번 정한다)
    r = lab.world(H, seed, {**lab.BASE, **c})
    s = r["series"]
    return [np.mean(s["demand"][:12]), np.mean(s["demand"][12:]), np.mean(s["jobless"][:12]), np.mean(s["jobless"][12:])]


def diff(c, path, pool):
    b = np.array(pool.map(one, [({}, s, path) for s in SEEDS]))  # 정책도 상황도 '아무것도 안 바꾼 2026년'과 견준다
    p = np.array(pool.map(one, [(c, s, path) for s in SEEDS]))
    return np.median(p - b, 0)


def size(c):
    w = korea.build(H, 1, None, None, None)
    if "scenario" in c:
        import commodity, oil
        if c["scenario"] in oil.SCENARIOS:
            w.oil_mood = oil.SCENARIOS[c["scenario"]]
        else:
            commodity.scenario(w, c["scenario"])
    else:
        from dataclasses import replace
        w.policy = replace(w.policy, ctax=c.get("ctax", 0.0), cback=c.get("cback", "none"), elec=c.get("elec", 0.0))
    for _ in range(12):
        korea.step(w)
    return squeeze.absorbed(w), w.sq * 100, w.sq_wage * 100, (squeeze.jobs(w) - 1) * 100


if __name__ == "__main__":
    print("회사가 떠안은 비용 → 고용·임금 (v34). 기준 세계와의 차이, 시드 20개 중앙값")
    print(f"{'':<24}{'떠안은 비용':>9}{'임금':>8}{'필요 인원':>8} │ {'소비 1년':>7}{'2년째':>7}{'실업 1년':>8}{'2년째':>7}")
    with Pool(4) as pool:
        for name, c in CASES:
            a, s, wage, jobs = size(c)
            for path in (False, True):
                d = diff(c, path, pool)
                head = f"{a:>6.1f}조({s:.2f}%){wage:>+7.3f}%{jobs:>+7.2f}%" if path else " " * 32
                print(f"{(name if not path else '  └ v34 켬'):<24}{head} │ {d[0]:>+7.2f}{d[1]:>+7.2f}{d[2]:>+8.2f}{d[3]:>+7.2f}")
    print("떠안은 비용: 12번째 달, 조/년 (회사 인건비 1,360조 대비 %). 임금·필요 인원: 12번째 달 v34가 바꾼 몫")
