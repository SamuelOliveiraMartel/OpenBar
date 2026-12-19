"""Generate a provisional Task 1 calendar from published NYSE holiday schedules.

This calendar has not been independently verified for exceptional closures.
It must not be used as evidence of complete sessions or human attestation.
"""
import datetime as dt
import json
import sys

# Full-day weekday holidays from NYSE Group schedules, not early closes.
# Sources and outstanding checks: research/DATA_SOURCES.md.
HOLIDAYS = frozenset('''
2020-01-01 2020-01-20 2020-02-17 2020-04-10 2020-05-25
2020-07-03 2020-09-07 2020-11-26 2020-12-25
2021-01-01 2021-01-18 2021-02-15 2021-04-02 2021-05-31
2021-07-05 2021-09-06 2021-11-25 2021-12-24
2022-01-17 2022-02-21 2022-04-15 2022-05-30 2022-06-20
2022-07-04 2022-09-05 2022-11-24 2022-12-26
2023-01-02 2023-01-16 2023-02-20 2023-04-07 2023-05-29
2023-06-19 2023-07-04 2023-09-04 2023-11-23 2023-12-25
2024-01-01 2024-01-15 2024-02-19 2024-03-29 2024-05-27
2024-06-19 2024-07-04 2024-09-02 2024-11-28 2024-12-25
'''.split())


def sessions():
    start, end = dt.date(2019, 12, 30), dt.date(2024, 12, 31)
    return [(start + dt.timedelta(days=i)).isoformat()
            for i in range((end - start).days + 1)
            if (start + dt.timedelta(days=i)).weekday() < 5
            and (start + dt.timedelta(days=i)).isoformat() not in HOLIDAYS]


if __name__ == '__main__':
    print('Provisional only: independently verify exceptional closures and completeness.', file=sys.stderr)
    print(json.dumps(sessions(), indent=2))
