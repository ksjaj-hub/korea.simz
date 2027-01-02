"""법인세(v13) 확인: 세율 1%p, 반도체 불황, 수출 급감 때 법인세·투자·일자리. 시드 20개 평균, 중앙은행 자동."""
import numpy as np
from base import Policy, load
from korea import run
import corp, industry, verdict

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


def cases():
    return {"법인세율 +1%p": (Policy(corp_rate=1.0), None), "법인세율 −1%p": (Policy(corp_rate=-1.0), None),
            "반도체 불황": (Policy(), "chip"), "수출 급감": (Policy(), "export"),
            "반도체 불황 (dart=off)": (Policy(dart="off"), "chip")}


if __name__ == "__main__":
    base = logs(Policy())
    base_off = logs(Policy(dart="off"))
    print(f"과세표준 PROFIT0 {corp.PROFIT0:.0f}조 (2027 예산안 법인세 {corp.TAX0}조 / 실효세율 {corp.ETR0})")
    print(f"v44(다트): 반도체 몫 {corp.CHIP_DART}, 레버리지 {corp.LEVER_DART}, 불황 배수 {corp.CHIP_BUST_DART}, 상반기 실적으로 중간예납 내는 몫 {corp.GROUP}")
    print(f"아무 일 없을 때: 2년 법인세 차이 {base['corp'].sum():+.1f}조 (기준 경로와)")
    verdict.within("아무 일 없을 때 2년 법인세 차이 (조)", base["corp"].sum(), -0.01 * corp.TAX0, 0.01 * corp.TAX0, "기준 경로가 예산안이라 거의 0이어야 한다 (예산의 1%)")
    second = {}
    for name, (p, sc) in cases().items():
        b = base_off if p.dart == "off" else base
        x = logs(p, sc)
        d = x["corp"] - b["corp"]
        y1, y2 = d[:12].sum(), d[12:].sum()
        second[name] = y2
        # 'corp'는 정하는 달(2월 말·7월 말)에 적힌다. 실제로 3~5월·8~9월에 나눠 들어오는 것은 tax_flow.py. 이번 해 이익에 매긴 세금 = 그해 중간예납(대기업집단 몫) + 다음 해 확정신고. 다음 해 8월 중간예납(지난해 기준 몫)은 다음 해 이익 몫
        print(f"{name}: 법인세 1년째 {y1:+.1f}조(그해 8월 {d[6]:+.1f}), 2년째 {y2:+.1f}조(3월 {d[13]:+.1f}, 8월 {d[18]:+.1f}), 2년 합 {d.sum():+.1f}조 "
              f"(다음 해 법인세 {y2 / corp.TAX0 * 100:+.1f}%), 2년 나라 살림 {x['fiscal'][-1] - b['fiscal'][-1]:+.1f}조, "
              f"생산 1년 {x['output'][11] - b['output'][11]:+.2f}% 2년 {x['output'][-1] - b['output'][-1]:+.2f}%, 실업률 차이 가장 큰 때 {max(x['jobless'] - b['jobless'], key=abs):+.2f}%p")
    print("비교: 세율 1%p 환원 연 4.3조(기재부, 2024년 이익 기준. 지금 과세표준은 2배 넘게 커서 연 10조 남짓이 맞다)")
    print("      반도체 불황 해 이익에 매긴 법인세(그해 8~9월 + 다음 해 3~5월, 월별 국세): 2019년 −24%, 2023년 −31% (그때는 반도체 몫이 지금보다 작았다). 2024년 법인세 −22%")
    point = corp.PROFIT0 * 0.01
    verdict.within("법인세율 +1%p, 2년째 세수 (조)", second["법인세율 +1%p"], 0.8 * point, 1.05 * point, f"과세표준의 1% = {point:.1f}조. 투자가 줄어 조금 덜 걷힌다")
    verdict.within("세율 +1%p와 −1%p 세수의 비", -second["법인세율 −1%p"] / second["법인세율 +1%p"], 0.9, 1.1, "작은 변화는 올릴 때와 내릴 때가 거의 거울이다")
    verdict.within("반도체 불황, 다음 해 법인세 (%)", second["반도체 불황"] / corp.TAX0 * 100, -1.8 * 31, -24, "2019년 −24%, 2023년 −31%. 지금은 반도체 몫이 그때의 2배쯤(0.55, 2025년 이익 몫 0.24)이라 아래 끝을 1.8배로 둔다 (v59가 정함)")
    verdict.done()
