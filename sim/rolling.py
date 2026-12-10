"""해마다 그 전 해까지로 고르기 (걸어가며 고르기): 2004~2025년 각 해를 맞힐 때, 그해 전에 끝난 해들만 보고
오차가 가장 작은 변수 조합을 골라 그해를 예측한다. 미래를 안 보면서 22년을 다 배운다.
처음 MIN년은 고를 자료가 모자라 '변수 없음'으로 둔다.
python3 rolling.py [--tried]   (조합 64개 × 22년 × 시드 8개, 4코어 약 20분. 결과는 /tmp/rolling.json에 저장해 다시 쓰면 빠르다)
"""
import json, sys
from itertools import combinations
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from backtest import EXAM, FRESH, STUDY, guess
from variables import ALL, TRIED
from variables.answer import grew

YEARS = list(STUDY) + list(EXAM)
MIN = 3                                                          # 고르기 시작에 필요한 지난 해 수
CACHE = Path("/tmp/rolling.json")

if __name__ == "__main__":
    if "--tried" in sys.argv:
        ALL.update(TRIED)
    sets = [c for k in range(len(ALL) + 1) for c in combinations(ALL, k)]
    real = {y: grew(y) for y in YEARS}
    key = lambda c, y: "|".join(c) + f"@{y}"
    seen = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    todo = [(y, c) for c in sets for y in YEARS if key(c, y) not in seen]
    with Pool() as pool:
        for (y, c), g in zip(todo, pool.starmap(guess, [(y, c, range(1, 9)) for y, c in todo])):
            seen[key(c, y)] = g[0]
    CACHE.write_text(json.dumps(seen))
    pick = {}
    for y in YEARS:
        past = [z for z in YEARS if z < y]
        pick[y] = () if len(past) < MIN else min(sets, key=lambda c: np.mean([abs(seen[key(c, z)] - real[z]) for z in past]))
    with Pool() as pool:                                         # 고른 조합으로 처음 보는 나라 30개
        fresh = dict(zip(YEARS, pool.starmap(guess, [(y, pick[y], FRESH) for y in YEARS])))
        fixed = dict(zip(YEARS, pool.starmap(guess, [(y, ("대출규제", "가격수준", "분위기"), FRESH) for y in YEARS])))
    err = lambda d, Y: np.mean([abs(d[y][0] - real[y]) for y in Y])
    print(f"{'':<26}{'04~15':>7}{'16~25':>7}{'07~25':>7}")
    for name, d in (("걸어가며 고르기", fresh), ("v18 고정 조합", fixed)):
        print(f"{name:<26}{err(d, STUDY):>7.2f}{err(d, EXAM):>7.2f}{err(d, range(2007, 2026)):>7.2f}")
    base = {y: real[y] for y in YEARS}
    mean = lambda y: np.mean([real[z] for z in YEARS if z < y]) if y > 2004 else 0.0
    print(f"{'그때까지 평균만큼 오른다':<26}" + "".join(f"{np.mean([abs(mean(y) - real[y]) for y in Y]):>7.2f}" for Y in (STUDY, EXAM, range(2007, 2026))))
    print("\n해    실제  걸어가며  v18   고른 조합")
    for y in YEARS:
        print(y, f"{real[y]:+6.1f} {fresh[y][0]:+6.1f} {fixed[y][0]:+6.1f}  {', '.join(pick[y]) or '없음'}")
