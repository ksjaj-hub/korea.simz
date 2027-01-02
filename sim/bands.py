"""답의 폭(v59): 규칙 숫자 하나하나의 그럴듯한 폭과, 그 숫자들을 한꺼번에 흔드는 방법.

화면의 80% 범위는 v58까지 시드(운)만 담았다. 그런데 답을 더 크게 흔드는 것은 운이 아니라 '확실히 모르는 숫자'다. 그래서 세계마다 운과 숫자를
같이 새로 뽑는다. 뽑기 k는 시드 k와 짝이고, 정책 세계와 기준 세계가 같은 k에서 같은 숫자를 쓴다(그래서 정책이 같으면 차이는 여전히 정확히 0).

1. 폭: 연구나 통계가 폭을 준 숫자(A·B·B−)는 그 폭, 없는 숫자(C·D)는 지금 값의 ±50% 또는 뜻이 있는 끝(몫이면 0~1)에서 자른 값.
2. 뽑기: 지금 값이 가운데(중앙값)다. 반은 아래 끝~지금 값, 반은 지금 값~위 끝에서 고르게. 그래서 폭이 한쪽으로 길어도 가운데 답은 그대로다.
   숫자마다 폭을 DRAWS칸으로 나눠 칸마다 한 번씩 쓴다(라틴 방격). 30번만 뽑아도 폭을 고루 훑는다. 숫자끼리는 서로 상관없다고 본다(D).
3. 집값 물결(v65, tide.py): 뽑기마다 나라 전체에 한꺼번에 오는 집값 소식도 하나씩 넣는다. 크기는 지난 10년 집값 기록에서 쟀다.
   정책 세계와 기준 세계에 같은 물결이 와서 정책 답의 폭은 거의 그대로이고, 앞날의 집값 자체의 폭이 실제만큼 넓어진다.
4. 못 담는 것: 규칙의 생김새가 틀렸을 때 정책 답이 달라지는 몫, 집값이 아닌 곳(소비·일자리·물가)에 한꺼번에 오는 모형 밖의 일.
   그래서 이 폭도 진짜 불확실성보다 좁다.

실행: python3 bands.py               숫자와 폭의 표
      python3 band_check.py          폭과 뽑기가 제대로인지, 숫자마다 답을 움직이는지 (약 1분)
      python3 band_check.py house    집값 시험 22년으로 폭이 맞는지 (약 4분)
      python3 numbers_check.py joint 실험 15가지에서 운만의 폭과 답의 폭, 폭을 가장 크게 만드는 숫자 (약 4분)
"""
import contextlib
import importlib
import zlib
from collections import namedtuple
import numpy as np
import tide
from base import Rule, dice

DRAWS = 30                                                       # 뽑기 수. 화면과 base_draws.json이 이 수를 쓴다
Number = namedtuple("Number", "place name lo hi grade why")
X = namedtuple("X", "k")                                         # 여러 값 묶음에 같이 곱하는 배수


def x(place, name, lo, hi, grade, why):
    return Number(place, name, X(lo), X(hi), grade, why)


