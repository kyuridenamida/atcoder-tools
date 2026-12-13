import subprocess
import unittest
from unittest.mock import mock_open, patch

from atcodertools.executils.run_program import ExecStatus, run_program


class TestRunProgramClock(unittest.TestCase):
    def test_elapsed_time_ignores_wall_clock_adjustments(self):
        for wall_jump in (-60, 60):
            with self.subTest(wall_jump=wall_jump):
                process = subprocess.CompletedProcess(
                    ['program'], 0, 'answer\n', '')
                with patch('atcodertools.executils.run_program.time.time', side_effect=[1000, 1000 + wall_jump]), \
                        patch('atcodertools.executils.run_program.time.monotonic', side_effect=[40, 40.125]), \
                        patch('atcodertools.executils.run_program.open', mock_open(read_data='1\n')), \
                        patch('atcodertools.executils.run_program.subprocess.run', return_value=process) as execute:
                    result = run_program(
                        'program', 'input.txt', 3, ['--flag'], 'work')
                self.assertEqual(ExecStatus.NORMAL, result.status)
                self.assertEqual(125, result.elapsed_ms)
                self.assertEqual('answer\n', result.output)
                self.assertEqual('', result.stderr)
                self.assertEqual(['program', '--flag'],
                                 execute.call_args.args[0])
                self.assertEqual(3, execute.call_args.kwargs['timeout'])
                self.assertEqual('work', execute.call_args.kwargs['cwd'])

    def test_runtime_error_keeps_its_output_and_elapsed_time(self):
        process = subprocess.CompletedProcess(
            ['program'], 1, 'partial\n', 'error\n')
        with patch('atcodertools.executils.run_program.time.time', side_effect=[1000, 1000.125]), \
                patch('atcodertools.executils.run_program.time.monotonic', side_effect=[40, 40.125]), \
                patch('atcodertools.executils.run_program.open', mock_open(read_data='1\n')), \
                patch('atcodertools.executils.run_program.subprocess.run', return_value=process):
            result = run_program('program', 'input.txt', 3)
        self.assertEqual(ExecStatus.RE, result.status)
        self.assertEqual(125, result.elapsed_ms)
        self.assertEqual('partial\n', result.output)
        self.assertEqual('error\n', result.stderr)

    def test_timeout_keeps_its_status_and_partial_output(self):
        timeout = subprocess.TimeoutExpired(
            ['program'], 3, output='partial\n', stderr='error\n')
        with patch('atcodertools.executils.run_program.time.time', return_value=1000), \
                patch('atcodertools.executils.run_program.time.monotonic', return_value=40), \
                patch('atcodertools.executils.run_program.open', mock_open(read_data='1\n')), \
                patch('atcodertools.executils.run_program.subprocess.run', side_effect=timeout) as execute:
            result = run_program('program', 'input.txt', 3)
        self.assertEqual(ExecStatus.TLE, result.status)
        self.assertIsNone(result.elapsed_ms)
        self.assertEqual('partial\n', result.output)
        self.assertEqual('error\n', result.stderr)
        self.assertEqual(3, execute.call_args.kwargs['timeout'])


if __name__ == '__main__':
    unittest.main()
