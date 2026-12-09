"""법인세(v13) 확인: 세율 1%p, 반도체 불황, 수출 급감 때 법인세·투자·일자리. 시드 20개 평균, 중앙은행 자동."""
import numpy as np
from base import Policy, load
from korea import run
import corp, industry

homes = load()
SEEDS = range(1, 21)


def logs(policy, scenario=None):
    out = []
    for s in SEEDS:
        from korea import build, step
        w = build(homes, s, policy, None, None)
        if scenario:
            industry.scenario(w, scenario)
        for _ in range(24):
            step(w)
        out.append({k: np.array([m[k] for m in w.log]) for k in ("corp", "fiscal", "jobless", "output")})
    return {k: np.mean([o[k] for o in out], 0) for k in out[0]}


if __name__ == "__main__":
    base = logs(Policy())
    print(f"과세표준 PROFIT0 {corp.PROFIT0:.0f}조 (2027 예산안 법인세 {corp.TAX0}조 / 실효세율 {corp.ETR0})")
    print(f"아무 일 없을 때: 2년 법인세 차이 {base['corp'].sum():+.1f}조 (기준 경로와)")
    cases = {"법인세율 +1%p": (Policy(corp_rate=1.0), None), "법인세율 −1%p": (Policy(corp_rate=-1.0), None),
             "반도체 불황": (Policy(), "chip"), "수출 급감": (Policy(), "export")}
    for name, (p, sc) in cases.items():
        b, x = base, logs(p, sc)
        d = x["corp"] - b["corp"]
        print(f"{name}: 법인세 3월(15번째 달) {d[14]:+.1f}조, 8월(20번째 달) {d[19]:+.1f}조, 2년 합 {d.sum():+.1f}조 "
              f"(다음 해 법인세 {d[14] / corp.TAX0 * 100:+.1f}%), 2년 나라 살림 {x['fiscal'][-1] - base['fiscal'][-1]:+.1f}조, "
              f"생산 1년 {x['output'][11] - b['output'][11]:+.2f}% 2년 {x['output'][-1] - b['output'][-1]:+.2f}%, 실업률 차이 가장 큰 때 {max(x['jobless'] - b['jobless'], key=abs):+.2f}%p")
    print("비교: 세율 1%p 환원 연 4.3조(기재부, 2024년 이익 기준. 지금 과세표준은 2배 넘게 커서 연 10조 남짓이 맞다), 2023년 반도체 불황 뒤 2024년 법인세 −22%(그때는 반도체 몫이 지금보다 작았다)")
