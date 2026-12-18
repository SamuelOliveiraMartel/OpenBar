import datetime as dt
import unittest

from memo import memo
from test_quality import sample


class MemoTests(unittest.TestCase):
    def setUp(self):
        self.data = sample()
        self.data['bars']['bars'].append({'t': 1700007200000, 'o': 1, 'h': 1, 'l': 1, 'c': 1, 'v': 1})
        self.data['bars']['count'] = 3
        self.now = dt.datetime(2024, 1, 1, tzinfo=dt.timezone.utc)

    def test_support_and_excluded_latest(self):
        result = memo(self.data, self.now)
        self.assertEqual(result['outcome'], 'investigate further')
        self.assertEqual([f['close'] for f in result['observed_chart_facts']], [25.96, 26.0])
        self.assertTrue(result['evidence_for'])
        self.assertFalse(result['evidence_against'])
        self.assertFalse(result['quality_report']['usable_data_certified'])
        self.assertIn('freshness', ' '.join(result['missing_data_or_validation']))

    def test_against_including_equal_close(self):
        for close in (25.96, 25.95):
            self.data['bars']['bars'][1].update(o=close, h=close, l=close, c=close)
            result = memo(self.data, self.now)
            self.assertEqual(result['outcome'], 'wait')
            self.assertTrue(result['evidence_against'])
            self.assertFalse(result['evidence_for'])
            self.assertIn('at or below', result['invalidation'])

    def test_unsafe_snapshots_are_not_interpreted(self):
        for change in ('replay', 'unknown_replay', 'identity', 'malformed', 'order', 'count'):
            with self.subTest(change=change):
                data = sample()
                data['bars']['bars'].append(dict(data['bars']['bars'][-1], t=1700007200000))
                data['bars']['count'] = 3
                if change == 'replay': data['state']['replayActive'] = True
                if change == 'unknown_replay': del data['state']['replayActive']
                if change == 'identity': data['bars']['symbol'] = 'other'
                if change == 'malformed': data['bars']['bars'][0]['h'] = 1
                if change == 'order': data['bars']['bars'][2]['t'] = 1
                if change == 'count': data['bars']['count'] = 4
                result = memo(data, self.now)
                self.assertEqual(result['outcome'], 'insufficient evidence')
                self.assertFalse(result['observed_chart_facts'])
                self.assertFalse(result['evidence_for'])
                self.assertFalse(result['evidence_against'])

    def test_too_few_candles(self):
        result = memo(sample(), self.now)
        self.assertEqual(result['outcome'], 'insufficient evidence')
        self.assertFalse(result['observed_chart_facts'])


if __name__ == '__main__':
    unittest.main()
