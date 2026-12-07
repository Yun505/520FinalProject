"""Regression checks for natural-language filtering of repository metadata."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import pandas as pd

from rq2_analysis import prepare


class LanguageFilterTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.csv = self.root / 'skills.csv'
        self.labels = self.root / 'labels.csv'
        rows = []
        for index, language in enumerate(['Python', 'TypeScript', 'Go']):
            rows.append(dict(file_sha=str(index), language=language,
                desc_non_ascii_ratio=0.0, metadata_missing=0, desc_mattr=1.0,
                repo_name=f'owner{index}/repo', desc_words=10 + index,
                skill_age_days=100, n_repos=1, n_owners=1, commit_count=1,
                commit_span_days=0, desc_unique_words=10, n_action_verbs=1,
                log_body_chars=5.0, log_stars=1.0, history_fetched=1))
        pd.DataFrame(rows).to_csv(self.csv, index=False)
        self.args = SimpleNamespace(csv=self.csv, classifications=self.labels,
                                    max_non_ascii=0.3)

    def test_filter_preserves_repository_programming_language(self):
        pd.DataFrame({'file_sha': ['0', '1', '2'],
                      'language': ['en', 'es', 'unknown']}).to_csv(self.labels, index=False)
        reuse, maintenance, attrition = prepare(self.args)
        self.assertEqual(reuse['file_sha'].astype(str).tolist(), ['0'])
        self.assertEqual(reuse['language'].tolist(), ['Python'])
        self.assertEqual(reuse['skill_language'].tolist(), ['en'])
        self.assertEqual(len(maintenance), 1)
        self.assertIn(('english_by_RQ1_classifier', 1), attrition)

    def test_missing_hash_label_is_reported(self):
        pd.DataFrame({'file_sha': ['0'], 'language': ['en']}).to_csv(self.labels, index=False)
        with self.assertRaisesRegex(ValueError, 'no natural-language classification'):
            prepare(self.args)

    def test_duplicate_labels_cannot_multiply_observations(self):
        pd.DataFrame({'file_sha': ['0', '0', '1', '2'],
                      'language': ['en', 'en', 'es', 'unknown']}).to_csv(self.labels, index=False)
        with self.assertRaises(pd.errors.MergeError):
            prepare(self.args)


if __name__ == '__main__':
    unittest.main()
