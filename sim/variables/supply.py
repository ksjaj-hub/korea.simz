"""공급: 늘어난 집이 늘어난 가구보다 많으면 집이 남고, 적으면 모자란다."""
from base import OWN
from .people import HOME, HOUSEHOLD, count


def left(year):
    """그해 늘어난 집 - 늘어난 가구 (천)."""
    return (count(HOME, year) - count(HOME, year - 1)) - (count(HOUSEHOLD, year) - count(HOUSEHOLD, year - 1))


def start(w):
    owners = (w.tenure == OWN).mean() * count(HOUSEHOLD, w.year)
    w.extra[:] = (left(w.year) - left(2025)) / owners / 12          # 모형의 '평소'가 2025년이라 그해와의 차이만 쓴다


def step(w):
    pass
