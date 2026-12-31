"""v36 외국인 노동자(E-9)·숙련 정착(E-7-4), v39 계절근로(E-8)·유학생, v41 결혼이민·영주권을 장기 모드에 잇기 검사 (20초쯤).
1. 2027년 제도(쿼터 7.5만, 체류 4년 10개월)면 장기 모드 숫자가 e9_long을 안 부른 것과 끝자리까지 같은지
2. 첫 2년이 24개월 엔진(foreign.py)과 같은 흐름인지
3. 쿼터·체류·E-7-4 실험: 2072년까지 E-9 수, 정착, 인구, 일손, GDP, 국민연금·건보, 나라빚
4. 가정 SHORT_E(일할 나이 인구가 줄 때 회사가 더 찾는 정도)를 바꾸면

실행: python3 e9_long_check.py
"""
import numpy as np
import base
import foreign as F
import law
import future as FU
import longrun as L
import e9_long as E
import verdict

H = base.load()
C = FU.micro(H)
at = lambda r, k, y: r[k][y - L.START]


def same():
    d = L.load()
    a = FU.run({}, d, C)
    b = FU.run(dict(e9=75.0, e9_stay=4.83, e74=33, e8=117.1, stu=11.7, stu_stay=20, mar=19.3, f5=17.8), d, C)
    c = FU.run({}, d, C, lab=dict(c=dict(e9=75, e9_stay=4.83), fiscal=[0.0] * 24, homes=H))
    assert a == b, "e9=75, e9_stay=4.83인데 장기 모드가 달라졌다"
    assert {k: v for k, v in c.items() if k not in ("carry", "carry_once")} == {k: v for k, v in a.items() if k not in ("carry", "carry_once")}
    assert "e9" not in a and not L.people(d, dict(L.DEFAULT))["e9"]["dF"].any()
    verdict.true("2027년 제도면 장기 모드가 끝자리까지 같음", True, "차이를 내는 규칙은 지금 제도에서 0이어야 한다 (assert)")
    print("통과: 2027년 제도면 장기 모드(인구·연금·건보·장기요양·나라빚·지역)가 v35와 끝자리까지 같아요 (E-9 차이 정확히 0)")


def bridge():
    """24개월 엔진 쪽 식(경기 그대로)으로 2년 센 것과 장기 모드의 2027년 말 차이."""
    print("\n첫 2년: 24개월 엔진의 식(경기 그대로) vs 장기 모드 2027년 말, E-9 차이 (만 명)")
    for kw in (dict(e9=0), dict(e9=40), dict(e9_stay=9.8)):
        f, f0 = F.F_START.copy(), F.F_START.copy()
        q, stay = kw.get("e9", E.E9) * 1000, kw.get("e9_stay", F.STAY0)
        for m in range(1, 25):
            qq, ss = (q, stay) if m > F.LAG else (law.E9[0], F.STAY0)
            x = F.X0 * (1 - F.EXPIRE + F.EXPIRE * F.STAY0 / ss)
            f = f * (1 - x) + F.arrivals(F.WANT, qq, law.E9)
            f0 = f0 * (1 - F.X0) + F.arrivals(F.WANT, law.E9[0], law.E9)
        r = FU.run(kw, cells=C)
        verdict.within(f"{kw} 2027년 말, 장기 모드 − 24개월 식 (만 명)", at(r, "e9", 2027) - (f - f0).sum() / 1e4, -0.2, 0.2, "같은 사람을 두 식으로 센 것. 0.2만은 v59가 정함")
        print(f"  {str(kw):18s} 24개월 식 {(f - f0).sum() / 1e4:+6.2f}  장기 모드 {at(r, 'e9', 2027):+6.2f}"
              "  (24개월 엔진 시드 10개 평균, v30: 쿼터 0 −8.2, 쿼터 4만 −2.0, 체류 9.8년 +1.8)")


