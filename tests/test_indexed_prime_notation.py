import unittest

from atcodertools.client.models.problem_content import ProblemContent
from atcodertools.client.models.sample import Sample
from atcodertools.fmtprediction.predict_format import (
    _normalize_indexed_primes, predict_format,
)


class TestIndexedPrimeNotation(unittest.TestCase):
    def test_prime_before_and_after_subscript(self):
        for line in ("A'_1 A'_2 ... A'_N", "A_1' A_2' ... A_N'"):
            with self.subTest(line=line):
                content = ProblemContent(
                    "N\n" + line, [Sample("3\n4 5 6\n", "")])
                fmt = predict_format(content).format
                self.assertEqual(["N", "APrime"], [
                                 v.name for v in fmt.all_vars()])

    def test_preserves_existing_aliases_and_unindexed_primes(self):
        for layout in ("A' A", "APrime\nA'_1 A'_2 ... A'_N"):
            with self.subTest(layout=layout):
                content = ProblemContent(layout, [])
                self.assertIs(content, _normalize_indexed_primes(content))
