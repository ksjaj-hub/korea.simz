"""위기 첫 분기에 생산이 한꺼번에 주는 까닭 나누기(v63): 2008년 4분기에 실제 생산은 평소보다 5.4% 적었는데 모형은 수출이 준 만큼만 넣으면 v60까지 1.5%만 줄었다. 무엇이 비었나.
실행: python3 first_check.py        (엔진을 거의 안 돌린다, 몇 초)

1. 나누기: 소비·정부·설비·건설·수출·재고가 지난 5년 추세보다 얼마나 적었나를 GDP에서 차지하는 몫으로 곱하고, 그중 수입이 대신 준 몫을 뺀다(수입 몫은 분기 기여도 회귀로 잰다).
   재고는 추세가 없어서 GDP에 견준 비율이 지난 5년 평균보다 얼마나 낮은지로 센다.
2. 재고를 규칙으로 넣을 수 있나: 재고투자(최종수요의 %)를 이번·앞 세 분기 수요 증가율로 잰다. 수요가 줄 때마다 재고를 던다면 더한 값이 0보다 뚜렷이 커야 한다.
3. '깊은 불황에는 모두가 더 덜 쓴다'를 규칙으로 넣을 수 있나: 지금 규칙 다섯이 못 맞힌 분기 소비를 생산이 1% 넘게 적은 몫으로 잰다. 소비가 줄어 생산이 준 몫이 섞이므로,
   소비를 뺀 나머지 생산이 준 몫만 써서도 잰다(도구 변수).

결과 (2027-01-02): 2008년 4분기의 −5.4 중 소비 −2.4, 수출 −1.1, 재고 −0.9, 설비 −0.5, 건설 −0.5. 재고는 금융위기에만 크게 줄었고(2008년에 쌓인 것을 덜어냄) 다른 위기에는 안 그랬다.
소비를 더 줄이는 규칙은 외환위기에서만 뚜렷하다. 그래서 둘 다 규칙으로 안 넣었다. 재고는 넣으면 금융위기는 맞지만 다른 위기는 더 틀린다.
첫 분기에는 해외여행 같은 나라 밖 소비가 준 몫(0.8%p)도 있어서 국내 소비는 −2.1%였다 (ECOS 200Y145).

자료: GDP·재고·수출·수입 실질 계절조정은 한국은행 자료를 국제통화기금이 모은 것(세인트루이스 연준 FRED, data/api/ecos_stock.csv), 나머지는 한국은행 ECOS 200Y102 전기비(ecos_long.csv, ecos_consume.csv, ecos_invest.csv)와 200Y108의 2008년 3분기 금액.
"""
import numpy as np
import verdict
from macro_backtest import (LONG, WAVES, again, back, by_quarter, change, noticed, off_trend, off_usual, read, rmse, rules, swing, tight)

STOCK, CONS, INV = "ecos_stock.csv", "ecos_consume.csv", "ecos_invest.csv"
AT = "2008Q3"                                                    # 200Y108 실질 계절조정 금액을 아는 때 (십억원)
PARTS = (("소비", "10122", 198782.8, (LONG, CONS)), ("정부", "10128", 49724.4, (CONS,)), ("설비", "10123", 33064.8, (INV, CONS)), ("건설", "10124", 63133.1, (INV, CONS)))
SHOW = ("1998Q1", "1998Q2", "2003Q2", "2003Q3", "2008Q4", "2009Q1", "2020Q1", "2020Q2")
inside = lambda q, names: any(a <= q <= b for n, a, b in WAVES if n in names)


def chain(anchor, item, files):
    """AT의 금액에 전기비(%)를 앞뒤로 이어 금액으로."""
    d, out = {k: v for f in files for k, v in read(f, item).items()}, {AT: anchor}
    q = AT
    while q in d:
        out[back(q, 1)] = out[q] / (1 + d[q] / 100)
        q = back(q, 1)
    q = back(AT, -1)
    while q in d:
        out[q] = out[back(q, 1)] * (1 + d[q] / 100)
        q = back(q, -1)
    return out


log = lambda x: {q: 100 * np.log(v) for q, v in x.items()}


def ols(rows, y):
    return np.linalg.lstsq(rows, y, rcond=None)[0]


