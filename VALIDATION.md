# Validation and result provenance

## Manual checks completed by the team

- **RQ1:** Anirudh Poluru reviewed the generated 60-record sample: 30 random hashes, 15 unknown labels, and 15 non-English labels. Hayun reused the same classifications for the programming-language comparison.
- **RQ2:** Mark Iyer reviewed the description-feature portion of the work. Julia's statistical analysis uses those features.
- The team confirmed that the reviews found no major incorrect labels, problematic mixed-language cases, or other issues requiring changes. No labels, feature values, or extraction rules were changed as a result.

These were qualitative checks, not an independently scored benchmark. The generated RQ1 sample retains empty per-record annotation fields; the aggregate review outcome is recorded here rather than reconstructing annotations that were not supplied. An unknown can be recognizable to a reader while correctly remaining an abstention under the automated acceptance rules. The RQ2 review sample size was not recorded in the supplied materials, so no sample size or accuracy estimate is asserted.

## Automated and reproduction checks

Verified on December 7, 2026:

- All 12 focused unit tests passed: four popularity, five programming-language, and three RQ2 language-join tests.
- A fresh RQ1 popularity run classified all 13,000 hashes. All labels, review-sample records, group summary tables, and repository percentages matched the saved outputs. Seventy records differed only in last-place floating-point detector scores/margins; no labels or conclusions changed.
- A fresh programming-language run reproduced the saved summary and detailed distributions and repository percentages.
- The RQ2 feature rebuild matched all 11,154 hashes and all 36 columns of `skills_clean.csv`, with numerical tolerance `rtol=atol=1e-12`.
- The English-filtered RQ2 run completed 200 stability draws per count outcome. All full-sample fits converged. Of 600 half-sample fits, 61 failed or did not converge and were omitted. Successful counts were 176 owner, 171 repository, and 192 commit models.
- The original character-filtered output directory and supplied feature CSV were retained. English-filtered provenance, package versions, and fingerprints are in `exp2/results_rq2_english/run_metadata.json`.

## Report asset reproduction

`scripts/build_report_assets.py` generates all five report tables and the count-model figure from saved CSV results. The table fragments were checked against the report assets. The manuscript and report PDF remain outside the repository.

## Selected RQ2 results and scope of the update

**The project uses only `exp2/results_rq2_english/` for RQ2 results.** The earlier `exp2/results_rq2_analysis/` directory is retained as an archive, not a parallel analysis for presentation. The non-ASCII threshold was replaced because it does not reliably identify English.

Julia Zimmerman completed the majority of the RQ2 work, including the statistical analysis, regression models, robustness and stability checks, and visualizations. Mark Iyer developed and reviewed the description-feature extraction. The follow-up update was limited to selecting RQ1 English labels, repairing the existing classification merge, and rerunning the same analysis. The feature extraction and statistical specifications were unchanged.

Changing the eligible sample changes some estimates, including the verb–maintenance conclusion. This is a sample-selection update to the existing analysis, not independent replication or a new analysis design. Whole-skill English labels also do not guarantee that every description is English.
