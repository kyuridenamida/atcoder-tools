from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from tests import requires_compilers

from atcodertools.codegen.code_style_config import CodeStyleConfig
from atcodertools.codegen.models.code_gen_args import CodeGenArgs
from atcodertools.common.language import NIM
from atcodertools.constprediction.models.problem_constant_set import ProblemConstantSet
from atcodertools.fmtprediction.models.format import Format, SingularPattern
from atcodertools.fmtprediction.models.type import Type
from atcodertools.fmtprediction.models.variable import Variable


@requires_compilers
class TestNimNumericInput(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        compiler = shutil.which('nim')
        if compiler is None:
            raise unittest.SkipTest('Nim compiler is required')
        directory = tempfile.TemporaryDirectory()
        cls.addClassCleanup(directory.cleanup)
        cls.programs = {}
        for kind in [Type.int, Type.float]:
            for count in [1, 2]:
                format_ = Format()
                names = ['A', 'B'][:count]
                for name in names:
                    format_.push_back(SingularPattern(
                        Variable(name, None, None, kind)))
                template = Path(NIM.default_template_path).read_text()
                expression = ' & "|" & '.join('$' + name for name in names)
                template = template.replace(
                    '  discard\n', '  stdout.write(' + expression + ')\n', 1)
                code = NIM.default_code_generator(CodeGenArgs(
                    template, format_, ProblemConstantSet(), CodeStyleConfig(lang='nim')))
                source = Path(directory.name) / \
                    (kind.value + str(count) + '.nim')
                source.write_text(code)
                binary = source.with_suffix('')
                result = subprocess.run([compiler, 'c', '--hints:off', '--out:' + str(binary), str(source)],
                                        capture_output=True, text=True, timeout=60)
                if result.returncode:
                    raise AssertionError(result.stdout + result.stderr)
                cls.programs[kind, count] = binary

    def read(self, kind, count, data):
        return subprocess.run([str(self.programs[kind, count])], input=data,
                              capture_output=True, timeout=2)

    def test_integer_tokens_at_eof_preserve_values(self):
        for text in [b'0', b'+17', b'-9223372036854775808', b'9223372036854775807', b' \t-7\n']:
            with self.subTest(text=text):
                result = self.read(Type.int, 1, text)
                self.assertEqual(0, result.returncode, result.stderr)
                self.assertEqual(int(text), int(result.stdout))

    def test_float_tokens_at_eof_preserve_values(self):
        for text in [b'0', b'1.25', b'-2.5e2', b' \t+3.5\n']:
            with self.subTest(text=text):
                result = self.read(Type.float, 1, text)
                self.assertEqual(0, result.returncode, result.stderr)
                self.assertEqual(float(text), float(result.stdout))

    def test_missing_or_non_numeric_integer_is_rejected(self):
        for count, text in [(1, b''), (1, b' \t\n'), (1, b'text'), (2, b'7')]:
            with self.subTest(count=count, text=text):
                result = self.read(Type.int, count, text)
                self.assertNotEqual(0, result.returncode, result.stdout)
                self.assertIn(b'invalid integer input', result.stderr)

    def test_missing_or_non_numeric_float_is_rejected(self):
        for count, text in [(1, b''), (1, b' \t\n'), (1, b'text'), (2, b'1.25')]:
            with self.subTest(count=count, text=text):
                result = self.read(Type.float, count, text)
                self.assertNotEqual(0, result.returncode, result.stdout)
                self.assertIn(b'invalid float input', result.stderr)


if __name__ == '__main__':
    unittest.main()
