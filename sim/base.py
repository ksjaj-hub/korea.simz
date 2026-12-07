"""공통 부품: 나라 상태(World), 주사위, 정책. 금액은 모두 만원, 집 하나 = 실제 약 1만 가구."""
from dataclasses import dataclass, field
from pathlib import Path
import numpy as np

YOUNG, FORTY, FIFTY, OLD = range(4)
SEOUL, REST = range(2)
OWN, JEONSE, RENT = range(3)
U = np.uint64


def dice(seed, month, what, ids):
    """0~1 주사위. (나라 번호, 달, 행동, 집)마다 따로 있어서 한 집이 달라져도 남의 운은 그대로다."""
    with np.errstate(over="ignore"):
        x = np.asarray(ids).astype(U) * U(0x9E3779B97F4A7C15) + U(seed) * U(0xBF58476D1CE4E5B9) \
            + U(month) * U(0x94D049BB133111EB) + U(what) * U(0xD6E8FEB86659FD93)
        for shift in (30, 27):
            x = (x ^ (x >> U(shift))) * U(0xBF58476D1CE4E5B9)
        x ^= x >> U(31)
    return (x >> U(11)).astype(float) * 2.0 ** -53


@dataclass
class Policy:
    """정부와 은행이 바꿀 수 있는 것. 실제 2026년 제도를 단순하게 옮겼다."""
    start_rate: float = 3.25                       # 한국은행 기준금리 (2026-11-26)
    shock: float = 0.0                             # 첫 달에 갑자기 바꾸는 금리 (%p)
    auto_rate: bool = True                         # 중앙은행이 경기를 보고 금리를 바꾼다
    ltv: tuple = (0.40, 0.70)                      # 집값 대비 대출 한도 (서울=규제지역, 그 외)
    dsr: tuple = (0.40, 0.40)                      # 1년 원리금 / 1년 소득 한도 (서울, 그 외)
    cap: bool = True                               # 서울 집값 구간별 대출 금액 상한
    stress: tuple = (3.0, 1.5)                     # 한도 계산 때 더하는 금리 (%p)
    benefit: bool = True                           # 실업급여
    coupon: float = 0.0                            # 불황 때 1인당 소비쿠폰 (만원)


@dataclass
class Rule:
    """통계가 없어 정한 행동 규칙. tune.py가 맞춘 값은 (맞춤)으로 표시."""
    talk: float = 0.7
    spread: float = 0.8
    forget: float = 0.9
    news: float = 2.0
    cut: float = 0.2            # 걱정이 최대일 때 줄이는 소비
    quit: float = 0.006         # 매달 일을 그만두거나 잃는 비율
    find: float = 0.2775          # 매달 새 일을 찾는 비율 (맞춤)
    buy: tuple = (0.0374, 0.0343)   # 세입자가 집을 보러 가는 비율, 서울과 그 외 (맞춤)
    sell: float = 0.0064         # 집주인이 집을 내놓는 비율 (맞춤)
    price: float = 1.0          # 살 사람이 많을 때 집값이 오르는 속도
    rate: float = 0.15          # 대출금리 1%p가 오르면 집 보러 가는 사람이 줄어드는 정도
    memory: float = 0.1         # 시작할 때 지난 분기 집값 변화를 얼마나 믿나 (variables/mood.py)


@dataclass
class World:
    seed: int
    policy: Policy
    rule: Rule
    month: int = 0
    demand: float = 1.0         # 전체 소비 (시작 = 1)
    last_demand: float = 1.0
    treasury: float = 0.0       # 정부 금고의 변화
    log: list = field(default_factory=list)


def load(path=Path(__file__).with_name("homes.csv")):
    raw = np.genfromtxt(path, delimiter=",", names=True)
    return {k: raw[k].astype(int) if k in ("age", "region", "size", "tenure") else raw[k] for k in raw.dtype.names}
