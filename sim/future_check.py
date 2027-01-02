"""v19 장기 모드 점검: 건강보험·장기요양·국가채무·지역이 기관 전망을 얼마나 다시 그리는지, 24개월 엔진과 이으면 무엇이 달라지는지.
실행: python3 future_check.py          (정책 50년 계속 표는 24개월 실험을 시드 8개로 돌려 1분쯤 걸린다)
      python3 future_check.py fit      (HI_X, LTC_X를 기재부 2065년 수지에 다시 맞춘다)"""
import sys
from multiprocessing import Pool
import numpy as np
import future as F
import longrun as L
import verdict
from base import load


def at(r, k, y):
    return r[k][y - L.START]


def funds_table(r):
    print("건강보험·장기요양 (조원, 명목)                        [모형 / 기관]")
    print(f"  건강보험 2026년 수지 {at(r, 'hi_res', 2026) - at(r, 'hi_res', 2025):+.1f}조 (건보공단 전망 −4.1), 2028년 {at(r, 'hi_res', 2028) - at(r, 'hi_res', 2027):+.1f}조 (−5.3)")
    print(f"  건강보험 준비금 소진 {r['hi_empty']} (기재부 제3차 장기재정전망 2033), 2065년 수지/GDP {at(r, 'hi_bal_gdp', 2065):.2f}% (−2.99, 맞춤)")
    print(f"  건강보험 보험료율 2040년 {at(r, 'hi_rate', 2040):.2f}% (법정 상한 8%), 수지를 맞추는 보험료율 2040년 {at(r, 'hi_need', 2040):.1f}%, 2072년 {at(r, 'hi_need', 2072):.1f}%")
    print(f"  장기요양 준비금 소진 {r['ltc_empty']} (기재부 2030), 2065년 수지/GDP {at(r, 'ltc_bal_gdp', 2065):.2f}% (−1.72, 맞춤), 2065년 지출 {at(r, 'ltc_spend', 2065):.0f}조 (건보공단 추계 203조)")
    print(f"  장기요양 인정자 2025년 {at(r, 'ltc_who', 2025):.0f}만 (123.5만), 2050년 {at(r, 'ltc_who', 2050):.0f}만, 2072년 {at(r, 'ltc_who', 2072):.0f}만")


def debt_table(r, old, cells):
    print("\n국가채무 (D1, GDP 대비 %)                              [모형 / 기관]")
    years = (2025, 2027, 2030, 2040, 2050, 2065, 2072)
    line = lambda x: "".join(f"{at(x, 'debt_ratio', y):7.1f}" for y in years)
    print("  해                            2025   2027   2030   2040   2050   2065   2072")
    print("  모형                        " + line(r))
    print("  모형, 반도체 값이 되돌아가면" + line(old) + "   (GDP가 옛 전망대로. v55까지의 기본)")
    print("  기관, 새 GDP                   -   41.9   42.5      -      -      -      -   (정부 1,509.5조 ÷ 3,602조 / 예산정책처 중기 전망)")
    print("  기관, 옛 GDP                49.0   48.0   49.0      -      -  156.3  173.0   (결산·확정 예산·계획 / 기재부 2065 / 예산정책처 2072)")
    print(f"  2065년 빚 {at(r, 'debt', 2065):,.0f}조 (옛 GDP 전망 {at(old, 'debt', 2065):,.0f}조), 건강보험 수지/GDP를 옛 GDP로 나누면 {at(old, 'hi_bal_gdp', 2065):.2f}% (기재부 −2.99)")
    print(f"  관리재정수지/GDP 2040년 {at(r, 'balance', 2040):.1f}%, 2065년 {at(r, 'balance', 2065):.1f}% (기재부 2065년 −5.9%)")
    print(f"  실질 성장률 2040년 {at(r, 'growth', 2040):.2f}%, 2065년 {at(r, 'growth', 2065):.2f}% (기재부 2065년 0.3%)")
    m = F.run(dict(plan="v55"), cells=cells, start=(2025, 0.491, -0.042))
    print(f"  기재부와 같은 출발(2025년 49.1%, 관리재정수지 −4.2%, 옛 GDP)이면 2065년 {at(m, 'debt_ratio', 2065):.0f}% (기재부 156.3%)")
    for name, c in (("생산성 +0.9%p (기재부 성장률쯤)", dict(prod=0.9)), ("국채 금리 2.5%", dict(debt_rate=0.025)), ("둘 다", dict(prod=0.9, debt_rate=0.025))):
        m = F.run(dict(c, plan="v55"), cells=cells, start=(2025, 0.491, -0.042))
        print(f"    └ {name:<24s} {at(m, 'debt_ratio', 2065):5.0f}%")


def region_table(r):
    print("\n지역 (통계청 시도별 장래인구추계 몫 × 모형 전국 인구)")
    print(f"  서울 인구 2025 {at(r, 'seoul', 2025):.0f}만 → 2052 {at(r, 'seoul', 2052):.0f}만 (통계청 934 → 793) → 2072 {at(r, 'seoul', 2072):.0f}만")
    print(f"  수도권 인구 몫 {at(r, 'capital_share', 2025):.1f}% → {at(r, 'capital_share', 2052):.1f}% → {at(r, 'capital_share', 2072):.1f}%")
    print(f"  65세 이상 비중: 수도권 {at(r, 'capital_old', 2025):.1f}% → {at(r, 'capital_old', 2072):.1f}%, 비수도권 {at(r, 'rest_old', 2025):.1f}% → {at(r, 'rest_old', 2072):.1f}%")
    print("  2052년 65세 이상 비중 높은 시도: " + ", ".join(f"{n} {s:.1f}%" for n, s, _ in r["sido_2052"][:3]) + " / 낮은 곳: " + ", ".join(f"{n} {s:.1f}%" for n, s, _ in r["sido_2052"][-2:]))


