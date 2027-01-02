// 휴대폰 화면 검사(선택): 폭 360px에서 화면이 가로로 넘치지 않고, 실험이 끝나며, 결과마다 근거 등급과 한계가 있는지 본다.
// 필요: npm i playwright && npx playwright install chromium   실행: node mobile_test.js (인터넷이 막혀 있으면 PYODIDE_DIR=...)
const assert = require("assert"), { chromium } = require("playwright"), serve = require("./serve.js");
(async () => {
  const server = await serve(), b = await chromium.launch(), p = await b.newPage({ viewport: { width: 360, height: 800 }, isMobile: true, hasTouch: true }), errs = [];
  p.on("pageerror", e => errs.push(e.message));
  await p.goto(server.url);
  const done = () => p.waitForFunction(() => !document.getElementById("go").disabled && /시드 \d+개 ·/.test(document.getElementById("status").textContent), null, { timeout: 300000 });
  await done();
  assert.strictEqual(await p.evaluate(() => getComputedStyle(document.getElementById("zero")).display), "block", "기준값인데 '차이 0' 안내가 없다");
  await p.evaluate(() => { const s = (id, v) => { const e = document.getElementById(id); e.value = v; e.dispatchEvent(new Event("input")); }; s("rate", 2.25); s("ltv", 0.7); s("coupon", 30); document.getElementById("scenario").value = "worry"; });
  await p.tap("#go"); await done();
  await p.waitForFunction(() => /^답의 폭:/.test(document.getElementById("spread").textContent), null, { timeout: 300000 });   // 규칙 숫자까지 바꾼 폭 (v59)
  assert(await p.evaluate(() => [...document.querySelectorAll("[data-at]")].every(e => e.dataset.wide)), "답의 폭으로 안 바뀐 범위가 있다");
  const ahead = await p.evaluate(() => [...document.querySelectorAll("[data-future]")].map(e => e.offsetHeight && +(e.textContent.match(/80%로 (\d+)~(\d+) 사이/) || []).slice(1).reduce((lo, hi) => hi - lo)));   // 앞날 집값 자체의 폭 (v65)
  assert(ahead.length === 2 && ahead.every(w => w >= 5), `집값 카드에 앞날 집값의 폭이 없거나 너무 좁다: ${ahead}`);
  const r = await p.evaluate(() => ({ wide: document.documentElement.scrollWidth, tables: [...document.querySelectorAll(".tablewrap")].map(t => t.scrollWidth - t.clientWidth),
    cards: [...document.querySelectorAll("[data-result]")].map(c => !!c.querySelector(".grade") && /한계/.test(c.innerText)) }));
  assert(r.wide <= 360, `가로로 ${r.wide}px까지 넘친다`); assert(r.tables.every(x => x <= 0), "표가 넘친다");
  assert(r.cards.length === 13 && r.cards.every(Boolean), "결과 카드에 근거 등급이나 한계가 없다");
  // 장기 모드(v19): 그래프 12개, 24개월 정책을 50년에 이어 붙였다는 줄
  await p.waitForFunction(() => /24개월 정책 계속/.test(document.getElementById("longRegion").textContent), null, { timeout: 120000 });
  const L = await p.evaluate(() => ({ n: document.querySelectorAll("[data-long]").length, wide: document.documentElement.scrollWidth }));
  assert.strictEqual(L.n, 12, "장기 모드 그래프가 12개가 아니다"); assert(L.wide <= 360, `장기 모드가 가로로 ${L.wide}px까지 넘친다`);
  assert.deepStrictEqual(errs, []);
  console.log("통과: 360px 화면에서 실험이 돌고, 넘치지 않고, 결과마다 근거 등급과 한계가 있어요. 장기 모드가 24개월 정책을 이어 받아요");
  await b.close(); server.close();
})();
