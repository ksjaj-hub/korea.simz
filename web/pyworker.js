// 브라우저 안의 파이썬(Pyodide)으로 sim 폴더의 엔진을 그대로 돌리는 일꾼. 화면(lab.js)이 여러 개를 띄워 시드를 나눠 맡긴다.
// 파이썬 엔진이 유일한 원본이라 화면용 엔진을 따로 맞출 필요가 없다.
const FILES = ["base.py", "korea.py", "company.py", "government.py", "housing.py", "rate.py", "rumor.py", "school.py", "tax.py", "welfare.py", "labor.py", "money.py", "industry.py", "corp.py", "estate.py", "stocks.py", "oil.py", "commodity.py", "lab.py", "homes.csv",
  "longrun.py", "people/by_age.csv", "people/mortality.csv", "people/fertility.csv", "people/migration.csv", "people/components.csv"];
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
      py.runPython("import sys, json; sys.path.insert(0, '/sim'); import lab, base, longrun; H = base.load(); D = longrun.load()");
      return py;
    })();
    ready.then(() => postMessage({ ready: true }), err => postMessage({ error: String(err) }));
    return;
  }
  if (e.data.long) {                                   // 장기 모드(K6): 인구와 국민연금 50년, 기준과 정책 둘 다
    const py = await ready;
    py.globals.set("cj", JSON.stringify(e.data.c));
    postMessage({ long: e.data.long, out: JSON.parse(py.runPython("json.dumps({'base': longrun.run({}, D), 'policy': longrun.run(json.loads(cj), D)})")) });
    return;
  }
  const py = await ready, { job, c, seeds } = e.data;
  py.globals.set("cj", JSON.stringify(c));
  for (const s of seeds) {
    py.globals.set("seed", s);
    postMessage({ job, seed: s, world: JSON.parse(py.runPython("json.dumps(lab.world(H, seed, json.loads(cj)))")) });
  }
};
