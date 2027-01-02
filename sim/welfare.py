"""복지·지원금(K2): 2026년 제도 규칙으로 집마다 공적 지원금을 계산하고, 정부가 매달 준다.

Policy.welfare가 "off"면 v5처럼 공적이전이 소득 안에 섞여 일하는 집만 받는다(실업급여·생계급여만 따로).
"2026"이면 소득을 시장소득(근로·사업·재산·사적이전)과 공적이전으로 나누고, 공적이전은 일자리와 상관없이 정부가 준다.
- 규칙으로 계산하는 제도: 국민연금 노령연금, 기초연금, 아동수당, 부모급여, 근로·자녀장려금, 주거급여, 생계급여(매달), 실업급여(government.py)
- 그 밖 공적이전(유족·장애연금, 공무원·군인·사학연금, 장애인연금, 보훈 등): 조사의 공적이전에서 위 제도(2026년 규칙)를 뺀 나머지를 그대로 준다.
  그래서 2026년 제도 그대로면 집마다 받는 돈이 조사와 같고(규칙이 조사보다 많이 주는 집만 그만큼 더 받는다), 제도를 바꾼 만큼만 달라진다.
금액은 만원. 연은 /년, 월은 /월.

출처
- 기초연금 기준연금액 34.97만/월, 선정기준액 단독 247만·부부 395.2만 (복지부 2026 고시, 보도 2026-02-11) A. 부부 둘 다 받으면 20%씩 감액 A
  2025년 말 수급자 706.6만 명, 65세 이상 1,081.8만 명, 총지급 24.9조 (보도) A. 2026년 예산 대상 779만 명 (2026 예산안) A
- 국민연금 노령연금 수급자 644만 명 (2025년 말, 국민연금공단 '숫자로 보는 국민연금') A, 평균 월 67.99만 (2025-07, 공단 통계 보도) A
- 아동수당 9세 미만 월 10만(수도권), 비수도권 10.5만, 인구감소지역 11~12만 (2026-04 확대) A, 4월 대상 255만 명 A
- 부모급여 0세 월 100만, 1세 50만 (복지로 2026) A
- 근로장려금 2025년 귀속(2026년 지급) 최대 단독 165, 홑벌이 285, 맞벌이 330만, 총소득 2,200/3,200/4,400만 미만, 재산 2.4억 미만 A(조세특례제한법 제100조의5)
  자녀장려금 총소득 7,000만 미만, 자녀 1인당 최대 100만 A
- 생계급여 기준중위소득 32%, 주거급여 48% (2026) A. 주거급여 기준임대료 서울 1인 36.9만 등 (2026 국토부 고시 옮긴 글) B
- 생계급여 소득인정액(v15): 근로·사업소득 30% 공제, 주거용 재산 월 1.04%(한도 서울 1.72억, 광역 1.46억 등), 일반 4.17%, 금융 6.26%(생활준비금 500만),
  기본재산액 서울 9,900만·경기 8,000만·광역 7,700만·그 밖 5,300만 (2026년 국민기초생활보장사업안내, 찾기 쉬운 생활법령·지자체 안내) A/B.
  아동수당·부모급여·근로장려금·주거급여는 소득에서 뺀다 A
- 재산의 소득환산: 기초연금 연 4%, 기본재산 대도시 1.35억·그 밖 0.85억, 금융재산 2천만 공제 A(단순화). 생계·주거급여 주거용 재산 월 1.04% A, 기본재산 서울 9,900만·그 밖 6,900만 B
"""
import numpy as np
from base import FORTY, OLD, SEOUL, OWN, dice, fixed, start
import law, tax

