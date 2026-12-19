import copy
import unittest

from task1 import evaluate, period_result, prepare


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
        'adjustments': 'synthetic', 'calendar': 'synthetic', 'verification': 'synthetic'}}


class Task1Tests(unittest.TestCase):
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
                prepare(data)

    def test_insufficient_signals_and_sensitivity(self):
        result = evaluate(fixture())
        self.assertEqual(result['outcome'], 'insufficient evidence')
        self.assertEqual(set(result['periods']['test']), {'0', '10', '25'})
        self.assertEqual(result['periods']['test']['10']['sessions'], 2)


if __name__ == '__main__':
    unittest.main()
