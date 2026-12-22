# 공공 API에서 받은 자료

`tools/fetch_data.py`(PC에서 실행)가 받은 값입니다. 키는 들어 있지 않습니다. 언제, 어디서, 몇 행 받았는지는 `_manifest.json`에 있습니다.

| 파일 | 내용 | 확인 (2026-12-14 받은 판) |
|---|---|---|
| ecos_kb_sale.csv | KB 주택매매가격지수 901Y062, 1986-01~2026-11, 항목 6개(전국·서울·아파트 등) | 전국 총지수가 `sim/sealed/kb_house.csv`와 모든 달 같음. 서울 총지수(P63AD)의 석 달 평균이 `sim/variables/answer.py` SEOUL과 같음(v47) |
| ecos_kb_jeonse.csv | KB 주택전세가격지수 901Y063 | |
| ecos_unsold.csv | 미분양 주택 901Y074 | |
| ecos_base_rate.csv | 기준금리 722Y001 월말, 1999-05~2026-11 | `sim/variables/rate.py` 표와 2003-05 이후 모든 달 같음 |
| ecos_consume.csv | 국민계정 200Y102 분기 항목 53개 | 민간소비(10122)가 `sim/sealed/consume.csv`와 같음 |
| ecos_m2.csv, ecos_cpi.csv | M2 평잔, 소비자물가지수 | |
| ecos_macro.csv | 소비자심리지수 511Y002(월, 2008-07~2026-11), 실업률·고용률 계절조정 901Y027(분기, 2002~2026년 3분기), 식료품·에너지 제외 물가 901Y010(분기, 2000~2026년 3분기). `sim/macro_backtest.py`가 쓴다 | 이 파일만 `fetch_data.py`가 아니라 2026-12-22에 ECOS 공개 sample 주소로 10행씩 받았다. 60칸을 다시 받아 견줘 모두 같음 |
| kosis_permits.csv | 주택건설 인허가실적 DT_MLTM_666, 1990~2025, 시도별 | 전국 실적이 `sim/variables/pipeline.py` PERMIT와 모든 해 같음 |
| kosis_sedae.csv | 주민등록세대수 DT_1B040B3, 1992~2025, 시군구 380곳 | 전국이 pipeline.py SEDAE와 모든 해 같음 |
| apt_trade_monthly.csv | 서울 25개 구 아파트 매매 실거래 요약 2025-01~2026-12 (건수, 중위 가격·㎡당 만원, 해제 건수) | 최근 1~2달은 신고 기한(30일) 때문에 아직 덜 찼음 |
| apt_rent_monthly.csv | 서울 25개 구 아파트 전월세 요약 (전세·월세·갱신 건수, 중위 보증금) | 같음 |
| rone_tables.csv | 한국부동산원 R-ONE 통계표 목록 770개 | |
| rone_house_sale.csv, rone_house_jeonse.csv, rone_apt_jeonse.csv | 부동산원 주택종합 매매·전세, 아파트 전세 지수 월별 2003-11~2026-10, 지역 239곳(전국·시도·시군구) | 칸: month, cls_id, region, item, value |
| fiscal_national_tax.csv | 열린재정 국세수입 세목별 월별 누계 2014~2026-09 (조원) | 2025년 총국세 373.9조가 저장소 K1 자료와 같음 |
| fiscal_debt_month.csv | 열린재정 월별 국가채무(중앙정부) 2014~2026-09 (조원) | 2026-09 1,369.4조 |
| opinet_daily.csv | 오피넷 전국·시도 주유소 평균가격 (원/리터) | 실행한 날마다 쌓임, 지금은 2026-12-14 하루 |
| dart_firms.csv | OpenDART 상장사 사업보고서 주요계정 2015~2025, 회사×해×(CFS 연결/OFS 별도) 44,614줄 (원). 칸: sales·op_profit·pretax·net_profit·assets·debt·equity, bad, fin | bad=1: 한 해 값이 그 회사 다른 해의 100배 넘고 1조원 넘음(단위 잘못 공시, 8곳·해: 2017 엘에이티 매출 6,892조, 2021 제이앤케이인더스트리, 2022 소프트센·네오크레마, 2023 대산F&B 등). fin=1: 이름으로 본 금융회사(은행·증권·보험·카드·리츠·스팩 등) |
| dart_totals.csv | 비금융 상장사 해마다 합계(조원, bad·fin 뺌), 삼성전자+SK하이닉스 몫(chip_jo), 두 해 다 있는 회사끼리 전년 대비 %(same_growth_pct) | 금융회사가 2023년부터 이 API에 들어와 자산이 4,500→12,000조로 튀던 것을 뺌. 2015~2022는 '매출액' 아닌 이름(수익(매출액) 등)으로 낸 회사 매출이 빠짐 → 다음 실행 때 채워짐. 회사 수가 해마다 늘어 sum_jo보다 same_growth_pct가 경기를 더 잘 보여 줌. 영업이익 같은 회사끼리: 2019 −34.7%, 2021 +71.8%, 2023 −26.1%, 2024 +52.8%, 2025 +26.0% |
