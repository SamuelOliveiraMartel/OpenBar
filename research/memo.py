"""Produce an offline, research-only memo from a local chart snapshot."""

import argparse
import datetime as dt
import json
import sys

from quality import assess


HYPOTHESIS = 'The most recent completed candle closes above the preceding completed candle.'
BLOCKERS = {
    'identity_mismatch', 'replay_active', 'replay_unknown', 'count_mismatch',
    'state_count_mismatch', 'state_count_unknown', 'no_bars', 'invalid_bar',
    'invalid_timestamp', 'duplicate_timestamp', 'out_of_order', 'future_timestamp',
    'invalid_price', 'invalid_ohlc', 'invalid_volume', 'latest_indeterminate',
}


def memo(snapshot, received_at):
    report = assess(snapshot, received_at)
    flags = report['flags']
    codes = {flag['code'] for flag in flags}
    result = {
        'purpose': 'research_only',
        'hypothesis': HYPOTHESIS,
        'quality_report': report,
        'observed_chart_facts': [],
        'interpretation': 'The hypothesis has not been established.',
        'evidence_for': [],
        'evidence_against': [],
        'invalidation': 'A verified most recent completed close at or below the preceding completed close would invalidate this hypothesis for this snapshot.',
        'missing_data_or_validation': [
            'Independently verify source, freshness, quote delay and adjustment conventions.',
            'Verify candle completion and chart identity across the separate calls, using authoritative data and an appropriate exchange calendar.',
            'Validate the observation on independently verified data; two closes do not establish a persistent pattern.',
        ],
        'outcome': 'insufficient evidence',
    }
    if codes & BLOCKERS:
        result['missing_data_or_validation'].append('Resolve the replay, identity, count, timestamp or candle quality findings in the quality report before comparing closes.')
        return result
    bars = snapshot['bars']['bars']
    # The quality report cannot verify completion, so its newest candle is excluded.
    if len(bars) < 3:
        result['missing_data_or_validation'].append('Obtain at least two earlier candles in addition to the excluded newest candle.')
        return result
    previous, latest = bars[-3], bars[-2]
    result['observed_chart_facts'] = [
        {'index': len(bars) - 3, 'open_time_ms': previous['t'], 'close': previous['c']},
        {'index': len(bars) - 2, 'open_time_ms': latest['t'], 'close': latest['c']},
    ]
    if latest['c'] > previous['c']:
        result['evidence_for'].append('The later included close is above the preceding included close in the snapshot.')
        result['interpretation'] = 'The observed comparison is consistent with the hypothesis, subject to the unresolved limitations.'
        result['outcome'] = 'investigate further'
    else:
        result['evidence_against'].append('The later included close is at or below the preceding included close in the snapshot.')
        result['interpretation'] = 'The observed comparison is inconsistent with the hypothesis, subject to the unresolved limitations.'
        result['outcome'] = 'wait'
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot', nargs='?', default='-', help='JSON snapshot file; - reads stdin')
    args = parser.parse_args()
    try:
        if args.snapshot == '-':
            snapshot = json.load(sys.stdin)
        else:
            with open(args.snapshot, encoding='utf-8-sig') as stream:
                snapshot = json.load(stream)
        result = memo(snapshot, dt.datetime.now(dt.timezone.utc))
    except (ValueError, OSError) as err:
        print(f'Invalid snapshot: {err}', file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
