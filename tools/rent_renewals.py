"""서울 아파트의 갱신 전후 계약을 비교한다. 저장한 국토부 자료만 읽는다.

이전 월세 공란이 실제 0원인지는 모른다. 명시한 0원만 쓴 표본과
빈칸도 0원으로 간주한 추정 표본을 구분한다. 금액은 만원이다.
"""
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
from statistics import mean, median

DATA = Path(__file__).resolve().parents[1] / "data" / "api"
PART = 0.10  # 한국은행 금융안정보고서(2025.12) 아파트 가정, sim/estate.py RENT_PART
RATE = 4.7   # 기존 모형의 서울 전환율(연 %, 추정). 시기별 실제 금리를 뜻하지 않는다.


def amount(value):
    return int(value.replace(",", "")) if value.strip() else None


def read_year(year, months, audit=None):
    # 월별 합계와 대조해 특정 달이나 자치구 자료가 빠진 경우 중단한다.
    with (DATA / "apt_rent_monthly.csv").open(encoding="utf-8-sig") as f:
        expected = {(r["sgg"], r["ym"]): int(r["renew_n"]) for r in csv.DictReader(f)
                    if r["sgg"].startswith("11") and year * 100 < int(r["ym"]) <= year * 100 + months}
    if len(expected) != 25 * months:
        raise ValueError(f"{year}년 서울 25개 구의 월별 요약이 부족합니다")
    for (code, ym), n in sorted(expected.items()):
        path = DATA / "raw" / f"apt_rent_{code}_{ym}.json"
        rows = [r for r in json.loads(path.read_text(encoding="utf-8")) if r["contractType"] == "갱신"]
        if len(rows) != n:
            raise ValueError(f"{path.name} 갱신 건수가 월별 요약과 다릅니다")
        for r in rows:
            old, prev, dep, rent = (amount(r[k]) for k in ("preDeposit", "preMonthlyRent", "deposit", "monthlyRent"))
            if old and old > 0 and prev in (None, 0) and rent is not None and dep is not None:
                if audit is not None:
                    audit.add(ym, code, r, old, prev, dep, rent)
                yield old, prev, dep, rent


class Audit:
    # 공개 자료로는 같은 동·호의 중복 여부를 확인할 수 없으므로 합치거나 지우지 않는다.
    def __init__(self):
        self.months = defaultdict(Counter)
        self.december = Counter()

    def add(self, ym, code, row, old, prev, dep, rent):
        counts = self.months[ym]
        counts["전체"] += 1
        counts["0명시"] += prev == 0
        counts["명시전환"] += prev == 0 and rent > 0
        if rent > 0:
            kind = "증액" if dep > old else "유지" if dep == old else "감액"
            counts[kind] += 1
            if ym == "202512" and kind == "증액":
                self.december[code, row["umdNm"], row["aptNm"], int(row["dealDay"])] += 1

    def report(self):
        print("계약월,0명시,명시전환,공란포함,추정전환,유지,감액,증액")
        for ym, c in sorted(self.months.items()):
            types = [c[k] for k in ("유지", "감액", "증액")]
            print(ym, c["0명시"], c["명시전환"], c["전체"], sum(types), *types, sep=",")
        for key, label in ((slice(1), "구"), (slice(3), "단지"), (3, "거래일"), (slice(4), "단지·거래일")):
            grouped = Counter()
            for row, count in self.december.items():
                grouped[row[key]] += count
            print("2025년 12월 증액형", label, "그룹 수", len(grouped), "상위 3곳 또는 날짜", grouped.most_common(3))



def summary(rows):
    switched = [(old, dep, rent) for old, _, dep, rent in rows if rent > 0]
    out = dict(renewals=len(rows), switched=len(switched),
               percent=100 * len(switched) / len(rows) if rows else None)
    if switched:
        old, dep, rent = zip(*switched)
        # 갱신 시점의 전세 환산액은 모른다. 종전 보증금을 대입해 규모만 비교한다.
        reference = [v * PART * RATE / 1200 for v in old]
        out.update(old_median=median(old), deposit_median=median(dep), rent_median=median(rent),
                   rent_mean=mean(rent), unchanged=sum(a == b for a, b in zip(old, dep)),
                   old_mean=mean(old), reference_mean=mean(reference),
                   reference_median=median(reference))
    return out


def by_type(rows):
    """종전 보증금과의 차이로 세 유형을 나눈다. 증액 시 환산 기준은 연 4.7%로 고정한다."""
    groups = {"유지": [], "감액": [], "증액": []}
    for old, _, dep, rent in rows:
        if rent > 0:
            key = "유지" if dep == old else "감액" if dep < old else "증액"
            groups[key].append((old, dep, rent))
    n = sum(map(len, groups.values()))
    result = {}
    for key, contracts in groups.items():
        item = {"건수": len(contracts), "비중(%)": 100 * len(contracts) / n if n else None}
        result[key] = item
        if not contracts:
            continue
        item["보증금 증감 중앙값"] = median(b - a for a, b, _ in contracts)
        item["첫 월세 중앙값"] = median(m for _, _, m in contracts)
        item["첫 월세 평균"] = mean(m for _, _, m in contracts)
        if key == "감액":
            item["감액률 중앙값"] = median((a - b) / a for a, b, _ in contracts)
        if key == "증액":
            item["환산 인상분 중 보증금 몫 중앙값"] = median(
                (b - a) / (b - a + 1200 * m / RATE) for a, b, m in contracts)
    return result


if __name__ == "__main__":
    # 2026-12-14 저장본. 신고가 덜 끝난 11~12월은 빼고 2026년은 비교에만 사용한다.
    audit = Audit()
    for year, months in ((2025, 12), (2025, 11), (2025, 10), (2026, 10)):
        rows = list(read_year(year, months, audit if (year, months) in ((2025, 12), (2026, 10)) else None))
        period = f"{year}년 1~{months}월"
        print(period, "이전 월세 0원 명시", summary([r for r in rows if r[1] == 0]))
        print(period, "공란 포함 추정", summary(rows))
        for kind, data in by_type(rows).items():
            print(period, kind, data)
    audit.report()
