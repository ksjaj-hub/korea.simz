"""실제 통계에 맞춰 가상 가구 2만 2,500집(한 집 = 실제 약 1천 가구)을 만든다. 실존 인물 자료는 쓰지 않는다.
방법: 표의 합계가 실제와 맞을 때까지 칸마다 비율을 조금씩 고친다 (반복비례조정, IPF)."""
import json
import numpy as np

N = 22500                                                    # 한 집 = 실제 약 1천 가구 (v3까지 2,250집, 1만 가구)
rng = np.random.default_rng(2026)
AGE = ["39세 이하", "40대", "50대", "60세 이상"]
REG = ["서울", "서울 밖"]
SIZE = ["1인", "2인", "3인", "4인 이상"]
TEN = ["자가", "전세", "월세·기타"]

norm = lambda x: np.array(x, float) / np.sum(x)
age = norm([18.2, 17.9, 21.9, 42.1])                         # 가계금융복지조사 2026
size = norm([824.4, 662.4, 421.9, 340.8])                    # 인구주택총조사 2025 (만 가구)
seoul = 419.5 / 2249.5                                       # 무주택 216.9만 / 51.7%
ten_all = np.array([.570, .133, .297])                       # 총조사 표본 2025
ten_seoul = np.array([.420, .217, .363])
reg_ten = np.vstack([ten_seoul * seoul, ten_all - ten_seoul * seoul])
own_size = np.array([.329, .679, .740, .773])                # 주택소유통계 2025
own_age = np.array([.265, .609, .659, .690])                 # 39세 이하와 60세 이상은 세부 연령을 합쳐 추정
fit = lambda rate, w: rate * .570 / (rate * w).sum()         # '소유'를 '자가 거주' 전체 비율에 맞춤
own_size, own_age = fit(own_size, size), fit(own_age, age)

# 나이와 가구원 수의 관계는 표를 못 구해 상식적인 시작값만 주고, 나머지는 합계로 맞춘다
seed = np.array([[3, 1, 1, 1], [1.3, 1, 1.4, 2.2], [1.2, 1.2, 1.5, 1.4], [1.6, 2, .8, .4]])
P = np.einsum("as,rt->arst", seed, reg_ten)
def scale(P, axes, target):
    cur = P.sum(axis=tuple(i for i in range(4) if i not in axes), keepdims=True)
    shape = [P.shape[i] if i in axes else 1 for i in range(4)]
    return P * target.reshape(shape) / cur
def scale_own(P, axis, w, rate):
    for part, target in ((slice(0, 1), w * rate), (slice(1, 3), w * (1 - rate))):
        sub = P[..., part]
        cur = sub.sum(axis=tuple(i for i in range(4) if i != axis))
        P[..., part] = sub * (target / cur).reshape([-1 if i == axis else 1 for i in range(4)])
    return P
for _ in range(500):
    P = scale(P, (1, 3), reg_ten)
    P = scale_own(P, 0, age, own_age)
    P = scale_own(P, 2, size, own_size)
P /= P.sum()

# 소수점 집은 없으니 나머지가 큰 칸부터 한 집씩 준다
cnt = np.floor(P * N).astype(int)
for i in np.argsort((cnt - P * N).ravel())[: N - cnt.sum()]:
    cnt.ravel()[i] += 1
A, R, S, T = (np.repeat(x.ravel(), cnt.ravel()) for x in np.indices(P.shape))

# 소득: 순위를 정한 뒤 실제 5분위 경계와 평균에 맞는 금액을 준다 (만원/년)
edges = [0, 2556, 4668, 7215, 11141]
means = [1574, 3609, 5860, 8954, 17932]
ladder, per = [], N // 5
u = (np.arange(per) + .5) / per
for k in range(5):
    if k < 4:
        lo, hi = edges[k], edges[k + 1]
        ladder.append(lo + (hi - lo) * u ** ((hi - lo) / (means[k] - lo) - 1))   # 평균이 정확히 맞는 곡선
    else:
        ladder.append(edges[4] * (1 - u) ** (-(1 - edges[4] / means[4])))        # 상위로 갈수록 길어지는 꼬리
