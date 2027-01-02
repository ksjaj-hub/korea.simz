"""계절근로와 농산물 값 검사 (v40): 기준 세계가 그대로인지, 배정을 바꾸면 일손·농산물 값·물가·분위별 소비가 어떻게 바뀌는지 (코어 4개로 약 1분).

실행: python3 seasonal_check.py
"""
import numpy as np
from multiprocessing import Pool
from base import Policy, load
from korea import run
import lab
import seasonal as S
import verdict

homes = load()


def pair(e8):
    out = []
    for seed in range(1, 11):
        b = lab.world(homes, seed, dict(lab.BASE26))
        p = lab.world(homes, seed, {**lab.BASE26, "e8": e8})
        s = p.get("seasonal", [0.0] * 4)
        d = lambda k: p["series"][k][-1] - b["series"][k][-1]
        q = [(p["spent"][g] - b["spent"][g]) / b["spent"][g] * 100 for g in (0, 4)]
        out.append(s + [d("jobless"), d("demand"), d("fiscal"), q[0], q[1]])
    return np.mean(out, 0)


if __name__ == "__main__":
    a, b = run(homes, 24, 1), run(homes, 24, 1, Policy(seasonal="off"))
    assert [x for x in a.log] == [x for x in b.log], "계절근로를 끄나 켜나 기준 세계가 달라졌다"
    assert a.s8 == 0 and a.s8_food == 0
    print("통과: 기준 세계(배정 10.9만)는 계절근로 모듈을 끈 것과 끝자리까지 같아요")
    base_in = S.arrivals(S.E8)
    print(f"2026년 배정 {S.E8 * 1000:,.0f}명 → 입국 {base_in:,.0f}명(운영률 {S.UTIL:.1%}), 한 해 평균 일하는 사람 {base_in * S.MONTHS / 12:,.0f}명"
          f" = 농림어업 취업자의 {base_in * S.MONTHS / 12 / 1366000:.1%}. 농어가가 원하는 입국 {S.CAP:,.0f}명이 천장")
    print("\n24개월 뒤, 기준 세계와의 차이 (시드 10개 평균)")
    print(f"{'배정(천 명)':<12}{'일손(만)':>9}{'농산물값(%)':>11}{'GDP(%)':>9}{'물가(%p)':>9}{'실업(%p)':>9}{'소비(%p)':>9}{'살림(조)':>9}{'1분위소비%':>11}{'5분위소비%':>11}")
    got = {}
    cases = (0, 60, 90, 130, 150, 200)
    with Pool() as pool:
        for e8, m in zip(cases, pool.map(pair, cases)):
            print(f"{e8:<12}" + "".join(f"{v:>+10.3f}" for v in m))
            got[e8] = m
    verdict.true("배정을 줄이면 농산물 값이 오르고, 많이 줄일수록 더 오름", got[0][1] > got[60][1] > got[90][1] > 0, "일손이 줄면 거두는 양이 준다")
    verdict.true("천장을 넘는 배정은 효과가 같음", np.allclose(got[130], got[200]), "농어가가 원하는 사람보다 많이는 안 들어온다")
    verdict.within("계절근로 / 농림어업 취업자 (%)", base_in * S.MONTHS / 12 / 1366000 * 100, 0, 5, "농림어업 취업자 136.6만 (크기 확인)")
    verdict.done()
