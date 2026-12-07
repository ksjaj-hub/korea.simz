"""대출 규제: 집값 대비 한도(LTV)와 소득 대비 한도(DTI, 나중에 DSR).
출처: 부동산분석 4권 2호 (2002~2017), 주택금융리서치 2023 (2017~2022), 2025년 10·15 대책 안내
# shortcut: 동네, 집값, 사람마다 다른 규제를 '서울'과 '그 외' 두 값으로 줄였다. 시·도를 나누게 되면 다시 만든다.
"""
from dataclasses import replace
from .calendar_ import latest, when

FREE = 1.0                                                       # 소득 한도가 없거나 은행 자율
LTV = {200310: (0.40, 0.60), 200811: (0.60, 0.60), 200907: (0.50, 0.60), 201408: (0.70, 0.70), 201706: (0.60, 0.70),
       201708: (0.40, 0.70), 202301: (0.70, 0.70), 202510: (0.40, 0.70)}
INCOME = {200310: (FREE, FREE), 200702: (0.50, FREE), 200811: (FREE, FREE), 200909: (0.50, FREE), 201008: (FREE, FREE),
          201103: (0.50, FREE), 201408: (0.60, FREE), 201708: (0.40, FREE), 202207: (0.40, 0.40)}
STRESS = {200310: (0.0, 0.0), 202402: (0.38, 0.38), 202409: (1.2, 0.75), 202507: (1.5, 0.75), 202510: (3.0, 0.75)}
CAP = {200310: False, 202507: True}                              # 서울 대출 금액 상한
FIRST = {200310: (0.0, 0.0), 202208: (0.80, 0.80), 202507: (0.70, 0.70)}   # 생애최초 LTV (0 = 따로 없음. 2022-08 80%, 6·27 대책 수도권 70%)


def start(w, month=0):
    day = when(w.year, month)
    w.policy = replace(w.policy, ltv=latest(LTV, day), dsr=latest(INCOME, day), stress=latest(STRESS, day), cap=latest(CAP, day), first=latest(FIRST, day))


def step(w):
    start(w, w.month)
