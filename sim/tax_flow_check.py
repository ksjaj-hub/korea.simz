"""v45 확인: 월별 국세수입(열린재정)과 서울 아파트 실거래(국토부)·부동산원 지수로 모형의 세수 흐름과 최근 집값·월세를 점검한다.
1. 세목별로 한 해 세금 중 몇 %가 몇 월에 들어오나: 실제(2014~2025 평균)와 모형(넣기 전 = 생긴 달, 넣은 뒤 = tax_flow.py)
2. 모형 한 해 소득세·부가세 크기와 2025년 실적, 상반기 몫, 국가채무가 2026년 예산 경로에 있는지
3. 정책 실험의 나라 살림 경로가 언제 움직이나 (부가세 12%, 법인세 +2%p, 소득세 +1%p)
4. 서울 아파트 실거래·부동산원 지수와 기준 세계의 집값·전세, 월세 몫
실행: python3 tax_flow_check.py   (코어 4개로 약 1분)
"""
import csv
from collections import defaultdict
from dataclasses import replace
from multiprocessing import Pool
import numpy as np
import verdict
import base, industry, korea, lab, tax_flow
from base import JEONSE, OWN, RENT

DATA = "../data/api/"
NAMES = ("총국세", "소득세", "법인세", "부가가치세", "교통세", "관세", "기타")


def read(name):
    return list(csv.DictReader(open(DATA + name, encoding="utf-8-sig")))


def national_tax():
    """(세목, 해, 달) → 누계(조원). 2024년 12월처럼 세목 이름이 한 칸씩 밀린 줄은 앞달 누계 + 그달 금액으로 맞는 것만 쓴다(못 맞추면 뺌)."""
    rows = defaultdict(list)
    for x in read("fiscal_national_tax.csv"):
        rows[(int(x["OJ_YY"]), int(x["OJ_M"]))].append(x)
    cum = {}
    for y, m in sorted(rows):
        for x in rows[(y, m)]:
            n, a, v = x["ISMOK_NM"], float(x["RV_AGGR_AMT"]), float(x["RV_AMT"])
            if n in NAMES and abs((cum.get((n, y, m - 1), 0.0) if m > 1 else 0.0) + v - a) < 0.15:
                cum[(n, y, m)] = a
    return cum


def shares(cum, name, years=range(2014, 2026)):
    out = []
    for y in years:
        v = [cum.get((name, y, m)) for m in range(1, 13)]
        if None not in v:
            out.append(np.diff([0.0] + v) / v[-1] * 100)
    return np.array(out)


def model_months(paid):
    """한 해 내내 같은 세금이 생길 때 몇 월에 들어오나 (%). 법인세는 corp.py처럼 3월 확정 = 중간예납 = 한 해 세금의 절반."""
    out = {}
    for kind in ("vat", "corp"):
        w = type("W", (), {})()
        w.policy = replace(base.Policy(), paid=paid)
        tax_flow.setup(w)
        got = np.zeros(12)
        for m in range(1, 49):
            w.month = m
            c = tax_flow.cal(m)
            if kind == "vat":
                e, _ = tax_flow.month(w, 0.0, 0.0, 1 / 12, (0.0, 0.0), (0.0, 0.0))
            else:
                late = 1 if paid == "off" else 0                    # 넣기 전에는 corp.py가 3월 말·8월 말에 정해 4월·9월에 셌다
                e, _ = tax_flow.month(w, 0.0, 0.0, 0.0, (0.5 if c in (3 + late, 8 + late) else 0.0, 0.0), (0.0, 0.0))
            if m > 24:
                got[c - 1] += e * 50
        out[kind] = got
    return out


def world(args):
    seed, c, paid, months = args
    orig = lab.build

    def build(*a, **k):
        w = orig(*a, **k)
        w.policy = replace(w.policy, paid=paid)
        return w
    lab.build = build
    try:
        H = base.load()
        r = lab.world(H, seed, {**lab.BASE26, **c}, months)
    finally:
        lab.build = orig
    return r["series"]


