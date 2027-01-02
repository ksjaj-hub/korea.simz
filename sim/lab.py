"""정책 실험실: 화면(web/index.html)이 브라우저 안에서 돌리는 바로 그 코드다(Pyodide). 화면은 정책 세계만 계산하고,
기준 세계는 미리 계산해 둔 web/base_worlds.json과 base_draws.json을 쓴다(python3 lab.py base로 다시 만든다). web/test.js가 둘이 같은지 확인한다.

정책을 바꾼 나라와 바꾸지 않은 나라(기준 세계)를 같은 시드로 짝지어 24개월 돌리고,
시드 30개의 중앙값과 80% 범위(10~90번째 백분위)를 낸다. 답의 폭(wide, v59)은 규칙 숫자까지 새로 뽑은 세계 30쌍의 80% 범위까지 덮는다(bands.py).

실행: python3 lab.py rate=2.25 ltv=0.4 dsr=0.5 coupon=20 auto=1 scenario=worry   (scenario: none, worry, export, won, chip, export_up, chip_up, boom, crash, oil_up, oil_down, grain_up, metal_up)
      python3 lab.py tax_shift=0.01 budget=spend   basic=40 child=20 aid=25 aid_who=low70 min_wage=1.07
      python3 lab.py supply=0.3 jongbu=2027 prop_x=1.5 gap=allow   (v14: 입주 물량 변화, 종부세 법 2026/2027/none, 재산세 배수, 서울 갭투자)
      python3 lab.py wolse=slow gap=allow   (v46: 전세가 월세로 바뀌는 속도 2026/slow/off)
      python3 lab.py stx=-0.05 scenario=boom   (v16: 증권거래세율 변화 %p, 주가 급등 boom·급락 crash)
      python3 lab.py fuel=-25 scenario=oil_up   (v17: 유류세 인하율 변화 %p, 유가 급등 oil_up·급락 oil_down)
      python3 lab.py rate=3.5 scenario=grain_up   (v20: 곡물 급등 grain_up·금속 급등 metal_up, 국제 값 +30%)
      python3 lab.py shop_aid=1 min_wage=1.07   (v21: 자영업 대출 이자 지원 %p)
      python3 lab.py cgt=relief acq=0.5   (v22: 다주택 양도세 중과 2026 시행·relief 유예, 취득세 배수)
      python3 lab.py div=old   (v24: 배당소득세 법 2026 고배당기업 분리과세·old 2025년까지·all 모든 배당 분리과세)
      python3 lab.py fresh=2 fresh_cut=0.9   (v28: 새출발기금 규모 배수, 매입형 원금 감면율)
      python3 lab.py mcap=1.5 mfloor=1.6 scenario=crash   (v26: 신용융자 규모 배수, 담보유지비율)
      python3 lab.py gas=10 voucher=2   (v25: 도시가스 요금 변화 %, 에너지바우처 2026년 금액의 배수)
      python3 lab.py e9=40 e9_stay=6.3   (v30: E-9 고용허가 쿼터 천 명/년, 체류 상한 년)
      python3 lab.py law=2026   (v56: 2027년에 제도가 하나도 안 바뀌었다면. 따로 안 준 제도 손잡이는 2026년 값이 된다)
      python3 lab.py e8=60   (v40: 계절근로 한 해 배정 천 명. 국산 농산물 값·물가·분위별 물가)
      python3 lab.py edu_credit=15 edu_voucher=10 edu_who=half   (v29: 초중고 학원비 세액공제율 %, 교육 바우처 학생 1명 월 만원, 대상 low50·half·all)
      python3 lab.py ctax=50000 cback=equal ets=2 auction=10   (v31: 탄소세 원/톤, 탄소배당 none·equal, 배출권 값 배수, 발전 유상할당 %p)
      python3 lab.py elec=10 scenario=grain_up   (v23: 전기요금 변화 %. 소득 분위별 소비는 그 집 물가로 나눈 실제 양)
      (쓰지 않은 값은 기준값. JSON으로 결과를 낸다)
"""
import json, sys
from dataclasses import replace
import numpy as np
from base import load
from korea import build, crowd, retax, step
import bands, commodity, estate, industry, law, oil, seasonal, stocks

