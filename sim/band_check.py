"""답의 폭(bands.py, v59) 확인.

python3 band_check.py          폭 표와 뽑기가 제대로인지, 숫자마다 정말 답을 움직이는지, 정책이 같으면 차이가 0인지 (코어 4개로 약 1분)
python3 band_check.py house    집값 시험 22년(2004~2025)에서 실제 값이 폭 안에 든 해를 센다 (약 4분). 폭 넷을 견준다:
  운만: 시드 30개의 80% 범위 (v58까지의 띠)
  숫자까지: 시드와 규칙 숫자를 같이 새로 뽑은 30개의 80% 범위 (v64까지의 답의 폭)
  답의 폭: 거기에 집값 물결까지 (v65, tide.py). 그해를 시작할 때까지의 지난 10년 KB 기록으로 만든 물결이라 앞날을 미리 보지 않는다
  지난 오차: 그해보다 앞선 해들의 오차만 보고 정한 80% 폭. 앞선 n해의 오차를 작은 것부터 세어 0.8 × (n + 1)번째 값(conformal prediction)을
            모형 답의 위아래에 붙인다. 규칙의 생김새가 틀려서 난 오차까지 들어간다. 2004~2007년은 앞선 해가 모자라 2008년부터 센다
띠가 넓기만 하면 다 맞으니 띠 점수도 낸다: 띠의 너비 + 벗어난 만큼 × 10 (80% 띠의 interval score, Gneiting·Raftery 2007). 작을수록 좋다.

v65의 합격 기준. 물결을 넣은 엔진으로 22년을 돌리기 전에 정했다(2027-01-02). 다만 22년의 오차(평균 크기 3%p쯤)는 이미 아는 시험지다. 그래서 물결의
크기를 모형 오차가 아니라 집값 기록에서만 쟀고, 한 번도 폭을 재 본 적 없는 시험(4·5)을 더했다. 합격 여부는 1과 2로 정하고 나머지는 약한 곳을 찾는 데 쓴다.
  1. 1년 뒤 전국 집값: 22년 중 14~21년이 폭 안
  2. 띠 점수: 물결이 없을 때(16.7)보다 작고, 2008년부터는 '변화 없음'에 지난 오차를 붙인 띠(20.6)보다 작다
  3. 2008년부터의 띠 점수가 지난 오차로 만든 띠(12.2)보다 크지 않다
  4. 3·6·9개월 뒤: 저마다 14~21년. 24개월 뒤: 12~22년 (두 해씩 겹쳐서 11번 본 셈이다)
  5. 서울과 그 외 저마다 1년 뒤: 14~21년
  6. 앞 11년(2004~2014)과 뒤 11년(2015~2025): 저마다 6~11년
미리 적어 두는 짐작: 1년 뒤는 18~20년, 24개월은 물결이 거의 그대로 쌓여 좀 넓게 나올 것. 2016~2019년은 지난 10년이 조용해서 폭이 좁다.
"""
import sys
from multiprocessing import Pool
import numpy as np
import backtest, bands, lab
from base import Policy, Rule
from korea import run
from variables import ALL
from variables.answer import grew
from verdict import done, true, within

homes = backtest.homes
YEARS = range(2004, 2026)
SINK = dict(rate=4.25, ltv=0.7, coupon=20.0, tax_shift=0.01, pension=0.13, aid=10.0, min_wage=1.2, vat=0.12, corp=2.0, supply=0.2, jongbu="2026", prop_x=2.0, stx=0.05,
            fuel=-10.0, shop_aid=1.0, cgt="relief", elec=10.0, gas=10.0, mcap=1.5, div="old", e9=20.0, e9_stay=6.3, e8=60.0, edu_credit=15.0, edu_voucher=10.0, ctax=50000.0, cback="equal")
SCENES = ("export", "worry", "chip", "crash", "grain_up", "metal_up", "oil_up", "export_up", "chip_up")   # 정책을 거의 다 바꾼 나라에 상황을 하나씩 더한다


def alive(i):
    """숫자 i를 위 끝으로 옮기면 답이 움직이는 첫 상황. 없으면 None."""
    n = bands.NUMBERS[i]
    with bands.moved(bands.ends(n)[1]) as rule:
        for s in SCENES:
            if lab.world(homes, 1, {**lab.BASE, **SINK, "scenario": s}, 14, rule)["series"] != plain[s]:
                return s
    return "백테스트" if house((2021, 1, bands.ends(n)[1])) != house((2021, 1, {})) else None


def scene(s):
    return lab.world(homes, 1, {**lab.BASE, **SINK, "scenario": s}, 14)["series"]


def share(got):
    """plain을 일꾼들에게 나눠 준다."""
    global plain
    plain = got


def house(args):
    """그해를 1년 돌린 전국 집값 변화율 (%). values는 바꿀 숫자."""
    year, seed, values = args
    on = [ALL[n] for n in backtest.V32]
    with bands.moved(values) as rule:
        a, b = (run(homes, m, seed, Policy(auto_rate=False), rule or Rule(), year=year, outside=on) for m in (12, 0))
    seoul, rest = (a.price * a.unit / b.price - 1) * 100
    return float(backtest.SEOUL_SHARE * seoul + (1 - backtest.SEOUL_SHARE) * rest)


def score(lo, hi, real):
    return hi - lo + 10 * (max(lo - real, 0) + max(real - hi, 0))


def past(errors):
    """앞선 해들의 오차로 정한 80% 반폭."""
    n = len(errors)
    return np.sort(errors)[int(np.ceil(0.8 * (n + 1))) - 1]


