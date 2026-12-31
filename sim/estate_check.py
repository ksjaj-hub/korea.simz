"""v14 검사: 보유세를 고지 실적과, 전세를 2022~23년 역전세와 비교하고, 공급·보유세·갭투자 실험을 한다.
v46: 전세가 월세로 바뀌는 속도를 총조사와 비교한다.
실행: python3 estate_check.py   (코어 여러 개로 약 3분)
"""
from multiprocessing import Pool
import numpy as np
import estate
import verdict
from base import OWN, JEONSE, RENT, Policy, load
from korea import build, run, step

H = load()
SEEDS = range(1, 21)
CENSUS = {"서울": (1022479 / 3982290, 911660 / 4194215), "그 외": ((3252000 - 1022479) / (20927000 - 3982290), (2998000 - 911660) / (22495000 - 4194215)),
          "전국": (3252 / 20927, 2998 / 22495)}            # 인구주택총조사 전체 가구 중 전세, 2020년과 2025년 (A). 모형은 가구 수가 그대로라 비중에 견준다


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
    bill = "2026년 종부세 고지 (재정경제부·국세청 2026-11-26)"
    many = "집값을 조사에 맞추며 비싼 집 보정(TAIL)을 뺐더니 대상이 고지보다 3분의 1 많고, 더 많은 몫의 3분의 2가 서울 밖이다. 부부가 나눠 가진 집을 한 집으로 세는 탓이 클 것으로 짐작 (v57)"
    why = "다주택자를 어떻게 고르냐(D)에 달려, 1주택 쪽이 작고 다주택 쪽이 크다 (v14부터)"
    verdict.near("종부세 개인 주택분 (조)", j.sum() * s, 1.33, 0.15, f"{bill} (맞춤)")
    verdict.near("종부세 대상 (만)", pay.sum() * w.scale, 66.9, 0.15, bill, known=many)
    verdict.within("종부세 대상 중 서울 (%)", (pay & (w.region == 0)).sum() / pay.sum() * 100, 58, 68, f"{bill} 63 ± 5", known=many)
    verdict.near("종부세 1주택 (조)", j[homes == 1].sum() * s, 0.37, 0.15, bill, known=why)
    verdict.near("종부세 다주택 (조)", j[homes >= 2].sum() * s, 0.97, 0.15, bill, known=why)
    verdict.near("재산세 서울 (조)", p[w.region == 0].sum() * s / 1.15, 3.7, 0.15, "서울시 2026년 7월분 1.95조의 약 2배", known="모형은 집만, 실제 재산세에는 상가·땅도 들어 있다")
    verdict.within("다주택 가구 (%)", ((w.units > 0) & (w.tenure == OWN)).sum() / (w.tenure == OWN).sum() * 100, 24, 28, "주택소유통계 26 ± 2 (맞춤)")
    for yr in (1, 2):
        w.policy = Policy(jongbu="2027")
        _, j27 = estate.taxes(w, "2027", np.ones(2), yr)
        verdict.within(f"종부세 개정법 {2026 + yr}년 (조)", (j27 - j).sum() * s, 0, (0.8, 1.9)[yr - 1], "정부 추계에는 토지·법인이 더 있어 그보다 작아야 한다", known=many if yr == 1 else None)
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


def rentals(args):
    """24개월 동안 전세(서울, 그 외, 전국)·월세(전국) 가구 수의 변화(%)와, 전세에서 바뀐 계약마다 (지역, 종류, 첫 월세)."""
    seed, wolse = args
    book, to_rent = [], estate.to_rent

    def note(w, t, full, part, annual):
        left = to_rent(w, t, full, part, annual)
        kind = np.full(len(t), 2) if np.ndim(part) == 0 else np.where(part == estate.KEEP, 0, 1)      # 0 갱신, 1 새 계약, 2 갭투자로 새로 나온 셋집
        book.extend(zip(w.region[t], kind, w.rent_usual[t] * w.rent_level[w.region[t]]))
        return left

    estate.to_rent = note
    w = build(H, seed, Policy(wolse=wolse), None, None)
    count = lambda: np.array([((w.tenure == t) & (w.region == k)).sum() for t in (JEONSE, RENT) for k in range(2)], float)
    a = count()
    for _ in range(24):
        step(w)
    b = count()
    estate.to_rent = to_rent
    return [(b[i].sum() / a[i].sum() - 1) * 100 for i in ([0], [1], [0, 1], [2, 3])], book


