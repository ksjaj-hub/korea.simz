"""사교육비·교육 지원(v29) 확인: 기준 세계의 사교육비를 2025년 조사와 견주고, 학원비 세액공제·교육 바우처 실험.
코어 4개로 약 2분.
python3 education_check.py"""
from multiprocessing import Pool
import numpy as np
import education, korea
import verdict
from base import Policy, load

H = load()
SEEDS = range(1, 21)
CASES = {"기준": {}, "학원비 공제 15%": dict(edu_credit=15), "학원비 공제 30%": dict(edu_credit=30),
         "바우처 10만 (교육급여 대상)": dict(edu_voucher=10), "바우처 20만 (교육급여 대상)": dict(edu_voucher=20),
         "바우처 10만 (소득 아래 50%)": dict(edu_voucher=10, edu_who="half"), "바우처 10만 (모든 학생)": dict(edu_voucher=10, edu_who="all"),
         "공제 15% + 바우처 10만 (아래 50%)": dict(edu_credit=15, edu_voucher=10, edu_who="half"),
         "바우처 10만 (아래 50%), 쓴 만큼 정부 소비 줄임": dict(edu_voucher=10, edu_who="half", budget="spend")}


def one(args):
    name, seed = args
    w = korea.build(H, seed, None, None, None)
    if CASES[name]:
        w.policy = Policy(**CASES[name])
        korea.retax(w)                                          # lab.py와 같게: 정책을 바꾸고 평소 생활비를 다시 정한다
    fee = np.zeros(w.n)
    for _ in range(24):
        korea.step(w)
        fee += w.fee
    L = w.log
    kid = [max(float(w.kids[w.rank == g].sum()), 1) for g in range(5)]
    return dict(fee=float(fee.sum()) * w.scale * 1e-4 / 2, q_fee=[float(fee[w.rank == g].sum()) / 24 / kid[g] for g in range(5)],
                demand=np.mean([x["demand"] for x in L[:12]]), output=np.mean([x["output"] for x in L[:12]]), jobless=max(x["jobless"] for x in L),
                cost=w.edu_cost * w.scale * 1e-4 / 2, refund=w.edu_refund * w.scale * 1e-4, fiscal=L[-1]["fiscal"],
                q=[float(w.spent_real[w.rank == g].sum()) for g in range(5)], learn=[float(w.learn[w.rank == g].sum()) / kid[g] for g in range(5)])


