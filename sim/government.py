"""정부: 세금을 걷고, 일을 잃거나 가난한 집을 돕고, 불황이면 쿠폰을 준다."""
import numpy as np

FLOOR = np.array([82.1, 134.4, 171.5, 207.8])                    # 생계급여 월 기준 (2026년, 1~4인)


def setup(w):
    w.people = np.array([1, 2, 3, 4])[w.size]
    w.floor = FLOOR[w.size]


def step(w):
    tax = w.earn * w.tax_rate                                    # 세금·보험료 비율은 tax.py가 집마다 정한다
    help_ = np.zeros(w.n)
    if w.policy.benefit:                                         # 실업급여: 소득의 60%, 하루 최대 6만8100원, 6개월로 단순화
        help_ = np.where(w.jobless & (w.off <= 6), np.minimum(w.income / 12 * 0.6, 6.81 * 30), 0)
    poor = w.jobless & (w.cash < 1000)                           # 생계급여: 일도 저축도 없는 집의 소득을 최저선까지 채운다
    help_ = np.where(poor, np.maximum(help_, w.floor), help_)
    w.coupon = np.zeros(w.n)
    if w.policy.coupon and w.month % 3 == 0 and w.demand < w.normal - 0.02:
        w.coupon = w.policy.coupon * w.people
        help_ = help_ + w.coupon
    w.net = w.earn - tax + help_
    w.treasury += tax.sum() - help_.sum()
    w.spent_help = float(help_.sum())
