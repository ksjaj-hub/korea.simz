"""곡물·금속 원자재(v20) 확인: 곡물 급등, 금속 급등, 곡물 급락(비대칭). 시드 20개 평균, 중앙은행 자동."""
import numpy as np
from base import Policy, load
from korea import build, step
import commodity
import verdict

homes = load()
SEEDS = range(1, 21)
KEYS = ("cpi", "rate", "demand", "jobless", "output", "fiscal", "corp", "kospi", "seoul", "rest")


def logs(policy, kind=None, mood=1.0):
    out = []
    for s in SEEDS:
        w = build(homes, s, policy, None, None)
        if kind:
            setattr(w, kind + "_mood", mood)
        ex = []
        for _ in range(24):
            step(w)
            ex.append(w.exports)
        out.append({k: np.array([m[k] for m in w.log]) for k in KEYS} | {"spent": w.spent.copy(), "rank": w.rank.copy(), "exports": np.array(ex)})
    return out


def mean(o, k):
    return np.mean([x[k] for x in o], 0)


if __name__ == "__main__":
    for n, k in commodity.KINDS.items():
        print(f"{n}: 수입 {k.imp:.1f}조, 같이 오르는 수출 {k.follow_x * k.exp:.1f}조, 순 {k.net():.1f}조/년. 국제 값 10%에 소비자물가 {k.pass_ * 10:.3f}%p(가계 {k.pass_ * commodity.HOME / 10:.1f}조), "
              f"다 넘긴 뒤 회사 몫 {(k.net() - k.pass_ * commodity.HOME) / 10:.1f}조, 수출 값에 얹는 몫 {k.expass}")
    base = logs(Policy())
    cases = {"곡물 급등 +30%": (Policy(), "grain", 1.3), "곡물 급락 −30%": (Policy(), "grain", 0.7), "금속 급등 +30%": (Policy(), "metal", 1.3),
             "금속 급락 −30%": (Policy(), "metal", 0.7), "곡물 급등 + 중앙은행 가만히": (Policy(auto_rate=False), "grain", 1.3)}
    top = {}
    for name, (p, kind, mood) in cases.items():
        b = base if p.auto_rate else logs(Policy(auto_rate=False))
        x = logs(p, kind, mood)
        d = {k: mean(x, k) - mean(b, k) for k in KEYS}
        top[name] = d["cpi"][np.argmax(np.abs(d["cpi"]))]
        if name == "곡물 급등 +30%":
            why = "모형은 국제 값 → 수입 값 시차 넉 달을 더 두고 10%에 0.25를 쓴다. 연구보다 작고 느리다 (v20부터)"
            verdict.within("곡물 +30%, 여섯 달 뒤 물가 (%p)", d["cpi"][5], 0.44, 1.31, "김종진 외 2020: 10%에 +0.29 → 0.87의 절반~1.5배", known=why)
            verdict.within("곡물 +30%, 가장 클 때 물가 (%p)", top[name], 0.59, 1.76, "김종진 외 2020: 10%에 장기 +0.39 → 1.17의 절반~1.5배", known=why)
        ex = (mean(x, "exports") / mean(b, "exports") - 1) * 100
        spend = [np.mean([(a["spent"][a["rank"] == q].sum() / c["spent"][c["rank"] == q].sum() - 1) * 100 for a, c in zip(x, b)]) for q in range(5)]
        print(f"{name}: 물가 최대 {max(d['cpi'], key=abs):+.2f}%p({int(np.argmax(np.abs(d['cpi']))) + 1}달) 6달 {d['cpi'][5]:+.2f} 1년 {d['cpi'][11]:+.2f} 2년 {d['cpi'][-1]:+.2f}, 금리 최대 {max(d['rate'], key=abs):+.2f}%p, "
              f"소비 1년 {d['demand'][11]:+.2f}%p 2년 {d['demand'][-1]:+.2f}, 수출량 2년 {ex[-1]:+.2f}%, 생산 최대 {max(d['output'], key=abs):+.2f}%p, 실업률 최대 {max(d['jobless'], key=abs):+.2f}%p, "
              f"법인세 2년 {d['corp'].sum():+.1f}조, 주가 2년 {d['kospi'][-1]:+.1f}, 서울 집값 2년 {d['seoul'][-1]:+.2f}% 그 외 {d['rest'][-1]:+.2f}%, 나라 살림 2년 {d['fiscal'][-1]:+.1f}조, "
              "분위별 2년 소비 " + " ".join(f"{s:+.2f}" for s in spend))
    print("비교: 수입곡물 10%에 소비자물가 6개월 +0.29%, 장기 +0.39%, 내릴 때 유의하지 않음(김종진 외 2020). 원자재 10%(유가 포함)에 소비자물가 추세면 최대 +0.2%p, 일시적 +0.05%p(한국은행 2021). "
          "원자재 10%에 수출 물량 −0.25%(무역협회 2021). 유가 +30%(oil_check.py): 물가 1년 +0.39%p, 소비 −0.51%p")
    verdict.within("곡물이 내릴 때 물가 / 오를 때", -top["곡물 급락 −30%"] / top["곡물 급등 +30%"], 0, 0.5, "김종진 외 2020: 내릴 때 가공식품은 1/3, 소비자물가는 뚜렷하지 않음")
    verdict.within("금속 +30%, 가장 클 때 물가 (%p)", top["금속 급등 +30%"], 0, 0.6, "한국은행 2021: 원자재 10%에 많아야 +0.2 (유가 포함)")
    verdict.done()