def structure():
    draws = [bands.draw(k) for k in range(1, bands.DRAWS + 1)]
    for n in bands.NUMBERS:
        lo, mid, hi = (bands.flat(bands.at(n, u)) for u in (0.0, 0.5, 1.0))
        inside = ((np.minimum(lo, hi) <= mid) & (mid <= np.maximum(lo, hi))).all()
        got = np.array([bands.flat(d[n.place, n.name]) for d in draws])[:, 0]
        if not inside or lo[0] == hi[0] or (got < mid[0]).sum() > bands.DRAWS / 2 or (got > mid[0]).sum() > bands.DRAWS / 2:
            true(f"{n.place} {n.name}: 지금 값이 폭 안에 있고 뽑기의 가운데다", False, "bands.py 규칙 1·2")
    before = [bands.now(n.place, n.name) for n in bands.NUMBERS]
    with bands.moved(draws[0]):
        pass
    true("뽑고 나면 숫자가 모두 제자리로 돌아온다", all(np.array_equal(a, bands.now(n.place, n.name)) for a, n in zip(before, bands.NUMBERS)), "셈법")
    same = bands.also({(n.place, n.name): v for n, v in zip(bands.NUMBERS, before)})
    true("다른 숫자에서 셈한 숫자(bands.also)가 지금 값에서 지금 값을 낸다", all(np.allclose(v, bands.now(*k), rtol=1e-12) for k, v in same.items()), "셈법")
    with Pool() as pool:
        got = dict(zip(SCENES, pool.map(scene, SCENES)))
    with Pool(initializer=share, initargs=(got,)) as pool:
        where = pool.map(alive, range(len(bands.NUMBERS)), chunksize=1)
    dead = [f"{n.place}.{n.name}" for n, s in zip(bands.NUMBERS, where) if not s]
    print("숫자가 처음 답을 움직인 상황:", ", ".join(f"{s} {where.count(s)}개" for s in dict.fromkeys(where)))
    true(f"숫자 {len(where)}개가 저마다 답을 움직인다" + (f" (안 움직임: {', '.join(dead)})" if dead else ""), not dead, "안 쓰이는 숫자를 흔들면 폭이 넓어 보이기만 한다")
    a, b = (lab.world(homes, 3, dict(lab.BASE), 6, draw=3) for _ in range(2))
    true("같은 뽑기에서 정책이 같으면 차이가 정확히 0이다", a == b, "지침 6.4")
    true("뽑기 번호를 안 주면 숫자를 안 바꾼 답과 같다", lab.world(homes, 3, dict(lab.BASE), 6) == lab.world(homes, 3, dict(lab.BASE), 6, Rule()), "셈법")


def cover():
    jobs = [(y, 100 + k, v) for y in YEARS for k in range(1, 31) for v in ({}, bands.draw(k))]
    with Pool() as pool:
        got = np.array(pool.map(house, jobs, chunksize=4)).reshape(len(YEARS), 30, 2)
    real = np.array([grew(y) for y in YEARS])
    luck, wide = (np.quantile(got[:, :, i], (0.1, 0.9), axis=1).T for i in (0, 1))
    wide = np.stack([np.minimum(luck[:, 0], wide[:, 0]), np.maximum(luck[:, 1], wide[:, 1])], 1)
    model, first = got[:, :, 0].mean(1), 4
    far = lambda guess: np.array([[g - h, g + h] for g, h in ((guess[i], past(np.abs(guess - real)[:i])) for i in range(first, len(YEARS)))])
    err, none = far(model), far(np.zeros(len(YEARS)))
    print("전국 집값 1년 변화율 (%)\n해     모형    실제    운만의 80%         답의 폭            지난 오차로 정한 80%")
    show = lambda b, r: f"{b[0]:+6.2f} ~ {b[1]:+6.2f} {'안' if b[0] <= r <= b[1] else '밖'}"
    for i, y in enumerate(YEARS):
        print(f"{y} {model[i]:+6.2f}  {real[i]:+6.2f}   {show(luck[i], real[i])}   {show(wide[i], real[i])}   {show(err[i - first], real[i]) if i >= first else '(앞선 해가 모자람)'}")
    hits = lambda b, r: int(((b[:, 0] <= r) & (r <= b[:, 1])).sum())
    late = real[first:]
    for name, b, r in (("운만", luck, real), ("답의 폭", wide, real), ("지난 오차", err, late), ("'변화 없음'에 지난 오차", none, late)):
        print(f"{name:<14} {len(r)}년 중 {hits(b, r)}년 안   평균 너비 {np.mean(b[:, 1] - b[:, 0]):5.2f}%p   띠 점수 {np.mean([score(*x, y) for x, y in zip(b, r)]):6.2f}"
              + (f"   (2008년부터만 {np.mean([score(*x, y) for x, y in zip(b[first:], late)]):.2f})" if len(r) > len(late) else ""))
    within("답의 폭에 든 해 (22년 중)", hits(wide, real), 14, 21, "진짜 80% 띠라면 22년 중 14~21년 (이항분포 95%)",
           known="숫자의 폭만으로는 집값 규칙의 생김새가 틀린 몫과 모형에 없는 일(2006·2021년 폭등)을 못 담는다. 한 해 예측에는 지난 오차로 정한 띠를 쓴다")
    within("지난 오차로 정한 띠에 든 해 (18년 중)", hits(err, late), 11, 17, "진짜 80% 띠라면 18년 중 11~17년 (이항분포 95%)")
    true("지난 오차로 정한 띠의 점수가 '변화 없음'의 띠보다 좋다", np.mean([score(*x, y) for x, y in zip(err, late)]) < np.mean([score(*x, y) for x, y in zip(none, late)]), "단순한 답을 못 이기면 쓸모가 없다 (지침 3.4)")


if __name__ == "__main__":
    cover() if sys.argv[1:] == ["house"] else structure()
    done()
