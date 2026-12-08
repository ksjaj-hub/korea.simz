# 대한민국 2만 2,500집

집 하나가 실제 약 1천 가구입니다. 기록(log)의 거래·위기 가구 수는 실제 만 가구·만 건 단위로 바꿔 적습니다. 매달 소문 → 회사 → 정부 → 학교 → 집 → 가계 → 금리 순서로 움직입니다.

## 실행
    pip install numpy scipy mesa
    python3 korea.py     # 사건 8개 비교 (소문 크기는 실제 만 가구 단위)
    python3 check.py     # 돈, 집, 보증금 검사
    python3 tune.py      # 규칙 숫자 자동으로 찾기 (몇 분)
    python3 backtest.py  # 실제 2004~2025년 집값으로 시험 (약 4분)
    python3 sensitivity.py  # 가정한 규칙 17개 민감도 분석, 모리스 방법 (코어 4개로 약 5분)
    python3 speed.py     # 속도 비교 (mesa는 여기서만 사용)

## 파일
| 파일 | 하는 일 |
|---|---|
| base.py | 나라 상태, 주사위, 정책(Policy), 행동 규칙(Rule) |
| rumor.py | 소문과 뉴스 |
| housing.py | 집값, 매매, 대출 한도(LTV, DSR), 월세 |
| rate.py | 기준금리와 대출금리 |
| government.py | 세금·보험료 걷기, 실업급여, 생계급여, 소비쿠폰 |
| tax.py | 2026년 소득세법과 4대 보험료로 집마다 세금·보험료 계산 (Policy.tax="flat"이면 예전 18.9%) |
| tax_check.py | 분위별 세금·보험료, 전국 합계, 지니를 공식 통계와 비교 |
| welfare.py | 2026년 복지 제도(연금, 기초연금, 아동수당, 부모급여, 장려금, 주거·생계급여)로 집마다 지원금 계산 (Policy.welfare="off"면 v5처럼) |
| welfare_check.py | 제도별 수급자·지출, 지니·5분위 배율·빈곤율을 공식 통계와 비교 |
| company.py | 대기업과 중소기업, 취업, 실직, 폐업 |
| school.py | 학생과 학원비 |
| korea.py | 모두 합쳐서 한 달씩 돌리기 |
| variables/ | 실제 변수들 (아래 설명) |
| backtest.py | 변수를 켜고 끄며 1년 뒤 집값 맞히기 |
| lab.py | 정책 실험실. 화면이 브라우저 안에서 이 파일의 world()를 그대로 돌린다. `python3 lab.py base`로 화면용 기준 세계(web/base_worlds.json)를 다시 만든다 (엔진을 바꾸면 꼭) |
| sensitivity.py | 가정한 행동 규칙을 흔들어 정책 효과가 얼마나 바뀌는지 (모리스 방법) |
| make_korea.py | 공식 통계에 맞춰 가상의 집 만들기 (homes.csv) |

## 직접 바꿔보기
    from korea import run, load, crowd, Policy
    homes = load()
    w = run(homes, months=24, policy=Policy(shock=1.0), word=("hope", 0.9, crowd(len(homes["income"]), 300, 1)))
    print(w.log[-1])

## 한계
- 사람의 행동 규칙(Rule)과 코드에 "가정"이라고 적은 값은 통계가 아닙니다.
- 백테스트를 통과하지 못했습니다. 현실 예측이나 투자 판단에 쓸 수 없습니다.

## 실제 변수 (variables 폴더)
파일 하나가 변수 하나입니다. 실제 숫자, 출처, 나라에 주는 영향이 함께 있습니다.

| 파일 | 변수 |
|---|---|
| rate.py | 한국은행 기준금리 |
| income.py | 가구당 명목 GDP 증가 |
| supply.py | 늘어난 집 - 늘어난 가구 |
| lending.py | LTV, DTI, DSR 규제 이력 |
| level.py | 집값이 소득에 비해 비싼 정도 |
| mood.py | 지난 분기 집값에서 생긴 기대 |
| people.py | 가구 수와 주택 수 (소득과 공급이 함께 씀) |
| answer.py | 실제 집값 (채점용) |

새 변수는 파일에 `start(w)`와 `step(w)`를 쓰고 `variables/__init__.py`의 ALL에 넣으면 백테스트가 자동으로 비교합니다.

    from korea import run, load
    from variables import ALL
    from base import Policy
    w = run(load(), 12, policy=Policy(auto_rate=False), year=2021, outside=[ALL["금리"], ALL["공급"]])

## 백테스트 결과
변수를 켰을 때 전국 집값 오차의 변화 (%p, 빼기면 도움)

| 변수 | 공부 2004~2015 | 시험 2016~2025 |
|---|---|---|
| 금리 | -0.16 | -0.76 |
| 소득 | -0.49 | -0.19 |
| 공급 | -0.27 | -0.47 |
| 분위기 | -0.71 | -0.51 |
| 대출규제 | +0.19 | -0.05 |
| 가격수준 | +2.32 | +0.27 |

v6(2만 2,500집, 2026년 세금·복지) 기준. 공부 구간으로 고른 조합(금리, 소득, 공급, 대출규제, 분위기, v3부터 같음)의 22년 평균 오차는 3.09(v5와 같음)이고 "안 변한다"는 3.45입니다(v4 3.11, v3 3.25, v2 3.00). 조합마다 코어 여러 개로 나눠 돌려 약 12분 걸립니다. 해가 22개뿐이라 이 차이는 우연일 수 있습니다.

- 2016~2025년 전국 집값은 두 번째로 쓴 시험지입니다.
- 서울과 전국의 차이는 10년 중 7년 방향을 맞혔지만, "늘 서울이 더 오른다"는 8년을 맞힙니다.
- 그해의 실제 금리, 소득, 공급, 규제를 미리 넣어 줬으므로 진짜 예측보다 쉬운 시험입니다.
- 대출 규제는 서울과 그 외 두 값으로 줄였고, 2006~2009년 가구와 주택 수는 앞뒤 값을 이은 어림입니다.
- 전세는 2004~2006년 자료를 구하지 못해 아직 변수로 만들지 않았습니다.

## 참고한 공개 코드
구조는 BeforeIT.jl(이탈리아 중앙은행, Apache-2.0), 표로 한꺼번에 계산하는 방식은 AMBER(BSD-3-Clause)를 참고했습니다. 코드를 복사하지는 않았습니다.