NUMBERS = [Number(*n) for n in (                                  # 있는 파일(또는 파일.물건), 이름, 아래 끝, 위 끝, 등급, 폭의 까닭
    # 논문·통계로 폭을 잰 숫자 24가지 (v48~v63, docs/model_spec.md 6장). numbers_check.py range가 하나씩 옮긴다
    ("Rule", "cut", 0.02, 0.15, "B−", "걱정이 최대일 때 줄이는 소비"),
    ("Rule", "calm", 0.7, 0.9, "B−", "경기 걱정이 다음 달까지 남는 몫"),
    ("korea", "ADJUST", 0.42, 0.8, "B", "세금·지원금·물가에 생활비를 맞추는 몫"),
    ("korea", "MW_ADJUST", 0.0, 1.0, "B−", "최저임금으로 는 소득을 쓰는 몫"),
    ("korea", "HOLD_CUT", 0.0, 0.48, "B−", "더 낼 보유세 중 덜 쓰는 몫"),
    ("korea", "LOST", 0.87, 0.93, "B−", "일자리를 잃은 집의 소비"),
    ("korea", "MPC_Y", 0.1, 0.48, "B", "일감이 줄어 덜 번 돈 중 덜 쓰는 몫"),
    ("self_emp", "SEEN_U", 0.13, 0.44, "B", "잃은 일자리 중 실업자로 잡히는 몫"),
    ("money", "PHI", 0.0, 3.0, "B−", "실업률 1%p에 임금 상승률이 주는 정도"),
    ("money", "KAPPA", 0.06, 0.54, "B−", "경기 격차 1%의 물가 효과"),
    ("stocks", "EPS", 0.3, 0.7, "B−", "기업 이익 1%에 주가"),
    ("labor", "SPILL", 1.1, 1.4, "B", "최저임금의 몇 배까지 임금이 따라 오르나"),
    ("labor", "NONCOMPLY", 0.5, 0.85, "B−", "최저임금을 안 지키는 일터의 인상 몫"),
    ("labor", "SHIFT", 0.56, 1.0, "B", "회사 부담 보험료 중 임금으로 넘기는 몫"),
    ("labor", ("PASS", "BACK"), (0.1, 0.33), (0.33, 1.0), "B−", "인건비를 물건값에 얹는 몫 (같은 일의 두 얼굴이라 같이)"),
    ("korea", "PREC", 0.7, 2.9, "B−", "실업률 1%p에 모두 덜 쓰는 %"),
    ("labor", "ELAST", 0.0, 0.6, "B", "인건비 1%에 줄어드는 사람"),
    ("labor", "HOURLOSS", 0.0, 0.6, "B−", "최저임금에 줄어드는 근로시간"),
    ("credit", "LEND", 1.5, 3.2, "B", "불황에 줄어드는 새 가계 대출"),
    ("credit", "SPEND", 0.05, 0.28, "B−", "못 빌린 돈 중 덜 쓰는 몫"),
    ("money", "GEAR", 1.3, 6.1, "B−", "큰 불황에 줄어드는 설비투자 (v63. 위기마다 따로 잰 값 1.3~5.4와 모아 잰 폭의 위 끝 6.1, invest_check.py)"),
    ("Rule", "okun", 0.27, 0.56, "C", "매출이 줄 때 해고·취업 반응 (v60. 생산이 오래 1% 적으면 일자리 0.32~0.66%: 1995~2015년 GDP와 취업자의 우연 폭 90%, hire_check.py)"),
    ("company", "HIRE", 0.0, 0.75, "C", "매출이 평소보다 1% 많을 때 늘리는 자리 (1995~2015년 GDP와 취업자, hire_check.py)"),
    ("industry", "CHIP_JOB", 0.2, 0.5, "B", "반도체 수요 1에 필요한 사람 (제조업 평균 = 1, 취업유발계수)"),
)]
MEASURED = len(NUMBERS)                                          # 여기까지가 폭을 자료로 잰 숫자
NUMBERS += [Number(*n) for n in (
    # 소문과 가계
    ("Rule", "talk", 0.35, 1.0, "D", "소문을 말할 확률"),
    ("Rule", "spread", 0.3, 0.9, "B−", "들은 말 쪽으로 생각을 옮기는 정도 (v64. 조언의 무게 메타분석 0.39, 연구 사이 표준편차 0.16)"),
    ("Rule", "forget", 0.79, 0.96, "B−", "집값 기대가 다음 달까지 남는 몫 (v64. 주택가격전망CSI 2013~2026년 0.90, 집값 변화를 어떻게 넣느냐에 따라 0.79~0.96)"),
    ("Rule", "news", 1.0, 3.0, "B−", "뉴스가 걱정·기대로 바뀌는 크기 (v64. 주택가격전망CSI로 2.2)"),
    ("company", "DEEP", 3.0, 7.0, "D", "생산이 이만큼(%) 넘게 적으면 깊은 불황 (v60. 외환위기 한 번뿐이라 3~7을 못 가른다, depth_check.py)"),
    ("company", "DEEPER", 0.0, 1.75, "D", "깊은 불황에서 DEEP을 넘은 몫을 더 세는 배수 (v60. 1998년에 맞춘 값 1.2, 1980년에는 0이 맞았다)"),
    ("korea", "RATE_CUT", 0.25, 0.75, "C", "늘어난 이자 중 덜 쓰는 몫"),
    ("korea", "PREC_LAG", 0.12, 1 / 2, "C", "실업률 변화를 알아채는 속도 (v64. 미국 조사 0.12)"),
    ("korea", "SETTLE", 0.015, 0.045, "D", "회사가 새 매출을, 가계가 새 실업률을 평소로 여기는 속도"),
    # 집
    ("Rule", "price", 0.75, 1.25, "C", "집값이 움직이는 속도 (2004~2015년 집값 기록이 허용하는 폭, price_fit.py)"),
    ("Rule", "rate", 0.0, 0.28, "B−", "대출금리 1%p에 집 보러 가는 사람이 주는 정도 (v64. 미국 보증 대출 가구 0.28, 소득 높은 가구 0)"),
    ("Rule", "hope", 1.25, 3.75, "D", "집값 기대가 사고팔 마음을 바꾸는 정도"),
    ("Rule", "fear", 0.75, 2.25, "D", "경기 걱정이 살 마음을 줄이는 정도"),
    ("Rule", "pull", 1.5, 4.5, "D", "집값이 오르면 살 마음이 주는 정도"),
    ("Rule", "push", 1.0, 3.0, "D", "집값이 오르면 팔 마음이 느는 정도"),
    ("Rule", "richer", 0.0, 0.15, "B", "집값 1%에 집주인이 더 쓰는 몫 (v64. 한국은행 0.02, 선진국 0.03~0.23)"),
    ("estate", "RSUP", 1.0, 3.0, "B", "집이 1% 더 있으면 월세·전세가 내리는 % (v64. 영국 주택부 2)"),
    ("estate", "PASS", 0.125, 0.375, "C", "대출금리 변화 중 전월세전환율로 가는 몫"),
    ("housing", "SUPPLY", 0.5, 1.5, "D", "남는 집 1%가 집값을 미는 세기 (v65에서 표에 넣음)"),
    ("deal", "LOCK", 0.9, 2.7, "C", "양도세가 늘 때 덜 내놓는 정도"),
    ("estate", "SPREAD_L", 3.0, 9.0, "D", "다주택자를 고를 때 자산 순위에 섞는 운 (크면 종부세 대상이, 작으면 역전세 때 빚내는 집주인이 실제에 가깝다)"),
    ("estate", "C1", 0.0, 0.4, "D", "1주택자 종부세 세액공제 평균 몫 (2025년 고지는 0.30)"),
    ("estate", "SPLIT", 0.26, 0.77, "C", "집을 둘 넘게 가진 집 중 부부가 나눠 가진 몫"),
    ("estate", "JOINT", 0.13, 0.38, "C", "1주택 집 중 공동명의인 몫"),
    # 물가·금리·바깥 (연구가 준 폭: EXPORT 0.35~1.13)
    ("money", "INVEST", 0.5, 1.5, "C", "실질금리 1%p에 투자가 주는 %"),
    ("money", "ADAPT", 0.15, 0.52, "B−", "지난 물가가 기대에 들어가는 몫 (v64. 정규철 2021의 0.19~0.52)"),
    ("money", "DEPOSIT", 0.25, 0.5, "B", "예금 금리가 한 달에 따라가는 몫 (v64. 2017~2026년 0.28~0.46)"),
    ("money", "DEP_PASS", 0.58, 0.78, "B", "기준금리 변화 중 예금 금리로 가는 몫 (v64)"),
    ("rate", "SMOOTH", 0.88, 0.96, "B", "중앙은행이 금리를 천천히 옮기는 정도"),
    ("industry", "IMPORT", 0.012, 0.036, "B", "환율 1%의 물가 효과"),
    ("industry", "EXPORT", 0.35, 1.13, "B", "수출의 환율 탄력성"),
    ("industry", "UIP", 0.0, 5.0, "B−", "금리 1%p에 원화가 강해지는 % (v64. 15개국 2.45, 8개국 1.1, 앞날 안내까지 5.1)"),
    ("industry", "TAXABLE", 0.64, 0.7, "B", "가계 소비 중 부가세가 붙는 몫 (v64. 2025년 기준 물가 가중치로 세면 0.64~0.70)"),
    ("industry", "VPASS", 0.5, 1.0, "B−", "부가세 변화가 값에 넘어가는 몫"),
    # 기업 이익·주가
    ("corp", "INVEST_CUT", 0.46, 2.56, "B−", "법인세율 1%p에 투자가 주는 % (v64. 한국 회사 자료의 짧은 반응과 긴 반응, 김학수 2017)"),
    ("corp", "CHIP_DART", 0.4, 0.7, "C", "과세표준 중 반도체 두 회사 몫"),
    ("corp", "LEVER_DART", 2.6, 4.3, "B", "매출 1%에 이익 % (다트 회사 패널)"),
    ("corp", "CHIP_BUST_DART", 0.1, 0.5, "B", "반도체 불황 때 이익 배수"),
    ("corp", "GROUP", 0.5, 1.0, "C", "상반기 실적으로 중간예납 내는 몫"),
    ("squeeze", "JOBS", 0.0, 0.37, "C", "떠안은 비용 1%에 고용이 주는 정도"),
    ("squeeze", "RENT", 0.05, 0.10, "B", "1인당 부가가치 1%에 임금 (Card 외 2018)"),
    ("squeeze", "UTIL", 0.4, 1.0, "C", "유가 비용 중 공기업이 떠안는 몫"),
    ("stocks", "RATE", 2.0, 8.0, "B", "기준금리 1%p에 주가 %"),
    ("stocks", "FOLLOW", 1 / 6, 1 / 2, "D", "주가가 목표를 따라가는 속도"),
    ("stocks", "MPC", 0.0065, 0.0195, "A/B", "평가이익 중 1년에 쓰는 몫"),
    ("stocks", "ELAST", 0.5, 1.5, "B", "거래비용 1%에 거래대금"),
    ("margin", "IMPACT", 2.5, 7.5, "B/D", "판 금액의 주가 압력"),
    ("dividend", "MPC_DIV", 0.18, 0.6, "B", "덜 낸 배당세 중 쓰는 몫 (v64. 스웨덴 0.39~0.60, 한국 평가이익 자산효과 비율로 줄이면 0.18)"),
    # 기름·원자재·에너지·탄소
    ("oil", "PASS", 0.011, 0.020, "B", "유가 1%의 물가 효과 (KDI 2026)"),
    ("oil", "EXPASS", 0.15, 0.45, "D", "에너지 값을 수출 값에 얹는 몫"),
    ("commodity.GRAIN", "pass_", 0.0125, 0.039, "B/C", "곡물 1%의 물가 효과 (김종진 외 2020 장기 0.039)"),
    ("commodity.GRAIN", "cpi_lag", 1 / 8, 3 / 8, "B/D", "곡물 값이 물가로 가는 속도"),
    ("commodity.METAL", "pass_", 0.0023, 0.0093, "D", "금속 1%의 물가 효과"),
    ("basket", "TOTAL", 0.011, 0.033, "B", "전기요금 1%의 물가 효과"),
    ("basket", "GTOTAL", 0.008, 0.024, "B", "도시가스 요금 1%의 물가 효과"),
    ("carbon", "IND", 0.085, 0.51, "C", "회사가 낸 탄소 값 중 물건 값에 얹는 몫"),
    # 자영업
    ("self_emp", "MARGIN", 0.126, 0.226, "C", "농가가 아닌 가게의 이자 전 이익률 (소상공인실태조사 2023년 전체 ~ 2024년 임차 소상공인)"),
    ("self_emp", "E", 1.0, 3.0, "D", "이익이 줄 때 폐업이 느는 정도"),
    ("self_emp", "CROWD", 0.25, 0.75, "D", "가게가 많을 때 매출을 나눠 갖는 정도"),
    # 외국인·계절근로·교육
    ("foreign", "EXPIRE", 0.25, 0.75, "D", "기간 만료로 나가는 몫"),
    ("foreign", "DEM_E", 1.5, 4.5, "D", "외국인을 찾는 수의 매출 탄력성"),
    ("foreign", "WAGE_E", -2.2, 0.6, "D", "외국인 1%p에 내국인 저임금 % (연구 폭)"),
    ("foreign", "EMP_E", -0.1, 0.2, "B", "외국인 1%p에 내국인 일자리 %"),
    ("foreign", "SPEND_IN", 0.23, 0.43, "A", "외국인이 한국에서 쓰는 몫 (v64. 생활비·주거비만 0.23, 저축까지 모두 한국에서 쓰면 0.43)"),
    ("seasonal", "OUT_E", 0.3, 0.9, "D", "일손 1%에 농산물 %"),
    ("seasonal", "PRICE_E", 0.75, 2.25, "D", "농산물 1%에 값 %"),
    ("education", "LABEL", 0.1, 0.6, "C", "바우처 꼬리표 효과 (v64. 미국 식료품 지원, 영국 난방비 지원)"),
    # 백테스트에서만 쓰는 숫자
    ("Rule", "memory", 0.05, 0.15, "D", "지난 분기 집값 변화를 믿고 시작하는 정도 (variables/mood.py)"),
)]
NUMBERS += [                                                      # 묶음에 같이 곱하는 숫자
    x("korea", "SHARE", 0.85, 1.1, "D", "분위별로 번 돈 중 쓰는 몫"),
    x("korea", "MPC", 0.75, 1.5, "A", "쿠폰·지원금 중 새 소비 (한국은행 2026 0.20, KDI 2020 0.26~0.36)"),
    x("estate", "SPEED", 0.4, 1.5, "C", "만기가 된 전세가 월세로 바뀌는 확률 (아래 끝은 Policy.wolse의 느린 쪽)"),
    x("money", "TAYLOR", 0.5, 1.5, "B", "중앙은행이 물가·경기·가계 빚에 반응하는 정도"),
    x("carbon", "SEMI", 0.5, 1.5, "B·C", "탄소 값에 배출이 주는 정도"),
    x("education", "EPS", 0.5, 1.5, "D", "학원비의 값 탄력성"),
]


