"""큰 불황에 줄어드는 투자 확인(v54 money.SLUMP, v63 설비만 줄게 나눈 money.GEAR): 실제 자료로 재고, 앞 버전과 견주고, 답이 어떻게 달라지는지 본다.
실행: python3 invest_check.py        (코어 4개로 약 40초). 끝에 합격 판정이 있다(verdict.py).

바꾼 까닭 (v63). v54는 불황에 모든 투자를 똑같이 줄였다. 자료로 나눠 재면 준 것은 설비투자이고 건설투자는 생산과 관계가 없었다. 건설 현장의 일자리까지 줄인 것은 틀렸다.

숫자를 고른 방법 (2027-01-02, 이 규칙을 저장소의 엔진에 넣기 전에 정함. 단 저장소 밖에서 엔진을 덧대어 금융위기를 한 번 돌려 봤다: 2008년 4분기 생산 −1.5가 수출만 넣으면 −1.7, 심리까지 넣고
수출을 바로 줄이면 −2.9. 그 결과를 보고 숫자를 바꾸지는 않았다)
  설비 몫          2023년 산업연관표(ECOS 271Y110·271Y112)에서 건설(건설+부동산 서비스)과 지식재산(연구개발·소프트웨어·예술)이 일으킨 산업별 생산을 빼고 남은 것. 돈으로는 설비 30.6, 건설 47.6, 지식재산 21.8%.
  GEAR 5.2         생산이 평소보다 CALM(1%) 넘게 적으면 더 적은 1%마다 설비투자가 몇 % 적었나. 1993~2026년에서 외환위기·코로나를 빼고 5.16 (4.44~6.11). 폭은 위기마다 따로 잰 값의 가장 작은 것부터 1.3~6.1.
  GEAR_LAG 1/2     한 달에 따라가는 몫. 1/3이면 오차 7.12, 1/2이면 6.98, 바로면 7.08로 자료가 거의 못 가린다.
  건설·지식재산 0   건설은 −0.3 (−1.3~1.6)이라 0과 다르지 않다. 지식재산은 2008년 4분기에 오히려 3.2% 늘었다.

합격 기준 (같은 날, 저장소의 엔진을 돌리기 전에 정함)
  자료
    1. 위기 넷에서 설비투자를 '안 준다'보다 덜 틀린다 (위기마다 따로).
    2. 위기 넷에서 건설투자는 '안 준다'가 v54(1.5)보다 덜 틀린다 (모두 합쳐).
  엔진
    3. 상황이 없으면 규칙이 있어도 없어도 끝자리까지 같다.
    4. 금융위기 다시 돌리기(실제 수출만 넣음): 투자 오차가 v54보다 작고, 생산 오차는 v54보다 크지 않다.
    5. 금융위기 첫 분기(2008년 4분기) 생산이 실제(−5.3)의 절반은 준다. 시험 삼아 돌린 것을 보면 못 넘을 것이다. 못 넘으면 아는 약점으로 적는다.
  그 밖: 집값·전세·경기 백테스트와 다른 확인 프로그램에서 새 불합격이 없다.

차례
1. 재기: 실제 GDP와 투자(총고정자본형성)가 지난 5년을 곧게 이은 선보다 몇 % 적었나(macro_backtest.off_trend). 엔진의 w.level, w.invest와 같은 뜻이다.
   GDP가 credit.CALM(1%) 넘게 적던 분기만 모아, 더 적은 1%마다 투자가 몇 % 적었는지 원점을 지나는 직선으로 잰다. credit.LEND(v50)와 같은 방법이다.
2. 안 본 위기: 위기 하나를 빼고 고른 값으로 그 위기의 투자를 맞혀 본다. 고르는 방법은 엔진과 같이 외환위기와 코로나를 빼고 재는 것이다. '규칙 없음'은 투자가 안 준다고 한 예측이다.
3. 금융위기를 엔진에서 다시 돌리기: 실제 상품 수출이 준 만큼만 넣고(다른 까닭은 안 넣음) 생산과 투자를 실제와 견준다. 심리까지 넣고 수출을 한 달 늦지 않게 바로 줄인 것도 본다.
4. 답: 수출 급감과 반도체 불황을 규칙 없음·v54·폭의 아래·지금 값·위로 돌린다.

자료: GDP·설비·건설 전기비와 상품 수출은 한국은행 ECOS 200Y102, 투자는 OECD(세인트루이스 연준 FRED NAEXKP04KRQ189S, 1990년~2023년 3분기). data/api/ecos_long.csv, ecos_consume.csv, ecos_invest.csv
"""
from multiprocessing import Pool
import numpy as np
import credit, industry, korea, money, self_emp, verdict
from base import Policy, load
from macro_backtest import LONG, WAVES, again, back, off_trend, read, rmse

