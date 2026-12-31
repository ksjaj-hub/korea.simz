"""korea.MW_ADJUST 근거(v53): 최저임금이 올라 소득이 1% 는 집이 소비를 몇 % 늘리는지, 연구를 같은 단위로 바꿔 나란히 놓고 모형과 견준다.
실행: python3 spend_check.py          (코어 4개로 약 1분)

단위는 '소득 1%에 소비 몇 %'(소비 % / 소득 %). 두 갈래로 모은다.
- 바로 잰 것: 최저임금이 올랐을 때 최저임금 받는 집의 소득과 소비를 같이 잰 연구. 소득이 뚜렷이 늘지 않은 연구는 나눌 수가 없어 따로 적는다.
- 견줄 것: 한국 가구가 오래가는 소득 변화를 소비로 옮기는 몫. 최저임금 받는 집만 본 것은 아니다.
"""
from multiprocessing import Pool
import numpy as np
import korea, lab, labor_check
import verdict
from base import load


def ratio(c, sc, y, sy):
    """소비 변화 c(표준오차 sc) / 소득 변화 y(표준오차 sy)와 그 표준오차 (델타 방법, 둘이 따로 흔들린다고 놓음)."""
    return c / y, float(np.hypot(sc / y, c * sy / y ** 2))


KR = [ratio(-0.0044, 0.019, 0.0338, 0.027), ratio(-0.0176, 0.017, 0.0290, 0.027)]   # 같은 자료의 두 식이라 평균해 하나로 센다
# 이름, 소득 1%에 소비 %, 표준오차, 숫자가 나온 곳
DIRECT = [
    ("한국 2018년 +16.4%", *np.mean(KR, 0), "김재호·정주연 2020 표 5·6, 두 식의 평균. 소득 +3.4%(2.7)·+2.9%(2.7), 소비 −0.4%(1.9)·−1.8%(1.7)"),
    ("스페인 2019년 +22%", 0.721, 0.251, "González·Sala·Trivín 2026-06 표 3. 소득 +14.1%(2.2). 원으로는 는 소득의 80%(39)를 씀"),
    ("중국 2002~2009년", 1.065, 0.409, "Dautović·Hau·Huang 2019 표 4, 소득의 75% 넘게 최저임금인 집. 원으로 잰 몫을 그대로 씀(그 집들이 버는 만큼 쓴다고 놓음, D)"),
    ("미국 1980년대~2000년대", 847 / 209 * 4684 / 5795, 2.5 * 4684 / 5795, "Aaronson·Agarwal·French 2007 표 1·2. 분기 소득 +209달러(76), 소비 +847달러(451). 거의 다 빚내서 산 차이고, 차 같은 오래 쓰는 물건을 빼면 −36달러(188)"),
]
NONE = ["오상봉 2018(노동패널 2011~2016년): 소득 −0.9~+1.7%(2.0~2.3), 소비 −1.3~+1.2%(1.5~1.8)", "오상봉 2015(노동패널 2000~2013년): 소비 −0.4~−0.5%(1.4)", "한양대 논문(노동패널 2015~2016년, 초록만): 소비에 뚜렷한 영향 없음"]
LASTING = [
    ("Ahn·Chee·Kim 2021 표 6, 노동패널 1999~2017년", 0.476, "표준오차 0.038. 표 7·8: 2009~2017년만 0.420(0.047), 가구주가 고졸 이하면 0.562(0.075) → 0.330(0.064)"),
    ("황선호·류재린 2022, 노동패널", 0.52, "집에 따라 0.36~0.65, 재산이 적을수록 큼"),
    ("노산하 2021, 노동패널 2012~2018년", 0.42, "저소득층인 소득 2분위. 같은 보고서에서 모든 집은 최근 0.2로 더 작음"),
    ("노용환 2021 표 4, 가계금융복지조사 2019년", float(np.median([0.3352, 0.4867, 0.5309, 0.4998, 0.5024])), "한 해에 집끼리 견준 값, 소득 10분위 중 2~6분위의 가운데 값(0.34~0.53)"),
]


def pooled(rows):
    """오차가 작은 연구에 더 무게를 둔 평균과 표준오차."""
    x, s = np.array([r[1] for r in rows]), np.array([r[2] for r in rows])
    return float((x / s ** 2).sum() / (1 / s ** 2).sum()), float((1 / s ** 2).sum() ** -0.5)


def one(args):
    """옮기는 몫 k일 때: 최저임금 근처 집의 첫해 소득·소비(+16.4%, labor_check.near)와 12,000원의 12·24번째 달 소비(기준 세계와의 차이, %)."""
    k, seed = args
    korea.MW_ADJUST = k
    a, b = (lab.world(load(), seed, {**lab.BASE26, **p})["series"]["demand"] for p in ({}, dict(min_wage=1.2)))
    return *labor_check.near(seed), b[11] - a[11], b[23] - a[23]


if __name__ == "__main__":
    print("최저임금으로 소득이 1% 는 집의 소비 % (괄호는 표준오차)")
    for name, x, s, note in DIRECT:
        print(f"  {x:+.2f} ({s:.2f})  {name}: {note}")
    x, s = x_all, s_all = pooled(DIRECT)
    print(f"  넷을 합치면 {x:.2f}, 95% {x - 1.96 * s:.2f}~{x + 1.96 * s:.2f}")
    print("  소득이 뚜렷이 늘지 않아 몫을 셈할 수 없는 한국 연구: " + " / ".join(NONE))
    print("한국 가구가 오래가는 소득 변화 1%를 소비로 옮기는 %")
    for name, x, note in LASTING:
        print(f"  {x:.2f}  {name}: {note}")
    print(f"  가운데 값 {np.median([r[1] for r in LASTING]):.2f}. 지금 값 MW_ADJUST {korea.MW_ADJUST}, ADJUST {korea.ADJUST}")
    K, seeds = (0.0, 0.2, 0.33, 0.42, 0.48, 0.72, 1.0), range(1, 9)
    with Pool() as pool:
        got = np.array(pool.map(one, [(k, s) for k in K for s in seeds])).reshape(len(K), len(seeds), 4).mean(1)
    print("모형 (시드 8개): 옮기는 몫 | +16.4%에 최저임금 근처 집이 나머지 집보다 첫해에 더 번 %, 더 쓴 % | 12,000원의 소비 12번째 달, 24번째 달 %")
    for k, (y, c, m12, m24) in zip(K, got):
        print(f"  {k:.2f} | {y:+.1f} {c:+.1f} | {m12:+.2f} {m24:+.2f}")
    print("소비가 0이 되는 몫: " + ", ".join(f"{name} {np.interp(0, got[:, i], K):.2f}" for name, i in (("12번째 달", 2), ("24번째 달", 3))))
    verdict.within("korea.MW_ADJUST", korea.MW_ADJUST, x_all - 1.96 * s_all, x_all + 1.96 * s_all, "연구 넷을 합친 평균의 95% 폭")
    verdict.within("korea.ADJUST", korea.ADJUST, min(r[1] for r in LASTING), max(r[1] for r in LASTING), "한국 가구 연구 넷의 폭")
    verdict.done()
