"""v48~v57 확인: 논문·통계로 바꾼 숫자(Policy.numbers)를 모두 껐을 때(v45), v49의 셋만 껐을 때(v48), v49의 셋까지 켰을 때(v49), 은행의 대출 조임(Policy.credit)까지 켰을 때(v50), 최저임금에 줄어드는 일자리(labor.ELAST)까지 바꿨을 때(v51), 줄어드는 근로시간(labor.HOURLOSS)까지 넣었을 때(v52), 큰 불황에 줄어드는 투자(Policy.invest)까지 넣었을 때(v54), 매출이 늘면 더 뽑는 회사(Policy.hire)까지 넣었을 때(v55) 같은 실험의 답을 나란히 낸다.
기준 세계와의 차이, 시드 8개 평균. 실행: python3 numbers_check.py (코어 4개로 약 2분)
python3 numbers_check.py range: 새 숫자를 하나씩 폭의 양 끝으로 옮겨, 시드 폭과 숫자 폭을 따로 낸다 (약 35분)
python3 numbers_check.py joint 200: bands.py의 숫자를 한꺼번에 200번 새로 뽑아 답의 폭과, 폭을 가장 크게 가르는 숫자를 낸다 (v59, 약 15분. 수를 안 적으면 화면과 같은 30번, 약 4분)"""
import functools, sys
from multiprocessing import Pool
import numpy as np
import bands, korea, lab, verdict
from base import Policy, load

homes = load()
SEEDS = range(1, 9)
MODES = (("v45", dict(onset="off", origin="off", numbers="off", credit="off", invest="off", hire="off", wealth="off", depth="off")), ("v48", dict(onset="off", origin="off", numbers="v48", credit="off", invest="off", hire="off", wealth="off", depth="off")), ("v49", dict(onset="off", origin="off", numbers="v50", credit="off", invest="off", hire="off", wealth="off", depth="off")), ("v50", dict(onset="off", origin="off", numbers="v50", invest="off", hire="off", wealth="off", depth="off")), ("v51", dict(onset="off", origin="off", numbers="v51", invest="off", hire="off", wealth="off", depth="off")), ("v52", dict(onset="off", origin="off", numbers="v60", invest="off", hire="off", wealth="off", depth="off")), ("v54", dict(onset="off", origin="off", numbers="v60", invest="v54", hire="off", wealth="off", depth="off")), ("v55", dict(onset="off", origin="off", numbers="v60", invest="v54", wealth="off", depth="off")), ("v57", dict(onset="off", origin="off", numbers="v60", invest="v54", depth="off")), ("v60", dict(onset="off", origin="off", numbers="v60", invest="v54")), ("v61", dict(onset="off", numbers="v60", invest="v54")), ("v63", dict(numbers="v60")), ("v64", {}))
CASES = {                                                         # 이름: (기준에도 넣는 것, 정책)
    "금리 +1%p (고정)": (dict(auto=False), dict(rate=4.25)), "소득세 +1%p": ({}, dict(tax_shift=0.01)), "국민연금 13%": ({}, dict(pension=0.13)),
    "부가세 12%": ({}, dict(vat=0.12)), "재산세 2배": ({}, dict(prop_x=2.0)), "탄소세 5만원": ({}, dict(ctax=50000.0)), "최저임금 12,000원": ({}, dict(min_wage=1.2)),
    "서울 LTV 70%": ({}, dict(ltv=0.7)), "경기 걱정": ({}, dict(scenario="worry")), "경기 걱정에 쿠폰 20만": (dict(scenario="worry"), dict(coupon=20.0)),
    "수출 급감": ({}, dict(scenario="export")), "반도체 불황": ({}, dict(scenario="chip")), "수출 급증": ({}, dict(scenario="export_up")), "반도체 호황": ({}, dict(scenario="chip_up")), "유가 +30%": ({}, dict(scenario="oil_up"))}
SHOW = (("소비 1년%", "demand", 12), ("소비 2년%", "demand", 24), ("실업 2년%p", "jobless", 24), ("물가 1년%p", "cpi", 12),
        ("서울집값 2년%", "seoul", 24), ("코스피 1년%", "kospi", 12), ("살림 2년 조", "fiscal", 24))
