import unittest

from atcodertools.client.models.problem_content import ProblemContent
from atcodertools.client.models.sample import Sample
from atcodertools.fmtprediction.formatted_labels import formatted_label_view
from atcodertools.fmtprediction.predict_format import predict_format


class TestFormattedLabels(unittest.TestCase):
    def test_keeps_the_index_separate_from_the_label(self):
        for labels, name in [
            (r"card\_name_1 card\_name_2 ... card\_name_N", "cardName"),
            (r"α_1 \alpha_2 ... \alpha_N", "alpha"),
        ]:
            with self.subTest(labels=labels):
                content = ProblemContent(
                    "N\n" + labels, [Sample("3\n4 5 6\n", "")])
                fmt = predict_format(content).format
                self.assertEqual(["N", name], [v.name for v in fmt.all_vars()])
                self.assertEqual(1, fmt.all_vars()[-1].dim_num())

    def test_keeps_distinct_labels_and_escaped_numeric_suffixes(self):
        for layout in (r"\alpha alpha", r"card\_name_1 CardName_1", r"card\_name_1 Card_Name_1",
                       r"a\_bc a\_BC", r"A\_1", r"A_{\alpha}", r"\lambda"):
            with self.subTest(layout=layout):
                self.assertIsNone(formatted_label_view(
                    ProblemContent(layout, [])))
