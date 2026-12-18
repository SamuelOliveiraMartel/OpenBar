import json
import pathlib
import subprocess
import sys
import unittest

SCRIPT = pathlib.Path(__file__).with_name('quality.py')


def sample():
    return {'state': {'symbol': 'TSX:TQGD', 'interval': '1h', 'barCount': 10}, 'bars': {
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