# 경제학 교과서와 연구가 방향을 두고 다투지 않는 것만 (v59): 실험마다 (보는 것, 오르면 1, 내리면 −1). 최저임금의 소비처럼 연구가 엇갈리는 것은 넣지 않는다
SIGNS = {"금리 +1%p (고정)": (("demand", -1), ("cpi", -1), ("seoul", -1)), "소득세 +1%p": (("demand", -1), ("fiscal", 1)), "국민연금 13%": (("demand", -1), ("fiscal", 1)),
         "부가세 12%": (("demand", -1), ("cpi", 1), ("fiscal", 1)), "재산세 2배": (("demand", -1), ("seoul", -1), ("fiscal", 1)), "탄소세 5만원": (("demand", -1), ("cpi", 1), ("fiscal", 1)),
         "최저임금 12,000원": (("cpi", 1), ("jobless", 1)), "서울 LTV 70%": (("seoul", 1),), "경기 걱정": (("demand", -1), ("cpi", -1)), "경기 걱정에 쿠폰 20만": (("demand", 1), ("fiscal", -1)),
         "수출 급감": (("demand", -1), ("jobless", 1), ("fiscal", -1)), "수출 급증": (("demand", 1), ("jobless", -1), ("fiscal", 1)), "반도체 호황": (("demand", 1), ("jobless", -1), ("kospi", 1), ("fiscal", 1)), "반도체 불황": (("demand", -1), ("jobless", 1), ("kospi", -1), ("fiscal", -1)), "유가 +30%": (("demand", -1), ("cpi", 1))}
RANGE = [n[:4] for n in bands.NUMBERS[:bands.MEASURED]]          # 자료로 폭을 잰 숫자: 있는 파일, 이름, 낮은 끝, 높은 끝 (v59부터 bands.py 한 곳에 적는다)


def key(c):
    return tuple(sorted(c.items()))


def one(args):
    c, mode, seed, *change = args                                 # change: 바꿀 숫자 (있는 곳, 이름, 값). mode가 None이면 화면의 기준(2027년 제도), 아니면 판끼리 견주려고 2026년 제도
    korea.Policy = functools.partial(Policy, **dict(mode or ()))  # lab.world가 만드는 기본 정책의 스위치만 바꾼다
    base = lab.BASE if mode is None else lab.BASE26
    with bands.moved({change[:2]: change[2]} if (change := tuple(change)) else {}) as rule:
        s = lab.world(homes, seed, {**base, **dict(c)}, 24, rule)["series"]
    return [s[k][m - 1] for _, k, m in SHOW]                      # 첫 칸이 한 달 뒤


def drawn(args):
    """규칙 숫자를 draws번 중 k번째로 새로 뽑은 나라 (v59)."""
    c, k, draws = args
    with bands.moved(bands.draw(k, draws)) as rule:
        s = lab.world(homes, k, {**lab.BASE, **dict(c)}, 24, rule)["series"]
    return [s[key][m - 1] for _, key, m in SHOW]


def joint(draws):
    """실험마다: 지금 숫자의 답과 운만의 80% 범위(시드 30개), 숫자까지 새로 뽑은 80% 범위, 그 범위를 가장 크게 가르는 숫자 셋(뽑은 자리와 답의 순위 상관)."""
    worlds = list(dict.fromkeys(key(c) for b, p in CASES.values() for c in (b, {**b, **p})))
    with Pool() as pool:
        luck = np.array(pool.map(one, [(c, None, s) for s in range(1, 31) for c in worlds], chunksize=2)).reshape(30, len(worlds), -1)
        far = np.array(pool.map(drawn, [(c, k, draws) for k in range(1, draws + 1) for c in worlds], chunksize=2)).reshape(draws, len(worlds), -1)
    rank = lambda a: np.argsort(np.argsort(a, 0), 0)
    place = rank(np.array([[np.mean(bands.flat(v)) for v in bands.draw(k, draws).values()] for k in range(1, draws + 1)]))
    names = ["·".join(np.atleast_1d(n.name)) for n in bands.NUMBERS] + ["집값 물결"]
    q = lambda a: np.quantile(a, (0.1, 0.5, 0.9))
    for title, (b, p) in CASES.items():
        d, e = (g[:, worlds.index(key({**b, **p}))] - g[:, worlds.index(key(b))] for g in (luck, far))
        print(title)
        for i, (name, _, _) in enumerate(SHOW):
            s, w = q(d[:, i]), q(e[:, i])
            lo, hi = min(s[0], w[0]), max(s[2], w[2])
            r = np.nan_to_num(np.corrcoef(place.T, rank(e[:, i]))[-1, :-1])
            top = np.argsort(-np.abs(r))[:3]
            print(f"  {name:<12}{s[1]:+8.2f}   운만 {s[0]:+.2f} ~ {s[2]:+.2f}   답의 폭 {lo:+.2f} ~ {hi:+.2f}{'  방향 모름' if lo < 0 < hi else ''}   " + " ".join(f"{names[j]} {r[j]:+.1f}" for j in top))


