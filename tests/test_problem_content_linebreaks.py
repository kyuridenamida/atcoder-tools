import unittest

from bs4 import BeautifulSoup

from atcodertools.client.models.problem_content import ProblemContent


def statement(format_, sample, output):
    return ('<section><h3>入力</h3><pre>' + format_ + '</pre></section>'
            '<section><h3>入力例 1</h3><pre>' + sample + '</pre></section>'
            '<section><h3>出力例 1</h3><pre>' + output + '</pre></section>')


class TestProblemContentLinebreaks(unittest.TestCase):
    def test_breaks_preserve_format_and_sample_lines(self):
        html = statement('<var>N</var> <var>M</var><br>A_1 A_2',
                         '2 2<br>1 2', '3<br>4')
        content = ProblemContent.from_html(html)
        self.assertEqual('N M\nA_1 A_2\n', content.get_input_format())
        self.assertEqual('2 2\n1 2\n', content.samples[0].get_input())
        self.assertEqual('3\n4\n', content.samples[0].get_output())

    def test_inline_tags_do_not_add_separators(self):
        html = statement('<var>N</var> <var>M</var>\nA_1 A_2',
                         '<b>2</b> <i>2</i>\n1 2', '3\n4')
        content = ProblemContent.from_html(html)
        self.assertEqual('N M\nA_1 A_2\n', content.get_input_format())
        self.assertEqual('2 2\n1 2\n', content.samples[0].get_input())

    def test_consecutive_breaks_preserve_empty_lines(self):
        content = ProblemContent.from_html(
            statement('N<br><br>M', '1<br><br>2', '3'))
        self.assertEqual('N\n\nM\n', content.get_input_format())
        self.assertEqual('1\n\n2\n', content.samples[0].get_input())

    def test_break_spellings_and_literal_newlines(self):
        for br in ['<br>', '<br/>', '<br />', '<BR>']:
            with self.subTest(br=br):
                content = ProblemContent.from_html(
                    statement('N' + br + '\nM', '1' + br + '2', '3'))
                self.assertEqual('N\n\nM\n', content.get_input_format())
                self.assertEqual('1\n2\n', content.samples[0].get_input())

    def test_extraction_does_not_mutate_the_supplied_pre_tags(self):
        soup = BeautifulSoup(statement('N<br>M', '1<br>2', '3'), 'html.parser')
        before = str(soup)
        ProblemContent._extract_input_format_and_samples(soup)
        self.assertEqual(before, str(soup))

    def test_legacy_unheaded_blocks_keep_breaks(self):
        content = ProblemContent.from_html(
            '<pre>N<br>M</pre><pre>1<br>2</pre><pre>3</pre>')
        self.assertEqual('N\nM\n', content.get_input_format())
        self.assertEqual('1\n2\n', content.samples[0].get_input())

    def test_comments_do_not_become_input_tokens(self):
        content = ProblemContent.from_html(
            statement('N<!-- note --><br>M', '1<br>2', '3'))
        self.assertEqual('N\nM\n', content.get_input_format())


if __name__ == '__main__':
    unittest.main()
