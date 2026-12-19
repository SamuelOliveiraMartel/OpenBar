import copy
import datetime as dt
import unittest

from task1 import evaluate, period_result


def candle(day, opening, close, complete=True):
    return {'date': day, 'open': opening, 'high': max(opening, close),
            'low': min(opening, close), 'close': close, 'complete': complete}


def fixture():
    # Deliberately sparse synthetic calendar, never historical evidence.
    days = ['2019-12-30', '2019-12-31', '2020-01-02', '2022-12-30',
            '2023-01-03', '2024-12-31']
    rows = [candle(day, 100, close) for day, close in zip(days, [100, 110, 120, 90, 80, 100])]
    return {'sessions': days, 'candles': rows, 'provenance': {
        'instrument': 'SPY', 'source': 'synthetic', 'license': 'synthetic',
        'adjustments': 'synthetic', 'calendar': 'synthetic', 'verification': 'synthetic'},
        'human_attestation': {key: True for key in ATTESTATION_FIELDS}}


ATTESTATION_FIELDS = ('dataset', 'license', 'adjustments', 'candle_finality',
                      'complete_exchange_session_calendar')


def positive_fixture():
    # Synthetic weekdays include holidays and are not a verified calendar.
    start, end = dt.date(2019, 12, 30), dt.date(2024, 12, 31)
    days = [(start + dt.timedelta(days=i)).isoformat()
            for i in range((end - start).days + 1)
            if (start + dt.timedelta(days=i)).weekday() < 5]
    data = fixture()
    data['sessions'] = days
    data['candles'] = [candle(day, (100 + i * .01) * .99, 100 + i * .01)
                       for i, day in enumerate(days)]
    return data


class Task1Tests(unittest.TestCase):
    def test_unverified_positive_fixture_never_reports_performance(self):
        data = positive_fixture()
        for field in ATTESTATION_FIELDS:
            for value in (None, False, 'true', 1):
                with self.subTest(field=field, value=value):
                    candidate = copy.deepcopy(data)
                    candidate['human_attestation'][field] = value
                    result = evaluate(candidate)
                    self.assertEqual(result['outcome'], 'insufficient data')
                    self.assertIsNone(result['periods'])
                    self.assertEqual(result['evidence_for'], [])
                    self.assertEqual(result['evidence_against'], [])
        for field in ATTESTATION_FIELDS:
            candidate = copy.deepcopy(data)
            del candidate['human_attestation'][field]
            self.assertEqual(evaluate(candidate)['outcome'], 'insufficient data')
        for value in (None, False, 'verified', {}):
            with self.subTest(attestation=value):
                candidate = copy.deepcopy(data)
                candidate['human_attestation'] = value
                self.assertEqual(evaluate(candidate)['outcome'], 'insufficient data')
        del data['human_attestation']
        self.assertEqual(evaluate(data)['outcome'], 'insufficient data')

    def test_incomplete_calendar_requires_explicit_attestation(self):
        data = positive_fixture()
        index = data['sessions'].index('2023-06-01')
        data['sessions'].pop(index)
        data['candles'].pop(index)
        data['human_attestation']['complete_exchange_session_calendar'] = False
        result = evaluate(data)
        self.assertEqual(result['outcome'], 'insufficient data')
        self.assertIsNone(result['periods'])
        # A missing row against the supplied calendar is invalid even if attested.
        data = positive_fixture()
        data['candles'].pop(index)
        with self.assertRaises(ValueError):
            evaluate(data)

    def test_attested_positive_fixture_can_be_evaluated(self):
        result = evaluate(positive_fixture())
        self.assertEqual(result['outcome'], 'consistent with hypothesis')
        self.assertGreaterEqual(result['periods']['test']['10']['signals'], 100)
        self.assertGreater(result['periods']['test']['10']['strategy_return'],
                           result['periods']['test']['10']['benchmark_return'])

    def test_signal_uses_prior_closes_and_exits_same_day(self):
        data = fixture()
        rows, sessions = data['candles'], data['sessions']
        result = period_result(sessions, rows, '2020-01-02', '2022-12-30', 0)
        # Two signals: 110 > 100 and 120 > 110; returns 20% then -10%.
        self.assertEqual(result['signals'], 2)
        self.assertAlmostEqual(result['strategy_return'], 0.08)
        self.assertAlmostEqual(result['strategy_max_drawdown'], -0.1)
        # Changing a later close cannot change the earlier signal or fill.
        rows[3] = candle(sessions[3], 100, 1000)
        one = period_result(sessions, rows, '2020-01-02', '2020-01-02', 0)
        self.assertAlmostEqual(one['strategy_return'], 0.2)

    def test_equal_close_stays_in_cash(self):
        data = fixture()
        data['candles'][1] = candle('2019-12-31', 100, 100)
        result = period_result(data['sessions'], data['candles'], '2020-01-02', '2020-01-02', 0)
        self.assertEqual(result['signals'], 0)
        self.assertEqual(result['strategy_return'], 0)

    def test_costs_and_benchmark(self):
        data = fixture()
        result = period_result(data['sessions'], data['candles'], '2020-01-02', '2022-12-30', 10)
        self.assertAlmostEqual(result['strategy_return'], 1.2 * .9 * .999**4 - 1)
        self.assertAlmostEqual(result['benchmark_return'], .9 * .999**2 - 1)
        self.assertLess(result['strategy_return'], period_result(data['sessions'], data['candles'], '2020-01-02', '2022-12-30', 0)['strategy_return'])

    def test_reject_missing_incomplete_and_invalid(self):
        original = fixture()
        variants = []
        missing = copy.deepcopy(original); missing['candles'].pop(2); variants.append(missing)
        incomplete = copy.deepcopy(original); incomplete['candles'][2]['complete'] = False; variants.append(incomplete)
        unknown = copy.deepcopy(original); unknown['candles'][2]['close'] = None; variants.append(unknown)
        invalid = copy.deepcopy(original); invalid['candles'][2]['high'] = 1; variants.append(invalid)
        duplicate = copy.deepcopy(original); duplicate['sessions'][2] = duplicate['sessions'][1]; variants.append(duplicate)
        for data in variants:
            with self.subTest(data=data), self.assertRaises(ValueError):
                evaluate(data)

    def test_insufficient_signals_and_sensitivity(self):
        result = evaluate(fixture())
        self.assertEqual(result['outcome'], 'insufficient evidence')
        self.assertEqual(set(result['periods']['test']), {'0', '10', '25'})
        self.assertEqual(result['periods']['test']['10']['sessions'], 2)


if __name__ == '__main__':
    unittest.main()
