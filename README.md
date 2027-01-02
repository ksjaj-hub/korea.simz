# 정책 실험실

화면: https://ksjaj-hub.github.io/korea.simz/ (GitHub Pages를 켠 뒤 열림)

| 이름 | 하는 일 |
|---|---|
| policy_lab_prompt.md | 프로젝트 지침 |
| docs/model_spec.md | 모형 구조, 수식, 매개변수와 근거 등급 |
| docs/validation_plan.md | 검증 방법, 실제 연구와의 비교표 |
| sim | 파이썬 엔진, 실제 변수, 백테스트 |
| web | 정책 실험실 화면. sim의 파이썬 엔진을 브라우저 안에서 돌린다(Pyodide, 처음 한 번 약 10MB 내려받음). 파일을 더블클릭하면 안 돌고, 내 컴퓨터에서는 `node web/serve.js`로 연 주소로 본다 |
| docs/roadmap.md | 한국 전체로 넓히는 단계별 계획 |

자동 검사: 고친 것이 PR이나 main에 올라오면 GitHub가 장부·확인 프로그램·화면 시험을 저절로 돌린다(.github/workflows/check.yml, 10분쯤). 손으로 돌릴 때는 sim에서 `python3 repo_check.py`, `python3 check_all.py`(합격 판정), 과거 자료 시험은 `python3 check_all.py slow`.
검사: sim에서 `python3 check.py`, web에서 `node test.js`와 `node mobile_test.js` (둘 다 playwright 필요. 인터넷이 막혀 있으면 `PYODIDE_DIR=내려받은_pyodide_폴더`)
현실 예측이나 투자 판단에 쓸 수 없습니다.
