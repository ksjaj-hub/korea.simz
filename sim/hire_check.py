"""company.HIRE 확인(v55): 경기가 좋을 때 일자리가 얼마나 느는지 실제 자료로 재고, 안 쓴 자료로 시험하고, 엔진이 좋은 일과 나쁜 일에 얼마나 다르게 반응하는지 본다.
실행: python3 hire_check.py        (코어 4개로 약 30초). 끝에 합격 판정이 있다(verdict.py).

1. 재기: 실제 GDP와 취업자 수가 지난 5년을 곧게 이은 선에서 몇 % 벗어났나(macro_backtest.off_trend). 취업자가 분기마다 정해진 몫(LAG)만큼 천천히 따라간다고 보고,
   GDP가 많을 때와 적을 때를 나눠 GDP 1%에 취업자 몇 %인지 잰다. 공부는 2015년까지이고 외환위기 앞뒤(1997년 4분기~2002년)는 뺐다: 그때는 되돌아오는 몫이 섞인다.
2. 시험: 2016년부터는 숫자를 고를 때 안 본 때다. '규칙 없음'은 GDP가 많아도 취업자가 안 는다고 한 예측이다(v54까지의 엔진). 반도체가 이끈 때는 industry.CHIP_JOB을 곱한 예측도 본다.
   일할 사람 수가 달라진 몫을 빼려고 고용률(15~64세)로도 견준다.
3. 엔진: 크기가 같은 좋은 일과 나쁜 일을 넣고 생산과 일자리를 v54와 견준다. 폭의 양 끝에서의 답도 낸다.

자료: GDP 전기비는 한국은행 ECOS 200Y102(data/api/ecos_long.csv, ecos_consume.csv), 취업자 수와 고용률은 OECD(세인트루이스 연준 FRED LFEMTTTTKRQ647S, LREM64TTKRQ156S, data/api/ecos_jobs.csv)
"""
from multiprocessing import Pool
import numpy as np
import company, industry, korea, self_emp, verdict
from base import Policy, load
from macro_backtest import LONG, again, off_trend, read, rmse
from invest_check import CONS, level

JOBS = "ecos_jobs.csv"
LAGS = (0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 1.0)                     # 취업자가 한 분기에 따라가는 몫 후보
WIDTH, SEEDS = (0.0, company.HIRE, 0.75), range(1, 9)               # 폭의 아래(규칙 없음), 지금 값, 위
CHIP = (("2017Q1", "2018Q4"), ("2026Q1", "2026Q4"))                 # 반도체가 수출을 이끈 때
PAIRS = (("세계 수요 10%", "export_up", "export"), ("반도체 수출 30%", "chip_up", "chip"), ("금리 1%p 내림·올림", dict(rate=-1.0), dict(rate=1.0)), ("부가세 2%p 내림·올림", dict(vat=0.08), dict(vat=0.12)))
homes = load()


def follow(x, up, down, lag):
    """GDP 격차 x가 1% 많으면 up, 적으면 down만큼 취업자가 천천히 따라간 값."""
    out, s = {}, None
    for q in sorted(x):
        z = up * max(x[q], 0) + down * min(x[q], 0)
        s = z if s is None else s + lag * (z - s)
        out[q] = s
    return out


def fit(y, x, t, lags=LAGS):
    """가장 잘 맞는 (오차, 따라가는 몫, 호황 크기, 불황 크기)와 그 우연 폭 90%."""
    a = np.array([y[q] for q in t])
    b = {k: np.array([[u[q], d[q]] for q in t]) for k in lags for u, d in [(follow(x, 1, 0, k), follow(x, 0, 1, k))]}

    def best(i):
        got = [(k, np.linalg.lstsq(b[k][i], a[i], rcond=None)[0]) for k in lags]
        return min((rmse(a[i] - b[k][i] @ c), k, *c) for k, c in got)
    return best(slice(None)), np.quantile([best(i)[1:] for i in again(len(t), 8, 400)], (0.05, 0.95), 0)


