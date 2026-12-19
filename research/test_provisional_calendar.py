import unittest

from provisional_calendar import sessions
from check_calendar import check
from test_task1 import candle, fixture


class ProvisionalCalendarTests(unittest.TestCase):
    def test_scheduled_closures_and_early_closes(self):
        dates = sessions()
        self.assertEqual((dates[0], dates[-1]), ('2019-12-30', '2024-12-31'))
        for date in ('2020-07-03', '2021-12-24', '2022-06-20', '2023-06-19', '2024-06-19'):
            self.assertNotIn(date, dates)
        for date in ('2021-06-18', '2021-12-31', '2023-07-03', '2024-12-24', '2023-06-01'):
            self.assertIn(date, dates)

    def test_missing_provisional_session_is_detected(self):
        calendar = sessions()
        data = fixture()
        data['sessions'] = [date for date in calendar if date != '2023-06-01']
        data['candles'] = [candle(day, 100, 100) for day in data['sessions']]
        self.assertEqual(check(data, calendar)['missing_sessions'], ['2023-06-01'])


if __name__ == '__main__':
    unittest.main()
