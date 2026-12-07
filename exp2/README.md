# GitSkills: language, reuse and maintenance of agent skills

Analysis of a sample of the GitSkills dataset (SKILL.md files from public GitHub repositories, July 2026).

- **RQ1:** In which natural languages are agent skills written, and does language vary with repository popularity or programming language?
- **RQ2:** Which measurable properties of a skill's description (length, lexical diversity, action verbs) are associated with reuse and maintenance?

Each unique skill (one `file_sha`, i.e. one content hash) is counted once. Its duplicates are used only to measure reuse.

## Selected RQ2 analysis

**Use `results_rq2_english/` for all RQ2 findings, tables, and figures.** It is the project's selected analysis, with 9,571 unique hashes for reuse and 2,225 for maintenance. The approved outputs are available in the [English-filtered results directory](https://github.com/Yun505/520FinalProject/tree/main/exp2/results_rq2_english).

The older `results_rq2_analysis/` folder is retained only as a preliminary archive. Its non-ASCII threshold could retain non-English descriptions, so it was replaced by the reviewed RQ1 English labels. This changes sample selection; the description features and statistical approach remain the same.

## Contributions and scope

Julia Zimmerman completed the majority of the RQ2 work: the statistical analysis, regression models, robustness and stability checks, and visualizations. Mark Iyer developed and reviewed the description-feature extraction. The follow-up update only changed the language-label selection, repaired its existing merge option, and reran the existing analysis. It did not introduce a replacement analysis design.

## Setup

1. Install Python 3.11 or newer.
2. Install the dependencies and the English spaCy model:
   ```
   python -m pip install -r requirements.txt
   python -m pip install statsmodels==0.15.0
   python -m spacy download en_core_web_sm
   ```