MEDIAN = np.array([256.4238, 419.9292, 535.9036, 649.4738])     # 2026년 기준중위소득 월 (1~4인)
# 아래 둘은 실제 수급자·지출에 맞춘 값이다 (C, fit()으로 다시 찾는다). 가상 가구의 소득이 사람 단위 행정 자료와 달라서 필요하다
OWN_INCOME = 0.8565                                            # 노인 가구 시장소득 중 기초연금 소득인정액에 들어가는 몫 (자녀 소득이 섞여 있고, 60~64세가 더 번다). 수급률 65.3%(2025)에 맞춤
TAKE = 0.6672                                                 # 근로·자녀장려금을 받는 몫(신청·심사). 연간 약 5.4조(2024년 귀속 정기 3.01조 + 반기 약 2.4조 어림)에 맞춤
OWN_V56, TAKE_V56 = 0.8502, 0.6516                             # Policy.wealth를 끄면 쓰는 v56까지의 값 (v57)
TAKES, OWN_V60 = (0.8672, 0.6146, 0.7380, 0.9481), 0.8530              # v61: 신청해서 받는 몫을 단독·홑벌이·맞벌이 근로장려금과 자녀장려금으로 나눔 (C, fit()). 2025년 귀속 가구 수(단독 269만, 홑벌이 101만,
                                                               # 맞벌이 26만, 자녀 79만)의 비율에 맞추고, 가구 수 합(474만)과 지급액 합(5.23조)이 같은 비율로 어긋나게 함께 낮췄다
CREDIT, CREDIT_KRW = (269, 101, 26, 79), 5.23                  # 2025년 귀속 (국세청 2026-08. 정기 단독 143·홑 46·맞 15, 반기 126·55·11, 자녀 66 + 13. 5조 2,335억) A
OWN_V6, TAKE_V6 = 1.064, 0.6079                                # 노동(K3)을 끄면 쓰는 v6 값
ASSET_SEEN = 1.0                                               # v14 방식(calib off, 주거급여)에서 재산 환산을 다 본다. v14는 재산을 0으로 봐도 생계급여 가구가 실제보다 적었다(112만 < 133.8만): 아동수당·장려금을 소득으로 세고 근로소득 공제가 없어서
# v15(Policy.calib): 생계·주거급여 소득인정액을 법대로. 2026년 국민기초생활보장사업안내(찾기 쉬운 생활법령 정리)·지자체 안내 A/B
WORK_CUT = 0.3                                                 # 근로·사업소득 30% 공제 A (청년·노인·학생 추가 공제는 뺌)
HOME_CAP = (17200, 13500)                                      # 주거용 재산 한도: 서울 1.72억, 그 외는 경기 1.51억·광역 1.46억(세종 예시 A)·그 밖 1.1억을 가구 수로 섞은 어림 (B)
ASSET_BASE = (9900, 6900)                                      # 기본재산액: 서울 9,900만, 그 외는 경기 8,000만·광역 7,700만·그 밖 5,300만을 섞은 어림 (B)
RATE_HOME, RATE_GENERAL, RATE_FIN = 0.0104, 0.0417, 0.0626     # 재산의 소득환산율 (월) A
FIN_KEEP = 500                                                 # 금융재산 생활준비금 공제 A
OFFICIAL = 0.69                                                # 공시가격 / 시세
OLD_PEOPLE = 1000                                              # 가구주 60세 이상 집에 사는 65세 이상 (만 명). 2025년 말 1,081.8만 중 약 8%는 젊은 가구주 집에 산다고 봄 (D)
SPOUSE = 0.75                                                  # 2인 이상 노인 가구에서 배우자도 65세 이상일 확률 (D)
NPS_PEOPLE, NPS_PAY = 644, 67.99                               # 노령연금 수급자 (만 명), 평균 월액
BIRTHS = np.array([25.4, 23.8, 23.0, 24.9, 26.1, 27.2, 30.3, 32.7, 35.8])   # 0~8세가 태어난 해(2025~2017)의 출생아 (만 명, 인구동향) A
KIDS9 = 255                                                    # 9세 미만 아동 (만 명)
RENT_BASE = np.array([[36.9, 41.4, 49.2, 57.1], [24.2, 27.1, 32.5, 37.1]])   # 주거급여 기준임대료 (서울, 그 외=2~4급지 평균) 1~4인
EITC = dict(single=(400, 900, 2200, 165), one=(700, 1400, 3200, 285), dual=(800, 1700, 4400, 330))   # 점증 끝, 평탄 끝, 소득 상한, 최대액