def table():
    b = FU.run({}, cells=C)
    print(f"\n2027년 제도의 E-9 수(만 명): " + ", ".join(f"{y} {at(FU.run(dict(e9=0), cells=C), 'e9_base', y):.1f}" for y in (2025, 2030, 2040, 2050, 2060, 2072))
          + "  ← 일할 나이 인구가 줄수록 회사가 더 찾음 (SHORT_E 1, D)")
    r0 = FU.run(dict(e74=0), cells=C)
    print("2027년 제도의 E-7-4 전환(만 명/년): " + ", ".join(f"{y} {at(r0, 'e74_base', y):.2f}" for y in (2026, 2030, 2040, 2050, 2072))
          + "  (쿼터 3.3만은 아직 천장이 아님)")
    print("\n2072년까지 계속 (기준 = 2027년 제도와의 차이). 인구72 = 얹은 E-9 + E-7-4 정착과 가족·아이, GDP는 둘 다 합친 것")
    print(f"{'':<26}{'E-9 2030':>9}{'2050':>7}{'2072':>7}{'전환50':>7}{'인구72(만)':>10}{'일손50(%)':>10}{'GDP50(%)':>9}{'GDP72':>7}{'연금기금50(조)':>13}{'건보준비금50':>11}{'빚비율72(%p)':>12}{'65+72(%p)':>10}")
    for kw in (dict(e9=0), dict(e9=40), dict(e9=130), dict(e9=200), dict(e9_stay=6.3), dict(e9_stay=9.8), dict(e9=200, e9_stay=9.8),
               dict(e74=0), dict(e74=10), dict(e74=60), dict(e9=0, e74=0),
               dict(e8=0), dict(e8=150), dict(stu=0), dict(stu=20), dict(stu_stay=0), dict(stu_stay=40), dict(stu=20, stu_stay=40),   # v39
               dict(mar=0), dict(mar=10), dict(mar=30), dict(f5=0), dict(f5=30), dict(mar=30, f5=30)):   # v41
        r = FU.run(kw, cells=C)
        g = lambda y: (at(r, 'gdp', y) / at(b, 'gdp', y) - 1) * 100
        print(f"{str(kw):<26}{at(r, 'e9', 2030):>+9.1f}{at(r, 'e9', 2050):>+7.1f}{r['e9'][-1]:>+7.1f}{at(r, 'e74', 2050):>+7.2f}{r['total'][-1] - b['total'][-1]:>+10.1f}"
              f"{(at(r, 'workers', 2050) / at(b, 'workers', 2050) - 1) * 100:>+10.2f}{g(2050):>+9.2f}{g(2072):>+7.2f}"
              f"{at(r, 'fund', 2050) - at(b, 'fund', 2050):>+13.1f}{at(r, 'hi_res', 2050) - at(b, 'hi_res', 2050):>+11.1f}"
              f"{r['debt_ratio'][-1] - b['debt_ratio'][-1]:>+12.2f}{r['old_share'][-1] - b['old_share'][-1]:>+10.2f}"
              + (f"  연금 소진 {r['empty']}" if r['empty'] != b['empty'] else ""))
    for kw in (dict(mar=0), dict(mar=30), dict(f5=0)):                     # v41: 결혼이민·영주권이 낳는 아이
        r = FU.run(kw, cells=C)
        print(f"{str(kw):<14} 머무는 사람 2030 {at(r, 'mar', 2030) + at(r, 'f5', 2030):+.2f}만/년, 출생 2050 {at(r, 'births', 2050) - at(b, 'births', 2050):+.2f}만, "
              f"2072까지 출생 합 {sum(r['births']) - sum(b['births']):+.1f}만")
    r = FU.run(dict(e9=0), cells=C)
    print(f"쿼터 0, 2050년 국민연금: E-9 보험료 차이 {at(r, 'e9_nps', 2050) + 0:+.2f}조(보험료 − 반환일시금), 소진 {r['empty']}년 (기준 {b['empty']}년)")
    print(f"쿼터 0, 2050년 E-9 소득세·부가세 차이 {at(r, 'e9_tax', 2050):+.2f}조")


def sensitivity():
    print("\n가정 SHORT_E(일할 나이 인구가 줄 때 회사가 E-9를 더 찾는 정도)를 바꾸면, 2072년 E-9 차이(만 명)")
    keep = E.SHORT_E
    for s in (0.0, 0.5, 1.0, 2.0):
        E.SHORT_E = s
        row = [FU.run(kw, cells=C)["e9"][-1] for kw in (dict(e9=0), dict(e9=130), dict(e9_stay=9.8))]
        pop74 = FU.run(dict(e74=0), cells=C)["total"][-1] - FU.run({}, cells=C)["total"][-1]
        base72 = FU.run(dict(e9=0), cells=C)["e9_base"][-1]
        first = next((y for y in range(2026, 2073) if at(FU.run(dict(e9=200), cells=C), "e9", y) > 0.05), None)
        print(f"  SHORT_E {s:3.1f}: 2027년 제도 2072년 {base72:5.1f}만 | 쿼터 0 {row[0]:+6.1f} | 쿼터 13만 {row[1]:+6.1f} | 체류 9.8년 {row[2]:+6.1f}"
              f" | 쿼터가 천장이 되는 해 {first or '2072년 넘음'} | E-7-4 0이면 2072년 인구 {pop74:+.0f}만")
    E.SHORT_E = keep


if __name__ == "__main__":
    same()
    bridge()
    table()
    sensitivity()
    verdict.done()
