// 가구별 짝을 유지해야 하므로 집단 평균을 담은 base_worlds로 계산하지 않는다.
(async () => {
  const el = id => document.getElementById(id);
  const group = el("studyGroup"), method = el("studyMethod"), box = el("studyOutput");
  const fmt = (x, digits = 0) => x.toLocaleString("ko-KR", {minimumFractionDigits: digits, maximumFractionDigits: digits});
  const mid = (r, key, digits = 0) => r ? fmt(r[key][1], digits) : "—";
  try {
    const response = await fetch("renewal_risk.json");
    if (!response.ok) throw new Error("비교표 파일 오류");
    const report = await response.json();
    function render() {
      const rows = [6, 12, 24].map(m => report[method.value][m][group.value]);
      const last = rows[2];
      const row = (label, key, digits = 0) => '<tr><th scope="row">' + label + '</th>' +
        rows.map(r => '<td>' + mid(r, key, digits) + '</td>').join("") + '</tr>';
      const header = '<thead><tr><th>모형 가구 기준</th><th>6개월</th><th>12개월</th><th>24개월</th></tr></thead>';
      const table = body => '<div class="tablewrap"><table>' + header + '<tbody>' + body + '</tbody></table></div>';
      const headline = last ? `<p>24개월째 새 적자 비율 <strong>${mid(last, "share", 1)}%</strong></p>
        <p class="sub">${last.seeds}회 실험의 가운데 80% 범위는 ${fmt(last.share[0], 1)}~${fmt(last.share[2], 1)}%예요. 표본이 작으면 결과가 크게 흔들려요.</p>` : '<p>24개월째 비교할 가구가 없어요.</p>';
      const note = method.value === "survey" && group.value === "low"
        ? '<p class="sub">24개월 누적 소비는 기준보다 집당 22.6만 원 줄었어요. 시작할 때 빚이 있던 가구에서는 51.9만 원, 빚이 없던 가구에서는 15.2만 원 줄었어요.</p>'
        : "";
      const loans = last && last.lease ? '<section id="studyLoans"><h3>대출 잔액과 보증금 상환</h3>' +
        '<p class="sub">금리 4.25%에서 집당 평균을 구한 뒤 30회 중앙값을 표시했어요. 단위는 만 원입니다.</p>' +
        table(row("전세대출", "lease", 1) + row("주택담보대출", "mortgage", 1) +
          row("신용대출", "credit", 1) + row("기타 부채", "other", 1) + row("금융 부채 합계", "total", 1) +
          row("갱신 때 반환", "refund", 1) + row("↳ 대출 상환", "paid", 1) + row("↳ 남은 현금", "retained", 1) +
          row("매수 때 전세대출 상환", "purchase_paid", 1)) +
        '<p class="sub">갱신·매수 금액은 시작부터 누적한 값입니다. 갱신 때 남은 현금은 반환액에서 전세대출 상환액을 뺀 돈이에요. 대출 종류별 잔액과 상환 순서는 추정입니다.</p></section>' : "";
      const terms = last && last.interest0 ? '<section id="studyTerms"><h3>그달의 이자와 원금</h3>' +
        '<p class="sub">가구당 청구액을 만 원 단위로 표시했어요. 변동금리는 6개월마다, 고정금리는 계약이 끝날 때 바뀐다고 가정했어요.</p>' +
        table(row("이자 · 3.25%", "interest0", 2) + row("이자 · 4.25%", "interest1", 2) +
          row("이자 차이", "interest_diff", 2) + row("원금 · 4.25%", "principal", 2)) +
        '<p class="sub">한국은행 2026년 10월 은행 주담대 고정금리 비중은 잔액 60.5%, 신규 38.1%예요. 전세·신용대출 비중은 추정했어요. 주담대 30년, 신용 5년 원금 균등상환과 전세 2년 갱신을 가정해요. 보증금으로 갚은 원금은 아래에 따로 표시했어요.</p></section>' : "";
      box.innerHTML = headline + table(
        row("비교 가구", "n", 1) + row("새 적자", "entered", 1) + row("적자 해소", "exited", 1) +
        row("새 적자 비율 (%)", "share", 1) + row("월 잔액 차이 (만 원)", "balance", 2) +
        (loans ? row("누적 소비 차이 (만 원)", "consumption", 1) : "")) +
        note + '<p class="sub">소비를 줄여도 잔액이 늘 수 있어요. 항목별 중앙값입니다. 가구 수에 소수점이 생기거나 합계가 다를 수 있어요. 차이는 4.25%에서 3.25%를 뺀 값입니다.</p>' +
        terms + loans + '<details class="more"><summary>적자·연체 가구 수와 보증금 정산 보기</summary>' + table(
          row("적자 · 3.25%", "baseline", 1) + row("적자 · 4.25%", "policy", 1) +
          row("연체 · 3.25%", "late0", 1) + row("연체 · 4.25%", "late1", 1) +
          row("갱신 여부 바뀜", "changed", 1) + row("순자산 차이", "worth", 1) +
          row("누적 반환받은 돈", "refund", 1) + row("누적 갱신 대출", "loan", 1)) +
        '<p class="sub">금액은 집당 평균(만 원)입니다. 반환받은 보증금과 새로 빌린 갱신 대출은 4.25%에서의 누적액입니다. 연체는 그달에 원리금과 월세를 다 내지 못한 가구입니다.</p></details>';
    }
    method.addEventListener("change", render);
    group.addEventListener("change", render);
    render();
  } catch {
    box.textContent = "비교표를 열 수 없어요. 페이지를 새로고침해 주세요.";
  }
})();
