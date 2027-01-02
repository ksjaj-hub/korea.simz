"""집을 사고팔 때 내는 세금: 취득세와 양도소득세 (v22). Policy.deal이 "off"면 v21처럼 움직인다(거래세가 없다).
"2026"이면:
1. 취득세(산 사람): 지방세법 2026년 세율. 1주택(과 조정대상지역 밖 2주택)은 6억 이하 1%, 6~9억 1~3%(곧게), 9억 넘으면 3%.
   조정대상지역 2주택 8%, 3주택 이상 12%, 조정대상지역 밖 3주택 8%, 4주택 이상 12%. 지방교육세를 더해 1주택 ×1.1, 8% → 8.4%,
   12% → 12.4% (농어촌특별세는 뺌). 생애최초로 12억 이하 집을 사면 200만원까지 깎는다(지방세특례제한법 36조의3, 2028년까지).
2. 양도소득세(판 사람): 소득세 기본세율 6~45%(지방소득세 10% 더함), 기본공제 250만원. 판 값 - 산 값(w.basis)이 양도차익.
   - 1세대1주택(2년 넘게 가짐): 12억까지 비과세, 넘는 몫만 과세하고 장기보유특별공제 해마다 8%(보유 4% + 거주 4%), 80%까지.
   - 다주택: 조정대상지역 집이면 2026-05-10부터 다시 중과(2주택 +20%p, 3주택 이상 +30%p, 장기보유특별공제 없음). 그 밖은
     기본세율에 장기보유특별공제 해마다 2%, 30%까지.
   - 1년 안에 팔면 70%, 2년 안이면 60%(주택 단기 세율).
   Policy.cgt: "2026" 2026년 법(중과 시행), "relief" 중과 유예(2022-05~2026-05 상태), "2027" 2026-12-02 통과한 법(v56, 화면의 기준):
   중과가 2027년 +5/+10%p, 2028년 +10/+15%p로 낮고, 10년 넘게 갖고 산 30억 이하 1세대1주택은 2027년에 기본공제가 2,500만원.
3. 모든 금액은 '2026년 법'으로 낸 세금과의 차이만 가계가 더(덜) 낸다(보유세 v14와 같은 방식). 그래서 기준 세계의 가계는 v21과 같다.
   나라 살림에는 거래가 늘고 줄어 달라진 세수도 들어간다: 이번 달 걷은 거래세 - 기준 세계의 평소 거래세(R0).
4. 집을 묶어 두는 효과(동결효과): 지금 팔면 낼 양도세가 2026년 법보다 집값의 x만큼 많으면 내놓을 마음이 exp(−LOCK × x)배.
   LOCK은 2026-05-10 중과 재시행 뒤 한 달 서울 아파트 매물 −11.2%(아실 68,495 → 60,840)에 맞춘 값(C). 취득세는 산 사람이
   현금으로 더 내야 하는 만큼만 넣고(살 수 있는 집이 줄어든다), 살 마음 자체는 그대로 둔다(D).
5. 산 값: 처음 집은 1~19년 전에 샀다고 보고(고르게, 평균 10년. 자가 가구의 평균 거주기간 11.5년(2024년 주거실태조사)과 비슷, B), 그해부터
   지금까지 아파트 실거래가격지수가 실제로 오르내린 길(ROSE_SEOUL, ROSE_KOREA, A)로 거슬러 간다(v64). v60까지는 해마다 서울 5.5%·그 밖 3%씩
   똑같이 올랐다고 봤다. 모형 안에서 산 집은 산 값을 그대로 기억한다.

출처
- 다주택자 양도세 중과 유예 2026-05-09 종료, 조정대상지역 서울 25개구 + 경기 12곳(과천·광명·수원 영통·장안·팔달·성남 분당·
  수정·중원·안양 동안·용인 수지·하남·의왕), 최고 75%(지방세 포함 82.5%) (재정경제부 2026-02-12, 아시아경제 2026-02-12) A
- 소득세법 104조 7항(조정대상지역 2주택 +20%p, 3주택 +30%p), 95조(장기보유특별공제), 89조(1세대1주택 12억) A
- 지방세법 11조·13조의2(주택 유상취득 1~3%, 다주택 8·12%), 151조(지방교육세) A
- 서울 아파트 매물 2026-05-09 68,495건 → 06-09 60,840건(−11.2%), 거래 5월 8,990건 → 8월 3,540건 (아실·서울부동산정보광장,
  뉴스토마토 2026-06-09, 세계일보 2026-10-12) A
- 2025년 지방세 취득세 27.5조(모든 부동산·차량), 2024년 귀속 양도소득세 결정세액 27조(주식·토지 포함) (행정안전부 2026-02,
  e-나라지표 2024) A. 주택 몫만 따로 나온 공식 숫자는 못 찾아 비교는 어림이다
- 경기 조정대상지역 12곳 인구 약 323만 / 서울 밖 4,190만 = 7.7% (주민등록인구 어림, B)
"""
import numpy as np
import law as laws
from base import OWN, SEOUL, dice, pick, start

