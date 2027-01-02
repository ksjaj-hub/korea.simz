"""v36 외국인 노동자(E-9)를 장기 모드에 잇기: 24개월 엔진의 고용허가 쿼터·체류 상한(foreign.py)이 50년 인구·일손·연금·건보·나라빚에 이어진다.

장기 모드의 외국인 순이동(longrun.people, 통계청 장래인구추계 중위)은 그대로 두고, 그 위에 '정책 때문에 달라진 E-9 노동자 수'(ΔF)만 얹는다.
쿼터 7.5만·체류 4년 10개월(2027년 제도)이면 ΔF는 정확히 0이라 장기 모드의 모든 숫자가 v35와 끝자리까지 같다.

1. 수: foreign.py와 같은 식을 달마다 2072년까지 굴린다. 두 갈래(정책 F, 기준 제도 F0)를 같이 세고 차이만 쓴다.
   들어오는 사람 = min(업종 쿼터 + 탄력배정, 회사가 원하는 사람), 나가는 사람 = 달 X0 (체류 상한을 늘리면 EXPIRE 몫이 덜 나감).
   회사가 원하는 사람 = 2025년 입국 속도(foreign.WANT) × (2025년 내국인 15~64세 ÷ 그해 15~64세)^SHORT_E.
   일할 나이 인구가 줄수록 회사가 외국인을 더 찾는다고 본다 (D). 그래서 지금은 쿼터가 천장이 아니어도(원하는 5.3만 < 쿼터 7.5만)
   일할 나이 인구가 줄면 언젠가 쿼터가 묶는다.
2. 인구: ΔF를 성(남 90.9%, 2024 이민자 체류실태 A)·나이(입국 18~39세, 법 A; 5세 묶음 모양은 어림 D) 모양으로 인구에 얹는다.
   E-9는 가족을 데려올 수 없고 체류가 끝나면 나가므로 아이·사망·나이 먹음은 없다고 본다 (얹기만, 코호트로 굴리지 않음).
3. 일손·GDP: E-9는 모두 일한다. 일하는 사람 = 내국인 몫(나이별 고용률) + ΔF. GDP는 E-9 한 명의 부가가치
   (임금 280만 × (1 + 회사 부담 10%) ÷ 노동소득분배율 0.62, foreign.py와 같은 값)를 명목 임금 따라 키워 더한다.
4. 국민연금: E-9도 사업장 가입자다(대부분 나라가 당연적용, COVER_F D). 보험료(근로자+회사 = 보험료율 × 임금)가 기금에 들어오고,
   나갈 때 반환일시금(낸 돈 + 이자)으로 REFUND 몫을 돌려준다 (D. 2023년 외국인 반환일시금 3,294억원, 1인당 태국 1,364만·인도네시아 1,258만원,
   국민연금공단·김미애 의원실 B). 돌려주지 않는 몫은 기금에 남고 그 급여는 셈하지 않는다(대부분 노령연금 받을 만큼 오래 가입하지 않음).
5. 건강보험: 보험료(그해 보험료율 × 임금, 장기요양 몫 포함)가 들어오고, 지출은 20~44세 1인당 진료비 × USE_F (D: 젊은 외국인 노동자는 덜 씀).
6. 나라 살림: 소득세(임금의 TAX_INC, 세법으로 셈함 A)와 한국에서 쓴 돈(SPEND_IN 32%, v60까지 40%)의 부가세. 2026~2027년은 24개월 실험의 2년 누적이 이미 2027년 빚에
   들어가므로 2028년부터만 더한다.
7. 숙련 외국인 정착(E-7-4, v36 2단계): 체류 기간이 끝나 나가는 E-9 중 일부가 숙련기능인력(E-7-4)으로 바꿔 오래 머문다.
   한 해 전환 = min(E-7-4 쿼터, 회사가 원하는 전환, ELIG × 그해 평균 E-9 수). 회사가 원하는 전환 = 1.29만/년
   (E-7-4 체류 2023년 17,117 → 2024년 29,971명, 법무부 통계월보·노동리뷰 2025-05 A에서 계산 C) × 일할 나이 인구 부족^SHORT_E.
   2026년 쿼터 3.3만(2025년 3.5만, 법무부 2026-02-10 A)은 지금 천장이 아니다. E-9 쿼터를 줄이면 바꿀 사람이 줄어 정착도 준다.
   정책과 2026년 제도의 전환 차이(ΔC)의 STAY74 몫이 가족(FAM)과 함께 그해 인구에 들어와 코호트로 굴러간다(나이 먹고, 아이 낳고, 일하고,
   국민연금·건보·세금은 내국인처럼). E-9처럼 얹기만 하는 게 아니라 정착이라서다.
금액은 조원(명목), 사람은 명.
"""
import numpy as np
import foreign as F
import law
import visas as V
import residency as R