ladder = np.concatenate(ladder)
latent = rng.normal(0, .75, N) + np.array([-.5, .1, .3, .6])[S]
inc = np.empty(N)
t_age, t_ten = np.array([6845, 9619, 9852, 5866]), np.array([8887, 7738, 4967])
for _ in range(400):
    inc[np.argsort(latent)] = ladder
    for g, t in ((A, t_age), (T, t_ten)):
        latent += .15 * np.log(t / np.array([inc[g == k].mean() for k in range(len(t))]))[g]
Q = np.empty(N, int); Q[np.argsort(inc, kind="stable")] = np.arange(N) // per

def money(noise, total, targets):
    """평균이 소득·나이·집 형태별 실제 평균과 맞도록 금액을 만든다."""
    x = noise.copy()
    for _ in range(300):
        for g, t in targets:
            x *= (np.array(t) / np.array([x[g == k].mean() for k in range(len(t))]))[g]
    return x * total / x.mean()
asset_t = [(T, [80141, 60593, 18422]), (A, [33077, 66315, 69918, 62565]), (Q, [16689, 30311, 45233, 65372, 139754])]
debt_t = [(T, [11164, 13862, 4878]), (A, [10284, 14294, 11071, 6732]), (Q, [1726, 4618, 7853, 11463, 22731])]
asset = money(rng.lognormal(0, .8, N), 59478, asset_t)
fin = money(asset * rng.lognormal(0, .7, N), 14890, [])      # 금융자산 평균
has = np.zeros(N, bool); has[np.argsort(rng.random(N) / np.array([.35, .8, 1, 1.2, 1.4])[Q])[: round(N * .508)]] = True
f = 7009 / 9679
debt = money(has * rng.lognormal(0, .8, N), 7009, [(g, np.array(t) * f) for g, t in debt_t])

# v57: 재산을 거주주택·보증금·저축·그 밖 실물자산(땅·상가·차)으로 나눠 조사 표에 하나씩 맞춘다. 위 asset·fin은 v56까지의 값이라 그대로 둔다(Policy.wealth "off").
# v56까지는 실물자산 전체에 집값/소득 배수(PIR)를 곱해 서울 밖 집값이 실제의 1.9배였고, 금융자산을 전체 평균에만 맞춰 전세금이 절반이었다.
# 가계금융복지조사 2026 (KOSIS DT_1HDAAA01·03·06·10) A. 서울 집값은 부동산원 주택종합 2026-11 (평균 10억 3,552만, 가운데 8억 3,456만) A.
# 전세금의 서울:그 외 비율 2.5는 부동산원 평균 전세(5억 98만, 2억 19만 셈) B. 월세 보증금에도 같은 비율을 썼다 (D)
r57 = np.random.default_rng(57)
inc57 = np.empty(N)                                          # 소득의 순위만 바꿔 지역 평균까지 맞춘다 (서울 8,335만, 서울 밖 7,416만). 위 inc는 서울이 7,178만이었다
for _ in range(400):
    inc57[np.argsort(latent)] = ladder
    for g, t in ((A, t_age), (T, t_ten), (R, np.array([8335, 7416]))):
        latent += .15 * np.log(t / np.array([inc57[g == k].mean() for k in range(len(t))]))[g]
Q57 = np.empty(N, int); Q57[np.argsort(inc57, kind="stable")] = np.arange(N) // per
RHO = .5                                                     # 재산이 많은 집은 집·보증금·저축이 함께 많은 정도 (C, 집 형태별 자산 가운데 값 5.04억·2.93억에 맞춤)
rich = r57.normal(size=N)
luck = lambda wide: np.exp(wide * (RHO * rich + (1 - RHO ** 2) ** .5 * r57.normal(size=N)))
def survey(x, who, means, skews=()):
    """who에 드는 집의 금액을 묶음별 평균(means)과 평균/가운데 값(skews)에 번갈아 맞춘다."""
    x = np.where(who, x, 0.0)
    part = lambda g: [(k, np.flatnonzero(who & (g == k))) for k in np.unique(g[who])]
    means, skews = [(part(g), t) for g, t in means], [(part(g), t) for g, t in skews]
    for _ in range(300):
        for groups, t in skews:
            for k, i in groups:
                m = np.median(x[i])
                x[i] = m * (x[i] / m) ** np.clip((np.log(t[k]) / np.log(x[i].mean() / m)) ** .4, .8, 1.25)
        for groups, t in means:
            for k, i in groups:
                x[i] *= t[k] / x[i].mean()
    return x