ADJ = 0.077              # 서울 밖 집 중 조정대상지역 몫 (B)
GROW = (0.055, 0.03)     # v60까지: 처음 집을 산 뒤 해마다 오른 집값 (서울, 그 밖, B/D)
# 아파트 실거래가격지수의 한 해 변화 %, 2026년(10월까지)부터 거슬러 2008년까지 (v64, A. 한국부동산원, 한국은행 ECOS 901Y089. 2006-12 → 2025-12 서울 2.63배, 전국 1.81배로 맞춰 봄)
ROSE_SEOUL = (11.4, 12, 7.1, 9.6, -22, 13, 23, 11, 18, 11, 8.1, 9.0, 4.2, 3.1, -7.3, -3.0, -3.1, 21, -10)
ROSE_KOREA = (4.8, 2.7, 1.0, 3.3, -17, 18, 17, 1.9, 1.4, 1.0, 2.9, 6.6, 5.0, 4.4, -2.6, 6.4, 1.7, 9.5, -4.0)
LOCK, LOCK_V60, LOCK_V56 = 1.55, 1.9, 1.8 # 양도세가 집값의 1만큼 늘 때 내놓을 마음 exp(−LOCK) (C, 2026-05 매물 −11.2%에 맞춤, deal_check.py)
R0, R0_V60, R0_V56 = (46518.0, 84846.0), (52096.0, 84476.0), (66868.0, 67682.0)  # 기준 세계에서 한 달 평균 걷는 거래세 (취득세, 양도세; 모형 금액, deal_check.py가 잰 값, C)
FIRST_CUT = 200          # 생애최초 취득세 감면 한도 (만원)
BR = ((1400, .06), (5000, .15), (8800, .24), (15000, .35), (30000, .38), (50000, .40), (100000, .42), (np.inf, .45))
CGT = ("2026", "2027", "relief")


def on(w):
    import estate
    return w.policy.deal != "off" and estate.on(w)


def then(w, h):
    """집마다 h년 전에 산 값이 지금 값의 몇 배인가. 그 밖 = 전국에서 서울 몫(가구의 18%)을 뺀 값 (v64). v60까지는 해마다 GROW로 같게 올랐다고 봤다."""
    if pick(w, False, True, 64):
        return (1 + np.array(GROW)[w.region]) ** -h
    seoul, korea = np.array(ROSE_SEOUL), np.array(ROSE_KOREA)
    path = [np.r_[1.0, np.cumprod(1 + g / 100)] for g in (seoul, (korea - 0.18 * seoul) / 0.82)]
    return 1 / np.where(w.region == SEOUL, np.interp(h, range(20), path[0]), np.interp(h, range(20), path[1]))


def real(w, v, k):
    """세금에 쓰는 집값: 모형 집값은 실물자산 전체로 만들어 비싼 집 꼬리가 실제보다 두꺼워서, 중간값은 그대로 두고 꼬리만
    estate.TAIL제곱으로 줄인다(종부세 공시가격과 같은 방법, C). 산 값도 같은 비율로 줄인다. v57부터 TAIL이 1이라 줄이지 않는다."""
    import estate
    m = np.array(w.mid)[k] * w.price[k]
    return m * (np.maximum(v, 1e-9) / m) ** np.array(start(w, estate.TAIL, estate.TAIL_V56))[k]


