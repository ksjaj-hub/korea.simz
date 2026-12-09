"""숫자 찾기: 아무 사건이 없을 때 나라가 실제 평소 모습과 같아지도록 규칙 4개를 자동으로 맞춘다.
SciPy의 차분진화(여러 후보를 섞어 더 나은 후보를 만드는 방법)를 쓴다."""
import numpy as np
from scipy.optimize import differential_evolution
from base import Policy, Rule, load
from korea import run

homes = load()
SEEDS, MONTHS = range(1, 9), 24
TARGET = dict(jobless=2.8, seoul=100, rest=100, trades=72.6, own=0.0)     # 실업률, 집값 제자리, 연간 매매 72.6만 건(2025년), 서울 밖 자가율 제자리(v14)
# v11: 화면의 기준 세계와 같게 24개월, 중앙은행 켜고, 집값은 24개월 내내의 평균을 1%p 눈금으로 본다
# (v10까지는 36개월 중 마지막 12개월, 금리 고정, 3%p 눈금이라 처음 1년에 서울 집값이 1% 넘게 내려가도 몰랐다)
SCALE = dict(jobless=0.3, seoul=1, rest=1, trades=6, own=0.5)
# v14: 다주택자가 세 놓은 집을 팔고(자가율 +) 집주인이 갭투자로 사서(자가율 −) 서울 밖 자가율이 24개월 동안 제자리이도록 Rule.gap도 맞춘다.
# 서울은 토지거래허가구역으로 갭투자가 막혀 자가율이 조금씩 오른다(맞추지 않음)


def measure(x, seeds=SEEDS):
    rule = Rule(find=x[0], buy=(x[1], x[2]), sell=x[3], gap=x[4])
    rest = homes["region"] == 1
    start = (homes["tenure"][rest] == 0).mean() * 100
    worlds = [run(homes, MONTHS, s, Policy(), rule) for s in seeds]
    logs = [w.log for w in worlds]
    avg = lambda k, part: np.mean([[m[k] for m in l[part]] for l in logs])
    tail = slice(-12, None)
    return dict(jobless=avg("jobless", tail), seoul=avg("seoul", slice(None)), rest=avg("rest", slice(None)), trades=avg("trades", slice(None)) * 12,
                own=float(np.mean([(w.tenure[rest] == 0).mean() * 100 - start for w in worlds])))


def miss(x):
    m = measure(x)
    return sum(((m[k] - TARGET[k]) / SCALE[k]) ** 2 for k in TARGET)


if __name__ == "__main__":
    out = differential_evolution(miss, [(0.05, 0.5), (0.002, 0.3), (0.002, 0.15), (0.001, 0.015), (0.0, 0.03)], seed=1, maxiter=25, popsize=8, tol=0.01, workers=-1, updating="deferred")
    print("찾은 값 find, buy(서울), buy(그 외), sell, gap:", out.x.round(4).tolist(), "남은 차이:", round(out.fun, 3))
    for name, seeds in (("맞출 때 쓴 나라 8개", SEEDS), ("처음 보는 나라 30개", range(101, 131))):
        print(name, {k: round(float(v), 2) for k, v in measure(out.x, seeds).items()}, "목표", TARGET)
