# RQ2 analysis results

Skills analysed: 9571 (reuse) and 2225 with commit history (maintenance). Language filter: RQ1 classifier. `has_action_verb` = 1 for 93.2% of skills.

## Tested findings (summary)

Each row is one description property in the full model, with controls held fixed (body size and stars; plus skill age for maintenance). The Holm correction covers every description-property test in the main models (all outcomes and model versions), so it is deliberately strict. A property is labelled **Supported** only if it (1) is significant after Holm correction, (2) keeps the same sign in at least 95% of the random half-samples, and (3) for reuse outcomes, stays significant with the same sign after dropping the most heavily copied skills. This is a rule of thumb for how much confidence to place in an association, not a proof of cause.

| Outcome | Property | Rate ratio (95% CI) | p (unadjusted) | Holm p | Same sign in half-samples | Holds without mass-copied skills | Verdict |
|---|---|---|---:|---:|---:|---|---|
| reuse_owners | Description length (log words, per SD) | 0.78 (0.68–0.91) | 0.0012 | 0.0261 | 1.00 | yes | Supported: lower with this property |
| reuse_owners | Lexical diversity (MATTR, per SD) | 0.98 (0.88–1.08) | 0.6408 | 1.0000 | 0.57 | no | Not significant after Holm correction |
| reuse_owners | Has action verb (yes vs. no) | 1.02 (0.68–1.52) | 0.9381 | 1.0000 | 0.48 | no | Not significant after Holm correction |
| reuse_repos | Description length (log words, per SD) | 0.79 (0.69–0.91) | 0.0011 | 0.0242 | 1.00 | yes | Supported: lower with this property |
| reuse_repos | Lexical diversity (MATTR, per SD) | 0.98 (0.89–1.09) | 0.7362 | 1.0000 | 0.59 | no | Not significant after Holm correction |
| reuse_repos | Has action verb (yes vs. no) | 1.03 (0.70–1.50) | 0.8970 | 1.0000 | 0.56 | no | Not significant after Holm correction |
| maint_commits | Description length (log words, per SD) | 0.99 (0.86–1.13) | 0.8354 | 1.0000 | 0.34 | n/a | Not significant after Holm correction |
| maint_commits | Lexical diversity (MATTR, per SD) | 0.97 (0.86–1.09) | 0.5718 | 1.0000 | 0.71 | n/a | Not significant after Holm correction |
| maint_commits | Has action verb (yes vs. no) | 2.18 (1.32–3.60) | 0.0023 | 0.0453 | 0.99 | n/a | Supported: higher with this property |

## Spearman correlations

| Outcome | Predictor | n | rho | p (Holm) |
|---|---|---:|---:|---:|
| n_repos | desc_chars | 9571 | -0.052 | 0.0000 |
| n_repos | desc_words | 9571 | -0.065 | 0.0000 |
| n_repos | desc_unique_words | 9571 | -0.072 | 0.0000 |
| n_repos | desc_mattr | 9571 | 0.020 | 0.8129 |
| n_repos | n_action_verbs | 9571 | -0.056 | 0.0000 |
| n_repos | has_action_verb | 9571 | -0.009 | 1.0000 |
| n_owners | desc_chars | 9571 | -0.048 | 0.0001 |
| n_owners | desc_words | 9571 | -0.060 | 0.0000 |
| n_owners | desc_unique_words | 9571 | -0.068 | 0.0000 |
| n_owners | desc_mattr | 9571 | 0.014 | 1.0000 |
| n_owners | n_action_verbs | 9571 | -0.054 | 0.0000 |
| n_owners | has_action_verb | 9571 | -0.008 | 1.0000 |
| commit_count | desc_chars | 2225 | 0.048 | 0.4076 |
| commit_count | desc_words | 2225 | 0.054 | 0.2307 |
| commit_count | desc_unique_words | 2225 | 0.054 | 0.2307 |
| commit_count | desc_mattr | 2225 | -0.057 | 0.1641 |
| commit_count | n_action_verbs | 2225 | 0.029 | 1.0000 |
| commit_count | has_action_verb | 2225 | 0.035 | 1.0000 |
| commit_span_days | desc_chars | 2225 | 0.035 | 1.0000 |
| commit_span_days | desc_words | 2225 | 0.040 | 0.9169 |
| commit_span_days | desc_unique_words | 2225 | 0.038 | 1.0000 |
| commit_span_days | desc_mattr | 2225 | -0.055 | 0.1943 |
| commit_span_days | n_action_verbs | 2225 | 0.018 | 1.0000 |
| commit_span_days | has_action_verb | 2225 | 0.022 | 1.0000 |
| avg_days_between_commits | desc_chars | 699 | -0.033 | 1.0000 |
| avg_days_between_commits | desc_words | 699 | -0.042 | 1.0000 |
| avg_days_between_commits | desc_unique_words | 699 | -0.054 | 1.0000 |
| avg_days_between_commits | desc_mattr | 699 | -0.040 | 1.0000 |
| avg_days_between_commits | n_action_verbs | 699 | -0.061 | 1.0000 |
| avg_days_between_commits | has_action_verb | 699 | -0.075 | 0.8129 |

