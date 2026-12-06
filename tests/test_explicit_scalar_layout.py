import unittest

from atcodertools.client.models.problem_content import ProblemContent
from atcodertools.client.models.sample import Sample
from atcodertools.fmtprediction.explicit_scalar_layout import predict_explicit_scalar_layout
from atcodertools.fmtprediction.predict_format import predict_format


def content(layout, data):
    return ProblemContent(layout, [Sample(data, "")])


class TestExplicitScalarLayout(unittest.TestCase):
    def test_keeps_explicit_fractional_index_as_scalar_label(self):
        case = content(
            "N\nx_0 y_0\nx_{\\frac{N}{2}} y_{\\frac{N}{2}}",
            "4\n1 2\n8 9\n",
        )
        variables = predict_format(case).format.all_vars()
        self.assertEqual(
            ["N", "x_0", "y_0", "x_N_div_2", "y_N_div_2"],
            [v.name for v in variables],
        )
        self.assertTrue(all(v.dim_num() == 0 for v in variables))

    def test_requires_formal_rows_and_distinct_scalar_names(self):
        for layout, sample in (
            ("x_1 x_2", "5\n9\n"),
            ("x_1 x_{1}", "5 9\n"),
            ("x_1 ... x_N", "5 9\n"),
        ):
            with self.subTest(layout=layout):
                self.assertIsNone(
                    predict_explicit_scalar_layout(content(layout, sample))
                )
