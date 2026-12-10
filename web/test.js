// 화면 검사: 화면이 브라우저 안에서 돌린 결과가 파이썬 sim/lab.py와 같고, 정책이 기준값이면 차이가 정확히 0이며,
// 미리 계산해 둔 기준 세계(base_worlds.json)가 지금 엔진과 맞는지 본다.
// 필요: npm i playwright (크로뮴 포함). 인터넷이 막혀 있으면 PYODIDE_DIR=내려받은_pyodide_폴더 node test.js
const assert = require("assert"), fs = require("fs"), path = require("path"), { execFileSync } = require("child_process"), { chromium } = require("playwright"), serve = require("./serve.js");
const sim = path.join(__dirname, "../sim");
const near = (a, b, where) => {
  if (a === null || b === null) return assert.strictEqual(a, b, `${where}: 화면 ${a} / 파이썬 ${b}`);
  if (Array.isArray(a)) return a.forEach((x, i) => near(x, b[i], `${where}[${i}]`));
  if (typeof a === "object") return Object.keys(a).forEach(k => near(a[k], b[k], `${where}.${k}`));
  assert(Math.abs(a - b) <= 1e-6 * Math.max(1, Math.abs(b)), `${where}: 화면 ${a} / 파이썬 ${b}`);
};
const zero = x => Array.isArray(x) ? x.every(zero) : typeof x === "object" ? Object.entries(x).every(([k, v]) => k === "homes" || zero(v)) : x === 0;

// 1. 기준 세계 파일이 지금 엔진과 같은가 (엔진을 고치고 python3 lab.py base를 잊으면 여기서 걸린다)
const stored = JSON.parse(fs.readFileSync(path.join(__dirname, "base_worlds.json"), "utf8"));
const fresh = JSON.parse(execFileSync("python3", ["-c", `
import json, lab, base
H = base.load()
print(json.dumps({f"{s}|{str(a).lower()}": [lab.world(H, seed, {**lab.BASE, "scenario": s, "auto": a}) for seed in (1, 7, 100)] for s in ("none", "worry") for a in (True, False)}))`], { cwd: sim, maxBuffer: 1e8 }));
for (const k in fresh) fresh[k].forEach((w, i) => near(w, stored[k][[0, 6, 99][i]], `기준 세계 ${k} 시드 ${[1, 7, 100][i]} (python3 lab.py base로 다시 만든다)`));
console.log("통과: base_worlds.json이 지금 엔진과 같아요");

// 2. 화면 결과 = 파이썬 결과
const jobs = [{ c: {}, seeds: 30, months: 24 }, { c: { rate: 2.25, ltv: 0.7, coupon: 30, scenario: "worry" }, seeds: 30, months: 24 },
  { c: { rate: 4.25, auto: false }, seeds: 30, months: 24 }, { c: { ltv: 0.2, coupon: 10, auto: false, scenario: "worry" }, seeds: 30, months: 24 },
  { c: { tax_shift: 0.02, pension: 0.13 }, seeds: 30, months: 24 }, { c: { basic: 40, child: 20, aid: 25, aid_who: "low70", budget: "spend" }, seeds: 30, months: 24 },
  { c: { budget: "spend", scenario: "worry" }, seeds: 30, months: 24 }, { c: { min_wage: 1.2, pension: 0.13, auto: false }, seeds: 30, months: 24 },
  { c: { dsr: 0.5, rate: 2.75, scenario: "worry" }, seeds: 30, months: 24 },
  { c: { vat: 0.12, scenario: "export" }, seeds: 30, months: 24 }, { c: { budget: "spend", scenario: "won", auto: false }, seeds: 30, months: 24 },
  { c: { corp: 2, scenario: "chip" }, seeds: 30, months: 24 }, { c: { stx: -0.05, scenario: "boom" }, seeds: 30, months: 24 }, { c: { rate: 4.25, stx: 0.1, scenario: "crash", auto: false }, seeds: 30, months: 24 },
  { c: { fuel: -25, scenario: "oil_up" }, seeds: 30, months: 24 }, { c: { shop_aid: 1, min_wage: 1.07 }, seeds: 30, months: 24 }, { c: { shop_aid: 2, budget: "spend", scenario: "worry", auto: false }, seeds: 30, months: 24 }, { c: { fuel: 10, budget: "spend", scenario: "oil_down", auto: false }, seeds: 30, months: 24 },
  { c: { supply: 0.3, jongbu: "2027" }, seeds: 30, months: 24 }, { c: { prop_x: 1.5, gap: "allow", rate: 4.25, auto: false }, seeds: 30, months: 24 },
  { c: { jongbu: "none", supply: -0.5, scenario: "worry" }, seeds: 30, months: 24 }];
const labPy = JSON.parse(execFileSync("python3", ["lab.py"], { cwd: sim, input: JSON.stringify(jobs), maxBuffer: 1e8 }));
(async () => {
  const server = await serve(), b = await chromium.launch(), p = await b.newPage(), errs = [];
  p.on("pageerror", e => errs.push(e.message));
  await p.goto(server.url);
  const js = await p.evaluate(async jobs => { const out = []; for (const j of jobs) out.push(await Lab.experiment(j.c, j.seeds)); return out; }, jobs);
  jobs.forEach((j, g) => {
    near(js[g], labPy[g], `실험실 ${g}`);
    const still = Object.keys(j.c).every(k => !["rate", "ltv", "dsr", "coupon", "tax_shift", "pension", "basic", "child", "aid", "min_wage", "vat", "corp", "supply", "jongbu", "prop_x", "gap", "stx", "fuel", "shop_aid"].includes(k));   // budget만 바꾸면 차이가 없다
    for (const r of [js[g], labPy[g]]) {
      const d = [Object.values(r.series).map(s => s.diff), r.groups];
      assert.strictEqual(zero(d), still, `실험실 ${g}: 정책이 ${still ? "기준값인데 차이가 0이 아니다" : "바뀌었는데 차이가 모두 0이다"}`);
    }
  });
  // 3. 장기 모드(K6): 화면의 인구·연금 경로 = 파이썬 longrun.run
  const longs = [{}, { tfr: 1.5, migrate: 2, nps_rate: 0.15, nps_age: 67, nps_return: 0.05 }];
  const longPy = JSON.parse(execFileSync("python3", ["-c", `
import json, sys, longrun
cs = json.loads(sys.stdin.read())
print(json.dumps([{"base": longrun.run({}), "policy": longrun.run({**longrun.DEFAULT, **c})} for c in cs]))`], { cwd: sim, input: JSON.stringify(longs), maxBuffer: 1e8 }));
  const longJs = await p.evaluate(async cs => { const out = []; for (const c of cs) out.push(await Lab.longrun(c)); return out; }, longs);
  longs.forEach((c, i) => near(longJs[i], longPy[i], `장기 모드 ${i}`));
  assert.strictEqual(longJs[0].base.empty, 2069, "장기 모드 기준 경로의 기금 소진 해가 예산정책처(2069년)와 다르다");
  console.log("통과: 장기 모드(인구·국민연금 2072년까지)가 파이썬과 같아요");
  assert.deepStrictEqual(errs, []);
  console.log(`통과: 실험실 ${jobs.length}가지 × 시드 30개, 브라우저 안 파이썬의 결과가 파이썬과 같고, 정책이 기준값이면 차이가 정확히 0이에요`);
  await b.close(); server.close();
})().catch(e => { console.error(e); process.exit(1); });
