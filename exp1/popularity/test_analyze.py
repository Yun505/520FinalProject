import unittest
from types import SimpleNamespace

from analyze import classify, clean, star_group


class Detector:
    def __init__(self, predictions):
        self.predictions = iter(predictions)

    def compute_language_confidence_values(self, text):
        language, score, second = next(self.predictions)
        def value(code, score):
            return SimpleNamespace(language=SimpleNamespace(iso_code_639_1=SimpleNamespace(name=code)), value=score)
        return [value(language, score), value('OTHER', second)]


class AnalysisTests(unittest.TestCase):
    def test_code_removed_and_link_prose_preserved(self):
        text = '---\nname: technical\n---\nRead [the guide](https://example.com).\n```python\nprint("hello")\n```\n    command\nKeep `identifier` prose.'
        self.assertEqual(clean(text), 'Read the guide. Keep prose.')

    def test_star_boundaries_and_missing(self):
        stars = [0, 1, 9, 10, 99, 100, 999, 1000, None]
        self.assertEqual([star_group(s) for s in stars],
            ['0', '1–9', '1–9', '10–99', '10–99', '100–999', '100–999', '1,000+', None])

    def test_short_and_low_score_are_unknown(self):
        self.assertEqual(classify(None, 'brief')['reason'], 'short')
        result = classify(Detector([('EN', .7, .3)]), 'words '*40)
        self.assertEqual(result['language'], 'unknown')
        self.assertEqual(result['candidate'], 'en')

    def test_conflicting_window_is_unknown(self):
        detector = Detector([('EN', .95, .03), ('ES', .95, .03)])
        result = classify(detector, 'a'*1200)
        self.assertEqual(result['reason'], 'window_disagreement')
        self.assertEqual(result['language'], 'unknown')


if __name__ == '__main__':
    unittest.main()
