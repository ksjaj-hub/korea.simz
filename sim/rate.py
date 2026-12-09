"""금리: 중앙은행은 석 달마다 경기와 집값을 보고 0.25%p씩 움직인다."""
import numpy as np
import money
from money import SMOOTH

SPREAD = 5.51 - 3.25            # 주담대 변동금리 4.51~6.51%의 가운데 - 기준금리 (2026-11-26)


def setup(w):
    w.rate = w.policy.start_rate
    w.loan_rate = w.rate + SPREAD
    w.year_price = [w.price.copy()]


def step(w):
    w.year_price = (w.year_price + [w.price.copy()])[-13:]
    if w.month == 1:
        w.rate += w.policy.shock
    if w.policy.auto_rate and w.month % 3 == 0 and w.policy.money != "off":   # 테일러 준칙 (money.py)
        if w.shadow is None:
            w.shadow = w.rate
        w.shadow = SMOOTH * w.shadow + (1 - SMOOTH) * money.want(w)
        w.rate = float(np.clip(round(w.shadow * 4) / 4, 0.5, 6.0))
    elif w.policy.auto_rate and w.month % 3 == 0:
        boom = (w.demand - w.normal) * 100                       # 소비가 평소보다 몇 % 많나
        house = (w.price / w.year_price[0] - 1).mean() * 100     # 1년 집값 상승률
        want = w.policy.start_rate + w.rule.react[0] * boom + w.rule.react[1] * house
        if abs(want - w.rate) >= 0.25:
            w.rate = float(np.clip(w.rate + 0.25 * np.sign(want - w.rate), 0.5, 6.0))
    w.loan_rate = w.rate + SPREAD
