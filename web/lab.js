// 정책 실험실 계산. 화면(index.html)과 검사(test.js)가 같이 쓴다. 파이썬 sim/lab.py와 같은 순서로 같은 값을 낸다.
// 정책을 바꾼 나라와 바꾸지 않은 나라(기준 세계)를 같은 시드로 짝지어 돌리고, 시드마다의 차이로 중앙값과 80% 범위를 낸다.
const Lab = (() => {
  const K = typeof Korea !== "undefined" ? Korea : require("./engine.js");
  const BASE = { rate: 3.25, ltv: 0.40, coupon: 0, auto: true, scenario: "none" };
  const POLICIES = ["rate", "ltv", "coupon"], SERIES = ["seoul", "rest", "jobless", "demand"];

  function crowd(n, k, seed) { const d = K.dice(seed, 0, 99); return Array.from({ length: n }, (_, i) => i).sort((a, b) => d(a) - d(b)).slice(0, k); }

  function world(homes, seed, c, months = 24) {
    const w = K.build(homes, seed);
    if (!c.auto) w.policy.auto_rate = false;
    if (c.scenario === "worry") for (const i of crowd(w.n, 300, seed)) w.worry[i] = 0.9;
    const d = c.rate - BASE.rate;
    w.rate += d; w.loanRate += d; w.policy.start_rate += d; w.policy.ltv = [c.ltv, 0.7]; w.policy.coupon = c.coupon;
    const tenure = [...w.tenure], rank = [...w.rank];
    for (let m = 0; m < months; m++) K.step(w);
    const worth = w.cash.map((x, i) => x + w.deposit[i] + w.value[i] * w.price[w.region[i]] - w.debt[i]);
    return { series: Object.fromEntries(SERIES.map(k => [k, w.log.map(x => x[k])])), spent: w.spent, worth, tenure, rank };
  }

  const band = a => [0.1, 0.5, 0.9].map(p => K.quantile(a, p));
  function summarize(base, pol) {
    const out = { series: {}, groups: {} };
    for (const k of SERIES) {
      const months = base[0].series[k].length, at = (runs, m) => runs.map(r => r.series[k][m]);
      out.series[k] = {
        base: Array.from({ length: months }, (_, m) => band(at(base, m))),
        policy: Array.from({ length: months }, (_, m) => band(at(pol, m))),
        diff: Array.from({ length: months }, (_, m) => band(pol.map((r, s) => r.series[k][m] - base[s].series[k][m]))),
      };
    }
    const first = base[0];
    for (const [name, key, n] of [["quintile", "rank", 5], ["tenure", "tenure", 3]]) {
      out.groups[name] = Array.from({ length: n }, (_, g) => {
        const ids = first[key].map((x, i) => x === g ? i : -1).filter(i => i >= 0), spend = [], worth = [];
        base.forEach((b, s) => {
          const p = pol[s]; let sb = 0, sp = 0, dw = 0;
          for (const i of ids) { sb += b.spent[i]; sp += p.spent[i]; dw += p.worth[i] - b.worth[i]; }
          spend.push((sp - sb) / sb * 100); worth.push(dw / ids.length);
        });
        return { spend: band(spend), worth: band(worth), homes: ids.length };
      });
    }
    return out;
  }
  const baseOf = c => ({ ...c, ...Object.fromEntries(POLICIES.map(k => [k, BASE[k]])) });
  function experiment(homes, c, seeds = 30, months = 24) {
    c = { ...BASE, ...c };
    const b = [], p = [];
    for (let s = 1; s <= seeds; s++) { b.push(world(homes, s, baseOf(c), months)); p.push(world(homes, s, c, months)); }
    return summarize(b, p);
  }
  return { BASE, POLICIES, SERIES, world, summarize, experiment, baseOf };
})();
if (typeof module !== "undefined") module.exports = Lab;
