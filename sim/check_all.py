"""확인 프로그램을 한꺼번에 돌려 판정(verdict.py)만 모아 보여 준다 (v59). 하나라도 새로 불합격이면 종료 코드 1.
실행: python3 check_all.py            이름이 _check.py로 끝나는 프로그램 모두 (코어 4개로 약 25분)
      python3 check_all.py 2/4        넷으로 나눈 것 중 둘째 몫 (GitHub 자동 검사가 넷을 동시에 돌린다)
      python3 check_all.py slow       과거 자료로 하는 시험 (약 30분, 자동 검사는 한 주에 한 번)
      python3 check_all.py oil tax    이름을 고른 것만
돈·집 장부(check.py)와 화면(web/test.js)은 따로 돈다. 새 확인 프로그램은 이름만 맞으면 저절로 들어온다.
"""
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import os, subprocess, sys, time

HERE = Path(__file__).resolve().parent
SLOW = ("backtest.py", "jeonse_backtest.py", "macro_backtest.py", "band_check.py house")
# 걸리는 시간(초, 어림)으로 몫을 고르게 나눈다. 없는 것은 1분으로 본다
SECONDS = dict(squeeze=300, self_emp=240, oil=170, move=150, estate=150, stocks=140, industry=120, numbers=120, basket=110, carbon=110, commodity=100, spend=100, corp=90, margin=90,
               future=90, education=85, tax=2, welfare=2, longrun=2, elast=1, hours=1, dart=3)


def programs(args):
    if args == ["slow"]:
        return list(SLOW)
    every = sorted((p.name for p in HERE.glob("*_check.py")), key=lambda n: (-SECONDS.get(n[:-9], 60), n))
    if args and "/" in args[0]:
        part, parts = map(int, args[0].split("/"))
        load, mine = [0] * parts, []
        for n in every:                                          # 긴 것부터 가장 덜 찬 몫에
            k = load.index(min(load))
            load[k] += SECONDS.get(n[:-9], 60)
            if k == part - 1:
                mine.append(n)
        return mine
    return [f"{a}_check.py" for a in args] or every


def run(name):
    t = time.time()
    r = subprocess.run([sys.executable, *name.split()], cwd=HERE, capture_output=True, text=True)
    return name, r, time.time() - t


if __name__ == "__main__":
    bad, table = [], []
    with ThreadPoolExecutor(2) as pool:                          # 둘씩: 코어를 하나만 쓰는 프로그램이 많다
        for job in as_completed([pool.submit(run, n) for n in programs(sys.argv[1:])]):   # 끝나는 대로 보여 준다
            name, r, sec = job.result()
            text = r.stdout[r.stdout.rfind("\n판정\n") + 1:] if "\n판정\n" in r.stdout else ""
            last = text.strip().split("\n")[-1] if text else "판정 없음"
            print(f"\n=== {name} ({sec:.0f}초){'' if r.returncode == 0 else '  ← 불합격'}\n{text.strip() or r.stdout[-1500:]}", flush=True)
            if r.returncode or not text:
                bad.append(name)
                print(r.stderr[-3000:])
            table.append(f"| {name} | {'불합격' if name in bad else '합격'} | {last.replace('판정 합계: ', '')} |")
    page = os.environ.get("GITHUB_STEP_SUMMARY")
    if page:
        with open(page, "a", encoding="utf-8") as f:
            f.write("| 프로그램 | 결과 | 판정 |\n|---|---|---|\n" + "\n".join(table) + "\n")
    print(f"\n프로그램 {len(table)}개 중 불합격 {len(bad)}개" + (": " + ", ".join(bad) if bad else ""))
    sys.exit(1 if bad else 0)
