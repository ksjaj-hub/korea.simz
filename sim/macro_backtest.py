"""경기 백테스트 (v48): 논문·통계로 바꾼 숫자 중 심리·소비·실업·임금·물가에 닿는 다섯을 실제 통계로 시험한다.
집값 백테스트(backtest.py)와 전세 백테스트는 1년 집값과 전세만 보는데, v48이 바꾼 숫자는 거기에 거의 안 닿는다. 그래서 관계를 하나씩 따로 본다.
방법: 실제로 일어난 일(심리지수, 생산)을 넣고, 엔진의 옛 숫자(v45)와 새 숫자(v48)가 말하는 만큼 결과가 평소에서 벗어난다고 예측한다.
      평소 = 그때까지 지난 5년 평균(심리지수는 100, 실업률은 1년 전 값). '규칙 없음'은 언제나 평소대로라고 한 예측이다. 점수 = 평균 제곱 오차의 제곱근.
      심리지수가 100보다 1포인트 낮으면 엔진의 걱정 0.01로 본다. 생산이 움직이는 크기는 엔진을 돌려서 잰다(수출 급감 상황).
      공부 ~2015년, 시험 2016~2026년 3분기 (집값 백테스트와 같은 나눔). '안 본 해'는 숫자를 고를 때 안 본 앞 시기다(1990년~, 외환위기 포함).
      관계마다 그것 하나만 움직이므로 소비·물가의 다른 까닭(기름값, 소득)은 오차에 남는다.
      그래서 소비는 한 번 더 본다(v49): 실제 심리·실업·소득을 다 넣고, 소비에 닿는 규칙을 모두 더해 1년 소비 변화를 v45·v48·v49·v50으로 견준다.
      v63부터 소득은 엔진의 가계와 같은 것만 넣는다: 생산이 평소보다 적은 만큼 덜 번 근로소득. v60까지 넣던 국민총소득(GNI)에는 회사가 번 반도체 이익이 들어 있어서,
      2017·2024~26년처럼 이익만 늘고 소비는 그대로인 때에 모형이 하지 않은 예측(소비 +3.6~5.1%)을 모형 탓으로 셌다. 엔진의 규칙은 그대로고 시험이 바뀌었다.
      합격 기준 (2027-01-02에 정함. 답은 저장소 밖에서 미리 봤으므로 시험이 아니라 바로잡기다): 2016년~(코로나 뺌), 위기 넷을 뺀 때, 모든 때에서 규칙 없음보다 덜 틀린다. 외환위기가 나빠지면 그대로 적는다.
      v50이 더한 길(불황에 은행이 대출을 조임, credit.py)은 실제 대출이 아니라 실제 생산만 넣고 규칙이 말하는 만큼 예측한다. 규칙의 크기는 가계 빚 통계로 따로 잰다.
자료: 한국은행 ECOS (data/api/ecos_macro.csv, ecos_consume.csv, ecos_cpi.csv, ecos_long.csv, ecos_kb_sale.csv), 가계 빚은 국제결제은행(ecos_credit.csv). 실행: python3 macro_backtest.py (코어 4개로 약 20초)"""
import csv, os
from multiprocessing import Pool
import numpy as np
import credit, industry, korea, money, self_emp, verdict
from base import Policy, load, pick, Rule, RULE_V45
from stocks import EPS, EPS_V45

API = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "api")
MODES, SEEDS, YEARS5 = ("off", "2026"), range(1, 7), 20         # 옛 숫자, 새 숫자. 5년 = 20분기
VERSIONS = (("v45", "off", 0), ("v48", "v48", 0), ("v49", "2026", 0), ("v50", "2026", 1))    # 소비에 닿는 규칙을 모두 넣은 시험에서 견줄 숫자, 대출 조임(credit.py)을 켰나
LONG, LOAN = "ecos_long.csv", "ecos_credit.csv"                 # 숫자를 고를 때 안 본 더 앞의 자료, 가계 빚과 대출 금리
TEST = "2016"                                                   # 이 해부터 시험
homes = load()


def read(name, item):
    with open(os.path.join(API, name), encoding="utf-8-sig") as f:
        return {r["TIME"]: float(r["DATA_VALUE"]) for r in csv.DictReader(f) if r["ITEM_CODE1"] == item and r["DATA_VALUE"]}


