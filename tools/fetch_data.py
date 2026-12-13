"""공공 API에서 자료를 받아 data/api/에 CSV로 저장한다. PC에서 돌린다 (클라우드 작업 공간은 이 주소들이 막혀 있다).

키는 사용자 폴더의 .korea_simz_keys.json에만 저장한다 (OneDrive·저장소 밖). 화면·CSV·기록에는 키를 쓰지 않는다.
data/api/의 CSV와 _manifest.json만 저장소에 올린다. data/api/raw/(실거래 원자료 캐시)는 올리지 않는다.

    python tools/fetch_data.py              # 키가 있는 곳 모두 받기 (처음이면 키를 묻는다)
    python tools/fetch_data.py ecos kosis   # 고른 곳만
    python tools/fetch_data.py apt --all-korea --months 12   # 실거래가 전국 12달 (하루 한도 10,000번 주의)
    python tools/fetch_data.py --find 전세가격지수            # KOSIS 통계표 찾기
    python tools/fetch_data.py --keys       # 키 다시 넣기
    python tools/fetch_data.py --add-key    # 다른 사이트 키 넣기 (data.go.kr '링크'로 간 사이트 등)
    python tools/fetch_data.py --list-keys  # 넣어 둔 키 이름만 보기 (값은 안 보임)

표준 라이브러리만 쓴다 (설치할 것 없음). 파이썬 3.8 이상.
"""
import argparse
import csv
import datetime as dt
import hashlib
import json
import os
import re
import ssl
import statistics
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "api"
RAW = OUT / "raw"
KEYS = Path(os.environ.get("KOREA_SIMZ_KEYS", Path.home() / ".korea_simz_keys.json"))
SOURCES = json.loads((Path(__file__).parent / "sources.json").read_text(encoding="utf-8"))
SIGUNGU = json.loads((Path(__file__).parent / "sigungu.json").read_text(encoding="utf-8"))["codes"]

NAMES = {"ecos": "한국은행 ECOS 인증키", "kosis": "KOSIS 공유서비스 인증키",
         "datagokr": "공공데이터포털(data.go.kr) 일반 인증키", "rone": "한국부동산원 R-ONE 인증키"}
WHERE = {"ecos": "https://ecos.bok.or.kr/api/", "kosis": "https://kosis.kr/openapi/",
         "datagokr": "https://www.data.go.kr (마이페이지 > 개발계정 > 일반 인증키)",
         "rone": "https://www.reb.or.kr/r-one/portal/openapi/openApiDevPage.do"}
ENV = {"ecos": "ECOS_KEY", "kosis": "KOSIS_KEY", "datagokr": "DATA_GO_KR_KEY", "rone": "RONE_KEY"}
NEED = {"ecos": "ecos", "kosis": "kosis", "apt": "datagokr", "rone": "rone"}

# 시군구 코드가 바뀐 곳: (옛 코드, 이 달부터, 새 코드들)
SGG_MOVES = [("47720", "202307", ["27720"]),                       # 군위군 경북 → 대구
             ("41190", "202401", ["41192", "41194", "41196"])]     # 부천시 구 신설
PREFIX_MOVES = [("42", "202306", "51"), ("45", "202401", "52")]     # 강원·전북 특별자치도

CTX = None
SECRETS = []
manifest = {}


# ── 공통 ─────────────────────────────────────────────

def hide(text):
    """키가 섞인 글에서 키를 지운다."""
    text = str(text)
    for s in SECRETS:
        if s:
            text = text.replace(s, "***").replace(urllib.parse.quote(s, safe=""), "***")
    return text


def get(url, wait=0.0):
    time.sleep(wait)
    req = urllib.request.Request(url, headers={"User-Agent": "korea-simz-fetch/1.0"})
    for tries in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60, context=CTX) as r:
                return r.read().decode("utf-8", errors="replace")
        except ssl.SSLError as e:
            raise RuntimeError(f"보안 연결(SSL) 오류: {e}. 회사·학교망이면 다른 망에서 해 보거나 --insecure로 다시 돌려 보세요.")
        except (urllib.error.URLError, TimeoutError) as e:
            if isinstance(getattr(e, "reason", None), ssl.SSLError):
                raise RuntimeError(f"보안 연결(SSL) 오류: {e.reason}. --insecure로 다시 돌려 보세요.")
            if tries == 2:
                raise RuntimeError(hide(f"접속 실패: {e}"))
            time.sleep(2 * (tries + 1))


def save_csv(name, rows, fields=None):
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}.csv"
    fields = fields or sorted({k for r in rows for k in r})
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    return path


def record(name, what, source, rows=None, path=None, error=None, **extra):
    item = {"what": what, "source": hide(source), "fetched": dt.datetime.now().isoformat(timespec="seconds")}
    if error:
        item["error"] = hide(error)
        print(f"  ✗ {name}: {hide(error)}")
    else:
        item.update(rows=len(rows), file=path.relative_to(ROOT).as_posix(),
                    sha256=hashlib.sha256(path.read_bytes()).hexdigest()[:16])
        print(f"  ✓ {name}: {len(rows):,}행 → {path.relative_to(ROOT).as_posix()}")
    item.update(extra)
    manifest[name] = item


