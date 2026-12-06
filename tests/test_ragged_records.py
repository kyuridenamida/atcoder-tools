from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest import mock

from atcodertools.client.models.problem_content import ProblemContent
from atcodertools.client.models.sample import Sample
from atcodertools.codegen.code_style_config import CodeStyleConfig
from atcodertools.codegen.models.code_gen_args import CodeGenArgs
from atcodertools.constprediction.models.problem_constant_set import ProblemConstantSet
from atcodertools.fmtprediction.predict_format import NoPredictionResultError, predict_format
from atcodertools.fmtprediction.record_layout import predict_records
from atcodertools.tools.envgen import _predict_input


class TestRaggedRecords(unittest.TestCase):
    def test_built_in_python_reads_before_solve(self):
        data = "2\n0\n3 6 8 9"
        style = CodeStyleConfig(lang="python")
        layout = "N\nd_1 A_{1,1} \\ldots A_{1,d_1}\n\\vdots\nd_N A_{N,1} \\ldots A_{N,d_N}"
        content = ProblemContent(layout, [Sample(data, "")])
        template = Path(style.template_file).read_text().replace(
            "    return", "    print(N, d, A)", 1
        )
        fmt = _predict_input(content, style).format
        source = style.code_generator(
            CodeGenArgs(template, fmt, ProblemConstantSet(), style)
        )
        result = subprocess.run([sys.executable, "-B", "-c", source], input=data,
                                check=True, capture_output=True, text=True, timeout=5)
        self.assertEqual("2 [0, 3] [[], [6, 8, 9]]\n", result.stdout)

    def test_ragged_record_with_empty_row(self):
        layout = "N\nd_1\nA_{1,1} \\ldots A_{1,d_1}\n\\vdots\nd_N\nA_{N,1} \\ldots A_{N,d_N}"
        content = ProblemContent(layout, [Sample("2\n0\n\n2\n6 8\n", "")])
        result = predict_records(content)
        self.assertEqual([0, 1, 2], [v.dim_num() for v in result.all_vars()])
        self.assertEqual("d", result.sequence[-1].body.length)
        self.assertIsNone(predict_records(
            ProblemContent(layout, [Sample("2\n0\n\n2\n6\n", "")])
        ))

    def test_ordinary_api_and_custom_styles_keep_previous_route(self):
        layout = "N\nd_1 A_{1,1} \\ldots A_{1,d_1}\n\\vdots\nd_N A_{N,1} \\ldots A_{N,d_N}"
        content = ProblemContent(layout, [Sample("2\n0\n3 6 8 9", "")])
        with self.assertRaises(NoPredictionResultError):
            predict_format(content)
        with TemporaryDirectory() as directory:
            path = Path(directory)
            toml = path / "custom.toml"
            toml.write_text("")
            module = path / "generator.py"
            module.write_text("def main(args):\n    return 'custom'\n")
            template = path / "template.py"
            template.write_text("print('custom')\n")
            with mock.patch.dict(sys.modules):
                sys.modules.pop("code_generator", None)
                custom_generator = CodeStyleConfig(
                    code_generator_file=str(module))
            for style in (CodeStyleConfig(lang="java"), CodeStyleConfig(code_generator_toml=str(toml)),
                          custom_generator, CodeStyleConfig(template_file=str(template))):
                with self.assertRaises(NoPredictionResultError):
                    _predict_input(content, style)
            ordinary = ProblemContent("N", [Sample("4\n", "")])
            self.assertEqual("N", _predict_input(
                ordinary, CodeStyleConfig(code_generator_toml=str(toml))).format.all_vars()[0].name)
