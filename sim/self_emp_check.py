"""자영업(v21) 확인: 가게 수·매출·대출·폐업·연체를 공식 통계와 비교하고, 금리·최저임금·소비·수출·유가·이자 지원이 가게에 어떻게 번지는지 본다.
실행: python3 self_emp_check.py   (코어 4개로 약 3분)"""
import numpy as np
from multiprocessing import Pool
from base import Policy, load
from korea import build, run
import lab, self_emp
import verdict

homes = load()
SEEDS = range(1, 21)
KEYS = ("shop", "shut", "shop_late", "shop_late_v", "fresh", "demand", "jobless", "output", "fiscal", "cpi")
lab.SERIES = tuple(dict.fromkeys(lab.SERIES + KEYS))


def one(args):
    seed, c = args
    return lab.world(homes, seed, c)


def diff(pool, c, base=None):
    c = {**lab.BASE26, **c}
    b = {**lab.BASE26, **(base or {"auto": c["auto"]})}
    x = pool.map(one, [(s, b) for s in SEEDS])
    y = pool.map(one, [(s, c) for s in SEEDS])
    d = {k: np.mean([np.array(q["series"][k]) - np.array(p["series"][k]) for p, q in zip(x, y)], 0) for k in KEYS}
    spend = np.mean([[(q["spent"][g] - p["spent"][g]) / p["spent"][g] * 100 for g in range(5)] for p, q in zip(x, y)], 0)
    return d, spend


def show(name, d, spend):
    print(f"{name:<22} 가게 이익 1년 {d['shop'][11]:+.1f}% 2년 {d['shop'][23]:+.1f}%, 폐업률 1년 {d['shut'][:12].mean():+.2f}%p, 연체율 {d['shop_late'][:12].mean():+.2f}%p(취약 {d['shop_late_v'][:12].mean():+.2f}), 새출발 약정 1년 {d['fresh'][:12].sum():+.1f}조, "
          f"소비 1년 {d['demand'][11]:+.2f}%p, 생산 1년 {d['output'][11]:+.2f}%p, 실업률 최대 {max(d['jobless'], key=abs):+.2f}%p, 2년 살림 {d['fiscal'][-1]:+.1f}조, "
          f"분위별 2년 소비 " + " ".join(f"{v:+.2f}" for v in spend))


