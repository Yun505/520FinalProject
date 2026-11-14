import csv
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from analyze import NONE, OTHER, choose_groups, language_group, normalize, summarize


class AnalysisTests(unittest.TestCase):
    def test_missing_language_is_its_own_group(self):
        self.assertEqual([normalize(v) for v in [None, '', '  ', 'Python']], [NONE, NONE, NONE, 'Python'])

    def test_top_languages_by_repository_count(self):
        repos = {'a': 'Python', 'b': 'Python', 'c': 'Go', 'd': 'Rust', 'e': NONE}
        groups, kept = choose_groups(repos, 2)
        self.assertEqual(groups, ['Python', 'Go', OTHER, NONE])  # Go beats Rust alphabetically on a tie
        self.assertEqual([language_group(repos[r], kept) for r in 'abcde'], ['Python', 'Python', 'Go', OTHER, NONE])

    def test_no_other_group_when_everything_fits(self):
        groups, _ = choose_groups({'a': 'Python', 'b': 'Go'}, 10)
        self.assertEqual(groups, ['Go', 'Python'])

    def test_percentages_and_unknown_denominators(self):
        pairs = {('r1', 'Python'): ['h1', 'h2'], ('r2', 'Python'): ['h3', 'h4']}
        labels = {'h1': 'en', 'h2': 'zh', 'h3': 'unknown', 'h4': 'unknown'}
        table, binary, repos = summarize(pairs, labels, ['Python'])
        row = binary[0]
        self.assertEqual((row['total'], row['english'], row['other'], row['unknown']), (4, 1, 1, 2))
        self.assertEqual(row['english_percent'], 25.0)
        self.assertEqual(row['english_percent_classified'], 50.0)
        self.assertEqual((row['top_non_english'], row['top_non_english_percent']), ('zh', 25.0))
        self.assertEqual([r['english_percent_classified'] for r in repos], [50.0, ''])
        self.assertAlmostEqual(sum(r['percent'] for r in table), 100.0)


class EndToEndTest(unittest.TestCase):
    def test_runs_on_small_database(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            db = sqlite3.connect(tmp / 'sample.db')
            db.execute('create table repos (full_name text, stars int, language text)')
            db.execute('create table artifacts (repo_full_name text, path text, file_sha text, content text, description text)')
            db.executemany('insert into repos values (?,?,?)',
                           [('o/py', 5, 'Python'), ('o/py2', 1, 'Python'), ('o/go', 9, 'Go'), ('o/docs', 0, None)])
            db.executemany('insert into artifacts values (?,?,?,?,?)', [
                ('o/py', 'a/SKILL.md', 'h1', 'x', ''), ('o/py', 'b/SKILL.md', 'h1', 'x', ''),  # repeated path counts once
                ('o/py', 'c/SKILL.md', 'h2', 'y', ''), ('o/py2', 'a/SKILL.md', 'h1', 'x', ''),
                ('o/go', 'a/SKILL.md', 'h3', 'z', ''), ('o/docs', 'a/SKILL.md', 'h2', 'y', '')])
            db.commit()
            db.close()
            labels = tmp / 'popularity'
            labels.mkdir()
            with (labels / 'classifications.csv').open('w', newline='') as f:
                csv.writer(f).writerows([['file_sha', 'language'], ['h1', 'en'], ['h2', 'zh'], ['h3', 'unknown']])
            out = tmp / 'results'
            subprocess.run([sys.executable, str(Path(__file__).with_name('analyze.py')), '--db', str(tmp / 'sample.db'),
                            '--out', str(out), '--classifications', str(labels / 'classifications.csv'), '--top', '1'],
                           check=True, capture_output=True, env={'MPLCONFIGDIR': str(tmp)})
            coverage = json.loads((out / 'coverage.json').read_text())
            self.assertEqual(coverage['repository_hash_pairs'], 5)
            self.assertEqual(coverage['groups'], ['Python', OTHER, NONE])
            with (out / 'english_by_programming_language.csv').open() as f:
                rows = {r['programming_language']: r for r in csv.DictReader(f)}
            self.assertEqual((rows['Python']['total'], rows['Python']['english']), ('3', '2'))
            self.assertEqual(rows[NONE]['top_non_english'], 'zh')
            for name in ['findings.md', 'findings.csv', 'language_by_programming_language.png', 'non_english_heatmap.png']:
                self.assertTrue((out / name).exists(), name)


if __name__ == '__main__':
    unittest.main()
