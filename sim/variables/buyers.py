"""매수 목적별 거래 실험. 건수는 모형 가구, 가격과 신규 주담대는 만 원."""
from dataclasses import replace

import numpy as np

from .calendar_ import when
import housing
import stocks

FIRST, RETURN, MOVE, INVEST = range(4)
LABELS = ("생애최초", "재진입", "갈아타기", "투자")


def start(w):
    w.buy_count = np.zeros((2, 4), dtype=int)
    w.buy_value = np.zeros((2, 4))
    w.buy_loan = np.zeros((2, 4))
    w.bought = np.zeros(w.n, dtype=bool)
    w.limit_gap = w.policy.gap_ban
    step(w)


def step(w):
    w.bought.fill(False)
    # 서울 전역 지정 이전의 일부 지역 규제는 두 지역 모형에서 구분할 수 없다.
    if w.year is not None:
        w.policy = replace(w.policy, gap_ban=w.limit_gap and when(w.year, w.month) >= 202510)


def record(w, i, k, purpose, price, loan):
    if w.bought[i]:
        raise ValueError("한 가구의 같은 달 중복 매수")
    w.bought[i] = True
    w.buy_count[k, purpose] += 1
    w.buy_value[k, purpose] += price
    w.buy_loan[k, purpose] += loan


def replace_home(w, k, candidates, seller, worth, kind, sold):
    """직접 매도한 가구가 잔여 매물로 한 번 갈아탄다. 매도 직후 장부를 써서 종전 대출을 중복 차감하지 않는다."""
    remaining = np.flatnonzero(~sold & (kind == 0))
    if not candidates or not len(remaining):
        return 0
    buyer = np.asarray(candidates)
    power, debt = housing.purchase_budget(w, buyer, k)
    free = np.ones(len(buyer), bool)
    for x in remaining:
        s, v = seller[x], worth[x]
        # 생애최초 우대 없이 새 집의 가격과 잔존 부채로 심사한다.
        limit = housing.loan_limit(w, w.income[buyer], debt, v, k, False)
        ok = np.flatnonzero(free & (power + limit >= v) & (w.lord[buyer] != s))
        if not len(ok):
            continue
        j = ok[np.argmin(power[ok] + limit[ok])]
        i = buyer[j]
        loan = max(0., v - power[j])
        housing.swap(w, i, s, v, loan)
        stocks.cover(w, i)
        record(w, i, k, MOVE, v, loan)
        sold[x], free[j] = True, False
    # 기존 매물은 이미 공급에 포함됐다. 성사된 후속 매수만 한 번 반영한다.
    return int((~free).sum())
