"""물가·금리·금융(K4) 점검: 평소 모습, 금리 1%p의 효과, 경기 소문 때 물가와 실업.

실행: python3 money_check.py
"""
import numpy as np
from base import Policy, load
from korea import build, crowd, run, step
import money
import verdict

homes = load()
SEEDS = range(1, 21)


def mean_log(policy, word=None, months=24, seeds=SEEDS):
    logs = []
    for s in seeds:
        said = None if word is None else (*word[:2], crowd(len(homes["income"]), word[2], s))
        logs.append(run(homes, months, s, policy, word=said).log)
    return {k: np.mean([[m[k] for m in l] for l in logs], 0) for k in logs[0][0]}


def show():
    w = run(homes, 12, 1, Policy())
    owe = w.debt.sum() / (w.net.sum() * 12) * 100
    print(f"가계 금융부채 / 처분가능소득 {owe:.0f}% (조사 7,009만/6,152만 = 114%, 한국은행 가계신용 기준 128~134%)")
    print(f"빚 있는 집 {(w.debt > 0).mean() * 100:.1f}% (조사 금융부채 보유 50.8%)")
    yearly = (w.debt * (money.loan_rate(w) / 100 + 12 / 360))
    dsr = yearly[w.debt > 0] / np.maximum(w.pay[w.debt > 0], 1)
    late = (w.late > 0) & (w.debt > 0)
    print(f"원리금을 못 낸 집 / 빚 있는 집 {late.sum() / (w.debt > 0).sum() * 100:.2f}%, 빚 금액으로는 {w.overdue:.2f}%")
    print(f"채무조정·개인회생(v15): 시작 때 이미 진행 중 {getattr(w, 'rescued_start', 0) * w.scale:.1f}만 가구, 1년 동안 새로 {getattr(w, 'rescued_all', 0) * w.scale:.1f}만 가구, "
          f"지운 빚 {getattr(w, 'written', 0) * w.scale * 1e-4:.1f}조 (실제 1년 개인회생 신청 14.9만 건 + 신복위 채무조정 신청 약 20만 명)")
    print(f"원리금/소득(DSR) 중앙값 {np.median(dsr) * 100:.0f}%, 40% 넘는 집 {(dsr > 0.4).mean() * 100:.1f}%, 46% 넘는 집 {(dsr > 0.46).mean() * 100:.1f}% (한국은행 가구DB 46% 초과 11.1%)")


    verdict.near("가계 금융부채 / 처분가능소득 (%)", owe, 114, 0.15, "2026년 가계금융복지조사")
    verdict.within("빚 있는 집 (%)", (w.debt > 0).mean() * 100, 45.8, 55.8, "같은 조사 50.8 ± 5")
    verdict.near("원리금이 소득의 46%를 넘는 집 (%)", (dsr > 0.46).mean() * 100, 11.1, 0.15, "한국은행 가구DB 2026-09",
                 known="모형의 빚이 소득의 102%로 조사 114%보다 적고, 모든 빚의 원금을 30년에 걸쳐 갚는다고 봐서 다달이 갚는 돈이 적다")


def effect():
    base = mean_log(Policy(auto_rate=False))
    print(f"\n아무 일 없을 때 (시드 20개 평균): 물가 1년 뒤 {base['cpi'][11]:.2f}% 2년 뒤 {base['cpi'][23]:.2f}% (전망 {money.CPI0}%), "
          f"실업률 {base['jobless'][-12:].mean():.2f}%, 연체율 {base['overdue'][-12:].mean():.2f}% (은행 가계 0.45%, 금융권 0.98%)")
    verdict.within("아무 일 없을 때 1년 뒤 물가 (%)", base["cpi"][11], 2.3, 2.5, "정부·한국은행 전망 2.4")
    verdict.within("아무 일 없을 때 연체율 (%)", base["overdue"][-12:].mean(), 0.45, 0.98, "은행 가계대출 0.45 ~ 금융권 전체 0.98",
                   known="연체 석 달이면 채무조정으로 지워지고, 작은 신용대출이 모형에 없어 낮다 (v15)")
    for d in (1, -1):
        p = mean_log(Policy(shock=d, auto_rate=False))
        out = (p["output"][:12] - base["output"][:12]).mean()
        print(f"기준금리 {d:+d}%p (중앙은행 고정): 1년 생산 {out:+.2f}% (한국은행 ∓0.27), 1년 뒤 물가 {p['cpi'][11] - base['cpi'][11]:+.2f}%p (∓0.1~0.4), "
              f"2년 뒤 {p['cpi'][23] - base['cpi'][23]:+.2f}%p, 소비 {(p['demand'][:12] - base['demand'][:12]).mean():+.2f}%, "
              f"서울 집값 {p['seoul'][-1] - base['seoul'][-1]:+.2f}%, 연체율 {(p['overdue'] - base['overdue']).mean():+.3f}%p")
        # 부호를 뒤집어 '금리 1%p 인상' 쪽으로 맞춰 놓고 본다
        who = f"기준금리 {d:+d}%p"
        verdict.within(f"{who}, 1년 생산 (%, 올릴 때로 뒤집음)", out * d, -0.41, -0.14, "한국은행 −0.27의 절반~1.5배 (폭은 v59가 정함)")
        verdict.within(f"{who}, 1년 뒤 물가 (%p, 올릴 때로 뒤집음)", (p["cpi"][11] - base["cpi"][11]) * d, -0.4, -0.1, "한국은행 보고서·총재 발언 −0.1~−0.4")
        verdict.within(f"{who}, 첫해 소비 (%, 올릴 때로 뒤집음)", (p["demand"][:12] - base["demand"][:12]).mean() * d, -0.7, 0, "KDI 2024-05: 많아야 −0.7")
        verdict.within(f"{who}, 2년 뒤 서울 집값 (%, 올릴 때로 뒤집음)", (p["seoul"][-1] - base["seoul"][-1]) * d, -2.8, -0.9, "한국은행 2022: 2년 뒤 −0.9~−2.8")
    w = mean_log(Policy(), ("worry", 0.9, 300))
    b = mean_log(Policy())
    print("\n경기 소문(300만 가구), 중앙은행 자동: 달  실업률  물가  금리 (평소와 차이)")
    for m in (3, 6, 9, 12, 18, 24):
        print(f"  {m:>2}  {w['jobless'][m - 1] - b['jobless'][m - 1]:+.2f}%p  {w['cpi'][m - 1] - b['cpi'][m - 1]:+.2f}%p  {w['rate'][m - 1] - b['rate'][m - 1]:+.2f}%p")
    j = w["jobless"] - b["jobless"]
    c = w["cpi"] - b["cpi"]
    print(f"  실업률 차이와 물가 차이의 상관 {np.corrcoef(j, c)[0, 1]:+.2f} (필립스 곡선이면 음수)")
    verdict.within("경기 소문 때 실업률과 물가 차이의 상관", np.corrcoef(j, c)[0, 1], -1, -0.2, "필립스 곡선이면 음수")


if __name__ == "__main__":
    show()
    effect()
    verdict.done()
