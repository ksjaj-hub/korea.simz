"""곡물·금속 원자재 값 (v20). Policy.commodity가 "off"면 v19처럼 움직인다(곡물·금속 값이 없다).
"2026"이면 국제유가(oil.py)와 같은 방식으로 두 묶음을 더한다.
1. 국제 값(w.grain, w.metal, 처음 1 = 2026년 12월). 기준 세계는 그 값 그대로다(유가처럼 전망도 경로를 가정으로 둔다).
   상황 '곡물 급등'·'금속 급등'은 목표를 1.3으로 바꾸고, 국제 값은 한 달에 FOLLOW만큼 따라간다 (D). 달러 값만 다룬다(환율은 industry.py).
   - 곡물: FAO 식량가격지수 132.0, 곡물가격지수 113.6 (2026년 11월). +30%면 곡물지수 148로 2022년 고점(173)보다 낮다.
   - 금속: 구리 톤당 약 12,350달러 (2026-12-09). +30%면 약 16,000달러로 2026년 9월 최고(파운드당 6.85달러 ≈ 15,100달러)를 조금 넘는다.
2. 두 단계로 늦게 들어온다. 국제 값 → 수입 값(IMP_LAG, 곡물은 석 달~여섯 달) → 소비자물가(CPI_LAG).
   - 곡물: 수입곡물 값 10%에 소비자물가 +PASS×10 %p. 연구(김종진·박성진·박지원 2020) 6개월 0.29%·장기 0.39%,
     수입 원가로 셈하면 0.29%(농산물 수입 244억 달러 × 1,470원 / 가계 소비 1,250조). 그중 수출품·투자로 가는 몫을 빼 0.25로 둔다 (B/C).
     값이 내릴 때는 덜 내린다(같은 연구: 가공식품 오를 때 3.4%, 내릴 때 1.1%, 소비자물가는 내릴 때 유의하지 않음) → DOWN (B).
   - 금속: 가계가 직접 사는 금속은 적다(차·가전). 나라 안에서 쓰는 금속 값 × 가계 소비로 가는 몫(제조업 일감의 22%, 산업연관표) × 값에 얹는 몫 0.5로 셈 (C/D).
     한국은행(2021) '원자재 10% 상승이 추세면 소비자물가 최대 +0.2%p, 일시적이면 +0.05%p'(유가 포함)보다 작은 쪽이다.
3. 나라 소득이 밖으로 나간다(교역조건): 수입 IMP에서, 국제 값을 따라 같이 오르는 수출(철강·비철 수출, 농수산식품 수출의 일부 FOLLOW_X)을 뺀 몫.
   그중 가계가 값으로 내는 몫(위 2)을 빼고, 수출 값에 얹어 외국에 넘기는 몫 EXPASS를 뺀 나머지를 회사가 이익에서 낸다.
   회사는 수입 값(빠름)으로 내고 소비자 값(느림)으로 돌려받으니, 곡물은 처음에 이익이 줄다가 값을 올리며 거의 되찾는다.
   이익(corp.level) → 다음 해 법인세, 주가(stocks.py).
4. 수출 경로: 수출 값에 얹은 몫만큼 수출 값이 올라(수출액 1,043조 대비), 수출량이 industry.EXPORT 탄력성만큼 준다.
   무역협회(2021): 원자재 10% 상승에 수출 단가 +0.7%, 물량 −0.25% (세계 경기와 같이 움직인 몫이 섞여 있다) B.
5. 유가는 oil.py가 따로 센다. 유가의 수출 경로는 아직 넣지 않았다(v17 그대로).

출처
- FAO 식량가격지수 2026년 11월 132.0(전월 −1.3%, 1년 전 +5.4%), 곡물가격지수 113.6(전월 −2.8%, 1년 전 +7.6%) (FAO, bdnews24 2026-12-04) A
- 구리 파운드당 5.60달러(2026-12-09), 사상 최고 6.85달러(2026-09) (Trading Economics) A
- 수입곡물 가격 10% 상승: 소비자물가 장기 +0.39%, 6개월 +0.29%, 가공식품 +3.4%(내릴 때 −1.1%), 외식 +0.58%, 사료 +5.4%, 1~2개월 시차
  (김종진·박성진·박지원, 「수입곡물 가격변동이 국내 소비자물가에 미치는 영향 분석」, 농촌경제 43(2), 2020, 2000~2019 월별 비선형 ARDL) B
- 국제곡물 값이 수입 값에 들어오는 데 3~6개월 (KREI 농정포커스 209호, 2022-08) B. 국제식량가격 → 가공식품·외식 12~15개월 (한국은행 2026-06-17) B
- 2025년 1월 1일~12월 25일 수입: 금속광물 313.0억$, 철강제품 183.0억$, 비철금속 207.9억$, 농산물 240.0억$. 수출: 철강 303억$(연간), 비철금속 144.0억$, 농수산식품 124.3억$(연간)
  (산업통상부, 2025년 연간 및 12월 수출입 동향, 2026-01-01) A. 12월 26~31일 몫은 365/359로 늘렸다
- 원자재 수입 값 10% 상승에 국산품 생산자물가 +0.43%(2018 산업연관표), 비철금속 +2.87%, 철강 +1.77%. 원자재 10% 상승에 수출 단가 +0.7%, 물량 −0.25%
  (한국무역협회 국제무역통상연구원, 2021-05-30) B
- 원자재 값 10% 상승이 추세면 소비자물가 최대 +0.2%p, 일시적이면 +0.05%p (한국은행 이슈노트, 2021-06-09) B
"""
import industry
import seasonal