# ── 엔진이 말하는 크기: 수출 급감과 경기 걱정 상황을 기준 세계와 견준다 ──
def one(args):
    mode, scene, seed = args
    w = korea.build(homes, seed, Policy(numbers=mode), None, None)
    if scene == "worry":
        w.worry[korea.crowd(w.n, 300, seed)] = 0.9
    elif scene == "export":
        industry.scenario(w, scene)
    out = []
    for _ in range(13):
        korea.step(w)
        out.append((w.level * 100, self_emp.u_rate(w), w.wn * 100, w.p_gap * 100, w.worry.mean()))
    return out


def engine():
    """모드마다: 1년 동안 생산이 평균 1% 적을 때 1년 뒤 실업률(%p)·임금(%)·물가(%), 걱정이 h달 뒤 남은 몫."""
    need = [(m, s, k) for m in MODES for s in ("none", "export", "worry") for k in SEEDS]
    with Pool(4) as pool:
        got = np.array(pool.map(one, need, chunksize=1)).reshape(len(MODES), 3, len(SEEDS), 13, 5).mean(2)
    out = []
    for none, export, worry in got:
        d, fear = export - none, (worry - none)[:, 4]
        out.append(dict(jobs=d[11, 1] / d[11, 0], wage=d[11, 2] / d[:12, 0].mean(), price=d[11, 3] / d[:12, 0].mean(), stay={h: fear[h] / fear[0] for h in (3, 6, 12)}))
    return out


# ── 실제 자료 ──
def back(q, n):
    """n분기 전. back("2020Q1", 4) = "2019Q1"."""
    i = int(q[:4]) * 4 + int(q[5]) - 1 - n
    return f"{i // 4}Q{i % 4 + 1}"


def by_quarter(month):
    out = {}
    for t in month:
        out.setdefault(f"{t[:4]}Q{(int(t[4:]) + 2) // 3}", []).append(month[t])
    return {q: float(np.mean(v)) for q, v in out.items() if len(v) == 3}


def year(level):
    """1년 동안 몇 % 변했나."""
    return {q: 100 * np.log(level[q] / level[back(q, 4)]) for q in level if back(q, 4) in level}


def off_usual(x, least=8):
    """지난 5년 평균에서 벗어난 폭. 앞 자료가 2년(least)도 없으면 뺀다."""
    out = {}
    for q in x:
        past = [x[back(q, k)] for k in range(1, YEARS5 + 1) if back(q, k) in x]
        if len(past) >= least:
            out[q] = x[q] - float(np.mean(past))
    return out


def off_trend(level):
    """생산 격차 (%): 지난 5년을 곧은 선으로 이어 한 분기 늘린 값과의 차이. 그때 알 수 있던 자료만 쓴다."""
    out = {}
    for q in level:
        past = [level.get(back(q, k)) for k in range(YEARS5, 0, -1)]
        if None not in past:
            b, a = np.polyfit(range(YEARS5), past, 1)
            out[q] = level[q] - (a + b * YEARS5)
    return out


def last_year(x):
    return {q: float(np.mean([x[back(q, k)] for k in range(4)])) for q in x if all(back(q, k) in x for k in range(4))}


# ── 채점 ──
def rmse(e):
    return float(np.sqrt(np.mean(np.square(e))))


