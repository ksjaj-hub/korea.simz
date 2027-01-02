"""불황의 깊이에 따라 달라지는 일자리(v60, Rule.okun .4, company.DEEP·DEEPER, Policy.depth) 확인.
실행: python3 depth_check.py        (코어 4개로 약 1분). 끝에 합격 판정이 있다(verdict.py).

바꾼 까닭. v59까지는 생산이 1% 줄면 일자리가 오래 가서 0.70% 줄었다. 자료(1995~2015년, 외환위기 뺌)는 0.49%다(hire_check.py). 그렇다고 Rule.okun을
0.6에서 0.4로만 낮추면(오래 가면 0.47%) 외환위기 여섯 분기의 취업자 오차가 0.64에서 2.27%p로 커진다. 그래서 보통 불황은 0.4로 두고,
생산이 평소보다 DEEP(5%) 넘게 적으면 넘은 몫을 (1 + DEEPER)배로 센다.

숫자를 고른 방법 (2027-01-02, 이 규칙을 넣은 엔진을 돌리기 전에 정함)
  okun 0.4      엔진에서 오래 가는 반응이 자료의 0.49%에 가까운 값. 0.4면 0.47%.
  DEEP 5%       1995년 뒤로 외환위기 말고는 거의 안 닿은 깊이(카드 사태 5.1, 금융위기 5.3, 코로나 5.3%). 자료로는 3~7%를 구별할 수 없다: 외환위기 한 번뿐이다.
  DEEPER 1.2    DEEP이 5일 때 외환위기(1997년 4분기~1999년 4분기에 생산이 평소보다 적던 분기)의 취업자를 가장 덜 틀리는 값. DEEP이 3이면 0.9, 7이면 1.75다.

합격 기준 (같은 날, 돌리기 전에 정함)
  맞춘 자료로 확인 (시험이 아니다)
    1. 2004년 뒤 생산이 평소보다 적던 분기의 취업자 오차가 v59보다 작다.
    2. 외환위기의 취업자 오차가 okun만 0.4로 낮출 때의 절반보다 작다.
  엔진
    3. 수출 급감(세계 수요 −10%)에서 생산 1%에 일자리가 첫해 평균 0.25~0.5%(오쿤 계수 2~4, 유경준·류덕현 2012), 12번째 달과 24번째 달 0.32~0.66%(자료의 우연 폭 90%).
    4. 12번째 달 생산이 10%쯤 적은 아주 깊은 불황에서 생산 1%에 일자리 0.6~0.9% (1998년 3분기 실제 0.76).
    5. 기준 세계는 거의 그대로: 24번째 달 실업률 ±0.05%p, 소비 ±0.1%, 서울 집값 ±0.1%.
  안 본 자료
    6. 1980년(2차 석유 파동): 깊이 규칙이 okun만 0.4로 낮춘 것보다 1980~1982년 취업을 덜 틀린다. 못 넘으면 '깊어서 더 줄었다'고 말하지 않고,
       외환위기 한 번에서 온 규칙이라고 적는다.
  그 밖: 집값·전세·경기 백테스트와 labor_check.py의 판정에서 새 불합격이 없다.

결과 (2027-01-02): 1~5는 합격, 6은 불합격. 1980~1982년 오차가 okun만 0.4일 때 0.68, 깊이 규칙 1.82%다(v59도 1.85). 생산이 10%쯤 적은 불황이 두 번 있었는데
1998년에는 일자리가 7% 넘게, 1980년에는 4.5% 줄었다. 그래서 깊은 몫(DEEPER)은 외환위기 같은 위기에만 맞는 값이고, 깊이가 까닭이라고 말하지 않는다.
답에 미치는 몫은 작다: 화면의 상황과 손잡이 하나로는 생산이 5% 넘게 줄지 않아서 DEEPER가 거의 안 쓰인다.
덧붙임 (v63, 2027-01-02): 1980년이 달랐던 까닭을 하나 찾았다. 추세와 견주면 두 불황 모두 10%쯤 적지만, 앞서 가장 많던 때와 견주면 1998년은 8.3%, 1980년은 4.7%(농림어업을 빼면 2.1%) 줄었다.
한 해 10%씩 크던 경제가 멈추면 새 일자리가 안 생길 뿐 있던 사람을 내보낼 일은 적다. 깊이를 실제로 준 폭으로 재면 1980년 오차는 1.80에서 0.65로 줄지만,
외환위기 오차는 배수를 두 배로 키워도 1.09라서 지금(0.84)보다 크다. 1980년을 이미 본 뒤에 찾은 설명이라 시험을 통과한 것도 아니다. 모형은 안 바꾼다: 2026년 엔진에는 성장 추세가 없어서 두 셈이 같다.

연구: 신석하·조동철(KDI 2012, https://koreascience.or.kr/article/JAKO201212469509796.pdf)은 1997~98년에는 생산이 준 것만으로 설명되는 것보다 일자리가 훨씬 많이 줄었고
2008~09년에는 그렇지 않았다고 했다. 까닭으로 연쇄 부도와 신용경색, 내수 급감, 위기 전 과잉 고용을 들었다. 곧 깊이 그 자체가 까닭이라는 증거는 아니다.
IMF(2010년 4월 세계경제전망 3장, 선진 21개국)도 금융위기가 낀 불황에서 실업률이 생산으로 셈한 것보다 0.7%p쯤 더 올랐다고 했다.
모형에는 부도가 퍼지는 길이 따로 없어서 깊이를 그 대신으로 쓴다.
"""
from multiprocessing import Pool
import numpy as np
import company, korea, self_emp, verdict
from base import Policy, load
from hire_check import JOBS
from invest_check import CONS, level
from macro_backtest import LONG, off_trend, read, rmse, spread

