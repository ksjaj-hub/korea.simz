// 브라우저 안의 파이썬(Pyodide)으로 sim 폴더의 엔진을 그대로 돌리는 일꾼. 화면(lab.js)이 여러 개를 띄워 시드를 나눠 맡긴다.
// 파이썬 엔진이 유일한 원본이라 화면용 엔진을 따로 맞출 필요가 없다.
const FILES = ["base.py", "law.py", "korea.py", "company.py", "government.py", "housing.py", "rate.py", "rumor.py", "school.py", "tax.py", "welfare.py", "labor.py", "money.py", "industry.py", "corp.py", "estate.py", "stocks.py", "oil.py", "commodity.py", "self_emp.py", "deal.py", "basket.py", "dividend.py", "margin.py", "foreign.py", "seasonal.py", "education.py", "carbon.py", "squeeze.py", "credit.py", "tax_flow.py", "tide.py", "bands.py", "lab.py", "homes.csv",
  "longrun.py", "people/by_age.csv", "people/mortality.csv", "people/fertility.csv", "people/migration.csv", "people/components.csv",
  "future.py", "e9_long.py", "visas.py", "residency.py", "people/regions.csv", "people/sido.csv"];
let ready;
onmessage = async e => {
  if (e.data.init) {
    ready = (async () => {
      importScripts(e.data.pyodide + "pyodide.js");
      const py = await loadPyodide({ indexURL: e.data.pyodide });
      await py.loadPackage("numpy");
      py.FS.mkdir("/sim");
      py.FS.mkdir("/sim/people");
      for (const f of FILES) py.FS.writeFile("/sim/" + f, new Uint8Array(await (await fetch(e.data.sim + f)).arrayBuffer()));
      py.runPython("import sys, json; sys.path.insert(0, '/sim'); import lab, base, longrun, future; H = base.load(); D = longrun.load(); R = future.regions_data()");
      return py;
    })();
    ready.then(() => postMessage({ ready: true }), err => postMessage({ error: String(err) }));
    return;
  }
  if (e.data.long) {                                   // 장기 모드(K6·v19): 인구·연금·건보·장기요양·나라빚·지역 50년, 기준과 정책 둘 다
    const py = await ready;                            // lab이 있으면 24개월 실험의 정책을 50년 계속한다 (future.py)
    py.globals.set("cj", JSON.stringify(e.data.c));
    py.globals.set("lj", JSON.stringify(e.data.lab || null));
    postMessage({ long: e.data.long, out: JSON.parse(py.runPython(`C = future.micro(H)
L_ = json.loads(lj)
if L_: L_["homes"] = H
json.dumps({'base': future.run({}, D, C, R=R), 'policy': future.run(json.loads(cj), D, C, lab=L_, R=R)})`)) });
    return;
  }
  const py = await ready, { job, at, c, seed, draw } = e.data;         // 세계 하나. draw가 있으면 규칙 숫자도 그 번호로 새로 뽑는다 (v59)
  py.globals.set("cj", JSON.stringify(c)); py.globals.set("seed", seed); py.globals.set("draw", draw || 0);
  postMessage({ job, at, world: JSON.parse(py.runPython("json.dumps(lab.world(H, seed, json.loads(cj), draw=draw or None))")) });
};
