import copy
import hashlib
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

from check_calendar import check
from test_task1 import positive_fixture


class CalendarCheckTests(unittest.TestCase):
    def setUp(self):
        # Synthetic weekdays are not an exchange calendar.
        self.data = positive_fixture()
        self.calendar = self.data['sessions'].copy()

    def test_matching_synthetic_files(self):
        self.assertTrue(check(self.data, self.calendar)['match'])

    def test_session_missing_from_both_input_arrays_is_detected(self):
        index = self.data['sessions'].index('2023-06-01')
        self.data['sessions'].pop(index)
        self.data['candles'].pop(index)
        result = check(self.data, self.calendar)
        self.assertFalse(result['match'])
        self.assertEqual(result['missing_sessions'], ['2023-06-01'])

    def test_extra_session_is_detected(self):
        self.calendar.remove('2023-06-01')
        self.assertEqual(check(self.data, self.calendar)['extra_sessions'], ['2023-06-01'])

    def test_invalid_reference_and_candle_are_rejected(self):
        for calendar in ([], self.calendar[:-1], self.calendar + [self.calendar[-1]],
                         self.calendar[:3] + ['bad'] + self.calendar[4:]):
            with self.subTest(calendar_length=len(calendar)), self.assertRaises(ValueError):
                check(self.data, calendar)
        bad = copy.deepcopy(self.data)
        bad['candles'][3]['complete'] = False
        with self.assertRaises(ValueError):
            check(bad, self.calendar)

    def test_command_rejects_integer_outside_float_range(self):
        self.data['candles'][0]['open'] = 10 ** 400
        with tempfile.TemporaryDirectory() as directory:
            data_path = pathlib.Path(directory) / 'input.json'
            calendar_path = pathlib.Path(directory) / 'calendar.json'
            data_path.write_text(json.dumps(self.data), encoding='utf-8')
            calendar_path.write_text(json.dumps(self.calendar), encoding='utf-8')
            result = subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name('check_calendar.py')),
                                     str(data_path), str(calendar_path)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn('OHLC prices must be finite and positive', result.stderr)
        self.assertEqual(result.stdout, '')

    def test_command_returns_failure_for_missing_session(self):
        index = self.data['sessions'].index('2023-06-01')
        self.data['sessions'].pop(index)
        self.data['candles'].pop(index)
        with tempfile.TemporaryDirectory() as directory:
            data_path = pathlib.Path(directory) / 'input.json'
            calendar_path = pathlib.Path(directory) / 'calendar.json'
            data_path.write_text(json.dumps(self.data), encoding='utf-8')
            calendar_path.write_text(json.dumps(self.calendar), encoding='utf-8')
            result = subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name('check_calendar.py')),
                                     str(data_path), str(calendar_path)], capture_output=True, text=True)
            expected_input = hashlib.sha256(data_path.read_bytes()).hexdigest()
            expected_calendar = hashlib.sha256(calendar_path.read_bytes()).hexdigest()
        self.assertEqual(result.returncode, 1)
        report = json.loads(result.stdout)
        self.assertEqual(report['missing_sessions'], ['2023-06-01'])
        self.assertEqual(report['input_sha256'], expected_input)
        self.assertEqual(report['calendar_sha256'], expected_calendar)


if __name__ == '__main__':
    unittest.main()
