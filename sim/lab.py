"""정책 실험실: 화면(web/lab.js)과 똑같은 실험을 파이썬으로 한다. 두 결과가 같은지 web/test.js가 확인한다.

정책을 바꾼 나라와 바꾸지 않은 나라(기준 세계)를 같은 시드로 짝지어 24개월 돌리고,
시드 30개의 중앙값과 80% 범위(10~90번째 백분위)를 낸다.

실행: python3 lab.py rate=2.25 ltv=0.4 coupon=20 auto=1 scenario=worry
      (쓰지 않은 값은 기준값. JSON으로 결과를 낸다)
"""
import json, sys
from dataclasses import replace
import numpy as np
from base import load
from korea import build, crowd, step

BASE = dict(rate=3.25, ltv=0.40, coupon=0.0, auto=True, scenario="none")   # 2026년 제도. 기준 세계의 정책
POLICIES = ("rate", "ltv", "coupon")                     # 화면에서 움직이는 정책. auto와 scenario는 두 세계가 같이 쓴다
SERIES = ("seoul", "rest", "jobless", "demand")
SEEDS = range(1, 31)


def world(homes, seed, c, months=24, rule=None):
    """정책 c로 나라 하나를 24개월 돌린다. 정책은 첫 달을 시작하기 전에 바꾼다. rule은 민감도 분석이 흔드는 행동 규칙."""
    w = build(homes, seed, None, rule, None)
    if not c["auto"]:
        w.policy = replace(w.policy, auto_rate=False)
    if c["scenario"] == "worry":                         # 경기가 나빠진다는 소문을 300집이 처음 듣는다
        w.worry[crowd(w.n, 300, seed)] = 0.9
    d = c["rate"] - BASE["rate"]                         # 기준금리를 바꾸고 중앙은행도 새 금리를 기준으로 삼는다
    w.rate += d
    w.loan_rate += d
    w.policy = replace(w.policy, start_rate=w.policy.start_rate + d, ltv=(c["ltv"], 0.7), coupon=c["coupon"])
    tenure, rank = w.tenure.copy(), w.rank.copy()
    for _ in range(months):
        step(w)
    worth = w.cash + w.deposit + w.value * w.price[w.region] - w.debt
    return dict(series={k: [x[k] for x in w.log] for k in SERIES}, spent=w.spent, worth=worth, tenure=tenure, rank=rank)


def band(a):
    return [float(np.quantile(a, p)) for p in (0.1, 0.5, 0.9)]


def summarize(base, pol):
    """같은 시드끼리 짝지은 차이. series는 달마다 [10%, 중앙값, 90%], groups는 24개월 뒤 집단별 영향."""
    out = {"series": {}, "groups": {}}
    for k in SERIES:
        b = np.array([r["series"][k] for r in base])
        p = np.array([r["series"][k] for r in pol])
        out["series"][k] = {name: [band(x[:, m]) for m in range(b.shape[1])] for name, x in (("base", b), ("policy", p), ("diff", p - b))}
    first = base[0]
    for name, key, n in (("quintile", "rank", 5), ("tenure", "tenure", 3)):
        rows = []
        for g in range(n):
            spend, worth = [], []
            for b, p in zip(base, pol):
                at = first[key] == g
                spend.append((p["spent"][at].sum() - b["spent"][at].sum()) / b["spent"][at].sum() * 100)
                worth.append((p["worth"][at] - b["worth"][at]).mean())
            rows.append({"spend": band(spend), "worth": band(worth), "homes": int(at.sum())})
        out["groups"][name] = rows
    return out


def experiment(homes, c, seeds=SEEDS, months=24):
    c = {**BASE, **c}
    base = {**c, **{k: BASE[k] for k in POLICIES}}
    return summarize([world(homes, s, base, months) for s in seeds], [world(homes, s, c, months) for s in seeds])


if __name__ == "__main__":
    c = {}
    for arg in sys.argv[1:]:
        k, v = arg.split("=")
        c[k] = v if k == "scenario" else bool(int(v)) if k == "auto" else float(v)
    if not sys.stdin.isatty() and not c:                 # test.js는 실험 목록을 표준입력으로 준다
        jobs = json.load(sys.stdin)
        homes = load()
        print(json.dumps([experiment(homes, j["c"], range(1, j["seeds"] + 1), j["months"]) for j in jobs]))
    else:
        print(json.dumps(experiment(load(), c)))
