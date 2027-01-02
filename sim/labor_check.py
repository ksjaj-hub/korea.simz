"""노동(K3) 검증: 임금 구간 분포, 최저임금 미만율·영향률을 실제와 견주고, 2018년 같은 큰 인상(+16.4%)의 고용효과와 최저임금 받는 집의 소득·소비(v49)를 연구와 비교한다.
실행: python3 labor_check.py          (고용효과 실험은 시드 20개 짝 비교, 4코어 약 1분)"""
from dataclasses import replace
from multiprocessing import Pool
import numpy as np
from base import Policy, load
from korea import build, retax, step
from self_emp import SEEN_U, U0
import labor
import verdict

REAL_BINS = [9.6, 9.9, 30.6, 22.4, 11.2, 16.3]        # 2025 상반기 지역별고용조사 (%)


def show(w):
    m = np.concatenate([w.wage1[w.wage1 > 0], w.wage2[w.wage2 > 0]]) / 12 / labor.BONUS
    h = np.histogram(m, [0, 100, 200, 300, 400, 500, 1e9])[0] / len(m) * 100
    print(f"임금근로자 {len(m) * w.scale:.0f}만 명 (실제 2,241.5만), 일하는 집 {w.earner.sum() * w.scale:.0f}만")
    print("월 임금 구간(만원)  <100  100~200  200~300  300~400  400~500  500+")
    print("모형              " + "  ".join(f"{x:5.1f}" for x in h))
    print("실제              " + "  ".join(f"{x:5.1f}" for x in REAL_BINS))
    verdict.within("임금 구간이 어긋난 사람 몫 (%)", np.abs(h - REAL_BINS).sum() / 2, 0, 10, "2025년 상반기 지역별고용조사. 10%는 v59가 정함")
    verdict.within("최저임금 미만율 (%)", labor.below(w) * 100, 11.4, 13.4, "경제활동인구조사 부가조사 12.4 (맞춤)")
    verdict.within("2026년 영향률 (%)", labor.impact(w) * 100, 3.5, 5.5, "보도 4.5 (맞춤)")
    hw = w.hourly[w.hourly > 0]
    print(f"최저임금 미만율(2025년 10,030원 기준) {labor.below(w) * 100:.1f}% (실제 12.4%, 맞춤)")
    print(f"2026년 영향률(최저임금을 지키는 사람 중 10,030~10,320원) {labor.impact(w) * 100:.1f}% (보도 4.5%, v15부터 SPIKE로 맞춤 C. v14 2.2%)")
    h26 = np.concatenate([np.where(w.hourly[j] >= labor.MW_2025, np.maximum(w.hourly[j], labor.MW_2026), w.hourly[j])[w.hourly[j] > 0] for j in range(2)])
    print(f"2027년 영향률(2026년 시급으로, 맞추지 않은 확인용): 지키는 사람 중 10,320~10,700원 {((h26 >= labor.MW_2026) & (h26 < 1.07)).sum() / (h26 >= labor.MW_2026).sum() * 100:.1f}% (고용형태별 3.8%), "
          f"모든 사람 중 10,700원 미만 {(h26 < 1.07).mean() * 100:.1f}% (경제활동인구조사 부가조사 13.3%). 모형엔 일반 임금 상승이 없어 높게 나온다")
    for mw, name in ((1.07, "2027년 10,700원"), (1.201, "+16.4% (2018년 같은 인상)")):
        print(f"{name}: 오르는 사람 {((hw >= labor.MW_2025) & (hw < mw)).mean() * 100:.1f}%, "
              f"일하는 시간이 그대로면 1년 근로소득 합계 +{labor.raise_to(w, mw).sum() / (w.wage1 + w.wage2).sum() * 100:.2f}%, "
              f"시간이 줄어(v52) 덜 받는 몫 −{(labor.lost_hours(w, mw) * (np.array((w.wage1, w.wage2)) + labor.raise_to(w, mw))).sum() / (w.wage1 + w.wage2).sum() * 100:.2f}%")


def effect(mw, seeds=range(1, 21)):
    """최저임금 mw의 12개월 뒤 일하는 사람 변화 (%)."""
    from lab import BASE26 as BASE, world
    homes = load()
    with Pool() as pool:
        a = pool.starmap(world, [(homes, s, {**BASE, "auto": False}) for s in seeds])
        b = pool.starmap(world, [(homes, s, {**BASE, "auto": False, "min_wage": mw}) for s in seeds])
    jobs = lambda r, m: 100 - U0 - (r["series"]["jobless"][m] - U0) / SEEN_U    # 줄어든 일자리는 SEEN_U만 실업률에 잡힌다 (v48)
    return [[(jobs(y, m) - jobs(x, m)) / jobs(x, m) * 100 for x, y in zip(a, b)] for m in (11, 23)]


def near(seed, mw=1.201):
    """최저임금의 0.9~1.1배를 받는 사람이 있는 집이 나머지 집보다 첫해에 더 늘린 세후 소득과 소비 (%). 실제 가구를 이중차분한 연구와 견준다 (v49)."""
    got = []
    for new in (None, mw):
        w, income = build(load(), seed, Policy(auto_rate=False), None, None), 0
        if new:
            w.policy = replace(w.policy, min_wage=new)
            retax(w)                                             # 화면(lab.world)처럼 첫 달 전에 바꾼다
        for _ in range(12):
            step(w)
            income = income + w.net
        got.append((income, w.spent))
    me, out = ((w.hourly >= 0.9 * labor.MW_2026) & (w.hourly <= 1.1 * labor.MW_2026)).any(0), []
    for a, b in zip(*got):
        ok = (a > 0) & (b > 0)                                   # 가게가 크게 밑져 1년 소득이 0보다 적은 집은 로그를 못 내니 뺀다
        x = 100 * np.log(b[ok] / a[ok])
        out.append(float(x[me[ok]].mean() - x[~me[ok]].mean()))
    return out