def now_period(cycle):
    t = dt.date.today()
    return {"M": t.strftime("%Y%m"), "Q": f"{t.year}Q{(t.month - 1) // 3 + 1}", "A": str(t.year),
            "Y": str(t.year), "D": t.strftime("%Y%m%d")}[cycle]


# ── 키 ───────────────────────────────────────────────

def clipboard():
    """윈도우 클립보드 글자. 못 읽으면 빈 글자."""
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Clipboard"], capture_output=True, timeout=15)
        for enc in ("utf-8", "cp949"):
            try:
                return out.stdout.decode(enc).strip()
            except UnicodeDecodeError:
                pass
    except Exception:
        pass
    try:
        import tkinter
        t = tkinter.Tk()
        t.withdraw()
        text = t.clipboard_get().strip()
        t.destroy()
        return text
    except Exception:
        return ""


def ask_secret():
    """윈도우 숨김 입력(getpass)은 Ctrl+V가 안 돼서, 복사해 둔 키를 클립보드에서 읽는다."""
    print("  키를 복사(Ctrl+C)해 두고 여기서 그냥 Enter를 누르세요. 건너뛰려면 s 입력 후 Enter.")
    typed = input("  > ").strip()
    if typed.lower() == "s":
        return ""
    key = typed or clipboard()
    if not key:
        print("  클립보드에서 키를 못 읽었어요. 키를 직접 입력하고 Enter (글자가 화면에 보여요).")
        key = input("  키: ").strip()
    if key:
        print(f"  읽음: {key[:4]}… ({len(key)}글자)")
    return key


