"""분위기: 사람들은 지난 분기에 집값이 오른 만큼 앞으로도 오를 거라고 기대하며 시작한다."""
import numpy as np
from .answer import pace


def start(w):
    w.hope[:] = np.clip(w.rule.memory * pace(w.year), -1, 1)


def step(w):
    pass