3. Obtain `agent_skills_sample.zip` from the [dataset authors' sample repository](https://github.com/giuseppedestefanis/gitskills-sample) and extract it and keep `agent_skills_sample.db` at the repository root. The scripts open it **read-only**, so it is never modified.

## Files

### Scripts

| File | What it does | Needed for |
|---|---|---|
| `build_dataset.py` | Builds the cleaned analysis table `skills_clean.csv` from the database: runs `skills_query.sql`, adds description features with spaCy, and applies the cleaning filters. | RQ2 |
| `skills_query.sql` | The SQL query that `build_dataset.py` runs. It keeps the representative copy of each content hash and counts reuse across all copies. | RQ2 |
| `rq2_analysis.py` | **Main RQ2 analysis.** Reads `skills_clean.csv` and runs descriptives, Spearman correlations, negative binomial regressions with controls, robustness checks and random half-sample stability checks. Also draws all figures and writes the report. | RQ2 |


### Data files

| File | What it is |
|---|---|
| `agent_skills_sample.db` | The GitSkills sample (SQLite): tables `artifacts`, `repos`, `artifact_siblings`, `mining_runs`. Input only. |
| `skills_clean.csv` | Cleaned table with one row per unique skill (36 columns). Created by `build_dataset.py`. Column definitions are in `DATA_DICTIONARY.md`. |
| `DATA_DICTIONARY.md` | Explains how rows are selected and dropped and what each column means. |

## How to run

Run the commands from the folder that holds the scripts.

### RQ2 (description properties vs. reuse and maintenance)

```
# 1. Build the cleaned dataset (about 11,000 rows)
python build_dataset.py --db ../agent_skills_sample.db --sql skills_query.sql --out skills_clean.csv

# 2. Run the analysis, figures and report
python rq2_analysis.py --csv skills_clean.csv --classifications ../exp1/popularity/results/classifications.csv --subsets 200 --out results_rq2_english
```

Options for `rq2_analysis.py` (all optional):

| Option | Default | Meaning |
|---|---|---|
| `--csv` | `skills_clean.csv` | Input table |
| `--out` | `results_rq2_analysis/` | Legacy script default; explicitly pass `--out results_rq2_english` for the selected analysis |
| `--subsets` | `200` | Number of random half-samples for the stability check. Use `10` for a quick test run. |
| `--classifications` | none | Required for the project's selected run: pass `../exp1/popularity/results/classifications.csv` to keep RQ1 English labels. Omitting it uses the preliminary character filter. |
| `--max-non-ascii` | `0.3` | Legacy character filter; not used when `--classifications` is supplied |
| `--cap-percentile` | `99` | Robustness check: drop skills above this percentile of `n_repos` (mass-copied skills) |

The full run fits many negative binomial models, so it can take several minutes. Use the command above with both `--classifications` and `--out`; omitting those options does not reproduce the selected project results.

## What the RQ2 analysis produces

The primary English-filtered run writes to `results_rq2_english/`. Start with `findings.md`. It contains 9,571 hashes for reuse and 2,225 for maintenance. The earlier outputs remain in `results_rq2_analysis/` for provenance only and are not used for the project findings. The explicit `--classifications` argument is required to reproduce the primary English-filtered results.

### Report and figures

| File | Contents |
|---|---|
| `findings.md` | The full report: tested-findings summary, Spearman and regression results, figures with descriptions, stability results and caveats |
| `figure_descriptions.md` | The short description of each figure |
| `spearman_reuse.png` | Heatmap of Spearman correlations: description properties vs. reuse (`n_repos`, `n_owners`) |
| `spearman_maintenance.png` | The same for maintenance (commit count, commit span days, average days between commits) |
| `nb_reuse.png` | Negative binomial rate ratios for reuse, with the controls (body size, stars) labelled in gray and the half-sample ranges in red |
| `nb_maintenance.png` | The same for maintenance (controls: body size, stars, skill age) |
| `length_quintiles.png` | Raw reuse and maintenance by description-length quintile, with no controls |

### Tables (CSV)

| File | Purpose |
|---|---|
| `attrition.csv` | Rows left after each filter |
| `descriptives.csv` | Summary statistics for every variable |
| `predictor_correlations.csv` | Correlations among the description properties themselves |
| `spearman.csv` | Every property × outcome correlation, with raw and Holm-adjusted p-values |
| `models.csv` | All regression results: main models and robustness versions |
| `tested_findings.csv` | One verdict per property and outcome; the table to quote |
| `vif.csv` | Collinearity diagnostics for the predictors |
| `stability_spearman.csv` | Spearman results across the random half-samples |
| `stability_models.csv` | Regression estimates across the random half-samples |
| `coverage.json` | Settings, seed, failed fits and a hash of the input CSV, for reproducibility |

## Method in brief

- **Predictors (description properties):** length (characters, words), unique words, lexical diversity (MATTR with a 10-word window), and action verbs (spaCy VERB tags, as a count and a yes/no flag).
- **Reuse outcomes:** number of repositories and number of distinct owners containing the same content hash (minus 1, since every skill appears at least once).
- **Maintenance outcomes** (only skills with `history_fetched = 1`): commits after the first, days between first and latest commit, and average days between commits.
- **Spearman correlation:** a rank-based first look that is not distorted by the heavy skew in the counts.
- **Negative binomial regression:** models the counts while holding other factors fixed (skill body size and repository stars; plus skill age for maintenance). Predictors are standardized, so rate ratios are per one standard deviation (the verb flag compares yes vs. no). Standard errors are clustered by repository owner.
- **Half-sample stability:** the analysis is repeated on random halves of the owners (seed 520) to check that results do not depend on which skills were sampled.
- **Holm correction:** adjusts p-values for the number of tests run. Unadjusted p-values are reported too.

## Limitations

- Results are associations in this sample, not causal effects.
- The maintenance analysis covers only skills with commit history, which are copied more often than the rest of the sample.
- Commit history follows a file's current path, so renamed files undercount their commits.
- The action-verb flag is true for almost all descriptions, so it has little power to detect differences.
- The primary run uses the RQ1 whole-skill English labels; description language can differ from the body, and short or mixed-language text can be misclassified.
- Some half-sample model fits may not converge; the number skipped is reported in `findings.md` and `coverage.json`.

## Reproduction verification

The December 7 run rebuilt the cleaned dataset from the raw database and matched all records and feature values. The English-filtered analysis completed 200 stability iterations, with 61 of 600 half-sample model fits skipped. Its environment and input hashes are recorded in `results_rq2_english/run_metadata.json`. The language merge uses a separate `skill_language` column, preserving repository programming-language metadata.
