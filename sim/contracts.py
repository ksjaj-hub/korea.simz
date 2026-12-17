"""대출 계약 실험 전용. 금리·비중은 연%·%, 기간은 월. 자료 및 추정은 docs/contracts.md."""
import csv
from functools import lru_cache
from pathlib import Path

import numpy as np
from base import dice
from loans import LONG, SHORT

DATA = Path(__file__).resolve().parents[1] / "data" / "api"
LEASE = 24
RESET = 6  # 금융위 변동형 주담대 예시. 전세·신용에도 적용하는 것은 추정.


@lru_cache(maxsize=1)
def rates():
    with (DATA / "ecos_base_rate.csv").open(encoding="utf-8-sig") as f:
        base = {int(r["TIME"]): float(r["DATA_VALUE"]) for r in csv.DictReader(f)}
    out = {}
    with (DATA / "ecos_contract_rates.csv").open(encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            ym = int(row.pop("ym"))
            if ym in out:
                raise ValueError(f"금리 자료 중복 {ym}")
            out[ym] = dict(base=base[ym], **{k: float(v) for k, v in row.items() if v})
    return out


def setup(w):
    # 빈 계열은 그 달의 가계 전체 또는 신규 비중으로 대체한다. 미래 관측치는 쓰지 않는다.
    w.asof = (w.year - 1) * 100 + 9 if w.year else 202610
    q = w.quotes = rates()[w.asof]
    fixed = q.get("fixed_any", q["new_fixed_any"])
    home = q.get("fixed_home", fixed)
    total, secured = w.debt.sum(), w.mortgage.sum()
    rest = (total * fixed - secured * home) / (total - secured) if total > secured else fixed
    w.rest_fixed = float(np.clip(rest, 0, 100))
    w.home_fixed = dice(7, 0, 253, w.ids) < home / 100
    w.lease_fixed = dice(7, 0, 254, w.ids) < w.rest_fixed / 100
    w.credit_fixed = dice(7, 0, 255, w.ids) < w.rest_fixed / 100
    avg = q.get("home", q["household"])
    w.home_coupon = np.where(w.home_fixed, q.get("home_fixed", avg), q.get("home_float", avg))
    w.credit_coupon = np.full(w.n, q.get("credit", q["household"]))
    w.lease_coupon = np.full(w.n, q.get("lease", q["household"]))
    # 균등한 신규 대출과 원금 균등상환을 가정한 잔액 가중 잔여기간 분포(추정).
    w.home_left = 1 + (LONG * np.sqrt(dice(7, 0, 256, w.ids))).astype(int)
    w.credit_left = 1 + (SHORT * np.sqrt(dice(7, 0, 257, w.ids))).astype(int)
    # estate.setup에서 보증금 경과 기간에 쓴 추첨을 재사용한다.
    w.lease_due = LEASE - (LEASE * dice(7, 0, 143, w.ids)).astype(int)
    w.home_shift = np.zeros(w.n)
    w.credit_shift = np.zeros(w.n)
    w.lease_shift = np.zeros(w.n)
    update_offer(w)


def update_offer(w):
    # 기준금리 변화만큼 신규·재산정 금리가 움직인다고 추정한다.
    w.offer = w.quotes["new_home"] + w.rate - w.quotes["base"]


def new_home(w, i):
    q = w.quotes
    w.home_fixed[i] = dice(w.seed, w.month, 258, i) < q.get("new_fixed_home", q["new_fixed_any"]) / 100
    kind = "new_home_fixed" if w.home_fixed[i] else "new_home_float"
    w.home_coupon[i] = q.get(kind, q["new_home"])
    w.home_shift[i] = w.rate - q["base"]
    w.home_left[i] = LONG


def new_lease(w, i):
    w.lease_due[i] = w.month + LEASE
    w.lease_renewing[i] = False


def step(w):
    update_offer(w)
    q = w.quotes
    delta = w.rate - q["base"]
    # 첫 달부터 원금을 낸다. 다음 재산정은 계약 후 6개월이 지난 시점.
    w.home_shift[~w.home_fixed & (w.home_left % RESET == 0)] = delta
    w.credit_shift[~w.credit_fixed & (w.credit_left % RESET == 0)] = delta
    left = w.lease_due - w.month
    w.lease_shift[~w.lease_fixed & (left % RESET == 0)] = delta
    # 반환액은 estate.step에서 먼저 상환한다. 남은 보증금 담보 잔액만 연장한다.
    w.lease_renewing = left == 0
    due = np.flatnonzero(w.lease_renewing)
    w.lease_fixed[due] = dice(w.seed, w.month, 259, due) < q["new_fixed_any"] / 100
    w.lease_coupon[due] = q.get("new_lease", q["new_household"])
    w.lease_shift[due] = delta
    w.lease_due[due] += LEASE


def rate_part(w):
    return (w.mortgage * w.home_shift + w.credit * w.credit_shift
            + w.jeonse_loan * w.lease_shift + w.other_loan * (w.rate - w.quotes["base"])) / 1200


def interest(w, i=slice(None)):
    return (w.mortgage[i] * (w.home_coupon[i] + w.home_shift[i])
            + w.credit[i] * (w.credit_coupon[i] + w.credit_shift[i])
            + w.jeonse_loan[i] * (w.lease_coupon[i] + w.lease_shift[i])
            + w.other_loan[i] * (w.quotes["household"] + w.rate - w.quotes["base"])) / 1200
