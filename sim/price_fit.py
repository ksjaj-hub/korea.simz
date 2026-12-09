"""집값 속도(Rule.price) 추정: 백테스트의 '공부' 기간(2004~2015년)에서 1년 뒤 전국 집값 오차가 가장 작은 값을 고른다.
'시험' 기간(2016~2025년)은 고른 뒤에 확인만 한다. 변수는 backtest.py가 고른 조합(금리, 공급, 대출규제, 분위기).

실행: python3 price_fit.py    (코어 4개로 약 10분)
"""
from dataclasses import replace
from multiprocessing import Pool
import numpy as np
from base import Policy, Rule, load
from korea import run
from variables import ALL
from variables.answer import grew
from backtest import STUDY, EXAM, FRESH, SEOUL_SHARE

homes = load()
PICK = ("금리", "공급", "대출규제", "분위기")
GRID = (0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0)


def guess(year, price, seeds):
    on, rule, out = [ALL[n] for n in PICK], replace(Rule(), price=price), []
    for s in seeds:
        w = run(homes, 12, s, Policy(auto_rate=False), rule, year=year, outside=on)
        begin = run(homes, 0, s, Policy(auto_rate=False), rule, year=year, outside=on).price
        out.append(w.price * w.unit / begin - 1)
    seoul, rest = np.mean(out, 0) * 100
    return SEOUL_SHARE * seoul + (1 - SEOUL_SHARE) * rest


def error(price, years, seeds):
    return float(np.mean([abs(guess(y, price, seeds) - grew(y)) for y in years]))


if __name__ == "__main__":
    with Pool() as pool:
        study = pool.starmap(error, [(p, STUDY, range(1, 9)) for p in GRID])
        exam = pool.starmap(error, [(p, EXAM, FRESH) for p in GRID])
    print("집값 속도   공부 04~15   시험 16~25 (시드 101~130, 확인만)")
    for p, a, b in zip(GRID, study, exam):
        print(f"{p:>8}   {a:9.2f}   {b:9.2f}")
    print("공부 기간에서 가장 작은 값:", GRID[int(np.argmin(study))])