def also(values):
    """불러올 때 다른 숫자에서 셈해 두는 숫자. 바탕이 바뀌면 같이 다시 셈한다. (파일, 이름) → 값."""
    get, out = lambda p, n: values.get((p, n), now(p, n)), {}
    if ("corp", "CHIP_DART") in values:
        import corp
        chip = np.arange(7) == 1
        out["corp", "SHARE_DART"] = corp._NONCHIP * (1 - get("corp", "CHIP_DART")) / corp._NONCHIP.sum() + get("corp", "CHIP_DART") * chip
    if ("oil", "PASS") in values:
        import oil
        out["oil", "RETAIL"] = get("oil", "PASS") / oil.W_V45
    return out


def target(place):
    """'파일' 또는 '파일.물건' → 이름이 달려 있는 곳."""
    name, _, part = place.partition(".")
    module = importlib.import_module(name)
    return getattr(module, part) if part else module


def now(place, name):
    """지금 값. 이름이 묶음이면 값도 묶음."""
    if isinstance(name, tuple):
        return tuple(now(place, n) for n in name)
    return getattr(Rule if place == "Rule" else target(place), name)


def times(value, k):
    if isinstance(value, dict):
        return {name: times(v, k) for name, v in value.items()}
    return tuple(v * k for v in value) if isinstance(value, tuple) else value * k


