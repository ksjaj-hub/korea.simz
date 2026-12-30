"""v31 탄소세·배출권 확인 (v35 배출 감소 포함): 부문별 더 내는 돈, 탄소세·탄소배당·배출권 값·유상할당 실험, 분위별 실질 소비. 코어 4개로 약 3분.
python3 carbon_check.py"""
from dataclasses import replace
from multiprocessing import Pool
import numpy as np
import carbon, korea
import verdict
from base import Policy, load

H = load()
SEEDS = range(1, 21)
CASES = {"기준": {}, "탄소세 1만원": dict(ctax=10000), "탄소세 5만원": dict(ctax=50000), "탄소세 5만원 + 배당": dict(ctax=50000, cback="equal"),
         "탄소세 5만원 + 전기요금 동결": dict(ctax=50000, elec=-11.4), "배출권 값 2배": dict(ets_x=2), "배출권 값 0.5배": dict(ets_x=0.5),
         "발전 유상할당 +30%p": dict(auction=30),
         "탄소세 1만원 (배출 반응 끔)": dict(ctax=10000, co2_react="off"), "탄소세 5만원 (배출 반응 끔)": dict(ctax=50000, co2_react="off"), "배출권 값 2배 (배출 반응 끔)": dict(ets_x=2, co2_react="off"),
         "기준 (탄소 끔)": dict(carbon="off"), "탄소세 5만원 (탄소 끔)": dict(carbon="off", ctax=50000)}


def one(args):
    name, seed = args
    kw = CASES[name]
    w = korea.build(H, seed, None, None, None)                  # lab.py처럼 기준으로 만든 뒤 정책을 바꾼다 (소비의 기준은 그대로)
    w.policy = replace(w.policy, **kw)
    if kw.get("cback", "none") != "none":
        korea.retax(w)                                          # 돌려받는 돈을 평소 생활비에도 (lab.py와 같게)
    for _ in range(24):
        korea.step(w)
    L = w.log
    q = [float(w.spent_real[w.rank == g].sum()) for g in range(5)]
    return dict(cpi=L[11]["cpi"], demand=np.mean([x["demand"] for x in L[:12]]), output=np.mean([x["output"] for x in L[:12]]), jobless=max(x["jobless"] for x in L),
                corp=sum(x["corp"] for x in L), fiscal=L[-1]["fiscal"], rate=L[-1]["rate"], q=q,
                co2=L[11]["co2"] - 100, co2_2=L[23]["co2"] - 100, paid=carbon.revenue(w) * 12 * w.scale * 1e-4)


