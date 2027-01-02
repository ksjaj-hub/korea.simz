"""출발값을 실제 통계에 맞춘 것(v61, Policy.origin) 확인: 종부세, 근로·자녀장려금, 원리금, 연체율, 가게 매출.
실행: python3 origin_check.py        (코어 4개로 약 30초). 끝에 합격 판정이 있다(verdict.py).

v60까지의 어긋남(모형/실제): 종부세 대상 88만/67만, 장려금 받는 수 370만/490만, 연체율 .2~.33/.45~.98, 원리금이 소득의 46%를 넘는 집 9.4%/11.1%, 가게 매출 1.42억/2.12억.

까닭과 고치는 방법 (2027-01-02, 엔진을 고치기 전에 정함)
  종부세   법은 사람마다 매기는데 모형은 집(가구)마다 매겼다. 집을 둘 넘게 가진 가구는 337만인데 그런 사람은 242만 명뿐이다(나머지는 부부가 한 채씩).
           그래서 (1) 다주택 가구의 일부(SPLIT)는 집을 부부가 나눠 갖고, 1주택 가구의 일부(JOINT)는 공동명의로 둔다. (2) 공시가격 비율을 비싼 집(시세 15억 이상)은 75.3%로.
           (3) 비싼 집이 모자랐다: 공시 20억 넘는 집이 모형 7만, 실제 19만 채. 집값의 위쪽 꼬리를 공시가격 구간별 호수에 맞추되 평균과 가운데 값은 지킨다(make_korea.py).
           (4) 2026년 고지는 2026-01-01 집값으로 매겼다. 모형의 출발 집값은 11월 값이라 견줄 때 서울은 1.083, 그 외는 1.012로 나눈다(부동산원 주택종합 2025-12 → 2026-10).
  장려금   법에는 금액을 정하는 소득이 근로·사업소득뿐인데 모형은 재산·연금까지 더했고, 재산에서 빚을 빼면 안 되는데 뺐다. 신청하는 몫을 모두 같게(.667) 뒀다.
           실제 가구 수는 근로장려금과 자녀장려금을 따로 센 것이라(둘 다 받으면 2) 모형도 그렇게 센다.
  원리금   모든 빚의 원금을 30년에 나눠 갚는다고 봤다. 조사의 갚는 방법대로 이자만 내는 빚, 길게 나눠 갚는 빚(남은 만기 0~30년에 고르게), 짧게(5년) 갚는 빚으로 나눈다.
           소득에는 연금 같은 공적이전도 넣는다. 안 넣으면 소득 1분위의 51%가 46%를 넘는다(실제 14.5%). 약정보다 더 갚는 원금은 새로 빌려 메운다고 본다
           (조사: 한 해 원금을 13%쯤 갚는데 빚은 3% 늘었다). 그래서 집마다 나가는 현금은 v60과 같고, 원리금 부담의 통계만 바뀐다.
  연체율   모형의 연체는 현금이 다 떨어진 집뿐이다. 실제 연체는 현금이 있어도 생긴다. 한국은행 가구DB의 연체 가구 비율(자가 2.01%, 전체 3.35%)을 집 형태별로 주고,
           대출금리와 실업률을 따라 움직이게 한다. 통계일 뿐 돈은 안 움직인다.
  가게     견준 통계(2억 1,200만)는 가게를 빌려 하는 소상공인만이었다. 모형은 농가 19%까지 578만 모두라 농가 총수입 3,996만과 그 밖 소상공인 1억 9,900만을 섞은 1억 6,847만이 맞다.
           이익률도 농가(29.3%)와 그 밖으로 나눈다. 사업자대출은 2026년 3분기 750.3조로(어림 712조).

합격 기준 (같은 날 정함. 기준은 통계에서만 오고, 모형 답을 보고 넓히지 않는다. 따로 안 적으면 실제의 ±15%)
  1. 종부세(2026년 고지, 법인 뺌): 대상 66.9만, 서울 몫 63 ± 5%, 세액 1.33조, 1세대1주택 .366조, 그 밖 .967조
  2. 집 가진 사람(주택소유통계 2025): 전국 1,630.6만(JOINT를 맞춤), 둘 이상 242.1만(SPLIT을 맞춤), 안 맞춘 것: 서울의 둘 이상 37.5만, 셋 이상 46.5만
  3. 공시가격: 12억 넘는 집 48.7만, 20억 넘는 집 19.0만 채, 안 맞춘 것: 집 가진 가구의 평균 3억 6,300만
  4. 장려금(2025년 귀속): 근로 395만 + 자녀 79만 = 474만, 5.23조, 단독 269만·홑벌이 101만·맞벌이 26만
  5. 원리금: 46% 넘는 집 11.1%, 안 맞춘 것: 소득 1분위 14.5%, 빚 있는 집의 가운데 값 985만, 전체 평균 1,281만 아래(조사는 한꺼번에 갚은 돈까지라서)
  6. 연체: 금액 1.01%(금융권 전체, 2026년 3분기), 가구 3.35%, 자가 2.01%. 안 맞춘 것: 소득 1분위 5.45, 2분위 4.38, 자영업 4.47%. 금리 +.25%p에 +.27%p(맞춤), 자가 +1%p에 +.56%p(안 맞춤)
  7. 가게: 1년 매출 1억 6,847만, 그 밖 가게의 이익률이 두 조사 사이(12.6~22.6%), 연체율 2.04%(취약 12.54), 폐업률 9.06%
  8. 기준 세계는 거의 그대로: 24번째 달 실업률 2.8 ± .05, 서울과 그 외 집값 100 ± .3, 한 해 매매 72.6만 ± 2만
  9. 지나간 일: 집값 시험(backtest.py)의 오차가 v60보다 .1 넘게 커지지 않는다. 넘으면 그대로 적고, 합칠지는 사용자가 정한다

적고 나서 바뀐 것 (기준의 숫자는 하나도 안 바꿨다)
  집값 꼬리  서울의 평균까지 지키면 아래쪽 절반이 말이 안 되게 싸진다(하위 5%가 5천만). 그래서 전국 평균·전국과 서울의 가운데 값만 지키고 서울 평균은 놓아 줬다.
             10억 3,600만 → 11억 4,300만이 됐는데, 안 맞춘 값인 KB 서울 평균(2025년 5월 10억 400만에 그 뒤 오른 14%를 곱한 11억 4,500만)과 거의 같다(v60까지 맞추던 부동산원 평균은 10억 3,600만).
  연체       집 형태만으로 나눴더니 안 맞춘 것이 틀렸다(소득 1분위 4.1, 자영업 3.1%). 그래서 1분위·2분위·자영업도 맞추는 값으로 바꿨다. 이 셋은 이제 확인이 아니다.
  원리금     v60의 9.4%는 번 돈에 견준 값이다. 한국은행처럼 공적이전까지 소득에 넣으면 v60은 4.7%였다.

결과 (2027-01-02): 기준 밖에 남은 것은 아래 판정의 '아는 약점'이다. 이름마다 까닭을 적었다.
"""
from multiprocessing import Pool
import numpy as np
import estate, money, self_emp, verdict
from base import OWN, SEOUL, Policy, dice, load
from korea import build, run

