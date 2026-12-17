"""대출 분리 실험. 단위는 만 원, 기간은 월. 기존 가구는 장부를 추가하지 않는다."""
import numpy as np
from base import OWN, JEONSE, dice

# 가계금융복지조사 2026 부채 유형별 평균(자가, 전세, 기타), 자료와 추정 범위는 docs/loans.md.
FINANCIAL = np.array([8539., 8485., 3341.])
SECURED = np.array([7404., 6813., 2114.])
CREDIT = np.array([823., 1353., 852.])
CREDIT_HOLDERS = .195  # 가금복 2026 표 3-2, 전체 가구 중 신용대출 보유 비율
CREDIT_MEAN = 901.     # 표 3-8, 미보유 포함 전체 가구 평균
LONG = 360  # 기존 모형의 30년
SHORT = 60  # 금융위 신용대출 DSR 산정만기 5년. 실제 월 상환 속도에 쓰는 것은 추정.


def credit_balances(k, amount):
    """기존 차입자 중 보유자를 고정하고 거주 형태별 신용 잔액 비중을 맞춘다(개별 배분은 추정)."""
    eligible = np.flatnonzero(amount > 0)
    n = round(len(k) * CREDIT_HOLDERS)
    # 전체 시드에서 같은 가구를 선택한다. 7은 기존 초기화 시드, 252는 다른 추첨과 독립된 번호다.
    selected = eligible[np.argsort(dice(7, 0, 252, eligible), kind="stable")[:n]]
    weights = np.bincount(k, minlength=3) * CREDIT
    targets = len(k) * CREDIT_MEAN * weights / weights.sum()
    capacity = np.bincount(k[selected], weights=amount[selected], minlength=3)
    if len(selected) != n or np.any(targets > capacity):
        raise ValueError("차입 가구의 총부채 안에서 신용대출 보유율과 잔액을 맞출 수 없습니다")
    ratio = np.divide(targets, capacity, out=np.zeros_like(targets), where=capacity > 0)
    credit = np.zeros_like(amount, dtype=float)
    credit[selected] = amount[selected] * ratio[k[selected]]
    return credit


def split(h):
    """초기 총액을 보존한다. 담보대출을 전부 주택 관련 대출로 볼 수 없어 기타도 둔다."""
    k, amount = h["tenure"], h["debt"]
    credit = credit_balances(k, amount)
    secured = (amount - credit) * (SECURED / (FINANCIAL - CREDIT))[k]
    deposit = h["survey_deposit"]
    lease = np.where(k == JEONSE, np.minimum(secured, deposit), 0.)
    mortgage = np.where(k == OWN, secured, 0.)
    return dict(h, jeonse_loan=lease, mortgage=mortgage, credit=credit,
                other_loan=amount-lease-mortgage-credit, lease_paid=np.zeros_like(amount))


def principal(w, i=slice(None)):
    # 전세대출은 이자만 내다가 반환 시 정산. 나머지는 기존 방식처럼 남은 원금의 일정 몫.
    if hasattr(w, "contract_terms"):
        return (w.mortgage[i] / np.maximum(1, w.home_left[i])
                + w.credit[i] / np.maximum(1, w.credit_left[i]) + w.other_loan[i] / LONG)
    return (w.mortgage[i] + w.other_loan[i]) / LONG + w.credit[i] / SHORT


def amortize(w, unpaid):
    if hasattr(w, "contract_terms"):
        for balance, left in ((w.mortgage, w.home_left), (w.credit, w.credit_left)):
            balance -= balance / np.maximum(1, left)
            left -= left > 0
    else:
        w.mortgage -= w.mortgage / LONG
        w.credit -= w.credit / SHORT
    w.other_loan -= w.other_loan / LONG
    w.other_loan += unpaid
    w.debt = w.jeonse_loan + w.mortgage + w.credit + w.other_loan


def restructure(w, who, keep):
    scale = keep / w.debt[who]  # 채무조정 대상은 잔액이 양수인 가구만
    for part in (w.jeonse_loan, w.mortgage, w.credit, w.other_loan):
        part[who] *= scale


def settle(w, i, refund):
    """총 반환액을 현금에 반영한 뒤 전세대출 상환액만큼 현금·빚·은행 순대출을 함께 차감."""
    paid = np.minimum(refund, w.jeonse_loan[i])
    w.jeonse_loan[i] -= paid
    w.lease_paid[i] += paid
    w.cash[i] -= paid
    w.debt[i] -= paid
    w.bank_flow -= np.sum(paid)


def purchase(w, i, deposit, loan):
    """일반 매수와 임대 주택 매수 양쪽에 같은 정산 규칙을 쓴다."""
    settle(w, i, deposit)
    w.mortgage[i] += loan
    if loan > 0 and hasattr(w, "contract_terms"):
        import contracts
        contracts.new_home(w, i)


def sale(w, i, price):
    """집을 판 돈으로 그 집의 담보대출을 먼저 상환한다. 부족분은 무담보 잔액으로 남긴다."""
    if not hasattr(w, "mortgage"):
        return min(w.debt[i], price)
    paid = min(w.mortgage[i], price)
    w.other_loan[i] += w.mortgage[i] - paid
    w.mortgage[i] = 0.
    return paid


def principal_factor(rate):
    """원금 균등상환 1년차의 월평균 납부액 1로 빌릴 수 있는 금액. rate는 월 이율."""
    average_balance = 1 - (12 - 1) / (2 * LONG)  # 첫 12회 납부 직전 잔액 비율의 평균
    return 1 / (1 / LONG + rate * average_balance)


def income_limit(w, income, debt, k):
    rate = (getattr(w, "offer", w.loan_rate) + w.policy.stress[k]) / 1200
    budget = income / 12 * w.policy.dsr[k]
    if hasattr(w, "contract_terms") and hasattr(w, "buy_count"):
        return budget * principal_factor(rate) - debt
    return budget * (1 - (1 + rate) ** -LONG) / rate - debt if rate else budget * LONG - debt


def buyer_debt(w, i, k):
    """주택 구입과 동시에 갚는 전세대출은 제외한다. 신용 원리금은 주담대 한도와 같은 단위로 환산."""
    remaining = w.debt[i] - w.jeonse_loan[i]
    if w.year is not None and w.year < 2022:
        return remaining
    rate = (getattr(w, "offer", w.loan_rate) + w.policy.stress[k]) / 1200
    if hasattr(w, "contract_terms") and hasattr(w, "buy_count"):
        annuity = principal_factor(rate)
    else:
        annuity = (1 - (1 + rate) ** -LONG) / rate if rate else LONG
    credit_rate = w.credit_coupon[i] + w.credit_shift[i] if hasattr(w, "contract_terms") else w.loan_rate
    service = w.credit[i] * (1 / SHORT + credit_rate / 1200)
    return remaining - w.credit[i] + service * annuity
