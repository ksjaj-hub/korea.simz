# 정책 실험실

화면: https://ksjaj-hub.github.io/korea.simz/ (GitHub Pages를 켠 뒤 열림)

| 이름 | 하는 일 |
|---|---|
| policy_lab_prompt.md | 프로젝트 지침 |
| docs/model_spec.md | 모형 구조, 수식, 매개변수와 근거 등급 |
| docs/validation_plan.md | 검증 방법, 실제 연구와의 비교표 |
| sim | 파이썬 엔진, 실제 변수, 백테스트 |
| web | 화면용 자바스크립트 엔진과 1단계 정책 실험실 화면 (web/index.html을 브라우저로 열기) |

검사: sim에서 `python3 check.py`, web에서 `node test.js` (선택: playwright가 있으면 `node mobile_test.js`로 360px 화면 검사)
현실 예측이나 투자 판단에 쓸 수 없습니다.