def wolse():
    print("4. 전세→월세 (v46): 24개월 뒤 가구 수 변화 (시드 20개 평균)")
    for mode in ("2026", "slow", "off"):
        with Pool() as pool:
            out = pool.map(rentals, [(s, mode) for s in SEEDS])
        d = np.mean([o[0] for o in out], 0)
        book = np.array([x for o in out for x in o[1]]).reshape(-1, 3)
        first = lambda k, m: book[(book[:, 0] == k) & (book[:, 1] == m), 2].mean()
        if mode == "2026":
            for k, x in zip(CENSUS, d):
                a, b = CENSUS[k]
                verdict.within(f"24개월 뒤 전세 가구 수, {k} (%)", x, ((b / a) ** 0.4 - 1) * 100 - 1, ((b / a) ** 0.4 - 1) * 100 + 1, "인구주택총조사 2020→2025년 (맞춤) ± 1")
        print(f"   {mode:<5} 전세 서울 {d[0]:+.1f}%, 그 외 {d[1]:+.1f}%, 전국 {d[2]:+.1f}%, 월세 전국 {d[3]:+.1f}%"
              + (f". 첫 월세 평균(만원) 서울 갱신 {first(0, 0):.0f}·새 계약 {first(0, 1):.0f}, 그 외 갱신 {first(1, 0):.0f}·새 계약 {first(1, 1):.0f}·갭투자 새 셋집 {first(1, 2):.0f}" if len(book) else ""))
    print("   실제  " + ", ".join(f"{k} {((b / a) ** 0.4 - 1) * 100:+.1f}%" for k, (a, b) in CENSUS.items())
          + " (총조사 전세 비중 2020→2025년을 24개월로). 첫 월세 서울 아파트 갱신 34만(모형과 전세금이 비슷한 아파트는 26만), 새 계약 서울 134만·그 외 약 77만")


if __name__ == "__main__":
    static()
    print("2. 정책 실험 (같은 시드 20개 짝, 중앙값. 집값·전세는 %, 자가율은 %p)")
    diff("종부세 2026-12 개정법", Policy(jongbu="2027"))
    end = lambda out, k: np.median(out[0][k][:, -1])
    double = diff("종부세 2배", Policy(jongbu_x=2))
    verdict.within("종부세 2배, 2년 뒤 서울 전세 (%)", end(double, "jeonse"), -0.5, 0.5, "KDI 2022(문윤상): 세입자 전월세에 효과가 미미")
    diff("종부세 없앰", Policy(jongbu="none"))
    diff("재산세 2배", Policy(prop_x=2))
    more, less = diff("입주 물량 +30%", Policy(supply=0.3)), diff("입주 물량 −30%", Policy(supply=-0.3))
    verdict.true("집을 더 지으면 집값·전세가 내리고 덜 지으면 오름", all(end(more, k) < 0 < end(less, k) for k in ("seoul", "rest", "jeonse", "jeonse_rest")), "수요와 공급")
    gap = diff("서울 갭투자 허용", Policy(gap_ban=False))
    verdict.true("서울 갭투자를 허용하면 서울 집값이 오름", end(gap, "seoul") > 0, "2025-02 토지거래허가 해제 뒤 한 달 만에 다시 지정, 국토연구원 2025")
    print("3. 2022~23년 같은 금리 충격: 기준금리 +2.5%p (중앙은행 고정)")
    d, logs = diff("금리 +2.5%p", Policy(shock=2.5, auto_rate=False), Policy(auto_rate=False), keys=("seoul", "rest", "jeonse", "jeonse_rest"))
    for k, name, one, two in (("jeonse", "서울", -9.3, -11.4), ("jeonse_rest", "그 외", -7.4, -10.1)):
        for m, x in ((11, one), (23, two)):
            verdict.within(f"금리 +2.5%p, {m + 1}달 뒤 전세 {name} (%)", np.median(d[k][:, m]), x - 2, x + 2, f"부동산원 주택종합 전세 2022-01부터 {x} (맞출 때 본 자료) ± 2")
    rev = np.array([[m["reverse"] for m in l] for l in logs])
    stuck = np.array([[m["stuck"] for m in l] for l in logs])
    print(f"   역전세(새 전세금 < 2년 전) 재계약 몫: 6개월 {np.median(rev[:, 5]):.0f}%, 15개월 {np.median(rev[:, 14]):.0f}%, 24개월 {np.median(rev[:, 23]):.0f}%"
          f"  (실제 2022-01 25.9% → 2023-04 52.4%. 부동산원 주택종합 전세 2022-01부터 서울 12개월 −9.3%, 24개월 −11.4%, 그 외 −7.4%, −10.1%)")
    verdict.within("금리 +2.5%p, 15달 뒤 역전세 몫 (%)", np.median(rev[:, 14]), 42.4, 62.4, "한국은행 2023-06: 2023년 4월 52.4 ± 10 (폭은 v59가 정함)")
    print(f"   보증금을 돌려주려 빚을 낸 다주택자의 세입자: 24개월 합 {np.median(stuck.sum(1)):.1f}만 가구")
    wolse()
    verdict.done()
