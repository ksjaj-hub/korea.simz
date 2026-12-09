"""가격 수준: 출발할 때 집값이 소득에 비해 비싼가, 싼가.

'평소'는 그해를 시작할 때까지 지난 10년(자료가 짧으면 있는 만큼)의 집값/소득 평균이다.
전에는 2025년을 평소로 봤는데, 2004년을 맞힐 때 2025년을 아는 셈이라 미래 정보였고
2004~2023년 내내 '비싸다'고 봐서 해마다 집값을 2~4% 깎았다 (공부 오차 5.68 → 2.87, 혼자 켤 때).
10년은 집값 한 바퀴쯤으로 정했다. 5년·20년도 공부 오차가 비슷했다 (sim/README.md 백테스트 결과).
"""
import numpy as np
from .answer import PRICE
from .income import per_home

WINDOW = 10                                                      # 몇 년 평균을 평소로 보나


def ratio(year):
    """그해 4분기 집값 / 가구당 소득."""
    return PRICE[year][3] / per_home(year)


def start(w):
    last = w.year - 1
    usual = np.mean([ratio(y) for y in range(max(min(PRICE), last - WINDOW + 1), last + 1)])
    w.price[:] = ratio(last) / usual


def step(w):
    pass
