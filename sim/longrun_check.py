"""K6 장기 모드 점검: 손대지 않으면 통계청 장래인구추계(중위)와 예산정책처 국민연금 전망을 다시 그리는지, 정책을 바꾸면 얼마나 달라지는지.
실행: python3 longrun_check.py"""
import numpy as np
import longrun as L
import verdict


def table():
    d = L.load()
    pp = L.people(d, dict(L.DEFAULT))
    pop = pp["pop"]
    rows = [r.split(",") for r in open(L.HERE + "/projection_2022.csv", encoding="utf-8").read().splitlines() if r and not r.startswith("#")][1:]
    P = {int(r[0]): [float(x) for x in r[1:]] for r in rows}
    print("해    인구(만)        출생(천)      사망(천)      0~14세(만)   15~64세(만)    65세+(만)     [모형/통계청]")
    for y in (2025, 2030, 2040, 2050, 2060, 2072):
        i, comp, a = y - L.START, d["comp"][y], pop[y - L.START].sum(axis=0)
        verdict.near(f"{y}년 인구 (만)", a.sum() / 1e4, comp[0] / 10, 0.01, "통계청 장래인구추계(중위). 1%는 v59가 정함")
        verdict.near(f"{y}년 65세 이상 (만)", a[65:].sum() / 1e4, P[y][3] / 1e4, 0.02, "통계청 장래인구추계(중위). 2%는 v59가 정함")
        print(f"{y}  {a.sum()/1e4:5.0f}/{comp[0]/10:5.0f}   {pp['births'][i]/1e3:4.0f}/{comp[1]:4.0f}    {pp['deaths'][i]/1e3:4.0f}/{comp[2]:4.0f}"
              f"    {a[:15].sum()/1e4:4.0f}/{P[y][1]/1e4:4.0f}    {a[15:65].sum()/1e4:5.0f}/{P[y][2]/1e4:5.0f}    {a[65:].sum()/1e4:5.0f}/{P[y][3]/1e4:5.0f}")


def nps():
    r = L.run()
    f, inc, sp = np.array(r["fund"]), None, np.array(r["spend"])
    gain = np.r_[0, np.array(r["fund"])[1:] - f[:-1] - np.array(r["contrib"])[1:] + sp[1:]]
    deficit = next(y for y, g, c, s in zip(r["year"], gain, r["contrib"], sp) if y > 2025 and c + g < s)
    print(f"\n국민연금: 2030년 보험료 {r['contrib'][5]:.1f}조(예산정책처 92.0) 급여 {r['spend'][5]:.1f}조(81.9) | 적자 전환 {deficit}(2050) "
          f"| 기금 정점 {r['peak']}(2049) | 소진 {r['empty']}(2069) | 2060년 부과방식 비용률 {r['cost'][35]:.1f}%")
    office = "국회예산정책처"
    verdict.within("국민연금 적자가 시작되는 해", deficit, 2049, 2051, f"{office} 2050")
    verdict.within("국민연금 기금이 바닥나는 해", r["empty"], 2068, 2070, f"{office} 2069")
    verdict.near("국민연금 2030년 보험료 (조)", r["contrib"][5], 92.0, 0.05, f"{office} 92.0")
    verdict.near("국민연금 2030년 급여 (조)", r["spend"][5], 81.9, 0.05, f"{office} 81.9 (맞춤)")


def policy():
    print("\n정책·가정 바꾸기             2072 인구  65세+ 비중  기금 소진   2060 비용률")
    cases = [("기준(중위·현행법)", {}), ("2040 출산율 1.5", dict(tfr=1.5)), ("2040 출산율 0.7", dict(tfr=0.7)),
             ("외국인 순유입 2배", dict(migrate=2.0)), ("외국인 순유입 0", dict(migrate=0.0)), ("사망률 20% 더 낮음", dict(life=0.8)),
             ("보험료율 15%", dict(nps_rate=0.15)), ("보험료율 9% 그대로", dict(nps_rate=0.09)), ("수급 나이 68세", dict(nps_age=68)),
             ("수익률 5.6%", dict(nps_return=0.056))]
    for name, c in cases:
        r = L.run(c)
        print(f"{name:20s} {r['total'][-1]:7.0f}만   {r['old_share'][-1]:5.1f}%   {str(r['empty'] or '2072 넘음'):>8s}   {r['cost'][35]:5.1f}%")


if __name__ == "__main__":
    table()
    nps()
    policy()
    verdict.done()
