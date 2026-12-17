"""매수 목적별 독립 정책 비교. python buyer_report.py로 웹 자료를 만든다."""
from dataclasses import replace
import json
from pathlib import Path

import numpy as np

from backtest import base_term_homes, homes
from base import Policy
from korea import build, step
from lab import SEEDS
from variables import buyers


def simulate(sample, seed, scenario):
    policy = Policy(auto_rate=False, gap_ban=scenario != "invest")
    if scenario == "first":
        policy = replace(policy, first=policy.ltv)
    w = build(sample, seed, policy, None, None, outside=(buyers,))
    if scenario == "rate":
        # 초기 계약은 같은 상태에서 출발한다. 기준금리를 첫 달부터 1%p 올려 유지한다.
        w.rate += 1
        w.loan_rate += 1
    for _ in range(12):
        step(w)
    assert np.isclose(sum(m["trades"] for m in w.log), w.buy_count.sum() * w.scale)
    return w.buy_count, w.buy_loan, w.buy_value


def main():
    sample = base_term_homes(homes)
    report = {}
    for scenario in ("base", "first", "invest", "rate"):
        draws = [simulate(sample, s, scenario) for s in SEEDS]
        n, loan, price = np.sum(draws, axis=0)
        report[scenario] = [
            [dict(label=label, count=n[k, j] / len(SEEDS),
                  price=price[k, j] / n[k, j] if n[k, j] else None,
                  loan=loan[k, j] / n[k, j] if n[k, j] else None)
             for j, label in enumerate(buyers.LABELS)]
            for k in range(2)]
        print(scenario, (n / len(SEEDS)).round(2), flush=True)
    path = Path(__file__).resolve().parents[1] / "web" / "buyer_report.json"
    path.write_text(json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