if __name__ == "__main__":
    Y, I, X, M = (read(STOCK, k) for k in ("NGDPRSAXDCKRQ", "NINVRSAXDCKRQ", "NXRSAXDCKRQ", "NMRSAXDCKRQ"))
    own = {name: chain(at, item, files) for name, item, at, files in PARTS} | {"수출": X}
    # 수입이 대신 준 몫: 수입의 분기 기여도 = Σ 몫 × 수요의 기여도
    add = lambda x, q: 100 * (x[q] - x[back(q, 1)]) / Y[back(q, 1)]
    need = ("소비", "설비", "건설", "수출")
    t = [q for q in sorted(Y) if back(q, 1) in Y and q in M and all(q in own[k] and back(q, 1) in own[k] for k in need)]
    k = ols(np.array([[1, *(add(own[n], q) for n in need), add(I, q)] for q in t]), np.array([add(M, q) for q in t]))
    bought = dict(zip((*need, "재고"), k[1:])) | {"정부": 0.15}      # 정부의 수입 몫은 어림 (D). 정부 소비는 위기에 거의 안 움직여 답에 안 닿는다
    print(f"1. 수요 1에 수입이 차지하는 몫 ({t[0]}~{t[-1]}): " + ", ".join(f"{n} {v:.2f}" for n, v in bought.items()))
    gap, off = off_trend(log(Y)), {n: off_trend(log(x)) for n, x in own.items()}
    pile = off_usual({q: 100 * I[q] / Y[q] for q in Y}, 20)
    print("   평소보다 적은 생산을 나누면 (GDP의 %p)   GDP" + "".join(f"{n:>6}" for n in (*own, "재고")) + "     합")
    part = {}
    for q in SHOW:
        part[q] = {n: (1 - bought[n]) * own[n][back(q, 1)] / Y[back(q, 1)] * off[n][q] if q in off[n] else 0.0 for n in own} | {"재고": (1 - bought["재고"]) * pile[q]}
        print(f"      {q}                                {gap[q]:+6.1f}" + "".join(f"{v:+8.1f}" for v in part[q].values()) + f"{sum(part[q].values()):+8.1f}")
    print(f"   2008Q4의 수입은 평소보다 {off_trend(log(M))['2008Q4']:+.1f}%: 재고를 던 것의 {bought['재고']:.0%}는 수입이 대신 줄었다")

    print("\n2. 수요가 1% 덜 늘 때 재고투자가 (최종수요의 %) 이번 분기와 그 뒤 세 분기 동안 모두 얼마나 주나")
    sold = {q: Y[q] + M[q] - I[q] for q in Y if q in M}
    grow, pile = off_usual(change(log(sold)), 20), off_usual({q: 100 * I[q] / sold[q] for q in sold}, 20)
    size = {}
    for title, skip, first in (("모두", (), "0"), ("금융위기 뺌", ("금융위기",), "0"), ("위기 넷 뺌", [n for n, *_ in WAVES], "0"), ("2010년~, 코로나 뺌", ("코로나",), "2010Q3")):
        t = [q for q in sorted(pile) if q >= first and all(back(q, j) in grow for j in range(4)) and not inside(q, skip)]
        a, b = np.array([[1, *(grow[back(q, j)] for j in range(4))] for q in t]), np.array([pile[q] for q in t])
        fits = [ols(a[i], b[i])[1:].sum() for i in again(len(t), 8, 500)]
        size[title] = ols(a, b)[1:].sum(), *np.quantile(fits, (0.05, 0.95))
        print(f"      {title} ({len(t)}개): {size[title][0]:+.2f} ({size[title][1]:+.2f}~{size[title][2]:+.2f})")

    print("\n3. 지금 규칙 다섯이 못 맞힌 분기 소비: 생산이 1% 넘게 적은 몫 1%마다 더 덜 쓴 폭 (%)")
    idle, mind, before = {**read(LONG, "KOR"), **read("ecos_macro.csv", "I61BC")}, read("ecos_macro.csv", "FME"), read(LONG, "FMEA")
    eat = off_usual({**read(LONG, "10122"), **read(CONS, "10122")})
    cause = ({**swing(before), **swing(by_quarter(mind))}, change(noticed(idle)), change(idle), change({q: min(0.0, v) for q, v in gap.items()}), change(tight(gap)))
    k = np.array(rules("2026", 1))
    food = off["소비"]
    other = {q: gap[q] - part_ for q in gap if q in food and back(q, 1) in own["소비"] for part_ in [(1 - bought["소비"]) * own["소비"][back(q, 1)] / Y[back(q, 1)] * food[q]]}
    deep, rest = (change({q: max(0.0, -v - 1) for q, v in x.items()}) for x in (gap, other))
    names = [n for n, *_ in WAVES]
    more = {}
    for title, use in (("위기 넷", names), ("외환위기 뺌", names[1:]), ("외환위기·코로나 뺌", names[1:3]), *((n, [n]) for n in names)):
        t = [q for q in sorted(eat) if inside(q, use) and all(q in c for c in (*cause, deep, rest))]
        miss = np.array([eat[q] - sum(s * c[q] for s, c in zip(k, cause)) for q in t])
        x, z = np.array([deep[q] for q in t]), np.array([rest[q] for q in t])
        more[title] = -float(x @ miss / (x @ x)), -float(z @ miss / (z @ x))
        print(f"      {title} ({len(t)}개): 그대로 재면 {more[title][0]:+.2f}, 소비 탓에 준 생산을 빼고 재면 {more[title][1]:+.2f}, 오차 {rmse(miss):.2f} → {rmse(miss + more[title][0] * x):.2f}")

    verdict.within("2008년 4분기: 나눈 몫의 합 − 실제 생산 (%p)", sum(part["2008Q4"].values()) - gap["2008Q4"], -1, 1, "국민계정의 지출 쪽 합은 생산과 같아야 한다 (통계 불일치와 수입 몫의 오차만큼 허용)")
    verdict.true("2008년 4분기에 가장 크게 비는 것은 소비", min(part["2008Q4"], key=part["2008Q4"].get) == "소비", "한국은행 국민계정")
    _, lo, hi = size["금융위기 뺌"]
    verdict.true(f"재고 규칙을 안 넣은 까닭: 금융위기를 빼면 폭이 0을 걸침 ({lo:+.2f}~{hi:+.2f})", lo < 0 < hi, "한국은행 국민계정. 0보다 뚜렷이 크게 나오면 규칙을 다시 생각한다")
    a, b = more["위기 넷"], more["외환위기 뺌"]
    verdict.true(f"소비를 더 줄이는 규칙을 안 넣은 까닭: 외환위기를 빼면 크기가 절반도 안 됨 ({a[0]:.2f} → {b[0]:.2f}, 도구 변수 {a[1]:.2f} → {b[1]:.2f})", b[0] < a[0] / 2 and b[1] < a[1] / 2, "한국은행 국민계정")
    verdict.done()