# 기준 세계의 정책 = 2027년 제도 (v56). 금액(min_wage, basic, child)은 2027년 원화이고, world()가 모형의 돈(2026년 12월 돈)으로 바꾼다
BASE = dict(law="2027", rate=3.25, ltv=0.40, dsr=0.40, coupon=0.0, tax_shift=0.0, pension=0.10, basic=35.91, child=10.0, aid=0.0, aid_who="all", min_wage=1.07, vat=0.10, corp=0.0,
            supply=0.0, jongbu="2027", prop_x=1.0, gap="ban", wolse="2026", stx=0.0, fuel=0.0, shop_aid=0.0, cgt="2027", acq=1.0, elec=0.0, gas=0.0, voucher=1.0, mcap=1.0, mfloor=1.4, fresh=1.0, fresh_cut=0.73, div="2026", edu_credit=0.0, edu_voucher=0.0, edu_who="low50", ctax=0.0, ets=1.0, auction=0.0, cback="none", e9=75.0, e9_stay=4.83, e8=117.1, budget="save", auto=True, scenario="none")
LAW26 = dict(law="2026", pension=0.095, basic=34.97, min_wage=1.032, jongbu="2026", cgt="2026", e9=80.0, e8=109.1)   # 2026년 제도의 값 (v55까지의 기준)
BASE26 = {**BASE, **LAW26}                                                                # 2026년 실제 숫자와 맞대는 검증 스크립트가 쓴다
WON = ("min_wage", "basic", "child")                                                      # 원화 금액 손잡이
POLICIES = ("law", "rate", "ltv", "dsr", "coupon", "tax_shift", "pension", "basic", "child", "aid", "aid_who", "min_wage", "vat", "corp", "supply", "jongbu", "prop_x", "gap", "wolse", "stx", "fuel", "shop_aid", "cgt", "acq", "elec", "gas", "voucher", "mcap", "mfloor", "fresh", "fresh_cut", "div", "e9", "e9_stay", "e8", "edu_credit", "edu_voucher", "edu_who", "ctax", "ets", "auction", "cback", "budget")   # 화면에서 움직이는 정책. auto와 scenario는 두 세계가 같이 쓴다
SERIES = ("seoul", "rest", "jobless", "demand", "cpi", "fiscal", "jeonse", "jeonse_share", "own", "kospi", "shop", "shut", "co2")
SEEDS = range(1, 31)


def full(c):
    """바꾼 손잡이 c에 나머지 기준값을 채운다. law="2026"이면 제도 손잡이의 나머지는 2026년 값으로."""
    return {**(BASE26 if c.get("law") == "2026" else BASE), **c}


def settle(c):
    """손잡이 값 c를 엔진에 넣을 값으로: 2027년 원화 금액을 물가로 나눠 모형의 돈(2026년 12월 돈)으로 바꾼다 (v56, law.py)."""
    return c if c["law"] == "2026" else {**c, **{k: c[k] / law.CPI for k in WON}}


def policy(p, c):
    """엔진 정책 p에 손잡이 값 c(settle을 거친 값)를 넣는다."""
    return replace(p, law=c["law"], ltv=(c["ltv"], 0.7), dsr=(c["dsr"], c["dsr"]), coupon=c["coupon"],
                   tax_shift=c["tax_shift"], pension=c["pension"], basic=c["basic"], child=c["child"],
                   aid=c["aid"], aid_who=c["aid_who"], min_wage=c["min_wage"], vat=c["vat"], corp_rate=c["corp"], budget=c["budget"],
                   supply=c["supply"], jongbu=c["jongbu"], prop_x=c["prop_x"], gap_ban=c["gap"] == "ban", wolse=c["wolse"], stx=c["stx"], fuel_cut=c["fuel"], shop_aid=c["shop_aid"], cgt=c["cgt"], acq_x=c["acq"], elec=c["elec"], gas=c["gas"], voucher=c["voucher"], mcap=c["mcap"], mfloor=c["mfloor"], fresh=c["fresh"], fresh_cut=c["fresh_cut"], div_law=c["div"], e9=c["e9"], e9_stay=c["e9_stay"], e8=c["e8"],
                   edu_credit=c["edu_credit"], edu_voucher=c["edu_voucher"], edu_who=c["edu_who"], ctax=c["ctax"], ets_x=c["ets"], auction=c["auction"], cback=c["cback"])


