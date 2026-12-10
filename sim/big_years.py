"""집값이 크게 뛴 해(2006, 2011, 2020, 2021)를 왜 못 맞히나: v18 백테스트의 남은 오차(실제 - 예측)와
그해를 시작할 때 알던 '열기' 신호들의 상관을 공부 구간(2004~2015)과 시험 구간(2016~2025)에서 따로 본다 (큰 해 점검).

변수는 공부 구간만 보고 고른다. 공부 구간에서 오차와 상관이 거의 없거나 반대면, 시험에서 맞더라도 넣지 않는다.
python3 big_years.py   (예측은 처음 보는 나라 30개, 약 1분 반)

출처 (모두 한국은행 ECOS, 2026-12-10 받음)
- KB 주택가격동향 월별 매매·전세지수 901Y062·901Y063 (2026.01=100): variables/kb_monthly.csv
  열: 총지수(전국) P63A·P64A, 총지수(서울) P63AD·P64AD, 아파트(전국) P63AC·P64AC
- 미분양주택 연말, 전국 901Y074 I410A (호)
- M2 평잔 원계열 161Y006 BBHA00, 해마다 11월 (십억원)
- 한국부동산원 유형별 주택 매매·전세가격지수(기준월 2021.06) 901Y093·901Y094, 종합, 2003-11~2025-03:
  variables/reb_monthly.csv (전국, 수도권, 지방, 5대광역시, 8개도, 서울). 2011년 같은 지방 장을 보려고 받았다
"""
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from backtest import EXAM, FRESH, STUDY, guess
from variables.answer import grew
from variables.income import GDP

CHOSEN = ("대출규제", "가격수준", "분위기")                        # v18이 공부 구간으로 고른 조합
KB = {int(r[0]): r[1:] for r in np.loadtxt(Path(__file__).parent / "variables" / "kb_monthly.csv", delimiter=",", skiprows=1)}
SALE, JEONSE = 0, 1                                              # 전국 총지수 열
REB = {int(r[0]): r[1:] for r in np.loadtxt(Path(__file__).parent / "variables" / "reb_monthly.csv", delimiter=",", skiprows=1)}
AREA = {"전국": 0, "수도권": 1, "지방": 2, "5대광역시": 3, "8개도": 4, "서울": 5}
UNSOLD = {2001: 31512, 2002: 24923, 2003: 38261, 2004: 69133, 2005: 57215, 2006: 73772, 2007: 112254, 2008: 165599,
          2009: 123297, 2010: 88706, 2011: 69807, 2012: 74835, 2013: 61091, 2014: 40379, 2015: 61512, 2016: 56413,
          2017: 57330, 2018: 58838, 2019: 47797, 2020: 19005, 2021: 17710, 2022: 68148, 2023: 62489, 2024: 70173, 2025: 66510}
M2 = {2003: 841469.1, 2004: 895480.3, 2005: 953461, 2006: 1029237.4, 2007: 1090258.4, 2008: 1265992.1, 2009: 1403686.5,
      2010: 1510264.6, 2011: 1606159, 2012: 1679360, 2013: 1785757.8, 2014: 1938971.7, 2015: 2087249.4, 2016: 2258938.8,
      2017: 2396513.7, 2018: 2521497, 2019: 2714224.7, 2020: 3040116.3, 2021: 3391820.7, 2022: 3681908.2, 2023: 3756518.2,
      2024: 3881925.7, 2025: 4067509.7}


def kb(year, col, month=11):
    return KB[year * 100 + month][col]


def grow(col, year, months):
    """그해를 시작할 때(작년 11월) 알던 지난 months달 변화율 (%)."""
    t = (year - 1) * 12 + 10 - months
    return (kb(year - 1, col) / KB[(t // 12) * 100 + t % 12 + 1][col] - 1) * 100


def area(name, year, jeonse=False):
    """한국부동산원 지역 지수, 그해를 시작할 때 알던 지난 1년 변화율 (%). 2003-11부터라 2005년 예측부터."""
    c = AREA[name] + (6 if jeonse else 0)
    return (REB[(year - 1) * 100 + 11][c] / REB[(year - 2) * 100 + 11][c] - 1) * 100


def ratio_gap(year):
    """작년 11월 전세지수/매매지수가 그 전 10년 11월 평균보다 높은 정도 (%, 로그)."""
    r = lambda y: np.log(kb(y, JEONSE) / kb(y, SALE))
    return 100 * (r(year - 1) - np.mean([r(y) for y in range(max(1996, year - 11), year - 1)]))


SIGNALS = {
    "전세 1년 상승률": lambda y: grow(JEONSE, y, 12),
    "전세 3달 상승률": lambda y: grow(JEONSE, y, 3),
    "전세가 매매보다 더 오른 정도 1년": lambda y: grow(JEONSE, y, 12) - grow(SALE, y, 12),
    "전세/매매가 10년 평균보다 높은 정도": ratio_gap,
    "KB 매매 3달 상승률": lambda y: grow(SALE, y, 3),
    "미분양 1년 변화 (로그 %, 재작년말→작년말)": lambda y: 100 * np.log(UNSOLD[y - 1] / UNSOLD[y - 2]),
    "지방 매매 1년 (부동산원)": lambda y: area("지방", y),
    "5대광역시 전세 1년 (부동산원)": lambda y: area("5대광역시", y, True),
    "지방 - 수도권 매매 1년 (부동산원)": lambda y: area("지방", y) - area("수도권", y),
    "M2 1년 증가율 - 명목GDP 증가율": lambda y: (M2[y - 1] / M2[y - 2] - 1) * 100 - (GDP[y - 2] / GDP[y - 3] - 1) * 100,
}

if __name__ == "__main__":
    years = list(STUDY) + list(EXAM)
    with Pool() as pool:
        got = pool.starmap(guess, [(y, CHOSEN, FRESH) for y in years])
    miss = {y: grew(y) - g[0] for y, g in zip(years, got)}
    print("남은 오차 (실제 - 예측, %p):", " ".join(f"{y % 100:02d} {miss[y]:+.1f}" for y in years))
    print(f"\n{'그해를 시작할 때 알던 신호':<34}{'공부 상관':>8}{'시험 상관':>8}   2006  2011  2020  2021")
    for name, f in SIGNALS.items():
        cor = []
        for period in (STUDY, EXAM):
            ys = [y for y in period if y - 2 in M2 or "M2" not in name]
            ys = [y for y in ys if "부동산원" not in name or (y - 2) * 100 + 11 in REB]
            cor.append(np.corrcoef([f(y) for y in ys], [miss[y] for y in ys])[0, 1])
        print(f"{name:<34}{cor[0]:>8.2f}{cor[1]:>8.2f}  " + " ".join(f"{f(y):+5.1f}" for y in (2006, 2011, 2020, 2021)))
