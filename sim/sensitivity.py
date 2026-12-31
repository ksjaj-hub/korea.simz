"""민감도 분석: 가정한 행동 규칙(D등급)을 하나씩 흔들어 결과가 얼마나 바뀌는지 본다.

모리스(Morris) 방법: 값 공간을 계단처럼 걸으며 한 번에 하나씩 바꾸고, 바뀐 만큼의 결과 차이(기본 효과)를 모은다.
mu* = 기본 효과 절댓값의 평균(얼마나 중요한가), sigma = 표준편차(다른 값과 얽히거나 곧지 않은가).
효과는 '그 값을 범위 끝에서 끝까지 바꿨을 때' 결과가 움직이는 크기로 맞춰 적는다.
시드는 맞추기(tune.py, 1~8)와 화면(1~30)에 쓰지 않은 101~108을 쓴다.

실행: python3 sensitivity.py [궤적 수, 기본 20]   (코어 4개로 약 35분, 2만 2,500집)
"""
import sys
from dataclasses import replace
from multiprocessing import Pool
import numpy as np
from base import Rule, load, dice
from lab import BASE26 as BASE, world

# 이름: (아래, 위). 가운데 근처가 지금 값. find, buy, sell은 다른 값을 바꾸면 다시 맞추는(C) 값이라 뺀다
RANGE = {"pull": (1.5, 4.5), "push": (1.0, 3.0), "hope": (1.25, 3.75), "fear": (0.75, 2.25), "rate": (0.05, 0.3), "price": (0.5, 1.5),
         "typical": (0.15, 0.5), "cut": (0.02, 0.15), "richer": (0.0, 0.1), "jeonse": (0.5, 0.9), "talk": (0.4, 1.0), "spread": (0.4, 1.0),
         "forget": (0.8, 0.97), "calm": (0.7, 0.9), "news": (1.0, 3.0), "quit": (0.003, 0.009), "react_boom": (0.25, 0.75), "react_house": (0.05, 0.15)}
NAMES = list(RANGE)
SEEDS = range(101, 109)
LEVELS = 4
OUT = ("LTV 40→70% 서울 집값(%)", "금리 +1%p 집값(%, 서울·그 외 평균)", "쿠폰 20만원 실업률 최대 완화(%p)", "기준 세계 서울 집값 24개월 변화(%)")
homes = load()


def rule_of(x):
    v = {n: lo + (hi - lo) * t for n, (lo, hi), t in zip(NAMES, RANGE.values(), x)}
    return replace(Rule(), **{k: v[k] for k in NAMES if not k.startswith("react")}, react=(v["react_boom"], v["react_house"]))


def outputs(x):
    """값 묶음 하나로 네 가지 결과를 낸다. 같은 시드끼리 짝지은 차이의 평균."""
    r, y = rule_of(x), []
    for s in SEEDS:
        run = lambda **c: world(homes, s, {**BASE, **c}, 24, r)["series"]
        on, off, worry = run(), run(auto=False), run(scenario="worry")
        ltv, up, help_ = run(ltv=0.7), run(rate=BASE["rate"] + 1, auto=False), run(scenario="worry", coupon=20)
        y.append([ltv["seoul"][-1] - on["seoul"][-1],
                  (up["seoul"][-1] - off["seoul"][-1] + up["rest"][-1] - off["rest"][-1]) / 2,
                  max(a - b for a, b in zip(worry["jobless"], help_["jobless"])),
                  off["seoul"][-1] - 100])
    return np.mean(y, 0)


def trajectories(n):
    """궤적마다 시작점을 고르고, 값을 하나씩 한 칸(범위의 2/3)만큼 옮긴다."""
    step = LEVELS / (2 * (LEVELS - 1))
    out = []
    for t in range(n):
        d = lambda what: dice(2026, t, what, np.arange(len(NAMES)))
        start = np.floor(d(1) * (LEVELS // 2)) / (LEVELS - 1)            # 0 또는 1/3에서 출발해야 한 칸 올려도 범위 안
        sign = np.where(d(2) < 0.5, 1, -1)
        x = np.where(sign > 0, start, start + step)
        order = np.argsort(d(3))
        pts = [x.copy()]
        for i in order:
            x[i] += sign[i] * step
            pts.append(x.copy())
        out.append((order, sign * step, pts))
    return out


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    trs = trajectories(n)
    with Pool() as pool:
        ys = pool.map(outputs, [p for _, _, pts in trs for p in pts])
    k = len(NAMES)
    effects = np.zeros((n, k, len(OUT)))
    for t, (order, delta, _) in enumerate(trs):
        y = ys[t * (k + 1):(t + 1) * (k + 1)]
        for j, i in enumerate(order):
            effects[t, i] = (y[j + 1] - y[j]) / delta[i]                 # 범위 끝에서 끝까지로 맞춘 기본 효과
    mu, sigma = np.abs(effects).mean(0), effects.std(0)
    now = {**{n: getattr(Rule(), n) for n in NAMES if not n.startswith("react")}, "react_boom": Rule().react[0], "react_house": Rule().react[1]}
    center = outputs(np.array([(now[n] - lo) / (hi - lo) for n, (lo, hi) in RANGE.items()]))   # 지금 값에서의 결과
    score = (mu / mu.max(0)).mean(1)                                     # 결과마다 가장 큰 값을 1로 두고 평균
    print(f"모리스 민감도 분석: 값 {k}개, 궤적 {n}개, 시드 {len(SEEDS)}개 평균. 지금 값에서의 결과: " + ", ".join(f"{o} {v:+.2f}" for o, v in zip(OUT, center)))
    print("mu* = 값을 범위 끝에서 끝까지 바꿨을 때 결과가 움직이는 평균 크기, ( ) 안은 sigma")
    print(f"{'순위':<4}{'값':<12}{'범위':<14}" + "".join(f"{o[:14]:>22}" for o in OUT) + f"{'종합':>8}")
    for rank, i in enumerate(np.argsort(-score), 1):
        lo, hi = RANGE[NAMES[i]]
        print(f"{rank:<4}{NAMES[i]:<12}{f'{lo:g}~{hi:g}':<14}" + "".join(f"{mu[i, o]:>13.2f} ({sigma[i, o]:5.2f})" for o in range(len(OUT))) + f"{score[i]:>8.2f}")