def level(seed):
    """기준 세계 12달의 소득세(지방소득세 뺌)·가계 소비 부가세(조원), 서울 세입자 중 월세 몫, 서울 거래."""
    w = korea.build(base.load(), seed, None, None, None)
    rent = (w.region == 0) & (w.tenure != OWN)
    wolse = float(((w.tenure == RENT) & rent).sum() / rent.sum() * 100)
    inc = vat = 0.0
    for _ in range(12):
        korea.step(w)
        it = w.tax_rate * w.pay - w.insure_year
        share = np.divide(it / 1.1, w.pay, out=np.zeros(w.n), where=w.pay > 0)
        inc += float((w.earn * share).sum()) * w.scale * 1e-4
        vat += w.demand * w.p * w.total * industry.TAXABLE * 0.10 / 1.10 * w.scale * 1e-4
    return inc, vat, wolse


def table(title, real, before, after):
    print(title)
    print("        " + " ".join(f"{m:>5}월" for m in range(1, 13)) + "   차이 평균")
    for name, x in (("실제", real), ("넣기 전", before), ("넣은 뒤", after)):
        err = "" if name == "실제" else f"   {np.abs(x - real).mean():5.1f}%p"
        print(f"{name:6}" + " ".join(f"{v:6.1f}" for v in x) + err)


