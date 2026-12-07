# GitSkills Analysis

CS 520 final project by **Team Skillcats**.

We analysed the GitSkills sample to study the natural languages used in agent skills and the associations between description properties, reuse, and maintenance.

## Research questions and completed analyses

1. **RQ1:** In which natural languages are agent skills written, and does language vary by repository programming language or popularity?
   - Compared natural-language distributions across GitHub star groups, including English shares.
   - Compared natural-language distributions across repository programming-language groups.
2. **RQ2:** Which measurable properties of a skill's description are associated with reuse and maintenance?
   - Extracted description length, unique-word counts, moving-average type-token ratio (MATTR), and verb features.
   - Analysed reuse across distinct repositories and owners, plus maintenance through commit counts, recorded commit spans, and average gaps.
   - Ran descriptives, Spearman correlations, controlled regressions, Holm correction, alternative model specifications, and 200 owner-level random half-sample stability checks.

All analyses have scripts and saved tables and figures. RQ1 uses descriptive comparisons. **The project's RQ2 analysis uses only the English-filtered results in `exp2/results_rq2_english/`.** Use those tables and figures for reporting and interpretation. The earlier `exp2/results_rq2_analysis/` directory is an archive, not a second set of project findings.

The English filter uses RQ1's natural-language labels because non-ASCII character share does not reliably identify English. This aligns the analysis sample more closely with the English spaCy model; whole-skill language can still differ from description language.