OLD = "ecos_1980.csv"                                                # 1971~1984년 GDP 전기비와 1963~2011년 취업자 / 인구
MODES = (("v59", "off", 0.0), ("okun만 0.4", "2026", 0.0), ("v60", "2026", company.DEEPER))   # 이름, Policy.depth, DEEPER
WORLDS, SEEDS = (1.0, 0.9, 0.8, 0.68, 0.6), range(1, 9)               # 세계 수요: 기준, 수출 급감, 더 깊은 불황 (0.68이면 생산이 10%쯤 준다)
WHEN = (("외환위기", "1997Q4", "1999Q4"), ("2004년~", "2004Q1", "2027Q4"), ("카드 사태", "2003Q1", "2004Q4"), ("금융위기", "2008Q4", "2010Q1"), ("코로나", "2020Q1", "2022Q2"))
homes = load()


def one(args):
    """엔진 한 번 → 달마다 생산, 일자리(일하는 집 중 %), 실업률, 소비, 서울 집값."""
    depth, company.DEEPER, world, seed = args
    w = korea.build(homes, seed, Policy(depth=depth), None, None)
    if world != 1:
        w.world = world
    out = []
    for _ in range(24):
        korea.step(w)
        out.append((w.level * 100, 100 * float((w.firm >= 0).sum() / w.works.sum()), self_emp.u_rate(w), w.demand * 100, w.price[0] * 100))
    return out


def path(gdp, keep, react, deeper, deep=None):
    """엔진의 반응(지난달 것이 남는 몫 keep, 생산 1%에 react)을 실제 GDP 격차에 이어 붙인 취업자 (%, 평소와의 차이). 적은 쪽만 본다.
    deep을 주면 깊은 몫을 추세와의 차이 대신 그 값(앞서 가장 많던 때보다 준 폭)으로 센다."""
    out, a = {}, 0.0
    for q in sorted(gdp):
        low, months = min(gdp[q], 0), []
        for _ in range(3):
            a = keep * a + react * (low + deeper * min((low if deep is None else deep[q]) + company.DEEP, 0))
            months.append(a)
        out[q] = float(np.mean(months))
    return out


def yearly(x):
    """해마다의 값이 지난 5년을 곧게 이은 선에서 벗어난 폭 (off_trend와 같은 셈)."""
    out = {}
    for y in x:
        past = [x.get(y - k) for k in range(5, 0, -1)]
        if None not in past:
            b, a = np.polyfit(range(5), past, 1)
            out[y] = x[y] - (a + 5 * b)
    return out


