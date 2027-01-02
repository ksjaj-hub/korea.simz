"""주식·금융자산(v16) 확인: 가계 주식 분포, 주가 급등·급락, 증권거래세율, 금리의 효과. 시드 20개 평균, 중앙은행 자동."""
import numpy as np
from base import Policy, load
from korea import build, step
import stocks
import verdict

homes = load()
SEEDS = range(1, 21)
KEYS = ("kospi", "stx", "demand", "seoul", "rest", "jobless", "fiscal", "output")


def logs(policy, mood=1.0, shock=0.0):
    out = []
    for s in SEEDS:
        w = build(homes, s, policy, None, None)
        w.k_mood = mood
        if shock:                                            # 화면처럼 기준금리를 바꾸고 중앙은행도 새 금리를 기준으로
            from dataclasses import replace
            w.rate += shock; w.loan_rate += shock
            w.policy = replace(w.policy, start_rate=w.policy.start_rate + shock)
        for _ in range(24):
            step(w)
        out.append({k: np.array([m[k] for m in w.log]) for k in KEYS} | {"spent": w.spent.copy(), "rank": w.rank.copy(), "sold": None})
    return out


def mean(o, k):
    return np.mean([x[k] for x in o], 0)


if __name__ == "__main__":
    w = build(homes, 1, None, None, None)
    v = w.stock
    tot = v.sum() * w.scale * 1e-4
    print(f"가계 주식 {tot:,.0f}조 (현금의 {stocks.SHARE:.1%}), 가진 집 {w.stock_hold:.0%}, 가진 집은 현금의 {w.stock_part:.0%}")
    print("소득 분위별 주식 몫(전체 중):", " ".join(f"{v[w.rank == q].sum() / v.sum():.0%}" for q in range(5)),
          "| 처분가능소득 대비", f"{tot / ((w.pay / 12 * (1 - w.tax_rate)).sum() * 12 * w.scale * 1e-4):.0%}")
    off = logs(Policy(stocks="off"))
    base = logs(Policy())
    print("기준 세계 v15와 차이(24개월 평균 차이 최대): " + ", ".join(f"{k} {np.max(np.abs(mean(base, k) - mean(off, k))):.3f}" for k in ("demand", "seoul", "rest", "jobless")))
    print(f"기준 세계 주가 24개월 {mean(base, 'kospi')[-1]:.1f}, 시드 범위 {np.min([x['kospi'][-1] for x in base]):.1f}~{np.max([x['kospi'][-1] for x in base]):.1f}")
    cases = {"주가 급등 +30%": (Policy(), stocks.SCENARIOS["boom"], 0), "주가 급락 −30%": (Policy(), stocks.SCENARIOS["crash"], 0),
             "거래세 +0.05%p (0.25%)": (Policy(stx=0.05), 1, 0), "거래세 −0.05%p (코스피 거래세 폐지)": (Policy(stx=-0.05), 1, 0),
             "기준금리 +1%p": (Policy(), 1, 1.0)}
    use = w.usual.sum() * 12 * w.scale * 1e-4                      # 가계 소비 (조/년)
    verdict.within("주식을 꺼도 기준 세계가 같음, 가장 큰 차이", max(np.max(np.abs(mean(base, k) - mean(off, k))) for k in ("demand", "seoul", "rest", "jobless")), 0, 0.01, "주가가 그대로면 효과가 없어야 한다")
    for name, (p, mood, shock) in cases.items():
        x = logs(p, mood, shock)
        d = {k: mean(x, k) - mean(base, k) for k in KEYS}
        if mood != 1:
            verdict.near(f"{name}, 1년 뒤 소비 (%)", d["demand"][11], (mood - 1) * tot * 0.013 / use * 100, 0.5, "한국은행 2026: 평가이익 1만원에 소비 130원. 경기로 되먹임이 있어 ±50% (v59가 정함)")
        if p.stx:
            verdict.true(f"{name}, 세수가 세율과 같은 쪽", d["stx"][:12].sum() * p.stx > 0, "세율이 낮을 때는 올리면 더 걷힌다")
        spend = [np.mean([(a["spent"][a["rank"] == q].sum() / b["spent"][b["rank"] == q].sum() - 1) * 100 for a, b in zip(x, base)]) for q in range(5)]
        print(f"{name}: 주가 6개월 {d['kospi'][5]:+.1f} 24개월 {d['kospi'][-1]:+.1f}, 증권거래세 1년 {d['stx'][:12].sum():+.2f}조 2년 {d['stx'].sum():+.2f}조, "
              f"소비 1년 {d['demand'][11]:+.2f}%p 2년 {d['demand'][-1]:+.2f}%p, 서울 집값 2년 {d['seoul'][-1]:+.2f}% 그 외 {d['rest'][-1]:+.2f}%, "
              f"실업률 최대 {max(d['jobless'], key=abs):+.2f}%p, 2년 나라 살림 {d['fiscal'][-1]:+.1f}조, 분위별 2년 소비 " + " ".join(f"{s:+.2f}" for s in spend))
    print("비교: 한은 2026 주식 자산효과 1.3%(평가이익 1만원에 소비 130원). 2026년 1~5월 증권거래세 5.4조 + 농특세 7.7조(그해 지수 5,000→7,800)")
    verdict.done()
