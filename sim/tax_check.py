"""세금 검증(K1): "2026" 세금 규칙이 만든 집마다의 세금·보험료를 공식 통계와 비교한다. 행동은 없고 처음 상태만 본다.

실제 값
- 분위별 세금, 공적연금·사회보험료: 2026년 가계금융복지조사, 가구특성별 비목별 비소비지출(KOSIS DT_1HDAAB06). 조사의 '세금'에는
  재산세·자동차세 등도 들어 있어 엔진(소득세+지방소득세만)보다 커야 맞다.
- 근로소득세 2025년 약 68.4조: 2024년 61.0조(기재부 결산 보도) + 2025년 증가 7.4조(2025년 국세수입 실적 보도). 더한 값이라 B
- 처분가능소득 지니 0.327: 2026년 가계금융복지조사(균등화). 엔진의 소득에는 공적이전이 이미 들어 있다
실행: python3 tax_check.py
"""
import numpy as np
from base import Policy, Rule, World, load
import tax
import verdict

TAX_Q = [24, 71, 175, 351, 1875]
INSURE_Q = [46, 180, 355, 594, 1150]


def gini(x, weight=None):
    order = np.argsort(x)
    x = x[order]
    wgt = np.ones_like(x) if weight is None else weight[order]
    cum = np.cumsum(wgt * x)
    share = np.cumsum(wgt) / wgt.sum()
    lorenz = np.concatenate([[0], cum / cum[-1]])
    return 1 - np.sum(np.diff(np.concatenate([[0], share])) * (lorenz[1:] + lorenz[:-1]))


def made(policy, homes=None):
    from korea import build                                      # 노동(K3)이 근로소득을 사람마다 나누므로 나라를 다 만든다
    return build(homes or load(), 1, policy, None, None)


if __name__ == "__main__":
    w = made(Policy(tax="2026"))
    kept = tax.OTHER
    print(f"맞춘 값 OTHER: 다시 찾으면 {(again := tax.fit_other(w)):.4f}, 코드의 값 {kept:.4f} (근로소득세/총급여 6.46%에 맞춤)")
    tax.OTHER = kept
    w = made(Policy(tax="2026"))
    q = np.empty(w.n, int)
    q[np.argsort(w.income, kind="stable")] = np.arange(w.n) * 5 // w.n
    print("분위   소득세+지방(엔진)  조사 '세금'   보험료(엔진)  조사 보험료   평균 부담률(엔진)")
    for k in range(5):
        at = q == k
        print(f"{k + 1}분위  {w.tax_year[at].mean():>12.0f}  {TAX_Q[k]:>10}  {w.insure_year[at].mean():>12.0f}  {INSURE_Q[k]:>10}"
              f"  {w.tax_rate[at].mean() * 100:>10.1f}%")
    print(f"전체   {w.tax_year.mean():>12.0f}  {500:>10}  {w.insure_year.mean():>12.0f}  {465:>10}"
          f"  {(w.tax_year + w.insure_year).sum() / w.income.sum() * 100:>10.1f}% (flat {tax.FLAT * 100:.1f}%)")
    homes_real = 2250 / w.n * 1e4                                    # 한 집이 실제 몇 가구인가
    print(f"\n소득세+지방소득세 전국 합계 {w.tax_year.sum() * homes_real / 1e8:.1f}조, 소득세만 {w.tax_year.sum() / 1.1 * homes_real / 1e8:.1f}조"
          f" (실제 근로소득세 2025년 약 68.4조, 소득세 전체 130.5조는 양도·이자·배당 포함)")
    print(f"보험료 전국 합계(근로자·가입자 몫) {w.insure_year.sum() * homes_real / 1e8:.1f}조")
    size = np.array([1, 2, 3, 4])[w.size]
    eq = lambda x: x / np.sqrt(size)
    print(f"\n균등화 지니: 세전 경상소득 {gini(eq(w.income), size):.3f}, 처분가능소득 {gini(eq(w.income - w.tax_year - w.insure_year), size):.3f}"
          f" (실제 처분가능소득 0.327). flat 세금이면 {gini(eq(w.income * (1 - tax.FLAT)), size):.3f}")
    verdict.within("다시 맞춘 공제 몫 − 코드의 값", again - kept, -0.001, 0.001, "맞춤(C)이 그대로인지")
    for k in range(5):
        verdict.near(f"{k + 1}분위 보험료", w.insure_year[q == k].mean(), INSURE_Q[k], 0.15, "2026년 가계금융복지조사")
    verdict.near("전체 보험료", w.insure_year.mean(), 465, 0.15, "2026년 가계금융복지조사")
    verdict.within("전체 소득세+지방소득세 (만원)", w.tax_year.mean(), 0.7 * 500, 500, "조사의 '세금' 500만원에는 재산세·자동차세가 더 들어 있다")
    verdict.within("소득세 전국 합계 (조)", w.tax_year.sum() / 1.1 * homes_real / 1e8, 68.4, 130.5, "근로소득세만(68.4)보다 많고 양도·이자·배당까지(130.5)보다 적어야 한다")
    verdict.done()
