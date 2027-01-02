"""큰 불황에 줄어드는 투자 확인(v54 money.SLUMP, v63 설비만 줄게 나눈 money.GEAR): 실제 자료로 재고, 앞 버전과 견주고, 답이 어떻게 달라지는지 본다.
실행: python3 invest_check.py        (코어 4개로 약 40초). 끝에 합격 판정이 있다(verdict.py).

바꾼 까닭 (v63). v54는 불황에 모든 투자를 똑같이 줄였다. 자료로 나눠 재면 준 것은 설비투자이고 건설투자는 생산과 관계가 없었다. 건설 현장의 일자리까지 줄인 것은 틀렸다.

숫자를 고른 방법 (2027-01-02, 이 규칙을 저장소의 엔진에 넣기 전에 정함. 단 저장소 밖에서 엔진을 덧대어 금융위기를 한 번 돌려 봤다: 2008년 4분기 생산 −1.5가 수출만 넣으면 −1.7, 심리까지 넣고
수출을 바로 줄이면 −2.9. 그 결과를 보고 숫자를 바꾸지는 않았다)
  설비 몫          2023년 산업연관표(ECOS 271Y110·271Y112)에서 건설(건설+부동산 서비스)과 지식재산(연구개발·소프트웨어·예술)이 일으킨 산업별 생산을 빼고 남은 것. 돈으로는 설비 30.6, 건설 47.6, 지식재산 21.8%.
  GEAR 5.2         생산이 평소보다 CALM(1%) 넘게 적으면 더 적은 1%마다 설비투자가 몇 % 적었나. 1995~2026년에서 외환위기·코로나를 빼고 5.16 (4.44~6.11). 폭은 위기마다 따로 잰 값의 가장 작은 것부터 1.3~6.1.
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
  위 다섯을 돌려 본 결과: 2와 4의 생산 쪽이 불합격이다. 건설은 외환위기에 15% 줄어서 넷을 합치면 v54가 낫고(9.2 대 6.6, 외환위기를 빼면 4.6 대 6.9), 생산 오차는 2.14 대 2.12로 비겼다. 기준은 안 바꾼다.

  그 뒤에 하나를 더 넣음 (같은 날, 돌리기 전에 정함): 수출이 줄면 첫 달부터 생산이 준다 (Policy.onset).
    까닭: v60까지는 상황으로 줄어든 수출이 다음 달 생산에야 닿았다. 셈의 차례 때문에 생긴 것이고 근거가 없다. 분기 자료(2000~2026년, 105개)로 재면 수출 1%에 GDP가 같은 분기에 0.173% (0.135~0.214),
    다음 분기에 0.012% (−0.017~0.036) 움직인다. 한 달 늦게 닿는다면 다음 분기 몫이 같은 분기의 절반이어야 하는데 거의 0이다.
    6. 금융위기(수출만)의 생산 오차가 v54보다 작고, 첫 분기 생산이 더 준다.
       (덧붙임: 처음 돌렸을 때 7의 24달째 소비가 +0.18로 불합격이었다. 까닭은 셈의 잘못이었다: 평소 실업률을 첫 달이 지난 뒤로 재서, 첫 달에 온 충격으로 는 실업을 평소로 여겼다.
       시작할 때의 실업률로 재게 고쳤다(korea.build). 그래서 Policy.onset은 기준 세계도 아주 조금 바꾼다. 그 폭은 v60의 기준을 쓴다: 24달째 소비 ±0.1%, 실업률 ±0.05%p, 서울 집값 ±0.1%)
    7. 수출 급감의 12달·24달 생산과 소비가 설비 규칙만 넣었을 때와 0.15%p 안에서 같다 (시작만 빨라지고 크기는 그대로여야 한다).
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
from macro_backtest import LONG, WAVES, again, back, by_quarter, off_trend, read, rmse

FILE, CONS = "ecos_invest.csv", "ecos_consume.csv"
SEEDS = range(1, 9)
KINDS = (("규칙없음", "off", 0, "off"), ("v60", "v54", 0, "off"), ("설비만", "2026", money.GEAR, "off"), ("v63", "2026", money.GEAR, "2026"), ("1.3", "2026", 1.3, "2026"), ("6.1", "2026", 6.1, "2026"))   # 이름, Policy.invest, 설비투자가 주는 크기(지금 값, 폭의 아래와 위), Policy.onset
OLD, ONLY, NOW = 1, 2, 3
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


def slow(gap, lag):
    """생산이 CALM보다 더 적은 몫을 엔진처럼 한 달에 lag씩 따라간 값 (분기 평균, %): money.step의 w.slump와 같은 식."""
    out, now = {}, 0.0
    for q in sorted(gap):
        got = []
        for _ in range(3):
            now += lag * (max(0.0, -gap[q] - credit.CALM) - now)
            got.append(now)
        out[q] = float(np.mean(got))
    return out


def one(args):
    """엔진 한 번: (KINDS의 번호, 상황 또는 (달마다의 수출 수준, 걱정), 시드) → 달마다 생산, 투자, 소비, 일자리, 실업률, 나라 살림, 건설업 일자리, 서울 집값.
    걱정을 주면 달마다 모두의 걱정을 그 값으로 둔다."""
    kind, scene, seed = args
    _, rule, money.GEAR, onset = KINDS[kind]
    w = korea.build(homes, seed, Policy(invest=rule, onset=onset), None, None)
    if isinstance(scene, str) and scene != "none":
        industry.scenario(w, scene)
    out = []
    for m in range(24 if isinstance(scene, str) else len(scene[0])):
        if not isinstance(scene, str):
            export, worry = scene
            w.world = export[m] / w.e_slow ** industry.EXPORT         # 실제 수출량에 맞춘다 (환율 덕에 는 몫도 이미 들어 있다)
            if onset != "off":
                w.exports = export[m]                                 # 수출이 준 그 달부터 생산이 준다 (v63)
            if worry:
                w.worry[:] = worry[m]
        korea.step(w)
        build = (w.firm >= 0) & (w.sector[np.maximum(w.firm, 0)] == 2)
        out.append((w.level * 100, w.invest * 100, w.demand * 100, 100 * float((w.works & (w.firm >= 0)).sum() / w.works.sum()), self_emp.u_rate(w), w.treasury * w.scale * 1e-4, 100 * float(build.sum() / w.works.sum()), w.price[0] * 100))
    return out


if __name__ == "__main__":
    gdp = off_trend(level(read(LONG, "10111"), read(CONS, "10111")))
    inv = off_trend({q: 100 * np.log(v) for q, v in read(FILE, "NAEXKP04KRQ189S").items()})
    parts = {name: off_trend(level(read(FILE, k), read(CONS, k))) for name, k in (("설비투자", "10123"), ("건설투자", "10124"))}
    names = [name for name, _, _ in WAVES]
    inside = lambda q, *which: any(a <= q <= b for name, a, b in WAVES if name in which)
    deep = [q for q in sorted(gdp) if gdp[q] < -credit.CALM]
    print(f"1. 생산이 평소보다 {credit.CALM}% 넘게 적을 때, 더 적은 1%마다 적은 투자 (%, 엔진은 설비 {money.GEAR}, 건설 0. v54는 모두 {money.SLUMP})")
    split = (("모두", lambda q: True), ("코로나 뺌", lambda q: not inside(q, "코로나")), ("코로나·외환위기 뺌", lambda q: not inside(q, "코로나", "외환위기")), *((n, lambda q, n=n: inside(q, n)) for n in names))
    for title, keep in split:
        row = []
        for name, y in (("투자", inv), *parts.items()):
            t = [q for q in deep if q in y and keep(q)]
            row.append("{} {:.2f}{} [{}개]".format(name, *fit(y, gdp, t), len(t)))
        print(f"      {title}: " + ", ".join(row))
    print("      늦게 따라가는 것까지 넣고 (생산이 적던 분기와 그 뒤 세 분기, 외환위기·코로나 뺌)")
    for title, y in parts.items():
        t = [q for q in sorted(y) if q in gdp and any(back(q, k) in deep for k in range(4)) and not inside(q, "외환위기", "코로나")]
        a, row = np.array([-y[q] for q in t]), []
        for lag in (1 / 3, 1 / 2, 1):
            b = np.array([slow(gdp, lag)[q] for q in t])
            f = lambda i: float(a[i] @ b[i] / (b[i] @ b[i]))
            lo, hi = np.quantile([f(i) for i in again(len(t), 8, 1000)], (0.05, 0.95))
            row.append(f"한 달에 {lag:.2f}: {f(slice(None)):.2f} ({lo:.2f}~{hi:.2f}), 오차 {rmse(a - f(slice(None)) * b):.2f}")
        print(f"        {title} [{len(t)}개] " + " | ".join(row) + f" | 안 준다고 하면 오차 {rmse(a):.2f}")
    for name in names:                                                # 투자가 생산을 끌어내렸나, 생산이 줄어 투자가 따라 줄었나
        q = min((q for q in deep if q in inv and inside(q, name)), key=lambda q: gdp[q])
        print(f"      {name}에서 생산이 가장 적던 {q}: 생산 {gdp[q]:+.1f}, 투자 {inv[q]:+.1f}, 투자를 뺀 나머지 생산 {(gdp[q] - PART * inv[q]) / (1 - PART):+.1f}")
    rate, slow, eased = read("ecos_base_rate.csv", "0101000"), 0.0, []
    for m in ("200810", "200811", "200812", "200901", "200902", "200903"):
        slow += (rate[m] - rate["200809"] - slow) / 6                 # money.step의 w.inv와 같은 식
        eased.append(-money.INVEST * slow)
    print(f"      금융위기 때 금리를 내려 늘었을 투자(엔진의 INVEST): 2009Q1에 {np.mean(eased[3:]):+.1f}%. 이만큼은 규칙이 말하는 것보다 실제가 덜 줄게 했다")

    print("\n2. 안 본 위기의 투자 맞히기 (평소와의 차이 %, 평균 오차)")
    gear, build = parts["설비투자"], parts["건설투자"]
    x = {q: gdp[q] + credit.CALM for q in deep}
    for name in names:
        t = [q for q in deep if inside(q, name)]
        own, _ = fit(gear, gdp, [q for q in deep if q in gear and not inside(q, name, "외환위기", "코로나")])
        guess = lambda y, k: rmse([y[q] - k * x[q] for q in t])
        low = min(t, key=lambda q: gear[q])
        print(f"      {name} ({len(t)}개) 설비: 안 준다 {guess(gear, 0):.1f}, v54 {money.SLUMP} {guess(gear, money.SLUMP):.1f}, 엔진 {money.GEAR} {guess(gear, money.GEAR):.1f}, 이 위기를 빼고 같은 방법으로 고른 {own:.2f} {guess(gear, own):.1f}"
              f" | 건설: 안 준다(엔진) {guess(build, 0):.1f}, v54 {guess(build, money.SLUMP):.1f} | 설비가 가장 적던 {low}: 실제 {gear[low]:+.1f}, 엔진 {money.GEAR * x[low]:+.1f}")
        verdict.true(f"{name}의 설비투자: 규칙이 '안 준다'보다 덜 틀림", guess(gear, money.GEAR) < guess(gear, 0), "한국은행 국민계정",
                     known="코로나 때는 생산이 준 까닭이 거리두기라서 설비투자가 거의 안 줄었다" if name == "코로나" else None)
    t = [q for q in deep if inside(q, *names)]
    a, b = (rmse([build[q] - k * x[q] for q in t]) for k in (0, money.SLUMP))
    verdict.true(f"위기 넷의 건설투자: '안 준다' {a:.1f} < v54 {b:.1f}", a < b, "한국은행 국민계정", known="외환위기에는 건설도 15% 줄었다. 외환위기를 빼면 '안 준다'가 낫다 (4.6 대 6.9)")
    move, sold = read(CONS, "10125"), {**read(LONG, "10111"), **read(CONS, "10111")}
    t = [q for q in sorted(move) if q in sold and back(q, 1) in move and back(q, 2) in move]
    a, b = np.array([sold[q] for q in t]), np.array([[1.0, *(move[back(q, k)] for k in range(3))] for q in t])
    f = lambda i: np.linalg.lstsq(b[i], a[i], rcond=None)[0]
    lo, hi = np.quantile([f(i) for i in again(len(t), 8, 1000)], (0.05, 0.95), 0)
    now = f(slice(None))
    print(f"      수출 1%에 GDP가 움직인 폭 ({t[0]}~{t[-1]}, {len(t)}개): " + ", ".join(f"{n} {now[j]:+.3f}% ({lo[j]:+.3f}~{hi[j]:+.3f})" for j, n in ((1, "같은 분기"), (2, "한 분기 뒤"), (3, "두 분기 뒤"))) + ". 한 달 늦게 닿는다면 한 분기 뒤가 같은 분기의 절반쯤이어야 한다")
    verdict.true("수출은 같은 분기의 생산에 닿는다: 한 분기 뒤 몫의 위 끝이 같은 분기의 절반보다 작음", hi[2] < now[1] / 2, "한국은행 국민계정. Policy.onset의 근거")
    for title, y, k in (("설비", gear, money.GEAR), ("건설", build, 0)):
        calm = [q for q in y if q in gdp and q not in deep]
        print(f"      참고: 생산이 {credit.CALM}% 안쪽이거나 많던 {len(calm)}개 분기에 {title}투자는 평균 {np.mean([y[q] for q in calm]):+.1f}%, 흔들림(표준편차) {np.std([y[q] for q in calm]):.1f}%. 규칙은 이때 0이다")

    export, mind = off_trend(level(read(CONS, "10125"))), by_quarter(read("ecos_macro.csv", "FME"))
    path = tuple(1 + export[q] / 100 for q in GFC for _ in range(3))
    fear = tuple(min(1, max(0, 100 - mind[q]) / 100) for q in GFC for _ in range(3))     # 심리지수 1포인트 = 걱정 0.01 (macro_backtest.py)
    scenes = ("none", "export", "chip", (path, None), (path, fear))
    need = [(k, s, seed) for k in range(len(KINDS)) for s in scenes for seed in SEEDS]
    with Pool(4) as pool:
        got = [np.array(r) for r in pool.map(one, need, chunksize=1)]
    n = len(SEEDS)
    run = lambda k, s: np.mean(got[(k * len(scenes) + s) * n:(k * len(scenes) + s + 1) * n], 0)
    real = np.array([[gdp[q], inv[q]] for q in GFC])
    miss = {}
    for s, title in ((3, "실제 상품 수출이 준 만큼만 넣었을 때"), (4, "심리도 넣었을 때")):
        print(f"\n3. 금융위기를 엔진에서: {title} (평소와의 차이 %, 분기 평균)")
        print("      때        수출   실제 생산·투자" + "".join(f"   {k[0]:>6}: 생산·투자" for k in KINDS))
        d = [(run(k, s) - run(k, 0)[:15])[:, :2].reshape(5, 3, 2).mean(1) for k in range(len(KINDS))]
        for i, q in enumerate(GFC):
            print(f"      {q}  {export[q]:+6.1f}  {gdp[q]:+6.1f} {inv[q]:+6.1f}   " + "   ".join(f"{e[i, 0]:+9.1f} {e[i, 1]:+6.1f}" for e in d))
        miss[s] = np.array([[rmse(real[:, j] - e[:, j]) for j in (0, 1)] for e in d])
        for j, name in ((0, "생산"), (1, "투자")):
            print(f"      {name} 평균 오차: " + ", ".join(f"{k[0]} {m[j]:.2f}" for k, m in zip(KINDS, miss[s])))
        if s == 3:
            first, before = d[NOW][0, 0], d[OLD][0, 0]
    for j, name in ((1, "투자"), (0, "생산")):
        for k in (ONLY, NOW):
            a, b = miss[3][k, j], miss[3][OLD, j]
            verdict.true(f"금융위기(수출만)의 {name} 오차, {KINDS[k][0]} {a:.2f} {'≤' if k == ONLY and not j else '<'} v60 {b:.2f}", a <= b if k == ONLY and not j else a < b, "한국은행·OECD",
                         known="건설이 안 줄어 첫해 뒤쪽의 투자가 덜 준다. 거의 비겼다" if k == ONLY and not j else None)
    verdict.true(f"금융위기 첫 분기 생산이 더 준다: {first:.1f} < v60 {before:.1f}", first < before, "한국은행 분기 자료: 수출은 같은 분기의 GDP에 닿는다")
    verdict.true(f"금융위기 첫 분기에 생산이 실제({gdp['2008Q4']:.1f}%)의 절반은 줄어듦: {first:.1f}%", first <= gdp["2008Q4"] / 2, "한국은행",
                 known="첫 분기에 소비가 한꺼번에 6.5% 준 것과 쌓인 재고를 던 것이 모형에 없다 (first_check.py)")

    print("\n4. 답: 상황이 없을 때와의 차이 (시드 1~8 평균)")
    print("                         12달: 생산   투자   소비  일자리  실업률 건설일자리 | 24달: 생산   투자   소비  일자리  실업률  2년 살림(조) 건설일자리")
    for s, name in ((1, "수출 급감"), (2, "반도체 불황")):
        for k, (title, *_) in enumerate(KINDS):
            e = run(k, s) - run(k, 0)
            e[:, 6] *= 100 / run(k, 0)[:, 6]
            print(f"      {name} {title:<14}" + "".join(f"{v:7.2f}" for v in e[11, [0, 1, 2, 3, 4, 6]]) + "  |" + "".join(f"{v:7.2f}" for v in e[23, :7]))
    verdict.true("상황이 없으면 투자 규칙이 있어도 없어도 끝자리까지 같음", (run(OLD, 0) == run(0, 0)).all() and (run(ONLY, 0) == run(0, 0)).all(), "평소에는 0인 규칙")
    for name, j, w in (("소비 (%)", 2, 0.1), ("실업률 (%p)", 4, 0.05), ("서울 집값 (%)", 7, 0.1)):
        verdict.within(f"기준 세계 24달째 {name}이 v60에서 달라진 폭", run(NOW, 0)[23, j] - run(OLD, 0)[23, j], -w, w, "평소에는 거의 안 움직여야 한다 (v60과 같은 기준)")
    a, b = run(NOW, 1) - run(NOW, 0), run(ONLY, 1) - run(ONLY, 0)
    for m in (12, 24):
        for j, name in ((0, "생산"), (2, "소비")):
            verdict.within(f"수출 급감 {m}번째 달 {name}: 첫 달부터 닿게 해서 달라진 폭 (%p)", a[m - 1, j] - b[m - 1, j], -0.15, 0.15, "시작만 빨라지고 크기는 그대로여야 한다 (v63이 정함)")
    print("\n5. 연구 (산출·매출이 1% 줄 때 투자)")
    for row in STUDIES:
        print("      {}: {}. {}. {}".format(*row))
    waves = [fit(gear, gdp, [q for q in deep if inside(q, n)])[0] for n in names]
    verdict.within("money.GEAR", money.GEAR, min(waves), max(waves), "위기 넷에서 따로 잰 값의 폭")
    verdict.done()
