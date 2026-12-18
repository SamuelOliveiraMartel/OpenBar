import json
import pathlib
import subprocess
import sys
import unittest

SCRIPT = pathlib.Path(__file__).with_name('quality.py')


def sample():
    return {'state': {'symbol': 'TSX:TQGD', 'interval': '1h', 'barCount': 10, 'replayActive': False}, 'bars': {
        'symbol': 'TSX:TQGD', 'interval': '1h', 'count': 2,
        'bars': [{'t': 1700000000000, 'o': 25.95, 'h': 25.97, 'l': 25.93, 'c': 25.96, 'v': 0},
                 {'t': 1700003600000, 'o': 26.0, 'h': 26.1, 'l': 25.9, 'c': 26.0, 'v': 100}]}}


def run(snapshot):
    return subprocess.run([sys.executable, str(SCRIPT)], input=snapshot, text=True, capture_output=True)


class QualityTests(unittest.TestCase):
    def report(self, snapshot):
        result = run(json.dumps(snapshot))
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_snapshot_consistency(self):
        report = self.report(sample())
        self.assertEqual(report['snapshot_consistency'], 'unverified')
        self.assertIn('could have observed different charts', report['snapshot_consistency_note'])
        for field in ('symbol', 'interval'):
            data = sample()
            data['bars'][field] = 'different'
            report = self.report(data)
            self.assertEqual(report['snapshot_consistency'], 'inconsistent')
            self.assertIn(field, [f['field'] for f in report['flags'] if f['code'] == 'identity_mismatch'])
        for change, expected in ((('bars', 'count', 3), 'count_mismatch'),
                                 (('state', 'barCount', 1), 'state_count_mismatch')):
            data = sample()
            data[change[0]][change[1]] = change[2]
            report = self.report(data)
            self.assertEqual(report['snapshot_consistency'], 'inconsistent')
            self.assertIn(expected, {f['code'] for f in report['flags']})
        data = sample()
        del data['state']['barCount']
        report = self.report(data)
        self.assertEqual(report['snapshot_consistency'], 'unverified')
        self.assertIn('state_count_unknown', {f['code'] for f in report['flags']})
        for section, key, value in (('bars', 'count', 'bad'), ('state', 'symbol', None)):
            data = sample()
            data[section][key] = value
            self.assertEqual(self.report(data)['snapshot_consistency'], 'unverified')

    def test_replay_status(self):
        for value, expected in ((True, 'replay_active'), (False, None),
                                (None, 'replay_unknown'), ('false', 'replay_unknown'),
                                (0, 'replay_unknown')):
            with self.subTest(value=value):
                data = sample()
                data['state']['replayActive'] = value
                codes = {f['code'] for f in self.report(data)['flags']}
                self.assertEqual(codes & {'replay_active', 'replay_unknown'}, {expected} if expected else set())
        data = sample()
        del data['state']['replayActive']
        self.assertIn('replay_unknown', {f['code'] for f in self.report(data)['flags']})

    def test_identity_is_reported_only_when_both_fields_match(self):
        report = self.report(sample())
        self.assertEqual((report['symbol'], report['interval']), ('TSX:TQGD', '1h'))
        for field in ('symbol', 'interval'):
            with self.subTest(field=field):
                data = sample()
                data['bars'][field] = 'different'
                report = self.report(data)
                self.assertIsNone(report['symbol'])
                self.assertIsNone(report['interval'])
                self.assertIn(field, [f['field'] for f in report['flags'] if f['code'] == 'identity_mismatch'])

    def test_zero_volume_unknowns_and_latest(self):
        report = self.report(sample())
        flags = report['flags']
        codes = {f['code'] for f in flags}
        self.assertTrue({'zero_volume', 'source_unknown', 'freshness_unknown', 'delay_unknown',
                         'adjustment_unknown', 'completion_unknown', 'latest_excluded'} <= codes)
        self.assertEqual(next(f['index'] for f in flags if f['code'] == 'zero_volume'), 0)
        self.assertEqual(next(f['index'] for f in flags if f['code'] == 'latest_excluded'), 1)
        self.assertFalse(report['usable_data_certified'])
        self.assertTrue(all(f['meaning'] for f in flags))
        self.assertNotIn('eligible_count', report)

    def test_mismatch_duplicate_and_invalid_data(self):
        data = sample()
        data['state'].update(symbol='US:AAPL', barCount=1)
        data['bars']['count'] = 4
        data['bars']['bars'][1] = {'t': data['bars']['bars'][0]['t'], 'o': 10, 'h': 8, 'l': 9, 'c': 10}
        codes = {f['code'] for f in self.report(data)['flags']}
        self.assertTrue({'identity_mismatch', 'count_mismatch', 'state_count_mismatch', 'duplicate_timestamp',
                         'invalid_ohlc', 'missing_volume', 'latest_indeterminate'} <= codes)
        self.assertNotIn('latest_excluded', codes)

    def test_malformed_values_and_order(self):
        data = sample()
        data['bars']['bars'] += [
            {'t': 1, 'o': True, 'h': 1, 'l': 1, 'c': 1, 'v': -1},
            {'t': False, 'o': 1, 'h': 1, 'l': 1, 'c': 1, 'v': 'bad'},
            None,
            {'t': 999999999999999999999, 'o': 1, 'h': 1, 'l': 1, 'c': 1, 'v': None},
        ]
        data['bars']['count'] = 6
        codes = {f['code'] for f in self.report(data)['flags']}
        self.assertTrue({'out_of_order', 'invalid_timestamp', 'invalid_bar', 'invalid_price',
                         'invalid_volume', 'missing_volume', 'future_timestamp', 'latest_indeterminate'} <= codes)

    def test_empty_and_missing_state_count(self):
        data = sample()
        data['bars'].update(bars=[], count=0)
        del data['state']['barCount']
        codes = {f['code'] for f in self.report(data)['flags']}
        self.assertTrue({'no_bars', 'state_count_unknown'} <= codes)

    def test_invalid_json_and_shape_fail(self):
        for value in ('{', '[]', '{"state": {}, "bars": {}}'):
            result = run(value)
            self.assertEqual(result.returncode, 2)
            self.assertIn('Invalid snapshot:', result.stderr)
            self.assertEqual(result.stdout, '')


if __name__ == '__main__':
    unittest.main()
