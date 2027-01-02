"""labor.HOURLOSS 근거(v52): 최저임금 때문에 시급이 1% 오른 사람의 근로시간이 몇 % 주는지, 한국 연구를 같은 단위로 바꿔 나란히 놓는다.
실행: python3 hours_check.py          (1초)

일자리가 주는 것(labor.ELAST)과 겹쳐 세지 않게 근로시간 몫만 뽑는다.
- 사람 수와 근로시간까지 친 일의 양을 같은 자료에서 잰 연구: 둘의 차이. 이 차이는 '평균 인건비 1%에 줄어드는 시간 %'(ELAST와 같은 단위)다.
- 최저임금이 오를 때 시급이 오르는 사람은 평균의 56%를 번다. 그 사람들의 시급이 1% 오르면 평균 인건비는 '그 사람 몫 × 0.56'%만 오르므로,
  '시급이 1% 오른 사람의 시간이 몇 % 주나'(HOURLOSS)로 바꾸려면 0.56을 곱한다.
- 시급과 시간을 같은 사람들에게서 잰 연구: 시간 변화 / 시급 변화. 그대로 HOURLOSS의 단위다.
- 근로시간에 뚜렷한 영향이 없다고 한 연구는 0으로 센 것과 뺀 것을 둘 다 낸다.
뺀 연구: 일자리를 잃은 사람의 시간을 0으로 넣어 둘이 섞인 것(이장연 2019), 45세 이상만 본 것(고령화연구패널, Soc Sci Med 2025),
새로 뽑은 사람 가운데 주 15시간 미만의 몫만 본 것(이경호·김지환·최지훈 2019, +0.69%p), 월 60시간 미만의 몫만 본 것(Kim·Lee·Lee 2023, 요약만),
방법을 확인하지 못한 것(파이터치연구원 2025, 기사만: 최저임금 1%에 비정규직 시간 −1.12%).
"""
import numpy as np
import labor
import verdict
from elast_check import APPLY, BELOW, STUDIES

LOW = 0.56                                                       # 최저임금이 오를 때 시급이 오르는 사람의 임금 / 평균 임금 (elast_check.py 맨 아래와 같은 값)
part = {s[0]: s[4] - s[2] for s in STUDIES if s[4] is not None}    # 근로시간까지 친 값 − 사람 수. Lee·Park 2026은 사람 수가 따로 없어 뺀다

# 이름, HOURLOSS 단위의 값, 숫자가 나온 곳
HOURS = [
    ("강창희 2021", LOW * part["강창희 2021"], "실질 최저임금 10%에 사람 수 −1.58%, 근로시간까지 −1.76%"),
    ("최형재 2023", LOW * part["최형재 2023"], "미만율 1%p에 사람 수 −0.1%, 근로시간까지 −0.3%. 근로시간을 달리 센 다른 식에서는 차이가 없음(아래에서 0으로 셈)"),
    ("김대일·이정민 2019", LOW * 0.15 * 0.55 / APPLY, "줄어든 일의 55%가 근로시간. 요약만 읽음"),
    ("신우리·송헌재·임현준 2019", LOW * 0.452 / 171.0 * 100 / BELOW, "영향받는 사람 몫 1%p에 월 근로시간 −0.452시간(0.367, 뚜렷하지 않음), 평균 171.0시간. 고용을 통제하면 −0.136(0.438)"),
    ("이정민·황승진 2016", LOW * part["이정민·황승진 2016"], "사람 수 −1.430, 근로시간까지 −1.741"),
    ("김영민·정지운 2020", 0.081 / 0.137, "2013→2018년 최저임금보다 적게 받던 사람의 시급 +13.7%, 주 근로시간 −8.1%. 다른 변화와 잘 가려지지 않음"),
]
NONE = ["정수환 2024(KDI, 2018~2019년 인상과 주 15시간 미만 일자리, 요약만)", "최형재 2023의 다른 식"]


if __name__ == "__main__":
    print("최저임금 때문에 시급이 1% 오른 사람의 근로시간이 주는 %")
    for name, x, note in HOURS:
        print(f"  {x:.2f}  {name}: {note}")
    print("  뚜렷한 영향 없음: " + ", ".join(NONE))
    x = [s[1] for s in HOURS]
    for title, v in ((f"숫자가 있는 {len(x)}편", x), (f"영향 없음 {len(NONE)}개를 0으로 세면", x + [0.0] * len(NONE))):
        print(f"{title}: 가운데 값 {np.median(v):.2f}, 가장 작은 값과 큰 값 {min(v):.2f}~{max(v):.2f}")
    print(f"외국: 독일 2022년 +22%에 시급 +5.7%(0.2), 근로시간 −1.1%(0.5) → {1.1 / 5.7:.2f}")
    total = np.median([s[4] for s in STUDIES if s[4] is not None])
    print(f"겹쳐 세지 않는지: 일자리 {labor.ELAST:.2f} + 근로시간 {labor.HOURLOSS / LOW:.2f} = 평균 인건비 1%에 일의 양 −{labor.ELAST + labor.HOURLOSS / LOW:.2f}%. "
          f"둘을 한꺼번에 잰 연구 5편의 가운데 값 {total:.2f} (0.33~1.74)")
    print(f"조심: ELAST의 연구 10편 가운데 Lee·Park 2026은 근로시간까지 친 고용이라 조금 겹친다. 그 하나를 빼면 가운데 값 "
          f"{np.median([s[2] for s in STUDIES if s[0] != 'Lee·Park 2026']):.2f}. 합을 {total:.2f}에 맞추면 HOURLOSS는 {LOW * (total - labor.ELAST):.2f}")
    work = labor.ELAST + labor.HOURLOSS / LOW
    both = [s[4] for s in STUDIES if s[4] is not None]
    verdict.within("labor.HOURLOSS", labor.HOURLOSS, 0, max(x), f"한국 연구 {len(x)}편과 영향 없음 {len(NONE)}개의 폭")
    verdict.within("인건비 1%에 주는 일의 양 (%)", work, min(both), max(both), f"사람과 시간을 한꺼번에 잰 연구 {len(both)}편의 폭")
    verdict.done()
