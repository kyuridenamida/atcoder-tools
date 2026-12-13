from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from tests import requires_compilers

from atcodertools.codegen.code_style_config import CodeStyleConfig
from atcodertools.codegen.models.code_gen_args import CodeGenArgs
from atcodertools.common.language import CPP
from atcodertools.constprediction.models.problem_constant_set import ProblemConstantSet
from atcodertools.fmtprediction.models.type import Type
from tests.test_three_dimensional_codegen import make_three_dimensional_format


CPP_COMPILER = shutil.which('c++')


@unittest.skipUnless(CPP_COMPILER, 'C++ compiler is required')
@requires_compilers
class TestCppThreeDimensional(unittest.TestCase):
    def check_cube(self, kind, words, global_mode):
        format_ = make_three_dimensional_format()
        format_.all_vars()[-1].type = kind
        body = '''
    std::cout << D << " " << H << " " << W << "\\n";
    for (const auto& plane : A) {
        for (const auto& row : plane) {
            std::cout << row.size() << ":";
            for (const auto& value : row) std::cout << value << ",";
            std::cout << "\\n";
        }
        std::cout << "--\\n";
    }
'''
        template = Path(CPP.default_template_path).read_text()
        if global_mode:
            template = template.split('{% if mod %}', 1)[0]
            template += ('\n{{ global_declaration }}\nint main(){\n'
                         '    {{ global_input_part }}\n' + body + '}\n')
        else:
            template = template.replace('void solve({{ formal_arguments }}){',
                                        'void solve({{ formal_arguments }}){' + body, 1)
        source = CPP.default_code_generator(CodeGenArgs(
            template, format_, ProblemConstantSet(), CodeStyleConfig(lang=CPP.name)))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'main.cpp'
            executable = Path(directory) / 'main'
            path.write_text(source)
            compiled = subprocess.run([CPP_COMPILER, '-std=c++17', str(path), '-o', str(executable)],
                                      capture_output=True, text=True, timeout=60)
            self.assertEqual(0, compiled.returncode, compiled.stderr)
            for depth, height, width in [(2, 2, 2), (1, 2, 3), (0, 2, 3), (2, 0, 3), (2, 3, 0), (1, 1, 1)]:
                count = depth * height * width
                values = iter(words[:count])
                expected = [f'{depth} {height} {width}']
                for _ in range(depth):
                    for _ in range(height):
                        row = [next(values) for _ in range(width)]
                        if kind == Type.float:
                            row = [format(float(word), 'g') for word in row]
                        expected.append(str(width) + ':'
                                        + ''.join(value + ',' for value in row))
                    expected.append('--')
                text = (f'{depth} {height} {width}\n'
                        + ' '.join(words[:count]) + '\n')
                result = subprocess.run([str(executable)], input=text, capture_output=True,
                                        text=True, timeout=2)
                self.assertEqual(0, result.returncode, result.stderr)
                self.assertEqual(expected, result.stdout.splitlines())

    def test_local_integer_real_and_string_cubes(self):
        for kind, words in [(Type.int, ['1', '-2', '3', '4', '5', '6', '7', '8']),
                            (Type.float, ['1.25', '-2.5', '3.75',
                             '4.0', '5.5', '6.0', '7.0', '8.0']),
                            (Type.str, ['001', 'a', 'b', 'c', 'd', 'e', 'f', '日本語'])]:
            with self.subTest(kind=kind):
                self.check_cube(kind, words, False)

    def test_global_cube_parameters(self):
        self.check_cube(Type.int, ['1', '-2', '3',
                        '4', '5', '6', '7', '8'], True)


if __name__ == '__main__':
    unittest.main()
