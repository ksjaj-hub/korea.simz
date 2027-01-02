"""v22 거래세 확인: 취득세·양도세 수준, 다주택 양도세 중과 유예와 시행, 취득세 배수 실험. 코어 4개로 약 1분.
python3 deal_check.py"""
from multiprocessing import Pool
import numpy as np
import deal, korea
import verdict
from base import Policy, load

H = load()
SEEDS = range(1, 21)
CASES = {"기준 (2026년 법, 중과 시행)": {}, "다주택 양도세 중과 유예": dict(cgt="relief"), "취득세 2배": dict(acq_x=2.0),
         "취득세 절반": dict(acq_x=0.5), "중과 유예 + 취득세 절반": dict(cgt="relief", acq_x=0.5), "거래세 끔 (v21)": dict(deal="off")}


def one(args):
    name, seed = args
    w = korea.build(H, seed, Policy(**CASES[name]), None, None)
    acq, cgt = [], []
    for _ in range(24):
        korea.step(w)
        acq.append(w.deal_acq), cgt.append(w.deal_cgt)
    L = w.log
    k = w.scale * 1e-4 * 12                                          # 모형 금액/달 → 조원/년
    return dict(acq=np.mean(acq) * k, cgt=np.mean(cgt) * k, listed=np.mean([x["listed"] for x in L[:6]]), trades=np.mean([x["trades"] for x in L]) * 12,
                seoul=L[-1]["seoul"], rest=L[-1]["rest"], seoul12=L[11]["seoul"], fiscal12=L[11]["fiscal"], fiscal=L[-1]["fiscal"], demand=np.mean([x["demand"] for x in L]))


if __name__ == "__main__":
    with Pool() as pool:
        got = pool.map(one, [(n, s) for n in CASES for s in SEEDS])
    r = {n: {k: np.array([g[k] for g in got[i * len(SEEDS):(i + 1) * len(SEEDS)]]) for k in got[0]} for i, n in enumerate(CASES)}
    b = r["기준 (2026년 법, 중과 시행)"]
    print("1. 기준 세계 거래세 수준 (2026년 법, 시드 20개, 24개월 평균)")
    print(f"   주택 매매 {b['trades'].mean():.1f}만 건/년 (실제 2025년 12월 6.29만 건/달 → 75만 건/년, 국토교통부)")
    print(f"   취득세 {b['acq'].mean():.1f}조/년, 양도소득세 {b['cgt'].mean():.1f}조/년 (주택만. 실제는 모든 부동산·차량 취득세 27.5조(2025),")
    print("   주식·토지 포함 양도세 결정세액 27조(2024 귀속). 주택 몫만 나온 공식 숫자를 못 찾아 크기만 견준다)")
    print(f"   R0(평소 거래세) = {deal.R0[0] * 0.1 * 1e-4 * 12:.1f} + {deal.R0[1] * 0.1 * 1e-4 * 12:.1f}조/년")
    print("\n2. 정책 실험 (기준과의 차이, 같은 시드 20개 평균)")
    print(f"{'':<24}{'서울 매물':>8}{'매매':>8}{'서울 집값':>9}{'1년':>7}{'그 밖':>8}{'세수':>8}{'살림 1년':>9}{'2년':>7}{'소비':>7}")
    print(f"{'':<24}{'6달 %':>8}{'%':>8}{'2년 %':>9}{'%':>7}{'2년 %':>8}{'조/년':>8}{'조':>9}{'조':>7}{'%p':>7}")
    for n, x in r.items():
        if x is b:
            continue
        print(f"{n:<24}{(x['listed'].sum() / b['listed'].sum() - 1) * 100:>+8.1f}{(x['trades'].sum() / b['trades'].sum() - 1) * 100:>+8.1f}"
              f"{(x['seoul'] - b['seoul']).mean():>+9.2f}{(x['seoul12'] - b['seoul12']).mean():>+7.2f}{(x['rest'] - b['rest']).mean():>+8.2f}"
              f"{(x['acq'] + x['cgt'] - b['acq'] - b['cgt']).mean():>+8.2f}{(x['fiscal12'] - b['fiscal12']).mean():>+9.2f}{(x['fiscal'] - b['fiscal']).mean():>+7.2f}{(x['demand'] - b['demand']).mean():>+7.2f}")
    rel = r["다주택 양도세 중과 유예"]
    print(f"\n맞춤: 중과 시행이 유예보다 서울 매물(첫 6달)을 {(b['listed'].sum() / rel['listed'].sum() - 1) * 100:+.1f}% 바꾼다 (목표 −11.2%, 2026-05-09 → 06-09 아실)")
    off = r["거래세 끔 (v21)"]
    assert np.allclose(off["seoul"], b["seoul"]) and np.allclose(off["trades"], b["trades"]), "기준 세계 집값·거래가 v21과 달라졌다"
    print("기준 세계의 집값·거래는 거래세를 꺼도 같다 (2026년 법과의 차이만 내므로)")
    verdict.near("주택 매매 (만 건/년)", b["trades"].mean(), 75, 0.15, "국토교통부 2025년 12월 6.29만 건/달")
    verdict.within("주택 취득세 (조/년)", b["acq"].mean(), 0, 27.5, "모든 부동산·차량 취득세 27.5조(2025)보다 적어야 한다")
    verdict.within("주택 양도소득세 (조/년)", b["cgt"].mean(), 0, 27, "모든 자산 양도세 27조(2024 귀속)보다 적어야 한다")
    verdict.within("중과 시행이 서울 매물을 바꾸는 폭 (%)", (b["listed"].sum() / rel["listed"].sum() - 1) * 100, -13.2, -9.2, "아실 2026-05-09 → 06-09 −11.2 (맞춤) ± 2")
    verdict.true("거래세를 꺼도 기준 세계 집값·거래가 같음", True, "2026년 법과의 차이만 내는 규칙 (assert)")
    verdict.done()