def setup(w):
    """소득을 시장소득과 공적이전으로 나누고, 사람(65세 이상, 9세 미만 아이, 연금 수급자)을 정한다. 세금(tax.setup)보다 먼저 부른다."""
    if w.policy.welfare == "off":
        return
    q = np.empty(w.n, int)
    q[np.argsort(w.income, kind="stable")] = np.arange(w.n) * 5 // w.n
    pub = w.share[:, 3] if hasattr(w, "share") else tax.SHARE[q, 3]    # 노동(K3)을 켜면 집마다 몫이 다르다
    w.pub_survey = w.income * pub / 12                         # 조사의 공적이전 (월)
    w.market0 = w.income * (1 - pub)                           # 시장소득 (연)
    w.market = w.market0 + getattr(w, "wage_extra", 0)         # 최저임금으로 오른 근로소득 포함
    people = np.array([1, 2, 3, 4])[w.size]
    # 65세 이상: 가구주 60세 이상 집 중 시장소득이 낮은 쪽(잡음 섞어서)부터 가구주가 65세 이상이라고 본다. 60~64세가 더 많이 일하기 때문 (D).
    # 전체 인원이 OLD_PEOPLE이 될 때까지 늘린다
    u1, u2 = dice(7, 0, 150, w.ids), dice(7, 0, 151, w.ids)
    score = np.argsort(np.argsort(w.market, kind="stable")) / w.n + 0.5 * u1
    score = np.where(w.age == OLD, score, np.inf)
    order = np.argsort(score, kind="stable")
    add = (1 + ((people >= 2) & (u2 < SPOUSE)))[order]
    k = np.searchsorted(np.cumsum(add) * w.scale, OLD_PEOPLE)
    head = np.zeros(w.n, bool)
    head[order[:k + 1]] = True
    old = head.astype(int) + (head & (people >= 2) & (u2 < SPOUSE))
    w.old65 = old.astype(int)
    # 국민연금 노령연금: 65세 이상 한 사람마다 같은 확률로 받는다. 금액은 시장소득 순위가 높을수록 많게 (평균은 실제 평균) (D)
    share = NPS_PEOPLE / (w.old65.sum() * w.scale)
    got = (dice(7, 0, 152, w.ids) < share).astype(int) + ((w.old65 == 2) & (dice(7, 0, 153, w.ids) < share))
    got = np.minimum(got, w.old65)
    pct = np.argsort(np.argsort(w.market, kind="stable")) / w.n
    tilt = 0.4 + 1.2 * pct
    w.nps = got * NPS_PAY * tilt / np.average(tilt, weights=got)  # 월
    w.nps_people = got
    # 9세 미만 아이: 39세 이하·40대 3인 이상 집에 (3인 1명, 4인 이상 2명까지) 전체가 KIDS9가 되게
    can = np.where(w.age <= FORTY, np.array([0, 0, 1, 2])[w.size], 0)
    u3 = dice(7, 0, 154, w.ids)
    w.kid9 = kids(w, can, u3, KIDS9)
    w.kid_can = can, u3                                        # 아동수당 나이가 오르면 같은 순서로 더 뽑는다 (v56)
    cum = np.cumsum(BIRTHS) / BIRTHS.sum()                     # 나이는 그해 출생아 수에 비례
    a1, a2 = (np.searchsorted(cum, dice(7, 0, 155 + j, w.ids)) for j in range(2))
    first, second = (w.kid9 >= 1), (w.kid9 >= 2)
    w.baby0 = (first & (a1 == 0)).astype(int) + (second & (a2 == 0))  # 0세
    w.baby1 = (first & (a1 == 1)).astype(int) + (second & (a2 == 1))  # 1세
    w.wage_y, w.wage2_y, w.biz_y, w.dual, _, _ = tax.split(w)
    w.wage_y = w.wage_y + w.wage2_y
    real = w.asset - w.fin
    w.gross_asset = real * OFFICIAL + w.fin                       # 장려금은 빚을 안 뺀 재산을 본다 (v61, 조세특례제한법 제100조의3 A)
    w.net_asset = real * OFFICIAL + w.fin - w.debt                # 재산 평가는 공시가격으로 (시세의 약 69%, 2025년 공동주택 현실화율) B
    w.prop_y = w.market - w.wage_y - w.biz_y                       # 재산·사적이전 소득 (연)
    w.asset_month = asset_income(w)
    from dataclasses import replace
    base = replace(w.policy, law="2026", basic=34.97, child=10.0, eitc=1.0, floor=0.32)
    w.grant0 = grants(w, base)                                 # 2026년 제도 그대로일 때 (나머지를 정하는 기준)
    w.part0, w.counted0 = w.part, w.counted
    w.top0 = top_up(w, w.market / 12, w.grant0, base, counted=w.counted0)    # 검증용: 시장소득만 있을 때 생계급여를 받을 집과 금액
    w.other = np.maximum(0, w.pub_survey - w.grant0)           # 그 밖 공적이전 (월, 고정). 조사의 공적이전에는 이미 받는 생계급여가 들어 있다
    reset(w)