YEARS0 = 2025
E9 = law.E9[0] / 1000                        # 2027년 쿼터 (천 명/년, v56. v55까지 2026년 8만). 업종별 7만은 그대로라 지금 숫자는 같다
STAY = F.STAY0                               # 2026년 체류 상한 (년)
SHORT_E = 1.0                                # 회사가 원하는 E-9 입국의 '일할 나이 인구 부족' 탄력성 (D)
MALE = 0.909                                 # E-9 남자 비율 (통계청 2024년 이민자 체류실태 및 고용조사, 2025-03-18) A
AGE_SHAPE = [(20, 0.15), (25, 0.30), (30, 0.30), (35, 0.18), (40, 0.07)]   # 5세 묶음 몫 (입국 18~39세 A, 모양은 어림 D)
WAGE_Y = F.WAGE_F * 12 / 1e8                 # E-9 한 명 한 해 임금 (조원, 2025년 값, 명목 임금 따라 오름)
VA_Y = WAGE_Y * (1 + F.EMPLOYER_F) / F.LABOR_SH   # 한 명 한 해 부가가치 (조원)
COVER_F = 0.9                                # E-9 중 국민연금 가입 몫 (D: 상호주의로 빠지는 나라가 조금)
REFUND = 0.9                                 # 나갈 때 반환일시금으로 돌려받는 몫 (D: 사회보장협정으로 가입 기간만 인정받는 나라도 있음)
REFUND_R = 0.03                              # 반환일시금에 붙는 이자 (3년 만기 정기예금 이자율 수준, D)
TENURE0 = 2.4                                # 2025년 체류 노동자가 이미 낸 보험료의 평균 햇수 (체류 4년 10개월의 절반, D)
USE_F = 0.6                                  # 20~44세 1인당 진료비 대비 E-9가 쓰는 몫 (D)
TAX_INC = 0.02                               # 임금 대비 소득세·지방소득세 (A: 월 280만원(1년 3,360만)을 세법대로 셈하면 tax.person이 68만원 = 2.03%, v64에 확인)
FLOW_FROM = 2028                             # 나라 살림 효과는 이 해부터 (그 전은 24개월 실험 몫)
E74 = 33.0                                   # 2026년 E-7-4 발급 규모 (천 명/년, 법무부 2026-02-10) A
WANT74 = 12854.0                             # 회사가 원하는 전환 (명/년): E-7-4 체류 2023년 17,117 → 2024년 29,971 (C)
ELIG = 0.06                                  # 한 해에 E-7-4로 바꿀 수 있는 E-9의 몫 상한 (D: 4년 넘게 일하고 숙련·한국어·소득 점수를 넘는 사람. 2024년 전환은 E-9의 4.5%)
STAY74 = 0.85                                # 전환한 사람 중 오래 머무는 몫 (D)
FAM = 0.5                                    # 전환한 사람 한 명당 함께 사는 가족 (D: 배우자 초청은 소득 요건)
SHAPE74 = [((0, 30), 0.91 / 1.5 / 10, (1, 30), 0.09 / 1.5 / 10),      # 본인: 30~39세, 남 91% (E-9와 같게)
           ((1, 25), 0.30 / 1.5 / 15, None, 0),                          # 배우자: 여 25~39세 (D)
           ((0, 0), 0.10 / 1.5 / 10, (1, 0), 0.10 / 1.5 / 10)]           # 아이: 0~9세 (D)


def changed(c):
    return c.get("e9", E9) != E9 or c.get("e9_stay", STAY) != STAY or c.get("e74", E74) != E74 or V.changed(c) or R.changed(c)   # v39: 계절근로·유학생, v41: 결혼이민·영주권


def shape74():
    """정착 한 명(본인 + 가족 FAM)의 [성, 나이] (합 1 + FAM)."""
    s = np.zeros((2, 101))
    for (a, va, b, vb), span in zip(SHAPE74, (10, 15, 10)):
        s[a[0], a[1]:a[1] + span] += va
        if b:
            s[b[0], b[1]:b[1] + span] += vb
    return s * (1 + FAM) / s.sum()


def stocks(years, native_work, c):
    """해마다 연말 E-9 수(정책 F, 기준 제도 F0), 해마다 나간 몫, 해마다 E-7-4 전환 [갈래, 해].
    native_work: 해마다 15~64세 인구(내국인 쪽, 얹기 전)."""
    T = len(years)
    f = np.tile(F.F_START, (2, 1))                                        # [갈래(0 정책, 1 2026년 제도), 업종]
    out_f, out_f0, leave, conv = np.zeros(T), np.zeros(T), np.zeros((2, T)), np.zeros((2, T))
    out_f[0] = out_f0[0] = F.F_START.sum()
    conv[:, 0] = WANT74                                                  # 2025년 (그림용, 차이는 0)
    q, stay, q74 = c.get("e9", E9) * 1000, c.get("e9_stay", STAY), c.get("e74", E74) * 1000
    for i in range(1, T):
        short = (native_work[0] / native_work[i]) ** SHORT_E
        want = F.WANT * short
        before = f.sum(1)
        gone, held = np.zeros(2), np.zeros(2)
        for m in range(12):
            month = (i - 1) * 12 + m + 1                                  # 2026년 1월 = 1
            qq, ss = (q, stay) if month > F.LAG else (law.E9[0], STAY)
            x = F.X0 * (1 - F.EXPIRE + F.EXPIRE * STAY / max(ss, 0.5))
            gone += np.array([x * f[0].sum(), F.X0 * f[1].sum()])
            held += f.sum(1) / 12
            f[0] = f[0] * (1 - x) + F.arrivals(want, qq, law.E9)
            f[1] = f[1] * (1 - F.X0) + F.arrivals(want, law.E9[0], law.E9)
        leave[:, i] = gone / np.maximum(before, 1)
        out_f[i], out_f0[i] = f[0].sum(), f[1].sum()
        conv[:, i] = np.minimum(np.minimum([q74, E74 * 1000], WANT74 * short), ELIG * held)
    return out_f, out_f0, leave, conv


