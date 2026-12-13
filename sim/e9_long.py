"""v36 외국인 노동자(E-9)를 장기 모드에 잇기: 24개월 엔진의 고용허가 쿼터·체류 상한(foreign.py)이 50년 인구·일손·연금·건보·나라빚에 이어진다.

장기 모드의 외국인 순이동(longrun.people, 통계청 장래인구추계 중위)은 그대로 두고, 그 위에 '정책 때문에 달라진 E-9 노동자 수'(ΔF)만 얹는다.
쿼터 8만·체류 4년 10개월(2026년 제도)이면 ΔF는 정확히 0이라 장기 모드의 모든 숫자가 v35와 끝자리까지 같다.

1. 수: foreign.py와 같은 식을 달마다 2072년까지 굴린다. 두 갈래(정책 F, 2026년 제도 F0)를 같이 세고 차이만 쓴다.
   들어오는 사람 = min(업종 쿼터 + 탄력배정, 회사가 원하는 사람), 나가는 사람 = 달 X0 (체류 상한을 늘리면 EXPIRE 몫이 덜 나감).
   회사가 원하는 사람 = 2025년 입국 속도(foreign.WANT) × (2025년 내국인 15~64세 ÷ 그해 15~64세)^SHORT_E.
   일할 나이 인구가 줄수록 회사가 외국인을 더 찾는다고 본다 (D). 그래서 지금은 쿼터가 천장이 아니어도(원하는 5.3만 < 쿼터 8만)
   일할 나이 인구가 줄면 언젠가 쿼터가 묶는다.
2. 인구: ΔF를 성(남 90.9%, 2024 이민자 체류실태 A)·나이(입국 18~39세, 법 A; 5세 묶음 모양은 어림 D) 모양으로 인구에 얹는다.
   E-9는 가족을 데려올 수 없고 체류가 끝나면 나가므로 아이·사망·나이 먹음은 없다고 본다 (얹기만, 코호트로 굴리지 않음).
3. 일손·GDP: E-9는 모두 일한다. 일하는 사람 = 내국인 몫(나이별 고용률) + ΔF. GDP는 E-9 한 명의 부가가치
   (임금 280만 × (1 + 회사 부담 10%) ÷ 노동소득분배율 0.62, foreign.py와 같은 값)를 명목 임금 따라 키워 더한다.
4. 국민연금: E-9도 사업장 가입자다(대부분 나라가 당연적용, COVER_F D). 보험료(근로자+회사 = 보험료율 × 임금)가 기금에 들어오고,
   나갈 때 반환일시금(낸 돈 + 이자)으로 REFUND 몫을 돌려준다 (D. 2023년 외국인 반환일시금 3,294억원, 1인당 태국 1,364만·인도네시아 1,258만원,
   국민연금공단·김미애 의원실 B). 돌려주지 않는 몫은 기금에 남고 그 급여는 셈하지 않는다(대부분 노령연금 받을 만큼 오래 가입하지 않음).
5. 건강보험: 보험료(그해 보험료율 × 임금, 장기요양 몫 포함)가 들어오고, 지출은 20~44세 1인당 진료비 × USE_F (D: 젊은 외국인 노동자는 덜 씀).
6. 나라 살림: 소득세(임금의 TAX_INC, D)와 한국에서 쓴 돈(SPEND_IN 40%)의 부가세. 2026~2027년은 24개월 실험의 2년 누적이 이미 2027년 빚에
   들어가므로 2028년부터만 더한다.
금액은 조원(명목), 사람은 명.
"""
import numpy as np
import foreign as F

YEARS0 = 2025
E9 = F.Q2026 / 1000                          # 2026년 쿼터 (천 명/년)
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
TAX_INC = 0.02                               # 임금 대비 소득세·지방소득세 (D: 월 280만원, 근로소득공제 뒤 실효세율)
FLOW_FROM = 2028                             # 나라 살림 효과는 이 해부터 (그 전은 24개월 실험 몫)


def changed(c):
    return c.get("e9", E9) != E9 or c.get("e9_stay", STAY) != STAY


def stocks(years, native_work, c):
    """해마다 연말 E-9 수(정책 F, 2026년 제도 F0)와 해마다 나간 몫. native_work: 해마다 15~64세 인구(내국인 쪽, 얹기 전)."""
    T = len(years)
    f = np.tile(F.F_START, (2, 1))                                        # [갈래(0 정책, 1 2026년 제도), 업종]
    out_f, out_f0, leave = np.zeros(T), np.zeros(T), np.zeros((2, T))
    out_f[0] = out_f0[0] = F.F_START.sum()
    q, stay = c.get("e9", E9) * 1000, c.get("e9_stay", STAY)
    for i in range(1, T):
        want = F.WANT * (native_work[0] / native_work[i]) ** SHORT_E
        before = f.sum(1)
        gone = np.zeros(2)
        for m in range(12):
            month = (i - 1) * 12 + m + 1                                  # 2026년 1월 = 1
            qq, ss = (q, stay) if month > F.LAG else (F.Q2026, STAY)
            x = F.X0 * (1 - F.EXPIRE + F.EXPIRE * STAY / max(ss, 0.5))
            gone += np.array([x * f[0].sum(), F.X0 * f[1].sum()])
            f[0] = f[0] * (1 - x) + F.arrivals(want, qq)
            f[1] = f[1] * (1 - F.X0) + F.arrivals(want, F.Q2026)
        leave[:, i] = gone / np.maximum(before, 1)
        out_f[i], out_f0[i] = f[0].sum(), f[1].sum()
    return out_f, out_f0, leave


def shape():
    """[성, 나이] 몫 (합 1)."""
    s = np.zeros((2, 101))
    for a, v in AGE_SHAPE:
        s[0, a:a + 5] = MALE * v / 5
        s[1, a:a + 5] = (1 - MALE) * v / 5
    return s


def path(years, native_pop, c):
    """longrun.people가 부른다. native_pop: [해, 성, 나이] (통계청 중위 쪽 인구). 돌려주는 값: ΔF(명)와 얹을 인구 [해, 성, 나이]."""
    T = len(years)
    if not changed(c):
        return dict(dF=np.zeros(T), F=None, F0=None, leave=None, pop=np.zeros_like(native_pop))
    work = native_pop.sum(1)[:, 15:65].sum(1)
    f, f0, leave = stocks(years, work, c)
    dF = f - f0
    return dict(dF=dF, F=f, F0=f0, leave=leave, pop=dF[:, None, None] * shape()[None])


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