def kids(w, can, u, target):
    """아이가 있을 수 있는 집(can명까지)에서 아이 수의 합이 target(만 명)이 되게 u가 작은 집부터 뽑는다."""
    lo, hi = 0.0, 1.0
    for _ in range(40):
        p = (lo + hi) / 2
        kid = np.where(u < p, can, 0)
        lo, hi = (p, hi) if kid.sum() * w.scale < target else (lo, p)
    return kid


def median(w, p):
    """정책 p의 기준중위소득 (월, 집마다)."""
    return (law.MEDIAN if law.on(p) else MEDIAN)[w.size]


def reset(w):
    """정책이 바뀌면 규칙 지원금을 다시 계산한다 (첫 달 전에). 생계급여는 매달 government.py가 그 달 소득을 보고 채운다.
    최저임금이 바뀌면 시장소득과 근로소득도 새로 본다."""
    w.market = w.market0 + getattr(w, "wage_extra", 0)
    w.wage_y, w.wage2_y, w.biz_y, _, _, _ = tax.split(w)
    w.wage_y = w.wage_y + w.wage2_y
    w.prop_y = w.market - w.wage_y - w.biz_y
    w.grant_ref, w.counted_ref = w.grant0, w.counted0          # 기준 세계의 제도로 받을 돈 (v56)
    if w.ref is not None:
        w.grant_ref = grants(w, w.ref)
        w.counted_ref = w.counted
    w.grant = grants(w, w.policy)


def legal(w):
    return w.policy.calib != "off"


def asset_income(w):
    """재산의 소득환산액 (월, v15). 사는 집(세입자는 보증금)은 지역 한도까지 주거용(1.04%), 넘는 몫과 다른 부동산은 일반(4.17%),
    현금은 생활준비금을 빼고 금융(6.26%). 빚은 일반 → 금융 → 주거용 순서로, 기본재산액은 주거용 → 일반 → 금융 순서로 뺀다.
    부동산은 공시가격(시세 × OFFICIAL)으로 본다. 자동차는 없다고 본다 (D)."""
    k = np.where(w.region == SEOUL, 0, 1)
    home = np.where(w.tenure == OWN, np.maximum(0, w.house) * OFFICIAL, w.deposit)
    cap = np.array(HOME_CAP)[k]
    H, G, F = np.minimum(home, cap), np.maximum(0, home - cap) + np.maximum(0, w.land) * OFFICIAL, np.maximum(0, w.cash - FIN_KEEP)
    D = w.debt.copy()
    for X in (G, F, H):
        c = np.minimum(X, D); X -= c; D -= c
    B = np.array(ASSET_BASE, float)[k]
    for X in (H, G, F):
        c = np.minimum(X, B); X -= c; B -= c
    return H * RATE_HOME + G * RATE_GENERAL + F * RATE_FIN