def setup(w):
    """estate.setup 다음에 부른다. 산 값과 산 달(처음 집은 h년 전)."""
    n = w.n
    w.deal_flow = w.deal_sum = w.deal_gap = w.deal_extra = 0.0
    w.deal_acq = w.deal_cgt = 0.0
    w.listed = np.zeros(2)
    h = 1 + 18 * dice(7, 0, 161, w.ids)                          # 사는 집을 산 지 몇 년
    hu = 1 + 18 * dice(7, 0, 162, w.ids)                         # 세 놓은 집(세입자 번호로)을 산 지 몇 년
    w.basis = np.where(w.tenure == OWN, w.value * then(w, h), 0.0)
    w.got = np.where(w.tenure == OWN, -12 * h, 0.0)
    w.ubasis = np.where(w.lord >= 0, w.unit_value * then(w, hu), 0.0)
    w.ugot = np.where(w.lord >= 0, -12 * hu, 0.0)
    w.adj = (w.region == SEOUL) | (dice(7, 0, 163, w.ids) < ADJ)  # 이 번호의 집(사는 집 또는 세 사는 집)이 조정대상지역인가
    w.lock_own = w.lock_unit = 1.0
    w.deal_who = []


def bands(base):
    out, low = np.zeros_like(base, dtype=float), 0.0
    for top, r in BR:
        out += r * np.clip(base - low, 0, top - low)
        low = top
    return out


def acq(v, n, adj, first, x=1.0):
    """취득세 + 지방교육세 (만원). v 산 값, n 산 뒤 집 수, adj 조정대상지역, first 생애최초."""
    v, n, adj, first = np.broadcast_arrays(np.asarray(v, float), n, adj, first)
    one = np.clip(v * 2 / 30000 - 3, 1, 3) / 100 * 1.1
    heavy = np.where(adj, np.select([n <= 1, n == 2], [one, 0.084], 0.124), np.select([n <= 2, n == 3], [one, 0.084], 0.124))
    t = v * heavy
    t = np.where(first & (n <= 1) & (v <= 120000), np.maximum(0, t - FIRST_CUT), t)
    return t * x


def cgt(v, basis, n, adj, years, law, year=2027):
    """양도소득세 + 지방소득세 (만원). n 팔기 전 집 수, years 가진 햇수, year 파는 해("2027"년 법은 해마다 다르다)."""
    v, basis, n, adj, years = np.broadcast_arrays(np.asarray(v, float), basis, n, adj, years)
    gain = np.maximum(v - basis, 0)
    one = n <= 1
    free = one & (years >= 2)
    part = np.where(free, np.divide(np.maximum(v - 120000, 0), v, out=np.zeros_like(v), where=v > 0), 1.0)
    heavy = ~one & adj & (law != "relief")
    ltd = np.where(years < 3, 0.0, np.where(one, np.minimum(0.8, 0.08 * years), np.where(heavy, 0.0, np.minimum(0.3, 0.02 * years))))
    cut, (h2, h3) = 250, laws.HEAVY[year if law == "2027" else 2026]
    if law == "2027" and year == 2027:
        cut = np.where(free & (years >= 10) & (v <= laws.ONE_CUT_MAX), laws.ONE_CUT, cut)
    base = np.maximum(gain * part * (1 - ltd) - cut, 0)
    tax = bands(base) + np.where(heavy, np.where(n == 2, h2, h3), 0.0) * base
    tax = np.maximum(tax, np.select([years < 1, years < 2], [0.7, 0.6], 0.0) * base)
    return tax * 1.1


def homes(w, i):
    """i가 가진 집 수 (사는 집 + 세 놓은 집)."""
    return (w.tenure[i] == OWN).astype(int) + w.units[i]


