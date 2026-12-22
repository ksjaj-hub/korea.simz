"""v48 확인: 논문·통계로 바꾼 숫자 15개(Policy.numbers)를 껐을 때(v45)와 켰을 때(v48) 같은 실험의 답을 나란히 낸다.
기준 세계와의 차이, 시드 8개 평균. 실행: python3 numbers_check.py (코어 4개로 약 1분)"""
import functools
from multiprocessing import Pool
import numpy as np
import korea, lab
from base import Policy, load

homes = load()
SEEDS = range(1, 9)
MODES = (("v45", "off"), ("v48", "2026"))
CASES = {                                                         # 이름: (기준에도 넣는 것, 정책)
    "금리 +1%p (고정)": (dict(auto=False), dict(rate=4.25)), "소득세 +1%p": ({}, dict(tax_shift=0.01)), "국민연금 13%": ({}, dict(pension=0.13)),
    "부가세 12%": ({}, dict(vat=0.12)), "재산세 2배": ({}, dict(prop_x=2.0)), "탄소세 5만원": ({}, dict(ctax=50000.0)), "최저임금 12,000원": ({}, dict(min_wage=1.2)),
    "서울 LTV 70%": ({}, dict(ltv=0.7)), "경기 걱정": ({}, dict(scenario="worry")), "경기 걱정에 쿠폰 20만": (dict(scenario="worry"), dict(coupon=20.0)),
    "수출 급감": ({}, dict(scenario="export")), "반도체 불황": ({}, dict(scenario="chip")), "유가 +30%": ({}, dict(scenario="oil_up"))}
SHOW = (("소비 1년%", "demand", 12), ("소비 2년%", "demand", 24), ("실업 2년%p", "jobless", 24), ("물가 1년%p", "cpi", 12),
        ("서울집값 2년%", "seoul", 24), ("코스피 1년%", "kospi", 12), ("살림 2년 조", "fiscal", 24))


def key(c):
    return tuple(sorted(c.items()))


def one(args):
    c, mode, seed = args
    korea.Policy = functools.partial(Policy, numbers=mode)        # lab.world가 만드는 기본 정책의 스위치만 바꾼다
    s = lab.world(homes, seed, {**lab.BASE, **dict(c)})["series"]
    return [s[k][m - 1] for _, k, m in SHOW]                      # 첫 칸이 한 달 뒤


if __name__ == "__main__":
    need = list(dict.fromkeys((key(c), mode) for b, p in CASES.values() for c in (b, {**b, **p}) for _, mode in MODES))
    with Pool(4) as pool:
        got = np.array(pool.map(one, [(c, mode, s) for c, mode in need for s in SEEDS], chunksize=1)).reshape(len(need), len(SEEDS), -1)
    got = dict(zip(need, got))
    print("기준 세계      " + "  ".join(f"{n}" for n, _, _ in SHOW))
    for name, mode in MODES:
        print(f"  {name}        " + "  ".join(f"{v:>{len(n) + 2}.2f}" for v, (n, _, _) in zip(got[key({}), mode].mean(0), SHOW)))
    print("\n정책·상황 하나만 바꿨을 때 차이")
    for title, (b, p) in CASES.items():
        for name, mode in MODES:
            d = (got[key({**b, **p}), mode] - got[key(b), mode]).mean(0)
            print(f"  {title if name == 'v45' else '':<16}{name}  " + "  ".join(f"{n} {v:+.2f}" for v, (n, _, _) in zip(d, SHOW)))
