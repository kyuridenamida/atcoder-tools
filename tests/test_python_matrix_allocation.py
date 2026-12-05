import json
import subprocess
import sys
import unittest

from atcodertools.codegen.code_generators.universal_code_generator import (
    UniversalCodeGenerator, get_builtin_code_generator_info_toml_path)
from atcodertools.codegen.code_style_config import CodeStyleConfig
from atcodertools.common.language import PYTHON
from atcodertools.fmtprediction.models.format import Format, SingularPattern, TwoDimensionalPattern
from atcodertools.fmtprediction.models.type import Type
from atcodertools.fmtprediction.models.variable import Variable
from tests.test_three_dimensional_codegen import make_index


class TestPythonMatrixAllocation(unittest.TestCase):
    def check_matrix(self, kind, words, global_mode, fallback):
        format_ = Format()
        for name in ('H', 'W'):
            format_.push_back(SingularPattern(
                Variable(name, None, None, Type.int)))
        format_.push_back(TwoDimensionalPattern(Variable(
            'A', make_index('H'), make_index('W'), kind)))
        generator = UniversalCodeGenerator(
            format_, CodeStyleConfig(lang=PYTHON.name),
            get_builtin_code_generator_info_toml_path(PYTHON.name))
        if fallback:
            # Custom backend definitions may omit the combined input operation.
            operation = 'allocate_and_input' if global_mode else 'declare_and_allocate_and_input'
            del generator.info[operation]
        parameters = generator.generate_parameters()
        key = 'global_input_part' if global_mode else 'input_part'
        program = ('import json\nimport sys\ntokens = iter(sys.stdin.read().split())\n'
                   'def read():\n    ' + parameters[key]
                   + '\n    print(json.dumps([H, W, A]))\nread()\n')
        convert = {'int': int, 'float': float, 'str': str}[kind.value]
        for height, width in [(2, 3), (3, 2), (0, 3), (3, 0), (1, 1)]:
            values = iter(words[:height * width])
            expected = [[convert(next(values))
                         for _ in range(width)] for _ in range(height)]
            text = (f'{height} {width}\n'
                    + ' '.join(words[:height * width]) + '\n')
            result = subprocess.run([sys.executable, '-c', program], input=text,
                                    capture_output=True, text=True, timeout=5)
            self.assertEqual(0, result.returncode, result.stderr)
            self.assertEqual([height, width, expected],
                             json.loads(result.stdout))

    def test_local_fallback_matrices(self):
        for kind, words in [(Type.int, ['1', '-2', '3', '4', '5', '6']),
                            (Type.float, ['1.25', '-2.5',
                             '3.75', '4.0', '5.5', '6.0']),
                            (Type.str, ['001', 'a', 'b', 'c', 'd', '日本語'])]:
            with self.subTest(kind=kind):
                self.check_matrix(kind, words, False, True)

    def test_declared_fallback_matrices(self):
        for kind, words in [(Type.int, ['1', '-2', '3', '4', '5', '6']),
                            (Type.float, ['1.25', '-2.5',
                             '3.75', '4.0', '5.5', '6.0']),
                            (Type.str, ['001', 'a', 'b', 'c', 'd', '日本語'])]:
            with self.subTest(kind=kind):
                self.check_matrix(kind, words, True, True)

    def test_combined_input_matrices_keep_the_same_values(self):
        for global_mode in [False, True]:
            with self.subTest(global_mode=global_mode):
                self.check_matrix(
                    Type.int, ['1', '-2', '3', '4', '5', '6'], global_mode, False)


if __name__ == '__main__':
    unittest.main()