def shape():
    """[성, 나이] 몫 (합 1)."""
    s = np.zeros((2, 101))
    for a, v in AGE_SHAPE:
        s[0, a:a + 5] = MALE * v / 5
        s[1, a:a + 5] = (1 - MALE) * v / 5
    return s


def path(years, native_pop, c):
    """longrun.people가 부른다. native_pop: [해, 성, 나이] (통계청 중위 쪽 인구). 돌려주는 값: ΔF(명)와 얹을 인구 [해, 성, 나이],
    E-7-4 전환 차이 ΔC(명/년)와 코호트에 넣을 정착(본인 + 가족) [해, 성, 나이]."""
    T = len(years)
    if not changed(c):
        return dict(dF=np.zeros(T), F=None, F0=None, leave=None, pop=np.zeros_like(native_pop), dC=np.zeros(T), settle=None, wives=None)
    work = native_pop.sum(1)[:, 15:65].sum(1)
    f, f0, leave, conv = stocks(years, work, c)
    dF, dC = f - f0, conv[0] - conv[1]
    settle = dC[:, None, None] * STAY74 * shape74()[None] if np.abs(dC).max() > 1e-9 else None
    out = dict(dF=dF, F=f, F0=f0, leave=leave, pop=dF[:, None, None] * shape()[None], dC=dC, C=conv[0], C0=conv[1], settle=settle,
               dW=np.zeros(T), dVA=np.zeros(T), dTax=np.zeros(T), v=None, r=None, wives=None)
    if V.changed(c):                                                         # v39: 계절근로·유학생은 E-9와 따로 얹고(일손·생산·부가세), 남는 졸업생은 정착
        v = V.path(years, (work[0] / work) ** SHORT_E, c)
        out.update(pop=out["pop"] + v["pop"], dW=v["dW"], dVA=v["dVA"], dTax=v["dTax"], v=v)
        if v["settle"] is not None:
            out["settle"] = v["settle"] if settle is None else settle + v["settle"]
    if R.changed(c):                                                         # v41: 결혼이민·영주권은 차이만큼 코호트에 (외국인 아내는 출산율도 높게)
        r = R.path(years, c)
        out.update(r=r, wives=r["wives"], settle=r["settle"] if out["settle"] is None else out["settle"] + r["settle"])
    return out


def pension(e9, rate, wage):
    """국민연금 기금에 더할 보험료와 빼 줄 반환일시금 (조원, 해마다). rate: 해마다 보험료율, wage: 명목 임금 지수."""
    T = len(rate)
    contrib, refund = np.zeros(T), np.zeros(T)
    if e9["F"] is None:
        return contrib, refund
    k = np.full(2, F.F_START.sum() * COVER_F * rate[0] * WAGE_Y * TENURE0)   # 갈래마다 돌려줄 수 있는 쌓인 보험료 (조원)
    for i in range(1, T):
        c2 = np.array([e9["F"][i], e9["F0"][i]]) * COVER_F * rate[i] * WAGE_Y * wage[i]
        back = e9["leave"][:, i] * k * (1 + REFUND_R)
        k = k * (1 + REFUND_R) + c2 - back
        contrib[i] = c2[0] - c2[1]
        refund[i] = REFUND * (back[0] - back[1])
    return contrib, refund


def health(dF, hr, share, wage, claim):
    """건강보험·장기요양에 더할 보험료와 건강보험 지출 (조원). hr: 보험료율, share: 장기요양/건강보험료, claim: 20~44세 1인당 진료비(조원, 2025년)."""
    bill = dF * WAGE_Y * wage
    return bill * hr, bill * hr * share, dF * claim * USE_F * wage


def fiscal(years, dF, wage):
    """나라 살림이 나아지는 몫 (조원, + = 세수 늘어남). 2028년부터."""
    bill = dF * WAGE_Y * wage
    return np.where(np.asarray(years) >= FLOW_FROM, bill * (TAX_INC + F.SPEND_IN * F.VAT_IN), 0.0)


def gdp(dF, wage):
    """더할 명목 부가가치 (조원)."""
    return dF * VA_Y * wage
