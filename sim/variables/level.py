"""가격 수준: 출발할 때 집값이 소득에 비해 비싼가, 싼가. 모형의 '평소'인 2025년을 1로 본다."""
from .answer import PRICE
from .income import per_home


def start(w):
    last = w.year - 1
    w.price[:] = (PRICE[last][3] / per_home(last)) / (PRICE[2025][3] / per_home(2025))


def step(w):
    pass