if __name__ == "__main__":
    w = build(homes, 1, None, None, None)
    s = w.shop_ids
    print(f"가게 주인 집 {w.shop_n * w.scale:.0f}만 (실제 자영업자 578.4만), 그중 고용원 있는 가게 {(w.shop_lab > 0).mean() * 100:.1f}% (실제 25.6%)")
    print(f"가게 1년 매출 평균 {w.shop_R0.mean() * 12:,.0f}만원 (임차 소상공인 2억 1,200만), 열린 가게 1년 이익 평균 {w.shop_profit[w.shop_closed == 0].mean() * 12:,.0f}만원 (영업이익 4,800만, 이자 전)")
    print(f"가게 대출 {w.shop_loan0.sum() * w.scale * 1e-4:,.0f}조 (자영업자 대출 1,095.5조 중 사업자대출 몫 어림 712조), 빌린 가게 {(w.shop_loan0 > 0).mean() * 100:.1f}% (320.1만/578.4만 = 55.3%)")
    print(f"모형 전체 사업소득 중 가게 몫 {w.shop_biz.sum() / (w.income * w.share[:, 1]).sum() * 100:.1f}%, 소득 분위별 가게 주인 몫 " + " ".join(f"{((w.rank[s] == q).sum() / (w.rank == q).sum()) * 100:.0f}%" for q in range(5)))
    with Pool(4) as pool:
        runs = pool.map(one, [(s, lab.BASE26) for s in SEEDS])
        L = lambda k: np.mean([r["series"][k] for r in runs], 0)
        print(f"기준 세계 2년 평균: 폐업률 {L('shut').mean():.2f}% (실제 9.06%), 자영업 대출 연체율 {L('shop_late').mean():.2f}% (실제 2.04%), 취약 {L('shop_late_v').mean():.2f}% (12.68%), 가게 이익 {L('shop').mean():.1f}, 새출발기금 약정 1년 {L('fresh').sum() / 2:.1f}조 (2026년 월 5,072억 → 6.1조)")
        bok, nts = "한국은행 금융안정보고서 2026년 1분기", "국세청 2025"
        verdict.near("가게 주인 (만)", w.shop_n * w.scale, 578.4, 0.02, "경제활동인구조사 자영업자")
        verdict.within("고용원 있는 가게 (%)", (w.shop_lab > 0).mean() * 100, 23.6, 27.6, "경제활동인구조사 25.6 ± 2")
        verdict.within("사업자 대출이 있는 가게 (%)", (w.shop_loan0 > 0).mean() * 100, 50.3, 60.3, f"{bok} 55.3 ± 5")
        verdict.within("폐업률 (%)", L("shut").mean(), 8.56, 9.56, f"{nts} 9.06 (맞춤) ± .5")
        verdict.near("자영업 대출 연체율 (%)", L("shop_late").mean(), 2.04, 0.15, f"{bok} (맞춤)")
        verdict.near("취약 자영업자 연체율 (%)", L("shop_late_v").mean(), 12.68, 0.15, f"{bok} (맞춤)")
        verdict.near("가게 1년 매출 평균 (만원)", w.shop_R0.mean() * 12, 21200, 0.15, "소상공인실태조사, 임차 소상공인",
                     known="견줄 통계가 가게를 빌려 하는 소상공인만이다. 모형은 혼자 일하는 사람까지 578만 모두라 낮다")
        v = w.shop_vuln
        print(f"취약 자영업자 (v27): {v.sum() * w.scale:.1f}만 가게, 대출의 {w.shop_loan0[v].sum() / w.shop_loan0.sum() * 100:.1f}% (한은 연체율로 거꾸로 푼 값 10.7%), "
              + "소득 분위별 " + " ".join(f"{((w.rank[s] == q) & v).sum() / max(v.sum(), 1) * 100:.0f}%" for q in range(5)))
        print("\n정책·상황 하나만 바꿨을 때 (시드 20개 평균, 분위별 소비는 1~5분위)")
        for name, c, base in (("금리 +1%p (고정)", dict(rate=4.25, auto=False), None), ("금리 −1%p (고정)", dict(rate=2.25, auto=False), None),
                              ("최저임금 10,700원(+3.7%)", dict(min_wage=1.07), None), ("최저임금 +16.4%", dict(min_wage=round(1.032 * 1.164, 4)), None),
                              ("경기 소문 300만 가구", dict(scenario="worry"), dict(scenario="none")), ("수출 급감", dict(scenario="export"), dict(scenario="none")),
                              ("유가 +30%", dict(scenario="oil_up"), dict(scenario="none")), ("이자 지원 1%p", dict(shop_aid=1.0), None),
                              ("이자 지원 1%p, 지출로", dict(shop_aid=1.0, budget="spend"), dict(budget="spend")),
                              ("새출발기금 없음", dict(fresh=0.0), None), ("새출발기금 2배", dict(fresh=2.0), None), ("새출발기금 감면율 90%", dict(fresh_cut=0.9), None),
                              ("금리 +1%p, 새출발기금 없음", dict(rate=4.25, auto=False, fresh=0.0), dict(auto=False, fresh=0.0)), ("금리 +1%p, 새출발기금 2배", dict(rate=4.25, auto=False, fresh=2.0), dict(auto=False, fresh=2.0))):
            d, spend = diff(pool, c, base)
            show(name, d, spend)
            if name == "금리 +1%p (고정)":
                verdict.within("금리 +1%p에 자영업 연체율 (%p)", d["shop_late"][:12].mean(), 0.15, 0.5, "2022~23년 금리 3%p에 약 0.5% → 1%대 (1%p에 0.2~0.4쯤, 폭은 v59가 정함)")
                verdict.true("금리가 오르면 폐업률도 오름", d["shut"][:12].mean() > 0, "2022~23년")
    verdict.done()
