"""산업·수출·환율·부가세(K5) 점검.

실행: python3 industry_check.py
"""
import numpy as np
from base import Policy, load
from korea import build, run
import industry, lab, verdict

homes = load()
SEEDS = range(1, 21)


def show():
    w = build(homes, 1, Policy(), None, None)
    real = industry.EMP / industry.EMP.sum()
    print("산업              모형 일자리  실제(2026-10)  일감: 소비  정부  투자  수출")
    for s, name in enumerate(industry.NAMES):
        print(f"  {name:<14}{w.weight[s] * 100:6.1f}%  {real[s] * 100:8.1f}%      " + "  ".join(f"{x * 100:4.0f}" for x in industry.SHARE[s]))
    verdict.within("산업별 일자리 몫이 가장 크게 어긋난 폭 (%p)", np.abs(w.weight - real).max() * 100, 0, 1, "국가데이터처 고용동향 2026-10")
    verdict.near("최종수요 10억원당 일자리 (명)", industry.EMP.sum() / industry.DEMAND.sum(), 8.2, 0.15, "한국은행 2023년 산업연관표 취업유발계수")
    jobs = (industry.EMP[:, None] * industry.SHARE).sum(0)
    per = jobs / industry.DEMAND                                     # 천명 / 조원 = 명 / 10억원
    print("최종수요 10억원당 일자리(명): 소비 {:.1f}, 정부 {:.1f}, 투자 {:.1f}, 수출 {:.1f}, 전체 {:.1f} (한국은행 취업유발계수 8.2, 상근 환산 기준)".format(*per, industry.EMP.sum() / industry.DEMAND.sum()))
    print("일자리가 어디서 오나: " + ", ".join(f"{k} {v * 100:.0f}%" for k, v in zip(("소비", "정부", "투자", "수출"), jobs / jobs.sum())))
    w = run(homes, 12, 1, Policy())
    vat = w.spent.sum() * w.scale * 1e-4 * industry.TAXABLE * 0.1 / 1.1
    print(f"가계 소비에 붙는 부가세 1년 {vat:.1f}조 (2025년 부가세 전체 79.2조, 정부·투자 쪽에서도 걷는다)")


def scenario(name, c=None, months=24):
    c = {**lab.BASE26, "auto": True, **(c or {})}
    b = [lab.world(homes, s, {**c, "scenario": "none"}, months) for s in SEEDS]
    p = [lab.world(homes, s, {**c, "scenario": name}, months) for s in SEEDS]
    d = {k: np.median([np.array(y["series"][k]) - np.array(x["series"][k]) for x, y in zip(b, p)], 0) for k in lab.SERIES}
    return d


def policy(c):
    r = lab.experiment(homes, c, seeds=SEEDS)
    return {k: np.array([m[1] for m in v["diff"]]) for k, v in r["series"].items()}


def sectors(policy, months=12):
    """정책(또는 상황) 뒤 산업별 일하는 사람 변화 (%)."""
    out = []
    for s in SEEDS:
        a, b = build(homes, s, Policy(), None, None), build(homes, s, policy, None, None)
        if getattr(policy, "_scenario", None):
            industry.scenario(b, policy._scenario)
        from korea import step
        for _ in range(months):
            step(a); step(b)
        out.append([((b.firm >= 0) & (b.sector[np.maximum(b.firm, 0)] == k)).sum() / max(((a.firm >= 0) & (a.sector[np.maximum(a.firm, 0)] == k)).sum(), 1) - 1 for k in range(7)])
    return np.median(out, 0) * 100


if __name__ == "__main__":
    show()
    for name, label in (("export", "수출 급감 (세계 수요 −10%)"), ("won", "원화 약세 (환율 +10%)")):
        d = scenario(name)
        print(f"\n{label}, 중앙은행 자동: 실업률 최대 {max(d['jobless'], key=abs):+.2f}%p, 물가 9달 {d['cpi'][8]:+.2f}%p·12달 {d['cpi'][11]:+.2f}%p, 소비 최대 {max(d['demand'], key=abs):+.2f}%p, 서울 집값 2년 {d['seoul'][-1]:+.2f}%")
        if name == "won":
            verdict.within("환율 +10%, 9달 뒤 물가 (%p)", d["cpi"][8], 0.11, 0.36, "한국은행 2025-02: 단기 0.28, 장기 0.19 (± 0.08은 v59가 정함)")
    p = Policy()
    p._scenario = "export"
    fall = sectors(p)
    print("  수출 급감 1년 뒤 산업별 일하는 사람(%): " + ", ".join(f"{n} {x:+.1f}" for n, x in zip(industry.NAMES, fall)))
    verdict.true("수출이 줄면 제조업 일자리가 가장 많이 준다", np.argmin(fall) == industry.NAMES.index("제조업"), "제조업 일감의 절반이 수출")
    for vat in (0.12, 0.08):
        d = policy({"vat": vat})
        print(f"\n부가세 10% → {vat * 100:.0f}%: 물가 1년 {d['cpi'][11]:+.2f}%p(전가 {industry.VPASS:.0%}·과세 몫 {industry.TAXABLE:.1%} → 바로 {industry.TAXABLE * industry.VPASS * ((1 + vat) / 1.1 - 1) * 100:+.2f}%), "
              f"2년 나라 살림 {d['fiscal'][-1]:+.1f}조, 소비 최대 {max(d['demand'], key=abs):+.2f}%p, 실업률 최대 {max(d['jobless'], key=abs):+.2f}%p")
        full = industry.TAXABLE * ((1 + vat) / 1.1 - 1) * 100
        verdict.within(f"부가세 {vat:.0%}, 1년 뒤 물가 (다 얹었을 때를 1로)", d["cpi"][11] / full, 0.5, 1.0, "값에 얹는 몫은 0보다 크고 다 얹은 것을 못 넘는다. 아래 끝 .5는 v59가 정함")
        verdict.true(f"부가세 {vat:.0%}, 나라 살림이 세율과 같은 쪽", (d["fiscal"][-1] > 0) == (vat > 0.1), "세율을 올리면 더 걷힌다")
    verdict.done()
