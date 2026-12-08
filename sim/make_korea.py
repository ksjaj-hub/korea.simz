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
for r in rows: print(f"{r[0]:<18} 만든 값 {r[1]:>9}  실제 {r[2]:>8} {r[3]}  차이 {100*(r[1]/r[2]-1):+.1f}%")
order = rng.permutation(N)
data = np.stack([A, R, S, T, inc.round(), fin.round(), debt.round()], 1)[order].astype(int).tolist()
json.dump({"homes": data, "check": rows}, open("../web/real_check.json", "w"), ensure_ascii=False, separators=(",", ":"))

np.savetxt("homes.csv", np.stack([A, R, S, T, inc, asset, fin, debt], 1)[order].round(1), delimiter=",", fmt="%g",
           header="age,region,size,tenure,income,asset,fin,debt", comments="")
