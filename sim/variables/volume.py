"""한국부동산원 R-ONE A_2024_00552. 신고된 주택 매매 동(호)수, 전국과 서울."""
import csv
from functools import lru_cache
from pathlib import Path

import numpy as np

DATA = Path(__file__).resolve().parents[2] / "data" / "api" / "rone_house_trades.csv"


def month_key(ym):
    y, m = divmod(ym, 100)
    if not 1 <= m <= 12:
        raise ValueError(ym)
    return 12 * y + m - 1


@lru_cache(maxsize=1)
def read():
    result = {}
    with DATA.open(encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            key = month_key(int(row["ym"]))
            pair = np.array([int(row["seoul"]), int(row["rest"])])
            if key in result or min(pair) < 0 or pair.sum() != int(row["national"]):
                raise ValueError(f"주택 매매 월별 합계 또는 중복 오류 {row['ym']}")
            result[key] = pair
    return result


def windows(year, rows=None):
    """모형 시작은 전년 11월. 9월까지 공표 시차를 두고 같은 계절끼리 비교한다."""
    if rows is None:
        rows = read()
    end = month_key((year - 1) * 100 + 9)
    if end - 23 < min(rows):
        return None
    try:
        series = np.array([rows[m] for m in range(end - 23, end + 1)])
    except KeyError as e:
        raise ValueError(f"{year}년 거래량 입력 자료가 빠졌습니다") from e
    return series[:12].sum(axis=0), series[12:].sum(axis=0)


@lru_cache(maxsize=None)
def ratio(year):
    obs = windows(year)
    if obs is None:
        return np.ones(2)
    old, recent = obs
    return np.divide(recent, old, out=np.ones(2), where=old > 0)


def start(w):
    # 기존 분위기 변수 뒤에 한 번만 적용. 상승 기대와 거래량의 비례 관계는 추정 D.
    # 거래가 적은 하락장에서는 거래 감소를 회복 신호로 해석하지 않는다.
    factor = ratio(w.year)
    w.hope[:] = np.clip(np.where(w.hope > 0, w.hope * factor[w.region], w.hope), -1, 1)


def step(w):
    pass