![spearman_reuse.png](spearman_reuse.png)

*Each cell is the Spearman rank correlation (rho) between a description property (rows) and an outcome (columns). Red = positive, blue = negative, white = no association; * = still significant after Holm correction across all 30 correlations tested. Rho ranks the values, so it is not distorted by a few heavily copied or edited skills. These are simple pairwise correlations with no controls, and they show association, not cause. Reuse = how many repositories (left) or distinct owners (right) contain identical content. All 9,571 skills.*

![spearman_maintenance.png](spearman_maintenance.png)

*Each cell is the Spearman rank correlation (rho) between a description property (rows) and an outcome (columns). Red = positive, blue = negative, white = no association; * = still significant after Holm correction across all 30 correlations tested. Rho ranks the values, so it is not distorted by a few heavily copied or edited skills. These are simple pairwise correlations with no controls, and they show association, not cause. Maintenance = commits to the skill file, days from its first to latest commit, and average days between commits. Only skills with commit history are included (2,225); the average gap exists only for skills with 2+ commits, so its n is smaller.*

Many skills share the minimum value of each outcome (one repository, one commit), and these ties pull rho toward zero. Length, unique words and characters are strongly correlated with each other (`predictor_correlations.csv`).

## Regression: full model (`m2_mattr_verb`)

Count outcomes are modelled as the count minus its minimum (extra repositories, extra owners, commits after the first) with a negative binomial model; the effect is a rate ratio per one standard deviation (or for verb present vs. absent). Standard errors are clustered by owner. Controls: body size and stars (and skill age for maintenance).

| Outcome | Term | Rate ratio | 95% CI | p | Holm p | n |
|---|---|---:|---|---:|---:|---:|
| reuse_owners | z_log_desc_words | 0.784 | 0.676–0.908 | 0.0012 | 0.0261 | 9571 |
| reuse_owners | z_desc_mattr | 0.976 | 0.881–1.081 | 0.6408 | 1.0000 | 9571 |
| reuse_owners | has_action_verb | 1.016 | 0.681–1.516 | 0.9381 | 1.0000 | 9571 |
| reuse_repos | z_log_desc_words | 0.793 | 0.690–0.911 | 0.0011 | 0.0242 | 9571 |
| reuse_repos | z_desc_mattr | 0.983 | 0.890–1.086 | 0.7362 | 1.0000 | 9571 |
| reuse_repos | has_action_verb | 1.025 | 0.702–1.496 | 0.8970 | 1.0000 | 9571 |
| maint_commits | z_log_desc_words | 0.986 | 0.860–1.129 | 0.8354 | 1.0000 | 2225 |
| maint_commits | z_desc_mattr | 0.966 | 0.858–1.088 | 0.5718 | 1.0000 | 2225 |
| maint_commits | has_action_verb | 2.181 | 1.322–3.598 | 0.0023 | 0.0453 | 2225 |

![nb_reuse.png](nb_reuse.png)

