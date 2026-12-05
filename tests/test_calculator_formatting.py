import unittest
from unittest.mock import patch

from atcodertools.fmtprediction.models.calculator import CalcNode, UnknownOperatorError
from atcodertools.fmtprediction.models.index import Index


class TestCalculatorFormatting(unittest.TestCase):
    def test_printing_does_not_evaluate_arbitrary_variable_values(self):
        examples = [('N/(M-3)', 'N/(M-3)'),
                    ('2^(N^M)', '2^N^M'),
                    ('(2^N)^M', '(2^N)^M'),
                    ('(-2)^N', '(-2)^N')]
        with patch.object(CalcNode, 'evaluate', side_effect=AssertionError('formatting must not evaluate')):
            for formula, expected in examples:
                with self.subTest(formula=formula):
                    self.assertEqual(expected, str(CalcNode.parse(formula)))

    def test_printed_formula_preserves_division_and_grouping(self):
        examples = [('N+5-(1/N+1/N)', {'N': 1}, 4),
                    ('1+N*(M/10000)', {'N': 2, 'M': 5000}, 1),
                    ('N/(M-3)', {'N': 12, 'M': 5}, 6),
                    ('N/(M/2)', {'N': 3, 'M': 3}, 3),
                    ('N+(M+2^(-1))', {'N': 2**53, 'M': -2**53}, 0.0)]
        for formula, values, expected in examples:
            with self.subTest(formula=formula):
                printed = str(CalcNode.parse(formula))
                self.assertEqual(expected, CalcNode.parse(
                    printed).evaluate(values))

    def test_index_length_preserves_the_original_bound(self):
        examples = [('N+5-(1/N+1/N)', {'N': 1}, 4),
                    ('1+N*(M/10000)', {'N': 2, 'M': 5000}, 1),
                    ('N/(M-3)', {'N': 12, 'M': 5}, 6)]
        for formula, values, expected in examples:
            with self.subTest(formula=formula):
                index = Index()
                index.min_index = CalcNode.parse('1')
                index.max_index = CalcNode.parse(formula)
                self.assertEqual(expected, index.get_length().evaluate(values))

    def test_negative_operands_remain_separate_from_binary_operators(self):
        for formula, expected in [('N+(-1)', 2), ('N-(-1)', 4),
                                  ('N*(-1)', -3), ('N/(-1)', -3)]:
            with self.subTest(formula=formula):
                printed = str(CalcNode.parse(formula))
                self.assertEqual(formula, printed)
                self.assertEqual(expected, CalcNode.parse(
                    printed).evaluate({'N': 3}))

    def test_different_integer_formulas_do_not_compare_equal(self):
        self.assertNotEqual(CalcNode.parse('1+N*(M/10000)'),
                            CalcNode.parse('1+N*M/10000'))

    def test_unknown_operator_keeps_its_existing_exception(self):
        node = CalcNode(operator=object(), lch=CalcNode(
            content=1), rch=CalcNode(content=2))
        with self.assertRaises(UnknownOperatorError):
            str(node)


if __name__ == '__main__':
    unittest.main()
