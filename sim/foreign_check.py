"""외국인 노동자·고용허가제 검사: 기준 세계가 그대로인지, 2026년 제도의 수 흐름이 실제와 맞는지, 쿼터·체류 기간 실험 (코어 4개로 약 1분).

실행: python3 foreign_check.py
"""
import numpy as np
from multiprocessing import Pool
from base import Policy, load
from korea import run
import foreign as F
import verdict

homes = load()


def path(months=12):
    """2026년 제도로 체류 노동자가 어떻게 바뀌나 (경기 그대로일 때)."""
    f = F.F_START.copy()
    for _ in range(months):
        f = f * (1 - F.X0) + F.arrivals(F.WANT, F.Q2026, (F.Q2026, F.FLEX))
    return f


def pair(args):
    seed, kw = args
    a, b = run(homes, 24, seed, Policy()), run(homes, 24, seed, Policy(**kw))
    get = lambda w, k: np.array([x[k] for x in w.log])
    return [get(b, "fw")[-1], get(b, "fw_out")[-1], (get(b, "jobless") - get(a, "jobless"))[-1], (get(b, "demand") - get(a, "demand"))[-1],
            (get(b, "fiscal") - get(a, "fiscal"))[-1], (get(b, "shop") - get(a, "shop"))[-1]]


if __name__ == "__main__":
    w = run(homes, 24, 1)
    assert all(x["fw"] == 0 and x["fw_out"] == 0 for x in w.log), "기준 세계에서 외국인 노동자 차이가 0이 아니다"
    off = run(homes, 24, 1, Policy(foreign="off"))
    assert [{k: v for k, v in x.items()} for x in off.log] == [{k: v for k, v in x.items()} for x in w.log], "끄나 켜나 기준 세계가 달라졌다"
    print("통과: 기준 세계(쿼터 8만, 체류 4년 10개월)는 외국인 노동자 모듈을 끈 것과 끝자리까지 같아요")
    f = path(12)
    print(f"2026년 7월 {F.F_START.sum():,.0f}명 → 1년 뒤 {f.sum():,.0f}명 (입국 {F.WANT.sum():,.0f}/년, 나감 {F.X0 * 12 * 100:.1f}%/년)."
          f" 실제 2024년 271,925 → 2025년 282,839 → 2026년 7월 287,424")
    print(f"쿼터가 묶는 선: 업종별 회사가 원하는 입국 {np.round(F.WANT).astype(int).tolist()} vs 2026년 쿼터 {F.QUOTA.astype(int).tolist()} + 탄력 {F.FLEX:,.0f}")
    cases = [dict(e9=0), dict(e9=40), dict(e9=130), dict(e9=200), dict(e9_stay=6.3), dict(e9_stay=9.8), dict(e9=40, e9_stay=9.8)]
    print("\n24개월 뒤, 기준 세계와의 차이 (시드 10개 평균)")
    print(f"{'':<22}{'외국인(만명)':>10}{'GDP(%)':>9}{'실업률(%p)':>10}{'소비(%p)':>9}{'살림(조)':>9}{'가게(%p)':>9}")
    with Pool() as pool:
        for kw in cases:
            m = np.mean(pool.map(pair, [(s, kw) for s in range(1, 11)]), 0)
            print(f"{str(kw):<22}" + "".join(f"{v:>+10.3f}" for v in m))
            if kw.get("e9", 0) > 80:
                verdict.within(f"쿼터 {kw['e9']}천 명으로 늘릴 때 외국인 차이 (만 명)", m[0], 0, 0, "쿼터는 천장이다: 2025년 쿼터 13만에 발급 약 5.3만")
            if kw == dict(e9=0):
                verdict.true("쿼터가 0이면 외국인도 GDP도 준다", m[0] < 0 and m[1] < 0, "일하는 사람이 주니까")
    verdict.near("출발점 외국인 노동자 (명)", F.F_START.sum(), 287424, 0.01, "2026년 7월 E-9 체류 287,424")
    verdict.within("1년 동안 느는 몫 (%)", (f.sum() / F.F_START.sum() - 1) * 100, 2, 5, "2024→2025년 +4.0%, 2025→2026년 7월 한 해로 +2.8%")
    verdict.done()
