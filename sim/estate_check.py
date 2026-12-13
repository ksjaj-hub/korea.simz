"""v14 검사: 보유세를 고지 실적과, 전세를 2022~23년 역전세와 비교하고, 공급·보유세·갭투자 실험을 한다.
실행: python3 estate_check.py   (코어 여러 개로 약 3분)
"""
from multiprocessing import Pool
import numpy as np
import estate
from base import OWN, Policy, load
from korea import build, run

H = load()
SEEDS = range(1, 21)


def static():
    w = build(H, 1, None, None, None)
    s = w.scale * 1e-4                                       # 모형 만원 → 조
    p, j = w.T0
    homes = (w.tenure == OWN) + w.units
    pay = j > 0
    print("1. 보유세 (2026년 법, 처음 집값) — 모형 / 실제")
    print(f"   종부세 개인 주택분 {j.sum() * s:.2f}조 / 1.33조(고지, 법인 뺌), 대상 {pay.sum() * w.scale:.1f}만 / 66.9만, 서울 몫 {(pay & (w.region == 0)).sum() / pay.sum() * 100:.0f}% / 63%")
    print(f"   1주택 {(pay & (homes == 1)).sum() * w.scale:.1f}만명 {j[homes == 1].sum() * s:.2f}조 / 23.1만명 0.37조, 다주택 {(pay & (homes >= 2)).sum() * w.scale:.1f}만명 {j[homes >= 2].sum() * s:.2f}조 / 43.8만명 0.97조")
    print(f"   재산세(지방교육세 뺀 어림) 서울 {p[w.region == 0].sum() * s / 1.15:.1f}조 / 약 3.7조(2026년 7월 1.95조의 약 2배), 전국 {p.sum() * s / 1.15:.1f}조")
    print(f"   다주택 가구 {((w.units > 0) & (w.tenure == OWN)).sum() / (w.tenure == OWN).sum() * 100:.0f}% / 26%, 세 놓은 집 {w.units.sum() * w.scale:.0f}만 채, 모형 안 집주인을 둔 세입자 {(w.lord >= 0).sum() / (w.tenure != OWN).sum() * 100:.0f}%")
    for yr in (1, 2):
        w.policy = Policy(jongbu="2027")
        _, j27 = estate.taxes(w, "2027", np.ones(2), yr)
        print(f"   2026-12 개정법 {2026 + yr}년: 종부세 {(j27 - j).sum() * s:+.2f}조 (정부 추계 토지·법인 포함 {('+0.8', '+1.9')[yr - 1]}조), 대상 {(j27 > 0).sum() * w.scale:.1f}만명")


def pair(args):
    seed, pol, base, months = args
    a, b = run(H, months, seed, base), run(H, months, seed, pol)
    return [{k: b.log[m][k] - x[k] for k in x} for m, x in enumerate(a.log)], b.log


def diff(name, pol, base=None, months=24, keys=("seoul", "rest", "jeonse", "jeonse_rest", "own", "demand", "hold")):
    with Pool() as pool:
        out = pool.map(pair, [(s, pol, base or Policy(), months) for s in SEEDS])
    d = {k: np.array([[m[k] for m in o[0]] for o in out]) for k in keys}
    row = "  ".join(f"{k} {np.median(d[k][:, 11]):+.2f}/{np.median(d[k][:, -1]):+.2f}" for k in keys if k != "hold")
    hold = d["hold"].sum(1) if "hold" in d else None
    print(f"   {name}: 12/24개월 차이  {row}" + (f"  보유세 24개월 합 {np.median(hold):+.2f}조" if hold is not None else ""))
    return d, [o[1] for o in out]


if __name__ == "__main__":
    static()
    print("2. 정책 실험 (같은 시드 20개 짝, 중앙값. 집값·전세는 %, 자가율은 %p)")
    diff("종부세 2026-12 개정법", Policy(jongbu="2027"))
    diff("종부세 2배", Policy(jongbu_x=2))
    diff("종부세 없앰", Policy(jongbu="none"))
    diff("재산세 2배", Policy(prop_x=2))
    diff("입주 물량 +30%", Policy(supply=0.3))
    diff("입주 물량 −30%", Policy(supply=-0.3))
    diff("서울 갭투자 허용", Policy(gap_ban=False))
    print("3. 2022~23년 같은 금리 충격: 기준금리 +2.5%p (중앙은행 고정)")
    d, logs = diff("금리 +2.5%p", Policy(shock=2.5, auto_rate=False), Policy(auto_rate=False), keys=("seoul", "rest", "jeonse", "jeonse_rest"))
    rev = np.array([[m["reverse"] for m in l] for l in logs])
    stuck = np.array([[m["stuck"] for m in l] for l in logs])
    print(f"   역전세(새 전세금 < 2년 전) 재계약 몫: 6개월 {np.median(rev[:, 5]):.0f}%, 15개월 {np.median(rev[:, 14]):.0f}%, 24개월 {np.median(rev[:, 23]):.0f}%"
          f"  (실제 2022-01 25.9% → 2023-04 52.4%. 부동산원 주택종합 전세 2022-01부터 서울 12개월 −9.3%, 24개월 −11.4%, 그 외 −7.4%, −10.1%)")
    print(f"   보증금을 돌려주려 빚을 낸 다주택자의 세입자: 24개월 합 {np.median(stuck.sum(1)):.1f}만 가구")
