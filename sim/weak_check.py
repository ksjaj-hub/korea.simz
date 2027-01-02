"""v64 확인: 근거가 약하던 숫자를 연구·통계로 바꾼 것이 그 자료와 맞는가, 그리고 숫자로는 못 고친 약점. 실행: python3 weak_check.py (코어 4개로 약 10초)

바꾼 숫자(Policy.numbers="v60"이면 모두 옛 값): Rule.spread .8 → .6, Rule.richer .05 → .02, money.DEPOSIT 1/6 → 1/3과 DEP_PASS .66, foreign.SPEND_IN .4 → .32,
estate.TURN .5 → .55, foreign.TAX_F .15 → .125, dividend.MPC_DIV .2 → .39, education.LABEL .3 → .45, deal의 처음 집 산 값(해마다 똑같이 → 실거래가지수의 실제 길. 그래서 맞춤 숫자 LOCK과 R0도 다시 잼),
education.spread(지수분포 → 감마분포 모양 2). 값은 그대로 두고 근거만 찾은 숫자는 docs/model_spec.md 6장의 'v64' 줄에 있다.

과거 자료 시험을 돌리기 전에 정한 기준 (2027-01-02)
1. 값은 모형 밖의 연구와 통계에서만 고른다. 백테스트 점수를 보고 고르지 않는다.
2. 집값 백테스트 22년 오차(backtest.py score)가 v60보다 0.1%p 넘게 커지면 그 까닭이 된 숫자를 옛 값으로 되돌리고 그대로 적는다.
3. Policy.numbers="v60"이면 v63과 끝자리까지 같다.
4. 아래 판정의 기준은 자료의 우연 폭이나 조사 값이다. 이미 값을 고를 때 본 자료라 '안 본 시험'이 아니라 '제대로 옮겼나' 확인이다. 안 본 시험은 (2)와 경기·전세 백테스트다.
"""
import csv, pathlib
from multiprocessing import Pool
import numpy as np
import deal, education, korea, money, verdict
from base import OWN, Policy, Rule, load

API = pathlib.Path(__file__).resolve().parent.parent / "data/api"
# 국토교통부 전국 주택 매매거래량 (천 건, 2013~2025년. 에너지경제 2020-01, 세계일보 2023-02, KB주택시장 리뷰 2026-02. 2015~2024년 평균 885로 맞춰 봄)
TRADES = dict(zip(range(2013, 2026), (852, 1005, 1194, 1053, 947, 856, 805, 1279, 1015, 509, 555, 643, 726)))
# 2024년 초중고 사교육비조사 표 14: 전체 학생 중 월 지출 구간의 몫 % (20만 미만, 20~30, 30~40, 40~50, 50~60, 60~70, 70~100, 100만 이상)
SPENT, EDGE, MIDDLE = np.array([12.8, 7.9, 8.9, 8.8, 8.8, 7.4, 14.2, 11.3]), (20, 30, 40, 50, 60, 70, 100), 12.0


def read(name, code):
    with open(API / name, encoding="utf-8-sig") as f:
        return {r["TIME"]: float(r["DATA_VALUE"]) for r in csv.DictReader(f) if code in (r["ITEM_CODE1"], "")}


def ols(y, *x):
    X = np.column_stack([np.ones(len(y)), *x])
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    e = y - X @ b
    return b, np.sqrt(np.diag(e @ e / (len(y) - X.shape[1]) * np.linalg.inv(X.T @ X)))


def deposit(speed, share):
    """2020년 1분기부터 실제 기준금리를 넣고 money.step의 식으로 예금 금리를 굴려, 실제 총수신금리(잔액)와 견준다 (%p, 상수는 맞춤)."""
    real = {t: v for t, v in read("ecos_weak.csv", "BEABAB2").items() if t >= "2020Q1"}
    base = read("ecos_base_rate.csv", "0101000") or {}
    months = [f"{t[:4]}{3 * int(t[5]) - 2 + k:02d}" for t in real for k in range(3)]
    rate = np.array([base[m] for m in months])
    dep, path = 0.0, []
    for r in rate:
        dep += speed * (share * (r - rate[0]) - dep)
        path.append(dep)
    path, y = np.reshape(path, (-1, 3)).mean(1), np.array(list(real.values()))
    return float(np.std(y - path)), y[-1] - y.min()


def volume(args):
    """모든 집의 집값 기대를 x만큼 바꾸고 여섯 달 거래와 그동안의 평균 기대."""
    seed, x = args
    w = korea.build(homes, seed, Policy(auto_rate=False), None, None if x == 0 else ("hope", x, np.arange(len(homes["income"]))))
    mind = []
    for _ in range(6):
        korea.step(w)
        mind.append(w.hope.mean())
    return sum(r["trades"] for r in w.log), np.mean(mind)


