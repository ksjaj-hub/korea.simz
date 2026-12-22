"""경기 백테스트 (v48): 논문·통계로 바꾼 숫자 중 심리·소비·실업·임금·물가에 닿는 다섯을 실제 통계로 시험한다.
집값 백테스트(backtest.py)와 전세 백테스트는 1년 집값과 전세만 보는데, v48이 바꾼 숫자는 거기에 거의 안 닿는다. 그래서 관계를 하나씩 따로 본다.
방법: 실제로 일어난 일(심리지수, 생산)을 넣고, 엔진의 옛 숫자(v45)와 새 숫자(v48)가 말하는 만큼 결과가 평소에서 벗어난다고 예측한다.
      평소 = 그때까지 지난 5년 평균(심리지수는 100, 실업률은 1년 전 값). '규칙 없음'은 언제나 평소대로라고 한 예측이다. 점수 = 평균 제곱 오차의 제곱근.
      심리지수가 100보다 1포인트 낮으면 엔진의 걱정 0.01로 본다. 생산이 움직이는 크기는 엔진을 돌려서 잰다(수출 급감 상황).
      공부 ~2015년, 시험 2016~2026년 3분기 (집값 백테스트와 같은 나눔). '안 본 해'는 숫자를 고를 때 안 본 앞 시기다(1990년~, 외환위기 포함).
      관계마다 그것 하나만 움직이므로 소비·물가의 다른 까닭(기름값, 소득)은 오차에 남는다.
자료: 한국은행 ECOS (data/api/ecos_macro.csv, ecos_consume.csv, ecos_cpi.csv, ecos_long.csv). 실행: python3 macro_backtest.py (코어 4개로 약 20초)"""
import csv, os
from multiprocessing import Pool
import numpy as np
import industry, korea, self_emp
from base import Policy, load, Rule, RULE_V45
from stocks import EPS, EPS_V45

API = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "api")
MODES, SEEDS, YEARS5 = ("off", "2026"), range(1, 7), 20         # 옛 숫자, 새 숫자. 5년 = 20분기
LONG = "ecos_long.csv"                                          # 숫자를 고를 때 안 본 더 앞의 자료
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


