"""확인 프로그램의 합격 판정(v59): 숫자를 보여 주기만 하던 확인 프로그램 끝에 '이 안이면 합격'을 붙인다.

기준은 모형 밖에서 온다: 정부 통계, 논문이 준 폭, 또는 돈이 새지 않아야 한다 같은 셈법. 지금 모형의 답을 그대로 기준으로 쓰지 않는다
(그러면 무엇을 고쳐도 불합격이 되고, 틀린 답도 합격이 된다).

    within("이름", 값, 아래, 위, "기준의 근거")     값이 아래~위 안인가
    near("이름", 값, 실제, .15, "기준의 근거")      실제 값의 ±15% 안인가 (출발점을 통계와 견줄 때. 한 해 조사와 행정 통계가 이만큼은 서로 다르다)
    true("이름", 참거짓, "기준의 근거")             맞는 말인가
    done()                                        끝에 한 번. 합격 수를 세고, 새 불합격이 있으면 종료 코드 1 (자동 검사가 여기서 멈춘다)

known="까닭"을 주면 '이미 아는 약점'이다. 불합격이어도 멈추지 않지만 매번 까닭과 같이 보여 준다. 고쳐져서 합격하면 known을 지우라고 알린다.
불합격을 없애려고 기준을 넓히지 않는다. 기준을 바꾸려면 근거를 바꾼다.
"""
import sys

rows = []                                                        # (판정, 보여 줄 줄)


def show(x):
    return f"{x:,.0f}" if abs(x) >= 1000 else f"{x:.1f}" if abs(x) >= 10 else f"{x:.3g}"


def judge(name, ok, shown, source, known):
    mark = ("고쳐짐" if ok else "아는 약점") if known else ("합격" if ok else "불합격")
    tail = "" if not known else "   이제 합격이니 known을 지우세요" if ok else f"   까닭: {known}"
    rows.append((mark, f"  [{mark}] {name}: {shown}   근거: {source}{tail}"))


def within(name, value, lo, hi, source, known=None):
    judge(name, lo <= value <= hi, f"{show(value)} (기준 {show(lo)} ~ {show(hi)})", source, known)


def near(name, value, real, share, source, known=None):
    """실제 값의 ±share 안인가."""
    within(name, value, real - abs(real) * share, real + abs(real) * share, source, known)


def true(name, ok, source, known=None):
    judge(name, bool(ok), "맞음" if ok else "아님", source, known)


def done():
    print("\n판정")
    for _, line in rows:
        print(line)
    count = {m: sum(r[0] == m for r in rows) for m in ("합격", "불합격", "아는 약점", "고쳐짐")}
    print("판정 합계: " + ", ".join(f"{m} {n}" for m, n in count.items() if n or m in ("합격", "불합격")))
    sys.exit(1 if count["불합격"] else 0)