def load_keys(ask_for, reset=False):
    keys = {} if reset or not KEYS.exists() else json.loads(KEYS.read_text(encoding="utf-8"))
    changed = False
    for k, v in list(keys.items()):                     # 예전 숨김 입력에서 Ctrl+V가 글자(\x16)로 저장된 키는 버린다
        if isinstance(v, str) and v and (len(v) < 8 or any(ord(c) < 32 for c in v)):
            print(f"{NAMES.get(k, k)}가 잘못 저장돼 있어 다시 물어요.")
            keys.pop(k)
            changed = True
    for k in ENV:
        if os.environ.get(ENV[k]):
            keys[k] = os.environ[ENV[k]].strip()
    for k in ask_for:
        if keys.get(k) or keys.get(k) == "":
            continue
        print(f"\n{NAMES[k]} (발급: {WHERE[k]})")
        keys[k] = ask_secret()
        changed = True
    if changed:
        KEYS.write_text(json.dumps(keys, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"\n키를 {KEYS}에 저장했어요 (저장소·OneDrive 밖). 비운 곳은 --keys로 다시 넣을 수 있어요.")
    SECRETS.extend(v for v in keys.values() if isinstance(v, str) and v)
    SECRETS.extend(v for v in keys.get("extra", {}).values() if isinstance(v, str) and v)
    return keys


def add_key():
    """기본 4곳 말고 다른 사이트 키를 이름을 붙여 저장한다. 그 사이트를 받는 코드는 이름으로 키를 찾는다."""
    keys = json.loads(KEYS.read_text(encoding="utf-8")) if KEYS.exists() else {}
    extra = keys.setdefault("extra", {})
    print("다른 사이트 키 넣기. 사이트 이름은 알아보기 쉽게 (예: 열린재정, 오피넷, KAMIS, 한전).")
    while True:
        name = input("\n사이트 이름 (끝내려면 그냥 Enter): ").strip()
        if not name:
            break
        url = input("  키를 받은 사이트 주소 (모르면 Enter): ").strip()
        extra[name] = ask_secret()
        keys.setdefault("extra_sites", {})[name] = url
    KEYS.write_text(json.dumps(keys, ensure_ascii=False, indent=1), encoding="utf-8")
    list_keys()


def list_keys():
    keys = json.loads(KEYS.read_text(encoding="utf-8")) if KEYS.exists() else {}
    print(f"\n키 파일: {KEYS}")
    for k in ENV:
        print(f"  {NAMES[k]}: {'있음' if keys.get(k) else '없음'}")
    for name, v in other_keys(keys).items():
        bad = v and (len(v) < 8 or any(ord(c) < 32 for c in v))
        print(f"  {name}: {'잘못 저장됨, 같은 이름으로 다시 넣기' if bad else '있음' if v else '비어 있음'}  {keys.get('extra_sites', {}).get(name, '')}")
    print("이 목록(이름과 주소, 키 값은 빼고)을 Claude에게 알려 주면 그 사이트 자료 받는 코드를 넣어요.")


# ── 한국은행 ECOS ─────────────────────────────────────

def ecos(key):
    print("\n[한국은행 ECOS]")
    for job in SOURCES["ecos"]:
        to = now_period(job["cycle"])
        base = f"https://ecos.bok.or.kr/api/StatisticSearch/{key}/json/kr"
        tail = f"{job['code']}/{job['cycle']}/{job['from']}/{to}" + (f"/{job['item']}" if job.get("item") else "")
        rows, start, total = [], 1, None
        try:
            while total is None or start <= total:
                data = json.loads(get(f"{base}/{start}/{start + 9999}/{tail}", wait=0.7))
                if "RESULT" in data:
                    code, msg = data["RESULT"].get("CODE"), data["RESULT"].get("MESSAGE")
                    raise RuntimeError(f"{code} {msg}")
                body = data["StatisticSearch"]
                total = int(body["list_total_count"])
                rows += body["row"]
                start += 10000
            path = save_csv(f"ecos_{job['name']}", rows, ["STAT_CODE", "STAT_NAME", "ITEM_CODE1", "ITEM_NAME1", "ITEM_CODE2",
                            "ITEM_NAME2", "ITEM_CODE3", "ITEM_NAME3", "UNIT_NAME", "TIME", "DATA_VALUE"])
            record(f"ecos_{job['name']}", job["what"], f"ECOS {tail}", rows, path)
        except Exception as e:
            record(f"ecos_{job['name']}", job["what"], f"ECOS {tail}", error=str(e))


# ── KOSIS ────────────────────────────────────────────

def kosis_call(key, **p):
    q = dict(method="getList", apiKey=key, format="json", jsonVD="Y", **p)
    text = get("https://kosis.kr/openapi/Param/statisticsParameterData.do?" + urllib.parse.urlencode(q), wait=0.35)
    data = json.loads(text)
    if isinstance(data, dict):
        return None, (str(data.get("err")), data.get("errMsg", ""))
    return data, None


def kosis_find(key, word):
    q = dict(method="getList", apiKey=key, searchNm=word, format="json", jsonVD="Y", resultCount=40)
    data = json.loads(get("https://kosis.kr/openapi/statisticsSearch.do?" + urllib.parse.urlencode(q), wait=0.35))
    if isinstance(data, dict):
        raise RuntimeError(f"{data.get('err')} {data.get('errMsg')}")
    return data


def kosis_table(key, job, start, end, levels):
    """분류 칸 수(levels)를 늘려 가며, 너무 크면 기간을 반으로 나눠 받는다."""
    while levels <= 8:
        objs = {f"objL{i}": "ALL" for i in range(1, levels + 1)}
        rows, err = kosis_call(key, orgId=job["org"], tblId=job["table"], itmId="ALL", prdSe=job["period"],
                               startPrdDe=start, endPrdDe=end, **objs)
        if rows is not None:
            return rows, levels
        code, msg = err
        if code == "20" and levels < 8:          # 필수 분류가 더 있다
            levels += 1
            continue
        if code == "31" and int(end) > int(start):   # 4만 셀 넘음
            mid = str((int(start) + int(end)) // 2)
            a, levels = kosis_table(key, job, start, mid, levels)
            b, levels = kosis_table(key, job, str(int(mid) + 1), end, levels)
            return a + b, levels
        if code == "30":
            return [], levels
        raise RuntimeError(f"오류 {code} {msg}")
    raise RuntimeError("분류 칸을 8개까지 늘려도 안 됨")


def kosis(key):
    print("\n[KOSIS]")
    for job in SOURCES["kosis"]:
        job = dict(job)
        src = f"KOSIS {job['table']}"
        try:
            try:
                rows, _ = kosis_table(key, job, job["from"], now_period(job["period"]), 1)
                if not rows:
                    raise RuntimeError("오류 30 자료 없음")
            except RuntimeError as e:
                if "오류 21" not in str(e) and "오류 30" not in str(e):
                    raise
                hits = [h for h in kosis_find(key, job["title"]) if h.get("TBL_ID") == job["table"]]
                if not hits:
                    raise RuntimeError(f"{e} (기관 코드 {job['org']}가 틀렸고 검색으로도 표를 못 찾음)")
                job["org"] = hits[0]["ORG_ID"]
                rows, _ = kosis_table(key, job, job["from"], now_period(job["period"]), 1)
            fields = ["ORG_ID", "TBL_ID", "PRD_SE", "PRD_DE"] + [f"C{i}{s}" for i in range(1, 9) for s in ("", "_NM")] + \
                     ["ITM_ID", "ITM_NM", "UNIT_NM", "DT"]
            fields = [f for f in fields if any(f in r for r in rows)] or fields[:4]
            path = save_csv(f"kosis_{job['name']}", rows, fields)
            record(f"kosis_{job['name']}", job["what"], src, rows, path, org=job["org"])
        except Exception as e:
            record(f"kosis_{job['name']}", job["what"], src, error=str(e))


# ── 국토교통부 아파트 실거래가 (data.go.kr) ───────────────

APT = {"trade": "https://apis.data.go.kr/1613000/RTMSDataSvcAptTradeDev/getRTMSDataSvcAptTradeDev",
       "rent": "https://apis.data.go.kr/1613000/RTMSDataSvcAptRent/getRTMSDataSvcAptRent"}
KEEP = {"trade": ["sggCd", "umdNm", "aptNm", "excluUseAr", "dealYear", "dealMonth", "dealDay", "dealAmount", "floor",
                  "buildYear", "cdealType", "dealingGbn", "slerGbn", "buyerGbn"],
        "rent": ["sggCd", "umdNm", "aptNm", "excluUseAr", "dealYear", "dealMonth", "dealDay", "deposit", "monthlyRent",
                 "floor", "buildYear", "contractTerm", "contractType", "preDeposit", "preMonthlyRent"]}


def codes_for(code, ym):
    for old, since, new in SGG_MOVES:
        if code == old and ym >= since:
            return new
    for old, since, new in PREFIX_MOVES:
        if code.startswith(old) and ym >= since:
            return [new + code[2:]]
    return [code]


def apt_month(key, kind, code, ym):
    rows, page = [], 1
    while True:
        q = urllib.parse.urlencode(dict(LAWD_CD=code, DEAL_YMD=ym, pageNo=page, numOfRows=1000))
        text = get(f"{APT[kind]}?serviceKey={urllib.parse.quote(key, safe='')}&{q}", wait=0.05)
        root = ET.fromstring(text)
        result = root.findtext(".//resultCode")
        if result is None:
            msg = root.findtext(".//returnAuthMsg") or root.findtext(".//errMsg") or text[:200]
            if "NOT_REGISTERED" in msg:
                msg += " (활용신청 승인 뒤 키가 퍼지는 데 1~2시간 걸릴 수 있어요)"
            raise RuntimeError(msg)
        if result not in ("00", "000"):
            raise RuntimeError(f"{result} {root.findtext('.//resultMsg')}")
        items = root.findall(".//item")
        rows += [{k: (it.findtext(k) or "").strip() for k in KEEP[kind]} for it in items]
        total = int(root.findtext(".//totalCount") or 0)
        if len(rows) >= total or not items:
            return rows
        page += 1


def money(s):
    try:
        return float(s.replace(",", ""))
    except (ValueError, AttributeError):
        return None


def summarize(kind, region, ym, rows):
    out = {"sgg": region, "name": SIGUNGU.get(region, ""), "ym": ym}
    if kind == "trade":
        ok = [r for r in rows if r["cdealType"] != "O"]                    # O = 해제(취소)된 거래
        price = [money(r["dealAmount"]) for r in ok]
        per = [p / float(r["excluUseAr"]) for p, r in zip(price, ok) if p and money(r["excluUseAr"])]
        out.update(n=len(ok), canceled=len(rows) - len(ok),
                   med_price=statistics.median(price) if price else "", med_per_m2=round(statistics.median(per), 1) if per else "")
    else:
        jeonse = [r for r in rows if money(r["monthlyRent"]) == 0]
        wolse = [r for r in rows if (money(r["monthlyRent"]) or 0) > 0]
        jd = [money(r["deposit"]) / money(r["excluUseAr"]) for r in jeonse if money(r["deposit"]) and money(r["excluUseAr"])]
        out.update(jeonse_n=len(jeonse), jeonse_med_dep_per_m2=round(statistics.median(jd), 1) if jd else "",
                   wolse_n=len(wolse),
                   wolse_med_dep=statistics.median([money(r["deposit"]) or 0 for r in wolse]) if wolse else "",
                   wolse_med_rent=statistics.median([money(r["monthlyRent"]) for r in wolse]) if wolse else "",
                   renew_n=sum(r["contractType"] == "갱신" for r in rows))
    return out


def apt(key, all_korea, months):
    print("\n[국토교통부 아파트 실거래가]")
    regions = sorted(SIGUNGU) if all_korea else [c for c in SIGUNGU if c.startswith("11")]
    t = dt.date.today().replace(day=1)
    yms = []
    for _ in range(months):
        yms.append(t.strftime("%Y%m"))
        t = (t - dt.timedelta(days=1)).replace(day=1)
    fresh = set(yms[:3])                                                   # 최근 3달은 신고가 늦게 들어와 다시 받는다
    RAW.mkdir(parents=True, exist_ok=True)
    calls = 0
    for kind in ("trade", "rent"):
        table, empty = [], []
        try:
            for i, region in enumerate(regions):
                for ym in sorted(yms):
                    cache = RAW / f"apt_{kind}_{region}_{ym}.json"
                    if cache.exists() and ym not in fresh:
                        rows = json.loads(cache.read_text(encoding="utf-8"))
                    else:
                        rows = []
                        for c in codes_for(region, ym):
                            rows += apt_month(key, kind, c, ym)
                            calls += 1
                        cache.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
                    table.append(summarize(kind, region, ym, rows))
                    if not rows:
                        empty.append(f"{region}/{ym}")
                print(f"  {kind} {i + 1}/{len(regions)} {SIGUNGU.get(region, region)}".ljust(50), end="\r")
            print()
            path = save_csv(f"apt_{kind}_monthly", table, list(table[0]))
            record(f"apt_{kind}_monthly", "아파트 " + ("매매" if kind == "trade" else "전월세") + " 실거래 시군구·달 요약 (금액 만원)",
                   APT[kind].split("/")[-1], table, path, regions="전국" if all_korea else "서울", months=f"{min(yms)}~{max(yms)}",
                   empty=len(empty), empty_examples=empty[:10])
        except Exception as e:
            print()
            record(f"apt_{kind}_monthly", "아파트 실거래", APT[kind].split("/")[-1], error=str(e))
    print(f"  이번에 API를 {calls:,}번 불렀어요 (개발계정 하루 10,000번).")


# ── 한국부동산원 R-ONE ────────────────────────────────

def rone_rows(key, path, **p):
    rows, page = [], 1
    while True:
        q = urllib.parse.urlencode(dict(KEY=key, Type="json", pIndex=page, pSize=1000, **p))
        data = json.loads(get(f"https://www.reb.or.kr/r-one/openapi/{path}.do?{q}", wait=0.2))
        name = path
        if name not in data:
            res = data.get("RESULT", data)
            raise RuntimeError(f"{res.get('CODE')} {res.get('MESSAGE')}")
        head, body = data[name][0]["head"], data[name][1]["row"]
        total = int(head[0]["list_total_count"])
        rows += body
        if len(rows) >= total or not body:
            return rows
        page += 1


def rone_compact(r):
    """파일을 줄이려고 같은 뜻의 칸은 빼고 값은 소수 넷째 자리까지."""
    v = r.get("DTA_VAL")
    try:
        v = round(float(v), 4)
    except (TypeError, ValueError):
        pass
    return {"month": r.get("WRTTIME_IDTFR_ID"), "cls_id": r.get("CLS_ID"), "region": r.get("CLS_FULLNM") or r.get("CLS_NM"),
            "item": r.get("ITM_NM"), "value": v}


def rone(key):
    print("\n[한국부동산원 R-ONE]")
    try:
        rows = rone_rows(key, "SttsApiTbl")
        record("rone_tables", "R-ONE 통계표 목록 (전세지수 표 ID 고르기용)", "R-ONE SttsApiTbl", rows, save_csv("rone_tables", rows))
    except Exception as e:
        record("rone_tables", "R-ONE 통계표 목록", "R-ONE SttsApiTbl", error=str(e))
    for job in SOURCES["rone"]["tables"]:
        p = {k: job[k] for k in ("STATBL_ID", "DTACYCLE_CD", "ITM_ID", "CLS_ID", "START_WRTTIME") if job.get(k)}
        try:
            rows = [rone_compact(r) for r in rone_rows(key, "SttsApiTblData", **p)]
            record(f"rone_{job['name']}", job["what"], f"R-ONE {job['STATBL_ID']}", rows,
                   save_csv(f"rone_{job['name']}", rows, ["month", "cls_id", "region", "item", "value"]))
        except Exception as e:
            record(f"rone_{job['name']}", job["what"], f"R-ONE {job['STATBL_ID']}", error=str(e))


# ── 다른 사이트 키 (add_key.bat으로 넣은 것) ───────────────

EXTRA = {"dart": ("OpenDART", ["dart", "다트", "전자공시", "금감원", "금융감독원"]),
         "opinet": ("오피넷", ["오피넷", "opinet", "유가", "석유"]),
         "fiscal": ("열린재정", ["열린재정", "재정", "fiscal"])}


def extra_key(keys, what):
    """add_key로 넣은 키 중 이름에 힌트가 들어간 것."""
    hints = EXTRA[what][1]
    alias = keys.get("alias", {}).get(what)
    if alias and other_keys(keys).get(alias):
        return other_keys(keys)[alias]
    for name, v in other_keys(keys).items():
        url = keys.get("extra_sites", {}).get(name, "")
        if v and any(h.lower() in (name + " " + url).lower() for h in hints):
            return v
    if what == "dart":                                      # OpenDART 키는 16진수 40글자 (이름을 다르게 붙였어도 찾음)
        for v in other_keys(keys).values():
            if v and len(v) == 40 and all(c in "0123456789abcdefABCDEF" for c in v):
                return v
    return ""


def pick_key(keys, what):
    """이름으로 못 찾으면 넣어 둔 다른 키 중에서 고르게 하고, 고른 이름을 기억한다."""
    names = [n for n, v in other_keys(keys).items() if v]
    if not names or not sys.stdin.isatty():
        return ""
    print(f"\n{EXTRA[what][0]} 키를 이름으로 못 찾았어요. 넣어 둔 키 중 어느 것인가요? (키 값은 안 보여요)")
    for i, n in enumerate(names, 1):
        print(f"  {i}. {n}")
    got = input("  번호 (없으면 그냥 Enter): ").strip()
    if not got.isdigit() or not 1 <= int(got) <= len(names):
        return ""
    name = names[int(got) - 1]
    saved = json.loads(KEYS.read_text(encoding="utf-8")) if KEYS.exists() else {}
    saved.setdefault("alias", {})[what] = name
    KEYS.write_text(json.dumps(saved, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"  '{name}'을 {EXTRA[what][0]} 키로 기억했어요.")
    return other_keys(keys)[name]


def other_keys(keys):
    """add_key로 넣은 키 + 키 파일에 직접 적은 다른 이름의 키."""
    out = {k: v for k, v in keys.items() if k not in ENV and k not in ("extra", "extra_sites", "alias") and isinstance(v, str)}
    out.update(keys.get("extra", {}))
    return out


# ── OpenDART (기업 실적) ─────────────────────────────────

DART_ACCOUNTS = {"매출액", "영업이익", "법인세차감전 순이익", "당기순이익", "자산총계", "부채총계", "자본총계"}


def dart(key):
    import io
    import zipfile
    print("\n[OpenDART 상장사 실적]")
    src = "OpenDART fnlttMultiAcnt (사업보고서 주요계정)"
    try:
        url = "https://opendart.fss.or.kr/api/corpCode.xml?" + urllib.parse.urlencode({"crtfc_key": key})
        req = urllib.request.Request(url, headers={"User-Agent": "korea-simz-fetch/1.0"})
        with urllib.request.urlopen(req, timeout=120, context=CTX) as r:
            blob = r.read()
        if not blob.startswith(b"PK"):
            raise RuntimeError("회사 목록 대신 오류: " + blob[:200].decode("utf-8", "replace"))
        root = ET.fromstring(zipfile.ZipFile(io.BytesIO(blob)).read("CORPCODE.xml"))
        listed = {c.findtext("corp_code"): (c.findtext("corp_name"), c.findtext("stock_code").strip())
                  for c in root.iter("list") if (c.findtext("stock_code") or "").strip()}
        codes = sorted(listed)
        print(f"  상장사 {len(codes):,}곳")
        rows, failed, odd = [], [], []

        def call(batch, year):
            """여러 회사를 한 번에. 응답이 이상하면 10곳, 1곳씩으로 나눠 다시."""
            q = urllib.parse.urlencode({"crtfc_key": key, "corp_code": ",".join(batch), "bsns_year": year, "reprt_code": "11011"},
                                       safe=",")
            api = "fnlttMultiAcnt" if len(batch) > 1 else "fnlttSinglAcnt"      # 한 곳은 단일회사 API
            text = get(f"https://opendart.fss.or.kr/api/{api}.json?" + q, wait=0.15)
            try:
                data = json.loads(text)
            except ValueError:
                odd.append(hide(text.strip()[:150]) or "(빈 응답)")
                if len(batch) > 1:
                    step = 10 if len(batch) > 10 else 1
                    return [x for j in range(0, len(batch), step) for x in call(batch[j:j + step], year)]
                failed.append(f"{year}/{batch[0]}")
                return []
            if data.get("status") == "013":                     # 자료 없음
                return []
            if data.get("status") != "000":
                raise RuntimeError(f"{data.get('status')} {data.get('message')}")
            return data.get("list", [])

        for year in range(SOURCES["dart"]["from"], dt.date.today().year):
            cache = RAW / f"dart2_{year}.json"                    # dart_ 판은 매출 다른 이름을 버렸음
            if cache.exists() and year < dt.date.today().year - 1:
                got = json.loads(cache.read_text(encoding="utf-8"))
            else:
                got = [x for i in range(0, len(codes), 100) for x in call(codes[i:i + 100], year)
                       if x.get("account_nm") in DART_ACCOUNTS or x.get("account_nm") in DART_SAME]
                RAW.mkdir(parents=True, exist_ok=True)
                cache.write_text(json.dumps(got, ensure_ascii=False), encoding="utf-8")
            for x in got:
                rows.append({"year": year, "corp_code": x.get("corp_code"), "name": listed.get(x.get("corp_code"), ("",))[0],
                             "stock_code": x.get("stock_code"), "fs": x.get("fs_div"), "account": x.get("account_nm"),
                             "amount": (x.get("thstrm_amount") or "").replace(",", "")})
            print(f"  {year}년 끝 (누적 {len(rows):,}행)".ljust(40), end="\r")
        print()
        if odd:
            print(f"  이상한 응답 {len(odd)}번, 못 받은 회사·해 {len(failed)}곳. 첫 응답: {odd[0]}")
        if not rows:
            raise RuntimeError(f"받은 행이 없음. 첫 응답: {odd[0] if odd else '-'}")
        dart_tables(rows, src, failed=len(failed), odd_first=odd[0] if odd else "")
    except Exception as e:
        print()
        record("dart_accounts", "상장사 주요계정", src, error=str(e))


# 금융회사(은행·증권·보험·카드 등)는 2023년부터 이 API에 들어와 합계를 크게 흔듦 → 이름으로 표시
FIN = re.compile(r"금융|은행|증권|보험|생명(?!과학|공학|자원|기술)|화재|손해|카드|캐피탈|투자|저축|리츠|기업인수목적|스팩|신한지주|뱅크|해상|코리안리")
DART_SAME = {"수익(매출액)": "매출액", "영업수익": "매출액", "매출": "매출액"}   # 해마다·회사마다 이름이 다름
DART_COLS = {"매출액": "sales", "영업이익": "op_profit", "법인세차감전 순이익": "pretax", "당기순이익": "net_profit",
             "자산총계": "assets", "부채총계": "debt", "자본총계": "equity"}


def dart_tables(rows, src, **extra):
    """긴 원본은 raw/(저장소에 안 올림), 회사×해 넓은 표와 해마다 합계는 data/api/.

    단위가 틀린 공시(예: 2022 소프트센 매출 7경)를 거르려고, 한 계정 값이 그 회사 다른 해
    가운데값의 100배를 넘고 1조원도 넘으면 그 회사·해를 bad=1로 두고 합계에서 뺌."""
    RAW.mkdir(parents=True, exist_ok=True)
    with open(RAW / "dart_accounts.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["year", "corp_code", "name", "stock_code", "fs", "account", "amount"])
        w.writeheader()
        w.writerows(rows)
    (OUT / "dart_accounts.csv").unlink(missing_ok=True)          # 예전 판은 data/api/에 18MB로 썼음
    manifest.pop("dart_accounts", None)
    wide = {}
    for r in rows:
        try:
            v = float(r["amount"])
        except (TypeError, ValueError):
            continue
        k = (int(r["year"]), r["corp_code"], r["fs"])
        w = wide.setdefault(k, {"year": k[0], "corp_code": r["corp_code"], "stock_code": r["stock_code"],
                                "name": r["name"], "fs": r["fs"]})
        col = DART_COLS[DART_SAME.get(r["account"], r["account"])]
        if r["account"] in DART_COLS or col not in w:            # 제 이름이 있으면 그것을
            w[col] = int(v)
    series = {}                                                  # (회사, fs, 계정) -> {해: 값}
    for (y, c, fs), w in wide.items():
        for col in DART_COLS.values():
            if col in w:
                series.setdefault((c, fs, col), {})[y] = abs(w[col])
    bad = set()
    for (c, fs, col), ys in series.items():
        for y, v in ys.items():
            others = sorted(u for yy, u in ys.items() if yy != y)
            if others and v > 1e12 and v > 100 * max(others[len(others) // 2], 1):
                bad.add((y, c))
    for (y, c, fs), w in wide.items():
        w["bad"] = int((y, c) in bad)
        w["fin"] = int(bool(FIN.search(w["name"] or "")))
    firms = [wide[k] for k in sorted(wide)]
    record("dart_firms", "상장사 회사×해 주요계정 (원, CFS 연결·OFS 별도, bad=1 단위 이상, fin=1 금융 이름)", src, firms,
           save_csv("dart_firms", firms, ["year", "corp_code", "stock_code", "name", "fs", *DART_COLS.values(), "bad", "fin"]),
           bad=sorted(f"{y}/{wide.get((y, c, 'CFS'), wide.get((y, c, 'OFS'), {})).get('name', c)}" for y, c in bad), **extra)
    pick = {}                                                    # 연결(CFS)이 있으면 연결, 없으면 별도
    for (y, c, fs), w in wide.items():
        if not w["bad"] and not w["fin"] and (fs == "CFS" or (y, c) not in pick):
            pick[(y, c)] = w
    tot = {}
    for (y, c), w in pick.items():
        for acc, col in DART_COLS.items():
            if col not in w:
                continue
            t = tot.setdefault((y, acc), {"year": y, "account": acc, "firms": 0, "sum_jo": 0.0, "chip_jo": 0.0})
            t["firms"] += 1
            t["sum_jo"] += w[col] / 1e12
            if w["stock_code"] in ("005930", "000660"):          # 삼성전자, SK하이닉스
                t["chip_jo"] += w[col] / 1e12
            last = pick.get((y - 1, c))                          # 두 해 다 있는 회사만: 공시 범위가 바뀌어도 흔들리지 않음
            if last and col in last:
                t["same_firms"] = t.get("same_firms", 0) + 1
                t["same_now"] = t.get("same_now", 0) + w[col]
                t["same_last"] = t.get("same_last", 0) + last[col]
    table = []
    for _, t in sorted(tot.items()):
        g = 100 * (t["same_now"] / t["same_last"] - 1) if t.get("same_last", 0) > 0 else ""
        table.append({"year": t["year"], "account": t["account"], "firms": t["firms"], "sum_jo": round(t["sum_jo"], 2),
                      "chip_jo": round(t["chip_jo"], 2), "same_firms": t.get("same_firms", ""),
                      "same_growth_pct": round(g, 2) if g != "" else ""})
    record("dart_totals", "비금융 상장사 합계 (조원, bad·금융 뺌), 반도체 2곳 몫, 같은 회사끼리 전년 대비 %", src, table,
           save_csv("dart_totals", table, ["year", "account", "firms", "sum_jo", "chip_jo", "same_firms", "same_growth_pct"]))


# ── 오피넷 (오늘 기름값, 실행할 때마다 쌓음) ─────────────────

def opinet(key):
    print("\n[오피넷 주유소 평균가격]")
    path = OUT / "opinet_daily.csv"
    old = list(csv.DictReader(open(path, encoding="utf-8-sig"))) if path.exists() else []
    new = []
    try:
        data = json.loads(get("https://www.opinet.co.kr/api/avgAllPrice.do?" + urllib.parse.urlencode({"out": "json", "certkey": key})))
        for x in data["RESULT"]["OIL"]:
            new.append({"date": x.get("TRADE_DT"), "area": "00", "area_nm": "전국", "prodcd": x.get("PRODCD"),
                        "prodnm": x.get("PRODNM"), "price": x.get("PRICE")})
        data = json.loads(get("https://www.opinet.co.kr/api/avgSidoPrice.do?" + urllib.parse.urlencode({"out": "json", "certkey": key})))
        day = new[0]["date"] if new else dt.date.today().strftime("%Y%m%d")
        for x in data["RESULT"]["OIL"]:
            new.append({"date": day, "area": x.get("SIDOCD"), "area_nm": x.get("SIDONM"), "prodcd": x.get("PRODCD"),
                        "prodnm": "", "price": x.get("PRICE")})
        keep = {}                                           # 같은 날·지역·제품은 처음 것만 (시도 목록에도 전국 00이 있음)
        for r in old + new:
            keep.setdefault((r["date"], r["area"], r["prodcd"]), r)
        rows = [keep[k] for k in sorted(keep)]
        record("opinet_daily", "주유소 평균가격 (원/리터, 실행한 날마다 쌓임, oil.py)", "오피넷 avgAllPrice·avgSidoPrice",
               rows, save_csv("opinet_daily", rows, ["date", "area", "area_nm", "prodcd", "prodnm", "price"]))
    except Exception as e:
        record("opinet_daily", "주유소 평균가격", "오피넷", error=str(e))


# ── 열린재정 (국세 월별, 국가채무 월별) ─────────────────────

def fiscal_rows(key, api, **p):
    rows, page = [], 1
    while True:
        q = urllib.parse.urlencode(dict(Key=key, Type="xml", pIndex=page, pSize=1000, **p))
        root = ET.fromstring(get(f"https://openapi.openfiscaldata.go.kr/{api}?{q}", wait=0.2))
        code = root.findtext("./head/RESULT/CODE") or root.findtext("./RESULT/CODE") or root.findtext("./CODE")
        if code == "INFO-200":
            return rows
        if code != "INFO-000":
            msg = root.findtext("./head/RESULT/MESSAGE") or root.findtext("./RESULT/MESSAGE") or root.findtext("./MESSAGE")
            raise RuntimeError(f"{code} {msg}")
        got = [{f.tag: (f.text or "").strip() for f in row} for row in root.findall("./row")]
        rows += got
        if len(rows) >= int(root.findtext("./head/list_total_count") or 0) or not got:
            return rows
        page += 1


def fiscal(key):
    print("\n[열린재정]")
    for job in SOURCES["fiscal"]:
        try:
            rows = []
            for year in range(job["from"], dt.date.today().year + 1):
                rows += fiscal_rows(key, job["api"], OJ_YY=year)
            record(f"fiscal_{job['name']}", job["what"], f"열린재정 {job['api']}", rows, save_csv(f"fiscal_{job['name']}", rows))
        except Exception as e:
            record(f"fiscal_{job['name']}", job["what"], f"열린재정 {job['api']}", error=str(e))


# ── 실행 ─────────────────────────────────────────────

def main():
    global CTX
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description="공공 API 자료 받기")
    ap.add_argument("what", nargs="*", help="받을 곳: ecos kosis apt rone dart opinet fiscal (안 쓰면 모두)")
    ap.add_argument("--all-korea", action="store_true", help="실거래가를 전국으로 (기본 서울)")
    ap.add_argument("--months", type=int, default=SOURCES["apt"]["months"], help="실거래가 몇 달")
    ap.add_argument("--find", help="KOSIS 통계표 찾기 (검색어)")
    ap.add_argument("--keys", action="store_true", help="키 다시 넣기")
    ap.add_argument("--add-key", action="store_true", help="다른 사이트 키 넣기")
    ap.add_argument("--list-keys", action="store_true", help="넣어 둔 키 이름만 보기")
    ap.add_argument("--insecure", action="store_true", help="SSL 인증서 확인 끄기 (오류 날 때만)")
    a = ap.parse_args()
    if a.insecure:
        CTX = ssl._create_unverified_context()
    if a.add_key or a.list_keys:
        return add_key() if a.add_key else list_keys()
    what = a.what or ["ecos", "kosis", "apt", "rone", "dart", "opinet", "fiscal"]
    if set(what) - set(NEED) - set(EXTRA):
        ap.error(f"모르는 이름: {', '.join(set(what) - set(NEED) - set(EXTRA))} (ecos kosis apt rone dart opinet fiscal 중에서)")
    keys = load_keys(["kosis"] if a.find else sorted({NEED[w] for w in what if w in NEED}), reset=a.keys)
    if a.find:
        if not keys.get("kosis"):
            return print("KOSIS 키가 있어야 찾을 수 있어요.")
        for h in kosis_find(keys["kosis"], a.find):
            print(f"{h.get('ORG_ID')}  {h.get('TBL_ID')}  {h.get('TBL_NM')}  ({h.get('STAT_NM', '')})")
        return
    old = OUT / "_manifest.json"
    if old.exists():
        manifest.update(json.loads(old.read_text(encoding="utf-8")))
    for w in what:
        k = keys.get(NEED[w]) if w in NEED else (extra_key(keys, w) or pick_key(keys, w))
        if not k:
            have = ", ".join(other_keys(keys)) or "없음"
            need = NAMES[NEED[w]] if w in NEED else f"add_key.bat으로 '{EXTRA[w][0]}' 이름으로 넣어 주세요. 지금 있는 이름: {have}"
            print(f"\n[{w}] 키가 없어 건너뜀 ({need})")
            continue
        if w == "apt":
            apt(k, a.all_korea, a.months)
        else:
            globals()[w](k)
    OUT.mkdir(parents=True, exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)                 # 키 이름만 (값 없음). raw/는 저장소에 안 올라감
    (RAW / "_key_names.txt").write_text("\n".join(
        [f"{k}: {'있음' if keys.get(k) else '없음'}" for k in ENV] +
        [f"{n}: {'있음' if v else '없음'}" for n, v in other_keys(keys).items()] +
        [f"{w} → {'찾음' if extra_key(keys, w) else '못 찾음'}" for w in EXTRA]), encoding="utf-8")
    old.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    bad = [n for n, m in manifest.items() if "error" in m]
    print("\n끝. 기록: data/api/_manifest.json" + (f" (실패 {len(bad)}개: {', '.join(bad)})" if bad else ""))
    print("Claude에게 '받았어'라고 하면 결과를 보고 저장소에 올려요. 키는 올라가지 않아요.")


if __name__ == "__main__":
    main()
