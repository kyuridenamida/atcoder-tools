import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from atcodertools.codegen.code_style_config import CodeStyleConfig
from atcodertools.codegen.models.code_gen_args import CodeGenArgs
from atcodertools.common.language import Language
from atcodertools.constprediction.models.problem_constant_set import ProblemConstantSet
from atcodertools.fmtprediction.models.format import Format, SingularPattern
from atcodertools.fmtprediction.models.type import Type
from atcodertools.fmtprediction.models.variable import Variable


GO = shutil.which('go')


@unittest.skipUnless(GO, 'Go is not installed')
class TestGoStringInput(unittest.TestCase):
    def check_reader(self, type_, examples):
        format_ = Format()
        if type_ is not None:
            format_.push_back(SingularPattern(
                Variable('Value', None, None, type_)))
        language = Language.from_name('go')
        template = Path(language.default_template_path).read_text()
        template = template.replace('import (\n', 'import (\n\t"fmt"\n', 1)
        body = 'fmt.Print(Value)' if type_ is not None else 'fmt.Print("OK")'
        template = template.replace('func solve({{ formal_arguments }}) {',
                                    'func solve({{ formal_arguments }}) {\n\t' + body, 1)
        code = language.default_code_generator(CodeGenArgs(
            template, format_, ProblemConstantSet(), CodeStyleConfig(lang='go')))
        environment = dict(os.environ, GO111MODULE='off',
                           GOTOOLCHAIN='local', GOPROXY='off', GOSUMDB='off')
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'main.go'
            executable = Path(directory) / \
                ('reader.exe' if os.name == 'nt' else 'reader')
            source.write_text(code, encoding='utf-8')
            compiled = subprocess.run([GO, 'build', '-o', str(executable), str(source)],
                                      env=environment, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                      universal_newlines=True, timeout=120)
            self.assertEqual(0, compiled.returncode, compiled.stderr)
            for text, expected in examples:
                with self.subTest(input=text):
                    result = subprocess.run([str(executable)], input=text, stdout=subprocess.PIPE,
                                            stderr=subprocess.PIPE, universal_newlines=True, timeout=5)
                    self.assertEqual(0, result.returncode, result.stderr)
                    self.assertEqual(expected, result.stdout)

    def test_string_input_does_not_require_numeric_conversion(self):
        self.check_reader(Type.str, [('001\n', '001'), ('日本語', '日本語'),
                                     ('strconv.ParseInt\n', 'strconv.ParseInt')])

    def test_numeric_input_keeps_the_conversion_import(self):
        self.check_reader(Type.int, [('42\n', '42'), ('-7', '-7')])
        self.check_reader(Type.float, [('1.25\n', '1.25'), ('-0.5', '-0.5')])

    def test_empty_format_compiles(self):
        self.check_reader(None, [('', 'OK')])


if __name__ == '__main__':
    unittest.main()
