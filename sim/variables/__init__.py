"""나라 밖에서 들어오는 실제 변수. 파일 하나에 변수 하나씩, 실제 숫자와 출처와 영향이 함께 있다.

변수를 새로 만들려면 파일에 start(w)와 step(w)를 쓰고 아래 ALL에 넣는다.
start는 시작할 때 한 번, step은 매달 첫 순서로 불린다. 예측하는 해는 w.year에 있다.
# shortcut: 소득과 공급은 한 해 값만 쓴다. 한 번에 1년보다 길게 예측하려면 해가 바뀔 때 값을 바꿔야 한다.
"""
from . import income, jeonse, lending, level, mood, rate, supply

ALL = {"금리": rate, "소득": income, "공급": supply, "대출규제": lending, "가격수준": level, "분위기": mood}
# 시험해 봤지만 공부 구간에서 도움이 안 돼 기본 비교에서 뺀 변수. python3 backtest.py --tried 로 함께 비교한다 (조합이 두 배라 약 45분)
TRIED = {"전세": jeonse}
