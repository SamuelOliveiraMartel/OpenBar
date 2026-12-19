"""Evaluate the fixed Task 1 hypothesis on independently verified local data."""
import argparse
import datetime as dt
import json
import math
import sys

PERIODS = {'development': ('2020-01-02', '2022-12-30'),
           'test': ('2023-01-03', '2024-12-31')}
COSTS = (0, 10, 25)
ATTESTATION_FIELDS = ('dataset', 'license', 'adjustments', 'candle_finality',
                      'complete_exchange_session_calendar')


def valid_price(value):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    try:
        return math.isfinite(value) and value > 0
    except OverflowError:
        return False


def prepare(data):
    if not isinstance(data, dict) or not isinstance(data.get('sessions'), list) or not isinstance(data.get('candles'), list):
        raise ValueError('Expected sessions and candles arrays')
    metadata = data.get('provenance')
    required = ('instrument', 'source', 'license', 'adjustments', 'calendar', 'verification')
    if not isinstance(metadata, dict) or any(not isinstance(metadata.get(k), str) or not metadata[k].strip() for k in required):
        raise ValueError('Document instrument, source, license, adjustments, calendar, and verification')
    if metadata['instrument'] != 'SPY':
        raise ValueError('Task 1 is restricted to SPY')
    sessions, rows = data['sessions'], data['candles']
    if len(sessions) != len(rows) or not sessions:
        raise ValueError('Every calendar session must have exactly one candle')
    for i, day in enumerate(sessions):
        try:
            if not isinstance(day, str) or dt.date.fromisoformat(day).isoformat() != day:
                raise ValueError()
        except ValueError:
            raise ValueError('Sessions must use ISO dates') from None
        if i and day <= sessions[i - 1]:
            raise ValueError('Sessions must be strictly increasing')
        row = rows[i]
        if not isinstance(row, dict) or row.get('date') != day or row.get('complete') is not True:
            raise ValueError('Each session needs a matching, completed candle')
        prices = [row.get(k) for k in ('open', 'high', 'low', 'close')]
        if not all(valid_price(p) for p in prices):
            raise ValueError('OHLC prices must be finite and positive')
        o, h, l, c = prices
        if h < max(o, l, c) or l > min(o, h, c):
            raise ValueError('Invalid OHLC relationship')
    if sessions[0] != '2019-12-30' or sessions[-1] != '2024-12-31':
        raise ValueError('Calendar must cover exactly 2019-12-30 through 2024-12-31')
    for start, end in PERIODS.values():
        if start not in sessions or end not in sessions or sessions.index(start) < 2:
            raise ValueError('Period endpoints and two preceding sessions are required')
    return sessions, rows


def period_result(sessions, rows, start, end, bps):
    first, last = sessions.index(start), sessions.index(end)
    fee = bps / 10000
    equity, peak, drawdown, signals = 1.0, 1.0, 0.0, 0
    for i in range(first, last + 1):
        if rows[i - 1]['close'] > rows[i - 2]['close']:
            signals += 1
            equity *= (1 - fee) * (rows[i]['close'] / rows[i]['open']) * (1 - fee)
        peak = max(peak, equity)
        drawdown = min(drawdown, equity / peak - 1)
    benchmark = (1 - fee) * rows[last]['close'] / rows[first]['open'] * (1 - fee)
    # Benchmark marks its open position at each close and pays its exit cost on the last day.
    benchmark_peak, benchmark_dd = 1.0, 0.0
    for i in range(first, last + 1):
        value = (1 - fee) * rows[i]['close'] / rows[first]['open']
        if i == last:
            value *= 1 - fee
        benchmark_peak = max(benchmark_peak, value)
        benchmark_dd = min(benchmark_dd, value / benchmark_peak - 1)
    return {'sessions': last - first + 1, 'signals': signals,
            'strategy_return': equity - 1, 'benchmark_return': benchmark - 1,
            'strategy_max_drawdown': drawdown, 'benchmark_max_drawdown': benchmark_dd}


def evaluate(data):
    attestation = data.get('human_attestation') if isinstance(data, dict) else None
    if not isinstance(attestation, dict) or not all(attestation.get(field) is True for field in ATTESTATION_FIELDS):
        return {'purpose': 'research_only', 'outcome': 'insufficient data',
                'periods': None, 'evidence_for': [], 'evidence_against': [],
                'limitations': ['Human attestation of every required verification is missing or unrecognized.',
                                'The evaluator cannot independently verify the attestation.']}
    sessions, rows = prepare(data)
    periods = {name: {str(cost): period_result(sessions, rows, start, end, cost)
                      for cost in COSTS}
               for name, (start, end) in PERIODS.items()}
    test = periods['test']['10']
    if test['signals'] < 100:
        outcome = 'insufficient evidence'
    elif test['strategy_return'] > 0 and test['strategy_return'] > test['benchmark_return']:
        outcome = 'consistent with hypothesis'
    else:
        outcome = 'evidence against hypothesis'
    return {'purpose': 'research_only', 'outcome': outcome, 'periods': periods,
            'evidence_for': (['Positive test return after base costs.'] if test['signals'] >= 100 and test['strategy_return'] > 0 else []) +
                            (['Test return exceeds the benchmark.'] if test['signals'] >= 100 and test['strategy_return'] > test['benchmark_return'] else []),
            'evidence_against': (['Test return is not positive after base costs.'] if test['signals'] >= 100 and test['strategy_return'] <= 0 else []) +
                                (['Test return does not exceed the benchmark.'] if test['signals'] >= 100 and test['strategy_return'] <= test['benchmark_return'] else []),
            'limitations': ['Human attestation and provenance are not independently verified by the evaluator.',
                            'Daily-close drawdown excludes intraday losses. Modeled fills, costs, taxes and liquidity may differ from reality.',
                            'One fixed historical comparison is descriptive and does not establish a future edge.']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', help='Local JSON file with independently verified data')
    args = parser.parse_args()
    try:
        with open(args.input, encoding='utf-8-sig') as stream:
            result = evaluate(json.load(stream))
        print(json.dumps(result, indent=2, allow_nan=False))
    except (OSError, ValueError, OverflowError) as err:
        print(f'Cannot evaluate: {err}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