FOLLOW = 1 / 3                     # 국제 값이 상황의 목표를 따라가는 몫 (달마다, D, oil.py와 같다)
FX0 = 1470                         # 원/달러 (D, oil.py와 같다)
DAYS = 365 / 359                   # 1월 1일~12월 25일 값을 한 해로 늘린다
HOME = 1250                        # 가계 소비 (조/년, C, oil.py와 같다)
XV = 7097e8 * FX0 / 1e12           # 수출액 (조/년, 2025년 7,097억$ A) ≈ 1,043조
SCENARIOS = dict(grain_up=("grain", 1.3), metal_up=("metal", 1.3))   # 상황: 곡물 급등 +30%, 금속 급등 +30%


class Kind:
    """원자재 한 묶음의 숫자."""
    def __init__(self, imp, exp, follow_x, pass_, down, imp_lag, cpi_lag, expass):
        self.imp = imp * 1e8 * FX0 / 1e12       # 수입 (조/년)
        self.exp = exp * 1e8 * FX0 / 1e12       # 같은 묶음의 수출 (조/년)
        self.follow_x = follow_x                # 그 수출 중 국제 값을 따라 같이 오르는 몫
        self.pass_ = pass_                      # 수입 값 1%에 소비자물가 몇 %p (oil.PASS와 같은 단위)
        self.down = down                        # 값이 내릴 때 소비자물가에 넘어가는 몫 (오를 때 = 1)
        self.imp_lag, self.cpi_lag = imp_lag, cpi_lag
        self.expass = expass                    # 회사가 늘어난 값을 수출 값에 얹어 외국에 넘기는 몫

    def net(self):
        """국제 값이 2배일 때 나라가 더 내는 돈 (조/년)."""
        return self.imp - self.follow_x * self.exp


