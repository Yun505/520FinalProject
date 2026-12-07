# Report tables and figure

`build_report_assets.py` formats saved experiment CSVs into the five report tables and the count-model figure. It does not refit models, change the analysis data, or build the paper PDF.

Run from the repository root after installing the root README dependencies:

```sh
MPLCONFIGDIR=/tmp/skillcats-matplotlib python scripts/build_report_assets.py --out /tmp/skillcats-report-assets
```

`--repo PATH` can point to another checkout; it defaults to this repository. `--out PATH` selects the output directory and defaults to `/tmp/skillcats-report-assets`. Existing outputs in that directory are regenerated. No database is required when using the saved experiment outputs. To rerun the experiments first, follow the root README.

| Output | Input |
|---|---|
| `attrition.tex` | RQ1 `classifications.csv`; English-run `attrition.csv` and `descriptives.csv` |
| `stars.tex` | `exp1/popularity/results/findings.csv` |
| `languages.tex` | `exp1/programming_language/results/findings.csv` |
| `descriptives.tex` | `exp2/results_rq2_english/descriptives.csv` |
| `regression.tex` | English-run `models.csv`, specification `m2_mattr_verb` |
| `effects.pdf`, `effects.png` | The same full-model estimates and ordinary 95% confidence intervals; filled points indicate Holm-adjusted p < .05 |

The LaTeX fragments can be included in a separately maintained report. The paper PDF and manuscript are not included in this repository.