def month_start(w):
    """housing.step 처음에: 이번 달 거래세 장부를 비우고, 정책 법이 2026년 법과 다르면 내놓을 마음(동결효과)을 정한다."""
    w.deal_flow = w.deal_sum = w.deal_gap = 0.0
    w.deal_acq = w.deal_cgt = 0.0
    w.listed = np.zeros(2)
    w.lock_own = w.lock_unit = 1.0
    w.deal_who = []
    if not on(w) or w.policy.cgt == "2026":
        return
    yrs = lambda got: (w.month - got) / 12
    year = 2027 if w.month <= 12 else 2028
    own = np.flatnonzero(w.tenure == OWN)
    v = w.value[own] * w.price[w.region[own]]
    n = homes(w, own)
    vt = real(w, v, w.region[own])
    basis = w.basis[own] * vt / np.maximum(v, 1e-9)
    v = vt
    d = cgt(v, basis, n, w.adj[own], yrs(w.got[own]), w.policy.cgt, year) - cgt(v, basis, n, w.adj[own], yrs(w.got[own]), "2026")
    w.lock_own = np.ones(w.n)
    w.lock_own[own] = np.exp(-start(w, pick(w, LOCK, LOCK_V60, 64), LOCK_V56) * d / np.maximum(v, 1))
    t = np.flatnonzero(w.lord >= 0)
    L = w.lord[t]
    v = w.unit_value[t] * w.price[w.region[t]]
    n = homes(w, L)
    vt = real(w, v, w.region[t])
    basis = w.ubasis[t] * vt / np.maximum(v, 1e-9)
    v = vt
    d = cgt(v, basis, n, w.adj[t], yrs(w.ugot[t]), w.policy.cgt, year) - cgt(v, basis, n, w.adj[t], yrs(w.ugot[t]), "2026")
    w.lock_unit = np.ones(w.n)
    w.lock_unit[t] = np.exp(-start(w, pick(w, LOCK, LOCK_V60, 64), LOCK_V56) * d / np.maximum(v, 1))


def acq_more(w, v, buyer, home):
    """취득세 법을 바꿔 사려는 사람들(buyer)이 집 home을 v에 살 때 더 낼 돈 (2026년 법과의 차이, 만원). 기준이면 0."""
    if not on(w) or w.policy.acq_x == 1.0:
        return 0.0
    n = homes(w, buyer) + 1
    v = real(w, v, w.region[home])
    return acq(v, n, w.adj[home], w.first[buyer] & (n == 1), w.policy.acq_x - 1.0)


def trade(w, b, s, v, home, kind):
    """b가 s(다주택자가 세 놓은 집이면 그 집주인)에게서 집을 v에 산다. home은 그 집의 번호(사는 집이면 s, 세 놓은 집이면 세입자).
    kind 0 사는 집, 1 세 놓은 집, 2 갭투자(b가 사서 s에게 세를 줌). 집이 옮겨지기 전에 부른다. 2026년 법과의 차이만 돈으로 낸다."""
    if not on(w):
        return
    p = w.policy
    k = w.region[home]
    vt = real(w, v, k)
    nb = homes(w, b) + 1
    first = bool(w.first[b]) and nb == 1
    a26 = float(acq(vt, nb, w.adj[home], first))
    a = a26 * p.acq_x
    ns = homes(w, s)
    basis, got = (w.ubasis[home], w.ugot[home]) if kind == 1 else (w.basis[s], w.got[s])
    yrs = (w.month - got) / 12
    basis = basis * vt / max(v, 1e-9)
    c26 = float(cgt(vt, basis, ns, w.adj[home], yrs, "2026"))
    near = yrs < 10 and (ns <= 1 or not w.adj[home])             # 법이 달라도 세금이 같은 집 (중과도, 10년 넘은 1주택 공제도 아님). 다시 안 센다
    by = lambda law: c26 if near or law == "2026" else float(cgt(vt, basis, ns, w.adj[home], yrs, law, 2027 if w.month <= 12 else 2028))
    ref = w.ref.cgt if w.ref else "2026"
    c = by(p.cgt)
    w.cash[b] -= a - a26
    w.cash[s] -= c - c26
    w.deal_flow += a - a26 + c - c26
    w.deal_acq += a
    w.deal_cgt += c
    w.deal_sum += a + c
    w.deal_gap += a - a26 + c - (c if p.cgt == ref else by(ref))   # 기준 세계의 법과 다른 몫 (v56)
    if a != a26 or c != c26:
        w.deal_who += [b, s]


def month_end(w):
    """housing.step 끝에: 나라 살림에 들어갈 몫(정부가 다음 달 센다)."""
    if not on(w):
        w.deal_extra = 0.0
        return
    if w.deal_who:                                               # 더 낸 세금으로 현금이 모자라면 주식을 팔고 빚을 낸다
        import estate
        estate.owe(w, w.deal_who)
    w.deal_extra = w.deal_sum - sum(start(w, pick(w, R0, R0_V60, 64), R0_V56))