if __name__ == "__main__":
    print("1. 부문별 더 내는 돈 (조/년)")
    for name, kw in (("탄소세 1만원", dict(ctax=10000)), ("배출권 값 2배", dict(ets_x=2)), ("발전 유상할당 +30%p", dict(auction=30))):
        c = carbon.cost(Policy(**kw))
        print(f"   {name:<14} 전환 {c[0]:.2f}  산업 {c[1]:.2f}  수송 {c[2]:.2f}  건물 {c[3]:.2f}  모두 {c.sum():.2f}  가계가 바로 {float((carbon.HH * c).sum()):.2f}")
    c = carbon.cost(Policy(ctax=50000))
    print(f"   탄소세 5만원의 전기값 = 전환 {c[0]:.1f}조 / 한전 판매 95.5조 = 요금 +{c[0] / 95.5 * 100:.1f}% (그래서 '전기요금 동결'은 elec −11.4)")
    print(f"   IND(회사 몫이 가계 값으로) {carbon.IND:.3f}, 탄소세 1만원이 결국 물가에: {(float((carbon.HH * carbon.cost(Policy(ctax=10000))).sum()) + carbon.IND * float(((1 - carbon.HH) * carbon.cost(Policy(ctax=10000))).sum())) / 1250 * 100:.3f}%")
    print("   견줄 것: 박종욱(2024) 5만원 생산비용 전산업 +1.17%·서비스업 +0.75% (모두 값에 얹을 때) → 1만원 0.15~0.23%")
    with Pool() as pool:
        got = pool.map(one, [(n, s) for n in CASES for s in SEEDS])
    r = {n: got[i * len(SEEDS):(i + 1) * len(SEEDS)] for i, n in enumerate(CASES)}
    print("\n2. 실험 (같은 시드 20개 평균, 기준과의 차이)")
    print(f"{'':<22}{'물가 1년':>8}{'소비 1년':>9}{'생산 1년':>9}{'실업 최대':>9}{'금리 2년':>9}{'살림 2년':>9}{'법인세 2년':>10}{'배출 1년%':>9}{'배출 2년%':>9}{'2년째 걷는 돈':>11}  분위별 실질 소비 2년 % (1 → 5분위)")
    for n, kw in CASES.items():
        if n.startswith("기준"):
            continue
        b = r["기준 (탄소 끔)" if kw.get("carbon") == "off" else "기준"]
        x = r[n]
        d = lambda k: np.mean([p[k] - a[k] for a, p in zip(b, x)])
        if n in ("탄소세 1만원", "탄소세 5만원"):
            k = 5 if "5" in n else 1
            verdict.within(f"{n}, 1년 뒤 물가 (%p)", d("cpi"), 0.15 * k, 0.234 * k, "박종욱 2024: 5만원에 생산비용 서비스업 +0.75 ~ 전산업 +1.17%")
        q = np.mean([[(p["q"][g] / a["q"][g] - 1) * 100 for g in range(5)] for a, p in zip(b, x)], 0)
        print(f"{n:<22}{d('cpi'):>+8.2f}{d('demand'):>+9.2f}{d('output'):>+9.2f}{d('jobless'):>+9.2f}{d('rate'):>+9.2f}{d('fiscal'):>+9.2f}{d('corp'):>+10.1f}{d('co2'):>+9.2f}{d('co2_2'):>+9.2f}{np.mean([p["paid"] for p in x]):>10.2f}조  " + " ".join(f"{v:+.2f}" for v in q))
    a, b = r["기준"], r["기준 (탄소 끔)"]
    same = all(x["cpi"] == y["cpi"] and x["q"] == y["q"] and x["fiscal"] == y["fiscal"] for x, y in zip(a, b))
    print("\n   배출 감소 (v35): 줄어드는 몫이 오래 가면 = 1 − exp(−SEMI × 값 신호 / 유로), 10년에 95% 감. 견줄 것: OECD(2022) 유로 10/톤에 오래 가면 −3.7%")
    for name, kw in (("탄소세 1만원", dict(ctax=10000)), ("탄소세 5만원", dict(ctax=50000)), ("배출권 값 2배", dict(ets_x=2)), ("발전 유상할당 +30%p", dict(auction=30))):
        g = carbon.goal(Policy(**kw))
        print(f"   {name:<14} 오래 가면 전환 −{g[0] * 100:.1f}% 산업 −{g[1] * 100:.1f}% 수송 −{g[2] * 100:.1f}% 건물 −{g[3] * 100:.1f}%, 모두 −{(carbon.E * g).sum() / carbon.E.sum() * 100:.2f}% ({(carbon.E * g).sum():.1f}백만 톤)")
    print(f"\n3. 기준 세계가 탄소를 넣기 전과 끝자리까지 같나: {same}")
    g = carbon.goal(Policy(ctax=10 * carbon.EUR))
    verdict.within("탄소 값 10유로에 오래 가면 주는 배출 (%)", -(carbon.E * g).sum() / carbon.E.sum() * 100, -4.7, -2.7, "OECD 2022: −3.7 (± 1은 v59가 정함)")
    verdict.true("탄소를 꺼도 기준 세계가 같음", same, "지금 제도와의 차이만 내는 규칙")
    verdict.done()
