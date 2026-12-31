// 화면 검사: 화면이 브라우저 안에서 돌린 결과가 파이썬 sim/lab.py와 같고, 정책이 기준값이면 차이가 정확히 0이며,
// 미리 계산해 둔 기준 세계(base_worlds.json)가 지금 엔진과 맞는지 본다.
// 필요: npm i playwright (크로뮴 포함). 인터넷이 막혀 있으면 PYODIDE_DIR=내려받은_pyodide_폴더 node test.js
const assert = require("assert"), fs = require("fs"), path = require("path"), { execFileSync } = require("child_process"), { chromium } = require("playwright"), serve = require("./serve.js");
const sim = path.join(__dirname, "../sim");
const near = (a, b, where) => {
  if (a === null || b === null || typeof a === "string") return assert.strictEqual(a, b, `${where}: 화면 ${a} / 파이썬 ${b}`);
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
print(json.dumps({f"{s}|{str(a).lower()}": [lab.world(H, seed, {**lab.BASE, "scenario": s, "auto": a}, draw=draw) for seed, draw in ((1, None), (7, None), (100, None), (1, 1), (30, 30))] for s in ("none", "worry") for a in (True, False)}))`], { cwd: sim, maxBuffer: 1e8 }));
const draws = JSON.parse(fs.readFileSync(path.join(__dirname, "base_draws.json"), "utf8"));   // 규칙 숫자까지 새로 뽑은 기준 세계 (v59)
for (const k in fresh) fresh[k].forEach((w, i) => near(w, i < 3 ? stored[k][[0, 6, 99][i]] : draws[k][[0, 29][i - 3]], `기준 세계 ${k} ${["시드 1", "시드 7", "시드 100", "뽑기 1", "뽑기 30"][i]} (python3 lab.py base로 다시 만든다)`));
console.log("통과: base_worlds.json과 base_draws.json이 지금 엔진과 같아요");

// 2. 화면 결과 = 파이썬 결과. PART=2/4처럼 주면 실험을 넷으로 나눈 것 중 둘째만 본다 (자동 검사가 넷을 한꺼번에 돌린다)
const [part, parts] = (process.env.PART || "1/1").split("/").map(Number), every = [{ c: {}, seeds: 30, months: 24 }, { c: { rate: 2.25, ltv: 0.7, coupon: 30, scenario: "worry" }, seeds: 30, months: 24 },
  { c: { rate: 4.25, auto: false }, seeds: 30, months: 24 }, { c: { ltv: 0.2, coupon: 10, auto: false, scenario: "worry" }, seeds: 30, months: 24 },
  { c: { tax_shift: 0.02, pension: 0.13 }, seeds: 30, months: 24 }, { c: { basic: 40, child: 20, aid: 25, aid_who: "low70", budget: "spend" }, seeds: 30, months: 24 },
  { c: { budget: "spend", scenario: "worry" }, seeds: 30, months: 24 }, { c: { min_wage: 1.2, pension: 0.13, auto: false }, seeds: 30, months: 24 },
  { c: { dsr: 0.5, rate: 2.75, scenario: "worry" }, seeds: 30, months: 24 },
  { c: { vat: 0.12, scenario: "export" }, seeds: 30, months: 24 }, { c: { budget: "spend", scenario: "won", auto: false }, seeds: 30, months: 24 },
  { c: { corp: 2, scenario: "chip" }, seeds: 30, months: 24 }, { c: { rate: 2.25, scenario: "export_up" }, seeds: 30, months: 24 }, { c: { vat: 0.08, budget: "spend", scenario: "chip_up", auto: false }, seeds: 30, months: 24 }, { c: { stx: -0.05, scenario: "boom" }, seeds: 30, months: 24 }, { c: { rate: 4.25, stx: 0.1, scenario: "crash", auto: false }, seeds: 30, months: 24 },
  { c: { fuel: -25, scenario: "oil_up" }, seeds: 30, months: 24 }, { c: { rate: 3.75, scenario: "grain_up" }, seeds: 30, months: 24 }, { c: { corp: -1, budget: "spend", scenario: "metal_up", auto: false }, seeds: 30, months: 24 }, { c: { shop_aid: 1, min_wage: 1.17 }, seeds: 30, months: 24 }, { c: { shop_aid: 2, budget: "spend", scenario: "worry", auto: false }, seeds: 30, months: 24 }, { c: { fuel: 10, budget: "spend", scenario: "oil_down", auto: false }, seeds: 30, months: 24 },
  { c: { supply: 0.3, jongbu: "2026" }, seeds: 30, months: 24 }, { c: { prop_x: 1.5, gap: "allow", rate: 4.25, auto: false }, seeds: 30, months: 24 },
  { c: { jongbu: "none", supply: -0.5, scenario: "worry" }, seeds: 30, months: 24 },
  { c: { cgt: "relief" }, seeds: 30, months: 24 }, { c: { cgt: "2026", budget: "spend" }, seeds: 30, months: 24 }, { c: { elec: 10, scenario: "grain_up" }, seeds: 30, months: 24 }, { c: { gas: 20, voucher: 2, budget: "spend" }, seeds: 30, months: 24 }, { c: { voucher: 0, scenario: "oil_up" }, seeds: 30, months: 24 }, { c: { mcap: 1.5, mfloor: 1.6, scenario: "crash" }, seeds: 30, months: 24 }, { c: { mcap: 0.5, budget: "spend" }, seeds: 30, months: 24 }, { c: { fresh: 0, rate: 4.25, auto: false }, seeds: 30, months: 24 }, { c: { fresh: 2, fresh_cut: 0.9, scenario: "worry" }, seeds: 30, months: 24 }, { c: { div: "old", budget: "spend" }, seeds: 30, months: 24 }, { c: { div: "all", scenario: "boom" }, seeds: 30, months: 24 }, { c: { elec: -10, vat: 0.12, budget: "spend", auto: false }, seeds: 30, months: 24 }, { c: { acq: 2, cgt: "relief", budget: "spend", scenario: "worry", auto: false }, seeds: 30, months: 24 },
  { c: { e9: 40 }, seeds: 30, months: 24 }, { c: { e8: 0, scenario: "grain_up" }, seeds: 30, months: 24 }, { c: { e8: 150, budget: "spend" }, seeds: 30, months: 24 }, { c: { e9: 0, e9_stay: 9.8, budget: "spend", scenario: "export" }, seeds: 30, months: 24 },
  { c: { edu_credit: 15 }, seeds: 30, months: 24 }, { c: { edu_voucher: 10, edu_who: "half", budget: "spend", scenario: "worry" }, seeds: 30, months: 24 }, { c: { edu_who: "all" }, seeds: 30, months: 24 },
  { c: { ctax: 50000, cback: "equal", elec: -10 }, seeds: 30, months: 24 }, { c: { ets: 2, auction: 20, budget: "spend", scenario: "oil_up" }, seeds: 30, months: 24 }, { c: { cback: "equal" }, seeds: 30, months: 24 },
  { c: { wolse: "off" }, seeds: 30, months: 24 }, { c: { wolse: "slow", gap: "allow", rate: 4.25, auto: false }, seeds: 30, months: 24 }];
// 답의 폭(v59): 규칙 숫자까지 새로 뽑은 폭도 같은지. 뽑은 숫자가 정책의 길마다 다르게 쓰이므로 갈래가 다른 것 여섯과 기준값 하나
for (const i of [0, 1, 7, 13, 24, 38, 42]) every[i].wide = true;
const jobs = every.filter((_, i) => i % parts === part - 1);
const labPy = JSON.parse(execFileSync("python3", ["lab.py"], { cwd: sim, input: JSON.stringify(jobs), maxBuffer: 1e8 }));
(async () => {
  const server = await serve(), b = await chromium.launch(), p = await b.newPage(), errs = [];
  p.on("pageerror", e => errs.push(e.message));
  await p.goto(server.url);
  const js = await p.evaluate(async jobs => { const out = []; for (const j of jobs) { const r = await Lab.experiment(j.c, j.seeds); if (j.wide) r.wide = await Lab.widen(j.c, r); out.push(r); } return out; }, jobs);
  jobs.forEach((j, g) => {
    near(js[g], labPy[g], `실험실 ${g}`);
    const still = Object.keys(j.c).every(k => !["rate", "ltv", "dsr", "coupon", "tax_shift", "pension", "basic", "child", "aid", "min_wage", "vat", "corp", "supply", "jongbu", "prop_x", "gap", "wolse", "stx", "fuel", "shop_aid", "cgt", "acq", "elec", "gas", "voucher", "mcap", "mfloor", "fresh", "fresh_cut", "div", "e9", "e9_stay", "e8", "edu_credit", "edu_voucher", "ctax", "ets", "auction"].includes(k));   // budget·cback만 바꾸면 차이가 없다
    for (const r of [js[g], labPy[g]]) {
      const d = [Object.values(r.series).map(s => s.diff), r.groups];
      assert.strictEqual(!!r.wide, !!j.wide, `실험실 ${g}: 답의 폭이 없다`);
      if (r.wide) assert.strictEqual(zero(r.wide), still, `실험실 ${g}: 정책이 ${still ? "기준값인데 답의 폭이 0이 아니다" : "바뀌었는데 답의 폭이 0이다"}`);
      assert.strictEqual(zero(d), still, `실험실 ${g}: 정책이 ${still ? "기준값인데 차이가 0이 아니다" : "바뀌었는데 차이가 모두 0이다"}`);
    }
  });
  if (part === 1) await longrun(p);
  assert.deepStrictEqual(errs, []);
  console.log(`통과: 실험실 ${jobs.length}가지${parts > 1 ? ` (${every.length}가지 중 ${part}/${parts}번째 몫)` : ""} × 시드 30개, 브라우저 안 파이썬의 결과가 파이썬과 같고, 정책이 기준값이면 차이가 정확히 0이에요. 답의 폭 ${jobs.filter(j => j.wide).length}가지도 같아요`);
  await b.close(); server.close();
})().catch(e => { console.error(e); process.exit(1); });

async function longrun(p) {
  // 3. 장기 모드(K6·v19): 화면의 인구·연금·건보·장기요양·나라빚·지역 경로 = 파이썬 future.run. 24개월 정책 계속(lab)도 같은지
  const fis = Array.from({ length: 24 }, (_, m) => -0.9 * (m + 1));       // 기초연금을 올린 것 같은 가짜 나라 살림 차이 (조원)
  const longs = [[{}, null], [{ tfr: 1.5, migrate: 2, nps_rate: 0.15, nps_age: 67, nps_return: 0.05, prod: 0.5, hi_cap: 0.09, hi_sub: 0.2, care_share: 0.2, debt_rate: 0.04, fill: "debt" }, null],
    [{}, { c: { basic: 45 }, fiscal: fis }], [{ fill: "debt" }, { c: { vat: 0.12, tax_shift: 0.01, pension: 0.11 }, fiscal: fis.map(x => -x) }],
    [{}, { c: { e9: 0 }, fiscal: fis.map(x => 0.02 * x) }], [{ tfr: 0.8 }, { c: { e9: 200, e9_stay: 9.8 }, fiscal: fis.map(x => -0.01 * x) }], [{ e74: 10 }, null], [{ e8: 150, stu: 20, stu_stay: 40 }, null], [{ e8: 0, stu: 0 }, { c: { e9: 40 }, fiscal: fis.map(x => 0.01 * x) }], [{ mar: 0 }, null], [{ mar: 30, f5: 40 }, null]];   // v39, v41   // v36: E-9 쿼터·체류 상한 50년 계속
  const longPy = JSON.parse(execFileSync("python3", ["-c", `
import json, sys, base, longrun, future
H = base.load(); C = future.micro(H)
cs = json.loads(sys.stdin.read())
out = []
for c, l in cs:
    if l: l["homes"] = H
    out.append({"base": future.run({}, cells=C), "policy": future.run({**longrun.DEFAULT, **future.DEFAULT, **c}, cells=C, lab=l)})
print(json.dumps(out))`], { cwd: sim, input: JSON.stringify(longs), maxBuffer: 1e8 }));
  const longJs = await p.evaluate(async cs => { const out = []; for (const [c, l] of cs) out.push(await Lab.longrun(c, l)); return out; }, longs);
  longs.forEach((c, i) => near(longJs[i], longPy[i], `장기 모드 ${i}`));
  assert.strictEqual(longJs[0].base.empty, 2069, "장기 모드 기준 경로의 기금 소진 해가 예산정책처(2069년)와 다르다");
  assert.strictEqual(longJs[0].base.ltc_empty, 2030, "장기요양 준비금 소진 해가 기재부(2030년)와 다르다");
  assert(Math.abs(longJs[0].base.debt_ratio[2] - 41.9) < 0.05, "2027년 국가채무 비율이 정부 전망(1,509.5조 ÷ 3,602조 = 41.9%)과 다르다");
  assert(longJs[2].policy.debt_ratio[47] > longJs[2].base.debt_ratio[47], "기초연금을 올려 살림이 나빠졌는데 50년 뒤 빚이 늘지 않는다");
  assert(!("e9" in longJs[0].policy) && !("e9" in longJs[2].policy), "E-9를 안 바꿨는데 장기 모드에 E-9 차이가 있다");
  assert(longJs[4].policy.e9[47] < -40 && longJs[4].policy.total[47] < longJs[4].base.total[47], "E-9 쿼터 0인데 2072년 외국인 노동자·인구가 줄지 않는다");
  assert(longJs[5].policy.e9[47] > 0 && longJs[5].policy.e9[10] > 0, "E-9 체류를 늘렸는데 늘지 않는다");
  assert(longJs[7].policy.stu_settle[20] > 0 && longJs[7].policy.total[47] > longJs[7].base.total[47] && longJs[8].policy.e8[10] < 0, "계절근로·유학생을 바꿨는데 인구가 안 바뀐다");
  assert(longJs[9].policy.mar[10] < 0 && longJs[9].policy.births[25] < longJs[9].base.births[25] && longJs[10].policy.f5[10] > 0 && longJs[10].policy.total[47] > longJs[10].base.total[47], "결혼이민·영주권을 바꿨는데 인구·출생이 안 바뀐다");   // v41
  assert(longJs[6].policy.e74[25] < 0 && longJs[6].policy.births[47] < longJs[6].base.births[47], "E-7-4 쿼터를 줄였는데 정착·출생이 줄지 않는다");
  console.log("통과: 장기 모드(인구·연금·건강보험·장기요양·국가채무·지역, 24개월 정책 계속)가 파이썬과 같아요");
}
