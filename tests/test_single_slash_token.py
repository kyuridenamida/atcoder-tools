import unittest

from atcodertools.client.models.problem_content import ProblemContent
from atcodertools.client.models.sample import Sample
from atcodertools.fmtprediction.models.type import Type
from atcodertools.fmtprediction.predict_format import _single_slash_token_view, predict_format


class TestSingleSlashToken(unittest.TestCase):
    def test_preserves_one_string_field(self):
        content = ProblemContent("Y/M/D", [Sample("2026/02/03\n", "")])
        var, = predict_format(content).format.all_vars()
        self.assertEqual(("YSlashMSlashD", Type.str, 0),
                         (var.name, var.type, var.dim_num()))

    def test_requires_the_literal_separator_in_every_sample(self):
        for data in ("2 4\n", "2 / 4\n", "0.5\n", "2/4/8\n"):
            with self.subTest(data=data):
                content = ProblemContent(
                    "A/B", [Sample("1/2\n", ""), Sample(data, "")])
                self.assertIsNone(_single_slash_token_view(content))