def again(m, block, n=2000):
    """2년씩(block) 묶어 다시 뽑은 순서 n벌. 우연 폭 90%를 재는 데 쓴다."""
    r = np.random.default_rng(0)
    return [(np.concatenate([np.arange(s, s + block) for s in r.integers(0, m, m // block + 1)]) % m)[:m] for _ in range(n)]


def spread(old, new, block):
    """새 숫자와 옛 숫자의 점수 차이가 우연으로 움직이는 폭."""
    return np.quantile([rmse(new[i]) - rmse(old[i]) for i in again(len(old), block)], (0.05, 0.95))


def slope(y, *x):
    """y를 x들로 함께 설명할 때 첫 x의 크기와 우연 폭."""
    t = sorted(k for k in y if all(k in v for v in x))
    a, b = np.array([y[k] for k in t]), np.array([[1.0, *(v[k] for v in x)] for k in t])
    fit = [np.linalg.lstsq(b[i], a[i], rcond=None)[0][1] for i in [np.arange(len(t)), *again(len(t), 8)]]
    return len(t), fit[0], *np.quantile(fit[1:], (0.05, 0.95))


EVENTS = (("외환위기", "1997Q4", "1998Q1"), ("2000년 말", "2000Q3", "2000Q4"), ("카드 사태", "2002Q4", "2003Q1", "2003Q2"), ("금융위기", "2008Q4", "2009Q1"),
          ("코로나", "2020Q1", "2020Q2"), ("금리 인상", "2022Q2", "2022Q3", "2022Q4"), ("비상계엄", "2024Q4", "2025Q1"))   # 심리지수가 크게 떨어진 때
COVID, SURGE = ("시험, 코로나 뺌", TEST, "9", "2020Q1", "2022Q2"), ("시험, 물가 급등 뺌", TEST, "9", "2021Q3", "2023Q4")   # 기름·곡물 값이 뛴 때. 결과를 보고 나서 나눠 봤다


def parts(seen, *more):
    """나눔 (이름, 첫 때, 이때 앞까지, 뺄 때). seen = 숫자를 고를 때 보기 시작한 때. 그 앞은 고를 때 안 본 해다."""
    return ("안 본 해", "0", seen), ("안 본 해, 외환위기 뺌", "0", seen, "1997Q4", "1999Q4"), ("공부", seen, TEST), ("시험", TEST, "9"), *more, ("모두", "0", "9")


def show(name, y, x, old, new, split, block=8):
    """y = 결과가 평소에서 벗어난 폭, x = 실제로 일어난 일. 예측은 크기(old, new) × x."""
    for title, first, last, *hole in split:
        t = [k for k in sorted(y) if k in x and first <= k < last and not (hole and hole[0] <= k <= hole[1])]
        a, b = np.array([y[k] for k in t]), np.array([x[k] for k in t])
        lo, hi = spread(a - old * b, a - new * b, block)
        print(f"  {name if title == split[0][0] else '':<24}{title:<16}{len(t):4d}   {rmse(a):6.2f}  {rmse(a - old * b):6.2f}  {rmse(a - new * b):6.2f}   {rmse(a - new * b) - rmse(a - old * b):+.2f} ({lo:+.2f}~{hi:+.2f})"
              f"   {old:+.2f} → {new:+.2f}, 이 기간 자료 {float(a @ b / (b @ b)):+.2f}")


def swing(index):
    """심리지수가 움직인 폭. 100보다 좋은 기분은 절반만 센다 (korea.household)."""
    mood = {q: min(v - 100, 0) + max(v - 100, 0) / 2 for q, v in index.items()}
    return {q: mood[q] - mood[back(q, 1)] for q in mood if back(q, 1) in mood}


def growth(x):
    return {y: 100 * np.log(x[y] / x[str(int(y) - 1)]) for y in x if str(int(y) - 1) in x}


if __name__ == "__main__":
    old, new = engine()
    mind, before = read("ecos_macro.csv", "FME"), read(LONG, "FMEA")   # 월별(2008-07~)과 그 앞의 분기별(1996Q2~2008Q2)
    gdp, spent = ({**read(LONG, k), **read("ecos_consume.csv", k)} for k in ("10111", "10122"))
    level, total = {}, 0.0
    for q in sorted(gdp):
        total += 100 * np.log(1 + gdp[q] / 100)
        level[q] = total
    grow = {q: level[q] - level[back(q, 4)] for q in level if back(q, 4) in level}
    slack = last_year(off_trend(level))                           # 지난 1년 평균 생산 격차
    jobless, work = {**read(LONG, "KOR"), **read("ecos_macro.csv", "I61BC")}, read("ecos_macro.csv", "I61E")
    pay = read("ecos_consume.csv", "60212")                       # 피용자보수, 전년비 %
    wage = {q: pay[q] - more for q, more in year(work).items() if q in pay}   # 일하는 사람 한 명 몫 (고용률이 오른 만큼 뺌)
    print("평균 오차                  기간              개수  규칙 없음  옛 숫자  새 숫자   새 − 옛 (우연 폭 90%)   엔진이 말하는 크기 (옛 → 새), 자료가 말하는 크기")
    months = sorted(mind)
    for h in (3, 6, 12):
        ago = {q: before[back(q, h // 3)] - 100 for q in before if back(q, h // 3) in before}
        show(f"걱정이 {h}달 뒤 남는 몫", {q: before[q] - 100 for q in ago}, ago, old["stay"][h], new["stay"][h], (("안 본 해", "0", "9"),))
        later = {months[i + h]: mind[months[i + h]] - 100 for i in range(len(months) - h)}
        now = {months[i + h]: mind[months[i]] - 100 for i in range(len(months) - h)}
        show("", later, now, old["stay"][h], new["stay"][h], (("공부", "0", TEST), ("시험", TEST, "9")), block=24)
    spend, turn = off_usual(spent), {**swing(before), **swing(by_quarter(mind))}
    show("걱정 → 소비 (분기 %)", spend, turn, RULE_V45["cut"], Rule().cut, parts("2008Q3", COVID))
    for title, *q in EVENTS:
        fall = sum(turn[k] for k in q)
        print(f"      {title} ({q[0]}~{q[-1]}): 소비가 평소에서 벗어난 폭의 합 {sum(spend[k] for k in q):+.2f}%, 옛 숫자 {fall * RULE_V45['cut']:+.2f}, 새 숫자 {fall * Rule().cut:+.2f}")
    fired = {q: jobless[q] - jobless[back(q, 1)] for q in jobless if back(q, 1) in jobless}
    for title, first, holes in (("1996~2026년", "0", ()), ("외환위기·코로나 뺌", "0", (("1997Q4", "1999Q4"), COVID[3:])), ("2010년부터, 코로나 뺌", "2010", (COVID[3:],))):
        n, size, lo, hi = slope({q: v for q, v in spend.items() if q >= first and not any(a <= q <= b for a, b in holes)}, turn, fired)
        print(f"      실업률 변화의 몫을 떼고 다시 잰 심리 1포인트의 소비, {title} ({n}개): {size:+.3f}% ({lo:+.3f}~{hi:+.3f})")
    more, push = {q: jobless[q] - jobless[back(q, 4)] for q in jobless if back(q, 4) in jobless}, off_usual(grow)
    show("생산 → 실업률 (1년 %p)", more, push, old["jobs"], new["jobs"], parts("2003Q3", COVID))
    print(f"      외환위기 때 실업률이 가장 크게 오른 1998Q3: 1년 사이 {more['1998Q3']:+.2f}%p, 옛 숫자 {push['1998Q3'] * old['jobs']:+.2f}, 새 숫자 {push['1998Q3'] * new['jobs']:+.2f}")
    show("생산 → 임금 (1년 %)", off_usual(wage), slack, old["wage"], new["wage"], (("공부", "0", TEST), ("시험", TEST, "9"), COVID))
    show("생산 → 물가 (1년 %)", off_usual(year(by_quarter(read("ecos_cpi.csv", "0")))), slack, old["price"], new["price"], parts("2004Q1", COVID, SURGE))
    show("생산 → 근원 물가 (1년 %)", off_usual(year(read("ecos_macro.csv", "DB"))), slack, old["price"], new["price"], (("공부", "2004Q1", TEST), ("시험", TEST, "9"), COVID, SURGE))
    stock, profit = growth(read(LONG, "1070000")), growth(read(LONG, "ZZZ00"))   # 연말 코스피는 다음 해 이익을 미리 본다. 평소 = 그 기간 평균
    for title, first, last in (("안 본 해", 2009, 2016), ("본 해", 2017, 2024)):
        a, b = (np.array([x[str(y + ahead)] for y in range(first, last + 1)]) for x, ahead in ((stock, 0), (profit, 1)))
        a, b = a - a.mean(), b - b.mean()
        print(f"  {'다음 해 이익 → 연말 주가 (%)' if title == '안 본 해' else '':<24}{title:<16}{len(a):4d}   {rmse(a):6.2f}  {rmse(a - EPS_V45 * b):6.2f}  {rmse(a - EPS * b):6.2f}   {'':20}   {EPS_V45:+.2f} → {EPS:+.2f}, 이 기간 자료 {float(a @ b / (b @ b)):+.2f}")
