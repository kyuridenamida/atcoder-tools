import unittest

from atcodertools.client.models.problem_content import ProblemContent
from atcodertools.client.models.sample import Sample
from atcodertools.fmtprediction.models.format import RepeatedCaseFormat
from atcodertools.fmtprediction.models.type import Type
from atcodertools.fmtprediction.predict_format import (
    NoPredictionResultError,
    predict_format,
)


class TestInlineMathDelimiters(unittest.TestCase):
    def test_adjacent_math_spans_keep_separate_variables(self):
        source = r"\(N\)\(M\)"
        content = ProblemContent(source, [Sample("2 3\n", "")])

        result = predict_format(content)

        self.assertEqual([("N", Type.int), ("M", Type.int)],
                         [(var.name, var.type) for var in result.format.all_vars()])
        self.assertEqual(source, content.get_input_format())
        self.assertEqual([source], content.get_input_format_blocks())
        self.assertEqual("2 3\n", content.get_samples()[0].get_input())

    def test_parentheses_within_an_index_are_preserved(self):
        source = "\\(N\\)\n" + r"\(A_1 \ldots A_{(N-1)}\)"
        plain = "N\n" + r"A_1 \ldots A_{(N-1)}"
        samples = [Sample("4\n10 20 30\n", "")]

        decorated = predict_format(ProblemContent(source, samples))
        expected = predict_format(ProblemContent(plain, samples))

        self.assertEqual(str(expected.format), str(decorated.format))

    def test_repeated_case_uses_both_format_blocks(self):
        prefix = "\n".join([r"\(T\)", r"\(\mathrm{case}_1\)", r"\(\vdots\)",
                            r"\(\mathrm{case}_T\)"])
        record = r"\(X\) \(Y\)"
        content = ProblemContent(prefix, [Sample("2\n3 4\n5 6\n", "")],
                                 input_format_blocks=[prefix, record])

        result = predict_format(content)

        self.assertIsInstance(result.format, RepeatedCaseFormat)
        self.assertEqual("T", result.format.case_count_var)
        self.assertEqual(
            ["X", "Y"], [var.name for var in result.format.case_format.all_vars()])
        self.assertEqual([prefix, record], content.get_input_format_blocks())

    def test_invalid_delimiters_or_samples_do_not_create_a_prediction(self):
        for source, sample in [(r"\(N", "5\n"), (r"\)N\(", "5\n"),
                               (r"\(N\) \(M\)", "5\n"), (r"\\(N\\)", "5\n")]:
            with self.subTest(source=source, sample=sample):
                with self.assertRaises(NoPredictionResultError):
                    predict_format(ProblemContent(
                        source, [Sample(sample, "")]))
