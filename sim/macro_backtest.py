"""경기 백테스트 (v48): 논문·통계로 바꾼 숫자 중 심리·소비·실업·임금·물가에 닿는 다섯을 실제 통계로 시험한다.
집값 백테스트(backtest.py)와 전세 백테스트는 1년 집값과 전세만 보는데, v48이 바꾼 숫자는 거기에 거의 안 닿는다. 그래서 관계를 하나씩 따로 본다.
방법: 실제로 일어난 일(심리지수, 생산)을 넣고, 엔진의 옛 숫자(v45)와 새 숫자(v48)가 말하는 만큼 결과가 평소에서 벗어난다고 예측한다.
      평소 = 그때까지 지난 5년 평균(심리지수는 100, 실업률은 1년 전 값). '규칙 없음'은 언제나 평소대로라고 한 예측이다. 점수 = 평균 제곱 오차의 제곱근.
      심리지수가 100보다 1포인트 낮으면 엔진의 걱정 0.01로 본다. 생산이 움직이는 크기는 엔진을 돌려서 잰다(수출 급감 상황).
      공부 ~2015년, 시험 2016~2026년 3분기 (집값 백테스트와 같은 나눔). 관계마다 그것 하나만 움직이므로 소비·물가의 다른 까닭(기름값, 소득)은 오차에 남는다.
자료: 한국은행 ECOS (data/api/ecos_macro.csv, ecos_consume.csv, ecos_cpi.csv). 실행: python3 macro_backtest.py (코어 4개로 약 20초)"""
import csv, os
from multiprocessing import Pool
import numpy as np
import industry, korea, self_emp
from base import Policy, load, Rule, RULE_V45

API = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "api")
MODES, SEEDS, YEARS5 = ("off", "2026"), range(1, 7), 20         # 옛 숫자, 새 숫자. 5년 = 20분기
TEST = "2016"                                                   # 이 해부터 시험
homes = load()


def read(name, item):
    with open(os.path.join(API, name), encoding="utf-8-sig") as f:
        return {r["TIME"]: float(r["DATA_VALUE"]) for r in csv.DictReader(f) if r["ITEM_CODE1"] == item and r["DATA_VALUE"]}


# ── 엔진이 말하는 크기: 수출 급감과 경기 걱정 상황을 기준 세계와 견준다 ──
def one(args):
    mode, scene, seed = args
    w = korea.build(homes, seed, Policy(numbers=mode), None, None)
    if scene == "worry":
        w.worry[korea.crowd(w.n, 300, seed)] = 0.9
    elif scene == "export":
        industry.scenario(w, scene)
    out = []
    for _ in range(13):
        korea.step(w)
        out.append((w.level * 100, self_emp.u_rate(w), w.wn * 100, w.p_gap * 100, w.worry.mean()))
    return out


def engine():
    """모드마다: 1년 동안 생산이 평균 1% 적을 때 1년 뒤 실업률(%p)·임금(%)·물가(%), 걱정이 h달 뒤 남은 몫."""
    need = [(m, s, k) for m in MODES for s in ("none", "export", "worry") for k in SEEDS]
    with Pool(4) as pool:
        got = np.array(pool.map(one, need, chunksize=1)).reshape(len(MODES), 3, len(SEEDS), 13, 5).mean(2)
    out = []
    for none, export, worry in got:
        d, fear = export - none, (worry - none)[:, 4]
        out.append(dict(jobs=d[11, 1] / d[11, 0], wage=d[11, 2] / d[:12, 0].mean(), price=d[11, 3] / d[:12, 0].mean(), stay={h: fear[h] / fear[0] for h in (3, 6, 12)}))
    return out


# ── 실제 자료 ──
def back(q, n):
    """n분기 전. back("2020Q1", 4) = "2019Q1"."""
    i = int(q[:4]) * 4 + int(q[5]) - 1 - n
    return f"{i // 4}Q{i % 4 + 1}"


def by_quarter(month):
    out = {}
    for t in month:
        out.setdefault(f"{t[:4]}Q{(int(t[4:]) + 2) // 3}", []).append(month[t])
    return {q: float(np.mean(v)) for q, v in out.items() if len(v) == 3}


def year(level):
    """1년 동안 몇 % 변했나."""
    return {q: 100 * np.log(level[q] / level[back(q, 4)]) for q in level if back(q, 4) in level}


def off_usual(x, least=8):
    """지난 5년 평균에서 벗어난 폭. 앞 자료가 2년(least)도 없으면 뺀다."""
    out = {}
    for q in x:
        past = [x[back(q, k)] for k in range(1, YEARS5 + 1) if back(q, k) in x]
        if len(past) >= least:
            out[q] = x[q] - float(np.mean(past))
    return out


def off_trend(level):
    """생산 격차 (%): 지난 5년을 곧은 선으로 이어 한 분기 늘린 값과의 차이. 그때 알 수 있던 자료만 쓴다."""
    out = {}
    for q in level:
        past = [level.get(back(q, k)) for k in range(YEARS5, 0, -1)]
        if None not in past:
            b, a = np.polyfit(range(YEARS5), past, 1)
            out[q] = level[q] - (a + b * YEARS5)
    return out


def last_year(x):
    return {q: float(np.mean([x[back(q, k)] for k in range(4)])) for q in x if all(back(q, k) in x for k in range(4))}