if __name__ == "__main__":
    cum = national_tax()
    print("1. 세목별로 한 해 세금 중 그달에 들어온 몫 (%, 2014~2025 평균, 열린재정)")
    for n in NAMES:
        s = shares(cum, n)
        print(f"   {n:6} {len(s):2}해 " + " ".join(f"{v:5.1f}" for v in s.mean(0)))
    before, after = model_months("off"), model_months("2026")
    vat = shares(cum, "부가가치세").mean(0)
    real_vat = np.where(vat > 0, vat, 0)
    real_vat = real_vat / real_vat.sum() * 100                               # 수출 환급(2·5·8·11월 마이너스)은 소비와 무관해 빼고 다시 100으로
    print()
    table("   부가세: 실제(환급 달 뺌) vs 모형 (한 해 내내 같은 소비)", real_vat, before["vat"], after["vat"])
    corp = shares(cum, "법인세").mean(0)
    real_corp = np.maximum(corp - np.median(corp), 0)                       # 평소 달(이자 원천징수 등)을 뺀 신고·중간예납 몫
    real_corp = real_corp / real_corp.sum() * 100
    table("   법인세: 실제(평소 달 몫 뺌) vs 모형 (3월 확정 = 8월 중간예납 = 절반)", real_corp, before["corp"], after["corp"])

    print("\n2. 크기")
    total = shares(cum, "총국세")
    h1 = total[:, :6].sum(1)
    print(f"   총국세 1~6월 몫 {h1.mean():.1f}% (2014~2025, {h1.min():.1f}~{h1.max():.1f}%). 2026년 1~6월 {cum[('총국세', 2026, 6)]:.1f}조, 1~9월 {cum[('총국세', 2026, 9)]:.1f}조 "
          f"(법인세 {cum[('법인세', 2026, 9)]:.1f}조, 2025년 같은 때 {cum[('법인세', 2025, 9)]:.1f}조)")
    with Pool() as pool:
        lv = pool.map(level, range(1, 11))
    inc, vat_m, wolse = (np.median([x[i] for x in lv]) for i in range(3))
    print(f"   모형 기준 세계 한 해: 소득세 {inc:.1f}조 (2025년 소득세 실적 {cum[('소득세', 2025, 12)]:.1f}조, 양도세·이자배당 원천 등 포함), "
          f"가계 소비 부가세 {vat_m:.1f}조 (2025년 부가세 실적 {cum[('부가가치세', 2025, 12)]:.1f}조, 수출 환급 뺀 순액)")
    debt = {(int(x["OJ_YY"]), int(x["OJ_M"])): float(x["GOD_SUM_AMT"]) for x in read("fiscal_debt_month.csv")}
    print(f"   중앙정부 채무 2025년 말 {debt[(2025, 12)]:.1f}조 → 2026년 9월 {debt[(2026, 9)]:.1f}조 (+{debt[(2026, 9)] - debt[(2025, 12)]:.1f}조). "
          f"future.py D1 경로 2025 1,304.5 → 2026 1,413.8조(+109.3, 지방채무 포함) 중 9달에 {(debt[(2026, 9)] - debt[(2025, 12)]) / 109.3 * 100:.0f}%")

    print("\n3. 정책 실험의 나라 살림 차이 (조원, 시드 10개 중앙값, 2027년 1월 = 1번째 달)")
    exps = ({"vat": 0.12}, {"corp": 2.0}, {"tax_shift": 0.01})
    jobs = [(s, c, p, 24) for c in ({},) + exps for p in ("off", "2026") for s in range(1, 11)]
    with Pool() as pool:
        runs = pool.map(world, jobs)
    got = {}
    for (s, c, p, _), r in zip(jobs, runs):
        got.setdefault((str(c), p), []).append(r["fiscal"])
    for c in exps:
        for p in ("off", "2026"):
            d = np.median(np.array(got[(str(c), p)]) - np.array(got[("{}", p)]), 0)
            print(f"   {str(c):18} {'넣기 전' if p == 'off' else '넣은 뒤'}  " + " ".join(f"{v:+5.1f}" for v in d[[0, 2, 3, 5, 6, 11, 13, 14, 16, 18, 19, 23]]))
    print("   (보인 달: 1·3·4·6·7·12·14·15·17·19·20·24번째 달)")

    print("\n4. 서울 아파트 (국토부 실거래 요약, 부동산원 지수)")
    trade, rent = defaultdict(int), defaultdict(lambda: [0, 0])
    for x in read("apt_trade_monthly.csv"):
        trade[x["ym"]] += int(x["n"])
    for x in read("apt_rent_monthly.csv"):
        rent[x["ym"]][0] += int(x["jeonse_n"])
        rent[x["ym"]][1] += int(x["wolse_n"])
    for y in ("2025", "2026"):
        ms = [k for k in rent if k.startswith(y) and k < "202611"]                # 2026년 11·12월은 신고 기한 때문에 덜 참
        j, wl = sum(rent[k][0] for k in ms), sum(rent[k][1] for k in ms)
        print(f"   {y}년 1~{len(ms)}월: 매매 한 달 {np.mean([trade[k] for k in ms]):,.0f}건, 새 임대차 중 월세 {wl / (j + wl) * 100:.1f}%")
    idx = defaultdict(dict)
    for f in ("rone_house_sale.csv", "rone_house_jeonse.csv"):
        for x in read(f):
            if x["region"] in ("서울", "전국") and x["value"]:
                idx[(f, x["region"])][x["month"]] = float(x["value"])
    for (f, reg), d in sorted(idx.items()):
        ks = sorted(d)
        print(f"   부동산원 {'매매' if 'sale' in f else '전세'} {reg}: 최근 12달 {(d[ks[-1]] / d[ks[-13]] - 1) * 100:+.1f}% (한 달 평균 {((d[ks[-1]] / d[ks[-13]]) ** (1 / 12) - 1) * 100:+.2f}%, {ks[-1]}까지)")
    b = np.array([r["seoul"] for (s, c, p, _), r in zip(jobs, runs) if not c and p == "2026"])
    jn = np.array([r["jeonse"] for (s, c, p, _), r in zip(jobs, runs) if not c and p == "2026"])
    print(f"   모형 기준 세계(시드 10개 중앙값): 서울 집값 12달 {np.median(b[:, 11]) - 100:+.1f}%, 24달 {np.median(b[:, 23]) - 100:+.1f}%, "
          f"서울 전세 12달 {np.median(jn[:, 11]) - 100:+.1f}%. 서울 세입자 중 월세 {wolse:.1f}% (주거실태조사 바탕 재고, 새 계약 몫과 다름)")
    off = lambda a, real: np.abs(a - real).mean()
    for name, real, key in (("부가세", real_vat, "vat"), ("법인세", real_corp, "corp")):
        verdict.within(f"{name}가 들어오는 달, 어긋난 폭 (%p)", off(after[key], real), 0, off(before[key], real) / 2, "열린재정 월별 국세 2014~2025. 넣기 전의 절반보다 작아야 한다")
    verdict.within("기준 세계 한 해 소득세 (조)", inc, 68.4, cum[("소득세", 2025, 12)], "근로소득세만보다 많고 양도·이자·배당까지 친 2025년 실적보다 적어야 한다")
    verdict.within("기준 세계 한 해 가계 소비 부가세 (조)", vat_m, 0.6 * cum[("부가가치세", 2025, 12)], cum[("부가가치세", 2025, 12)], "2025년 부가세 실적에는 정부·투자 쪽도 있다. 아래 끝 .6은 v59가 정함")
    verdict.done()
