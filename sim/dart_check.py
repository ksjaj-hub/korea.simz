"""다트 상장사 실적과 월별 국세로 기업 이익·법인세 값 맞추기 (v44). corp.py 5~8, squeeze.py 7의 숫자를 여기서 다시 계산한다.
읽는 것: data/api/dart_firms.csv(OpenDART 상장사 2015~2025, 회사×해×연결/별도), data/api/fiscal_national_tax.csv(열린재정 월별 국세 누계).
실행: python3 dart_check.py   (몇 초)
"""
import csv
from collections import defaultdict
from pathlib import Path
import numpy as np
import corp, squeeze, verdict

API = Path(__file__).resolve().parent.parent / "data" / "api"
CHIPS = ("005930", "000660")             # 삼성전자, SK하이닉스
UTILS = ("015760", "036460")             # 한국전력, 한국가스공사
NUM = ("sales", "op_profit", "pretax")


def firms():
    """(회사, 해, 연결/별도) → 값. 단위 잘못 공시(bad)와 금융회사(fin)는 뺀다. 조원."""
    out = {}
    with open(API / "dart_firms.csv", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            if r["bad"] != "0" or r["fin"] != "0":
                continue
            v = {k: float(r[k]) / 1e12 if r[k] else None for k in NUM}
            out[(r["corp_code"], int(r["year"]), r["fs"])] = dict(v, stock=r["stock_code"])
    return out


def corp_tax():
    """해 → 달 → 법인세 누계 (조)."""
    c = defaultdict(dict)
    with open(API / "fiscal_national_tax.csv", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            if r["ISMOK_NM"] == "법인세" and r["RV_AGGR_AMT"]:
                c[int(r["OJ_YY"])][int(r["OJ_M"])] = float(r["RV_AGGR_AMT"])
    return c


def sums(d, fs, keep):
    """해마다 (반도체 아닌 합, 반도체 합) — 세전이익."""
    out = defaultdict(lambda: [0.0, 0.0])
    for (c, y, f), v in d.items():
        if f == fs and keep(v) and v["pretax"] is not None:
            out[y][v["stock"] in CHIPS] += v["pretax"]
    return out


def panel(d):
    """반도체 아닌 비금융 상장사의 같은 회사 이웃한 두 해 (연결 먼저, 없으면 별도). 매출이 두 해 모두 있어야 한다."""
    one = {}
    for (c, y, f), v in sorted(d.items(), key=lambda kv: kv[0][2]):   # CFS가 OFS보다 앞
        if v["stock"] in CHIPS or not v["sales"] or v["sales"] <= 0 or v["op_profit"] is None:
            continue
        one.setdefault((c, y), (f, v))
    rows = []
    for (c, y), (f, v) in one.items():
        if (c, y - 1) in one and one[(c, y - 1)][0] == f:
            u = one[(c, y - 1)][1]
            rows.append((c, y, u["sales"], v["sales"], u["op_profit"], v["op_profit"], v["stock"]))
    return rows


def lever(rows, cut=0.5):
    """해 고정효과를 뺀 매출 가중 회귀: (영업이익 변화 / 지난해 매출) = m × (매출 변화율). LEVER = m / 평균 이익률."""
    a = np.array([(y, s0, (s1 - s0) / s0, (o1 - o0) / s0, o0) for _, y, s0, s1, o0, o1, _ in rows])
    a = a[(np.abs(a[:, 2]) < cut) & (np.abs(a[:, 3]) < cut)]
    y, w, x, z = a[:, 0], a[:, 1], a[:, 2].copy(), a[:, 3].copy()
    for t in np.unique(y):
        k = y == t
        x[k] -= np.average(x[k], weights=w[k])
        z[k] -= np.average(z[k], weights=w[k])
    m = (w * x * z).sum() / (w * x * x).sum()
    return m / (a[:, 4].sum() / w.sum()), m, a[:, 4].sum() / w.sum(), len(a)


def margins(rows, y, drop=()):
    k = [r for r in rows if r[1] == y and r[6] not in drop]
    s0, s1 = sum(r[2] for r in k), sum(r[3] for r in k)
    o0, o1 = sum(r[4] for r in k), sum(r[5] for r in k)
    return o0 / s0, o1 / s1, (o0 / s0 - o1 / s1) * s1


if __name__ == "__main__":
    d = firms()
    rows = panel(d)

    print("1. 영업 레버리지 (반도체 둘 뺀 비금융 상장사, 같은 해 회사 사이 차이)")
    for cut in (0.3, 0.5, 1.0):
        L, m, mg, n = lever(rows, cut)
        print(f"   자르는 기준 ±{cut:.0%}: {n}쌍, 한계 이익률 {m:.3f} / 평균 이익률 {mg:.3f} = {L:.2f}")
    rng = np.random.default_rng(0)
    by = defaultdict(list)
    for r in rows:
        by[r[0]].append(r)
    names = list(by)
    boot = [lever([r for c in rng.choice(names, len(names)) for r in by[c]])[0] for _ in range(100)]
    print(f"   회사 묶음 부트스트랩 100번 5~95%: {np.percentile(boot, 5):.2f}~{np.percentile(boot, 95):.2f} → corp.LEVER_DART {corp.LEVER_DART} (전 {corp.LEVER})")

    print("2. 반도체 두 회사 세전이익 (조) 별도 / 연결, 불황 배수")
    ofs, cfs = sums(d, "OFS", lambda v: True), sums(d, "CFS", lambda v: True)
    print("   " + "  ".join(f"{y} {ofs[y][1]:.0f}/{cfs[y][1]:.0f}" for y in sorted(ofs)))
    print(f"   별도 2018→2019 ×{ofs[2019][1] / ofs[2018][1]:.2f}, 2022→2023 ×{ofs[2023][1] / ofs[2022][1]:.2f}; 연결 ×{cfs[2019][1] / cfs[2018][1]:.2f}, ×{cfs[2023][1] / cfs[2022][1]:.2f}"
          f" → corp.CHIP_BUST_DART {corp.CHIP_BUST_DART} (전 {corp.CHIP_BUST})")
    print(f"   별도/연결 2018 {ofs[2018][1] / cfs[2018][1]:.2f}, 2025 {ofs[2025][1] / cfs[2025][1]:.2f}")

    print("3. 법인세: 한 해 이익에 매긴 세금 L(y) = 그해 8~9월 중간예납 + 다음 해 3~5월 확정신고 (월별 국세)")
    c = corp_tax()
    I = {y: c[y][9] - c[y][7] for y in c if 9 in c[y]}
    S = {y: c[y][5] - c[y][2] for y in c if 5 in c[y]}
    L = {y: I[y] + S[y + 1] for y in I if y + 1 in S}
    ys = [y for y in sorted(L) if y in ofs]
    for y in ys:
        tot = sum(ofs[y])
        g = f"  L {L[y] / L[y - 1] * 100 - 100:+.0f}%, 상장 세전 {tot / sum(ofs[y - 1]) * 100 - 100:+.0f}%" if y - 1 in L and y - 1 in ys else ""
        print(f"   {y}: 중간예납 {I[y]:.1f} + 확정 {S[y + 1]:.1f} = {L[y]:.1f}조, 상장 별도 세전 반도체 아님 {ofs[y][0]:.0f} 반도체 {ofs[y][1]:.0f}{g}")
    X = np.array([[1, ofs[y][0], ofs[y][1]] for y in ys])
    b = np.linalg.lstsq(X, np.array([L[y] for y in ys]), rcond=None)[0]
    print(f"   L = {b[0]:.1f} + {b[1]:.3f} × 반도체 아닌 상장 세전 + {b[2]:.3f} × 반도체 세전 (상수 = 비상장·금융 등)")
    print(f"   2026년 중간예납 {I[2026]:.1f}조 (2025년 {I[2025]:.1f}조): 2025 사업연도부터 대기업집단은 상반기 실적으로만 낸다 → corp.GROUP {corp.GROUP}")
    base = {y: np.mean([c[y][m] - c[y].get(m - 1, 0.0) for m in (1, 2, 6, 7)]) for y in c if 9 in c[y]}
    sh = lambda months, y: np.array([c[y][m] - c[y][m - 1] - base[y] for m in months])
    st = np.mean([sh((3, 4, 5), y) / sh((3, 4, 5), y).sum() for y in range(2016, 2027) if y in base], 0)
    it = np.mean([sh((8, 9), y) / sh((8, 9), y).sum() for y in range(2016, 2027) if y in base], 0)
    print(f"   나눠 내는 몫(원천징수 바닥 뺌, 2016~2026 평균): 3·4·5월 {st.round(2)}, 8·9월 {it.round(2)}")

    print("4. 반도체 몫 (2026년 이익, 2027년 법인세)")
    op26 = 91 + (100 + 60.5) + (107.4 + 83.3) + (133 + 102.6)   # 1분기 합 91, 2분기 삼성 약 100·하이닉스 60.5, 3분기 107.4·83.3, 4분기 컨센서스 133(삼성 DS)·102.6
    tax26 = op26 * 1.05 * 0.8 * corp.ETR0                         # 영업외 +5%, 별도/연결 0.8, 실효세율
    print(f"   두 회사 2026 영업이익 약 {op26:.0f}조 → 별도 세전 약 {op26 * 1.05 * 0.8:.0f}조 → 법인세 약 {tax26:.0f}조 = 예산 {corp.TAX0}조의 {tax26 / corp.TAX0:.2f}"
          f" → corp.CHIP_DART {corp.CHIP_DART} (전 {corp.CHIP})")
    print(f"   2025년 이익 몫: 반도체 별도 세전 {ofs[2025][1]:.0f}조 × {corp.ETR0} / L(2025) {L[2025]:.1f}조 = {ofs[2025][1] * corp.ETR0 / L[2025]:.2f}")

    print("5. 2022년 비용 충격은 누가 떠안았나 (반도체 둘 뺀 비금융 상장사, 같은 회사, 영업이익률)")
    a0, a1, sq = margins(rows, 2022)
    b0, b1, sq2 = margins(rows, 2022, UTILS)
    print(f"   모두: {a0 * 100:.2f}→{a1 * 100:.2f}%, 새 매출 기준 {sq:.1f}조 덜 범 / 한전·가스공사 빼면 {b0 * 100:.2f}→{b1 * 100:.2f}%, {sq2:.1f}조")
    kepco = {y: d[("00159193", y, "CFS")]["op_profit"] for y in (2021, 2022) if ("00159193", y, "CFS") in d}
    if kepco:
        print(f"   한전 영업이익 {kepco.get(2021, float('nan')):.1f} → {kepco.get(2022, float('nan')):.1f}조. 가스공사 손실은 미수금으로 쌓임(2022년 약 +8.4조, 다트 영업이익엔 안 보임)")
    pub = (sq - sq2) + 8.4
    print(f"   공기업 약 {pub:.0f}조 / (공기업 + 민간 {sq2:.0f}조) = {pub / (pub + sq2):.2f} → squeeze.UTIL {squeeze.UTIL} (비상장 민간 몫을 생각해 조금 낮춤)")
    listed = "OpenDART 상장사 2015~2025"
    verdict.within("corp.LEVER_DART", corp.LEVER_DART, np.percentile(boot, 5), np.percentile(boot, 95), f"{listed}, 회사 묶음 부트스트랩 5~95%")
    verdict.within("corp.CHIP_BUST_DART", corp.CHIP_BUST_DART, ofs[2023][1] / ofs[2022][1] - 0.03, ofs[2019][1] / ofs[2018][1] + 0.03, f"{listed}, 반도체 불황 두 번 (± .03)")
    verdict.within("corp.CHIP_DART − 다시 셈한 몫", corp.CHIP_DART - tax26 / corp.TAX0, -0.05, 0.05, "2026년 분기 실적과 4분기 컨센서스")
    verdict.within("squeeze.UTIL − 다시 셈한 몫", squeeze.UTIL - pub / (pub + sq2), -0.05, 0.05, f"{listed}, 2022년 영업이익률")
    verdict.done()
