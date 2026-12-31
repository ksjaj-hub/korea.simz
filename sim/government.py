"""정부: 세금을 걷고, 지원금을 주고, 물건을 사고(정부 소비), 모자라면 빚을 낸다.

Policy.welfare = "off"이고 spend = "off"이면 v5와 똑같이 움직인다(실업급여·생계급여·쿠폰만 따로 주고, 정부 소비는 없다).
- 복지(K2, welfare.py): 연금·수당·장려금 같은 규칙 지원금과 그 밖 공적이전을 일자리와 상관없이 매달 준다. 생계급여는 그 달 소득을 보고 채운다.
- 정부 소비(K2): 2023년 명목 GDP에서 민간소비 49%, 정부소비 19%, 투자·순수출 32% (국회예산정책처 「2024 대한민국 경제」, 한국은행 국민계정) B.
  회사 매출 = 49% 가계 소비 + 19% 정부 소비 + 32% 그 밖(투자·수출, K5 전까지는 고정, D). 정부 소비는 처음 가계 소비의 19/49로 시작한다.
- 나라 살림: 정책 때문에 세수나 복지 지출이 달라진 만큼을 budget이 정한 대로 처리한다. save는 빚으로(정부 소비는 그대로),
  spend는 다음 달 정부 소비를 그만큼 늘리거나 줄인다. 쌓인 빚(또는 흑자)에는 기준금리만큼 이자가 붙는다.
- v45: 소득세·보험료·부가세·법인세·거래세 차이는 실제로 국고에 들어오는 달에 센다(tax_flow.py, 열린재정 월별 국세수입).
"""
import numpy as np
import basket, carbon, law, tax_flow, welfare
from base import Policy, pick

FLOOR = np.array([82.1, 134.4, 171.5, 207.8])                    # 생계급여 월 기준 (2026년, 1~4인)
HOME, GOV = 0.49, 0.19                                           # 명목 GDP 중 민간소비, 정부소비 몫 (2023년, B)
SLUMP, SLUMP_V45 = 0.005, 0.02                                   # 불황 쿠폰이 나오는 문턱: 소비가 평소보다 이만큼 넘게 줄 때 (D). v48부터 소비가 덜 흔들려 2%로는 쿠폰이 한 번도 안 나온다


def setup(w):
    tax_flow.setup(w)
    w.people = np.array([1, 2, 3, 4])[w.size]
    w.floor = FLOOR[w.size]


def start(w):
    """첫 달 전에: 정부 소비와 평소 나라 살림(세금 - 지원금 - 정부 소비)을 정한다. 평소만큼은 빚으로 세지 않는다."""
    w.g0 = GOV / HOME * w.total if w.policy.spend != "off" else 0.0
    w.gov, w.gov_level, w.gap = w.g0, 1.0, 0.0
    w.flow0 = 0.0
    if w.policy.welfare != "off" or w.policy.spend != "off":
        working = ~(w.works & (w.firm < 0))
        grant0 = (w.grant0 + w.other).sum() if w.policy.welfare != "off" else 0.0
        w.flow0 = (w.pay / 12 * working * w.tax_rate0).sum() - grant0 - w.g0
        if w.policy.labor != "off":                              # 회사가 내는 사회보험료 (K3)
            w.flow0 += (w.pay / 12 * working * w.wage_frac * w.employer0).sum()


def aid(w):
    """첫 달에 한 번 주는 지원금 (집마다 만원). 쿠폰처럼 일부만 새 소비가 된다."""
    p = w.policy
    if not p.aid or w.month != 1:
        return np.zeros(w.n)
    old = w.old65 if hasattr(w, "old65") else (w.age == 3).astype(int)
    kids = w.kids + getattr(w, "kid9", 0)
    who = dict(all=w.people, low70=w.people * (np.argsort(np.argsort(w.income, kind="stable")) < 0.7 * w.n), kids=kids, old=old)[p.aid_who]
    return p.aid * who


