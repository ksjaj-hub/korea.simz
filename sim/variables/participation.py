"""지역별 개인 매수와 주택 재고. 관측값과 참여 가정은 docs/participation.md 참조."""
import csv
from functools import lru_cache
from pathlib import Path

import numpy as np
from . import volume

DATA = Path(__file__).resolve().parents[2] / "data" / "api"


@lru_cache(maxsize=1)
def inputs():
    stocks, purchases = {}, {}
    with (DATA / "kosis_housing_stock.csv").open(encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            year = int(r["year"])
            national, seoul = int(r["national_stock"]), int(r["seoul_stock"])
            if year in stocks or not 0 < seoul < national:
                raise ValueError(f"지역별 주택 수 오류 {year}")
            stocks[year] = np.array([seoul, national - seoul])
    totals = volume.read()
    with (DATA / "rone_person_purchases.csv").open(encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            m = volume.month_key(int(r["ym"]))
            pair = np.array([int(r["seoul"]), int(r["rest"])])
            if (m in purchases or pair.sum() != int(r["national"]) or
                    np.any(pair < 0) or np.any(pair > totals[m])):
                raise ValueError(f"개인 매수 자료 오류 {r['ym']}")
            purchases[m] = pair
    return stocks, purchases


def window(year, stocks, purchases):
    # 전년 11월 모형 시작. 9월까지 12개월 매수와 공표 시차를 둔 3년 전 재고.
    end = volume.month_key((year - 1) * 100 + 9)
    if year - 3 < min(stocks) or end - 11 < min(purchases):
        return None
    try:
        return stocks[year - 3], sum(purchases[m] for m in range(end - 11, end + 1))
    except KeyError as e:
        raise ValueError(f"{year}년 주택 재고 또는 개인 매수 자료 누락") from e


@lru_cache(maxsize=None)
def turnover(year):
    obs = window(year, *inputs())
    if obs is None:
        return np.zeros(2)
    stock, bought = obs
    return bought / stock


def start(w):
    # 직전 1년 개인 매수 회전율만큼 탐색 수요가 소진된다고 추정(D).
    # 기존 수요 조정을 덮어쓰지 않는다. 서울, 서울 외 순이다.
    w.search_scale = getattr(w, "search_scale", 1.) * np.maximum(0., 1 - turnover(w.year))


def step(w):
    pass