own = T == 0
own_q, own_a = np.array([.403, .478, .554, .668, .773]), np.array([.262, .584, .634, .676])   # 조사의 자가 몫. 표는 모든 집의 평균이라 가진 집의 평균으로 바꿀 때 나눈다
home_q, home_a = np.array([8913, 14212, 19512, 28288, 54649]) / own_q, np.array([12176, 30639, 28457, 26632]) / own_a
dep_q, dep_a = np.array([1691, 2538, 3931, 4345, 6719]) / (1 - own_q), np.array([6749, 5918, 3675, 1796]) / (1 - own_a)
rest = (43687 - 103552 * (R[own] == 0).mean()) / (R[own] == 1).mean()      # 전국 자가 평균 4억 3,687만이 되는 서울 밖 평균 (3억 4천만, 부동산원으로 셈하면 약 3억 3천만)
noise, lo, hi = luck(.7), 1.0, 2.0
for _ in range(12):                                          # 서울 밖 평균/가운데 값은 전국 자가 가운데 값이 2억 8,000만이 되게 찾는다
    skew = (lo + hi) / 2
    home = survey(noise, own, [(Q57, home_q), (A, home_a), (R, [103552, rest])], [(R, [103552 / 83456, skew])])
    lo, hi = (skew, hi) if np.median(home[own]) > 28000 else (lo, skew)
dep = survey(luck(.8), ~own, [(Q57, dep_q), (A, dep_a), (2 * T + R, [0, 0, 38700, 15500, 5494, 2197])], [(T, [0, 22564 / 17000, 2949 / 560])])
save = survey(luck(1.2), T >= 0, [(Q57, [2702, 5258, 8214, 11545, 27497]), (A, [6889, 12028, 15170, 10279]), (R, [12018, 10821]), (T, [14116, 10885, 5085])],
              [(T, [14116 / 6576, 10885 / 5356, 5085 / 1600])])
# v61: 집값의 위쪽 꼬리. 위 모양(로그정규)은 비싼 집이 모자라 공시가격 20억 넘는 집이 7만 채뿐이었다(실제 19.0만). 2026년 공동주택 공시가격 구간별 호수의 몫에 맞춘다 A:
# 전국 1,585.1만 채 중 12억 넘는 집 48.67만(서울 278.2만 채 중 41.49만), 14억 36.30만(서울 12~14억 9.26만), 20억 18.99만, 25억 9.85만, 30억 5.07만, 35억 3.01만, 40억 1.92만
# (국토교통부 2026-03-17, 뉴시스 2026-07-27·08-04). 20억 넘는 집 중 서울 몫 95~99%는 어림 D. 시세 = 공시가격 / 75.3%(15억 이상 공동주택의 현실화율, 국토교통부 2022-11-22 A)
# × 2026-01-01 뒤 11월까지 오른 몫(부동산원 주택종합 2025-12 → 2026-10, 서울 8.3%, 그 외 1.2%). 서울의 가운데 값과 그 아래는 그대로 두면 서울 평균이 10.36억에서 11.43억이 된다
# (KB 서울 주택 평균 2025-05 10.04억 × KB 지수 1.14배 = 2026-11 11.45억과 같다. 맞추지 않은 값이다). 전국 평균과 가운데 값은 조사대로 지키고, 소득·나이별 평균에는 번갈아 맞춘다
OVER = np.array([12, 14, 20, 25, 30, 35, 40]) * 1e4 / .753
MANY = np.array([48.67, 36.30, 18.99, 9.85, 5.07, 3.01, 1.92])
MANY_S = np.append([41.49, 41.49 - 9.26], MANY[2:] * [.95, .97, .98, .99, .99])
def tail(x, over, part, mean=None, mid=None):
    """순위는 그대로 두고 값만 다시 준다. 맨 위 part[0]은 구간별 호수를 지나는 선(로그끼리 곧게), 그 아래는 가운데 값(mid)을 지키며 선에 닿게. mean이 있으면 가운데 아래를 그 평균에 맞춘다."""
    top = np.empty(len(x)); top[np.argsort(-x, kind="stable")] = (np.arange(len(x)) + .5) / len(x)
    t, p, v, m = np.log(top), np.log(part), np.log(over), np.median(x)
    line = np.exp(np.where(t < p[-1], v[-1] + (v[-1] - v[-2]) / (p[-1] - p[-2]) * (t - p[-1]), np.interp(-t, -p, v)))
    edge, mid = x[top >= part[0]].max(), mid or m
    y = np.where(top < part[0], line, mid * (x / m) ** (np.log(over[0] / mid) / np.log(edge / m)))
    a, b = .2, 5.0
    for _ in range(50 if mean else 0):
        g = (a + b) / 2
        y = np.where(x < m, mid * (x / m) ** g, y)
        a, b = (g, b) if y.mean() > mean else (a, g)
    return y if mean else np.where(x < m, x * mid / m, y)
