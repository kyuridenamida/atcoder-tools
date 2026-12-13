from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from tests import requires_compilers

from atcodertools.codegen.code_style_config import CodeStyleConfig
from atcodertools.codegen.models.code_gen_args import CodeGenArgs
from atcodertools.common.language import JAVA
from atcodertools.constprediction.models.problem_constant_set import ProblemConstantSet
from atcodertools.fmtprediction.models.format import Format, SingularPattern, ParallelPattern, TwoDimensionalPattern
from atcodertools.fmtprediction.models.type import Type
from atcodertools.fmtprediction.models.variable import Variable
from tests.test_three_dimensional_codegen import make_index


JAVA_COMPILER = shutil.which('javac')
JAVA_RUNTIME = shutil.which('java')


@unittest.skipUnless(JAVA_COMPILER and JAVA_RUNTIME, 'Java compiler and runtime are required')
@requires_compilers
class TestJavaArrayAllocation(unittest.TestCase):
    def check_array(self, dimensions, kind, words, global_mode):
        format_ = Format()
        for name in ('H', 'W')[:dimensions]:
            format_.push_back(SingularPattern(
                Variable(name, None, None, Type.int)))
        variable = Variable(
            'A', make_index('H'),
            make_index('W') if dimensions == 2 else None, kind)
        format_.push_back(
            TwoDimensionalPattern(variable) if dimensions == 2
            else ParallelPattern([variable]))
        expression = 'Arrays.deepToString(A)' if dimensions == 2 else 'Arrays.toString(A)'
        template = Path(JAVA.default_template_path).read_text().replace(
            'static void solve({{ formal_arguments }}){',
            'static void solve({{ formal_arguments }}){\n        System.out.println(' + expression + ');')
        if global_mode:
            template = template.replace(
                'class Main {', 'class Main {\n    {{ global_declaration }}')
            template = template.replace(
                '{{ input_part }}', '{{ global_input_part }}')
        source = JAVA.default_code_generator(CodeGenArgs(
            template, format_, ProblemConstantSet(), CodeStyleConfig(lang=JAVA.name)))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'Main.java'
            path.write_text(source)
            compiled = subprocess.run(
                [JAVA_COMPILER, str(path)], capture_output=True, text=True, timeout=60)
            self.assertEqual(0, compiled.returncode, compiled.stderr)
            shapes = (
                [(2, 3), (3, 2), (0, 3), (3, 0), (1, 1)]
                if dimensions == 2 else [(0, 1), (3, 1)])
            for height, width in shapes:
                values = words[:height * width]
                if dimensions == 2:
                    rows = [
                        '[' + ', '.join(values[i * width:(i + 1) * width]) + ']'
                        for i in range(height)]
                    expected = '[' + ', '.join(rows) + ']'
                    header = f'{height} {width}\n'
                else:
                    expected = '[' + ', '.join(values) + ']'
                    header = f'{height}\n'
                result = subprocess.run([JAVA_RUNTIME, '-cp', directory, 'Main'],
                                        input=header + ' '.join(values) + '\n',
                                        capture_output=True, text=True, timeout=5)
                self.assertEqual(0, result.returncode, result.stderr)
                self.assertEqual(expected, result.stdout.strip())

    def test_declared_vectors_accept_long_size_variables(self):
        self.check_array(1, Type.int, ['1', '-2', '3'], True)

    def test_declared_matrices_accept_both_long_size_variables(self):
        for kind, words in [(Type.int, ['1', '-2', '3', '4', '5', '6']),
                            (Type.float, ['1.25', '-2.5',
                             '3.75', '4.0', '5.5', '6.0']),
                            (Type.str, ['001', 'a', 'b', 'c', 'd', '日本語'])]:
            with self.subTest(kind=kind):
                self.check_array(2, kind, words, True)

    def test_local_matrices_keep_the_existing_input(self):
        self.check_array(2, Type.int, ['1', '-2', '3', '4', '5', '6'], False)


if __name__ == '__main__':
    unittest.main()