def spans():
    """실험마다: 평균, 시드 폭(8개의 최소~최대), 숫자 폭(RANGE의 24가지를 하나씩 폭의 양 끝으로 옮긴 48개 평균의 최소~최대)과 그 끝을 만든 숫자."""
    changes = [()] + [(place, name, v) for place, name, *ends in RANGE for v in ends]
    worlds = list(dict.fromkeys(key(c) for b, p in CASES.values() for c in (b, {**b, **p})))
    with Pool(4) as pool:
        got = np.array(pool.map(one, [(c, None, s, *x) for x in changes for c in worlds for s in SEEDS], chunksize=4)).reshape(len(changes), len(worlds), len(SEEDS), -1)
    for title, (b, p) in CASES.items():
        d = got[:, worlds.index(key({**b, **p}))] - got[:, worlds.index(key(b))]
        print(title)
        for i, (name, _, _) in enumerate(SHOW):
            m = d[:, :, i].mean(1)
            lo, hi = m.argmin(), m.argmax()
            print(f"  {name:<12}{m[0]:+8.2f}   시드 폭 {d[0, :, i].min():+.2f} ~ {d[0, :, i].max():+.2f}   숫자 폭 {m[lo]:+.2f} ({' '.join(map(str, changes[lo][1:]))}) ~ {m[hi]:+.2f} ({' '.join(map(str, changes[hi][1:]))})")


if __name__ == "__main__":
    if sys.argv[1:] == ["range"]:
        sys.exit(spans())
    if sys.argv[1:2] == ["joint"]:
        sys.exit(joint(int(sys.argv[2]) if sys.argv[2:] else bands.DRAWS))
    need = list(dict.fromkeys((key(c), key(mode)) for b, p in CASES.values() for c in (b, {**b, **p}) for _, mode in MODES))
    with Pool(4) as pool:
        got = np.array(pool.map(one, [(c, mode, s) for c, mode in need for s in SEEDS], chunksize=1)).reshape(len(need), len(SEEDS), -1)
    got = dict(zip(need, got))
    print("기준 세계      " + "  ".join(f"{n}" for n, _, _ in SHOW))
    for name, mode in MODES:
        print(f"  {name}        " + "  ".join(f"{v:>{len(n) + 2}.2f}" for v, (n, _, _) in zip(got[key({}), key(mode)].mean(0), SHOW)))
    print("\n정책·상황 하나만 바꿨을 때 차이")
    for title, (b, p) in CASES.items():
        for name, mode in MODES:
            d = (got[key({**b, **p}), key(mode)] - got[key(b), key(mode)]).mean(0)
            print(f"  {title if name == 'v45' else '':<16}{name}  " + "  ".join(f"{n} {v:+.2f}" for v, (n, _, _) in zip(d, SHOW)))
        now = {k: (n, x) for x, (n, k, _) in reversed(list(zip(d, SHOW)))}   # 지금 판의 답 (소비는 1년, 실업은 2년)
        for k, sign in SIGNS[title]:
            verdict.true(f"{title}: {now[k][0]} {now[k][1]:+.2f}, {'오름' if sign > 0 else '내림'}", now[k][1] * sign > 0, "방향을 두고 다투지 않는 것")
    verdict.done()