FILE, CONS = "ecos_invest.csv", "ecos_consume.csv"
WIDTH, SEEDS = (0.8, money.SLUMP, 2.9), range(1, 9)                 # 폭의 아래, 지금 값, 위
PART = 0.32                                                         # 투자 / GDP: 2023년 투자 757.5조(industry.DEMAND) / 명목 GDP 약 2,400조 (어림)
GFC = ("2008Q4", "2009Q1", "2009Q2", "2009Q3", "2009Q4")
# 연구: 이름, 무엇을 봤나, 산출·매출 1%에 투자 몇 %, 어디서. 투자의 뜻이 서로 달라(설비만, 기업만) 합치지 않고 방향과 크기만 견준다. 자동 요약으로 읽은 숫자다
STUDIES = (("국제통화기금 2015 (세계경제전망 4장)", "선진국 기업투자, 재정 긴축으로 준 산출", "2.4 (표준오차 0.7)", "같은 장의 발표 자료 표. 기업투자는 우리나라 투자의 60%쯤(corp.py)이라 나머지가 안 움직이면 전체 투자로는 1.5"),
           ("장영재 2011", "한국 설비투자, 1980~2009년 분기", "오래가면 0.9~1.2, 그 분기 1.1~3.7", "표 4.4, 4.5"),
           ("이항용 2020", "한국 26개 산업 설비투자 증가율, 2006~2017년", "0.7~0.8", "표 5. 산업마다 따로 움직인 몫이라 나라 전체보다 작을 수 있다"),
           ("Kim H. 2006 (한국은행)", "한국 471개 회사, 1999~2004년", "매출 증가율 1%p에 투자율 0.06~0.08%p", "표 4 고정효과. 1988~1998년은 0.16~0.22"),
           ("정대희 2015 (KDI)", "한국 7,796개 회사, 2007→2008년", "투자율 −1.30%p, 위기 전 평균의 −14%", "표의 6열. 자본생산성과 현금흐름을 뺀 뒤. 지은이는 바깥에서 돈 빌리기가 어려워진 탓으로 봄"))
homes = load()


def level(*parts):
    """전기비(%)를 이어 로그 수준(%)으로."""
    d, out, t = {k: v for p in parts for k, v in p.items()}, {}, 0.0
    for q in sorted(d):
        t += 100 * np.log(1 + d[q] / 100)
        out[q] = t
    return out


def fit(y, x, t):
    """생산이 CALM보다 더 적은 1%마다 투자가 몇 % 적나, 우연 폭 90%."""
    a, b = np.array([y[q] for q in t]), np.array([x[q] + credit.CALM for q in t])
    f = lambda i: float(a[i] @ b[i] / (b[i] @ b[i]))
    return f(slice(None)), "" if len(t) < 20 else " ({:.2f}~{:.2f})".format(*np.quantile([f(i) for i in again(len(t), 8)], (0.05, 0.95)))