def recognized(w, monthly_income, v14=False):
    """생계·주거급여 소득인정액 (월): 소득 + 재산의 소득환산. v14까지는 순재산 전부를 주거용(1.04%/월)으로 봤다."""
    if legal(w) and not v14:
        return monthly_income + w.asset_month
    base = np.where(w.region == SEOUL, 9900, 6900)
    return monthly_income + np.maximum(0, w.net_asset - base) * 0.0104 * ASSET_SEEN


def top_up(w, earn_month, grant, policy, paid=0, counted=None):
    """생계급여: 소득인정액이 기준중위소득의 policy.floor보다 낮으면 차이를 채운다. 그 밖 공적이전(w.other)도 소득으로 센다.
    earn_month는 시장소득, paid는 실업급여. v15(법대로): 근로·사업소득은 30% 공제하고, 규칙 지원금 중 국민연금·기초연금만 소득으로 센다
    (아동수당·부모급여·근로·자녀장려금·주거급여는 소득에서 뺀다). counted는 소득으로 세는 지원금(없으면 지금 정책의 w.counted)."""
    line = median(w, policy) * policy.floor
    if legal(w):
        counted = w.counted if counted is None else counted
        have = recognized(w, earn_month * (1 - WORK_CUT * w.work_frac) + paid + counted + getattr(w, "other", 0))
    else:
        have = recognized(w, earn_month + paid + grant + getattr(w, "other", 0))
    return np.maximum(0, line - have)


def basic_pension(w, amount):
    """기초연금 (월, 집 합계)."""
    inc = (np.maximum(0, w.wage_y / 12 - 116) * 0.7 + (w.market - w.wage_y) / 12) * (start(w, OWN_INCOME if fixed(w) else OWN_V60, OWN_V56) if w.policy.labor != "off" else OWN_V6) + w.nps
    base = np.where(w.region == SEOUL, 13500, 8500)
    asset = np.maximum(0, w.net_asset - base - np.minimum(w.fin, 2000)) * 0.04 / 12
    line = np.where(w.old65 == 2, 395.2, 247.0)
    ok = (w.old65 > 0) & (inc + asset <= line)
    w.basic_people = np.where(ok, w.old65, 0)
    return np.where(ok, amount * w.old65 * np.where(w.old65 == 2, 0.8, 1), 0)


def eitc(w, scale, table=EITC):
    """근로·자녀장려금 (월로 나눠 줌. 실제는 1년에 한두 번)."""
    earned = w.wage_y + w.biz_y
    total = earned + w.prop_y + w.nps * 12                         # 총소득에는 재산·연금 소득도 들어간다 (단순화)
    people = np.array([1, 2, 3, 4])[w.size]
    kind = np.where(people == 1, 0, np.where(w.dual, 2, 1))
    new = fixed(w) and w.policy.labor != "off"
    base, asset = (earned, w.gross_asset) if new else (total, w.net_asset)     # 금액은 근로·사업소득으로 정하고 총소득은 상한만 본다. 재산에서 빚을 빼지 않는다 (v61, 법대로)
    amt = np.zeros(w.n)
    for k, (up, flat, cap, top) in enumerate(table.values()):
        a = np.select([base < up, base < flat, base < cap], [top * base / up, top, top * (cap - base) / (cap - flat)], 0)
        a = np.where((earned > 0) & (total < cap), a, 0)
        amt = np.where(kind == k, a, amt)
    asset_cut = np.select([asset >= 24000, asset >= 17000], [0, 0.5], 1)
    kids = getattr(w, "kids", 0) + w.kid9
    full = np.where(w.dual, 2500, 2100) if new else 2100                       # 자녀장려금을 다 받는 소득: 홑벌이 2,100만, 맞벌이 2,500만 (v61)
    ctc = np.where((total < 7000) & (earned > 0) & (kids > 0), kids * np.clip(100 - 50 * (base - full) / (7000 - full), 50, 100), 0)
    w.eitc_homes, w.ctc_homes = (amt * asset_cut > 0), (ctc * asset_cut > 0)
    u = dice(7, 0, 158, w.ids)
    if new:
        take, take_kid = u < np.array(TAKES)[kind], u < TAKES[3]
        w.eitc_homes, w.ctc_homes, w.eitc_kind = w.eitc_homes & take, w.ctc_homes & take_kid, kind
        return (amt * take + ctc * take_kid) * asset_cut * scale / 12
    take = u < (start(w, TAKE, TAKE_V56) if w.policy.labor != "off" else TAKE_V6)                                                # 신청해서 받는 집
    w.eitc_homes, w.ctc_homes = w.eitc_homes & take, w.ctc_homes & take
    return (amt + ctc) * asset_cut * take * scale / 12


