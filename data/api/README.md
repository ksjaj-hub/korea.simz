# 공공 API에서 받은 자료

`tools/fetch_data.py`(PC에서 실행)가 받은 값입니다. 키는 들어 있지 않습니다. 언제, 어디서, 몇 행 받았는지는 `_manifest.json`에 있습니다.

| 파일 | 내용 | 확인 (2026-12-14 받은 판) |
|---|---|---|
| ecos_kb_sale.csv | KB 주택매매가격지수 901Y062, 1986-01~2026-11, 항목 6개(전국·서울·아파트 등) | 전국 총지수가 `sim/sealed/kb_house.csv`와 모든 달 같음 |
| ecos_kb_jeonse.csv | KB 주택전세가격지수 901Y063 | |
| ecos_unsold.csv | 미분양 주택 901Y074 | |
| ecos_base_rate.csv | 기준금리 722Y001 월말, 1999-05~2026-11 | `sim/variables/rate.py` 표와 2003-05 이후 모든 달 같음 |
| ecos_consume.csv | 국민계정 200Y102 분기 항목 53개 | 민간소비(10122)가 `sim/sealed/consume.csv`와 같음 |
| ecos_m2.csv, ecos_cpi.csv | M2 평잔, 소비자물가지수 | |
| kosis_permits.csv | 주택건설 인허가실적 DT_MLTM_666, 1990~2025, 시도별 | 전국 실적이 `sim/variables/pipeline.py` PERMIT와 모든 해 같음 |
| kosis_sedae.csv | 주민등록세대수 DT_1B040B3, 1992~2025, 시군구 380곳 | 전국이 pipeline.py SEDAE와 모든 해 같음 |
| apt_trade_monthly.csv | 서울 25개 구 아파트 매매 실거래 요약 2025-01~2026-12 (건수, 중위 가격·㎡당 만원, 해제 건수) | 최근 1~2달은 신고 기한(30일) 때문에 아직 덜 찼음 |
| apt_rent_monthly.csv | 서울 25개 구 아파트 전월세 요약 (전세·월세·갱신 건수, 중위 보증금) | 같음 |
| rone_tables.csv | 한국부동산원 R-ONE 통계표 목록 770개 | 다음 실행에서 주택종합 매매·전세, 아파트 전세 지수를 받음 |