if __name__ == "__main__":
    w = korea.build(H, 1, None, None, None)
    k, f, pay = w.kids, w.fee_usual, w.income / 12
    print("1. 기준 세계의 사교육비 (2025년 초중고 사교육비조사와 견줌)")
    print(f"   학생 {k.sum() * w.scale:.0f}만 명 (실제 502만), 학생 1인당 월 {f.sum() / k.sum():.1f}만원 (실제 45.8만), 1년 총액 {f.sum() * 12 * w.scale * 1e-4:.1f}조 (실제 27.5조)")
    for name, m in (("월소득 300만 미만", pay < 300), ("800만 이상", pay >= 800)):
        print(f"   {name}: 학생 1인당 {f[m].sum() / max(k[m].sum(), 1):.1f}만원 " + ("(실제 19.2만)" if "300" in name else "(실제 66.2만)"))
    print("   분위별 학생 1인당 (만원): " + " ".join(f"{f[w.rank == g].sum() / max(k[w.rank == g].sum(), 1):.1f}" for g in range(5))
          + f", 학생 있는 집의 분위별 몫 % " + " ".join(f"{(k * (w.rank == g)).sum() / k.sum() * 100:.0f}" for g in range(5)))
    print(f"   낸 소득세가 있는 집의 학생 {(k * (w.tax_year > 0)).sum() / k.sum() * 100:.0f}% (공제는 이 집들만)")
    for who in education.WHO:
        t = education.target(w, who)
        print(f"   바우처 대상 '{who}': 학생 {k[t].sum() * w.scale:.1f}만 명, 그 학생 1인당 원래 학원비 {f[t].sum() / max(k[t].sum(), 1):.1f}만원")
    print(f"   사교육 참여율 {(k * w.edu_P).sum() / k.sum() * 100:.1f}% (실제 75.7%), 참여 학생 1인당 {f.sum() / (k * w.edu_P).sum():.1f}만원 (실제 60.4만)")
    below, _ = education.spread(w, education.per_kid(w, f))
    print(f"   참여 학생 학원비가 감마분포(모양 2)라 볼 때 공제 한도(월 25만) 아래에서 쓰는 돈 몫 {(f * below).sum() / f.sum() * 100:.0f}%")
    survey = "2025년 초중고 사교육비조사"
    verdict.near("학생 (만 명)", k.sum() * w.scale, 502, 0.02, survey)
    verdict.near("학생 1인당 월 사교육비 (만원)", f.sum() / k.sum(), 45.8, 0.15, survey)
    verdict.near("사교육비 1년 총액 (조)", f.sum() * 12 * w.scale * 1e-4, 27.5, 0.15, survey)
    verdict.near("월소득 300만 미만 1인당 (만원)", f[pay < 300].sum() / k[pay < 300].sum(), 19.2, 0.05, f"{survey} (맞춤)")
    verdict.near("월소득 800만 이상 1인당 (만원)", f[pay >= 800].sum() / k[pay >= 800].sum(), 66.2, 0.05, f"{survey} (맞춤)")
    verdict.within("사교육 참여율 (%)", (k * w.edu_P).sum() / k.sum() * 100, 70.7, 80.7, f"{survey} 75.7 ± 5")
    with Pool() as pool:
        got = pool.map(one, [(n, s) for n in CASES for s in SEEDS])
    r = {n: got[i * len(SEEDS):(i + 1) * len(SEEDS)] for i, n in enumerate(CASES)}
    b = r["기준"]
    print("\n2. 실험 (시드 20개 평균, 기준과의 차이. 학원비·정부 돈은 1년 평균 조원)")
    print(f"{'':<34}{'학원비':>8}{'정부 돈':>8}{'소비 1년':>9}{'생산 1년':>9}{'살림 2년':>9}  학생 1인당 학원비 % (1 → 5분위) | 실질 소비 2년 % (1 → 5분위)")
    for n in CASES:
        if n == "기준":
            continue
        x = r[n]
        d = lambda key: np.mean([p[key] - a[key] for a, p in zip(b, x)])
        qf = np.mean([[(p["q_fee"][g] / a["q_fee"][g] - 1) * 100 for g in range(5)] for a, p in zip(b, x)], 0)
        q = np.mean([[(p["q"][g] / a["q"][g] - 1) * 100 for g in range(5)] for a, p in zip(b, x)], 0)
        cost = np.mean([p["cost"] for p in x])
        print(f"{n:<34}{d('fee'):>+8.2f}{cost:>8.2f}{d('demand'):>+9.2f}{d('output'):>+9.2f}{d('fiscal'):>+9.2f}  " + " ".join(f"{v:+.1f}" for v in qf)
              + " | " + " ".join(f"{v:+.2f}" for v in q))
    g = np.mean([a["q_fee"][4] / a["q_fee"][0] for a in b])
    print(f"\n   기준 5분위 / 1분위 학생 1인당 학원비 {g:.2f}배")
    for n in ("학원비 공제 15%", "바우처 10만 (교육급여 대상)", "바우처 10만 (소득 아래 50%)"):
        print(f"   {n}: 5분위 / 1분위 {np.mean([p['q_fee'][4] / p['q_fee'][0] for p in r[n]]):.2f}배, 연말정산 환급 {np.mean([p['refund'] for p in r[n]]):.2f}조(2년째 2월)")
    print("   공제는 한도(학생 1명 연 300만, 월 25만) 아래로 쓰는 집만 학원비를 늘리고, 많이 쓰는 집은 돌려받은 돈만 소득으로 받는다.")
    ratio = lambda n: np.mean([p["q_fee"][4] / p["q_fee"][0] for p in r[n]])
    verdict.true("아래 50%에만 주는 바우처는 학원비 격차를 줄임", ratio("바우처 10만 (소득 아래 50%)") < g, "못사는 집만 학원비를 더 쓴다")
    verdict.within("바우처 10만원 가운데 학원비로 새로 느는 몫", np.mean([p["fee"] - a["fee"] for a, p in zip(b, r["바우처 10만 (소득 아래 50%)"])]) / np.mean([p["cost"] for p in r["바우처 10만 (소득 아래 50%)"]]), 0, 1, "준 돈보다 더 늘 수 없다")
    verdict.done()
