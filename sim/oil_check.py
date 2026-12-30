"""유가·유류세(v17) 확인: 유가 급등·급락, 유류세 인하를 끝내거나 넓힐 때. 시드 20개 평균, 중앙은행 자동."""
import numpy as np
from base import Policy, load
from korea import build, step
import oil
import verdict

homes = load()
SEEDS = range(1, 21)
KEYS = ("cpi", "rate", "demand", "jobless", "output", "fiscal", "corp", "kospi", "seoul", "rest")


def logs(policy, mood=1.0):
    out = []
    for s in SEEDS:
        w = build(homes, s, policy, None, None)
        w.oil_mood = mood
        for _ in range(24):
            step(w)
        out.append({k: np.array([m[k] for m in w.log]) for k in KEYS} | {"spent": w.spent.copy(), "rank": w.rank.copy()})
    return out


def mean(o, k):
    return np.mean([x[k] for x in o], 0)


if __name__ == "__main__":
    firm = (oil.NET - oil.PASS * oil.HOME) * (1 - oil.EXPASS)
    print(f"에너지 순수입 {oil.NET:.0f}조/년, 유가 10%에 가계가 값으로 {oil.PASS * oil.HOME / 10:.1f}조, 회사 이익에서 {firm / 10:.1f}조 (이익의 {firm / 10 / 1083 * 100:.2f}%)")
    base = logs(Policy())
    cases = {"유가 급등 +30%": (Policy(), oil.SCENARIOS["oil_up"]), "유가 급락 −30%": (Policy(), oil.SCENARIOS["oil_down"]),
             "유류세 인하 끝 (휘발유 15→0%, 경유 25→0%)": (Policy(fuel_cut=-25), 1), "유류세 인하 +10%p (휘발유 25%, 경유 30%)": (Policy(fuel_cut=10), 1),
             "유가 급등 + 중앙은행 가만히": (Policy(auto_rate=False), oil.SCENARIOS["oil_up"])}
    for name, (p, mood) in cases.items():
        b = base if p.auto_rate else logs(Policy(auto_rate=False))
        x = logs(p, mood)
        d = {k: mean(x, k) - mean(b, k) for k in KEYS}
        if name.startswith("유가 급등 +30%"):
            verdict.within("유가 +30%, 1년 뒤 물가 (%p)", d["cpi"][11], 0.33, 0.60, "KDI 2026-05: 10%에 +0.11~0.20")
        if name.startswith("유가 급락"):
            verdict.within("유가 −30%, 1년 뒤 물가 (%p)", d["cpi"][11], -0.60, -0.33, "KDI 2026-05: 10%에 0.11~0.20")
        if name.startswith("유류세 인하 끝"):
            verdict.true("유류세 인하가 끝나면 값과 세수가 같이 오름", d["cpi"][11] > 0 and d["fiscal"][11] > 0, "세금이 는 만큼")
        spend = [np.mean([(a["spent"][a["rank"] == q].sum() / c["spent"][c["rank"] == q].sum() - 1) * 100 for a, c in zip(x, b)]) for q in range(5)]
        print(f"{name}: 물가 최대 {max(d['cpi'], key=abs):+.2f}%p({int(np.argmax(np.abs(d['cpi']))) + 1}달) 1년 {d['cpi'][11]:+.2f} 2년 {d['cpi'][-1]:+.2f}, 금리 최대 {max(d['rate'], key=abs):+.2f}%p, "
              f"소비 1년 {d['demand'][11]:+.2f}%p 2년 {d['demand'][-1]:+.2f}, 생산 최대 {max(d['output'], key=abs):+.2f}%p, 실업률 최대 {max(d['jobless'], key=abs):+.2f}%p, "
              f"법인세 2년 {d['corp'].sum():+.1f}조, 주가 2년 {d['kospi'][-1]:+.1f}, 서울 집값 2년 {d['seoul'][-1]:+.2f}% 그 외 {d['rest'][-1]:+.2f}%, 나라 살림 1년 {d['fiscal'][11]:+.1f}조 2년 {d['fiscal'][-1]:+.1f}조, "
              "분위별 2년 소비 " + " ".join(f"{s:+.2f}" for s in spend))
    print("비교: KDI 2026-05 두바이 10%에 물가 +0.11~0.20%p, 고유가 장기화(105달러)면 그해 +1.6%p. 유류세 10% 인하에 세수 1.2~1.8조/년. 휘발유 15% 인하 = 리터당 122원")
    verdict.done()
