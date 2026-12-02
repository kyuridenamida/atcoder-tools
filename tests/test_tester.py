import os
import unittest
import shutil
import tempfile
import io
import sys

from colorama import Fore
from unittest.mock import patch, mock_open, MagicMock

from atcodertools.executils.run_program import ExecResult, ExecStatus
from atcodertools.tools import tester
from atcodertools.tools.tester import is_executable_file, TestSummary, build_details_str
from atcodertools.tools.utils import with_color
from atcodertools.common.judgetype import NormalJudge
from atcodertools.common.language import ALL_LANGUAGES
from atcodertools.tools.compiler import compile_main_and_judge_programs
from tests import requires_compilers

RESOURCE_DIR = os.path.abspath(os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "./resources/test_tester/"))


class TestNormalJudge(unittest.TestCase):
    def test_accepts_carriage_return(self):
        judge = NormalJudge()
        for separator in ('\r', '\r\n'):
            with self.subTest(separator=separator):
                self.assertTrue(judge.verify(f'1{separator}2', '1 2'))


class TestTester(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()

    def test_multiple_exec_files(self):
        all_ok = tester.main(
            '', ['-d', os.path.join(RESOURCE_DIR, "test_multiple_exec_files")])
        self.assertTrue(all_ok)

    def test_run_single_test(self):
        test_dir = os.path.join(RESOURCE_DIR, "test_run_single_test")
        self.assertTrue(tester.main('', ['-d', test_dir, "-n", "1"]))
        self.assertFalse(tester.main('', ['-d', test_dir, "-n", "2"]))

    def test_run_single_test_decimal_addition(self):
        test_dir = os.path.join(
            RESOURCE_DIR, "test_run_single_test_decimal_addition")
        self.assertTrue(tester.main(
            '', ['-d', test_dir, "-n", "1", "-v", "0.01", "-j", "absolute_or_relative"]))
        self.assertTrue(tester.main(
            '', ['-d', test_dir, "-n", "2", "-v", "0.01", "--judge-type", "absolute_or_relative"]))
        self.assertTrue(tester.main(
            '', ['-d', test_dir, "-n", "1", "-v", "0.01", "-j", "absolute"]))
        self.assertTrue(tester.main(
            '', ['-d', test_dir, "-n", "2", "-v", "0.01", "-j", "absolute"]))
        self.assertTrue(tester.main(
            '', ['-d', test_dir, "-n", "1", "-v", "0.01", "-j", "relative"]))
        self.assertFalse(tester.main(
            '', ['-d', test_dir, "-n", "2", "-v", "0.01", "-j", "relative"]))

    def test_run_single_test_decimal_multiplication(self):
        test_dir = os.path.join(
            RESOURCE_DIR, "test_run_single_test_decimal_multiplication")
        self.assertTrue(tester.main(
            '', ['-d', test_dir, "-n", "1", "-v", "0.01", "-j", "absolute_or_relative"]))
        self.assertTrue(tester.main(
            '', ['-d', test_dir, "-n", "2", "--error-value", "0.01", "-j", "absolute_or_relative"]))
        self.assertTrue(tester.main(
            '', ['-d', test_dir, "-n", "1", "-v", "0.01", "-j", "absolute"]))
        self.assertFalse(tester.main(
            '', ['-d', test_dir, "-n", "2", "-v", "0.01", "-j", "absolute"]))
        self.assertTrue(tester.main(
            '', ['-d', test_dir, "-n", "1", "-v", "0.01", "-j", "relative"]))
        self.assertTrue(tester.main(
            '', ['-d', test_dir, "-n", "2", "-v", "0.01", "-j", "relative"]))

    @patch('os.access', return_value=True)
    @patch('pathlib.Path.is_file', return_value=True)
    def test_is_executable_file(self, os_mock, is_file_mock):
        self.assertTrue(is_executable_file('a.out'))

    @patch('os.access', return_value=False)
    @patch('pathlib.Path.is_file', return_value=True)
    def test_is_executable_file__not_executable(self, os_mock, is_file_mock):
        self.assertFalse(is_executable_file('a.out'))

    @patch('os.access', return_value=True)
    @patch('pathlib.Path.is_file', return_value=True)
    def test_is_executable_file__source_code(self, os_mock, is_file_mock):
        self.assertFalse(is_executable_file('A.cpp'))

    @patch('os.access', return_value=True)
    @patch('pathlib.Path.is_file', return_value=True)
    def test_is_executable_file__text(self, os_mock, is_file_mock):
        self.assertFalse(is_executable_file('in.txt'))

    @patch('os.access', return_value=True)
    @patch('pathlib.Path.is_file', return_value=False)
    def test_is_executable_file__directory(self, os_mock, is_file_mock):
        self.assertFalse(is_executable_file('directory'))

    @patch("platform.system", return_value="Windows")
    @patch("os.environ.get", return_value=".EXE;.out")
    def test_is_executable_file__windows(self, platform_system_mock, os_environ_get_mock):
        self.assertTrue(is_executable_file("A.eXe"))
        self.assertTrue(is_executable_file("A.out"))
        self.assertFalse(is_executable_file("A.exe.bak"))

    @patch('atcodertools.tools.tester.run_program', return_value=ExecResult(ExecStatus.NORMAL, 'correct', '', 0))
    def test_run_for_samples(self, run_program_mock: MagicMock):
        io_mock = mock_open(read_data='correct')

        with patch('atcodertools.tools.tester.open', io_mock):
            self.assertEqual(TestSummary(1, False), tester.run_for_samples(
                'a.out', [('in_1.txt', 'out_1.txt')], 1))
            self.assertEqual(1, run_program_mock.call_count)

    @patch('atcodertools.tools.tester.build_details_str', return_value='')
    @patch('atcodertools.tools.tester.run_program', return_value=ExecResult(ExecStatus.NORMAL, 'correct', 'stderr', 0))
    def test_run_for_samples__with_stderr(self, run_program_mock: MagicMock, build_details_str_mock: MagicMock):
        io_mock = mock_open(read_data='correct')

        with patch('atcodertools.tools.tester.open', io_mock):
            self.assertEqual(TestSummary(1, True), tester.run_for_samples(
                'a.out', [('in_1.txt', 'out_1.txt')], 1))
            self.assertEqual(1, run_program_mock.call_count)
            self.assertEqual(1, build_details_str_mock.call_count)

    @patch('atcodertools.tools.tester.build_details_str', return_value='')
    @patch('atcodertools.tools.tester.run_program', return_value=ExecResult(ExecStatus.NORMAL, 'wrong', '', 0))
    def test_run_for_samples__wrong_answer(self, run_program_mock: MagicMock, build_details_str_mock: MagicMock):
        io_mock = mock_open(read_data='correct')

        with patch('atcodertools.tools.tester.open', io_mock):
            self.assertEqual(TestSummary(0, False), tester.run_for_samples(
                'a.out', [('in_1.txt', 'out_1.txt')], 1))
            self.assertEqual(1, run_program_mock.call_count)
            self.assertEqual(1, build_details_str_mock.call_count)

    @patch('atcodertools.tools.tester.build_details_str', return_value='')
    @patch('atcodertools.tools.tester.run_program', return_value=ExecResult(ExecStatus.NORMAL, '3 4 5 1 2 \n', '', 0))
    def test_run_for_samples__trailing_space(self, run_program_mock: MagicMock, build_details_str_mock: MagicMock):
        io_mock = mock_open(read_data='3 4 5 1 2\n')

        with patch('atcodertools.tools.tester.open', io_mock):
            self.assertEqual(TestSummary(1, False), tester.run_for_samples(
                'a.out', [('in_1.txt', 'out_1.txt')], 1))

    @patch('atcodertools.tools.tester.build_details_str', return_value='')
    @patch('atcodertools.tools.tester.run_program')
    def test_run_for_samples__atcoder_whitespace(self, run_program_mock: MagicMock, build_details_str_mock: MagicMock):
        for whitespace in (' ', '\t', '\n', ' \t\n'):
            output = f'1{whitespace}2{whitespace}3'
            with self.subTest(whitespace=whitespace):
                run_program_mock.return_value = ExecResult(
                    ExecStatus.NORMAL, output, '', 0)
                io_mock = mock_open(read_data='1 2\n3')
                with patch('atcodertools.tools.tester.open', io_mock):
                    self.assertEqual(TestSummary(1, False), tester.run_for_samples(
                        'a.out', [('in_1.txt', 'out_1.txt')], 1))

    @patch('atcodertools.tools.tester.build_details_str', return_value='')
    @patch('atcodertools.tools.tester.run_program')
    def test_run_for_samples__extra_whitespace(self, run_program_mock: MagicMock, build_details_str_mock: MagicMock):
        for output in (
            ' \t1 2\n3\n',
            '1  \t2\n3\n',
            '1 2\n\n3\n',
            '1 2\n3\n \t\n',
        ):
            with self.subTest(output=output):
                run_program_mock.return_value = ExecResult(
                    ExecStatus.NORMAL, output, '', 0)
                io_mock = mock_open(read_data='1 2\n3\n')
                with patch('atcodertools.tools.tester.open', io_mock):
                    self.assertEqual(TestSummary(1, False), tester.run_for_samples(
                        'a.out', [('in_1.txt', 'out_1.txt')], 1))

    @patch('atcodertools.tools.tester.build_details_str', return_value='')
    @patch('atcodertools.tools.tester.run_program')
    def test_run_for_samples__other_whitespace(self, run_program_mock: MagicMock, build_details_str_mock: MagicMock):
        for whitespace in '\v\f\u00a0\u3000':
            cases = (
                (f'1{whitespace}\n', '1\n', 0),
                (f'1{whitespace}2', '1 2', 0),
                # Matching tokens can contain this whitespace even when
                # extra allowed whitespace surrounds one of the outputs.
                (f'\t1{whitespace}2\n', f'1{whitespace}2', 1),
            )
            for output, expected, success_count in cases:
                with self.subTest(output=output, expected=expected):
                    run_program_mock.return_value = ExecResult(
                        ExecStatus.NORMAL, output, '', 0)
                    io_mock = mock_open(read_data=expected)
                    with patch('atcodertools.tools.tester.open', io_mock):
                        self.assertEqual(TestSummary(success_count, False), tester.run_for_samples(
                            'a.out', [('in_1.txt', 'out_1.txt')], 1))

    @patch('atcodertools.tools.tester.build_details_str', return_value='')
    @patch('atcodertools.tools.tester.run_program', return_value=ExecResult(ExecStatus.NORMAL, 'correct', '', 0))
    def test_run_for_samples__no_trailing_newline(self, run_program_mock: MagicMock, build_details_str_mock: MagicMock):
        io_mock = mock_open(read_data='correct\n')

        with patch('atcodertools.tools.tester.open', io_mock):
            self.assertEqual(TestSummary(1, False), tester.run_for_samples(
                'a.out', [('in_1.txt', 'out_1.txt')], 1))

    @patch('atcodertools.tools.tester.build_details_str', return_value='')
    @patch('atcodertools.tools.tester.run_program', return_value=ExecResult(ExecStatus.NORMAL, '', '', 0))
    def test_run_for_samples__empty_output(self, run_program_mock: MagicMock, build_details_str_mock: MagicMock):
        io_mock = mock_open(read_data='\n')

        with patch('atcodertools.tools.tester.open', io_mock):
            self.assertEqual(TestSummary(1, False), tester.run_for_samples(
                'a.out', [('in_1.txt', 'out_1.txt')], 1))

    @patch('atcodertools.tools.tester.build_details_str', return_value='')
    @patch('atcodertools.tools.tester.run_program', return_value=ExecResult(ExecStatus.NORMAL, 'correct\nextra line', '', 0))
    def test_run_for_samples__extra_output_line_is_wrong(self, run_program_mock: MagicMock, build_details_str_mock: MagicMock):
        io_mock = mock_open(read_data='correct\n')

        with patch('atcodertools.tools.tester.open', io_mock):
            self.assertEqual(TestSummary(0, False), tester.run_for_samples(
                'a.out', [('in_1.txt', 'out_1.txt')], 1))

    @patch('atcodertools.tools.tester.build_details_str', return_value='')
    @patch('atcodertools.tools.tester.run_program', return_value=ExecResult(ExecStatus.NORMAL, '1 2', '', 0))
    def test_run_for_samples__missing_output_token_is_wrong(self, run_program_mock: MagicMock, build_details_str_mock: MagicMock):
        io_mock = mock_open(read_data='1 2 3')

        with patch('atcodertools.tools.tester.open', io_mock):
            self.assertEqual(TestSummary(0, False), tester.run_for_samples(
                'a.out', [('in_1.txt', 'out_1.txt')], 1))

    @patch('atcodertools.tools.tester.build_details_str', return_value='')
    @patch('atcodertools.tools.tester.run_program', return_value=ExecResult(ExecStatus.NORMAL, 'wrong', '', 0))
    def test_run_for_samples__stop_execution_on_first_failure(self, run_program_mock: MagicMock,
                                                              build_details_str_mock: MagicMock):
        io_mock = mock_open(read_data='correct')

        with patch('atcodertools.tools.tester.open', io_mock):
            sample_pair_list = [('in_1.txt', 'out_1.txt'),
                                ('in_2.txt', 'out_2.txt')]
            self.assertEqual(TestSummary(0, False), tester.run_for_samples(
                'a.out', sample_pair_list, 1, knock_out=True))
            self.assertEqual(1, run_program_mock.call_count)
            self.assertEqual(1, build_details_str_mock.call_count)

    @patch('atcodertools.tools.tester.build_details_str', return_value='')
    @patch('atcodertools.tools.tester.run_program', return_value=ExecResult(ExecStatus.NORMAL, 'correct', 'stderr', 0))
    def test_run_for_samples__skip_stderr(self, run_program_mock: MagicMock, build_details_str_mock: MagicMock):
        io_mock = mock_open(read_data='correct')

        with patch('atcodertools.tools.tester.open', io_mock):
            self.assertEqual(TestSummary(1, True), tester.run_for_samples(
                'a.out', [('in_1.txt', 'out_1.txt')], 1, skip_io_on_success=True))
            self.assertEqual(1, run_program_mock.call_count)
            self.assertEqual(0, build_details_str_mock.call_count)

    def test_build_details_str(self):
        in_out = 'correct\n'
        output = 'wrong\n'
        stderr = 'stderr\n'
        expected = (with_color('[Input]', Fore.LIGHTMAGENTA_EX) + '\n'
                    + in_out + with_color('[Expected]',
                                          Fore.LIGHTMAGENTA_EX) + '\n' + in_out
                    + with_color('[Received]',
                                 Fore.LIGHTMAGENTA_EX) + '\n' + output
                    + with_color('[Error]', Fore.LIGHTYELLOW_EX) + '\n' + stderr)
        io_mock = mock_open(read_data=in_out)

        with patch('atcodertools.tools.tester.open', io_mock):
            result = build_details_str(ExecResult(
                ExecStatus.NORMAL, output, stderr), 'in.txt', 'out.txt')
            self.assertEqual(expected, result)

    def test_build_details_str__show_testcase_if_there_is_stderr(self):
        in_out = 'correct\n'
        stderr = 'stderr\n'
        expected = (with_color('[Input]', Fore.LIGHTMAGENTA_EX) + '\n'
                    + in_out + with_color('[Expected]',
                                          Fore.LIGHTMAGENTA_EX) + '\n' + in_out
                    + with_color('[Received]',
                                 Fore.LIGHTMAGENTA_EX) + '\n' + in_out
                    + with_color('[Error]', Fore.LIGHTYELLOW_EX) + '\n' + stderr)
        io_mock = mock_open(read_data=in_out)

        with patch('atcodertools.tools.tester.open', io_mock):
            result = build_details_str(ExecResult(
                ExecStatus.NORMAL, in_out, stderr), 'in.txt', 'out.txt')
            self.assertEqual(expected, result)

    def test_build_details_str__on_runtime_failure(self):
        in_out = 'correct\n'
        stderr = ''
        expected = (with_color('[Input]', Fore.LIGHTMAGENTA_EX) + '\n'
                    + in_out + with_color('[Expected]',
                                          Fore.LIGHTMAGENTA_EX) + '\n' + in_out
                    + with_color('[Received]',
                                 Fore.LIGHTMAGENTA_EX) + '\n' + in_out
                    + with_color('Aborted ({})\n'.format(ExecStatus.RE.name), Fore.LIGHTYELLOW_EX) + '\n')
        io_mock = mock_open(read_data=in_out)

        with patch('atcodertools.tools.tester.open', io_mock):
            result = build_details_str(ExecResult(
                ExecStatus.RE, in_out, stderr), 'in.txt', 'out.txt')
            self.assertEqual(expected, result)

    @requires_compilers
    def test_compiler_and_tester(self):
        test_dir = os.path.join(self.temp_dir, "test1")
        shutil.copytree(os.path.join(
            RESOURCE_DIR, "test_compiler_and_tester"), test_dir)
        for i in [1, 2, 3, 4]:
            self.assertTrue(tester.main(
                '', ['-d', test_dir, "-n", "{:d}".format(i), "--compile-before-testing",
                     "-j", "normal",
                     "--compile-command", "g++ main.cpp -o main && touch compile{}".format(i)]))
        lst = os.listdir(test_dir)
        self.assertTrue("compile1" in lst)
        self.assertTrue("compile2" in lst)
        self.assertTrue("compile3" in lst)
        self.assertTrue("compile4" in lst)

        test_dir = os.path.join(self.temp_dir, "test2")
        shutil.copytree(os.path.join(
            RESOURCE_DIR, "test_compiler_and_tester"), test_dir)
        for i in [1, 2, 3, 4]:
            self.assertTrue(tester.main(
                '', ['-d', test_dir, "-n", "{:d}".format(i), "--compile-before-testing",
                     "--compile-only-when-diff-detected", "-j", "normal",
                     "--compile-command", "g++ main.cpp -o main && touch compile{}".format(i)]))
        lst = os.listdir(test_dir)
        self.assertTrue("compile1" in lst)
        self.assertTrue("compile2" not in lst)
        self.assertTrue("compile3" not in lst)
        self.assertTrue("compile4" not in lst)

        test_dir = os.path.join(self.temp_dir, "test3")
        shutil.copytree(os.path.join(
            RESOURCE_DIR, "test_compiler_and_tester"), test_dir)
        for i in [1, 2, 3, 4]:
            self.assertTrue(tester.main(
                '', ['-d', test_dir, "-n", "{:d}".format(i), "--compile-before-testing",
                     "--compile-only-when-diff-detected", "-j", "normal",
                     "--compile-command", "g++ main.cpp -o main && touch compile{}".format(i)]))
            os.chdir(test_dir)
            os.system('echo // >> main.cpp')
        lst = os.listdir(test_dir)
        self.assertTrue("compile1" in lst)
        self.assertTrue("compile2" in lst)
        self.assertTrue("compile3" in lst)
        self.assertTrue("compile4" in lst)

    @requires_compilers
    def test_compiler_and_tester_for_each_lang(self):
        test_dir = os.path.join(self.temp_dir, "test")
        shutil.copytree(os.path.join(
            RESOURCE_DIR, "test_compiler_and_tester_for_each_lang"), test_dir)
        config_path = os.path.join(
            RESOURCE_DIR, "test_compiler_and_tester_for_each_lang", "config.toml")
        for lang in ALL_LANGUAGES:
            lang_dir = os.path.join(test_dir, lang.name)

            compile_main_and_judge_programs(
                lang, force_compile=True, cwd=lang_dir)
            for i in [1, 2, 3, 4]:
                self.assertTrue(tester.main(
                    '', ['-d', lang_dir, "-n", "{:d}".format(i), "--compile-before-testing", "-j", "normal",
                         "--config", config_path]))

    @requires_compilers
    def test_compiler_when_compiler_command_is_specified_in_option_file(self):
        test_dir = os.path.join(self.temp_dir, "test")
        shutil.copytree(os.path.join(
            RESOURCE_DIR, "test_compiler_when_compiler_command_is_specified_in_option_file"), test_dir)
        config_path = os.path.join(
            RESOURCE_DIR, "test_compiler_when_compiler_command_is_specified_in_option_file", "tester_options.toml")
        f = io.StringIO()
        sys.stdout = f
        self.assertTrue(tester.main(
            '', ['-d', test_dir, "--compile-before-testing",
                 "-j", "normal",
                 "--config", config_path]))
        sys.stdout = sys.__stdout__
        stdouts = f.getvalue().split("\n")
        self.assertTrue(
            True if "compile command:  g++ main.cpp -o main -std=c++17" in stdouts else False)

    @requires_compilers
    def test_timeout(self):
        test_dir = os.path.join(self.temp_dir, "test_timeout")
        shutil.copytree(os.path.join(
            RESOURCE_DIR, "test_timeout"), test_dir)
        # main.cppは5秒間停止た後に正しい答えを返す
        # timeoutは5.252秒になっている
        self.assertTrue(tester.main(
            '', ['-d', test_dir, "--compile-before-testing",
                 "-j", "normal",
                 "--compile-command", "g++ main.cpp -o main"]))
        self.assertFalse(tester.main(
            '', ['-d', test_dir, "--compile-before-testing",
                 "-j", "normal", "-t", "4",
                 "--compile-command", "g++ main.cpp -o main"]))
        self.assertTrue(tester.main(
            '', ['-d', test_dir, "--compile-before-testing",
                 "-j", "normal", "-t", "6",
                 "--compile-command", "g++ main.cpp -o main"]))
        config_path = os.path.join(test_dir, "config_timeout_adjustment.toml")
        self.assertFalse(tester.main(
            '', ['-d', test_dir, "--compile-before-testing",
                 "-j", "normal",
                 "--compile-command", "g++ main.cpp -o main",
                 "--config", config_path]))

    def test_timeout_fail(self):
        test_dir = os.path.join(self.temp_dir, "test_timeout_fail")
        shutil.copytree(os.path.join(
            RESOURCE_DIR, "test_timeout_fail"), test_dir)
        self.assertFalse(tester.main(
            '', ['-d', test_dir, "--compile-before-testing",
                 "-j", "normal",
                 "--compile-command", "g++ main.cpp -o main"]))


if __name__ == '__main__':
    unittest.main()
