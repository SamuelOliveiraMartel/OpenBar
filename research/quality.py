"""Inspect a local OpenBar MCP snapshot for chart-data quality concerns."""

import argparse
import datetime as dt
import json
import math
import sys


MESSAGES = {
    'identity_mismatch': 'State and bars do not identify the same nonempty market and interval; the snapshot cannot be associated reliably.',
    'replay_active': 'Bar Replay is active; these historical bars must not be mistaken for the current chart.',
    'replay_unknown': 'Bar Replay status is missing or invalid; the snapshot may contain historical replay data.',
    'count_mismatch': 'The returned count does not match the number of bars.',
    'state_count_mismatch': 'The chart state reports fewer bars than were returned; the chart may have changed between calls.',
    'state_count_unknown': 'The chart state does not provide a valid bar count, so its consistency cannot be checked.',
    'no_bars': 'No candles were returned for inspection.',
    'invalid_bar': 'This candle is not an object and cannot be inspected.',
    'invalid_timestamp': 'The candle open time must be a positive integer Unix timestamp in milliseconds.',
    'duplicate_timestamp': 'More than one candle has this open time; the observations are ambiguous.',
    'out_of_order': 'Candle open times are not strictly increasing as the API promises.',
    'future_timestamp': 'The candle opens after the report time; check the clock and timestamp.',
    'invalid_price': 'OHLC values must be finite positive numbers.',
    'invalid_ohlc': 'The high and low do not enclose the open and close.',
    'missing_volume': 'Volume is absent or null; trading activity cannot be assessed.',
    'invalid_volume': 'Volume must be a finite nonnegative number.',
    'zero_volume': 'Reported volume is zero; this may reflect no activity or missing provider data, and its cause is unknown.',
    'source_unknown': 'The MCP snapshot does not verify the upstream data source.',
    'freshness_unknown': 'The snapshot does not establish when the provider last updated the data.',
    'delay_unknown': 'Quote delay is unknown; a candle open time does not measure feed delay.',
    'adjustment_unknown': 'The price and volume adjustment conventions are not established.',
    'completion_unknown': 'The snapshot does not establish whether the newest candle has completed.',
    'latest_excluded': 'The newest candle is excluded from historical use because completion is unverified.',
    'latest_indeterminate': 'The newest candle cannot be identified reliably; no candle is designated as completed.',
}


def number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def count(value):
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def assess(snapshot, received_at):
    if not isinstance(snapshot, dict):
        raise ValueError('Snapshot must be an object containing state and bars')
    state, data = snapshot.get('state'), snapshot.get('bars')
    if not isinstance(state, dict) or not isinstance(data, dict) or not isinstance(data.get('bars'), list):
        raise ValueError('Expected objects state and bars, with bars.bars as an array')
    flags = []

    def flag(code, **details):
        flags.append({'code': code, 'meaning': MESSAGES[code], **details})

    identity_matches = True
    inconsistent = False
    for key in ('symbol', 'interval'):
        a, b = state.get(key), data.get(key)
        if not isinstance(a, str) or not a.strip() or not isinstance(b, str) or not b.strip() or a != b:
            flag('identity_mismatch', field=key)
            identity_matches = False
            if isinstance(a, str) and a.strip() and isinstance(b, str) and b.strip() and a != b:
                inconsistent = True
    replay = state.get('replayActive')
    if replay is True:
        flag('replay_active')
    elif replay is not False:
        flag('replay_unknown')
    bars = data['bars']
    if not count(data.get('count')) or data['count'] != len(bars):
        flag('count_mismatch')
        if count(data.get('count')):
            inconsistent = True
    if not count(state.get('barCount')):
        flag('state_count_unknown')
    elif state['barCount'] < len(bars):
        flag('state_count_mismatch')
        inconsistent = True
    if not bars:
        flag('no_bars')
    prior = None
    seen = set()
    reliable_order = True
    for i, bar in enumerate(bars):
        if not isinstance(bar, dict):
            flag('invalid_bar', index=i)
            reliable_order = False
            continue
        timestamp = bar.get('t')
        if not isinstance(timestamp, int) or isinstance(timestamp, bool) or timestamp <= 0:
            flag('invalid_timestamp', index=i)
            reliable_order = False
        else:
            if timestamp in seen:
                flag('duplicate_timestamp', index=i)
                reliable_order = False
            if prior is not None and timestamp < prior:
                flag('out_of_order', index=i)
                reliable_order = False
            if timestamp > int(received_at.timestamp() * 1000):
                flag('future_timestamp', index=i)
            seen.add(timestamp)
            prior = timestamp
        prices = [bar.get(k) for k in ('o', 'h', 'l', 'c')]
        if not all(number(p) and p > 0 for p in prices):
            flag('invalid_price', index=i)
        else:
            o, h, l, c = prices
            if h < max(o, l, c) or l > min(o, h, c):
                flag('invalid_ohlc', index=i)
        volume = bar.get('v')
        if volume is None:
            flag('missing_volume', index=i)
        elif not number(volume) or volume < 0:
            flag('invalid_volume', index=i)
        elif volume == 0:
            flag('zero_volume', index=i)

    for code in ('source_unknown', 'freshness_unknown', 'delay_unknown', 'adjustment_unknown', 'completion_unknown'):
        flag(code)
    if bars:
        if reliable_order:
            flag('latest_excluded', index=len(bars) - 1)
        else:
            flag('latest_indeterminate')
    return {
        'purpose': 'research_only',
        'assessed_at_utc': received_at.isoformat().replace('+00:00', 'Z'),
        'symbol': state['symbol'] if identity_matches else None,
        'interval': state['interval'] if identity_matches else None,
        'snapshot_consistency': 'inconsistent' if inconsistent else 'unverified',
        'snapshot_consistency_note': 'The separate calls could have observed different charts; matching values cannot verify consistency.',
        'observed_count': len(bars),
        'usable_data_certified': False,
        'flags': flags,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot', nargs='?', default='-', help='JSON file with state and bars; - reads stdin')
    args = parser.parse_args()
    try:
        if args.snapshot == '-':
            data = json.load(sys.stdin)
        else:
            with open(args.snapshot, encoding='utf-8-sig') as stream:
                data = json.load(stream)
        result = assess(data, dt.datetime.now(dt.timezone.utc))
    except (ValueError, OSError) as err:
        print(f'Invalid snapshot: {err}', file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