if __name__ == "__main__":
    need = [(d, x, w, s) for _, d, x in MODES for w in WORLDS for s in SEEDS]
    with Pool(4) as pool:
        got = np.array(pool.map(one, need, chunksize=1)).reshape(len(MODES), len(WORLDS), len(SEEDS), 24, 5).mean(2)
    diff = got[:, 1:] - got[:, :1]
    diff[..., 1] *= 100 / got[:, :1, :, 1]                             # 일자리는 %
    first = lambda e: e[:12, 1].mean() / e[:12, 0].mean()
    print("1. 엔진: 세계 수요를 줄였을 때 생산과 일자리 (%, 시드 1~8 평균). 비율 = 일자리 / 생산")
    for j, x in enumerate(WORLDS[1:]):
        for i, (name, *_) in enumerate(MODES):
            e = diff[i, j]
            print(f"      세계 수요 {x * 100 - 100:+.0f}% {name:<9} 첫해 평균 비율 {first(e):.2f} | " + " | ".join(f"{m}달 생산 {e[m - 1, 0]:+.2f} 일자리 {e[m - 1, 1]:+.2f} 비율 {e[m - 1, 1] / e[m - 1, 0]:.2f} 실업률 {e[m - 1, 2]:+.2f}%p" for m in (12, 24)))

    fits = []
    for i in range(len(MODES)):                                         # 수출 급감에서 일자리가 생산을 따라가는 모양: 이번 달 = keep × 지난달 + react × 생산
        e = diff[i, 0]
        fits.append(np.linalg.lstsq(np.column_stack([e[:-1, 1], e[1:, 0]]), e[1:, 1], rcond=None)[0])
    print("\n2. 생산이 오래 1% 적으면 일자리 (%): " + ", ".join(f"{m[0]} {r / (1 - k):.2f}" for m, (k, r) in zip(MODES, fits)) + ". 자료는 0.49 (0.32~0.66, 1995~2015년, 외환위기 앞뒤 뺌)")
    gdp = off_trend(level(read(LONG, "10111"), read(CONS, "10111")))
    jobs = off_trend({q: 100 * np.log(v) for q, v in read(JOBS, "LFEMTTTTKRQ647S").items()})
    say = [path(gdp, *c, m[2]) for m, c in zip(MODES, fits)]
    miss = {}
    for title, a, b in WHEN:
        t = [q for q in sorted(jobs) if a <= q <= b and gdp.get(q, 1) < 0]
        miss[title] = [np.array([p[q] - jobs[q] for q in t]) for p in say]
        print(f"      {title} (GDP가 평소보다 적던 {len(t)}분기): 취업자 오차 " + ", ".join(f"{m[0]} {rmse(e):.2f}" for m, e in zip(MODES, miss[title])))
    lo, hi = spread(miss["2004년~"][0], miss["2004년~"][2], 8)
    print(f"      2004년~의 v60 - v59 우연 폭 90%: {lo:+.2f}~{hi:+.2f}")
    for q in ("1998Q1", "1998Q2", "1998Q3", "1998Q4"):
        print(f"      {q}: GDP {gdp[q]:+.1f}%, 취업자 실제 {jobs[q]:+.1f}%, " + ", ".join(f"{m[0]} {p[q]:+.1f}" for m, p in zip(MODES, say)))

    far = off_trend(level({**read(OLD, "10111"), **read(LONG, "10111")}, read(CONS, "10111")))
    real = yearly({int(y): 100 * np.log(v) for y, v in read(OLD, "KOREPP").items()})
    year = lambda x, y: float(np.mean([x[f"{y}Q{k}"] for k in range(1, 5)]))
    then = [path(far, *c, m[2]) for m, c in zip(MODES, fits)]
    print("\n3. 안 본 1980년 (2차 석유 파동): 취업자가 인구에서 차지하는 몫 (%, 지난 5년을 이은 선과의 차이)")
    for y in (1979, 1980, 1981, 1982, 1998, 1999):
        print(f"      {y}년: GDP {year(far, y):+.1f}, 실제 {real[y]:+.1f}, " + ", ".join(f"{m[0]} {year(p, y):+.1f}" for m, p in zip(MODES, then)) + ("   (맞춘 해)" if y > 1990 else ""))
    past = [rmse([year(p, y) - real[y] for y in (1980, 1981, 1982)]) for p in then]
    print("      1980~1982년 오차: " + ", ".join(f"{m[0]} {e:.2f}" for m, e in zip(MODES, past)) + f", 일자리가 안 준다고 보면 {rmse([real[y] for y in (1980, 1981, 1982)]):.2f}")

    flat, rise = level({**read(OLD, "10111"), **read(LONG, "10111")}, read(CONS, "10111")), level(read(OLD, "10112"))   # 1980년이 달랐던 까닭 (v63): 생산이 실제로 준 폭
    fell = lambda x: {q: v - max(x[k] for k in x if k <= q) for q, v in x.items()}
    top, town, crash = fell(flat), fell(rise), [q for q in sorted(jobs) if "1997Q4" <= q <= "1999Q4" and gdp.get(q, 1) < 0]
    print("      앞서 가장 많던 때보다 실제로 준 생산 (%): " + ", ".join(f"{q} {top[q]:+.1f}" for q in ("1979Q4", "1980Q2", "1980Q4", "1998Q1", "1998Q2", "1998Q3")) + f". 농림어업을 빼면 1979Q4 {town['1979Q4']:+.1f}, 1980Q4 {town['1980Q4']:+.1f}")
    for deeper in (company.DEEPER, 2 * company.DEEPER):
        a, b = path(far, *fits[2], deeper, top), path(gdp, *fits[2], deeper, top)
        print(f"      깊이를 추세와의 차이 대신 이 폭으로 재면, 배수 {deeper:.1f}: 1980~1982년 오차 {rmse([year(a, y) - real[y] for y in (1980, 1981, 1982)]):.2f}, 외환위기 오차 {rmse([b[q] - jobs[q] for q in crash]):.2f}")

    same = got[2, 0, 23] - got[0, 0, 23]
    print("\n4. 기준 세계 24달째가 v59에서 달라진 폭: " + ", ".join(f"{n} {v:+.3f}" for n, v in zip(("생산", "일자리", "실업률", "소비", "서울 집값"), same)))
    bad, deep = diff[2, 0], diff[2, WORLDS.index(0.68) - 1]
    a, b, c = (rmse(e) for e in miss["2004년~"])
    verdict.true(f"2004년 뒤 나쁜 분기의 취업자 오차 {c:.2f} < v59 {a:.2f}", c < a, "한국은행 GDP와 OECD 취업자 수. 맞춘 자료")
    a, b, c = (rmse(e) for e in miss["외환위기"])
    verdict.true(f"외환위기의 취업자 오차 {c:.2f} < okun만 0.4일 때 {b:.2f}의 절반", c < b / 2, "같은 자료. 배수를 여기에 맞췄으니 시험이 아니라 확인")
    verdict.within("수출 급감: 생산 1%에 첫해 일자리 (%)", first(bad), 0.25, 0.5, "오쿤 계수 2~4 (유경준·류덕현 2012)")
    for m in (12, 24):
        verdict.within(f"수출 급감: 생산 1%에 {m}번째 달 일자리 (%)", bad[m - 1, 1] / bad[m - 1, 0], 0.32, 0.66, "1995~2015년 GDP와 취업자 수의 우연 폭 90%, 외환위기 앞뒤 뺌 (hire_check.py)")
    verdict.within(f"생산이 {-deep[11, 0]:.0f}% 적은 아주 깊은 불황: 생산 1%에 12번째 달 일자리 (%)", deep[11, 1] / deep[11, 0], 0.6, 0.9, "1998년 3분기 실제 0.76")
    for n, v, w in (("실업률 (%p)", same[2], 0.05), ("소비 (%)", same[3], 0.1), ("서울 집값 (%)", same[4], 0.1)):
        verdict.within(f"기준 세계 24달째 {n}이 v59에서 달라진 폭", v, -w, w, "평소에는 매출이 평소 그대로라 거의 안 움직여야 한다 (v60이 정함)")
    verdict.true(f"안 본 1980~1982년 취업: 오차 {past[2]:.2f} < okun만 0.4일 때 {past[1]:.2f}", past[2] < past[1], "세인트루이스 연준 KOREPP. 깊이 때문이라면 여기서도 맞아야 한다",
                 known="1980년에는 생산이 10% 적은데 일자리는 4.5%만 줄었다. 깊은 몫(DEEPER)은 외환위기 한 번에서 온 숫자이고, 깊이가 까닭이라는 증거는 없다 (부도·신용경색을 대신한 것). 1980년에는 한 해 10%씩 크던 경제가 멈춘 것이라 생산이 실제로 준 폭은 5%가 안 됐다 (v63)")
    verdict.done()