def bridge_table(r, cells, pop):
    reg, _ = F.regions(pop, F.regions_data())
    f = F.weights(pop, reg)
    workers = F.economy(pop)[0]
    print("\n24개월 엔진의 가구 장부를 미래 나이 구조로 다시 센 지수 (2025 = 1, 임금 수준 그대로)")
    print("  해     일하는 사람  보험료 바탕(ABM)  소득세(ABM)  기초연금(ABM 65+칸)  기초연금(장기 모드)")
    basic = np.array(r["basic"]) / L.index()[0]
    for y in (2030, 2040, 2050, 2072):
        i = y - L.START
        g = f[i] @ cells["grant"] / cells["grant"].sum()
        print(f"  {y}     {workers[i] / workers[0]:.3f}         {f[i] @ cells['hbase'] / cells['hbase'].sum():.3f}            {f[i] @ cells['tax'] / cells['tax'].sum():.3f}"
              f"          {(f[i] @ np.where(np.arange(10) >= 8, cells['grant'], 0)) / cells['grant'][8:].sum():.3f}               {basic[i] / basic[0]:.3f}")


def trial(c):
    import lab
    return lab.experiment(load(), c, seeds=range(1, 9))


def carry_table(H, cells, base):
    print("\n24개월 정책을 50년 계속하면: 국가채무/GDP 차이 (%p, 시드 8개 중앙값)")
    print("  정책                         2년 살림   2030   2050   2072")
    cases = [("기초연금 35.91→45만원", {"basic": 45.0}), ("소득세 모든 구간 +1%p", {"tax_shift": 0.01}), ("부가세 10→12%", {"vat": 0.12}),
             ("아동수당 10→20만원", {"child": 20.0}), ("경기 걱정 + 쿠폰 20만원", {"coupon": 20.0, "scenario": "worry"}),
             ("소득세 +1%p, 더 걷은 만큼 씀", {"tax_shift": 0.01, "budget": "spend"}), ("국민연금 10→11.5% (연금 몫 뺌)", {"pension": 0.115})]
    with Pool() as pool:
        results = pool.map(trial, [c for _, c in cases], chunksize=1)
    for (name, c), r in zip(cases, results):
        fis = [m[1] for m in r["series"]["fiscal"]["diff"]]
        out = F.run({}, cells=cells, lab=dict(c=c, fiscal=fis, homes=H))
        print(f"  {name:<28s} {fis[23]:+7.1f}조 " + "".join(f"{at(out, 'debt_ratio', y) - at(base, 'debt_ratio', y):+7.2f}" for y in (2030, 2050, 2072)))


if __name__ == "__main__":
    H = load()
    cells = F.micro(H)
    if sys.argv[1:] == ["fit"]:
        print("HI_X, LTC_X =", F.fit(cells=cells))
        sys.exit()
    r = F.run({}, cells=cells)
    old = F.run(dict(plan="v55"), cells=cells)                    # GDP가 2025-09 기관 전망 때의 옛 전망대로
    pop = L.people(L.load(), {**L.DEFAULT})["pop"].sum(axis=1)
    funds_table(r)
    debt_table(r, old, cells)
    region_table(r)
    bridge_table(r, cells, pop)
    carry_table(H, cells, r)
    moef, nabo = "기재부 제3차 장기재정전망 (2025-09)", "국회예산정책처 (2025-09)"
    verdict.within("건강보험 준비금이 바닥나는 해", r["hi_empty"], 2031, 2035, f"{moef} 2033 ± 2")
    verdict.within("장기요양 준비금이 바닥나는 해", r["ltc_empty"], 2029, 2031, f"{moef} 2030 ± 1")
    verdict.near("장기요양 2065년 지출 (조)", at(r, "ltc_spend", 2065), 203, 0.15, "건보공단 추계 203")
    verdict.near("장기요양 인정자 2025년 (만)", at(r, "ltc_who", 2025), 123.5, 0.05, "건보공단 123.5")
    # 2025-09 기관 전망은 옛 GDP로 나눈 값이라 옛 GDP로 돌린 모형과 견준다 (v56). 새 GDP로 낸 먼 앞날 전망은 아직 어느 기관에도 없다
    verdict.within("나랏빚 2030년, 새 GDP (GDP의 %)", at(r, "debt_ratio", 2030), 41.5, 43.5, "국회예산정책처 중기 전망 42.5 ± 1")
    verdict.near("나랏빚 2065년, 옛 GDP (GDP의 %)", at(old, "debt_ratio", 2065), 156.3, 0.15, moef)
    verdict.near("나랏빚 2072년, 옛 GDP (GDP의 %)", at(old, "debt_ratio", 2072), 173.0, 0.15, nabo)
    verdict.near("서울 인구 2052년 (만)", at(r, "seoul", 2052), 793, 0.02, "통계청 시도별 장래인구추계")
    verdict.done()