# 곡물·식량: 농산물 수입 240.0억$(A), 농수산식품 수출 124.3억$ 중 국제 값을 따라가는 몫 0.3(가공식품이 많다, D),
# 소비자물가 0.025(B/C), 내릴 때 0.3(B), 수입 값 4달·소비자 값 4달쯤(B/D), 수출에 얹는 몫 0.1(식품 수출이 작다, D)
GRAIN = Kind(240.0 * DAYS, 124.3, 0.3, 0.025, 0.3, 1 / 4, 1 / 4, 0.1)
# 금속: 금속광물 313.0 + 철강제품 183.0 + 비철금속 207.9억$ 수입(A), 철강 303(연간) + 비철 144.0억$ 수출 중 국제 값을 따라가는 몫 0.8(D),
# 수입 값 2달·소비자 값 6달쯤(D), 수출에 얹는 몫: 제조업 일감 중 수출 54%(A) × 값에 얹는 몫 0.5(D)
M_HOUSE, M_PRICE = 0.22, 0.5       # 나라 안에서 쓰는 금속 중 가계 소비로 가는 몫(제조업 일감, 산업연관표 A), 그중 값에 얹는 몫 (D)
_metal_imp, _metal_exp = (313.0 + 183.0 + 207.9) * DAYS, 303 + 144.0 * DAYS
_metal_home = ((_metal_imp - 0.8 * _metal_exp) * 1e8 * FX0 / 1e12)   # 나라 안에서 쓰는 금속 값 (조/년)
METAL = Kind(_metal_imp, _metal_exp, 0.8, _metal_home * M_HOUSE * M_PRICE / HOME, 1.0, 1 / 2, 1 / 6, 0.54 * 0.5)
KINDS = dict(grain=GRAIN, metal=METAL)


def on(w):
    import money
    return w.policy.commodity != "off" and money.on(w)


def setup(w):
    for k in KINDS:
        setattr(w, k, 1.0)                    # 국제 값
        setattr(w, k + "_mood", 1.0)          # 상황의 목표
        setattr(w, k + "_imp", 1.0)           # 수입 값 (달러)
        setattr(w, k + "_cpi", 1.0)           # 소비자 값에 들어간 몫
    w.p_cm = 1.0                              # 소비자물가에 곱하는 값
    w.x_cm = 1.0                              # 수출량에 곱하는 값


def passed(k, x):
    """소비자 값이 x(처음 1)일 때 소비자물가가 오르는 몫."""
    d = x - 1
    return k.pass_ * (d if d >= 0 else k.down * d)


def firm(w, name):
    """원자재 한 묶음이 회사에 더 지우는 돈 (조/년, 기준 = 0). 수출 값에 얹은 몫은 빼기 전."""
    k = KINDS[name]
    return k.net() * (getattr(w, name + "_imp") - 1) - passed(k, getattr(w, name + "_cpi")) * HOME


def profit(w):
    """곡물·금속 값이 기업 이익 수준에서 빼는 몫 (corp.level이 쓴다. 기준 = 0)."""
    if not on(w):
        return 0.0
    import corp
    return sum(firm(w, n) * (1 - KINDS[n].expass) for n in KINDS) / corp.PROFIT0


def step(w):
    """money.step 안에서, 유가(oil.step) 다음, 기업 이익(corp.step) 앞에 부른다."""
    if not on(w):
        return
    for name, k in KINDS.items():
        x = getattr(w, name) + FOLLOW * (getattr(w, name + "_mood") - getattr(w, name))
        imp = getattr(w, name + "_imp") + k.imp_lag * (x - getattr(w, name + "_imp"))
        cpi = getattr(w, name + "_cpi") + k.cpi_lag * (imp - getattr(w, name + "_cpi"))
        setattr(w, name, x); setattr(w, name + "_imp", imp); setattr(w, name + "_cpi", cpi)
    w.p_cm = 1 + sum(passed(k, getattr(w, n + "_cpi")) for n, k in KINDS.items()) + seasonal.cpi(w)   # 계절근로가 바꾼 국산 농산물 값 (v40, 기준이면 0)
    up = sum(firm(w, n) * KINDS[n].expass for n in KINDS) / XV        # 수출 값이 오른 몫
    w.x_cm = (1 + up) ** -industry.EXPORT
    w.exports *= w.x_cm


def scenario(w, name):
    """두 세계에 같이 일어나는 일 (lab.py가 부른다)."""
    kind, mood = SCENARIOS[name]
    setattr(w, kind + "_mood", mood)
