# 공공 API 자료 받기

PC에서 `fetch_data.bat`(저장소 맨 위)을 두 번 누르거나 `python tools/fetch_data.py`를 돌리면 한국은행 ECOS, KOSIS, 국토교통부 아파트 실거래가(data.go.kr), 한국부동산원 R-ONE에서 자료를 받아 `data/api/`에 CSV로 저장합니다. 클라우드 작업 공간은 이 주소들이 막혀 있어서 PC에서 돌립니다.

- **키**: 처음 돌릴 때 묻고, 사용자 폴더의 `.korea_simz_keys.json`에만 저장합니다(저장소·OneDrive 밖). 화면, CSV, `_manifest.json`에는 키를 쓰지 않습니다. 다시 넣으려면 `--keys`. 환경 변수 `ECOS_KEY`, `KOSIS_KEY`, `DATA_GO_KR_KEY`, `RONE_KEY`도 읽습니다.
- **다른 사이트 키**: `add_key.bat`을 두 번 누르면 사이트 이름, 주소, 키를 차례로 묻고 같은 키 파일의 `extra`에 저장합니다(data.go.kr에서 '링크'로 넘어간 사이트 등). `--list-keys`는 키 값 없이 이름만 보여 줍니다.
- **받는 것**: `tools/sources.json`에 적힌 표. 새 표는 여기에 한 줄 넣으면 됩니다.
- **add_key로 넣은 키를 쓰는 곳**: 이름이나 주소에 아래 말이 들어 있으면 찾아 씁니다. OpenDART(`dart`, 전자공시), 오피넷(`opinet`, 유가), 열린재정(`재정`, fiscal). 상장사 사업보고서 주요계정(2015~, 약 330번 호출, 긴 원본은 `raw/dart_accounts.csv`에만 두고 저장소에는 회사×해 표 `dart_firms.csv`와 합계 `dart_totals.csv`만), 오늘 주유소 평균가격(실행할 때마다 `opinet_daily.csv`에 쌓임), 국세수입 세목별 월별·월별 국가채무(2014~)를 받습니다.
- **저장소에 올리는 것**: `data/api/*.csv`와 `data/api/_manifest.json`(언제, 어디서, 몇 행, 해시). `data/api/raw/`(실거래 원자료 캐시)는 올리지 않습니다.
- **실거래가**: 기본은 서울 25개 구 24달(약 1,200번 호출). 전국은 `apt --all-korea --months 12`(약 6,000번). 개발계정은 하루 10,000번이라, 지난달까지는 `raw/`에 남겨 두고 다음 날 이어 받습니다. 최근 3달은 신고가 늦게 들어와 매번 다시 받습니다.
- **KOSIS 표 찾기**: `python tools/fetch_data.py --find 전세가격지수`
- **SSL 오류**가 나면 `--insecure`로 한 번 더(인증서 확인을 끕니다. 다른 망에서 먼저 해 보세요).

시군구 코드는 2022년 목록이고 바뀐 곳(군위군, 부천시 구, 강원·전북 특별자치도)은 `SGG_MOVES`·`PREFIX_MOVES`에서 고칩니다. 2026년 화성시 구 신설은 아직 안 넣었습니다(`_manifest.json`의 empty 수로 확인).
