"""학교: 부모가 소득과 옆집을 보고 학원비를 정하고, 그 차이가 아이에게 쌓인다."""
import numpy as np
from base import OLD, dice
import education


def setup(w):
    can = np.where(w.age < OLD, np.array([0, 0, 1, 2])[w.size], 0)
    order = np.argsort(dice(7, 0, 130, w.ids))
    students = round(502 * w.n / 2249.5)                         # 초중고생 502만 명 (2025년)
    w.kids = np.zeros(w.n, int)
    w.kids[order] = np.where(np.cumsum(can[order]) <= students, can[order], 0)
    pay = w.income / 12
    t = np.clip((pay - 300) / 500, 0, 1)                         # 월소득 300만 미만 19.2만, 800만 이상 66.2만
    has, lo, hi = w.kids > 0, 0.05, 5.0
    for _ in range(40):                                          # 전체 평균 45.8만원이 되도록 중간 소득의 곡선을 맞춘다
        mid = (lo + hi) / 2
        fee = 19.2 + 47.0 * t ** mid
        lo, hi = (mid, hi) if np.average(fee[has], weights=w.kids[has]) > 45.8 else (lo, mid)
    w.fee_usual = fee * w.kids
    w.fee = w.fee_usual.copy()
    w.learn = np.zeros(w.n)                                      # 아이에게 쌓인 학원비 (만원)
    education.setup(w)                                           # 학원비 세액공제·교육 바우처 (v29)


def step(w):
    ratio = np.divide(w.fee, w.fee_usual, out=np.ones(w.n), where=w.kids > 0)
    around = ratio[w.friends].mean(1)                            # 친구 집이 늘리면 나도 늘린다
    want = w.fee_usual * (1 - 0.4 * np.maximum(w.worry, 0)) * np.where(w.jobless, 0.5, 1) * (0.8 + 0.2 * around)
    w.fee = 0.8 * w.fee + 0.2 * want
    education.step(w)                                            # 바우처·연말정산 환급 (v29)
