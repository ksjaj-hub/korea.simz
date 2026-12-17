// 같은 가구와 시드로 계산한 12개월 매수 목적별 비교표.
(async () => {
  const byId = id => document.getElementById(id);
  const policy = byId("buyerPolicy"), area = byId("buyerArea"), box = byId("buyerOutput");
  const count = new Intl.NumberFormat("ko-KR", {minimumFractionDigits: 1, maximumFractionDigits: 1});
  const money = value => value == null ? "—" : Math.round(value).toLocaleString("ko-KR");
  try {
    const response = await fetch("buyer_report.json");
    if (!response.ok) throw new Error();
    const data = await response.json();
    function render() {
      const rows = data[policy.value][area.value], base = data.base[area.value];
      const html = rows.map((r, i) => {
        const delta = r.count - base[i].count;
        const change = (delta > 0 ? "+" : "") + delta.toFixed(2);
        return `<tr><th scope="row">${r.label}</th><td>${count.format(r.count)}</td>
          <td>${change}</td><td>${money(r.price)}</td><td>${money(r.loan)}</td></tr>`;
      }).join("");
      box.innerHTML = `<div class="tablewrap"><table>
        <thead><tr><th>목적</th><th>거래</th><th>차이</th><th>매매가</th><th>새 대출</th></tr></thead>
        <tbody>${html}</tbody></table></div>`;
    }
    policy.addEventListener("change", render);
    area.addEventListener("change", render);
    render();
  } catch {
    box.textContent = "매수 비교표를 열 수 없어요. 페이지를 새로고침해 주세요.";
  }
})();
