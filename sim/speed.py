"""속도 비교: 같은 소문 규칙을 Mesa(한 명씩)와 표 계산(한꺼번에)으로 24달 돌린다. 그리고 나라 크기를 키워본다."""
import time
import numpy as np, mesa
import rumor
from base import load
from korea import build, run

homes = load()
w = build(homes, 1, None, None, ("worry", 0.9, np.arange(300)))
F, trust, start = w.friends, w.trust, w.worry.copy()


class Home(mesa.Agent):
    def __init__(self, model, i):
        super().__init__(model); self.i, self.worry = i, start[i]
    def talk(self):
        if abs(self.worry) >= 0.15 and self.random.random() < 0.7:
            o = self.model.homes[F[self.i, self.random.randrange(6)]]
            if abs(self.worry) > abs(o.worry):
                o.worry += (self.worry - o.worry) * 0.8 * trust[o.i]
    def fade(self):
        self.worry *= 0.9


class Town(mesa.Model):
    def __init__(self):
        super().__init__(); self.homes = [Home(self, i) for i in range(w.n)]
    def step(self):
        self.agents.do("talk"); self.agents.do("fade")


def best(f, k=5):
    t = []
    for _ in range(k):
        a = time.perf_counter(); f(); t.append(time.perf_counter() - a)
    return min(t)

def mesa_run():
    m = Town()
    for _ in range(24): m.step()
def table_run():
    b = start.copy()
    for w.month in range(1, 25): b = rumor.gossip(w, b, 1) * 0.9
a, b = best(mesa_run), best(table_run)
print(f"소문만: Mesa {a*1000:.0f}ms, 표 계산 {b*1000:.1f}ms → {a/b:.0f}배 빠름")
for k in (1, 10, 100):
    big = {c: np.tile(v, k) for c, v in homes.items()}
    t = time.perf_counter(); run(big, 24); t = time.perf_counter() - t
    print(f"나라 전체(집값·금리·정부·회사·학교) {len(big['income']):>7,}집 24개월: {t:.2f}초")