homes = load()

if __name__ == "__main__":
    r = Rule()
    w = korea.build(homes, 1, None, None, None)
    print("1. 소문: 들은 말 쪽으로 옮기는 몫")
    verdict.within("들은 말 쪽으로 옮기는 몫 (집 평균)", r.spread * w.trust.mean(), 0.37, 0.42, "조언의 무게 메타분석 0.39 (95% 0.37~0.42, 자료 129개, Bailey 외 2022)")

    print("2. 집값 기대: 주택가격전망CSI (한국은행, 2013-01~2026-12)")
    csi = np.array(list(read("ecos_weak.csv", "FMFB").values()))
    b, se = ols(csi[1:], csi[:-1])
    verdict.within("집값 기대가 다음 달까지 남는 몫", r.forget, b[1] - 1.645 * se[1], b[1] + 1.645 * se[1], f"CSI의 달마다 남는 몫 {b[1]:.3f}({se[1]:.3f})의 90% 폭")
    year = csi.reshape(-1, 12).mean(1)[:13]
    b, se = ols(np.log(list(TRADES.values())), (year - 100) / 100, np.arange(13.0))
    with Pool() as pool:
        got = np.array(pool.map(volume, [(s, x) for x in (0.1, -0.1) for s in range(1, 17)])).reshape(2, 16, 2).mean(1)
    model = np.log(got[0, 0] / got[1, 0]) / (got[0, 1] - got[1, 1])
    verdict.within("집값 기대 1(CSI 100포인트)에 늘어나는 거래 (로그)", model, b[1] - 1.645 * se[1], b[1] + 1.645 * se[1],
                   f"2013~2025년 거래량과 CSI {b[1]:.2f}({se[1]:.2f})",
                   known="모형은 기대가 커지면 집주인이 덜 내놓아 거래가 준다. 실제는 기대가 큰 해에 거래가 많다. Rule.hope 숫자가 아니라 파는 쪽 규칙의 모양이 문제다")

    print("3. 예금 금리: 2020년 1분기~2026년 3분기 총수신금리(잔액, 한국은행)")
    new, move = deposit(money.DEPOSIT, money.DEP_PASS)
    old, _ = deposit(money.DEPOSIT_V60, 1.0)
    print(f"   실제는 그동안 {move:.2f}%p까지 움직였다. 어긋남: v64 {new:.2f}%p, v60 {old:.2f}%p")
    verdict.within("예금 금리의 어긋남 (%p)", new, 0, 0.15, "실제 움직임 폭의 10분의 1쯤")

    print("4. 처음 집의 산 값: 아파트 실거래가격지수 (한국부동산원, 한국은행 ECOS 901Y089)")
    for name, path, real in (("서울", deal.ROSE_SEOUL, 93.5 / 35.6), ("전국", deal.ROSE_KOREA, 97.5 / 54.0)):
        seen = float(np.prod(1 + np.array(path[1:]) / 100))                     # 2026년을 빼고 2007-12 → 2025-12
        first = {"서울": 1.052, "전국": 1.046}[name]                             # 2007년
        verdict.near(f"{name} 아파트값 2006-12 → 2025-12 (배)", seen * first, real, 0.03, "지수 원자료의 두 끝")
    own = (w.tenure == OWN) & (w.value > 0)
    print(f"   산 값 / 지금 값 가운데: 서울 {np.median((w.basis / w.value)[own & (w.region == 0)]):.2f}, 그 외 {np.median((w.basis / w.value)[own & (w.region == 1)]):.2f}")
    verdict.within("사는 집을 산 지 몇 년 (평균)", float(-w.got[own].mean() / 12), 9, 13, "2024년 주거실태조사 자가 가구 평균 거주기간 11.5년(2023년 11.1년)")

    print("5. 학원비 세액공제: 한도(학생 1명 월 25만) 아래에서 쓰는 돈의 몫")
    k = w.kids > 0
    m = education.per_kid(w, w.fee_base)
    below, used = education.spread(w, m)
    paid = (w.kids * w.edu_P * m)[k]
    share = SPENT / SPENT.sum()
    mids = np.array([MIDDLE, 25, 35, 45, 55, 65, 85, 130.0])
    real = (share[0] * MIDDLE + share[1] / 2 * 22.5) / (share * mids).sum()
    verdict.near("한도 아래에서 쓰는 돈의 몫", float((below[k] * paid).sum() / paid.sum()), real, 0.25, f"2024년 조사 지출 구간으로 셈한 {real:.3f} (구간 가운데 값은 어림)")
    verdict.done()
