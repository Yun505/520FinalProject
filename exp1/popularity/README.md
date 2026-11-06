# Experiment 1: repository popularity

Tracks https://github.com/Yun505/520FinalProject/issues/1.

From the repository root, with Python 3.11 or later:

```sh
python3 -m venv /tmp/skillcats-popularity
/tmp/skillcats-popularity/bin/pip install -r exp1/popularity/requirements.txt
MPLCONFIGDIR=/tmp/skillcats-matplotlib /tmp/skillcats-popularity/bin/python exp1/popularity/analyze.py
```

Optional arguments: `--db PATH` and `--out DIRECTORY`. The database is opened read-only. Results are regenerated on each run.

## Method

Recover stored content per unique hash; reject conflicting content or unmatched repositories. Remove YAML frontmatter, fenced and indented code, inline code, image markup, URLs and HTML tags. Preserve link labels. Add the stored description if it is not already present in the cleaned body. This is a heuristic prose filter, not a complete Markdown parser; technical strings and tables may remain.

Use [Lingua](https://github.com/pemistahl/lingua-py) with all supported languages in low-accuracy mode to keep memory use manageable. Text needs at least 100 alphabetic characters. Score up to three 1,000-character windows (beginning, middle, end) together; accept the highest language only when its relative score is at least 0.80 and the margin over second place is at least 0.20. A confident disagreement from an individual window yields unknown. Overlapping windows are possible for shorter files. These are explicit heuristic thresholds, not calibrated confidence or a guarantee of detecting multilingual text. Short text, low scores, and window disagreements remain unknown.

Classify once per hash, then join to distinct repository–hash pairs. Repeated paths within a repository do not add observations. Shared hashes still contribute once to each repository in which they appear. This makes the popularity comparison conditional on repository membership; it differs from RQ2's one-row-per-hash unit.

Use star groups 0, 1–9, 10–99, 100–999, and 1,000+. Exclude missing stars and report them. Primary language percentages divide by all eligible pairs, including unknowns. The English-versus-other table also provides English among classified pairs as a secondary denominator. Repository English percentages divide English pairs by all pairs in that repository; group means give each repository equal weight. The findings table also includes both percentages with unknowns removed. Adjusted repository means exclude repositories with no classified skills and report those exclusions by star group. No hypothesis tests are performed because reused hashes and repository relationships violate simple independence assumptions.

Run the focused checks with:

```sh
python3 -m unittest discover -s exp1/popularity -p 'test_*.py'
```

## Outputs and validation

- `classifications.csv`: hash, predicted language, leading candidate, score, margin, reason, and alphabetic length.
- `coverage.json`: source fingerprint, coverage, exclusions, detector version, unknown reasons.
- `language_by_stars.csv`, `english_by_stars.csv`: full distribution and binary comparison.
- `repository_english.csv`: repository-level percentages.
- `language_by_stars.png`, `findings.md`: chart and descriptive results. `findings.csv` contains the same final summary table as `findings.md`.
- `manual_review.csv`: seed-520 sample of 30 random hashes, up to 15 additional unknowns and 15 additional non-English hashes, with complete cleaned prose and reviewer fields.

Manual validation of the 60-record sample is complete. The sample includes random, unknown, and non-English strata; the targeted strata are not a population accuracy estimate.

The sample and historical star metadata do not establish causation or generalize to all GitHub. Unsupported languages, mixed prose and technical content can produce confidently wrong labels. Large repositories and widely copied skills can affect the pair-weighted results, hence the separate repository-weighted summary.