def again(m, block, n=2000):
    """2년씩(block) 묶어 다시 뽑은 순서 n벌. 우연 폭 90%를 재는 데 쓴다."""
    r = np.random.default_rng(0)
    return [(np.concatenate([np.arange(s, s + block) for s in r.integers(0, m, m // block + 1)]) % m)[:m] for _ in range(n)]


def spread(old, new, block):
    """새 숫자와 옛 숫자의 점수 차이가 우연으로 움직이는 폭."""
    return np.quantile([rmse(new[i]) - rmse(old[i]) for i in again(len(old), block)], (0.05, 0.95))


def slope(y, *x):
    """y를 x들로 함께 설명할 때 첫 x의 크기와 우연 폭."""
    t = sorted(k for k in y if all(k in v for v in x))
    a, b = np.array([y[k] for k in t]), np.array([[1.0, *(v[k] for v in x)] for k in t])
    fit = [np.linalg.lstsq(b[i], a[i], rcond=None)[0][1] for i in [np.arange(len(t)), *again(len(t), 8)]]
    return len(t), fit[0], *np.quantile(fit[1:], (0.05, 0.95))


EVENTS = (("외환위기", "1997Q4", "1998Q1"), ("2000년 말", "2000Q3", "2000Q4"), ("카드 사태", "2002Q4", "2003Q1", "2003Q2"), ("금융위기", "2008Q4", "2009Q1"),
          ("코로나", "2020Q1", "2020Q2"), ("금리 인상", "2022Q2", "2022Q3", "2022Q4"), ("비상계엄", "2024Q4", "2025Q1"))   # 심리지수가 크게 떨어진 때
COVID, SURGE = ("시험, 코로나 뺌", TEST, "9", "2020Q1", "2022Q2"), ("시험, 물가 급등 뺌", TEST, "9", "2021Q3", "2023Q4")   # 기름·곡물 값이 뛴 때. 결과를 보고 나서 나눠 봤다


def parts(seen, *more):
    """나눔 (이름, 첫 때, 이때 앞까지, 뺄 때). seen = 숫자를 고를 때 보기 시작한 때. 그 앞은 고를 때 안 본 해다."""
    return ("안 본 해", "0", seen), ("안 본 해, 외환위기 뺌", "0", seen, "1997Q4", "1999Q4"), ("공부", seen, TEST), ("시험", TEST, "9"), *more, ("모두", "0", "9")


def show(name, y, x, old, new, split, block=8):
    """y = 결과가 평소에서 벗어난 폭, x = 실제로 일어난 일. 예측은 크기(old, new) × x.
    돌려주는 것: 나눔마다 (규칙을 안 쓴 예측의 오차, 새 숫자의 오차)."""
    err = {}
    for title, first, last, *hole in split:
        t = [k for k in sorted(y) if k in x and first <= k < last and not (hole and hole[0] <= k <= hole[1])]
        a, b = np.array([y[k] for k in t]), np.array([x[k] for k in t])
        lo, hi = spread(a - old * b, a - new * b, block)
        err[title] = rmse(a), rmse(a - new * b)
        print(f"  {name if title == split[0][0] else '':<24}{title:<16}{len(t):4d}   {rmse(a):6.2f}  {rmse(a - old * b):6.2f}  {rmse(a - new * b):6.2f}   {rmse(a - new * b) - rmse(a - old * b):+.2f} ({lo:+.2f}~{hi:+.2f})"
              f"   {old:+.2f} → {new:+.2f}, 이 기간 자료 {float(a @ b / (b @ b)):+.2f}")
    return err


def beats(name, err, seen, known=None):
    """규칙을 안 쓴 예측(늘 평소와 같다)보다 덜 틀리나."""
    none, new = err
    verdict.true(f"{name} ({seen}): 오차 {new:.2f} < 규칙 없음 {none:.2f}", new < none, "한국은행 ECOS", known=known)


def swing(index):
    """심리지수가 움직인 폭. 100보다 좋은 기분은 절반만 센다 (korea.household)."""
    mood = {q: min(v - 100, 0) + max(v - 100, 0) / 2 for q, v in index.items()}
    return {q: mood[q] - mood[back(q, 1)] for q in mood if back(q, 1) in mood}


# ── 소비에 닿는 규칙을 모두 넣은 시험 (v49) ──
WAVES = (("외환위기", "1997Q4", "1999Q4"), ("카드 사태", "2002Q4", "2003Q4"), ("금융위기", "2008Q3", "2009Q4"), ("코로나", "2020Q1", "2022Q2"))   # 큰 위기 넷


def rules(mode, tight):
    """엔진의 규칙이 말하는 소비 변화 (%): 심리 1포인트, 알아챈 실업률 1%p(예비적 저축), 실업률 1%p(일자리를 잃은 집), 생산이 평소보다 1% 적을 때 일감이 줄어 덜 번 돈, 덜 나가는 새 대출이 소비의 1%일 때."""
    w = korea.build(homes, 1, Policy(numbers=mode), None, None)
    use = w.usual + w.fee_usual
    seen = pick(w, self_emp.SEEN_U, 1.0)                         # 실업률 1%p = 잃은 일자리 1/seen %p
    return (w.rule.cut, -pick(w, korea.PREC, korea.PREC_V48, 49), -(1 - pick(w, korea.LOST, korea.LOST_V45)) / seen * float(use[w.works].sum() / use.sum()),
            pick(w, korea.MPC_Y, korea.MPC_Y_V45) * 0.3 * float((w.pay / 12)[(w.firm >= 0) & ~w.big[np.maximum(w.firm, 0)]].sum() / use.sum()), -credit.SPEND * tight)   # 0.3과 작은 회사: company.step의 w.earn


def noticed(jobless):
    """집들이 알아챈 실업률 (평소와의 차이): korea.household의 w.fear와 같은 식에 실제 분기 실업률을 석 달씩 넣는다."""
    out, fear, usual = {}, 0.0, jobless[min(jobless)]
    for q in sorted(jobless):
        got = []
        for _ in range(3):
            fear += korea.PREC_LAG * (jobless[q] - usual - fear)
            usual += 0.03 * (jobless[q] - usual)
            got.append(fear)
        out[q] = float(np.mean(got))
    return out


def tight(gap):
    """생산 격차(%)만 보고 엔진의 은행이 덜 내주는 새 가계 대출 (소비의 %): credit.cut의 w.tight와 같은 식에 실제 분기 생산을 석 달씩 넣는다."""
    out, now = {}, 0.0
    for q in sorted(gap):
        got = []
        for _ in range(3):
            now += credit.LAG * (credit.LEND * max(0.0, -gap[q] - credit.CALM) - now)
            got.append(now)
        out[q] = float(np.mean(got))
    return out


def change(x):
    return {q: x[q] - x[back(q, 1)] for q in x if back(q, 1) in x}


def new_loans():
    """가계에 새로 나간 대출 (그 분기에 는 가계 빚 / 지난해 분기 평균 소비, %). 통계 이음매가 한 분기에 몰린 두 때는 뺀다."""
    debt, spent = read(LOAN, "KR.H.A"), read(LOAN, "1010110")
    return {q: 100 * (debt[q] - debt[back(q, 1)]) / (spent[str(int(q[:4]) - 1)] / 4) for q in debt if back(q, 1) in debt and q not in ("2000Q1", "2023Q1")}


def lending(gap):
    """생산이 평소보다 CALM(1%) 넘게 적을 때 더 적은 1%마다 새 가계 대출이 소비의 몇 %만큼 주나 (credit.LEND). 위기를 빼고도 잰다."""
    loans = off_usual(new_loans())
    quiet = np.array([gap[q] for q in gap if not any(a <= q <= b for _, a, b in WAVES)])
    late = np.array([gap[q] for q in gap if q >= "2010" and not any(a <= q <= b for _, a, b in WAVES)])
    deep = {q: gap[q] + credit.CALM for q in gap if gap[q] < -credit.CALM}
    inside = lambda q, *names: any(a <= q <= b for name, a, b in WAVES if name in names)
    print(f"\n위기 넷을 뺀 때의 생산 격차: 크기 중앙값 {np.median(abs(quiet)):.2f}%, 표준편차 {quiet.std():.2f}% (2010년부터 {late.std():.2f}%). 엔진은 {credit.CALM}%까지를 평소 흔들림으로 본다")
    print(f"생산이 평소보다 {credit.CALM}% 넘게 적을 때, 더 적은 1%마다 덜 나간 새 가계 대출 (소비의 %, 엔진 {credit.LEND})")
    for title, keep in (("코로나 뺌", lambda q: not inside(q, "코로나")), ("코로나·외환위기 뺌", lambda q: not inside(q, "코로나", "외환위기")), ("위기 넷 다 뺌", lambda q: not inside(q, *(name for name, _, _ in WAVES))),
                        *((name, lambda q, name=name: inside(q, name)) for name, _, _ in WAVES)):
        t = [q for q in sorted(loans) if q in deep and keep(q)]
        a, b = np.array([loans[q] for q in t]), np.array([deep[q] for q in t])
        fit = lambda i: float(a[i] @ b[i] / (b[i] @ b[i]))
        width = "" if len(t) < 20 else " ({:.2f}~{:.2f})".format(*np.quantile([fit(i) for i in again(len(t), 8)], (0.05, 0.95)))
        print(f"      {title} ({len(t)}개): {fit(slice(None)):.2f}{width}")
    mind = read(LOAN, "AA03")
    for title, last in (("2002~2014년", "2015"), ("2002~2026년", "9")):   # 2015년 뒤의 태도는 정부의 대출 규제가 많이 움직였다
        t = [q for q in sorted(mind) if q in gap and q < last]
        a, b = np.array([mind[q] for q in t]), np.array([gap[q] for q in t])
        print(f"      은행이 답한 가계 일반대출 태도 (낮을수록 조임), {title} ({len(t)}개): 생산 1%에 {np.polyfit(b, a, 1)[0]:.1f}포인트, 상관 {np.corrcoef(a, b)[0, 1]:.2f}")


def left_out(until):
    """엔진에는 있지만 아래 시험이 빼놓은 두 길이 1년 소비에 하는 몫 (%): 변동금리 대출의 이자, 집값."""
    price = by_quarter({t: v for t, v in read("ecos_kb_sale.csv", "P63A").items()})
    loan, debt, spent = read(LOAN, "BECBLA03"), read(LOAN, "KR.H.A"), read(LOAN, "1010110")
    more = (loan[until] - loan[back(until, 4)]) / 100 * debt[back(until, 4)] / spent[str(int(until[:4]) - 1)] * 100
    return -0.5 * (1 - money.FIXED) * more, Rule().richer * 100 * (price[until] / price[back(until, 4)] - 1)


def crises(spend, turn, jobless, gap, gni):
    """1년 소비 변화를 규칙 다섯의 합으로 예측해 채점하고, 위기마다 견주고, 예비적 저축(PREC)과 못 빌린 돈의 소비(credit.SPEND)를 자료로 다시 잰다."""
    lean = change({q: min(0.0, v) for q, v in gap.items()})        # 일감: 생산이 평소보다 적은 몫만. 많을 때는 엔진의 가계가 더 벌지 않는다
    cause = (turn, change(noticed(jobless)), change(jobless), lean, change(tight(gap)))
    size = [np.array(rules(mode, on)) for _, mode, on in VERSIONS]
    calm = lambda q, n, waves=WAVES: not any(a <= back(q, k) <= b for _, a, b in waves for k in range(n))   # 앞 n분기에 위기가 없다

    def table(n):
        """n분기 동안의 변화 (때, 소비, 까닭 다섯)."""
        t = [q for q in sorted(spend) if all(back(q, k) in x for x in (spend, *cause) for k in range(n))]
        total = lambda x: np.array([sum(x[back(q, k)] for k in range(n)) for q in t])
        return np.array(t), total(spend), np.column_stack([total(x) for x in cause])

    def fear_size(n, keep):
        """다른 규칙은 엔진 값(v50)으로 두고, 실업률 1%p에 몇 % 덜 쓰는지 잰다."""
        t, y, x = table(n)
        i = np.array([keep(q) for q in t])
        rest, z = (y - x[:, [0, 2, 3, 4]] @ size[-1][[0, 2, 3, 4]])[i], x[i, 1]
        cov = lambda j: -float(np.cov(z[j], rest[j])[0, 1] / z[j].var(ddof=1))
        return i.sum(), cov(np.arange(len(z))), *np.quantile([cov(j) for j in again(len(z), 8)], (0.05, 0.95))

    print("\n소비에 닿는 규칙 다섯(심리, 예비적 저축, 일자리를 잃은 집, 줄어든 일감, 대출 조임)에 실제 값을 모두 넣고 1년 소비 변화를 예측 (%)")
    for (name, *_), v in zip(VERSIONS, size):
        print(f"      {name}: 심리 1포인트 {v[0]:+.2f}, 실업률 1%p 예비적 저축 {v[1]:+.2f}, 일자리를 잃은 집 {v[2]:+.2f}, 생산 1%의 일감 {-v[3]:+.3f}, 생산 1%의 대출 조임 {v[4] * credit.LEND:+.2f}")
    t, y, x = table(4)
    got, err = [x @ v for v in size], {}
    print(f"  {'평균 오차':<20}개수  규칙 없음" + "".join(f"{name:>8}" for name, *_ in VERSIONS) + f"   v50 − v49 (우연 폭 90%)   ({t[0]}~{t[-1]})")
    for title, keep in (("모두", lambda q: True), ("외환위기 뺌", lambda q: calm(q, 4, WAVES[:1])), ("위기 넷 다 뺌", lambda q: calm(q, 4)), ("~2015년", lambda q: q < TEST), ("2016년~", lambda q: q >= TEST), ("2016년~, 코로나 뺌", lambda q: q >= TEST and calm(q, 4))):
        i = np.array([keep(q) for q in t])
        lo, hi = spread((y - got[-2])[i], (y - got[-1])[i], 8)
        err[title] = rmse(y[i]), rmse((y - got[-1])[i])
        print(f"  {title:<20}{i.sum():4d}   {rmse(y[i]):6.2f}  " + "".join(f"{rmse((y - g)[i]):8.2f}" for g in got) + f"   {rmse((y - got[-1])[i]) - rmse((y - got[-2])[i]):+.2f} ({lo:+.2f}~{hi:+.2f})")
    for title, a, b in WAVES:
        i = [j for j, q in enumerate(t) if a <= q <= b]
        j = i[int(np.argmin(y[i]))]
        _, own, _, _ = fear_size(1, lambda q: not a <= q <= b)     # 이 위기를 빼고 다시 고른 예비적 저축
        err.setdefault("위기 몫", {})[title] = got[-1][j] / y[j]
        print(f"      {title} ({t[j]}까지 1년): 실제 {y[j]:+.1f}, " + ", ".join(f"{name} {g[j]:+.1f}" for (name, *_), g in zip(VERSIONS, got)) + f". 이 위기를 빼고 고르면 PREC {own:.2f}, 예측 {got[-1][j] - (own + size[-1][1]) * x[j, 1]:+.1f}")
    size_gni = size[-1].copy()                                     # v60까지의 셈: 소득 자리에 회사 이익까지 든 국민총소득을 넣으면
    size_gni[3] = 0.344                                            # v60의 소득 1%
    x_gni = np.column_stack([x[:, :3], [sum(gni[back(q, k)] for k in range(4)) for q in t], x[:, 4]])
    for title, keep in (("2016년~, 코로나 뺌", lambda q: q >= TEST and calm(q, 4)), ("모두", lambda q: True)):
        i = np.array([keep(q) for q in t])
        print(f"      소득 자리에 국민총소득을 넣던 v60까지의 시험, {title}: {rmse((y - x_gni @ size_gni)[i]):.2f} (지금 {err[title][1]:.2f}, 규칙 없음 {err[title][0]:.2f})")
    loan, house = left_out("1998Q2")
    print(f"      엔진에는 있지만 이 시험이 빼놓은 길, 외환위기 (1998Q2까지 1년): 대출 이자 {loan:+.1f}, 집값 {house:+.1f}")
    loans = new_loans()
    real = {q: loans[q] - loans[back(q, 4)] for q in loans if back(q, 4) in loans}   # 실제로 나간 새 대출이 1년 전 같은 분기보다 얼마나 줄었나
    for title, keep in (("코로나 뺌", lambda q: calm(q, 4, WAVES[3:])), ("외환위기도 뺌", lambda q: calm(q, 4, (WAVES[0], WAVES[3]))), ("2006년~, 코로나 뺌", lambda q: q >= "2006" and calm(q, 4, WAVES[3:])), ("위기 넷 다 뺌", lambda q: calm(q, 4))):
        i = np.array([q in real and keep(q) for q in t])
        rest, z = (y - got[-2])[i], np.array([real[q] for q in t[i]])
        cov = lambda j: float(np.cov(z[j], rest[j])[0, 1] / z[j].var(ddof=1))
        lo, hi = np.quantile([cov(j) for j in again(len(z), 8)], (0.05, 0.95))
        print(f"      v49가 못 맞힌 소비 중 실제 새 대출과 같이 움직인 몫, {title} ({i.sum()}개): 못 빌린 돈의 {cov(slice(None)):.2f} ({lo:+.2f}~{hi:+.2f}), 엔진 {credit.SPEND}")
    for title, n, keep in (("분기 변화, 위기 넷 다 뺌", 1, lambda q: calm(q, 1)), ("분기 변화, 모두", 1, lambda q: True), ("분기 변화, 2010년부터 코로나 뺌", 1, lambda q: q >= "2010" and calm(q, 1)), ("1년 변화, 위기 넷 다 뺌", 4, lambda q: calm(q, 4))):
        m, own, lo, hi = fear_size(n, keep)
        print(f"      실업률 1%p에 모두 덜 쓰는 몫을 자료로 재면, {title} ({m}개): {own:.2f}% ({lo:+.2f}~{hi:+.2f}), 엔진 {-size[-1][1]:.1f}")
    return err


def growth(x):
    return {y: 100 * np.log(x[y] / x[str(int(y) - 1)]) for y in x if str(int(y) - 1) in x}


if __name__ == "__main__":
    old, new = engine()
    mind, before = read("ecos_macro.csv", "FME"), read(LONG, "FMEA")   # 월별(2008-07~)과 그 앞의 분기별(1996Q2~2008Q2)
    gdp, spent = ({**read(LONG, k), **read("ecos_consume.csv", k)} for k in ("10111", "10122"))
    level, total = {}, 0.0
    for q in sorted(gdp):
        total += 100 * np.log(1 + gdp[q] / 100)
        level[q] = total
    grow = {q: level[q] - level[back(q, 4)] for q in level if back(q, 4) in level}
    slack = last_year(off_trend(level))                           # 지난 1년 평균 생산 격차
    jobless, work = {**read(LONG, "KOR"), **read("ecos_macro.csv", "I61BC")}, read("ecos_macro.csv", "I61E")
    pay = read("ecos_consume.csv", "60212")                       # 피용자보수, 전년비 %
    wage = {q: pay[q] - more for q, more in year(work).items() if q in pay}   # 일하는 사람 한 명 몫 (고용률이 오른 만큼 뺌)
    print("평균 오차                  기간              개수  규칙 없음  옛 숫자  새 숫자   새 − 옛 (우연 폭 90%)   엔진이 말하는 크기 (옛 → 새), 자료가 말하는 크기")
    months = sorted(mind)
    for h in (3, 6, 12):
        ago = {q: before[back(q, h // 3)] - 100 for q in before if back(q, h // 3) in before}
        show(f"걱정이 {h}달 뒤 남는 몫", {q: before[q] - 100 for q in ago}, ago, old["stay"][h], new["stay"][h], (("안 본 해", "0", "9"),))
        later = {months[i + h]: mind[months[i + h]] - 100 for i in range(len(months) - h)}
        now = {months[i + h]: mind[months[i]] - 100 for i in range(len(months) - h)}
        late = show("", later, now, old["stay"][h], new["stay"][h], (("공부", "0", TEST), ("시험", TEST, "9")), block=24)
        if h == 3:
            beats("걱정이 석 달 뒤 남는 몫", late["시험"], "2016년~")
        if h == 6:
            beats("걱정이 여섯 달 뒤 남는 몫", late["시험"], "2016년~", known="2016년 뒤로는 걱정이 여섯 달이면 거의 사라졌다. 모형은 .7이 남는다고 본다 (v48)")
    spend, turn = off_usual(spent), {**swing(before), **swing(by_quarter(mind))}
    err = show("걱정 → 소비 (분기 %)", spend, turn, RULE_V45["cut"], Rule().cut, parts("2008Q3", COVID))
    beats("걱정 → 소비", err["안 본 해"], "안 본 해")
    beats("걱정 → 소비", err["시험"], "2016년~")
    for title, *q in EVENTS:
        fall = sum(turn[k] for k in q)
        print(f"      {title} ({q[0]}~{q[-1]}): 소비가 평소에서 벗어난 폭의 합 {sum(spend[k] for k in q):+.2f}%, 옛 숫자 {fall * RULE_V45['cut']:+.2f}, 새 숫자 {fall * Rule().cut:+.2f}")
    fired, income = change(jobless), off_usual({**read(LONG, "20112"), **read("ecos_consume.csv", "20112")})   # 소득 = 실질 국민총소득(GNI) 전기비
    for title, first, holes in (("1996~2026년", "0", ()), ("외환위기·코로나 뺌", "0", (("1997Q4", "1999Q4"), COVID[3:])), ("2010년부터, 코로나 뺌", "2010", (COVID[3:],))):
        for held, others in (("실업률", (fired,)), ("실업률·소득", (fired, income))):
            n, size, lo, hi = slope({q: v for q, v in spend.items() if q >= first and not any(a <= q <= b for a, b in holes)}, turn, *others)
            print(f"      {held} 변화의 몫을 떼고 다시 잰 심리 1포인트의 소비, {title} ({n}개): {size:+.3f}% ({lo:+.3f}~{hi:+.3f})")
    lending(off_trend(level))
    err = crises(spend, turn, jobless, off_trend(level), income)
    beats("1년 소비, 규칙 다섯을 모두 넣고", err["모두"], "1997~2026년")
    beats("1년 소비, 규칙 다섯을 모두 넣고", err["위기 넷 다 뺌"], "위기 넷을 뺀 때")
    worst = min(err["위기 몫"], key=err["위기 몫"].get)
    verdict.true("위기 넷에서 1년 소비가 준 것의 절반은 맞힘: " + ", ".join(f"{n} {v:.0%}" for n, v in err["위기 몫"].items()), err["위기 몫"][worst] >= 0.5, "한국은행 ECOS",
                 known="위기에는 규칙 다섯보다 소비가 훨씬 많이 준다. 국민총소득을 넣던 v60까지는 외환위기가 맞는 것처럼 보였다. 위기마다 크기가 달라 규칙으로 못 넣었다 (first_check.py)")
    beats("1년 소비, 규칙 다섯을 모두 넣고", err["2016년~, 코로나 뺌"], "2016년~, 코로나 뺌")
    print()
    more, push = {q: jobless[q] - jobless[back(q, 4)] for q in jobless if back(q, 4) in jobless}, off_usual(grow)
    err = show("생산 → 실업률 (1년 %p)", more, push, old["jobs"], new["jobs"], parts("2003Q3", COVID))
    print(f"      외환위기 때 실업률이 가장 크게 오른 1998Q3: 1년 사이 {more['1998Q3']:+.2f}%p, 옛 숫자 {push['1998Q3'] * old['jobs']:+.2f}, 새 숫자 {push['1998Q3'] * new['jobs']:+.2f}")
    beats("생산 → 실업률", err["안 본 해"], "안 본 해 1991~2003년")
    beats("생산 → 실업률", err["시험"], "2016년~")
    err = show("생산 → 임금 (1년 %)", off_usual(wage), slack, old["wage"], new["wage"], (("공부", "0", TEST), ("시험", TEST, "9"), COVID))
    beats("생산 → 임금", err["시험"], "2016년~")
    err = show("생산 → 물가 (1년 %)", off_usual(year(by_quarter(read("ecos_cpi.csv", "0")))), slack, old["price"], new["price"], parts("2004Q1", COVID, SURGE))
    beats("생산 → 물가", err["시험"], "2016년~")
    beats("생산 → 물가", err["안 본 해"], "안 본 해 1990~2003년", known="1990년대 물가는 경기보다 환율과 원자재로 움직였다 (v48)")
    show("생산 → 근원 물가 (1년 %)", off_usual(year(read("ecos_macro.csv", "DB"))), slack, old["price"], new["price"], (("공부", "2004Q1", TEST), ("시험", TEST, "9"), COVID, SURGE))
    stock, profit = growth(read(LONG, "1070000")), growth(read(LONG, "ZZZ00"))   # 연말 코스피는 다음 해 이익을 미리 본다. 평소 = 그 기간 평균
    for title, first, last in (("안 본 해", 2009, 2016), ("본 해", 2017, 2024)):
        a, b = (np.array([x[str(y + ahead)] for y in range(first, last + 1)]) for x, ahead in ((stock, 0), (profit, 1)))
        a, b = a - a.mean(), b - b.mean()
        beats("다음 해 이익 → 연말 주가", (rmse(a), rmse(a - EPS * b)), title)
        print(f"  {'다음 해 이익 → 연말 주가 (%)' if title == '안 본 해' else '':<24}{title:<16}{len(a):4d}   {rmse(a):6.2f}  {rmse(a - EPS_V45 * b):6.2f}  {rmse(a - EPS * b):6.2f}   {'':20}   {EPS_V45:+.2f} → {EPS:+.2f}, 이 기간 자료 {float(a @ b / (b @ b)):+.2f}")
    verdict.done()