def flat(value):
    """값 하나, 묶음, 사전, 배수를 모두 숫자 한 줄로."""
    return np.hstack(list(value.values()) if isinstance(value, dict) else [getattr(value, "k", value)]).astype(float)


def between(a, b, u):
    return tuple(p + (q - p) * u for p, q in zip(a, b)) if isinstance(a, tuple) else a + (b - a) * u


def at(n, u):
    """숫자 n의 폭에서 u(0~1) 자리의 값. 0은 아래 끝, 0.5는 지금 값, 1은 위 끝."""
    mid = now(n.place, n.name)
    if isinstance(n.lo, X):
        return times(mid, between(n.lo.k, 1.0, 2 * u) if u < 0.5 else between(1.0, n.hi.k, 2 * u - 1))
    return between(n.lo, mid, 2 * u) if u < 0.5 else between(mid, n.hi, 2 * u - 1)


def draw(k, draws=DRAWS, numbers=None, wave=True):
    """k번째 뽑기(1부터): {(있는 곳, 이름): 값}. 언제 어디서 불러도 같다. 뽑기 수를 넘는 k는 다시 처음부터 돈다."""
    numbers, out, k = numbers or NUMBERS, {}, (k - 1) % draws
    for n in numbers:                                            # 이름으로 섞어서, 표에 숫자를 더하거나 순서를 바꿔도 다른 숫자의 뽑기는 그대로다
        salt = zlib.crc32(f"{n.place}.{n.name}".encode()) % 10 ** 6
        order = np.argsort(np.argsort(dice(2027, draws, salt, np.arange(draws))))   # 칸을 섞은 순서
        out[n.place, n.name] = at(n, (order[k] + 0.5) / draws)
    if wave:
        out["tide", "PATH"] = tide.path(k + 1, draws)            # 모두에게 한꺼번에 오는 집값 소식 (v65, tide.py)
    return out


