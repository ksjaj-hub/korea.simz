"""쌍둥이 검사용: 화면용 엔진(web/engine.js)과 비교할 파이썬 결과를 JSON으로 내보낸다. web/test.js가 부른다."""
import json, sys
from dataclasses import replace
from base import load
from korea import build, crowd, step


def play(homes, seed, moves, months=24):
    """moves = [[몇 달 뒤, 종류, 값]]. 그 달을 시작하기 전에 적용한다."""
    w = build(homes, seed, None, None, None)
    for m in range(months):
        for when, kind, x in moves:
            if when != m:
                continue
            if kind in ("worry", "hope"):
                getattr(w, kind)[crowd(w.n, 300, seed)] = x
            elif kind == "rate":
                w.rate += x
                w.loan_rate += x
                w.policy = replace(w.policy, start_rate=w.policy.start_rate + x)
            elif kind == "ltv":
                w.policy = replace(w.policy, ltv=(x, 0.7))
            else:
                w.policy = replace(w.policy, coupon=x)
        step(w)
    return dict(log=w.log, cash=w.cash.tolist(), debt=w.debt.tolist(), tenure=w.tenure.tolist())


if __name__ == "__main__":
    homes = load()
    print(json.dumps([play(homes, seed, moves) for seed, moves in json.load(sys.stdin)]))
