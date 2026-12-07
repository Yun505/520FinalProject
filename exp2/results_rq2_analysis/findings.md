# Archived preliminary RQ2 analysis results

**Superseded:** the project uses only [`results_rq2_english/`](https://github.com/Yun505/520FinalProject/tree/main/exp2/results_rq2_english). These preliminary results are retained for provenance, not for reporting. The original character filter was replaced because non-ASCII share does not reliably identify English.

Skills analysed: 10349 (reuse) and 2414 with commit history (maintenance). Language filter: non_ascii_ratio<=0.3. `has_action_verb` = 1 for 92.3% of skills.

## Tested findings (summary)

Each row is one description property in the full model, with controls held fixed (body size and stars; plus skill age for maintenance). The Holm correction covers every description-property test in the main models (all outcomes and model versions), so it is deliberately strict. A property is labelled **Supported** only if it (1) is significant after Holm correction, (2) keeps the same sign in at least 95% of the random half-samples, and (3) for reuse outcomes, stays significant with the same sign after dropping the most heavily copied skills. This is a rule of thumb for how much confidence to place in an association, not a proof of cause.

| Outcome | Property | Rate ratio (95% CI) | p (unadjusted) | Holm p | Same sign in half-samples | Holds without mass-copied skills | Verdict |
|---|---|---|---:|---:|---:|---|---|
| reuse_owners | Description length (log words, per SD) | 0.79 (0.69–0.90) | 0.0005 | 0.0132 | 1.00 | yes | Supported: lower with this property |
| reuse_owners | Lexical diversity (MATTR, per SD) | 1.00 (0.90–1.10) | 0.9500 | 1.0000 | 0.61 | no | Not significant after Holm correction |
| reuse_owners | Has action verb (yes vs. no) | 1.03 (0.73–1.46) | 0.8690 | 1.0000 | 0.57 | no | Not significant after Holm correction |
| reuse_repos | Description length (log words, per SD) | 0.79 (0.69–0.91) | 0.0008 | 0.0193 | 1.00 | yes | Supported: lower with this property |
| reuse_repos | Lexical diversity (MATTR, per SD) | 0.99 (0.90–1.09) | 0.8529 | 1.0000 | 0.63 | no | Not significant after Holm correction |
| reuse_repos | Has action verb (yes vs. no) | 1.03 (0.74–1.43) | 0.8540 | 1.0000 | 0.60 | no | Not significant after Holm correction |
| maint_commits | Description length (log words, per SD) | 0.99 (0.86–1.13) | 0.8373 | 1.0000 | 0.61 | n/a | Not significant after Holm correction |
| maint_commits | Lexical diversity (MATTR, per SD) | 0.95 (0.84–1.08) | 0.4312 | 1.0000 | 0.75 | n/a | Not significant after Holm correction |
| maint_commits | Has action verb (yes vs. no) | 1.45 (0.98–2.13) | 0.0611 | 1.0000 | 0.98 | n/a | Not significant after Holm correction |

## Spearman correlations

| Outcome | Predictor | n | rho | p (Holm) |
|---|---|---:|---:|---:|
| n_repos | desc_chars | 10349 | -0.055 | 0.0000 |
| n_repos | desc_words | 10349 | -0.063 | 0.0000 |
| n_repos | desc_unique_words | 10349 | -0.069 | 0.0000 |
| n_repos | desc_mattr | 10349 | 0.020 | 0.6799 |
| n_repos | n_action_verbs | 10349 | -0.039 | 0.0016 |
| n_repos | has_action_verb | 10349 | -0.007 | 1.0000 |
| n_owners | desc_chars | 10349 | -0.050 | 0.0000 |
| n_owners | desc_words | 10349 | -0.057 | 0.0000 |
| n_owners | desc_unique_words | 10349 | -0.065 | 0.0000 |
| n_owners | desc_mattr | 10349 | 0.015 | 1.0000 |
| n_owners | n_action_verbs | 10349 | -0.036 | 0.0055 |
| n_owners | has_action_verb | 10349 | -0.006 | 1.0000 |
| commit_count | desc_chars | 2414 | 0.055 | 0.1454 |
| commit_count | desc_words | 2414 | 0.053 | 0.1746 |
| commit_count | desc_unique_words | 2414 | 0.055 | 0.1454 |
| commit_count | desc_mattr | 2414 | -0.048 | 0.3606 |
| commit_count | n_action_verbs | 2414 | 0.014 | 1.0000 |
| commit_count | has_action_verb | 2414 | 0.034 | 1.0000 |
| commit_span_days | desc_chars | 2414 | 0.043 | 0.6188 |
| commit_span_days | desc_words | 2414 | 0.041 | 0.6799 |
| commit_span_days | desc_unique_words | 2414 | 0.041 | 0.6799 |
| commit_span_days | desc_mattr | 2414 | -0.047 | 0.3606 |
| commit_span_days | n_action_verbs | 2414 | 0.006 | 1.0000 |
| commit_span_days | has_action_verb | 2414 | 0.026 | 1.0000 |
| avg_days_between_commits | desc_chars | 782 | -0.023 | 1.0000 |
| avg_days_between_commits | desc_words | 782 | -0.031 | 1.0000 |
| avg_days_between_commits | desc_unique_words | 782 | -0.044 | 1.0000 |
| avg_days_between_commits | desc_mattr | 782 | -0.046 | 1.0000 |
| avg_days_between_commits | n_action_verbs | 782 | -0.031 | 1.0000 |
| avg_days_between_commits | has_action_verb | 782 | -0.037 | 1.0000 |

![spearman_reuse.png](spearman_reuse.png)

*Each cell is the Spearman rank correlation (rho) between a description property (rows) and an outcome (columns). Red = positive, blue = negative, white = no association; * = still significant after Holm correction across all 30 correlations tested. Rho ranks the values, so it is not distorted by a few heavily copied or edited skills. These are simple pairwise correlations with no controls, and they show association, not cause. Reuse = how many repositories (left) or distinct owners (right) contain identical content. All 10,349 skills.*

![spearman_maintenance.png](spearman_maintenance.png)

*Each cell is the Spearman rank correlation (rho) between a description property (rows) and an outcome (columns). Red = positive, blue = negative, white = no association; * = still significant after Holm correction across all 30 correlations tested. Rho ranks the values, so it is not distorted by a few heavily copied or edited skills. These are simple pairwise correlations with no controls, and they show association, not cause. Maintenance = commits to the skill file, days from its first to latest commit, and average days between commits. Only skills with commit history are included (2,414); the average gap exists only for skills with 2+ commits, so its n is smaller.*

Many skills share the minimum value of each outcome (one repository, one commit), and these ties pull rho toward zero. Length, unique words and characters are strongly correlated with each other (`predictor_correlations.csv`).

## Regression: full model (`m2_mattr_verb`)

Count outcomes are modelled as the count minus its minimum (extra repositories, extra owners, commits after the first) with a negative binomial model; the effect is a rate ratio per one standard deviation (or for verb present vs. absent). Standard errors are clustered by owner. Controls: body size and stars (and skill age for maintenance).

| Outcome | Term | Rate ratio | 95% CI | p | Holm p | n |
|---|---|---:|---|---:|---:|---:|
| reuse_owners | z_log_desc_words | 0.789 | 0.689–0.902 | 0.0005 | 0.0132 | 10349 |
| reuse_owners | z_desc_mattr | 0.997 | 0.905–1.098 | 0.9500 | 1.0000 | 10349 |
| reuse_owners | has_action_verb | 1.030 | 0.727–1.459 | 0.8690 | 1.0000 | 10349 |
| reuse_repos | z_log_desc_words | 0.789 | 0.686–0.907 | 0.0008 | 0.0193 | 10349 |
| reuse_repos | z_desc_mattr | 0.991 | 0.900–1.091 | 0.8529 | 1.0000 | 10349 |
| reuse_repos | has_action_verb | 1.031 | 0.744–1.429 | 0.8540 | 1.0000 | 10349 |
| maint_commits | z_log_desc_words | 0.985 | 0.857–1.133 | 0.8373 | 1.0000 | 2414 |
| maint_commits | z_desc_mattr | 0.950 | 0.836–1.079 | 0.4312 | 1.0000 | 2414 |
| maint_commits | has_action_verb | 1.446 | 0.983–2.128 | 0.0611 | 1.0000 | 2414 |

![nb_reuse.png](nb_reuse.png)

*Each point is the rate ratio from a negative binomial regression, a model for counts where a few values are very large. A rate ratio above 1 (right of the dashed line) means a higher expected count for each one-standard-deviation increase in the property (for the verb flag: skills with an action verb vs. without). Bars are 95% confidence intervals with standard errors clustered by repository owner; filled points have intervals that exclude 1. Blue rows are the description properties of interest. Red bars show the range of the estimate across 200 random half-samples drawn by owner: a bar that stays on one side of 1 means the direction held regardless of which owners were sampled. Gray rows are the CONTROLS held fixed in the same model: skill body size and repository stars, so the blue estimates are what remains after accounting for them. Outcomes are counted as extra copies (repositories or owners minus 1). All 10,349 skills.*

![nb_maintenance.png](nb_maintenance.png)

*Each point is the rate ratio from a negative binomial regression, a model for counts where a few values are very large. A rate ratio above 1 (right of the dashed line) means a higher expected count for each one-standard-deviation increase in the property (for the verb flag: skills with an action verb vs. without). Bars are 95% confidence intervals with standard errors clustered by repository owner; filled points have intervals that exclude 1. Blue rows are the description properties of interest. Red bars show the range of the estimate across 200 random half-samples drawn by owner: a bar that stays on one side of 1 means the direction held regardless of which owners were sampled. Gray rows are the CONTROLS held fixed in the same model: skill body size, repository stars and skill age (newer skills have had less time to collect commits). The outcome is commits after the first. Only skills with commit history (2,414).*

![length_quintiles.png](length_quintiles.png)

*Skills are split into five equal groups by description length (Q1 = shortest, Q5 = longest). Left: the share of skills found under more than one owner. Right: mean commits after the first (skills with commit history only). These are raw group averages with no controls, so they show the overall pattern but not the effect of length once body size, stars and age are held fixed.*

Other specifications (length only, unique words instead of MATTR, mass-copied skills dropped, verb count, and the log span OLS model) are in `models.csv`; variance inflation factors are in `vif.csv`.

## Stability across random half-samples

200 random half-samples were drawn at the owner level so that one owner never appears in both halves (64 model fits did not converge and were skipped). A stable estimate keeps its sign and its range stays on one side of 1 (rate ratio) or 0 (rho).

| Outcome | Term | Full-sample coef | Median | 2.5–97.5% | Same sign | p < .05 |
|---|---|---:|---:|---|---:|---:|
| maint_commits | has_action_verb | 0.369 | 0.364 | 0.052–0.816 | 0.98 | 0.22 |
| maint_commits | z_desc_mattr | -0.051 | -0.051 | -0.144–0.099 | 0.75 | 0.03 |
| maint_commits | z_log_desc_words | -0.015 | -0.013 | -0.136–0.129 | 0.61 | 0.01 |
| reuse_owners | has_action_verb | 0.029 | 0.030 | -0.311–0.495 | 0.57 | 0.02 |
| reuse_owners | z_desc_mattr | -0.003 | -0.014 | -0.096–0.117 | 0.61 | 0.01 |
| reuse_owners | z_log_desc_words | -0.238 | -0.243 | -0.366–-0.097 | 1.00 | 0.72 |
| reuse_repos | has_action_verb | 0.031 | 0.055 | -0.257–0.515 | 0.60 | 0.02 |
| reuse_repos | z_desc_mattr | -0.009 | -0.014 | -0.103–0.090 | 0.63 | 0.01 |
| reuse_repos | z_log_desc_words | -0.238 | -0.249 | -0.389–-0.087 | 1.00 | 0.75 |

Spearman half-sample results are in `stability_spearman.csv`.

## Caveats

These are associations in this sample, not causal effects: popular repositories or experienced authors may produce both better descriptions and more reusable, better-maintained skills. The half-samples come from the same data, so they show stability rather than independent replication, and they have less power than the full sample. Maintenance results cover only skills with `history_fetched = 1`, which are copied more often than the rest. Commit history follows the file's current path, so renamed files undercount. `has_action_verb` is spaCy's VERB tag, which fires on most descriptions. Unique-word count is collinear with length; interpret it with the VIFs. Mass-copied skills can dominate reuse counts (see the `m2_drop_mass_copied` rows).