def grants(w, policy):
    """생계급여를 뺀 규칙 지원금의 합 (월). 각 제도 금액은 w.part에 남긴다(검증용)."""
    rest = 0.6                                                   # 비수도권 추가분 평균 (10.5만 + 인구감소지역 일부, D)
    y = law.year(w) if law.on(policy) else 2026                  # 어느 해 제도인가 (v56)
    child = (w.kid9 if y == 2026 else kids(w, *w.kid_can, law.KIDS[y])) * (policy.child + np.where(w.region == SEOUL, 0, rest))
    parent = w.baby0 * 100 + w.baby1 * 50
    basic = basic_pension(w, policy.basic)
    credit = eitc(w, policy.eitc, law.EITC if y == 2028 else EITC)
    renter = w.tenure != OWN
    w.counted = w.nps + basic                                    # 생계·주거급여 소득인정액에 들어가는 지원금 (v15)
    w.work_frac = np.divide(w.wage_y + w.biz_y, w.market, out=np.zeros(w.n), where=w.market > 0)
    # 주거급여는 v14 방식 그대로 둔다: 법대로 세면 213만 가구로 늘어나는데 실제 수급 가구 수를 아직 못 찾아 맞는지 모른다 (v15)
    have = recognized(w, w.market / 12 + w.nps + basic + child + parent + credit, v14=True)
    line = median(w, policy)
    rent = (law.RENT_BASE if law.on(policy) else RENT_BASE)[np.where(w.region == SEOUL, 0, 1), w.size]
    house = np.where(renter & (have <= line * 0.48), np.maximum(0, rent - 0.3 * np.maximum(0, have - line * 0.32)), 0)
    w.part = dict(nps=w.nps, basic=basic, child=child, parent=parent, credit=credit, house=house)
    return w.nps + basic + child + parent + credit + house


def fit(w):
    """C값을 실제에 맞춘다: 기초연금 수급률(65.3%), 근로·자녀장려금의 종류별 가구 수와 1년 지출(v61). welfare_check.py가 부른다."""
    global OWN_INCOME, TAKES
    lo, hi = 0.0, 2.0
    for _ in range(30):
        OWN_INCOME = (lo + hi) / 2
        basic_pension(w, 34.97)
        lo, hi = (lo, OWN_INCOME) if w.basic_people.sum() / w.old65.sum() < 0.653 else (OWN_INCOME, hi)
    TAKES = (1.0,) * 4
    eitc(w, 1.0)
    able = [(w.eitc_homes & (w.eitc_kind == k)).sum() * w.scale for k in range(3)] + [w.ctc_homes.sum() * w.scale]
    full = TAKES = tuple(min(1.0, n / a) for n, a in zip(CREDIT, able))        # 종류마다 가구 수를 맞추고
    lo, hi = 0.5, 1.0
    for _ in range(30):                                                        # 가구 수와 지급액이 같은 비율로 어긋날 때까지 함께 낮춘다
        k = (lo + hi) / 2
        TAKES = tuple(k * x for x in full)
        krw = eitc(w, 1.0).sum() * 12 * w.scale * 1e-4
        lo, hi = (lo, k) if krw / CREDIT_KRW * (w.eitc_homes.sum() + w.ctc_homes.sum()) * w.scale / sum(CREDIT) > 1 else (k, hi)
    return round(OWN_INCOME, 4), tuple(round(float(x), 4) for x in TAKES)
