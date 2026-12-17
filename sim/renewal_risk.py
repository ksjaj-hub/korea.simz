"""금리 1%p 인상과 전세 갱신. python renewal_risk.py 로 웹의 독립 비교표를 만든다."""
import json
from multiprocessing import Pool
from pathlib import Path

import numpy as np

import lab
import loans
import housing
import stocks
from base import OWN, JEONSE, SEOUL, load

# 2026년 가계금융복지조사 표 2-7 입주형태별 평균(만원). 자가, 전세, 기타(월세 등).
# https://www.bok.or.kr/portal/bbs/B0000501/view.do?menuNo=200690&nttId=11067396
FIN = (14116, 33450, 8037)
DEPOSIT = (0, 22564, 2949)
MONTHS = (6, 12, 24)
METHODS = ("legacy", "survey", "fixed", "mix", "keep", "cut", "raise")
LOAN_METHODS = ("split", "aligned", "aligned_mix")
TERM_METHODS = ("terms", "terms_mix")


# 같은 표의 소득 1~5분위별 금융자산과 전월세보증금 평균(만원).
FIN_Q = np.array([4394, 7795, 12146, 15890, 34216])
DEP_Q = np.array([1691, 2538, 3931, 4345, 6719])


def allocate(start, cap, tenure, rank, by_home, by_income):
    """입주 형태별 총액을 고정하고 소득 분위별 비중을 번갈아 맞춘다. 가구별 배분은 추정."""
    home = np.bincount(tenure) * np.asarray(by_home)
    income = np.bincount(rank) * by_income
    income = income * (home.sum() / income.sum())
    x = np.minimum(start, cap)
    for _ in range(1000):  # 수치 계산 반복 상한. 경제 계수가 아니다.
        for groups, target in ((tenure, home), (rank, income)):
            current = np.bincount(groups, weights=x)
            factor = np.divide(target, current, out=np.zeros_like(target, dtype=float), where=current > 0)
            x = np.minimum(x * factor[groups], cap)
        if all(np.allclose(np.bincount(g, weights=x), t, rtol=1e-10)
               for g, t in ((tenure, home), (rank, income))):
            return x
    raise ValueError("총자산 한도 안에서 조사 평균을 맞출 수 없습니다")


def survey_homes(h):
    """총자산·부채는 고정한다. 보증금을 먼저 배분하고 나머지 한도 안에서 저축액을 맞춘다."""
    rank = np.empty(len(h["income"]), int)
    rank[np.argsort(h["income"], kind="stable")] = np.arange(len(rank)) * 5 // len(rank)
    tenure = h["tenure"]
    dep = allocate(h["fin"], h["asset"], tenure, rank, DEPOSIT, DEP_Q)
    savings = allocate(h["fin"], h["asset"] - dep, tenure, rank, np.subtract(FIN, DEPOSIT), FIN_Q - DEP_Q)
    return {**h, "fin": np.minimum(dep + savings, h["asset"]), "survey_deposit": dep}


def normal_demand(h, year=None):
    """집값 지수 1에서 세입자가 살 수 있는 주택 비율의 합. 가격 정답과 당해 연도 변화는 쓰지 않는다."""
    outside = ()
    if year is not None:
        from variables import lending, rate
        outside = (rate, lending)  # 기존 달력의 시작 시점인 전년 11월
    w = lab.build(h, 1, None, None, None, year=year, outside=outside)
    totals = []
    for k in range(2):
        i = np.flatnonzero((w.region == k) & (w.tenure != OWN))
        stock = np.sort(w.value[(w.region == k) & (w.tenure == OWN)])
        power, debt = housing.purchase_budget(w, i, k)
        top = housing.reach(w, power, w.income[i], debt, k, w.first[i])
        totals.append(np.searchsorted(stock, top, side="right").sum() / len(stock))
    return np.array(totals)


def loan_homes(h, align=True):
    """가구 자료를 바꿔도 평상시 유효 매수 수요는 기존 모형과 같도록 맞춘다(추정)."""
    adjusted = loans.split(survey_homes(h))
    if align:
        adjusted["search_scale"] = normal_demand(h) / normal_demand(adjusted)
    return adjusted


def net_assets(w):
    """자가·임대 주택을 각각 한 번 평가하고 임대인의 보증금 반환 채무를 뺀다."""
    t = np.flatnonzero(w.lord >= 0)
    units = np.bincount(w.lord[t], weights=w.unit_value[t] * w.price[w.region[t]], minlength=w.n)
    return (w.cash + stocks.value(w) + w.deposit + w.value * w.price[w.region]
            + units - w.lease - w.debt)


