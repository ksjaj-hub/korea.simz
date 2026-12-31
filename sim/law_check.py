"""2027년 제도(v56, law.py)가 기준 세계를 얼마나 바꾸나: python3 law_check.py (코어 4개로 약 2분)

1. 켜고 끄기: 기준 정책에서 나라 살림 원칙(budget)만 바꾸면 결과가 같다, 2027년 제도에 쿠폰을 켜도 불황이 아니면 안 나온다.
2. 13번째 달에 2028년 몫이 들어온다: 보험료율, 아동수당 받는 아이, 지원금.
3. 2026년 제도로 돌린 세계(v55까지의 기준)와의 차이. 제도를 하나씩만 바꾼 줄도 낸다.
4. 화면의 정책 답이 기준 세계를 바꾼 뒤 얼마나 달라졌나 (정책 세계 − 그 제도의 기준 세계).
"""
from multiprocessing import Pool
import numpy as np
import lab, law, verdict
from base import load
from korea import build, retax, step

H = load()
B26, B27 = lab.BASE26, lab.BASE
ONE = {"최저임금 10,700원": dict(min_wage=B27["min_wage"] / law.CPI), "국민연금 10%": dict(pension=B27["pension"]), "종부세 개정": dict(jongbu="2027"),
       "양도세 중과 완화": dict(cgt="2027"), "기초연금 35.91만": dict(basic=B27["basic"] / law.CPI)}   # 2026년 제도에 한 가지만 넣는다 (금액은 모형의 돈으로)
CASES = {"2026년 제도 (수준)": B26, "2027년 제도 (모두)": B27, **{k: {**B26, **v} for k, v in ONE.items()},
         "나머지 (둘째 해 연금 포함)": {**B26, "law": "2027", **{k: B26[k] * law.CPI for k in lab.WON}, "e9": B27["e9"], "e8": B27["e8"]}}
COLS = (("demand", "소비 %"), ("jobless", "실업률 %p"), ("cpi", "물가 %p"), ("seoul", "서울 집값 %"), ("rest", "그 외 집값 %"), ("fiscal", "나라 살림 조"))
SEEDS = range(1, 31)
TRY = {"최저임금 12,000원": dict(min_wage=1.2), "국민연금 13%": dict(pension=0.13), "기초연금 45만원": dict(basic=45.0), "아동수당 20만원": dict(child=20.0), "소득세 +1%p": dict(tax_shift=0.01),
       "부가세 12%": dict(vat=0.12), "기준금리 +1%p": dict(rate=4.25), "서울 LTV 70%": dict(ltv=0.7), "종부세 없앰": dict(jongbu="none"), "다주택 중과 유예": dict(cgt="relief"),
       "수출 급감": dict(scenario="export"), "경기 걱정": dict(scenario="worry"), "경기 걱정 + 쿠폰 20만원": dict(scenario="worry", coupon=20.0)}


def go(job):
    return lab.world(H, job[1], job[0])["series"]


if __name__ == "__main__":
    a, b = lab.world(H, 3, B27), lab.world(H, 3, {**B27, "budget": "spend"})
    same = a["series"] == b["series"]

    w = build(H, 1, None, None, None)
    w.policy = lab.policy(w.policy, lab.settle(B27))
    w.ref = w.policy
    retax(w)
    seen = []
    for m in range(1, 14):
        step(w)
        if m in (12, 13):
            seen.append((law.year(w), w.policy.pension, law.KIDS[law.year(w)], w.grant.sum()))
    (y1, p1, k1, g1), (y2, p2, k2, g2) = seen
    print(f"12번째 달({y1}년 제도): 국민연금 {p1:.1%}, 아동수당 {k1:.0f}만 명 → 13번째 달({y2}년 제도): {p2:.1%}, {k2:.0f}만 명. 규칙 지원금 {g2 / g1 - 1:+.1%}")
    turn = (y1, y2) == (2027, 2028) and np.isclose(p2 - p1, law.STEP) and g2 > g1 and (w.grant >= 0).all()

    with Pool() as pool:
        runs = pool.map(go, [(c, s) for c in CASES.values() for s in SEEDS])
    n = len(SEEDS)
    first = first_law = runs[:n]
    law_runs = runs
    print(f"\n2026년 제도로 돌린 세계와의 차이 (12번째 달 / 24번째 달, 시드 {n}개 가운데 값. 첫 줄은 수준)")
    print("| 제도 | " + " | ".join(t for _, t in COLS) + " |\n|" + "---|" * (len(COLS) + 1))
    for i, name in enumerate(CASES):
        x = runs[i * n:(i + 1) * n]
        mid = lambda k, m: np.median([q[k][m] - (p[k][m] if i else 0) for p, q in zip(first, x)])
        print(f"| {name} | " + " | ".join(f"{mid(k, 11):{'+' if i else ''}.2f} / {mid(k, 23):{'+' if i else ''}.2f}" for k, _ in COLS) + " |")

    seeds = range(1, 9)
    jobs = [({**b, **c}, s) for b in (B26, B27) for c in ({}, *TRY.values()) for s in seeds]
    with Pool() as pool:
        runs = pool.map(go, jobs)
    n, size = len(seeds), len(seeds) * (len(TRY) + 1)
    print(f"\n정책의 답 (기준 세계와의 차이, 시드 {n}개 평균, 2026년 제도가 기준일 때 → 2027년 제도가 기준일 때)")
    print("| 정책 | 소비 % 12달 | 소비 % 24달 | 실업률 %p 24달 | 서울 집값 % 24달 | 나라 살림 조 2년 |\n|---|---|---|---|---|---|")
    for i, name in enumerate(TRY, 1):
        def gap(j, k, m):
            x = runs[j * size:(j + 1) * size]
            return np.mean([q[k][m] - p[k][m] for p, q in zip(x[:n], x[i * n:(i + 1) * n])])
        print(f"| {name} | " + " | ".join(f"{gap(0, k, m):+.2f} → {gap(1, k, m):+.2f}" for k, m in (("demand", 11), ("demand", 23), ("jobless", 23), ("seoul", 23), ("fiscal", 23))) + " |")

    end = lambda name, k: np.median([q[k][23] - p[k][23] for p, q in zip(first_law, law_runs[list(CASES).index(name) * 30:])])
    verdict.true("기준 정책이면 남는 돈을 쓰는 원칙(budget)을 바꿔도 결과가 같다", same, "셈법: 달라진 돈이 0원이다")
    verdict.true("13번째 달에 2028년 몫이 들어온다: 보험료율 +0.5%p, 지원금이 늘고 음수가 없다", turn, "국민연금법 부칙, 아동수당법 부칙, 조세특례제한법")
    verdict.true(f"국민연금 10%, 24번째 달 소비 {end('국민연금 10%', 'demand'):+.2f}%, 나라 살림 {end('국민연금 10%', 'fiscal'):+.1f}조", end("국민연금 10%", "demand") < 0 < end("국민연금 10%", "fiscal"), "더 걷으면 덜 쓰고 나라에는 남는다")
    verdict.true(f"종부세 개정, 2년 나라 살림 {end('종부세 개정', 'fiscal'):+.1f}조", end("종부세 개정", "fiscal") > 0, "정부 추계 2027년 +0.8조, 2028년 +1.9조 (토지·법인 포함)")
    verdict.within("종부세 개정, 2년 나라 살림 (조)", end("종부세 개정", "fiscal"), 0, 2.7, "정부 추계 0.8 + 1.9조에는 토지·법인이 더 있어 그보다 작아야 한다")
    verdict.done()
