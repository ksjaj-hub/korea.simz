"""분위기: 사람들은 지난 분기에 자기 지역(서울, 그 외) 집값이 오른 만큼 앞으로도 오를 거라고 기대하며 시작한다."""
import numpy as np
from .answer import pace, paces

REGION = True      # False면 v46까지처럼 모두가 전국 값 하나로 시작한다


def start(w):
    seoul = w.region == 0
    both = paces(w.year, seoul.mean()) if REGION else (pace(w.year),) * 2
    w.hope[:] = np.clip(w.rule.memory * np.where(seoul, *both), -1, 1)


def step(w):
    pass
