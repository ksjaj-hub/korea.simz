// 쌍둥이 검사: 같은 나라, 같은 행동이면 파이썬과 자바스크립트의 모든 숫자가 같아야 한다
const assert = require("assert"), fs = require("fs"), path = require("path"), { execFileSync } = require("child_process"), K = require("./engine.js");
const sim = path.join(__dirname, "../sim"), [head, ...rows] = fs.readFileSync(path.join(sim, "homes.csv"), "utf8").trim().split("\n").map(l => l.split(","));
const homes = Object.fromEntries(head.map((k, c) => [k.trim(), rows.map(r => +r[c])]));
const tests = [[1, []], [2, [[0, "worry", 0.9]]], [3, [[0, "hope", 0.9], [6, "rate", 1], [12, "ltv", 0.2]]], [4, [[0, "worry", 0.9], [6, "coupon", 20], [12, "rate", -1], [18, "hope", -0.9]]], [5, [[0, "ltv", 0.7], [6, "worry", -0.9]]]];
const py = JSON.parse(execFileSync("python3", ["twin.py"], { cwd: sim, input: JSON.stringify(tests), maxBuffer: 1e8 }));
tests.forEach(([seed, moves], g) => {
  const w = K.build(homes, seed), d = K.dice(seed, 0, 99), crowd = rows.map((_, i) => i).sort((a, b) => d(a) - d(b)).slice(0, 300);
  for (let m = 0; m < 24; m++) {
    for (const [when, kind, x] of moves) if (when === m) {
      if (kind === "worry" || kind === "hope") for (const i of crowd) w[kind][i] = x;
      else if (kind === "rate") { w.rate += x; w.loanRate += x; w.policy.start_rate += x; }
      else if (kind === "ltv") w.policy.ltv = [x, 0.7]; else w.policy.coupon = x;
    }
    K.step(w);
    for (const k in w.log[m]) assert(Math.abs(w.log[m][k] - py[g].log[m][k]) < 1e-6, `실험 ${g}, ${m + 1}개월째 ${k}: JS ${w.log[m][k]} / 파이썬 ${py[g].log[m][k]}`);
  }
  for (const k of ["cash", "debt", "tenure"]) w[k].forEach((x, i) => assert(Math.abs(x - py[g][k][i]) < 1e-3, `실험 ${g} ${i}번 집 ${k}: JS ${x} / 파이썬 ${py[g][k][i]}`));
});
console.log(`통과: 실험 ${tests.length}번, 24개월, 2,250집의 돈과 집이 파이썬과 똑같아요`);

// 실험실 검사: 화면이 내는 요약(중앙값, 80% 범위, 집단별 영향)이 파이썬 sim/lab.py와 같아야 하고,
// 모든 정책이 기준값이면 기준 세계와의 차이가 정확히 0이어야 한다
const Lab = require("./lab.js");
const shown = new Function(fs.readFileSync(path.join(__dirname, "homes.js"), "utf8") + "return HOMES;")();
assert.deepStrictEqual(shown, homes, "homes.js가 homes.csv와 다르다. node make_homes.js를 다시 실행한다");
const jobs = [{ c: {}, seeds: 30, months: 24 }, { c: { rate: 2.25, ltv: 0.7, coupon: 30, scenario: "worry" }, seeds: 30, months: 24 },
  { c: { rate: 4.25, auto: false }, seeds: 30, months: 24 }, { c: { ltv: 0.2, coupon: 10, auto: false, scenario: "worry" }, seeds: 30, months: 24 },
  { c: { auto: false, scenario: "worry" }, seeds: 30, months: 24 }];
const labPy = JSON.parse(execFileSync("python3", ["lab.py"], { cwd: sim, input: JSON.stringify(jobs), maxBuffer: 1e8 }));
const near = (a, b, where) => {
  if (Array.isArray(a)) return a.forEach((x, i) => near(x, b[i], `${where}[${i}]`));
  if (typeof a === "object") return Object.keys(a).forEach(k => near(a[k], b[k], `${where}.${k}`));
  assert(Math.abs(a - b) <= 1e-6 * Math.max(1, Math.abs(b)), `${where}: JS ${a} / 파이썬 ${b}`);
};
const zero = x => Array.isArray(x) ? x.every(zero) : typeof x === "object" ? Object.entries(x).every(([k, v]) => k === "homes" || zero(v)) : x === 0;
jobs.forEach((j, g) => {
  const js = Lab.experiment(homes, j.c, j.seeds, j.months);
  near(js, labPy[g], `실험실 ${g}`);
  const still = Object.keys(j.c).every(k => !Lab.POLICIES.includes(k));    // 정책을 안 바꾼 실험
  for (const r of [js, labPy[g]]) {
    const d = [Object.values(r.series).map(s => s.diff), r.groups];
    assert.strictEqual(zero(d), still, `실험실 ${g}: 정책이 ${still ? "기준값인데 차이가 0이 아니다" : "바뀌었는데 차이가 모두 0이다"}`);
  }
});
console.log(`통과: 실험실 ${jobs.length}가지 × 시드 30개, 화면 요약이 파이썬과 같고, 정책이 기준값이면 차이가 정확히 0이에요`);

module.exports = homes;
