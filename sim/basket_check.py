"""v23 품목 물가·전기요금 확인: 분위별 품목 몫, 전기요금 ±10%, 곡물·유가 급등 때 분위별 실질 소비.
v25 도시가스 요금·에너지바우처도. 코어 4개로 약 2분.
python3 basket_check.py"""
from multiprocessing import Pool
import numpy as np
import basket, commodity, korea
import verdict
from base import Policy, load

H = load()
SEEDS = range(1, 21)
CASES = {"기준": ({}, None), "전기요금 +10%": (dict(elec=10), None), "전기요금 −10%": (dict(elec=-10), None), "전기요금 +30%": (dict(elec=30), None),
         "곡물 급등": ({}, "grain"), "곡물 급등 (품목 끔)": (dict(basket="off"), "grain"), "기준 (품목 끔)": (dict(basket="off"), None),
         "유가 급등": ({}, "oil"), "유가 급등 (품목 끔)": (dict(basket="off"), "oil"),
         "가스요금 +10%": (dict(gas=10), None), "바우처 2배": (dict(voucher=2), None), "바우처 없앰": (dict(voucher=0), None),
         "전기·가스 +10%": (dict(elec=10, gas=10), None), "전기·가스 +10%, 바우처 2배": (dict(elec=10, gas=10, voucher=2), None)}


def one(args):
    name, seed = args
    kw, scen = CASES[name]
    w = korea.build(H, seed, Policy(**kw), None, None)
    if kw.get("voucher", 1.0) != 1.0:
        korea.retax(w)                                          # 지원금을 바꾸면 평소 생활비도 (lab.py와 같게)
    if scen == "grain":
        commodity.scenario(w, "grain_up")
    elif scen == "oil":
        w.oil_mood = 1.3
    for _ in range(24):
        korea.step(w)
    L = w.log
    q = [float(w.spent_real[w.rank == g].sum()) for g in range(5)]
    return dict(cpi=L[11]["cpi"], demand=np.mean([x["demand"] for x in L[:12]]), output=np.mean([x["output"] for x in L[:12]]), jobless=max(x["jobless"] for x in L),
                kepco=L[11]["kepco"] + L[11]["kogas"], corp=sum(x["corp"] for x in L), fiscal=L[-1]["fiscal"], q=q)


if __name__ == "__main__":
    w = korea.build(H, 1, None, None, None)
    print("1. 소비 중 품목 몫 (%, 가계동향조사 1·5분위, 가운데는 어림)")
    print(f"{'':<10}" + "".join(f"{k:>8}" for k in ("1분위", "2", "3", "4", "5분위", "평균")))
    for i, name in enumerate(("식료품", "차 기름", "연료비")):
        print(f"{name:<10}" + "".join(f"{v * 100:>8.1f}" for v in w.bshare[i]) + f"{w.bshare_avg[i] * 100:>8.1f}")
    print("   견줄 것: 소비자물가 석유류 몫 3.75%(2025년 기준 가중치), 가계동향 2025년 3분기 전체 식료품 45.7만 / 소비 약 290만 = 15.8%")
    ok = w.ev_amt > 0
    print(f"   에너지바우처 대상 {ok.sum() * w.scale:.1f}만 가구 (실제 약 145만), 평균 {w.ev_amt[ok].mean():.1f}만원 (실제 36.7만), 모두 {w.ev_amt.sum() * w.scale * 1e-4:.2f}조, "
          + "분위별 대상 % " + " ".join(f"{(ok & (w.rank == g)).sum() / ok.sum() * 100:.0f}" for g in range(5)))
    survey = "가계동향조사 2025년 3분기"
    verdict.near("식료품 몫 (%)", w.bshare_avg[0] * 100, 15.8, 0.15, survey)
    verdict.near("차 기름 몫 (%)", w.bshare_avg[1] * 100, 3.75, 0.15, "소비자물가 석유류 가중치 2025년 기준")
    verdict.near("에너지바우처 대상 (만 가구)", ok.sum() * w.scale, 145, 0.05, "산업통상부 2026 (맞춤)")
    verdict.near("에너지바우처 평균 (만원)", w.ev_amt[ok].mean(), 36.7, 0.05, "산업통상부 2026")
    with Pool() as pool:
        got = pool.map(one, [(n, s) for n in CASES for s in SEEDS])
    r = {n: [g for g in got[i * len(SEEDS):(i + 1) * len(SEEDS)]] for i, n in enumerate(CASES)}
    print("\n2. 실험 (같은 시드 20개 평균, 기준과의 차이)")
    print(f"{'':<18}{'물가 1년':>8}{'소비 1년':>9}{'생산 1년':>9}{'실업 최대':>9}{'요금 1년':>9}{'살림 2년':>9}{'법인세 2년':>10}  분위별 실질 소비 2년 % (1 → 5분위)")
    for n, (kw, scen) in CASES.items():
        if n.startswith("기준"):
            continue
        b = r["기준 (품목 끔)" if kw.get("basket") == "off" else "기준"]
        x = r[n]
        d = lambda k: np.mean([p[k] - a[k] for a, p in zip(b, x)])
        if n in ("전기요금 +10%", "가스요금 +10%"):
            real = 0.22 if n[0] == "전" else 0.16
            verdict.within(f"{n}, 1년 뒤 물가 (%p)", d("cpi"), real - 0.05, real + 0.05, f"임슬예 외 2013: {real} (± .05는 v59가 정함)")
        q = np.mean([[(p["q"][g] / a["q"][g] - 1) * 100 for g in range(5)] for a, p in zip(b, x)], 0)
        print(f"{n:<18}{d('cpi'):>+8.2f}{d('demand'):>+9.2f}{d('output'):>+9.2f}{d('jobless'):>+9.2f}{d('kepco'):>+9.1f}{d('fiscal'):>+9.2f}{d('corp'):>+10.1f}  " + " ".join(f"{v:+.2f}" for v in q))
    print("   요금 1년 = 한전 + 가스(미수금 줄이는 몫). 전기요금 10%의 물가 효과: 연구 +0.22%, 도시가스 10%는 +0.16%(임슬예 외 2013, 2011년 산업연관표). 한전 판매수익 95.5조(2025)")
    a, b = r["기준"], r["기준 (품목 끔)"]
    assert all(np.isclose(x["cpi"], y["cpi"]) and np.isclose(x["demand"], y["demand"]) for x, y in zip(a, b)), "기준 세계가 v22와 달라졌다"
    print("기준 세계의 물가·소비는 품목을 꺼도 같다 (분위별 실질 소비만 그 집 물가로 나눔)")
    verdict.true("품목을 꺼도 기준 세계의 물가·소비가 같음", True, "분위별 실질 소비만 바꾸는 규칙 (assert)")
    poor = lambda n: np.mean([p["q"][0] / a["q"][0] for a, p in zip(r["기준"], r[n])]) < np.mean([p["q"][4] / a["q"][4] for a, p in zip(r["기준"], r[n])])
    verdict.true("전기요금이 오르면 1분위가 5분위보다 더 줄어듦", poor("전기요금 +10%"), "가계동향: 연료비 몫 1분위 4.6%, 5분위 2.1%")
    verdict.true("유가가 오르면 5분위가 1분위보다 더 줄어듦", not poor("유가 급등"), "가계동향: 차 기름 몫 1분위 2.2%, 5분위 3.8%")
    verdict.done()
