"""대출 규제: 집값 대비 한도(LTV)와 소득 대비 한도(DTI, 나중에 DSR).
출처: 부동산분석 4권 2호 (2002~2017), 주택금융리서치 2023 (2017~2022), 2025년 10·15 대책 안내

규제는 '출발한 뒤에 바뀐 만큼'만 집값을 민다 (v62). 출발할 때 이미 있던 규제는 출발 집값에 들어 있다고 본다. 정책 실험도 2026년 규제가 걸린
2026년 나라에서 집값이 안 움직이게 맞춘 뒤(tune.py) 거기서 바꾼 만큼을 재므로, 지난 해도 똑같이 재는 것이다. 전세의 estate.anchor(v43)와 같은 생각이다.
v61까지는 지난 해의 규칙을 늘 2026년 규칙과 견줬다. 2026년은 서울에 소득 한도와 금액 상한까지 겹친 가장 센 규제라서, 오래전부터 그대로이던 해에도
해마다 서울에 살 사람이 더 많다고 봤고, v57에서 서울 세입자의 보증금이 실제만큼 커지자 그 쏠림이 더 커졌다. ANCHOR = False면 v61까지와 같다.
# shortcut: 동네, 집값, 사람마다 다른 규제를 '서울'과 '그 외' 두 값으로 줄였다. 시·도를 나누게 되면 다시 만든다.
"""
from dataclasses import replace
import numpy as np
import housing
from base import OWN
from .calendar_ import latest, when

ANCHOR = True                                                    # 출발할 때의 규제를 기준으로 삼는다 (v62)

FREE = 1.0                                                       # 소득 한도가 없거나 은행 자율
LTV = {200310: (0.40, 0.60), 200811: (0.60, 0.60), 200907: (0.50, 0.60), 201408: (0.70, 0.70), 201706: (0.60, 0.70),
       201708: (0.40, 0.70), 202301: (0.70, 0.70), 202510: (0.40, 0.70)}
INCOME = {200310: (FREE, FREE), 200702: (0.50, FREE), 200811: (FREE, FREE), 200909: (0.50, FREE), 201008: (FREE, FREE),
          201103: (0.50, FREE), 201408: (0.60, FREE), 201708: (0.40, FREE), 202207: (0.40, 0.40)}
STRESS = {200310: (0.0, 0.0), 202402: (0.38, 0.38), 202409: (1.2, 0.75), 202507: (1.5, 0.75), 202510: (3.0, 0.75)}
CAP = {200310: False, 202507: True}                              # 서울 대출 금액 상한
FIRST = {200310: (0.0, 0.0), 202208: (0.80, 0.80), 202507: (0.70, 0.70)}   # 생애최초 LTV (0 = 따로 없음. 2022-08 80%, 6·27 대책 수도권 70%)


def rules(policy, day):
    return replace(policy, ltv=latest(LTV, day), dsr=latest(INCOME, day), stress=latest(STRESS, day), cap=latest(CAP, day), first=latest(FIRST, day))


def able(w, k, policy):
    """k 지역 세입자가 이 규제로 살 수 있는 집의 몫 (출발할 때 집값과 금리, housing.step과 같은 셈)."""
    t = np.flatnonzero((w.tenure != OWN) & (w.region == k))
    stock = np.sort(w.value[(w.tenure == OWN) & (w.region == k)])
    keep, w.policy = w.policy, policy
    top = housing.reach(w, 0.9 * w.cash[t] + w.deposit[t], w.income[t], w.debt[t], k, w.first[t])
    w.policy = keep
    return np.searchsorted(stock, top, side="right").mean() / len(stock)


def fit(w, new):
    """살 사람 수를 2026년 규제일 때만큼으로 되돌리는 배수 (서울, 그 외). 그 뒤로는 바뀐 만큼만 늘고 준다."""
    return np.array([able(w, k, w.policy) / able(w, k, new) for k in range(2)])


def start(w, month=0):
    new = rules(w.policy, when(w.year, month))
    if month == 0 and ANCHOR:
        w.rule_fit = fit(w, new)
    w.policy = new


def step(w):
    start(w, w.month)