def world(homes, seed, c, months=24, rule=None, draw=None):
    """정책 c로 나라 하나를 24개월 돌린다. 정책은 첫 달을 시작하기 전에 바꾼다. rule은 민감도 분석이 흔드는 행동 규칙,
    draw는 규칙 숫자의 몇 번째 뽑기로 돌릴지(v59, bands.py). 비우면 지금 값 그대로다."""
    if draw is not None:
        with bands.moved(bands.draw(draw)) as moved:
            return world(homes, seed, c, months, moved)
    c = settle(c)
    w = build(homes, seed, None, rule, None)
    if not c["auto"]:
        w.policy = replace(w.policy, auto_rate=False)
    if c["scenario"] == "worry":                         # 경기가 나빠진다는 소문을 300만 가구가 처음 듣는다
        w.worry[crowd(w.n, 300, seed)] = 0.9
    elif c["scenario"] in industry.SCENARIOS:             # 수출 급감(세계 수요 −10%), 원화 약세(환율 +10%) (K5), 반도체 불황 (v13), 수출 급증·반도체 호황 (v55)
        industry.scenario(w, c["scenario"])
    elif c["scenario"] in stocks.SCENARIOS:               # 주가 급등(+30%)·급락(−30%) (v16)
        w.k_mood = stocks.SCENARIOS[c["scenario"]]
    elif c["scenario"] in oil.SCENARIOS:                  # 유가 급등(+30%)·급락(−30%) (v17)
        w.oil_mood = oil.SCENARIOS[c["scenario"]]
    elif c["scenario"] in commodity.SCENARIOS:            # 곡물 급등·금속 급등(+30%) (v20)
        commodity.scenario(w, c["scenario"])
    d = c["rate"] - BASE["rate"]                         # 기준금리를 바꾸고 중앙은행도 새 금리를 기준으로 삼는다
    w.rate += d
    w.loan_rate += d
    w.policy = policy(replace(w.policy, start_rate=w.policy.start_rate + d), c)
    if law.on(w.policy):
        w.ref = policy(w.policy, settle(BASE))           # 기준 세계의 제도 (v56). 여기서 달라진 만큼이 budget="spend"로 쓰는 돈이다
        if c["coupon"]:                                  # 불황 쿠폰의 '평소'를 기준 제도에 맞춘다: 제도가 바뀌어 달라진 소비를 재고 되돌린다
            usual, mine, w.policy = w.usual, w.policy, w.ref
            retax(w)
            w.law_dip = (w.usual - usual).sum() / w.total
            w.usual, w.policy = usual, mine
    retax(w)                                             # 세금·보험료·지원금과 평소 생활비를 이 제도로 다시 정한다
    estate.reset(w)                                      # 입주 물량과 그해 보유세 (v14)
    tenure, rank = w.tenure.copy(), w.rank.copy()
    for _ in range(months):
        step(w)
    t = np.flatnonzero(w.lord >= 0)                       # 다주택자는 세 놓은 집의 값을 더하고 세입자에게 돌려줄 보증금을 뺀다 (v46)
    units = np.bincount(w.lord[t], weights=w.unit_value[t] * w.price[w.region[t]], minlength=w.n)
    worth = w.cash + stocks.value(w) + w.deposit + w.value * w.price[w.region] + units - w.lease - w.debt
    groups = [rank == g for g in range(5)] + [tenure == g for g in range(3)]   # 소득 5분위, 점유 형태 3 (시작할 때 기준)
    return dict(series={k: [float(v) for v in (x[k] for x in w.log)] for k in SERIES},
                spent=[float(w.spent_real[g].sum()) for g in groups], worth=[float(worth[g].sum()) for g in groups],
                homes=[int(g.sum()) for g in groups], **({"foreign": [w.fw_n, w.fw_out]} if w.fw_n or w.fw_out else {}),   # 외국인 노동자는 정책을 바꿨을 때만 (기준 세계 파일은 그대로)
                **({"seasonal": [float(w.s8 / 1e4), float(w.s8_food * 100), float(w.s8_out), float(seasonal.cpi(w) * 100)]} if w.s8 else {}))   # 계절근로(v40): 일손(만 명), 국산 농산물 값(%), 생산(GDP %), 물가(%p)


def band(a):
    return [float(np.quantile(a, p)) for p in (0.1, 0.5, 0.9)]


def summarize(base, pol):
    """같은 시드끼리 짝지은 차이. series는 달마다 [10%, 중앙값, 90%], groups는 24개월 뒤 집단별 영향."""
    out = {"series": {}, "groups": {}}
    for k in SERIES:
        b = np.array([r["series"][k] for r in base])
        p = np.array([r["series"][k] for r in pol])
        out["series"][k] = {name: [band(x[:, m]) for m in range(b.shape[1])] for name, x in (("base", b), ("policy", p), ("diff", p - b))}
    for name, at in (("quintile", range(0, 5)), ("tenure", range(5, 8))):
        rows = []
        for g in at:
            spend = [(p["spent"][g] - b["spent"][g]) / b["spent"][g] * 100 for b, p in zip(base, pol)]
            worth = [(p["worth"][g] - b["worth"][g]) / b["homes"][g] for b, p in zip(base, pol)]
            rows.append({"spend": band(spend), "worth": band(worth), "homes": base[0]["homes"][g]})
        out["groups"][name] = rows
    out["foreign"] = [band([r.get("foreign", [0.0, 0.0])[i] for r in pol]) for i in range(2)]
    out["seasonal"] = [band([r.get("seasonal", [0.0] * 4)[i] for r in pol]) for i in range(4)]   # 계절근로 (v40). 기준 세계는 언제나 0   # 외국인 노동자 차이(만 명), 생산 차이(GDP %). 기준 세계는 언제나 0
    return out


