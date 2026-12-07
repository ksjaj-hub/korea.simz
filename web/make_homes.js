// sim/homes.csv를 화면이 바로 읽는 homes.js로 바꾼다. homes.csv를 새로 만들면 다시 실행한다: node make_homes.js
const fs = require("fs"), path = require("path");
const [head, ...rows] = fs.readFileSync(path.join(__dirname, "../sim/homes.csv"), "utf8").trim().split("\n").map(l => l.split(","));
const homes = Object.fromEntries(head.map((k, c) => [k.trim(), rows.map(r => +r[c])]));
fs.writeFileSync(path.join(__dirname, "homes.js"), "// node make_homes.js가 sim/homes.csv에서 만든 파일. 직접 고치지 않는다.\nconst HOMES = " + JSON.stringify(homes) + ";\n");
console.log(`homes.js: ${rows.length}집`);
