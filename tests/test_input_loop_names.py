import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import toml
from atcodertools.codegen.code_generators.universal_code_generator import (
    UniversalCodeGenerator, get_builtin_code_generator_info_toml_path)
from atcodertools.codegen.code_style_config import CodeStyleConfig
from atcodertools.codegen.models.code_gen_args import CodeGenArgs
from atcodertools.common.language import PYTHON
from atcodertools.constprediction.models.problem_constant_set import ProblemConstantSet
from atcodertools.fmtprediction.models.format import Format, ParallelPattern, SingularPattern
from atcodertools.fmtprediction.models.type import Type
from atcodertools.fmtprediction.models.variable import Variable
from tests.test_three_dimensional_codegen import make_index


def parallel_format(names):
    format_ = Format()
    for name in names:
        format_.push_back(SingularPattern(
            Variable(name, None, None, Type.int)))
    format_.push_back(ParallelPattern([
        Variable(name, make_index(names[0]), None, Type.int) for name in ['A', 'B']]))
    return format_


class TestInputLoopNames(unittest.TestCase):
    def check_python(self, names):
        format_ = parallel_format(names)
        before = copy.deepcopy(format_)
        template = Path(PYTHON.default_template_path).read_text()
        template = 'import json as _loop_json\n' + template.replace(
            '    return\n', '    print(_loop_json.dumps([' + ', '.join(names + ['A', 'B']) + ']))\n', 1)
        source = PYTHON.default_code_generator(CodeGenArgs(
            template, format_, ProblemConstantSet(), CodeStyleConfig(lang='python')))
        result = subprocess.run([sys.executable, '-c', source], input='2 9\n1 2\n3 4\n',
                                capture_output=True, text=True, timeout=5)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual([2, 9, [1, 3], [2, 4]], json.loads(result.stdout))
        self.assertEqual(str(before), str(format_))
        self.assertEqual([variable.name for variable in before.all_vars()],
                         [variable.name for variable in format_.all_vars()])

    def test_input_count_is_not_reused_as_the_record_loop_variable(self):
        self.check_python(['i', 'j'])

    def test_an_existing_generated_name_is_not_reused(self):
        self.check_python(['i', 'atcoderIndex1'])

    def test_existing_nonconflicting_uppercase_fields_keep_their_values(self):
        self.check_python(['I', 'J'])

    def test_custom_safe_loop_identifiers_are_preserved(self):
        format_ = parallel_format(['H', 'W'])
        path = get_builtin_code_generator_info_toml_path('python')
        definition = toml.loads(Path(path).read_text())
        names = {'i': 'row', 'j': 'column', 'k': 'layer'}
        definition['index'] = dict(names)
        with tempfile.TemporaryDirectory() as directory:
            custom = Path(directory) / 'python.toml'
            custom.write_text(toml.dumps(definition))
            generator = UniversalCodeGenerator(
                format_, CodeStyleConfig(lang='python'), custom)
            generator.generate_parameters()
            self.assertEqual(names, generator.info['index'])


if __name__ == '__main__':
    unittest.main()