def okun(seed, cut=0.02):
    """가계 소비를 처음부터 cut만큼 줄였을 때 첫해 평균: 생산(w.level)이 1% 줄 때 실업률이 오르는 폭 (%p).
    v58까지는 소비 × 0.49로 나눴다(산업을 넣기 전의 몫). 지금 생산은 소비가 1% 줄 때 0.30%만 주니 반응이 실제보다 작아 보였다 (v59)."""
    homes, runs = load(), []
    for c in (0, cut):
        w = build(homes, seed, Policy(auto_rate=False), None, None)
        w.usual = w.usual * (1 - c)
        got = []
        for _ in range(12):
            step(w)
            got.append((w.log[-1]["jobless"], 100 * w.level))
        runs.append(np.mean(got, 0))
    jobless, level = runs[1] - runs[0]
    return jobless / -level


if __name__ == "__main__":
    w = build(load(), 1, None, None, None)
    now = labor.PART
    print("C값 PART 다시 찾기:", labor.fit(w), "지금 값", now)
    labor.PART = now
    now = labor.SPIKE
    print("C값 SPIKE 다시 찾기:", labor.fit_spike(w), "지금 값", now)
    labor.SPIKE = now
    show(build(load(), 1, None, None, None))
    for mw, name in ((1.07, "2027년 10,700원 (+3.7%)"), (1.201, "+16.4% (2018년 같은 인상)")):
        y1, y2 = effect(mw)
        print(f"{name}: 일하는 사람 1년 뒤 {np.median(y1):+.2f}% (80% 범위 {np.percentile(y1, 10):+.2f}~{np.percentile(y1, 90):+.2f}), 2년 뒤 {np.median(y2):+.2f}%")
        if mw > 1.1:
            verdict.within("+16.4%에 1년 뒤 일하는 사람 (%)", np.median(y1), -1.74, 0, "한국 연구 5편의 폭 (강창희 2021 −1.74 ~ 홍민기·황선웅 2019 뚜렷한 감소 없음)")
    print("연구(2018년 +16.4%): KDI 사전 추정 −0.2~−0.4%(외국 탄력성을 빌림), 강창희(2021) −1.50~−1.74%, 김낙년(2019) 약 −0.8%(최저임금 1%에 −0.05%), "
          "김태훈(2019) 약 −0.5%(뚜렷하지 않음), 홍민기·황선웅(2019) 뚜렷한 감소 없음. 연구별 단위 바꾸기는 elast_check.py (v51)")
    with Pool() as pool:
        income, spent = np.mean(pool.map(near, range(1, 9)), 0)
    print(f"+16.4%에 최저임금 근처 집이 나머지 집보다 첫해에 더 번 폭 {income:+.1f}%, 더 쓴 폭 {spent:+.1f}% "
          "(2018년 실제, 노동패널 이중차분, 괄호는 표준오차: 소득 +3.4%(2.7)·+2.9%(2.7), 소비 −0.4%(1.9)·−1.8%(1.7). 김재호·정주연 2020 표 5·6)")
    with Pool() as pool:
        u = float(np.mean(pool.map(okun, range(1, 25))))
    print(f"가계 소비 2% 감소 → 생산 1% 감소당 일자리를 잃는 몫 {u / SEEN_U:.2f}%p (오쿤 계수 2~4 → 0.25~0.5%p), "
          f"그중 {SEEN_U:.0%}만 실업자로 잡혀 실업률 {u:+.2f}%p (v48, 견줄 것: GDP 1%에 0.05~0.09%p, 2003~2026년 분기)")
    study = "김재호·정주연 2020, 노동패널 (계수 ± 1.96 × 표준오차)"
    verdict.within("최저임금 근처 집이 더 번 폭 (%)", income, 3.4 - 1.96 * 2.7, 3.4 + 1.96 * 2.7, f"{study} 표 5")
    verdict.within("최저임금 근처 집이 더 쓴 폭 (%), 첫 식", spent, -0.4 - 1.96 * 1.9, -0.4 + 1.96 * 1.9, f"{study} 표 5")
    verdict.within("최저임금 근처 집이 더 쓴 폭 (%), 둘째 식", spent, -1.8 - 1.96 * 1.7, -1.8 + 1.96 * 1.7, f"{study} 표 6",
                   known="모형의 소비가 더 는다. 표본이 작아 두 식이 서로 다르고, 옮기는 몫 MW_ADJUST의 폭(0~1)이 답의 폭에 들어 있다")
    strong = "Rule.okun 0.6을 소비 × 0.49로 나눠 맞춘 탓에 생산으로 재면 세다. 0.4면 일자리 0.35%, 실업률 0.10%p. 낮추면 불황 답이 모두 바뀌어 따로 고칠 일이다 (docs/model_spec.md 6장 okun)"
    verdict.within("생산 1%에 잃는 일자리 (%p)", u / SEEN_U, 0.25, 0.5, "오쿤 계수 2~4 (유경준·류덕현 2012)", known=strong)
    verdict.within("생산 1%에 실업률 (%p)", u, 0.045, 0.095, "GDP 1%에 0.05~0.09%p (2003~2026년 분기)", known=strong)
    verdict.done()