home61, S0, S1 = home.copy(), np.flatnonzero(own & (R == 0)), np.flatnonzero(own & (R == 1))
for it in range(60):
    for g, t in ((Q57, home_q), (A, home_a)) if it else ():
        for k in range(len(t)):
            i = np.flatnonzero(own & (g == k))
            home61[i] *= t[k] / home61[i].mean()
    home61[S0] = tail(home61[S0], OVER * 1.083, MANY_S / 278.2, mid=83456)
    left = (43687 * own.sum() - home61[S0].sum()) / len(S1)
    lo, hi = 15000.0, 30000.0
    for _ in range(25):                                      # 서울 밖 가운데 값은 전국 가운데 값이 2억 8,000만이 되게
        half = (lo + hi) / 2
        y = tail(home61[S1], OVER * 1.012, (MANY - MANY_S) / (1585.1 - 278.2), left, half)
        lo, hi = (lo, half) if np.median(np.append(home61[S0], y)) > 28000 else (half, hi)
    home61[S1] = y
per_home = lambda x, tables: [(g, np.array(t) / [(x[g == k] > 0).mean() for k in range(len(t))]) for g, t in tables]   # 모든 집의 평균 → 가진 집의 평균
loan = survey(debt, debt > 0, per_home(debt, [(Q57, np.array(debt_t[2][1]) * f), (A, np.array(debt_t[1][1]) * f), (T, np.array(debt_t[0][1]) * f), (R, [8001, 6782])]))   # 금융부채도 지역 평균까지 (서울 8,001만)
lot = r57.random(N) < np.array([.388, .26, .145])[T] * (np.array([14.7, 23.5, 27.5, 34, 50.3]) / 30)[Q57]      # 거주주택 말고 다른 부동산이 있는 집
car = r57.random(N) < np.array([.825, .686, .526])[T]                                                          # 차 같은 기타 실물자산이 있는 집
other = lot * 25000 * luck(1.0) + car * 2000 * luck(.8)
other = survey(other, other > 0, per_home(other, [(Q57, [3382, 8303, 13575, 21194, 50889]), (A, [7263, 17730, 22617, 23857]), (R, [23530, 18540]), (T, [22338, 27143, 10385])]))