*Each point is the rate ratio from a negative binomial regression, a model for counts where a few values are very large. A rate ratio above 1 (right of the dashed line) means a higher expected count for each one-standard-deviation increase in the property (for the verb flag: skills with an action verb vs. without). Bars are 95% confidence intervals with standard errors clustered by repository owner; filled points have intervals that exclude 1. Blue rows are the description properties of interest. Red bars show the range of the estimate across 200 random half-samples drawn by owner: a bar that stays on one side of 1 means the direction held regardless of which owners were sampled. Gray rows are the CONTROLS held fixed in the same model: skill body size and repository stars, so the blue estimates are what remains after accounting for them. Outcomes are counted as extra copies (repositories or owners minus 1). All 9,571 skills.*

![nb_maintenance.png](nb_maintenance.png)

*Each point is the rate ratio from a negative binomial regression, a model for counts where a few values are very large. A rate ratio above 1 (right of the dashed line) means a higher expected count for each one-standard-deviation increase in the property (for the verb flag: skills with an action verb vs. without). Bars are 95% confidence intervals with standard errors clustered by repository owner; filled points have intervals that exclude 1. Blue rows are the description properties of interest. Red bars show the range of the estimate across 200 random half-samples drawn by owner: a bar that stays on one side of 1 means the direction held regardless of which owners were sampled. Gray rows are the CONTROLS held fixed in the same model: skill body size, repository stars and skill age (newer skills have had less time to collect commits). The outcome is commits after the first. Only skills with commit history (2,225).*

![length_quintiles.png](length_quintiles.png)

*Skills are split into five equal groups by description length (Q1 = shortest, Q5 = longest). Left: the share of skills found under more than one owner. Right: mean commits after the first (skills with commit history only). These are raw group averages with no controls, so they show the overall pattern but not the effect of length once body size, stars and age are held fixed.*

Other specifications (length only, unique words instead of MATTR, mass-copied skills dropped, verb count, and the log span OLS model) are in `models.csv`; variance inflation factors are in `vif.csv`.

## Stability across random half-samples

200 random half-samples were drawn at the owner level so that one owner never appears in both halves (61 model fits did not converge and were skipped). A stable estimate keeps its sign and its range stays on one side of 1 (rate ratio) or 0 (rho).

| Outcome | Term | Full-sample coef | Median | 2.5–97.5% | Same sign | p < .05 |
|---|---|---:|---:|---|---:|---:|
| maint_commits | has_action_verb | 0.780 | 0.708 | 0.182–1.320 | 0.99 | 0.54 |
| maint_commits | z_desc_mattr | -0.034 | -0.044 | -0.151–0.127 | 0.71 | 0.02 |
| maint_commits | z_log_desc_words | -0.014 | 0.024 | -0.120–0.169 | 0.34 | 0.02 |
| reuse_owners | has_action_verb | 0.016 | -0.020 | -0.372–0.578 | 0.48 | 0.01 |
| reuse_owners | z_desc_mattr | -0.024 | -0.013 | -0.110–0.099 | 0.57 | 0.01 |
| reuse_owners | z_log_desc_words | -0.244 | -0.235 | -0.387–-0.082 | 1.00 | 0.62 |
| reuse_repos | has_action_verb | 0.025 | 0.027 | -0.360–0.465 | 0.56 | 0.01 |
| reuse_repos | z_desc_mattr | -0.017 | -0.011 | -0.112–0.094 | 0.59 | 0.01 |
| reuse_repos | z_log_desc_words | -0.232 | -0.219 | -0.361–-0.075 | 1.00 | 0.69 |

Spearman half-sample results are in `stability_spearman.csv`.

## Caveats

These are associations in this sample, not causal effects: popular repositories or experienced authors may produce both better descriptions and more reusable, better-maintained skills. The half-samples come from the same data, so they show stability rather than independent replication, and they have less power than the full sample. Maintenance results cover only skills with `history_fetched = 1`, which are copied more often than the rest. Commit history follows the file's current path, so renamed files undercount. `has_action_verb` is spaCy's VERB tag, which fires on most descriptions. Unique-word count is collinear with length; interpret it with the VIFs. Mass-copied skills can dominate reuse counts (see the `m2_drop_mass_copied` rows).