@contextlib.contextmanager
def moved(values):
    """이 안에서만 숫자를 바꾼다. 행동 규칙(Rule)의 숫자는 바꿀 수 없으니 만들어서 돌려준다: with moved(...) as rule."""
    rule, flat = {}, {}
    for (place, name), v in {**values, **also(values)}.items():
        for n, one in zip(name, v) if isinstance(name, tuple) else ((name, v),):
            if place == "Rule":
                rule[n] = one
            else:
                flat[place, n] = one
    old = {key: now(*key) for key in flat}
    try:
        for (place, n), v in flat.items():
            setattr(target(place), n, v)
        yield Rule(**rule) if rule else None
    finally:
        for (place, n), v in old.items():
            setattr(target(place), n, v)


def ends(n):
    """숫자 하나를 아래 끝, 위 끝으로 옮긴 두 묶음."""
    return {(n.place, n.name): at(n, 0.0)}, {(n.place, n.name): at(n, 1.0)}


if __name__ == "__main__":
    text = lambda v: f"×{v.k:g}" if isinstance(v, X) else "·".join(f"{x:g}" for x in flat(v)) if len(flat(v)) < 4 else "묶음"
    for n in NUMBERS:
        print(f"{n.place + '.' + '·'.join(np.atleast_1d(n.name)):<26}{text(now(n.place, n.name)):>16}{text(n.lo):>12} ~ {text(n.hi):<12}{n.grade:<5}{n.why}")
    print(f"{len(NUMBERS)}개 (자료로 폭을 잰 것 {MEASURED}개)")