def step(w):
    p = w.policy
    tax = w.earn * w.tax_rate                                    # 세금·보험료 비율은 tax.py가 집마다 정한다
    help_ = np.zeros(w.n)
    if p.benefit:                                                # 실업급여: 소득의 60%, 하루 최대 6만8100원, 6개월로 단순화
        help_ = np.where(w.jobless & (w.off <= 6), np.minimum(w.pay / 12 * 0.6, (law.JOBLESS if law.on(p) else 6.81) * 30), 0)
    if p.welfare == "off":
        poor = w.jobless & (w.cash < 1000)                       # 생계급여: 일도 저축도 없는 집의 소득을 최저선까지 채운다
        help_ = np.where(poor, np.maximum(help_, w.floor), help_)
        extra = 0.0
    else:
        top = welfare.top_up(w, w.earn, w.grant, p, help_)       # 생계급여: 이번 달 소득인정액이 모자란 만큼
        extra = 0.0                                              # 기준 제도(w.ref, 없으면 2026년)와 비교한 복지 지출 변화
        r = w.ref or Policy()
        if (p.law, p.basic, p.child, p.eitc, p.floor) != (r.law, r.basic, r.child, r.eitc, r.floor):
            extra = (w.grant - w.grant_ref).sum() + top.sum() - welfare.top_up(w, w.earn, w.grant_ref, r, help_, w.counted_ref).sum()
        help_ = help_ + w.grant + w.other + top
        w.top = top
    w.coupon = np.zeros(w.n)
    if p.coupon and w.month % 3 == 0 and w.demand < w.normal + w.law_dip - pick(w, SLUMP, SLUMP_V45):
        w.coupon = p.coupon * w.people
    w.coupon = w.coupon + aid(w)
    help_ = help_ + w.coupon
    ev = basket.voucher(w)                                       # 에너지바우처를 바꾼 차이 (v25)
    cb = carbon.back(w)                                          # 탄소배당 (v31)
    help_ = help_ + ev + cb
    w.net = w.earn - tax + help_
    w.spent_help = float(help_.sum())
    if p.welfare == "off" and p.spend == "off":
        w.treasury += tax.sum() - help_.sum()
        return
    # 정책 때문에 달라진 나라 살림: 세수 변화 - 복지 지출 변화 - 쿠폰·지원금
    inc = float((tax - w.earn * w.tax_rate0).sum())             # 정책으로 달라진 소득세·보험료 (이번 달 소득분)
    inc_ref = float((tax - w.earn * w.tax_rate_ref).sum())      # 그중 기준 제도와 다른 몫 (v56)
    if p.labor != "off":                                         # 회사가 내는 사회보험료 (K3)
        boss = w.earn * w.wage_frac
        tax = tax + boss * w.employer
        inc += float((boss * (w.employer - w.employer0)).sum())
        inc_ref += float((boss * (w.employer - w.employer_ref)).sum())
    corp = (getattr(w, "corp_extra", 0.0), getattr(w, "corp_gap", 0.0))
    deal_ = (getattr(w, "deal_extra", 0.0), getattr(w, "deal_gap", 0.0))
    paid, paid_gap = tax_flow.month(w, inc, inc_ref, getattr(w, "vat_extra", 0.0), corp, deal_)   # 이번 달 국고에 들어오는 몫 (v45)
    w.gap = paid_gap - extra - w.coupon.sum() - float(np.sum(ev)) - float(np.sum(cb))   # 탄소배당(v31)도. 부가세 변화(K5)는 지난달 소비에서
    w.gap += getattr(w, "hold_gap", 0.0) + getattr(w, "stx_gap", 0.0) + getattr(w, "fuel_gap", 0.0) + getattr(w, "shop_gap", 0.0) + getattr(w, "div_gap", 0.0) + getattr(w, "co2_gap", 0.0)   # 탄소세·경매 수입(v31)도. 배당소득세(v24, 더 걷으면 +)도. 거래세(v22)도. 자영업 이자 지원(v21)도. 유류세(v17)도. 법인세율·보유세 법을 바꿔 달라진 몫(v13·v14, 지난달에 정해진 것). 법인세율을 바꿔 달라진 법인세(v13, 지난달에 정해진 것). 경기로 달라진 몫은 살림에만
    w.treasury += w.treasury * w.rate / 1200                     # 쌓인 빚·흑자의 이자 (기준금리로 단순화, D)
    w.treasury += tax.sum() - inc + paid - help_.sum() - w.gov - w.flow0 + getattr(w, "hold_extra", 0.0) + getattr(w, "stx_extra", 0.0) + getattr(w, "fuel_extra", 0.0) + getattr(w, "shop_extra", 0.0) + getattr(w, "div_extra", 0.0) + getattr(w, "co2_extra", 0.0)
    if w.g0:
        w.gov = w.g0 + (w.gap if p.budget == "spend" else 0.0)  # 다음 달 정부 소비
        w.gov_level = w.gov / w.g0