def widen(out, base, pol):
    """답의 폭(v59): out은 시드만 바꾼 summarize 결과, base와 pol은 시드와 규칙 숫자를 같이 새로 뽑은 세계(world의 draw).
    out["wide"]에 [아래, 중앙값, 위]를 담는다. 중앙값은 지금 숫자의 답 그대로이고, 아래와 위는 두 80% 범위를 모두 덮는다."""
    far = summarize(base, pol)
    cover = lambda a, b: [min(a[0], b[0]), a[1], max(a[2], b[2])]
    out["wide"] = {"series": {k: [cover(a, b) for a, b in zip(out["series"][k]["diff"], far["series"][k]["diff"])] for k in SERIES},
                   "groups": {g: [{k: cover(a[k], b[k]) for k in ("spend", "worth")} for a, b in zip(rows, far["groups"][g])] for g, rows in out["groups"].items()},
                   **{k: [cover(a, b) for a, b in zip(out[k], far[k])] for k in ("foreign", "seasonal")}}
    return out


def needs(c, seeds, months, wide):
    """실험 하나에 필요한 세계들(world의 인자): 기준과 정책, wide면 규칙 숫자까지 새로 뽑은 기준과 정책도. 뽑기 k는 시드 k와 짝이다 (v59)."""
    c = full(c)
    base = {**c, **{k: BASE[k] for k in POLICIES}}
    groups = [[(s, None) for s in seeds]] + [[(k, k) for k in range(1, bands.DRAWS + 1)]] * wide
    return [[(s, x, months, None, draw) for s, draw in g] for g in groups for x in (base, c)]


def gather(got):
    return widen(summarize(*got[:2]), *got[2:]) if got[2:] else summarize(*got)


def experiment(homes, c, seeds=SEEDS, months=24, wide=False):
    return gather([[world(homes, *x) for x in g] for g in needs(c, seeds, months, wide)])


def experiments(homes, jobs):
    """실험 여러 개를 코어에 나눠 돌린다. 여러 실험이 같이 쓰는 세계는 한 번만 돌린다. 결과는 experiment와 같다."""
    from multiprocessing import Pool
    plans, key = [needs(j["c"], range(1, j["seeds"] + 1), j["months"], j.get("wide", False)) for j in jobs], lambda x: json.dumps(x, sort_keys=True)
    todo = {key(x): x for p in plans for g in p for x in g}
    with Pool() as pool:
        done = dict(zip(todo, pool.starmap(world, [(homes, *x) for x in todo.values()], chunksize=4)))
    return [gather([[done[key(x)] for x in g] for g in p]) for p in plans]


def base_worlds(homes, seeds=range(1, 101), draws=False):
    """화면이 쓸 기준 세계: (상황, 자동 조정) 22가지 × 시드 100개. draws면 규칙 숫자도 시드와 같은 번호로 새로 뽑는다(v59). 엔진을 바꾸면 다시 만든다."""
    from multiprocessing import Pool
    keys = [(s, a) for s in ("none", "worry", "export", "won", "chip", "export_up", "chip_up", "boom", "crash", "oil_up", "oil_down", "grain_up", "metal_up") for a in (True, False)]
    with Pool() as pool:
        runs = pool.starmap(world, [(homes, seed, {**BASE, "scenario": s, "auto": a}, 24, None, seed if draws else None) for s, a in keys for seed in seeds])
    n = len(seeds)
    return {f"{s}|{str(a).lower()}": runs[i * n:(i + 1) * n] for i, (s, a) in enumerate(keys)}


if __name__ == "__main__":
    if sys.argv[1:] == ["base"]:
        json.dump(base_worlds(load()), open("../web/base_worlds.json", "w"), separators=(",", ":"))
        json.dump(base_worlds(load(), range(1, bands.DRAWS + 1), True), open("../web/base_draws.json", "w"), separators=(",", ":"))
        sys.exit()
    c = {}
    for arg in sys.argv[1:]:
        k, v = arg.split("=")
        c[k] = v if k in ("law", "scenario", "aid_who", "budget", "jongbu", "gap", "wolse", "cgt", "div", "edu_who", "cback") else bool(int(v)) if k == "auto" else float(v)
    if not sys.stdin.isatty() and not c:                 # test.js는 실험 목록을 표준입력으로 준다
        jobs = json.load(sys.stdin)
        print(json.dumps(experiments(load(), jobs)))
    else:
        print(json.dumps(experiment(load(), c, wide=True)))