The approved results are available in the [English-filtered results directory](https://github.com/Yun505/520FinalProject/tree/main/exp2/results_rq2_english).

## Results

| Analysis | Sample and counting unit | Main finding |
|---|---|---|
| RQ1 popularity | 23,363 distinct repository-hash pairs across 11,804 repositories with stars | English usage did not increase consistently with stars. Excluding unknowns, skill-level English shares ranged from 70.58% to 92.43% across groups. Repository weighting substantially affected the highest-star group's summary. |
| RQ1 programming language | 23,413 repository-hash pairs across 11,841 repositories | English was the majority in every group. Among the ten named groups, English shares excluding unknowns ranged from 80.91% (Java) to 95.03% (Rust). Chinese was the most common non-English language in every group. |
| RQ2 English-filtered reuse | 9,571 unique content hashes | Longer descriptions were associated with fewer additional owners and repositories, with full-model rate ratios of about 0.78 and 0.79 per standard deviation of log word count. Both passed Holm correction and the saved robustness checks. |
| RQ2 English-filtered maintenance | 2,225 unique content hashes with fetched history | Action-verb presence was associated with more commits after the first, with rate ratio 2.18 (95% CI 1.32-3.60), Holm-adjusted p = 0.0453. The full-model length and MATTR terms were not significant after correction. The commit-span models also found no significant description-property associations after correction. |

The verb flag is spaCy's `VERB` tag and applies to 93.2% of the English-filtered sample. Effects describe associations within this sample. RQ2 regression count outcomes are additional repositories/owners and commits after the first. Language labels describe cleaned skill prose and can differ from the language of a short description.

## Repository layout

- [`exp1/popularity/`](exp1/popularity/README.md) contains prose preparation, per-hash language classification, star-group comparisons, and the 60-record manual-review sample. Manual validation was completed.
- [`exp1/programming_language/`](exp1/programming_language/README.md) reuses the classifications to compare repository programming-language groups.
- [`exp2/`](exp2/README.md) contains the read-only SQL extraction, description features, cleaned dataset, and RQ2 statistics.
- [`exp2/DATA_DICTIONARY.md`](exp2/DATA_DICTIONARY.md) explains the cleaned dataset and measurements.
- [`scripts/`](scripts/README.md) reproduces the report tables and figure from saved CSV results.

## RQ2 contributions and scope of the update

Julia Zimmerman completed the majority of the RQ2 work, including the statistical analysis, regression models, robustness and stability checks, and visualizations. Mark Iyer developed and reviewed the description-feature extraction.

The follow-up update was limited to using RQ1's English labels for sample selection, repairing the existing classification join, and rerunning the same analysis. It did not redesign the feature extraction, statistical methods, models, robustness checks, or visualizations. The English-filtered outputs are the rerun of that existing work, not a new analysis framework.

See [VALIDATION.md](VALIDATION.md) for the completed qualitative reviews, reproduction checks, and language-selection limits.

## Obtain the data

The [dataset authors' sample repository](https://github.com/giuseppedestefanis/gitskills-sample) distributes `agent_skills_sample.zip`. We use the sample at upstream commit `fff3df93beeee51a5444450891751f143e38da3e`.

From this repository's root:

```sh
curl -fL https://raw.githubusercontent.com/giuseppedestefanis/gitskills-sample/fff3df93beeee51a5444450891751f143e38da3e/agent_skills_sample.zip -o /tmp/skillcats-sample.zip
unzip /tmp/skillcats-sample.zip -d /tmp/skillcats-sample
cp /tmp/skillcats-sample/agent_skills_sample.db ./agent_skills_sample.db
shasum -a 256 agent_skills_sample.db
```

Expected database SHA-256:

```text
683888c923a51952fb66f83f21351ed5bf1127ddddf380e517592ae27c367658
```

The database contains 29,786 skill-file occurrences, 13,000 distinct content hashes, and 11,841 repositories. It remains at the repository root, excluded from Git. Scripts open it read-only. The supplied `exp2/skills_clean.csv` has 11,154 unique hashes after description/content-quality filters. It supports rerunning RQ2 statistics directly, while the database is needed to rebuild features and RQ1 tables.

## Install dependencies

Use Python 3.11 or newer. Run all following commands from the repository root.

```sh
python3 -m venv /tmp/skillcats-final
source /tmp/skillcats-final/bin/activate
python -m pip install -r exp1/popularity/requirements.txt -r exp1/programming_language/requirements.txt -r exp2/requirements.txt
python -m pip install statsmodels==0.15.0
python -m spacy download en_core_web_sm
```

The verified RQ2 rebuild used spaCy 3.8.18 and `en_core_web_sm` 3.8.0. The numerical run used pandas 3.1.2, NumPy 2.4.6, SciPy 1.17.1, statsmodels 0.15.0, and Matplotlib 3.11.2. Full run provenance is recorded in `exp2/results_rq2_english/run_metadata.json`. Numerical optimisation and convergence counts can vary across environments.

## Reproduce the results

### RQ1 popularity, then programming language

```sh
MPLCONFIGDIR=/tmp/skillcats-matplotlib python exp1/popularity/analyze.py --db agent_skills_sample.db
MPLCONFIGDIR=/tmp/skillcats-matplotlib python exp1/programming_language/analyze.py --db agent_skills_sample.db
```

The first command generates classifications and popularity tables/figures under `exp1/popularity/results/`. The second verifies the database fingerprint and reuses the labels, writing to `exp1/programming_language/results/`. Each directory has `findings.md` and a matching `findings.csv` summary, detailed distributions, repository summaries, coverage, and figures.

### RQ2 feature extraction

```sh
python exp2/build_dataset.py --db agent_skills_sample.db --sql exp2/skills_query.sql --out exp2/skills_clean.csv
```

The raw extraction, cleaning counts, and all 36 dataset columns were checked against the committed CSV in the December 7 local run. Numeric comparisons allowed floating-point representation differences.

### RQ2 primary English-filtered analysis

```sh
MPLCONFIGDIR=/tmp/skillcats-matplotlib python exp2/rq2_analysis.py --csv exp2/skills_clean.csv --classifications exp1/popularity/results/classifications.csv --subsets 200 --out exp2/results_rq2_english
```

This uses `language == en` from RQ1 while preserving the repository's programming-language column. Counts decrease from 11,154 cleaned hashes to 9,587 English-labelled hashes, 9,582 with stars, and 9,571 with usable description words. The maintenance subset has 2,225 hashes. Sixty-one of 600 half-sample regression fits failed or did not converge in the verified run and were skipped; successful-fit counts are recorded per outcome in `stability_models.csv`.

Primary RQ2 outputs are under `exp2/results_rq2_english/`:

- `findings.md` and `tested_findings.csv` give the summary and interpretation.
- `models.csv` contains every main and alternative regression, including commit-span OLS results.
- `spearman.csv`, `descriptives.csv`, `vif.csv`, `predictor_correlations.csv`, and stability tables support the reported statistics.
- Five PNG figures show reuse/maintenance correlations, regression estimates, and length-quintile summaries. Captions are in `figure_descriptions.md`.
- `coverage.json`, `attrition.csv`, and `run_metadata.json` record populations, inputs, and the tested environment.

### Archived preliminary results

`exp2/results_rq2_analysis/` preserves the preliminary run for provenance only. Its character-based filter could retain non-English descriptions. We therefore use `exp2/results_rq2_english/` exclusively for the project's RQ2 tables, figures, and findings; the archive is not presented as a parallel analysis.

## Reproduce the report tables and figure

After installing the dependencies, run from the repository root:

```sh
MPLCONFIGDIR=/tmp/skillcats-matplotlib python scripts/build_report_assets.py --out /tmp/skillcats-report-assets
```

This reads the saved experiment CSVs and generates all five LaTeX tables plus the count-model figure as PDF and PNG. It does not rerun the statistical models or require the raw database. The [asset-generation guide](scripts/README.md) maps each output to its source data. The report itself is submitted separately; its PDF and manuscript are not part of this repository.

## Checks

```sh
python -m unittest discover -s exp1/popularity -p 'test_*.py'
python -m unittest discover -s exp1/programming_language -p 'test_*.py'
python -m unittest discover -s exp2 -p 'test_*.py'
```

The RQ2 regression checks cover the programming/natural-language column collision, missing classifications, and duplicate classification rows. Manual review of language labels complements these checks. The shared manual-review CSV contains the sampling frame; completion does not provide a quantified accuracy estimate.

## Interpretation and reproducibility limits

- Repeated paths do not inflate RQ1 counts. Shared hashes still contribute once per containing repository. RQ2 uses one row per hash with features, controls, and history from the representative occurrence.
- Unknowns remain separate in RQ1, and adjusted percentages exclude them. Missing stars exclude 37 repositories from popularity comparisons. Missing programming-language values form a separate group.
- RQ2's English restriction is appropriate for its English spaCy features, but whole-skill language can differ from description language. Short and multilingual text can be misclassified.
- Only fetched history contributes to maintenance. Recorded commit spans follow a file's current path, and history coverage is non-random.
- Statistical controls and owner clustering reduce some confounding/dependence concerns. Shared content and repository relationships can still connect observations.
- The sample reflects July 2026 metadata and the dataset authors' sampling design. Findings do not establish causation or population-wide claims.
