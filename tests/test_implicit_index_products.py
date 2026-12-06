import unittest

from atcodertools.client.models.problem_content import ProblemContent
from atcodertools.client.models.sample import Sample
from atcodertools.fmtprediction.predict_format import (
    _expand_index_products, predict_format,
)


class TestImplicitIndexProducts(unittest.TestCase):
    def test_product_is_used_as_the_input_length(self):
        content = ProblemContent(
            "N K\nA_1 A_2 \\dots A_{NK-1}\n",
            [Sample("2 3\n10 20 30 40 50\n", "")],
        )
        array = predict_format(content).format.all_vars()[-1]
        self.assertEqual("A", array.name)
        self.assertEqual("N*K-1", str(array.first_index.get_length()))

    def test_keeps_declared_and_ambiguous_names(self):
        for header, subscript in [
            ("A B AB", "AB"), ("A AB BC C", "ABC"), ("A X", "AB"),
        ]:
            with self.subTest(header=header):
                layout = header + "\nX_1 X_2 ... X_{" + subscript + "}\n"
                self.assertEqual(layout, _expand_index_products(layout))