# 실제와 비교
rows = []
def add(name, made, real, unit): rows.append([name, round(float(made), 1), real, unit])
for k in range(3): add(f"{TEN[k]}에 사는 집", (T == k).mean() * 100, round(ten_all[k] * 100, 1), "%")
for k in range(3): add(f"서울에서 {TEN[k]}", (T[R == 0] == k).mean() * 100, round(ten_seoul[k] * 100, 1), "%")
add("혼자 사는 집", (S == 0).mean() * 100, 36.6, "%")
add("가구주 60세 이상", (A == 3).mean() * 100, 42.1, "%")
for k in range(5): add(f"소득 {k+1}분위 평균", inc[Q == k].mean(), means[k], "만원")
for k in range(4): add(f"{AGE[k]} 평균 소득", inc[A == k].mean(), int(t_age[k]), "만원")
for k in range(3): add(f"{TEN[k]} 평균 소득", inc[T == k].mean(), int(t_ten[k]), "만원")
add("평균 금융자산", fin.mean(), 14890, "만원"); add("금융자산 중앙값", np.median(fin), 6548, "만원")
add("금융부채 있는 집", (debt > 0).mean() * 100, 50.8, "%"); add("평균 금융부채", debt.mean(), 7009, "만원")
worth = home + dep + save + other                            # 아래 '(확인)'은 맞추는 데 쓰지 않은 값
mid = lambda x: np.median(x)
for name, made, real in (("자가 집값 평균", home[own].mean(), 43687), ("자가 집값 가운데 값", mid(home[own]), 28000), ("서울 자가 집값 평균", home[own & (R == 0)].mean(), 103552),
                         ("서울 자가 집값 가운데 값", mid(home[own & (R == 0)]), 83456), ("전세금 평균", dep[T == 1].mean(), 22564), ("전세금 가운데 값", mid(dep[T == 1]), 17000),
                         ("월세·기타 보증금 평균", dep[T == 2].mean(), 2949), ("저축액 평균", save.mean(), 11044), ("저축액 가운데 값 (확인)", mid(save), 4608),
                         ("자가 자산 가운데 값", mid(worth[own]), 50410), ("전세 자산 가운데 값", mid(worth[T == 1]), 29300),
                         ("소득 1분위 자가 집값 가운데 값 (확인)", mid(home[own & (Q57 == 0)]), 13500), ("소득 5분위 자가 집값 가운데 값 (확인)", mid(home[own & (Q57 == 4)]), 50000)):
    add(name, made, real, "만원")
add("서울 평균 소득", inc57[R == 0].mean(), 8335, "만원"); add("서울 밖 평균 소득", inc57[R == 1].mean(), 7416, "만원"); add("서울 평균 금융부채", loan[R == 0].mean(), 8001, "만원")
for k in range(5): add(f"v61 소득 {k+1}분위 자가 집값 평균", home61[own & (Q57 == k)].mean(), round(home_q[k]), "만원")
for k in range(4): add(f"v61 {AGE[k]} 자가 집값 평균", home61[own & (A == k)].mean(), round(home_a[k]), "만원")
for name, made, real in (("v61 자가 집값 평균", home61[own].mean(), 43687), ("v61 자가 집값 가운데 값", mid(home61[own]), 28000), ("v61 서울 자가 집값 평균 (확인, KB로 셈)", home61[own & (R == 0)].mean(), 114450), ("v61 서울 자가 집값 가운데 값", mid(home61[own & (R == 0)]), 83456)):
    add(name, made, real, "만원")
for r in rows: print(f"{r[0]:<18} 만든 값 {r[1]:>9}  실제 {r[2]:>8} {r[3]}  차이 {100*(r[1]/r[2]-1):+.1f}%")
order = rng.permutation(N)
data = np.stack([A, R, S, T, inc.round(), fin.round(), debt.round()], 1)[order].astype(int).tolist()
json.dump({"homes": data, "check": rows}, open("../web/real_check.json", "w"), ensure_ascii=False, separators=(",", ":"))

np.savetxt("homes.csv", np.hstack([np.stack([A, R, S, T, inc, asset, fin, debt], 1).round(1), np.stack([inc57, loan, home, dep, save, other, home61], 1).round()])[order], delimiter=",", fmt="%g",
           header="age,region,size,tenure,income,asset,fin,debt,income57,loan,house,bond,saving,land,house61", comments="")
