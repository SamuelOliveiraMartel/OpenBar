"""Compare Task 1 input with a separately sourced session calendar offline."""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import sys

from task1 import prepare


def check(data, calendar):
    if not isinstance(calendar, list) or not calendar:
        raise ValueError('Reference calendar must be a nonempty JSON array')
    for i, day in enumerate(calendar):
        try:
            if not isinstance(day, str) or dt.date.fromisoformat(day).isoformat() != day:
                raise ValueError()
        except ValueError:
            raise ValueError('Reference sessions must use ISO dates') from None
        if i and day <= calendar[i - 1]:
            raise ValueError('Reference sessions must be strictly increasing')
    if calendar[0] != '2019-12-30' or calendar[-1] != '2024-12-31':
        raise ValueError('Reference calendar must cover exactly 2019-12-30 through 2024-12-31')
    sessions, _ = prepare(data)
    missing = sorted(set(calendar) - set(sessions))
    extra = sorted(set(sessions) - set(calendar))
    return {'match': not missing and not extra, 'missing_sessions': missing,
            'extra_sessions': extra,
            'limitation': 'Matching files do not establish calendar completeness, independence, data quality, or license rights.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', help='Task 1 input JSON file')
    parser.add_argument('calendar', help='Separately sourced reference calendar JSON array')
    args = parser.parse_args()
    try:
        input_bytes = Path(args.input).read_bytes()
        calendar_bytes = Path(args.calendar).read_bytes()
        data = json.loads(input_bytes)
        calendar = json.loads(calendar_bytes)
        result = check(data, calendar)
        result['input_sha256'] = hashlib.sha256(input_bytes).hexdigest()
        result['calendar_sha256'] = hashlib.sha256(calendar_bytes).hexdigest()
        print(json.dumps(result, indent=2))
        return 0 if result['match'] else 1
    except (OSError, ValueError) as err:
        print(f'Cannot check calendar: {err}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
