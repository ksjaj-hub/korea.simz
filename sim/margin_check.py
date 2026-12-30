"""v26 빚투·반대매매 확인: 시작 잔고, 2026년 7월 같은 폭락에 잔고가 얼마나 주나(맞춤), 주가 급락 때 반대매매가 더 끌어내리는 몫,
담보유지비율·신용 규모 실험. 코어 4개로 약 2분.
python3 margin_check.py"""
from multiprocessing import Pool
import numpy as np
import korea, margin
import verdict
from base import Policy, load

H = load()
SEEDS = range(1, 21)
CASES = {"기준": ({}, 1.0), "급락": ({}, 0.7), "급락 (빚투 끔)": (dict(margin="off"), 0.7), "빚투 끔": (dict(margin="off"), 1.0),
         "급락, 담보유지비율 160%": (dict(mfloor=1.6), 0.7), "급락, 담보유지비율 120%": (dict(mfloor=1.2), 0.7),
         "급락, 신용 절반": (dict(mcap=0.5), 0.7), "신용 절반": (dict(mcap=0.5), 1.0), "급락, 신용 1.57배 (6월 최고)": (dict(mcap=1.57), 0.7)}


def one(args):
    name, seed = args
    kw, mood = CASES[name]
    w = korea.build(H, seed, Policy(**kw), None, None)
    w.k_mood = mood
    for _ in range(24):
        korea.step(w)
    L = w.log
    return dict(k6=min(x["kospi"] for x in L[:6]), k24=L[-1]["kospi"], demand=np.mean([x["demand"] for x in L[:12]]), seoul=L[-1]["seoul"],
                call=sum(x["mcall"] for x in L), end=L[-1]["margin"], fiscal=L[-1]["fiscal"])


if __name__ == "__main__":
    w = korea.build(H, 1, None, None, None)
    has = w.mloan > 0
    print("1. 시작")
    print(f"   신용융자 잔고 {margin.balance(w):.1f}조 (2026-12-07 24.6조), 빚투 집 {has.sum() * w.scale:.1f}만, 집당 {w.mloan[has].mean():.0f}만원")
    verdict.near("신용융자 잔고 (조)", margin.balance(w), 24.6, 0.02, "금융투자협회 2026-12-07 (맞춤)")
    r = w.mstock[has] / w.mloan[has]
    print(f"   담보비율 가운데 {np.median(r):.2f}, 140~160% 사이 몫 {((r < 1.6)).mean() * 100:.1f}%")
    print("   소득 분위별 빚투 집 % " + " ".join(f"{(has & (w.rank == g)).sum() / has.sum() * 100:.0f}" for g in range(5)))
    print("\n2. 맞춤: 주가가 한 번에 떨어질 때 잔고가 주는 몫 (2026년 7월 −43.9%에 −25%)")
    for f in (0.1, 0.2, 0.3, 0.439):
        w = korea.build(H, 1, None, None, None)
        b0 = margin.balance(w)
        w.kospi = 1 - f
        margin.step(w)
        if f == 0.439:
            verdict.within("주가 −43.9%에 신용융자 잔고 (%)", (margin.balance(w) / b0 - 1) * 100, -28, -22, "2026년 7월 38.6 → 28.9조, −25 (맞춤) ± 3")
        print(f"   −{f * 100:.0f}%: 잔고 {(margin.balance(w) / b0 - 1) * 100:+.1f}%, 판 금액 {w.mcall:.1f}조, 그 때문에 주가 더 {(w.kospi / (1 - f) - 1) * 100:+.2f}%")
    with Pool() as pool:
        got = pool.map(one, [(n, s) for n in CASES for s in SEEDS])
    r = {n: got[i * len(SEEDS):(i + 1) * len(SEEDS)] for i, n in enumerate(CASES)}
    print("\n3. 실험 (같은 시드 20개 평균)")
    print(f"{'':<26}{'주가 6달 최저':>10}{'주가 2년':>9}{'반대매매':>9}{'잔고 끝':>8}{'소비 1년':>9}{'서울 2년':>9}  (주가·소비·서울은 빚투 끈 같은 상황과의 차이)")
    for n, (kw, mood) in CASES.items():
        x = r[n]
        b = r["급락 (빚투 끔)" if mood != 1.0 else "빚투 끔"]
        d = lambda k: np.mean([p[k] - a[k] for a, p in zip(b, x)])
        m = lambda k: np.mean([p[k] for p in x])
        print(f"{n:<26}{m('k6'):>10.1f}{m('k24'):>9.1f}{m('call'):>9.2f}{m('end'):>8.1f}{d('demand'):>+9.3f}{d('seoul'):>+9.3f}   주가 차이 {d('k6'):+.2f} / {d('k24'):+.2f}")
    a, c = r["기준"], r["빚투 끔"]
    same = all(np.isclose(x["k24"], y["k24"]) and np.isclose(x["demand"], y["demand"]) for x, y in zip(a, c))
    print("기준 세계는 빚투를 꺼도 같다" if same else "기준 세계가 빚투 때문에 달라졌다 (반대매매가 기준에서도 일어남)")
    verdict.true("빚투를 꺼도 기준 세계가 같음", same, "주가가 그대로면 반대매매가 없어야 한다")
    verdict.true("담보유지비율을 높이면 반대매매가 늚", np.mean([p["call"] for p in r["급락, 담보유지비율 160%"]]) > np.mean([p["call"] for p in r["급락"]]) > np.mean([p["call"] for p in r["급락, 담보유지비율 120%"]]), "규칙의 뜻")
    verdict.done()