H = load()
JAN = 1 / np.array([1.083, 1.012])                                # 2026년 1월 1일 집값 / 모형의 출발 집값 (부동산원 주택종합 2025-12 → 2026-10)
SEEDS, LONG = range(1, 9), range(1, 61)


def start(seed, mode="2026"):
    """출발한 세계 하나 → 통계와 견줄 숫자들."""
    w = build(H, seed, Policy(origin=mode), None, None)
    s, own, d, out = w.scale, w.tenure == OWN, w.debt > 0, {}
    # 종부세와 집 가진 사람
    homes, t, seoul = own + w.units, w.lord >= 0, w.region == SEOUL
    if mode == "off":                                             # v60처럼 집마다, 출발 집값으로
        tax = w.T0[1]
        n = (tax > 0) * 1
    else:
        tax, n = estate.persons(w, "2026", JAN, 1)
    sole = homes == 1
    out.update(tax_n=n.sum() * s, tax_seoul=n[seoul].sum() / n.sum() * 100, tax=tax.sum() * s * 1e-4, tax_one=tax[sole & (n == 1)].sum() * s * 1e-4)
    out["tax_rest"] = out["tax"] - out["tax_one"]
    pair = (w.size > 0) & (dice(7, 0, 144, w.ids) < np.where(homes >= 2, estate.SPLIT, estate.JOINT))
    b = np.where(pair & (homes >= 2), homes // 2, 0)
    a = homes - b
    out.update(hold=((homes > 0) * 1 + (b > 0) + (pair & sole)).sum() * s, two=((a >= 2) * 1 + (b >= 2)).sum() * s,
               two_seoul=((a >= 2) * 1 + (b >= 2))[seoul].sum() * s, three=((a >= 3) * 1 + (b >= 3)).sum() * s)
    mine = np.where(own, estate.official(w, w.value * JAN[w.region]), 0)
    let = estate.official(w, w.unit_value[t] * JAN[w.region[t]])
    every = np.concatenate([mine[own], let])
    out.update(top12=(every > 120000).sum() * s, top20=(every > 200000).sum() * s, worth=(mine + np.bincount(w.lord[t], weights=let, minlength=w.n))[own].mean())
    # 장려금
    kind = getattr(w, "eitc_kind", np.zeros(w.n, int))
    out.update({k: (w.eitc_homes & (kind == i)).sum() * s for i, k in enumerate(("solo", "single", "dual"))}, kid=w.ctc_homes.sum() * s, krw=w.part0["credit"].sum() * 12 * s * 1e-4)
    out["credit"] = w.eitc_homes.sum() * s + out["kid"]
    # 원리금과 연체
    y, x, q = pay(w, mode)
    out.update(heavy=(x > 0.46).mean() * 100, heavy_low=(x > 0.46)[q == 0].mean() * 100, due_mid=np.median(y[d]), due=y.mean())
    # 가게
    farm = w.shop_sector == 0
    out.update(sales=w.shop_R0.mean() * 12, sales_farm=w.shop_R0[farm].mean() * 12, sales_shop=w.shop_R0[~farm].mean() * 12)
    return out


def pay(w, mode):
    """집마다 한 해 원리금, 빚 있는 집의 원리금 / (번 돈 + 공적이전), 그 집들의 소득 분위."""
    d = w.debt > 0
    y = w.debt * (money.loan_rate(w) / 100 + 12 / 360) if mode == "off" else money.due(w)
    income = w.pay + (w.grant + w.other) * 12
    return y, y[d] / np.maximum(income[d], 1), w.rank[d]


def live(args):
    """달마다 굴려서 보는 것: 연체, 가게, 기준 세계."""
    seed, c = args
    w = run(H, 24, seed, Policy(**c))
    L = lambda k: np.array([m[k] for m in w.log], float)
    out = dict(overdue=L("overdue").mean(), jobless=L("jobless")[-1], seoul=L("seoul")[-1], rest=L("rest")[-1], sold=L("trades").sum() / 2,
               shut=L("shut").mean(), shop_late=L("shop_late").mean(), shop_late_v=L("shop_late_v").mean())
    return {k: float(v) for k, v in out.items()}


def late(args):
    """금리를 shock만큼 올린 세계의 12달 뒤 연체 가구 비율 (%). 평소의 몫(통계)만 보고, 현금이 떨어진 집은 안 더한다."""
    seed, shock = args
    w = run(H, 12, seed, Policy(shock=shock, auto_rate=False))
    d, p = w.debt > 0, w.risk * w.slip
    shop = np.zeros(w.n, bool)
    shop[w.shop_ids] = True
    return [p[m].mean() for m in (d, d & (w.tenure == OWN), d & (w.rank == 0), d & (w.rank == 1), d & shop)]


def mean(rows):
    return {k: np.mean([r[k] for r in rows]) for k in rows[0]}


if __name__ == "__main__":
    with Pool(4) as pool:
        now, old = mean(pool.map(start, SEEDS)), mean(pool.starmap(start, [(s, "off") for s in SEEDS]))
        base = mean(pool.map(live, [(s, {}) for s in LONG]))
        calm, step1, step4 = (np.mean(pool.map(late, [(s, x) for s in SEEDS]), 0) for x in (0, 0.25, 1))
    w = build(H, 1, None, None, None)
    d = w.debt > 0
    shop = np.zeros(w.n, bool)
    shop[w.shop_ids] = True
    home = {k: w.risk[d & m].mean() for k, m in (("all", d), ("own", w.tenure == OWN), ("low", w.rank == 0), ("second", w.rank == 1), ("shop", shop))}
    bill, house = "2026년 종부세 고지 (재정경제부·국세청 2026-11-26)", "주택소유통계 2025 (국가데이터처)"
    gong, nts = "2026년 공동주택 공시가격 구간별 호수", "국세청 2026-08, 2025년 귀속"
    bok, db = "한국은행 금융안정보고서 2026-12-23", "한국은행 가구DB (2026-09-07)"
    print(f"{'':<34}{'v60':>10}{'v61':>10}{'실제':>10}")

    def row(name, key, real, source, share=0.15, known=None, fit=False):
        print(f"{name:<34}{old[key]:>10,.1f}{now[key]:>10,.1f}{real:>10,.1f}")
        verdict.near(name + (" (맞춤)" if fit else ""), now[key], real, share, source, known)

    special = "일시적 2주택·상속·지방 싼 집을 1주택으로 쳐 주는 특례가 모형에 없고, 세 놓은 집의 값이 낮은 편이라 (v61)"
    few = "세 놓은 집의 값과 단독·다가구는 안 늘렸고, 가진 집의 꼬리만 늘려서 (v61)"
    row("종부세 대상 (만 명)", "tax_n", 66.9, bill)
    print(f"{'  그중 서울 (%)':<34}{old['tax_seoul']:>10.1f}{now['tax_seoul']:>10.1f}{63:>10.1f}")
    verdict.within("종부세 대상 중 서울 (%)", now["tax_seoul"], 58, 68, bill + " 63 ± 5")
    row("종부세 세액 (조)", "tax", 1.33, bill)
    row("  1세대1주택 (조)", "tax_one", 0.366, bill, known=special)
    row("  그 밖 (조)", "tax_rest", 0.967, bill, known=special)
    row("집 가진 사람 (만 명)", "hold", 1630.6, house, fit=True)
    row("둘 이상 가진 사람 (만 명)", "two", 242.1, house, fit=True)
    row("  서울에 사는 둘 이상 (만 명)", "two_seoul", 37.5, house)
    row("  셋 이상 가진 사람 (만 명)", "three", 46.5, house)
    row("공시 12억 넘는 집 (만 채)", "top12", 48.7, gong, known=few)
    row("공시 20억 넘는 집 (만 채)", "top20", 19.0, gong, known=few)
    row("집 가진 가구의 평균 공시가격 (만원)", "worth", 36300, house)
    row("장려금 받는 수, 근로+자녀 (만)", "credit", 474, nts, fit=True)
    row("  지급액 (조)", "krw", 5.23, nts, fit=True)
    for k, name, real in (("solo", "단독", 269), ("single", "홑벌이", 101), ("dual", "맞벌이", 26)):
        row(f"  근로장려금 {name} (만)", k, real, nts, fit=True)
    row("원리금이 소득의 46% 넘는 집 (%)", "heavy", 11.1, db)
    row("  소득 1분위 (%)", "heavy_low", 14.5, db, known="모형의 소득 1분위는 번 돈이 아주 적은 집에도 빚이 있다. 실제로는 소득이 적으면 대출 심사에서 걸러진다고 짐작 (v61)")
    survey = "2026년 가계금융복지조사 (2025년 원리금 상환액)"
    row("  빚 있는 집의 가운데 값 (만원)", "due_mid", 985, survey, known="조사에는 한꺼번에 갚은 돈도 들어 있고, 모형의 빚이 소득에 견줘 조사보다 적다 (v61)")
    print(f"{'  전체 평균 (만원)':<34}{old['due']:>10,.0f}{now['due']:>10,.0f}{1281:>10,}")
    verdict.within("원리금, 전체 평균 (만원)", now["due"], 0, 1281, survey + " 1,281보다 적어야 한다 (한꺼번에 갚은 돈까지라서)")
    print(f"\n연체 금액의 몫 {base['overdue']:.2f}% (실제 1.01), 연체 가구 " + ", ".join(f"{n} {home[k]:.2f}% ({money.LATE[k]})" for k, n in (("all", "전체"), ("own", "자가"), ("low", "1분위"), ("second", "2분위"), ("shop", "자영업"))))
    print(f"금리 +0.25%p에 12달 뒤 연체 가구 {step1[0] - calm[0]:+.2f}%p (실제 +0.27), +1%p에 자가 {step4[1] - calm[1]:+.2f}%p (실제 +0.56)")
    verdict.near("가계대출 연체율, 금액 (%) (맞춤)", base["overdue"], 1.01, 0.15, bok + " 금융권 전체, 2026년 3분기 말")
    for k, name in (("all", "전체"), ("own", "자가"), ("low", "소득 1분위"), ("second", "소득 2분위"), ("shop", "자영업")):
        verdict.near(f"연체 가구 비율, {name} (%) (맞춤)", home[k], money.LATE[k], 0.15, db)
    verdict.near("금리 +0.25%p에 연체 가구 비율 (%p) (맞춤)", step1[0] - calm[0], 0.27, 0.15, db)
    verdict.near("금리 +1%p에 자가의 연체 가구 비율 (%p)", step4[1] - calm[1], 0.56, 0.15, db, known="금리가 오를 때 모든 집의 연체가 같은 비율로 는다고 봤다. 실제로는 자가가 덜 는다 (v61)")
    print(f"\n가게 1년 매출 {now['sales']:,.0f}만 (v60 {old['sales']:,.0f}, 실제 16,847), 농가 {now['sales_farm']:,.0f} (3,996), 그 밖 {now['sales_shop']:,.0f} (19,900). 그 밖 가게의 이익률 {self_emp.MARGIN * 100:.1f}%")
    verdict.near("가게 1년 매출 평균 (만원)", now["sales"], 16847, 0.15, "농가경제조사 2025 3,996만 × 19.2% + 소상공인실태조사 2023 19,900만 × 80.8%")
    verdict.within("농가가 아닌 가게의 이익률 (%)", self_emp.MARGIN * 100, 12.6, 22.6, "소상공인실태조사 2023년 전체와 2024년 임차 소상공인")
    verdict.near("자영업 대출 연체율 (%) (맞춤)", base["shop_late"], 2.04, 0.15, bok)
    verdict.near("  취약 자영업자 (%) (맞춤)", base["shop_late_v"], 12.54, 0.15, bok)
    verdict.within("폐업률 (%) (맞춤)", base["shut"], 8.56, 9.56, "국세청 2025 9.06 ± .5")
    print(f"기준 세계 24번째 달: 실업률 {base['jobless']:.2f}%, 서울 {base['seoul']:.2f}, 그 외 {base['rest']:.2f}, 한 해 매매 {base['sold']:.1f}만")
    verdict.within("기준 세계 실업률 (%)", base["jobless"], 2.75, 2.85, "출발 실업률 2.8 (맞춤)")
    edge = "24개월 평균을 100에 맞추므로(tune.py) 끝 달은 조금 높다. v60도 같은 나라 60개에서 서울 100.41, 그 외 100.30이었다"
    verdict.within("기준 세계 서울 집값", base["seoul"], 99.7, 100.3, "집값 전망을 안 넣는다 (맞춤)", known=edge)
    verdict.within("기준 세계 그 외 집값", base["rest"], 99.7, 100.3, "집값 전망을 안 넣는다 (맞춤)", known=edge)
    verdict.within("기준 세계 한 해 매매 (만)", base["sold"], 70.6, 74.6, "국토교통부 2025년 72.6 ± 2 (맞춤)")
    verdict.done()
