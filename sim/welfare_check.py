"""복지(K2) 검증: 제도별 수급자 수와 지출을 실제와 견주고, 소득 분배 지표(지니, 5분위 배율, 빈곤율)를 본다.
실행: python3 welfare_check.py"""
import numpy as np
from base import load
from korea import build
import verdict
import welfare

# (이름, 모형에서 셀 것, 실제 수급자(만), 실제 1년 지출(조), 출처)
REAL = [("국민연금 노령연금", "nps", 644, None, "2025년 말 수급자 644만 (공단). 지출은 평균 월액으로 맞춘 값이라 따로 안 견줌"),
        ("기초연금", "basic", 706.6, 24.9, "2025년 말 706.6만 명(65세 이상의 65.3%, 수급률을 맞춤 C), 지급 24.9조. 2026 예산 대상 779만"),
        ("아동수당", "child", 255, 3.1, "2026-04 대상 255만 명(9세 미만). 지출은 255만×월 10.3만×12 어림"),
        ("부모급여", "parent", 50, 4.4, "0세 약 25만, 1세 약 25만 명 어림 (출생아 25만대) C"),
        ("근로·자녀장려금", "credit", 490, 5.4, "2024년 귀속 정기 279만 가구 3.01조 + 반기 약 211만 가구 2.4조(2025년 귀속 반기 204만·2.36조로 어림) B. 지출을 맞춤(C)"),
        ("주거급여", "house", None, None, "공식 수급 가구 수를 못 구함"),
        ("생계급여(시장소득만 볼 때)", "top0", 133.8, 9.2, "2026 예산 133.8만 가구, 국비 9.17조. 모형은 받을 자격이라 안 받는 빈곤층만큼 많아야 맞다 (v15부터 소득인정액을 법대로, v14 57만)")]


def gini(x, wt):
    o = np.argsort(x)
    x, wt = x[o], wt[o]
    c = np.cumsum(x * wt)
    return 1 - 2 * np.sum(wt * (c - x * wt / 2)) / (c[-1] * wt.sum())


def spread(x, wt):
    """5분위 배율(상위 20% 평균 / 하위 20% 평균)과 상대적 빈곤율(중위 50% 미만), 사람 기준."""
    o = np.argsort(x)
    x, wt = x[o], wt[o]
    c = np.cumsum(wt) / wt.sum()
    mid = x[np.searchsorted(c, 0.5)]
    lo, hi = c <= 0.2, c > 0.8
    return np.average(x[hi], weights=wt[hi]) / np.average(x[lo], weights=wt[lo]), wt[x < mid / 2].sum() / wt.sum() * 100


if __name__ == "__main__":
    w = build(load(), 1, None, None, None)
    s = w.scale
    now = (welfare.OWN_INCOME, welfare.TAKE)
    print("C값 다시 찾기 (OWN_INCOME, TAKE):", welfare.fit(w), "지금 값", now)
    welfare.OWN_INCOME, welfare.TAKE = now
    w = build(load(), 1, None, None, None)
    print(f"{'제도':<22}{'모형 수급':>10}{'실제':>8}{'모형 1년 지출':>14}{'실제':>8}")
    people = dict(nps=w.nps_people.sum(), basic=w.basic_people.sum(), child=w.kid9.sum(), parent=(w.baby0 + w.baby1).sum(),
                  credit=(w.eitc_homes | w.ctc_homes).sum(), house=(w.part0["house"] > 0).sum(), top0=(w.top0 > 0).sum())
    money = {**{k: v.sum() for k, v in w.part0.items()}, "top0": w.top0.sum()}
    for name, k, n, m, src in REAL:
        print(f"{name:<22}{people[k] * s:>9.1f}만{n if n else '-':>8}{money[k] * 12 * s * 1e-4:>12.1f}조{m if m else '-':>8}   {src}")
    print(f"근로장려금만 {w.eitc_homes.sum() * s:.0f}만 가구, 자녀장려금 {w.ctc_homes.sum() * s:.0f}만 가구")
    total = (w.grant0 + w.other).sum() * 12 * s * 1e-4
    print(f"\n공적이전 합계 {total:.1f}조 (조사 {w.pub_survey.sum() * 12 * s * 1e-4:.1f}조), 규칙 제도 {w.grant0.sum() * 12 * s * 1e-4:.1f}조,"
          f" 그 밖 {w.other.sum() * 12 * s * 1e-4:.1f}조, 규칙이 조사보다 많이 준 집 {(w.grant0 > w.pub_survey).mean() * 100:.1f}%")
    size = w.people.astype(float)
    eq = lambda y: y / np.sqrt(size)
    market = w.pay
    disposable = market + (w.grant0 + w.other) * 12 - w.tax_rate * market
    for name, y in (("시장소득", market + 0 * size), ("처분가능소득", disposable)):
        r, pov = spread(eq(y), size)
        g = gini(eq(y), size)
        print(f"{name}: 지니 {g:.3f}, 5분위 배율 {r:.2f}, 상대적 빈곤율 {pov:.1f}%")
    print("실제(2026 가계금융복지조사, 2025년 소득): 시장 지니 0.412·배율 12.48, 처분 지니 0.327·배율 5.80·빈곤율 15.2%")
    why = {"credit": "받는 집이 25% 적다. 총액을 맞췄으니 한 집이 받는 돈이 그만큼 많다"}
    for name, k, n, m, src in REAL:
        if n and k != "top0":
            verdict.near(f"{name} 받는 수 (만)", people[k] * s, n, 0.15, src.split(". ")[0], known=why.get(k))
        if m and k != "top0":
            verdict.near(f"{name} 1년 지출 (조)", money[k] * 12 * s * 1e-4, m, 0.15, src.split(". ")[0])
    verdict.within("생계급여 받을 자격 (만 가구)", people["top0"] * s, 133.8, 133.8 * 1.5, "받는 133.8만 가구보다 많아야 한다 (자격이 있는데 안 받는 집). 1.5배는 v59가 정함")
    real = "2026년 가계금융복지조사 (2025년 소득)"
    verdict.within("처분가능소득 지니", g, 0.307, 0.347, f"{real} 0.327 ± 0.02")
    verdict.near("처분가능소득 5분위 배율", r, 5.80, 0.15, f"{real} 5.80")
    verdict.within("상대적 빈곤율 (%)", pov, 13.2, 17.2, f"{real} 15.2 ± 2")
    verdict.done()
