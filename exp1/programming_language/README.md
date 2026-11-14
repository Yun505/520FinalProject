# Experiment 1: repository programming language

Tracks https://github.com/Yun505/520FinalProject/issues/3.

Run the [popularity experiment](../popularity/README.md) first; this comparison reuses its per-hash language labels. Then, from the repository root, with Python 3.11 or later:

```sh
python3 -m venv /tmp/skillcats-programming-language
/tmp/skillcats-programming-language/bin/pip install -r exp1/programming_language/requirements.txt
MPLCONFIGDIR=/tmp/skillcats-matplotlib /tmp/skillcats-programming-language/bin/python exp1/programming_language/analyze.py
```

Optional arguments: `--db PATH`, `--out DIRECTORY`, `--classifications PATH` (default `exp1/popularity/results/classifications.csv`) and `--top N` (default 10). The database is opened read-only. Results are regenerated on each run.

## Method

Reuse the natural-language label of every unique hash from `exp1/popularity/results/classifications.csv`. Both RQ1 comparisons therefore share one cleaning step, one detector configuration (Lingua, 100-letter minimum, 0.80 score, 0.20 margin, window agreement) and one manual validation. The script stops if the database SHA-256 differs from the one recorded in the popularity `coverage.json`, or if any hash lacks a label.

Read the repository's primary programming language from the `repos` table (`language`, or `primary_language` if that is the stored name). This is GitHub's byte-based primary language for the repository's code, not a property of the skill file itself. Reject unmatched repositories.

Use the same unit as the popularity comparison: distinct repository–hash pairs. Repeated paths within a repository do not add observations. Shared hashes still contribute once to each repository in which they appear.

Show the `--top` programming languages with the most repositories separately and merge the rest into `Other`. Ties break alphabetically. Repositories with no primary language (null or empty; often documentation-only repositories) form a separate `No language` group. They are reported, not excluded, because they are a substantive share of skill repositories. `programming_language_groups.csv` records the full mapping.

Primary language percentages divide by all eligible pairs, including unknowns. The English-versus-other table also provides English among classified pairs as a secondary denominator. Repository English percentages divide English pairs by all pairs in that repository; group means give each repository equal weight. The findings table also includes both percentages with unknowns removed. Adjusted repository means exclude repositories with no classified skills and report those exclusions by group. For each group, the findings also give the most common non-English language and its share. A heatmap compares the eight most common non-English languages across groups. No hypothesis tests are performed because reused hashes and repository relationships violate simple independence assumptions.

Run the focused checks with:

```sh
python3 -m unittest discover -s exp1/programming_language -p 'test_*.py'
```

The tests cover group selection, missing languages, both denominators, and an end-to-end run on a small synthetic database.

## Outputs and validation

- `programming_language_groups.csv`: every stored primary language, its group and repository count.
- `coverage.json`: database and classification fingerprints, language column used, groups, `No language` and `Other` counts.
- `language_by_programming_language.csv`, `english_by_programming_language.csv`: full distribution and binary comparison.
- `repository_english.csv`: repository-level percentages.
- `language_by_programming_language.png`, `non_english_heatmap.png`, `findings.md`: charts and descriptive results. `findings.csv` contains the same final summary table as `findings.md`.

Language labels were manually validated in the popularity experiment (60-record sample of random, unknown and non-English strata); that validation applies unchanged because the labels are identical.

The sample and stored primary-language metadata do not establish causation or generalize to all GitHub. A repository's primary language may be unrelated to its skills, for example in a skills collection that also ships helper scripts. Unsupported languages and mixed prose and technical content can produce confidently wrong labels. Large repositories and widely copied skills can affect the pair-weighted results, hence the separate repository-weighted summary.