# ── 채점 ──
def rmse(e):
    return float(np.sqrt(np.mean(np.square(e))))


def spread(old, new, block, n=2000):
    """새 숫자와 옛 숫자의 점수 차이가 우연으로 움직이는 폭 (2년씩 묶어 다시 뽑기, 90%)."""
    r, m = np.random.default_rng(0), len(old)
    pick = [(np.concatenate([np.arange(s, s + block) for s in r.integers(0, m, m // block + 1)]) % m)[:m] for _ in range(n)]
    return np.quantile([rmse(new[i]) - rmse(old[i]) for i in pick], (0.05, 0.95))


EVENTS = (("금융위기", "2008Q4", "2009Q1"), ("코로나", "2020Q1", "2020Q2"), ("금리 인상", "2022Q2", "2022Q3", "2022Q4"), ("비상계엄", "2024Q4", "2025Q1"))   # 심리지수가 크게 떨어진 때
COVID, SURGE = ("시험, 코로나 뺌", "2020Q1", "2022Q2"), ("시험, 물가 급등 뺌", "2021Q3", "2023Q4")   # 기름·곡물 값이 뛴 때. 결과를 보고 나서 나눠 봤다


def show(name, y, x, old, new, skips=(COVID,), block=8):
    """y = 결과가 평소에서 벗어난 폭, x = 실제로 일어난 일. 예측은 크기(old, new) × x."""
    for title, first, last in (("공부", TEST, "9"), ("시험", "0", TEST), *skips):
        t = [k for k in sorted(y) if k in x and (title == "공부" or k >= TEST) and not first <= k <= last]
        a, b = np.array([y[k] for k in t]), np.array([x[k] for k in t])
        lo, hi = spread(a - old * b, a - new * b, block)
        print(f"  {name if title == '공부' else '':<24}{title:<12}{len(t):4d}   {rmse(a):6.2f}  {rmse(a - old * b):6.2f}  {rmse(a - new * b):6.2f}   {rmse(a - new * b) - rmse(a - old * b):+.2f} ({lo:+.2f}~{hi:+.2f})"
              f"   {old:+.2f} → {new:+.2f}, 이 기간 자료 {float(a @ b / (b @ b)):+.2f}")


if __name__ == "__main__":
    old, new = engine()
    mind, gdp = read("ecos_macro.csv", "FME"), read("ecos_consume.csv", "10111")
    level, total = {}, 0.0
    for q in sorted(gdp):
        total += 100 * np.log(1 + gdp[q] / 100)
        level[q] = total
    grow = {q: level[q] - level[back(q, 4)] for q in level if back(q, 4) in level}
    slack = last_year(off_trend(level))                           # 지난 1년 평균 생산 격차
    jobless, work = read("ecos_macro.csv", "I61BC"), read("ecos_macro.csv", "I61E")
    pay = read("ecos_consume.csv", "60212")                       # 피용자보수, 전년비 %
    wage = {q: pay[q] - more for q, more in year(work).items() if q in pay}   # 일하는 사람 한 명 몫 (고용률이 오른 만큼 뺌)
    fear = {q: (100 - v) for q, v in by_quarter(mind).items()}   # 심리지수가 100보다 몇 포인트 낮은가 = 엔진 걱정 × 100
    mood = {q: -(v if v > 0 else v / 2) for q, v in fear.items()}   # 좋은 기분은 절반만 (korea.household)
    print("평균 오차                  기간          개수  규칙 없음  옛 숫자  새 숫자   새 − 옛 (우연 폭 90%)   엔진이 말하는 크기 (옛 → 새), 자료가 말하는 크기")
    months = sorted(mind)
    for h in (3, 6, 12):
        later = {months[i + h]: mind[months[i + h]] - 100 for i in range(len(months) - h)}
        now = {months[i + h]: mind[months[i]] - 100 for i in range(len(months) - h)}
        show(f"걱정이 {h}달 뒤 남는 몫", later, now, old["stay"][h], new["stay"][h], skips=(), block=24)
    spend, turn = off_usual(read("ecos_consume.csv", "10122")), {q: mood[q] - mood[back(q, 1)] for q in mood if back(q, 1) in mood}
    show("걱정 → 소비 (분기 %)", spend, turn, RULE_V45["cut"], Rule().cut)
    for title, *q in EVENTS:
        fall = sum(turn[k] for k in q)
        print(f"      {title} ({q[0]}~{q[-1]}): 소비가 평소에서 벗어난 폭의 합 {sum(spend[k] for k in q):+.2f}%, 옛 숫자 {fall * RULE_V45['cut']:+.2f}, 새 숫자 {fall * Rule().cut:+.2f}")
    show("생산 → 실업률 (1년 %p)", {q: jobless[q] - jobless[back(q, 4)] for q in jobless if back(q, 4) in jobless}, off_usual(grow), old["jobs"], new["jobs"])
    show("생산 → 임금 (1년 %)", off_usual(wage), slack, old["wage"], new["wage"])
    show("생산 → 물가 (1년 %)", off_usual(year(by_quarter(read("ecos_cpi.csv", "0")))), slack, old["price"], new["price"], (COVID, SURGE))
    show("생산 → 근원 물가 (1년 %)", off_usual(year(read("ecos_macro.csv", "DB"))), slack, old["price"], new["price"], (COVID, SURGE))
