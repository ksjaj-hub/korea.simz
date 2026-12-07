"""가상 나라의 달과 실제 달력을 잇는다. 1년 예측은 작년 12월(1번째 달)부터 올해 11월(12번째 달)까지다."""


def when(year, month):
    """month=0은 출발점인 작년 11월. 202003 같은 숫자로 돌려준다."""
    y, m = divmod((year - 1) * 12 + 10 + month, 12)
    return y * 100 + m + 1


def latest(table, date):
    """그날까지 발표된 것 중 가장 최근 값."""
    return table[max(k for k in table if k <= date)]


assert [when(2020, m) for m in (0, 1, 2, 12)] == [201911, 201912, 202001, 202011]
