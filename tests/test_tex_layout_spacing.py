import unittest

from atcodertools.client.models.problem_content import ProblemContent
from atcodertools.client.models.sample import Sample
from atcodertools.fmtprediction.predict_format import predict_format
from atcodertools.fmtprediction.tex_layout_spacing import tex_layout_spacing_view


class TestTexLayoutSpacing(unittest.TestCase):
    def test_alignment_returns_an_ordinary_parallel_pattern(self):
        layout = (
            "\\(\\begin{array}{lll}\n"
            "N & M & K \\\\\n"
            "A_{0} & \\ldots & A_{N-1} \\\\\n"
            "\\end{array}\\)"
        )
        content = ProblemContent(layout, [Sample("3 4 5\n3 2 1\n", "")])
        fmt = predict_format(content).format
        self.assertEqual(["N", "M", "K", "A"], [
                         v.name for v in fmt.all_vars()])
        self.assertEqual([0, 0, 0, 1], [v.dim_num() for v in fmt.all_vars()])
        self.assertEqual(layout, content.get_input_format())

    def test_preserves_literals_and_non_layout_markup(self):
        for layout, data in (
            ("A ~ B", "a ~ b\n"),
            ("A & B", "a b\n"),
            ("A~B", "a b\n"),
            ("\\(\\begin{array}{lx}A & B\\end{array}\\)", "a b\n"),
        ):
            with self.subTest(layout=layout):
                self.assertIsNone(
                    tex_layout_spacing_view(
                        ProblemContent(layout, [Sample(data, "")]))
                )
