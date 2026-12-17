// 휴대폰 화면 검사(선택): 폭 360px에서 화면이 가로로 넘치지 않고, 실험이 끝나며, 결과마다 근거 등급과 한계가 있는지 본다.
// 필요: npm i playwright && npx playwright install chromium   실행: node mobile_test.js (인터넷이 막혀 있으면 PYODIDE_DIR=...)
const assert = require("assert"), { chromium } = require("playwright"), serve = require("./serve.js");
(async () => {
  const server = await serve(), b = await chromium.launch(), p = await b.newPage({ viewport: { width: 360, height: 800 }, isMobile: true, hasTouch: true }), errs = [];
  p.on("pageerror", e => errs.push(e.message));
  await p.goto(server.url);
  const done = () => p.waitForFunction(() => {
    const status = document.getElementById("status").textContent;
    if (status.includes("계산 실패")) throw new Error(status);
    return !document.getElementById("go").disabled && /시드 \d+개 ·/.test(status);
  }, null, { timeout: 300000 });
  await done();
  assert.strictEqual(await p.evaluate(() => getComputedStyle(document.getElementById("zero")).display), "block", "기준값인데 '차이 0' 안내가 없다");
  await p.evaluate(() => { const s = (id, v) => { const e = document.getElementById(id); e.value = v; e.dispatchEvent(new Event("input")); }; s("rate", 2.25); s("ltv", 0.7); s("coupon", 30); document.getElementById("scenario").value = "worry"; });
  await p.tap("#go"); await done();
  const r = await p.evaluate(() => ({ wide: document.documentElement.scrollWidth, tables: [...document.querySelectorAll(".tablewrap")].map(t => t.scrollWidth - t.clientWidth),
    cards: [...document.querySelectorAll("[data-result]")].map(c => !!c.querySelector(".grade") && /한계/.test(c.innerText)) }));
  assert(r.wide <= 360, `가로로 ${r.wide}px까지 넘친다`); assert(r.tables.every(x => x <= 0), "표가 넘친다");
  assert(r.cards.length === 12 && r.cards.every(Boolean), "결과 카드에 근거 등급이나 한계가 없다");
  // 장기 모드(v19): 그래프 12개, 24개월 정책을 50년에 이어 붙였다는 줄
  await p.waitForFunction(() => /24개월 정책 계속/.test(document.getElementById("longRegion").textContent), null, { timeout: 120000 });
  const L = await p.evaluate(() => ({ n: document.querySelectorAll("[data-long]").length, wide: document.documentElement.scrollWidth }));
  assert.strictEqual(L.n, 12, "장기 모드 그래프가 12개가 아니다"); assert(L.wide <= 360, `장기 모드가 가로로 ${L.wide}px까지 넘친다`);
  await p.tap("#reset"); await done();
  await p.tap("#tab-home");
  await p.getByText("보증금에 따른 첫 월세 비교", {exact:true}).tap();
  assert.match(await p.locator("#rentExampleV").innerText(), /15\.67만 원/);
  await p.locator("#rentExample").fill("30000");
  assert.match(await p.locator("#rentExampleV").innerText(), /11\.75만 원/);
  assert.strictEqual(await p.locator("#rent_switch").inputValue(), "0");
  await p.tap("#seoulRent");
  assert.strictEqual(await p.locator("#rent_area").inputValue(), "seoul");
  assert.strictEqual(await p.locator("#rent_method").inputValue(), "mix");
  await p.tap("#go"); await done();
  assert.strictEqual(await p.locator("#rent_switchV").textContent(), "7.8%");
  assert.match(await p.locator("#r-switched > .note").innerText(), /서울 누적 · 계약당 첫 월세 평균/);
  assert.match(await p.locator("#r-switched .big").innerText(), /만 건/);
  assert.strictEqual(await p.locator("#rentTypes tbody tr").count(), 3);
  assert(await p.locator("#rentTypes").evaluate(e => e.scrollWidth <= e.clientWidth));
  await p.locator("#rent_method").selectOption("keep");
  await p.tap("#go"); await done();
  assert.match(await p.locator('#rentTypes [data-type="keep"]').innerText(), /100\.0%/);
  assert.match(await p.locator('#rentTypes [data-type="cut"]').innerText(), /—/);
  assert(await p.locator("#rentNote").isVisible());
  assert(await p.evaluate(() => document.documentElement.scrollWidth <= 360));
  await p.tap("#reset"); await done();
  assert.strictEqual(await p.locator("#rent_switch").inputValue(), "0");
  assert.strictEqual(await p.locator("#r-switched").count(), 0);
  assert.strictEqual(await p.locator("#rent_area").inputValue(), "all");
  assert.strictEqual(await p.locator("#rent_method").inputValue(), "fixed");
  assert.strictEqual(await p.locator("#rentMethods").isVisible(), false);
  assert.strictEqual(await p.locator("#rentExample").inputValue(), "40000");
  // 독립 실험은 상단 손잡이와 별개이며, 모든 조합에서 표가 화면 안에 들어와야 한다.
  // 매수 목적별 대출 비교. 표시 값과 거래가 없는 경우를 모두 확인한다.
  const buys = require("./buyer_report.json");
  const body = p.locator("#buyerOutput tbody");
  await body.waitFor();
  for (const policy of ["base", "first", "invest", "rate"]) {
    await p.locator("#buyerPolicy").selectOption(policy);
    for (const area of ["0", "1"]) {
      await p.locator("#buyerArea").selectOption(area);
      const values = buys[policy][area];
      assert.strictEqual(await body.locator("tr").count(), 4);
      for (const [index, row] of values.entries()) {
        const cells = body.locator("tr").nth(index);
        assert.strictEqual(await cells.locator("th").innerText(), row.label);
        assert.strictEqual(await cells.locator("td").first().innerText(), row.count.toLocaleString("ko-KR", {minimumFractionDigits: 1, maximumFractionDigits: 1}));
        assert.strictEqual(await cells.locator("td").last().innerText(), row.loan == null ? "—" : Math.round(row.loan).toLocaleString("ko-KR"));
      }
      assert(await p.locator("#buyerOutput .tablewrap").evaluate(e => e.scrollWidth <= e.clientWidth));
    }
  }
  assert(buys.base[0][0].count > buys.first[0][0].count);
  assert.strictEqual(buys.base[0][3].count, 0);
  assert(buys.invest[0][3].count > 0);
  assert.strictEqual(buys.invest[0][3].loan, 0);
  await p.locator("#studyOutput strong").waitFor();
  const trades = p.locator("#renewalStudy > details").first();
  await trades.locator("summary").tap();
  assert.strictEqual(await trades.locator("tbody tr").count(), 4);
  assert.strictEqual(await trades.locator("tbody tr:nth-child(2) td:first-of-type").innerText(), "194,470");
  assert(await trades.locator(".tablewrap").evaluate(e => e.scrollWidth <= e.clientWidth));
  await trades.locator("summary").tap();
  const market = p.locator("#regionalDemand");
  await market.locator("summary").tap();
  assert.strictEqual(await market.locator("table").first().locator("tbody tr").count(), 5);
  assert.deepStrictEqual(await market.locator("table").first().locator("tbody tr:last-child td").allTextContents(), ["4.52%", "1.08%"]);
  assert.deepStrictEqual(await market.locator("#regionalScores tbody tr:nth-child(2) td").allTextContents(), ["2.2007%p", "2.4261%p"]);
  assert(await market.locator(".tablewrap").evaluateAll(tables => tables.length === 2 && tables.every(e => e.scrollWidth <= e.clientWidth)));
  await market.locator("summary").tap();
  for (const method of ["legacy", "survey", "fixed", "mix", "keep", "cut", "raise", "split", "aligned", "aligned_mix", "terms", "terms_mix"]) {
    await p.locator("#studyMethod").selectOption(method);
    for (const group of ["low", "other", "all", "seoul", "lowSeoul", "landlord"]) {
      await p.locator("#studyGroup").selectOption(group);
      const record = require("./renewal_risk.json")[method][24][group];
      if (!record) {
        assert((await p.locator("#studyOutput").innerText()).includes("비교할 가구가 없어요"));
        continue;
      }
      const expected = record.share[1];
      assert.strictEqual(await p.locator("#studyTerms").count(), method.startsWith("terms") ? 1 : 0);
      if (method.startsWith("terms")) {
        assert.strictEqual(await p.locator("#studyTerms tbody tr").count(), 4);
        assert.strictEqual(await p.locator("#studyTerms tbody tr:nth-child(3) td:last-child").innerText(),
          record.interest_diff[1].toLocaleString("ko-KR", {minimumFractionDigits: 2, maximumFractionDigits: 2}));
      }
      assert.strictEqual(await p.locator("#studyLoans").count(), record.lease ? 1 : 0);
      if (record.lease) {
        assert.strictEqual(await p.locator("#studyLoans tbody tr").count(), 9);
        assert.strictEqual(await p.locator("#studyLoans tbody tr:first-child td:last-child").innerText(),
          record.lease[1].toLocaleString("ko-KR", {minimumFractionDigits: 1, maximumFractionDigits: 1}));
      }
      assert.strictEqual(await p.locator("#studyOutput strong").innerText(), expected.toLocaleString("ko-KR", {minimumFractionDigits: 1, maximumFractionDigits: 1}) + "%");
    }
  }
  await p.locator("#studyOutput summary").tap();
  assert(await p.evaluate(() => document.documentElement.scrollWidth <= 360 &&
    [...document.querySelectorAll("#studyOutput .tablewrap")].every(e => e.scrollWidth <= e.clientWidth)));
  assert.strictEqual(await p.locator("#rent_switch").inputValue(), "0");
  assert.deepStrictEqual(errs, []);
  console.log("통과: 360px 화면에서 실험이 돌고, 넘치지 않고, 결과마다 근거 등급과 한계가 있어요. 장기 모드가 24개월 정책을 이어 받아요");
  await b.close(); server.close();
})();
