// 검사용 작은 웹 서버. 일꾼(Worker)과 fetch는 file://에서 안 돌아서 저장소 폴더를 http로 연다.
// PYODIDE_DIR 환경변수를 주면 /pyodide/에서 내려받아 둔 Pyodide를 쓴다(인터넷이 막힌 곳). 없으면 화면이 CDN을 쓴다.
const http = require("http"), fs = require("fs"), path = require("path");
const ROOT = path.join(__dirname, ".."), TYPES = { ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript", ".json": "application/json", ".wasm": "application/wasm", ".py": "text/plain", ".csv": "text/plain", ".zip": "application/zip", ".whl": "application/zip" };
module.exports = () => new Promise(ok => {
  const server = http.createServer((req, res) => {
    let p = decodeURIComponent(new URL(req.url, "http://x").pathname);
    const file = p.startsWith("/pyodide/") && process.env.PYODIDE_DIR ? path.join(process.env.PYODIDE_DIR, p.slice(9)) : path.join(ROOT, p);
    if (!file.startsWith(ROOT) && !(process.env.PYODIDE_DIR && file.startsWith(process.env.PYODIDE_DIR))) { res.writeHead(403); return res.end(); }
    fs.readFile(file, (err, data) => {
      if (err) { res.writeHead(404); return res.end(); }
      res.writeHead(200, { "Content-Type": TYPES[path.extname(file)] || "application/octet-stream" }); res.end(data);
    });
  }).listen(0, () => {
    const base = `http://localhost:${server.address().port}/web/index.html` + (process.env.PYODIDE_DIR ? "?pyodide=" + encodeURIComponent(`http://localhost:${server.address().port}/pyodide/`) : "");
    ok({ url: base, close: () => server.close() });
  });
});

// 직접 실행하면 화면을 연다: node web/serve.js → 나오는 주소를 브라우저에 붙여넣기
if (require.main === module) module.exports().then(s => console.log("화면 주소:", s.url, "(끝내려면 Ctrl+C)"));