def one(args):
    """엔진 한 번 (크기, 상황이나 정책, 시드) → 달마다 생산, 소비, 일자리(일하는 집 중 %), 실업률, 임금, 나라 살림."""
    size, case, seed = args
    company.HIRE = size or 0.0
    w = korea.build(homes, seed, Policy(hire="off" if size is None else "2026"), None, None)
    if isinstance(case, str):
        industry.scenario(w, case)
    elif case and "rate" in case:
        w.rate, w.loan_rate, w.policy.start_rate = w.rate + case["rate"], w.loan_rate + case["rate"], w.policy.start_rate + case["rate"]
    elif case:
        w.policy.vat = case["vat"]
    out = []
    for _ in range(24):
        korea.step(w)
        out.append((w.level * 100, w.demand * 100, 100 * float((w.firm >= 0).sum() / w.works.sum()), self_emp.u_rate(w), w.wn * 100, w.treasury * w.scale * 1e-4))
    return out


if __name__ == "__main__":
    gdp = off_trend(level(read(LONG, "10111"), read(CONS, "10111")))
    jobs, rate = (off_trend({q: 100 * np.log(v) for q, v in read(JOBS, k).items()}) for k in ("LFEMTTTTKRQ647S", "LREM64TTKRQ156S"))
    imf, covid = (lambda q: "1997Q4" <= q <= "2002Q4"), (lambda q: "2020Q1" <= q <= "2023Q4")
    chip = lambda q: any(a <= q <= b for a, b in CHIP)
    print(f"1. GDP가 평소보다 1% 많거나 적을 때 취업자 (%, 엔진 HIRE {company.HIRE}, 폭 {WIDTH[0]}~{WIDTH[2]})")
    for title, y, keep in (("공부: 2015년까지, 외환위기 앞뒤 뺌", jobs, lambda q: q < "2016" and not imf(q)), ("외환위기도 넣음", jobs, lambda q: q < "2016"),
                           ("2025년까지, 외환위기·코로나 앞뒤 뺌", jobs, lambda q: q < "2026" and not imf(q) and not covid(q)), ("고용률, 2004~2015년", rate, lambda q: q < "2016")):
        t = [q for q in sorted(y) if q in gdp and keep(q)]
        for lags in ((LAGS, (1.0,)) if y is jobs else (LAGS,)):
            (err, lag, up, down), (lo, hi) = fit(y, gdp, t, lags)
            if title.startswith("공부") and lags is LAGS:
                LAG, UP, DOWN, SPAN = lag, up, down, fit(y, gdp, t, (lag,))[1][:, 1]
            print(f"      {title} ({len(t)}분기, 많던 {sum(gdp[q] > 0 for q in t)}): 한 분기에 {lag:.0%} 따라감, 많을 때 {up:.2f} ({lo[1]:.2f}~{hi[1]:.2f}), 적을 때 {down:.2f} ({lo[2]:.2f}~{hi[2]:.2f}), 오차 {err:.2f}")
    print(f"      공부의 빠르기 {LAG:.0%}로 고정하면 많을 때 {UP:.2f}의 우연 폭은 {SPAN[0]:.2f}~{SPAN[1]:.2f}")

    print("\n2. 안 본 때(2016년~), GDP가 평소보다 많던 분기의 오차 (%)")
    miss = {}
    for name, y in (("취업자 수", jobs), ("고용률", rate)):
        for title, keep in (("2016년~ 모두", lambda q: True), ("2016~2019년", lambda q: q < "2020"), ("2020~2023년", covid), ("2024년~", lambda q: q >= "2024")):
            t = [q for q in sorted(y) if q >= "2016" and gdp.get(q, 0) > 0 and keep(q)]
            real = np.array([y[q] for q in t])
            guess = lambda k: np.array([follow({p: g * (k if chip(p) and g > 0 else 1) for p, g in gdp.items()}, company.HIRE, DOWN, LAG)[q] for q in t])
            flat = np.array([follow(gdp, 0, DOWN, LAG)[q] for q in t])
            miss[name, title] = e = [rmse(real - flat), rmse(real - guess(1)), rmse(real - guess(industry.CHIP_JOB))]
            print(f"      {name}, {title} ({len(t)}개): 규칙 없음 {e[0]:.2f}, 규칙 {e[1]:.2f}, 반도체 때는 {industry.CHIP_JOB:.2f}배 {e[2]:.2f}. 실제 평균 {real.mean():+.2f}")

    cases = [None, *(c for _, a, b in PAIRS for c in (a, b))]
    need = [(k, c, s) for k in (None, *WIDTH) for c in cases for s in SEEDS]
    with Pool(4) as pool:
        got = np.array(pool.map(one, need, chunksize=1)).reshape(4, len(cases), len(SEEDS), 24, 6).mean(2)
    d = got[:, 1:] - got[:, :1]
    print("\n3. 엔진: 기준 세계와의 차이 (시드 1~8 평균). 비율 = 일자리 / 생산")
    print("                                        12달: 생산   소비  일자리  실업률   임금  비율 | 24달: 생산   소비  일자리  실업률   임금  비율  2년 살림(조)")
    ratio = lambda e: e[2] / e[0]
    for i, (name, _, _) in enumerate(PAIRS):
        for j, side in ((0, "좋은 쪽"), (1, "나쁜 쪽")):
            for k, title in enumerate(("v54", *WIDTH)):
                e = d[k, 2 * i + j]
                print(f"      {name + ' ' + side:<22}{title!s:>5} " + " |".join("".join(f"{v:7.2f}" for v in (*e[m, :5], ratio(e[m]))) for m in (11, 23)) + f"{e[23, 5]:9.1f}")
    print("      기준 세계 24달째 (생산, 소비, 일자리, 실업률): " + ", ".join(f"{t} {np.round(got[k, 0, 23, :4], 2).tolist()}" for k, t in enumerate(("v54", *WIDTH))))

    up, down = ratio(d[2, 0, 11]), ratio(d[2, 1, 11])
    print(f"      참고: 나쁜 쪽 비율은 {down:.2f}로 자료({DOWN:.2f})보다 크다. 실업률로 맞춘 Rule.okun이 만든 것이고 v55는 안 고쳤다(docs/model_spec.md)")
    verdict.within("매출이 1% 많을 때 늘리는 자리 (company.HIRE, %)", company.HIRE, *SPAN, "1995~2015년 GDP와 취업자 수의 우연 폭 90%")
    plain, _, rule = miss["취업자 수", "2016년~ 모두"]
    verdict.true(f"안 본 때(2016년~)의 취업자: 오차 {rule:.2f} < 규칙 없음 {plain:.2f}", rule < plain, "OECD 취업자 수. 규칙이 없을 때보다는 나아야 한다")
    verdict.within(f"세계 수요가 늘 때 일자리/생산 (v54 {ratio(d[0, 0, 11]):.2f})", up, 0.2, 0.75, "규칙의 폭 0~0.75 안에서, 0.2 아래면 규칙이 없는 것과 같다 (v55가 정함)")
    verdict.true(f"반도체 호황의 일자리/생산 {ratio(d[2, 2, 11]):.2f} < 세계 호황 {up:.2f}", ratio(d[2, 2, 11]) < up, "국회예산정책처 취업유발계수: 반도체 10억원에 1.5명, 제조업 4.7명")
    verdict.within("기준 세계의 실업률이 v54에서 달라진 폭 (%p)", got[2, 0, 23, 3] - got[0, 0, 23, 3], -0.05, 0.05, "평소에는 매출이 평소 그대로라 규칙이 거의 안 움직여야 한다 (v55가 정함)")
    verdict.done()
