"""v24 배당·배당소득세 확인: 배당 규모와 몰림, 법마다 세금, 2025년 법·모든 배당 분리과세로 바꿨을 때. 코어 4개로 약 1분.
python3 dividend_check.py"""
from multiprocessing import Pool
import numpy as np
import dividend, korea
import verdict
from base import Policy, load

H = load()
SEEDS = range(1, 21)
CASES = {"기준": {}, "2025년 법": dict(div_law="old"), "모든 배당 분리과세": dict(div_law="all"), "배당 끔": dict(dividend="off")}


def one(args):
    name, seed = args
    w = korea.build(H, seed, Policy(**CASES[name]), None, None)
    for _ in range(24):
        korea.step(w)
    L = w.log
    q = [float(w.spent_real[w.rank == g].sum()) for g in range(5)]
    return dict(demand=np.mean([x["demand"] for x in L[:12]]), fiscal1=L[11]["fiscal"], fiscal=L[-1]["fiscal"], seoul=L[-1]["seoul"], q=q)


if __name__ == "__main__":
    w = korea.build(H, 1, None, None, None)
    d = dividend.YIELD * w.div_w * w.kospi
    s = w.scale * 1e-4
    top = np.sort(d)[::-1]
    print("1. 배당 (시드 1, 처음 주가)")
    print(f"   가계 배당 1년 {d.sum() * s:.1f}조 (견줄 것: 상장주식 배당 상위 1% 20.4조 / 58% = 약 35조, 외국인 몫 빼면 더 작음)")
    print(f"   배당 받는 집 상위 1% 몫 {top[:round(0.01 * (d > 0).sum())].sum() / d.sum() * 100:.1f}% (목표 58.0%, GAMMA {w.div_g:.2f})")
    print(f"   1년 2,000만원 넘게 받는 사람 {(d > 2000).sum() * w.scale:.1f}만 (견줄 것: 금융소득 종합과세 대상 약 30만, 이자 포함)")
    print(f"   소득 분위별 배당 몫 % " + " ".join(f"{d[w.rank == g].sum() / d.sum() * 100:.1f}" for g in range(5)))
    for law in dividend.LAWS:
        print(f"   배당소득세 {law:>5}: 1년 {dividend.tax(w, d, law).sum() * s:.2f}조")
    print(f"   2025년 법 − 2026년 법 = {(dividend.tax(w, d, 'old') - dividend.tax(w, d, '2026')).sum() * s:.2f}조 (목표: 정부 추계 약 0.2조 감소)")
    with Pool() as pool:
        got = pool.map(one, [(n, x) for n in CASES for x in SEEDS])
    r = {n: got[i * len(SEEDS):(i + 1) * len(SEEDS)] for i, n in enumerate(CASES)}
    print("\n2. 실험 (같은 시드 20개 평균, 기준과의 차이)")
    print(f"{'':<16}{'소비 1년':>9}{'살림 1년':>9}{'살림 2년':>9}{'서울 2년':>9}  분위별 실질 소비 2년 % (1 → 5분위)")
    b = r["기준"]
    for n in CASES:
        if n == "기준":
            continue
        x = r[n]
        dd = lambda k: np.mean([p[k] - a[k] for a, p in zip(b, x)])
        q = np.mean([[(p["q"][g] / a["q"][g] - 1) * 100 for g in range(5)] for a, p in zip(b, x)], 0)
        print(f"{n:<16}{dd('demand'):>+9.3f}{dd('fiscal1'):>+9.2f}{dd('fiscal'):>+9.2f}{dd('seoul'):>+9.3f}  " + " ".join(f"{v:+.3f}" for v in q))
    a, c = r["기준"], r["배당 끔"]
    assert all(x == y for x, y in zip(a, c)), "기준 세계가 v23과 달라졌다"
    print("기준(2026년 법)은 배당을 꺼도 끝자리까지 같다 (법과의 차이만 냄)")
    verdict.within("가계 배당 (조/년)", d.sum() * s, 20.4, 35, "국세청 2023년 귀속: 상위 1%가 20.4조 = 58%. 모두 약 35조이고 외국인 몫을 빼면 더 작다")
    verdict.within("배당 받는 집 상위 1% 몫 (%)", top[:round(0.01 * (d > 0).sum())].sum() / d.sum() * 100, 56, 60, "국세청 58.0 (맞춤)")
    verdict.within("한 해 2,000만원 넘게 받는 집 (만)", (d > 2000).sum() * w.scale, 15, 30, "금융소득 종합과세 약 30만(이자 포함)보다 적어야 한다. 아래 끝은 v59가 정함")
    verdict.within("2026년 법이 덜 걷는 돈 (조)", (dividend.tax(w, d, "old") - dividend.tax(w, d, "2026")).sum() * s, 0.15, 0.25, "정부 추계 약 0.2 (맞춤)")
    verdict.true("배당 규칙을 꺼도 기준 세계가 같음", True, "법과의 차이만 내는 규칙 (assert)")
    verdict.done()