def path(h, seed, method, rate):
    snapshots = {}
    def observe(w):
        if w.month == 0:
            w.renewed = np.zeros(w.n, bool)
            w.renewal_loans, w.refunds = np.zeros(w.n), np.zeros(w.n)
            if hasattr(w, "jeonse_loan"):
                w.renewal_paid = np.zeros(w.n)
            snapshots[0] = (w.tenure == JEONSE, w.rank == 0, w.region == SEOUL, w.units > 0)
        elif w.month in MONTHS:
            # 원 단위로 반올림한다. 별도로 지불한 보유세 차이도 한 번만 차감한다.
            extra, _ = lab.estate.pay(w)
            balance = np.round(w.month_balance - (0 if extra is None else extra), 4)
            snapshots[w.month] = dict(renewed=w.renewed.copy(), balance=balance, late=w.late > 0,
                                      loan=w.renewal_loans.copy(), refund=w.refunds.copy(), worth=net_assets(w))
            if hasattr(w, "contract_terms"):
                snapshots[w.month].update(interest=w.billed_interest.copy(), principal=w.billed_principal.copy())
            if hasattr(w, "jeonse_loan"):
                snapshots[w.month].update(
                    lease=w.jeonse_loan.copy(), mortgage=w.mortgage.copy(), credit=w.credit.copy(),
                    other=w.other_loan.copy(), total=w.debt.copy(), spent=w.spent.copy(),
                    paid=w.renewal_paid.copy(), retained=w.refunds - w.renewal_paid,
                    purchase_paid=w.lease_paid - w.renewal_paid)
    c = dict(lab.BASE, rate=rate, auto=False)
    if method in ("aligned_mix", "terms_mix"):
        method = "mix"
    if method not in ("legacy", "survey", "aligned", "split", "terms"):
        c.update(rent_area="seoul", rent_switch=.078, rent_method=method)
    result = lab.world(h, seed, c, observe=observe)
    return snapshots, result.get("contracts", 0), result.get("first_rents", 0.)


def paired(b, p, mask):
    n = int(mask.sum())
    if not n:
        return None
    x, y = b["balance"][mask], p["balance"][mask]
    count = lambda a: int(a.sum())
    entered, exited = count((x >= 0) & (y < 0)), count((x < 0) & (y >= 0))
    assert count(y < 0) - count(x < 0) == entered - exited
    detail = {}
    if "interest" in p:
        detail["interest0"] = float(b["interest"][mask].mean())
        detail["interest1"] = float(p["interest"][mask].mean())
        detail["interest_diff"] = detail["interest1"] - detail["interest0"]
        detail["principal"] = float(p["principal"][mask].mean())
    if "lease" in p:
        for name in ("lease", "mortgage", "credit", "other", "total", "paid", "retained", "purchase_paid"):
            detail[name] = float(p[name][mask].mean())
        detail["consumption"] = float((p["spent"][mask] - b["spent"][mask]).mean())
    return dict(n=n, entered=entered, exited=exited, baseline=count(x < 0), policy=count(y < 0),
                share=100 * entered / n, balance=float((y-x).mean()),
                late0=count(b["late"][mask]), late1=count(p["late"][mask]),
                changed=count(b["renewed"][mask] != p["renewed"][mask]),
                worth=float((p["worth"][mask]-b["worth"][mask]).mean()),
                loan=float(p["loan"][mask].mean()), refund=float(p["refund"][mask].mean()), **detail)


def compare(h, seed, method):
    b, contracts, rents = path(h, seed, method, lab.BASE["rate"])
    p, _, _ = path(h, seed, method, lab.BASE["rate"] + 1)
    tenant, low, seoul, landlord = b[0]
    out = {}
    for m in MONTHS:
        renewed = b[m]["renewed"]
        groups = dict(low=tenant & low & renewed, other=tenant & low & ~renewed,
                      all=tenant & renewed, seoul=tenant & seoul & renewed,
                      lowSeoul=tenant & low & seoul & renewed, landlord=landlord)
        out[m] = {k: paired(b[m], p[m], mask) for k, mask in groups.items()}
    return out, contracts, rents


def summarize(runs):
    out = {}
    for m, groups in runs[0][0].items():
        out[m] = {}
        for key in groups:
            rows = [r[m][key] for r, _, _ in runs if r[m][key] is not None]
            if not rows:
                out[m][key] = None
                continue
            out[m][key] = {k: lab.band(np.array([v[k] for v in rows])) for k in rows[0]}
            out[m][key]["seeds"] = len(rows)
    n = sum(r[1] for r in runs)
    out["rent"] = sum(r[2] for r in runs) / n if n else None
    return out


def main():
    homes = load()
    survey = survey_homes(homes)
    import argparse
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--terms-only", action="store_true", help="대출 계약 두 조건만 다시 계산")
    group.add_argument("--loans-only", action="store_true", help="기존 비교표를 유지하고 대출 분리 세 조건만 다시 계산")
    args = parser.parse_args()
    dest = Path(__file__).resolve().parents[1] / "web" / "renewal_risk.json"
    report = json.loads(dest.read_text(encoding="utf8")) if args.loans_only or args.terms_only else {}
    split, aligned = loans.split(survey), loan_homes(homes)
    choices = {"legacy": homes, "split": split, "aligned": aligned, "aligned_mix": aligned}
    terms = dict(aligned, contract_terms=np.array(True))
    choices.update(terms=terms, terms_mix=terms)
    methods = TERM_METHODS if args.terms_only else LOAN_METHODS if args.loans_only else METHODS + LOAN_METHODS + TERM_METHODS
    with Pool(2) as pool:
        for method in methods:
            h = choices.get(method, survey)
            result = summarize(pool.starmap(compare, [(h, seed, method) for seed in lab.SEEDS]))
            report[method] = result
            print(method, "월세", result["rent"], "하위 갱신", result[24]["low"], flush=True)
    dest.write_text(json.dumps(report, allow_nan=False, separators=(",", ":")) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
