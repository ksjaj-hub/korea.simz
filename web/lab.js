// 정책 실험실 계산. 정책을 바꾼 나라와 바꾸지 않은 나라(기준 세계)를 같은 시드로 짝지어 비교한다.
// 정책 세계는 브라우저 안의 파이썬(pyworker.js)이 sim/lab.py의 world()로 계산하고, 기준 세계는 미리 계산한 base_worlds.json을 쓴다.
// 요약(summarize)은 sim/lab.py의 summarize와 같은 순서로 같은 값을 낸다. 답의 폭(widen, v59)도 sim/lab.py의 widen과 같다.
const Lab = (() => {
  // 기준값 = 2027년 제도 (sim/lab.py BASE와 같다, v56). 최저임금·기초연금·아동수당은 2027년 원화이고 파이썬이 물가로 나눠 쓴다
  const BASE = { law: "2027", rate: 3.25, ltv: 0.40, dsr: 0.40, coupon: 0, tax_shift: 0, pension: 0.10, basic: 35.91, child: 10, aid: 0, aid_who: "all", min_wage: 1.07, vat: 0.10, corp: 0, supply: 0, jongbu: "2027", prop_x: 1, gap: "ban", wolse: "2026", stx: 0, fuel: 0, shop_aid: 0, cgt: "2027", acq: 1, elec: 0, gas: 0, voucher: 1, mcap: 1, mfloor: 1.4, fresh: 1, fresh_cut: 0.73, div: "2026", e9: 75, e9_stay: 4.83, e8: 117.1, edu_credit: 0, edu_voucher: 0, edu_who: "low50", ctax: 0, ets: 1, auction: 0, cback: "none", budget: "save", auto: true, scenario: "none" };
  const POLICIES = ["law", "rate", "ltv", "dsr", "coupon", "tax_shift", "pension", "basic", "child", "aid", "aid_who", "min_wage", "vat", "corp", "supply", "jongbu", "prop_x", "gap", "wolse", "stx", "fuel", "shop_aid", "cgt", "acq", "elec", "gas", "voucher", "mcap", "mfloor", "fresh", "fresh_cut", "div", "e9", "e9_stay", "e8", "edu_credit", "edu_voucher", "edu_who", "ctax", "ets", "auction", "cback", "budget"], SERIES = ["seoul", "rest", "jobless", "demand", "cpi", "fiscal", "jeonse", "jeonse_share", "own", "kospi", "shop", "shut", "co2"];
  const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.27.2/full/";

  // numpy.quantile(기본 linear)과 같은 값
  function quantile(a, p) { const s = [...a].sort((x, y) => x - y), h = (s.length - 1) * p, lo = Math.floor(h); return lo + 1 < s.length ? s[lo] + (h - lo) * (s[lo + 1] - s[lo]) : s[lo]; }
  const band = a => [0.1, 0.5, 0.9].map(p => quantile(a, p));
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
    for (const [name, from, n] of [["quintile", 0, 5], ["tenure", 5, 3]]) {
      out.groups[name] = Array.from({ length: n }, (_, j) => {
        const g = from + j;
        return { spend: band(pol.map((p, s) => (p.spent[g] - base[s].spent[g]) / base[s].spent[g] * 100)),
                 worth: band(pol.map((p, s) => (p.worth[g] - base[s].worth[g]) / base[s].homes[g])), homes: base[0].homes[g] };
      });
    }
    out.foreign = [0, 1].map(i => band(pol.map(r => (r.foreign || [0, 0])[i])));   // 외국인 노동자 차이(만 명), 생산 차이(GDP %)
    out.seasonal = [0, 1, 2, 3].map(i => band(pol.map(r => (r.seasonal || [0, 0, 0, 0])[i])));   // 계절근로(v40): 일손(만 명), 농산물 값(%), 생산(GDP %), 물가(%p)
    return out;
  }
  // 답의 폭(v59): base와 pol은 시드와 규칙 숫자를 같이 새로 뽑은 세계. 가운데는 지금 숫자의 답 그대로, 아래와 위는 두 80% 범위를 모두 덮는다
  function cover(out, base, pol) {
    const far = summarize(base, pol), both = (a, b) => [Math.min(a[0], b[0]), a[1], Math.max(a[2], b[2])];
    return {
      series: Object.fromEntries(SERIES.map(k => [k, out.series[k].diff.map((a, m) => both(a, far.series[k].diff[m]))])),
      groups: Object.fromEntries(Object.entries(out.groups).map(([g, rows]) => [g, rows.map((a, i) => ({ spend: both(a.spend, far.groups[g][i].spend), worth: both(a.worth, far.groups[g][i].worth) }))])),
      foreign: out.foreign.map((a, i) => both(a, far.foreign[i])), seasonal: out.seasonal.map((a, i) => both(a, far.seasonal[i])),
    };
  }
  const baseOf = c => ({ ...c, ...Object.fromEntries(POLICIES.map(k => [k, BASE[k]])) });
  // 나라 살림 처리(budget)와 지원금·교육 바우처 대상(aid_who, edu_who)은 다른 정책이 바뀌어야 의미가 있다. 그것만 다르면 기준 세계와 같다
  const isBase = c => POLICIES.every(k => c[k] === BASE[k] || k === "budget" || (k === "aid_who" && !c.aid) || (k === "edu_who" && !c.edu_voucher) || (k === "cback" && !c.ctax && c.ets === 1 && !c.auction));

  // 일꾼 여러 개를 띄워 둔다. 처음 한 번 파이썬과 numpy를 내려받는다(약 10MB).
  let pool, bases, draws, drawsUrl = "base_draws.json", stop = () => {};
  const load = (url, what) => fetch(url).then(r => { if (!r.ok) throw new Error(`${what} 파일을 못 받았어요 (${r.status})`); return r.json(); });
  function start(opts = {}) {
    if (pool) return pool;
    // 일꾼 하나가 메모리를 100MB 넘게 쓴다. 휴대폰이나 메모리가 적은 기기에서는 줄여서 탭이 죽지 않게 한다
    const mem = navigator.deviceMemory || 8, phone = matchMedia("(pointer: coarse)").matches;
    const n = Math.max(1, Math.min(opts.workers || navigator.hardwareConcurrency || 2, 8, phone ? 4 : 8, Math.floor(mem / 1))), url = opts.pyodide || PYODIDE, sim = opts.sim || new URL("../sim/", location.href).href;
    bases = load(opts.bases || "base_worlds.json", "기준 세계"); drawsUrl = opts.draws || drawsUrl;
    pool = Promise.all(Array.from({ length: n }, () => new Promise((ok, bad) => {
      const w = new Worker(opts.worker || "pyworker.js");
      w.onmessage = e => e.data.ready ? ok(w) : bad(new Error(e.data.error));
      w.onerror = e => { e.preventDefault?.(); bad(new Error(e.message || "파이썬 일꾼을 못 띄웠어요")); };
      w.postMessage({ init: true, pyodide: url, sim });
    })));
    return pool;
  }
  // 세계들을 일꾼에게 하나씩 나눠 맡긴다. todo는 { seed, draw } 목록. 새 계산이 시작되면 옛 계산은 남은 세계를 안 돌리고 null로 끝난다
  let jobNo = 0;
  function deal(workers, c, todo, onDone) {
    const job = ++jobNo, out = new Array(todo.length); let next = 0, done = 0;
    return new Promise(ok => {
      stop = () => ok(null);
      const give = w => { if (job === jobNo && next < todo.length) { w.postMessage({ job, at: next, c, ...todo[next] }); next++; } };
      for (const w of workers) {
        w.onmessage = e => { if (e.data.job !== job) return; out[e.data.at] = e.data.world; onDone(++done); if (done === todo.length) ok(out); else give(w); };
        give(w);
      }
    });
  }
  const cancel = () => { jobNo++; stop(); };
  // c: 정책, seeds: 시드 수. onSeed(끝난 수)로 진행을 알린다
  async function experiment(c, seeds = 30, onSeed = () => {}) {
    c = { ...BASE, ...c }; cancel();
    const ready = start(); ready.catch(() => {});                       // 기준값만 볼 때는 일꾼 실패를 여기서 알리지 않는다
    const all = await bases, base = all[`${c.scenario}|${c.auto}`].slice(0, seeds);
    if (base.length < seeds) throw new Error(`기준 세계가 시드 ${base.length}개뿐이다`);
    if (isBase(c)) { onSeed(seeds); return summarize(base, base); }     // 정책이 기준값이면 같은 세계라 차이가 정확히 0 (파이썬을 기다릴 필요도 없다)
    const pol = await deal(await ready, c, base.map((_, i) => ({ seed: i + 1 })), onSeed);
    return pol && summarize(base, pol);
  }
  // 답의 폭(v59): r은 experiment의 결과. 규칙 숫자를 30번 새로 뽑아(뽑기 k는 시드 k와 짝) 범위를 넓힌다. 그 사이 새 실험이 시작되면 null
  async function widen(c, r, onDraw = () => {}) {
    c = { ...BASE, ...c };
    if (isBase(c)) return cover(r, ...Array(2).fill((await bases)[`${c.scenario}|${c.auto}`].slice(0, 1)));   // 같은 세계라 폭도 정확히 0
    const mine = jobNo;
    draws = draws || load(drawsUrl, "답의 폭"); draws.catch(() => { draws = null; });
    const base = (await draws)[`${c.scenario}|${c.auto}`];
    if (mine !== jobNo) return null;
    const pol = await deal(await start(), c, base.map((_, i) => ({ seed: i + 1, draw: i + 1 })), onDraw);
    return pol && cover(r, base, pol);
  }
  // 앞날 집값의 폭(v65): 규칙 숫자와 집값 물결(sim/tide.py)까지 새로 뽑은 기준 세계 30개의 마지막 달 집값 [아래, 중앙값, 위] (시작 = 100). widen 다음에 부른다
  async function future(c) {
    c = { ...BASE, ...c };
    const worlds = (await draws)[`${c.scenario}|${c.auto}`];
    return Object.fromEntries(["seoul", "rest"].map(k => [k, band(worlds.map(w => w.series[k].at(-1)))]));
  }
  // 장기 모드(K6·v19): 인구·국민연금·건강보험·장기요양·국가채무·지역 2025~2072. 한 번에 1초도 안 걸려 일꾼 하나에 맡긴다.
  // lab = { c: 24개월 실험의 정책, fiscal: 달마다 나라 살림 차이 중앙값 }을 주면 그 정책을 50년 계속한다
  const LONG = { tfr: null, migrate: 1, e74: 33, e8: 117.1, stu: 11.7, stu_stay: 20, mar: 19.3, f5: 17.8, life: 1, nps_rate: 0.13, nps_age: 65, nps_return: 0.046, prod: 0, hi_cap: 0.08, hi_sub: 12.49 / 87.28, care_share: 0.139, debt_rate: 0.03, fill: "none" };
  let longNo = 0;
  async function longrun(c, lab) {
    const w = (await start())[0], id = ++longNo;
    return new Promise(ok => {
      const on = e => { if (e.data.long !== id) return; w.removeEventListener("message", on); ok(e.data.out); };
      w.addEventListener("message", on);
      w.postMessage({ long: id, c: { ...LONG, ...c }, lab: lab || null });
    });
  }
  return { BASE, POLICIES, SERIES, LONG, summarize, experiment, widen, future, longrun, baseOf, start, quantile };
})();
if (typeof module !== "undefined") module.exports = Lab;
