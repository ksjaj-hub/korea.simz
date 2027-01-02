"""저장소 확인 (v59, 몇 초): 문서가 코드보다 뒤처지지 않았는지, 봉인한 예측이 그대로인지, 확인 프로그램마다 판정이 있는지.
실행: python3 repo_check.py
"""
import hashlib, re
from pathlib import Path
import verdict

SIM = Path(__file__).resolve().parent
ROOT = SIM.parent
SEALED = {"forecast.json": "c0a0c594a44e3fa42d426564f79d594a95e10cf94c64487e07a8b40227377949",          # 2027년 결과가 나올 때까지 한 글자도 안 바꾼다
          "forecast_v33.json": "25930ac5552dada3eb0d30e937958e6952aac7fd308c24245a4c26c81fd347c3",
          "house_2027.json": "0be96aed6ac0163f32f88a89c971fe255975ef70a81dd35b3dc78a78d2cf850b"}
read = lambda *p: ROOT.joinpath(*p).read_text(encoding="utf-8")

if __name__ == "__main__":
    for name, digest in SEALED.items():
        verdict.true(f"봉인한 예측 {name}이 그대로", hashlib.sha256((SIM / "sealed" / name).read_bytes()).hexdigest() == digest, "docs/sealed_2027*.md의 sha256")
    guide = read("sim", "README.md")
    lost = [p.name for p in sorted(SIM.glob("*.py")) if not re.search(rf"(?<![\w]){re.escape(p.name)}", guide)]
    verdict.true("sim/의 모든 파일이 sim/README.md에 있음" + (f" (없는 것: {', '.join(lost)})" if lost else ""), not lost, "파일마다 하는 일 한 줄")
    mute = [p.name for p in sorted([*SIM.glob("*_check.py"), *SIM.glob("*backtest.py")]) if "done()" not in p.read_text(encoding="utf-8")]
    verdict.true("확인 프로그램마다 합격 판정이 있음" + (f" (없는 것: {', '.join(mute)})" if mute else ""), not mute, "숫자만 보여 주면 틀려도 모른다")
    log = read("docs", "model_spec.md").split("## 8. 변경 기록")[1]
    newest = max(int(v) for v in re.findall(r"^- v(\d+)", log, re.M))
    state = re.search(r"## 4\. 현재 상태.*?(?=\n## 5)", read("policy_lab_prompt.md"), re.S).group(0)
    said = max((int(v) for v in re.findall(r"v(\d+)", state)), default=0)
    verdict.within(f"지침 4절이 말하는 판 (변경 기록은 v{newest})", said, newest, newest, "docs/model_spec.md 8절. 판을 올리면 지침 4절도 같이 고친다")
    verdict.done()