def one(args):
    """엔진 한 번: (투자가 주는 크기 또는 None, 상황 또는 달마다의 수출 수준, 시드) → 달마다 생산, 투자, 소비, 일자리, 실업률, 나라 살림."""
    size, scene, seed = args
    money.SLUMP = size or 0.0
    w = korea.build(homes, seed, Policy(invest="2026" if size else "off"), None, None)
    if isinstance(scene, str) and scene != "none":
        industry.scenario(w, scene)
    out = []
    for m in range(24 if isinstance(scene, str) else len(scene)):
        if not isinstance(scene, str):
            w.world = scene[m] / w.e_slow ** industry.EXPORT          # 실제 수출량에 맞춘다 (환율 덕에 는 몫도 이미 들어 있다)
        korea.step(w)
        out.append((w.level * 100, w.invest * 100, w.demand * 100, 100 * float((w.works & (w.firm >= 0)).sum() / w.works.sum()), self_emp.u_rate(w), w.treasury * w.scale * 1e-4))
    return out


if __name__ == "__main__":
    gdp = off_trend(level(read(LONG, "10111"), read(CONS, "10111")))
    inv = off_trend({q: 100 * np.log(v) for q, v in read(FILE, "NAEXKP04KRQ189S").items()})
    parts = {name: off_trend(level(read(FILE, k), read(CONS, k))) for name, k in (("설비투자", "10123"), ("건설투자", "10124"))}
    names = [name for name, _, _ in WAVES]
    inside = lambda q, *which: any(a <= q <= b for name, a, b in WAVES if name in which)
    deep = [q for q in sorted(gdp) if gdp[q] < -credit.CALM]
    print(f"1. 생산이 평소보다 {credit.CALM}% 넘게 적을 때, 더 적은 1%마다 적은 투자 (%, 엔진 {money.SLUMP}, 폭 {WIDTH[0]}~{WIDTH[2]})")
    split = (("모두", lambda q: True), ("코로나 뺌", lambda q: not inside(q, "코로나")), ("코로나·외환위기 뺌", lambda q: not inside(q, "코로나", "외환위기")), *((n, lambda q, n=n: inside(q, n)) for n in names))
    for title, keep in split:
        row = []
        for name, y in (("투자", inv), *parts.items()):
            t = [q for q in deep if q in y and keep(q)]
            row.append("{} {:.2f}{} [{}개]".format(name, *fit(y, gdp, t), len(t)))
        print(f"      {title}: " + ", ".join(row))
    for name in names:                                                # 투자가 생산을 끌어내렸나, 생산이 줄어 투자가 따라 줄었나
        q = min((q for q in deep if q in inv and inside(q, name)), key=lambda q: gdp[q])
        print(f"      {name}에서 생산이 가장 적던 {q}: 생산 {gdp[q]:+.1f}, 투자 {inv[q]:+.1f}, 투자를 뺀 나머지 생산 {(gdp[q] - PART * inv[q]) / (1 - PART):+.1f}")
    rate, slow, eased = read("ecos_base_rate.csv", "0101000"), 0.0, []
    for m in ("200810", "200811", "200812", "200901", "200902", "200903"):
        slow += (rate[m] - rate["200809"] - slow) / 6                 # money.step의 w.inv와 같은 식
        eased.append(-money.INVEST * slow)
    print(f"      금융위기 때 금리를 내려 늘었을 투자(엔진의 INVEST): 2009Q1에 {np.mean(eased[3:]):+.1f}%. 이만큼은 규칙이 말하는 것보다 실제가 덜 줄게 했다")

    print("\n2. 안 본 위기의 투자 맞히기 (평소와의 차이 %, 평균 오차)")
    for name in names:
        t = [q for q in deep if q in inv and inside(q, name)]
        own, all_ = (fit(inv, gdp, [q for q in deep if q in inv and not inside(q, name, *skip)])[0] for skip in (("외환위기", "코로나"), ()))
        guess = lambda k: rmse([inv[q] - k * (gdp[q] + credit.CALM) for q in t])
        low = min(t, key=lambda q: inv[q])
        verdict.true(f"{name}의 투자: 규칙이 규칙 없음보다 덜 틀림", guess(money.SLUMP) < guess(0), "한국은행 국민계정")
        print(f"      {name} ({len(t)}개): 규칙 없음 {guess(0):.1f}, 엔진 {money.SLUMP}이면 {guess(money.SLUMP):.1f}, 이 위기를 빼고 같은 방법으로 고른 {own:.2f}이면 {guess(own):.1f} (외환위기·코로나도 넣고 고른 {all_:.2f}이면 {guess(all_):.1f})."
              f" 가장 적던 {low}: 실제 {inv[low]:+.1f}, 엔진 {money.SLUMP * (gdp[low] + credit.CALM):+.1f}")
    calm = [q for q in inv if q in gdp and q not in deep]
    print(f"      참고: 생산이 {credit.CALM}% 안쪽이거나 많던 {len(calm)}개 분기에 투자는 평균 {np.mean([inv[q] for q in calm]):+.1f}%, 흔들림(표준편차) {np.std([inv[q] for q in calm]):.1f}%. 규칙은 이때 0이다")

    export = off_trend(level(read(CONS, "10125")))
    path = tuple(1 + export[q] / 100 for q in GFC for _ in range(3))
    need = [(k, s, x) for k in (None, *WIDTH) for s in ("none", "export", "chip", path) for x in SEEDS]
    with Pool(4) as pool:
        got = [np.array(r) for r in pool.map(one, need, chunksize=1)]
    n = len(SEEDS)
    run = lambda k, s: np.mean(got[(k * 4 + s) * n:(k * 4 + s + 1) * n], 0)
    print("\n3. 금융위기를 엔진에서: 실제 상품 수출이 준 만큼만 넣었을 때 (평소와의 차이 %, 분기 평균)")
    print("      때        수출   실제 생산·투자    규칙 없음 생산·투자" + "".join(f"    {k}: 생산·투자" for k in WIDTH))
    d = [(run(k, 3) - run(k, 0)[:15])[:, :2].reshape(5, 3, 2).mean(1) for k in range(4)]
    for i, q in enumerate(GFC):
        print(f"      {q}  {export[q]:+6.1f}  {gdp[q]:+6.1f} {inv[q]:+6.1f}   " + "   ".join(f"{e[i, 0]:+8.1f} {e[i, 1]:+6.1f}" for e in d))
    for j, name in ((0, "생산"), (1, "투자")):
        real = np.array([(gdp, inv)[j][q] for q in GFC])
        print(f"      {name} 평균 오차: " + ", ".join(f"{t} {rmse(real - e[:, j]):.1f}" for t, e in zip(("규칙 없음", *WIDTH), d)))

    print("\n4. 답: 상황이 없을 때와의 차이 (시드 1~8 평균)")
    print("                         12달: 생산   투자   소비  일자리  실업률 | 24달: 생산   투자   소비  일자리  실업률  2년 살림(조)")
    for s, name in ((1, "수출 급감"), (2, "반도체 불황")):
        for k, title in enumerate(("규칙 없음 (v53)", *WIDTH)):
            e = run(k, s) - run(k, 0)
            print(f"      {name} {title!s:<14}" + "".join(f"{v:7.2f}" for v in e[11, :5]) + "  |" + "".join(f"{v:7.2f}" for v in e[23]))
    verdict.true("상황이 없으면 규칙이 있어도 없어도 같음", all((run(k, 0) == run(0, 0)).all() for k in range(1, 4)), "평소에는 0인 규칙")
    print("      기준 세계가 규칙 없음과 끝자리까지 같은가:", all((run(k, 0) == run(0, 0)).all() for k in range(1, 4)))
    print("\n5. 연구 (산출·매출이 1% 줄 때 투자)")
    for row in STUDIES:
        print("      {}: {}. {}. {}".format(*row))
    waves = [fit(inv, gdp, [q for q in deep if q in inv and inside(q, n)])[0] for n in names]
    verdict.within("money.SLUMP", money.SLUMP, min(waves), max(waves), "위기 넷에서 따로 잰 값의 폭")
    verdict.done()
