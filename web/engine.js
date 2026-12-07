// 대한민국 2,250집 화면용 엔진. sim 폴더의 파이썬 엔진과 같은 규칙, 같은 주사위를 쓴다.
// 규칙을 바꿀 때는 파이썬을 먼저 고치고 여기를 맞춘 뒤 node test.js로 두 결과가 같은지 확인한다.
const Korea = (() => {
  const OLD = 3, SEOUL = 0, OWN = 0, RENT = 2, BIG = 5, FIRMS = 255, SPREAD = 5.51 - 3.25, TAX = 1 - 6152 / 7587;
  const FLOOR = [82.1, 134.4, 171.5, 207.8], SHARE = [0.95, 0.88, 0.80, 0.72, 0.62];
  const MPC = [0.25, 0.23, 0.21, 0.19, 0.17];   // 쿠폰 중 새 소비, 소득 1~5분위 (한국은행 이슈노트 제2026-13호. 2~4분위는 어림)
  const POLICY = { start_rate: 3.25, ltv: [0.40, 0.70], first: [0.70, 0.70], dsr: 0.40, stress: [3.0, 1.5], coupon: 0, auto_rate: true };
  const RULE = { talk: 0.7, spread: 0.8, forget: 0.9, news: 2, cut: 0.2, quit: 0.006, find: 0.2793, buy: [0.046, 0.0334], sell: 0.0065, price: 1, rate: 0.15 };
  const sum = a => { let s = 0; for (const x of a) s += x; return s; };
  const clip = (x, lo, hi) => Math.min(hi, Math.max(lo, x));
  const range = n => Array.from({ length: n }, (_, i) => i);

  // 64비트 곱셈의 아래 64비트. 자바스크립트 숫자는 53비트까지만 정확해서 32비트 두 조각으로 나눈다.
  let H = 0, L = 0;
  function mul(ah, al, bh, bl) {
    const a0 = al & 0xffff, a1 = al >>> 16, b0 = bl & 0xffff, b1 = bl >>> 16;
    const p = a0 * b0, q = a1 * b0 + (p >>> 16), r = a0 * b1 + (q % 65536);
    const top = a1 * b1 + Math.floor(q / 65536) + Math.floor(r / 65536);
    H = (top + Math.imul(ah, bl) + Math.imul(al, bh)) >>> 0;
    L = Math.imul(al, bl) >>> 0;
  }
  // (나라, 달, 행동)마다 주사위를 하나 만들고, 집 번호를 넣으면 0~1이 나온다
  function dice(seed, month, what) {
    let bh = 0, bl = 0;
    const add = () => { const l = bl + L; bh = (bh + H + (l > 0xffffffff ? 1 : 0)) >>> 0; bl = l >>> 0; };
    mul(0xBF58476D, 0x1CE4E5B9, 0, seed); add();
    mul(0x94D049BB, 0x133111EB, 0, month); add();
    mul(0xD6E8FEB8, 0x6659FD93, 0, what); add();
    return id => {
      mul(0x9E3779B9, 0x7F4A7C15, 0, id);
      const l = L + bl; let h = (H + bh + (l > 0xffffffff ? 1 : 0)) >>> 0, x = l >>> 0;
      for (const s of [30, 27]) {
        const nl = (x ^ ((x >>> s) | (h << (32 - s)))) >>> 0, nh = (h ^ (h >>> s)) >>> 0;
        mul(nh, nl, 0xBF58476D, 0x1CE4E5B9); h = H; x = L;
      }
      const nl = (x ^ ((x >>> 31) | (h << 1))) >>> 0, nh = (h ^ (h >>> 31)) >>> 0;
      return (nh * 2097152 + (nl >>> 11)) / 9007199254740992;
    };
  }
  const median = a => { const s = [...a].sort((x, y) => x - y), m = s.length >> 1; return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2; };
  function quantile(a, q) { const s = [...a].sort((x, y) => x - y), p = q * (s.length - 1), i = Math.floor(p); return s[i] + (s[Math.min(i + 1, s.length - 1)] - s[i]) * (p - i); }

  // 처음 나라. homes = { age, region, size, tenure, income, asset, fin, debt } 각각 2,250개짜리 배열
  function build(homes, seed) {
    const n = homes.income.length, w = { n, seed, month: 0, policy: { ...POLICY }, log: [], age: homes.age, region: homes.region, size: homes.size, income: homes.income,
      tenure: [...homes.tenure], debt: [...homes.debt] }, ids = range(n), zero = () => new Array(n).fill(0);
    // 집
    const real = homes.asset.map((a, i) => Math.max(a - homes.fin[i], 3000));
    w.value = zero();
    for (const k of [0, 1]) {
      const own = ids.filter(i => w.tenure[i] === OWN && w.region[i] === k), m = median(own.map(i => real[i] / w.income[i]));
      for (const i of own) w.value[i] = real[i] * [11.7, 5.8][k] / m;   // 2025년도 주거실태조사 PIR (서울, 광역시 등)
    }
    const part = [0, 0.7, 0.25];
    w.deposit = ids.map(i => homes.fin[i] * part[w.tenure[i]]); w.cash = ids.map(i => homes.fin[i] * (1 - part[w.tenure[i]]));
    w.price = [1, 1]; w.move = [0, 0]; w.rentLevel = [1, 1]; w.late = zero();
    w.rent = ids.map(i => w.tenure[i] === RENT ? w.income[i] / 12 * [0.234, 0.162][w.region[i]] : 0);
    const d125 = dice(7, 0, 125); w.first = ids.map(i => w.tenure[i] !== OWN && d125(i) < 0.33);   // 생애최초 구입자 (매수자 중 32.8%)
    w.rate = w.policy.start_rate; w.loanRate = w.rate + SPREAD; w.yearPrice = [[1, 1]];
    // 친구 6집
    const pool = range(8).map(() => []);
    for (const i of ids) pool[w.age[i] * 2 + w.region[i]].push(i);
    w.friends = ids.map(() => []);
    for (let k = 0; k < 6; k++) {
      const d = dice(7, 0, 100 + k);
      for (const i of ids) { const g = pool[w.age[i] * 2 + w.region[i]], j = k < 4 ? g[Math.floor(d(i) * g.length)] : Math.floor(d(i) * n); w.friends[i].push(j === i ? (i + 1) % n : j); }
    }
    const t = dice(7, 0, 110); w.trust = ids.map(i => 0.3 + 0.7 * t(i)); w.worry = zero(); w.hope = zero();
    // 회사
    const job = dice(7, 0, 120); w.works = ids.map(i => w.age[i] < OLD || job(i) < 0.4);
    const staff = ids.filter(i => w.works[i]), nb = Math.round(0.159 * staff.length), d121 = dice(7, 0, 121);
    const noise = staff.map(i => -Math.log(-Math.log(clip(d121(i), 1e-12, 1 - 1e-12))));
    let lo = 0, hi = 10, rank;
    for (let z = 0; z < 40; z++) {
      const mid = (lo + hi) / 2, s = staff.map((i, j) => mid * Math.log(w.income[i]) + noise[j]);
      rank = range(staff.length).sort((a, b) => s[b] - s[a]).map(j => staff[j]);
      const avg = a => sum(a.map(i => w.income[i])) / a.length;
      if (avg(rank.slice(0, nb)) / avg(rank.slice(nb)) < 1.7) lo = mid; else hi = mid;
    }
    w.firm = new Array(n).fill(-1); const d122 = dice(7, 0, 122), d123 = dice(7, 0, 123), d124 = dice(seed, 0, 124);
    rank.forEach((i, j) => { w.firm[i] = j < nb ? Math.floor(d122(i) * BIG) : BIG + Math.floor(d122(i) * (FIRMS - BIG)); });
    w.seats = new Array(FIRMS).fill(0); w.payroll = new Array(FIRMS).fill(0);
    for (const i of staff) { w.seats[w.firm[i]]++; w.payroll[w.firm[i]] += w.income[i] / 12; }
    w.firmCash = w.payroll.map((p, f) => p * (f < BIG ? 12 : 2 + 8 * d123(f))); w.closed = new Array(FIRMS).fill(0); w.off = zero();
    for (const i of ids) if (w.works[i] && d124(i) < 0.028) { w.off[i] = 1; w.firm[i] = -1; }
    w.jobless = ids.map(i => w.works[i] && w.firm[i] < 0);
    // 학교
    const can = ids.map(i => w.age[i] < OLD ? [0, 0, 1, 2][w.size[i]] : 0), d130 = ids.map(dice(7, 0, 130)), students = Math.round(502 * n / 2249.5);
    w.kids = zero(); let seen = 0;
    for (const i of [...ids].sort((a, b) => d130[a] - d130[b])) { seen += can[i]; if (seen <= students) w.kids[i] = can[i]; }
    const rich = w.income.map(x => clip((x / 12 - 300) / 500, 0, 1)), kidSum = sum(w.kids); let fee; lo = 0.05; hi = 5;
    for (let z = 0; z < 40; z++) { const mid = (lo + hi) / 2; fee = rich.map(x => 19.2 + 47 * x ** mid); if (sum(fee.map((x, i) => x * w.kids[i])) / kidSum > 45.8) lo = mid; else hi = mid; }
    w.feeUsual = fee.map((x, i) => x * w.kids[i]); w.fee = [...w.feeUsual];
    // 평소 씀씀이
    w.rank = zero(); [...ids].sort((a, b) => w.income[a] - w.income[b]).forEach((i, j) => { w.rank[i] = Math.floor(j * 5 / n); });
    w.payUsual = ids.map(i => pay(w, i));
    w.usual = ids.map(i => { const net = w.income[i] / 12 * (1 - TAX); return Math.max(0.3 * net, Math.min(SHARE[w.rank[i]] * net, net - w.payUsual[i]) - w.rent[i] - w.feeUsual[i]); });
    w.total = sum(w.usual) + sum(w.feeUsual); w.spent = zero();
    w.normal = w.demand = w.last = sum(ids.map(i => w.usual[i] * (w.firm[i] < 0 && w.works[i] ? 0.8 : 1) + w.feeUsual[i])) / w.total;
    return w;
  }
  const pay = (w, i) => w.debt[i] * (w.loanRate / 1200 + 1 / 360);

  function gossip(w, belief, what) {
    const r = RULE, talk = dice(w.seed, w.month, what), who = dice(w.seed, w.month, what + 1), heard = new Float64Array(w.n), speak = [];
    for (let i = 0; i < w.n; i++) if (Math.abs(belief[i]) >= 0.15 && talk(i) < r.talk) speak.push(i);
    speak.sort((a, b) => Math.abs(belief[a]) - Math.abs(belief[b]));          // 여러 명이 말하면 가장 확신하는 말을 듣는다
    for (const i of speak) heard[w.friends[i][Math.floor(who(i) * 6)]] = belief[i];
    return belief.map((b, i) => Math.abs(heard[i]) > Math.abs(b) ? b + (heard[i] - b) * r.spread * w.trust[i] : b);
  }
  const surprise = x => Math.sign(x) * Math.max(0, Math.abs(x) - 0.004);      // 작은 변화는 뉴스가 안 된다
  function rumor(w) {
    const r = RULE, bad = r.news * surprise(w.last - w.demand), up = w.move.map(m => r.news * surprise(m));
    w.worry = gossip(w, w.worry, 1).map(x => clip(x * r.forget + bad, -1, 1));
    w.hope = gossip(w, w.hope, 3).map((x, i) => clip(x * r.forget + up[w.region[i]], -1, 1));
  }
  function company(w) {
    const r = RULE, level = w.demand / w.normal, d = k => dice(w.seed, w.month, k), luck = d(20), leave = d(21), find = d(22), seat = d(23);
    const sales = range(FIRMS).map(f => f < BIG ? 0.5 + 0.5 * level : level), short = sales.map(s => Math.max(0, 1 - s));
    w.bust = 0;
    for (let f = 0; f < FIRMS; f++) {
      w.firmCash[f] = Math.min(w.firmCash[f] + w.payroll[f] * (1.06 * sales[f] * (1 + (luck(f) - 0.5) * (f < BIG ? 0.05 : 0.3)) - 1), w.payroll[f] * 12);
      if (w.firmCash[f] < 0 && w.closed[f] === 0 && w.seats[f] > 0) { w.closed[f] = 7; w.bust++; }
      if (w.closed[f] > 0) w.closed[f]--;
      if (w.firmCash[f] < 0 && w.closed[f] === 0 && w.seats[f] > 0) w.firmCash[f] = 4 * w.payroll[f];
    }
    const staff = new Array(FIRMS).fill(0); for (const f of w.firm) if (f >= 0) staff[f]++;
    const room = staff.map((s, f) => w.closed[f] === 0 && w.seats[f] > 0 ? Math.max(0.05, w.seats[f] - s) : 0);
    let c = 0; const all = sum(room), line = room.map(x => (c += x) / all), chance = r.find * clip(1 - 4 * (1 - level), 0.1, 1.5);
    w.earn = new Array(w.n);
    for (let i = 0; i < w.n; i++) {
      const at = w.firm[i];
      if (at >= 0) { if (w.closed[at] > 0 || leave(i) < r.quit + 0.25 * short[at]) { w.firm[i] = -1; w.off[i] = 1; } }
      else if (w.works[i]) {
        w.off[i]++;
        if (find(i) < chance) { const x = seat(i); let f = 0; while (f < FIRMS - 1 && line[f] <= x) f++; w.firm[i] = f; w.off[i] = 0; }
      }
      w.jobless[i] = w.works[i] && w.firm[i] < 0;
      w.earn[i] = w.income[i] / 12 * (w.jobless[i] ? 0 : 1 - (w.firm[i] >= 0 && at >= BIG ? 0.3 * short[at] : 0));
    }
  }
  function government(w) {
    const gift = w.policy.coupon && w.month % 3 === 0 && w.demand < w.normal - 0.02 ? w.policy.coupon : 0;
    w.coupon = w.size.map(s => gift * (s + 1));
    w.net = w.earn.map((e, i) => {
      let help = w.jobless[i] && w.off[i] <= 6 ? Math.min(w.income[i] / 12 * 0.6, 6.81 * 30) : 0;
      if (w.jobless[i] && w.cash[i] < 1000) help = Math.max(help, FLOOR[w.size[i]]);
      return e - e * TAX + help + w.coupon[i];
    });
  }
  function school(w) {
    const ratio = w.fee.map((f, i) => w.kids[i] > 0 ? f / w.feeUsual[i] : 1);
    w.fee = w.fee.map((f, i) => {
      let around = 0; for (const j of w.friends[i]) around += ratio[j];
      return 0.8 * f + 0.2 * w.feeUsual[i] * (1 - 0.4 * Math.max(w.worry[i], 0)) * (w.jobless[i] ? 0.5 : 1) * (0.8 + 0.2 * around / 6);
    });
  }
  function limit(w, i, worth, k) {                                            // LTV, 금액 상한, DSR 중 가장 작은 만큼만 빌려준다
    const p = w.policy, r = (w.loanRate + p.stress[k]) / 1200, byIncome = w.income[i] / 12 * p.dsr * (1 - (1 + r) ** -360) / r - w.debt[i];
    const cap = k !== SEOUL ? Infinity : worth <= 150000 ? 60000 : worth <= 250000 ? 40000 : 20000;
    return Math.max(0, Math.min(worth * (w.first[i] ? Math.max(p.ltv[k], p.first[k]) : p.ltv[k]), cap, byIncome));
  }
  function housing(w) {
    const r = RULE, look = dice(w.seed, w.month, 30), list = dice(w.seed, w.month, 31); w.trades = 0;
    for (const k of [0, 1]) {
      const own = [], buyer = [], seller = [], p = w.price[k];
      for (let i = 0; i < w.n; i++) {
        if (w.region[i] !== k) continue;
        if (w.tenure[i] === OWN) { own.push(i); if (w.late[i] >= 3 || list(i) < r.sell * Math.exp(-2.5 * w.hope[i]) * p ** 2) seller.push(i); }
        else if (!w.jobless[i] && look(i) < r.buy[k] * Math.exp(2.5 * w.hope[i] - 1.5 * Math.max(w.worry[i], 0) - r.rate * (w.loanRate - 5.51)) * p ** -3) buyer.push(i);
      }
      seller.sort((a, b) => w.value[b] - w.value[a]);                         // 비싼 집부터, 겨우 살 수 있는 사람과 짝짓는다
      const power = buyer.map(i => 0.9 * w.cash[i] + w.deposit[i]), free = buyer.map(() => true), typical = quantile(own.map(i => w.value[i]), 0.3) * p;
      const able = buyer.filter((i, j) => power[j] + limit(w, i, typical, k) >= typical).length;
      for (const s of seller) {
        const v = w.value[s] * p; let best = -1, least = Infinity;
        buyer.forEach((i, j) => { if (!free[j]) return; const can = power[j] + limit(w, i, v, k); if (can >= v && can < least) { least = can; best = j; } });
        if (best < 0) continue;
        free[best] = false; swap(w, buyer[best], s, v, Math.max(0, v - power[best]));
      }
      w.move[k] = clip(r.price * (able - seller.length) / own.length, -0.03, 0.03); w.price[k] *= 1 + w.move[k];
    }
    for (const k of [0, 1]) w.rentLevel[k] += 0.05 * (w.price[k] ** 0.5 * (w.loanRate / 5.51) ** 0.2 - w.rentLevel[k]);
  }
  function swap(w, b, s, v, loan) {                                           // b가 s의 집을 사고, s는 b가 살던 셋집으로 간다
    const repay = Math.min(w.debt[s], v), left = v - repay, dep = Math.min(w.deposit[b], left + w.cash[s]);
    w.cash[b] += w.deposit[b] + loan - v; w.debt[b] += loan; w.cash[s] += left - dep; w.debt[s] -= repay;
    w.value[b] = w.value[s]; w.value[s] = 0; w.first[b] = false; w.deposit[b] = 0; w.deposit[s] = dep;
    w.tenure[s] = w.tenure[b]; w.tenure[b] = OWN; w.rent[s] = w.rent[b]; w.rent[b] = 0; w.late[s] = 0; w.trades++;
  }
  function household(w) {
    let spent = 0;
    for (let i = 0; i < w.n; i++) {
      const k = w.region[i], p = pay(w, i), mood = 1 - (w.worry[i] > 0 ? RULE.cut : 0.1) * w.worry[i] + (w.tenure[i] === OWN ? 0.05 * (w.price[k] - 1) : 0);
      const want = Math.max(w.usual[i] * mood * (w.jobless[i] ? 0.8 : 1) - 0.5 * Math.max(0, p - w.payUsual[i]), 0.3 * w.usual[i]) + w.fee[i] + MPC[w.rank[i]] * w.coupon[i];
      const have = w.cash[i] + w.net[i] - p - w.rent[i] * w.rentLevel[k], unpaid = Math.max(0, -have), spend = Math.min(want, Math.max(have, 0));
      w.late[i] = unpaid > 0 ? w.late[i] + 1 : 0; w.cash[i] = Math.max(have, 0) - spend; w.debt[i] = Math.max(0, w.debt[i] - w.debt[i] / 360) + unpaid; spent += spend; w.spent[i] += spend;
    }
    w.last = w.demand; w.demand = spent / w.total; w.normal += 0.03 * (w.demand - w.normal);
  }
  function bank(w) {
    w.yearPrice = [...w.yearPrice, [...w.price]].slice(-13);
    if (w.policy.auto_rate && w.month % 3 === 0) {
      const up = [0, 1].map(k => w.price[k] / w.yearPrice[0][k] - 1), want = w.policy.start_rate + 0.5 * (w.demand - w.normal) * 100 + 0.1 * (up[0] + up[1]) / 2 * 100;
      if (Math.abs(want - w.rate) >= 0.25) w.rate = clip(w.rate + 0.25 * Math.sign(want - w.rate), 0.5, 6);
    }
    w.loanRate = w.rate + SPREAD;
  }
  function step(w) {
    w.month++; rumor(w); company(w); government(w); school(w); housing(w); household(w); bank(w);
    const count = f => { let c = 0; for (let i = 0; i < w.n; i++) if (f(i)) c++; return c; };
    w.log.push({ month: w.month, demand: w.demand * 100, jobless: count(i => w.jobless[i]) / count(i => w.works[i]) * 100, rate: w.rate, seoul: w.price[0] * 100, rest: w.price[1] * 100,
      trades: w.trades, bust: w.bust, crisis: count(i => w.late[i] >= 3) });
  }
  // 창문 색: 0 평소, 1 걱정, 2 실직, 3 석 달 넘게 돈을 못 냄, 4 기대
  const look = w => Uint8Array.from({ length: w.n }, (_, i) => w.late[i] >= 3 ? 3 : w.jobless[i] ? 2 : Math.max(w.worry[i], -w.hope[i]) >= 0.15 ? 1 : Math.max(-w.worry[i], w.hope[i]) >= 0.15 ? 4 : 0);
  return { dice, build, step, look, quantile };
})();
if (typeof module !== "undefined") module.exports = Korea;
