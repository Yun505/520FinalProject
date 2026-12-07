# Data dictionary: `skills_clean.csv`

Built by `build_dataset.py` from `skills_query.sql` run against `agent_skills_sample.db`:

```
python build_dataset.py --db ../agent_skills_sample.db --sql skills_query.sql --out skills_clean.csv
```

The output has one row per unique skill file (`file_sha`): 11,154 rows and 36 columns.

## How rows are selected and dropped

### 1. One row per content hash (SQL)
`artifacts` has 29,786 rows, one for every copy of a SKILL.md file. Identical files share the same `file_sha`. The query keeps only the representative copy of each hash (`artifacts.dedup_primary = 1`), which leaves 13,000 rows. Each hash has exactly one representative, so no hash is lost or duplicated.

Reuse counts (`n_repos`, `n_owners`, ...) are computed over **all** copies before this step, so they measure how widely each file was copied.

### 2. Cleaning filters (pandas, applied in this order)

| Step | Rule (row is dropped if...) | Why | Rows dropped |
|---|---|---|---|
| 1. Symlinks | Content is shorter than 200 characters, is a single line, doesn't start with `---`, and looks like a file path (only letters, digits, `_ . / ~ -`, no spaces) | A symlink holds a path to another file rather than a skill, e.g. `../../caveman-compress/SKILL.md` | 34 |
| 2. Missing description | `description` is blank or only whitespace | The description is the predictor, so these rows can't be analysed | 1,531 |
| 3. Invalid front matter | `frontmatter_valid` is not 1 | The YAML header couldn't be parsed, so `name`/`description` aren't reliable | 144 |
| 4. Content problems | `content_fetched` is not 1, or `content_sha_ok` is not 1 | The file wasn't downloaded, or the downloaded text doesn't match its hash | 137 |
| | | **Kept** | **11,154** |

The symlink filter runs first. Symlinks also fail the front-matter check, so if it ran later it would always report 0 rows.

### 3. Values blanked but rows kept
- **No commit history (`history_fetched` is not 1):** `commit_count`, `first_commit_at`, `last_commit_at`, `commit_span_days` and `avg_days_between_commits` are set to blank. `is_single_commit` and `skill_age_days` are also blank for these rows. Only 2,602 of the kept rows have history, so filter on `history_fetched == 1` for the maintenance analysis.
- **Missing repository metadata:** 5 rows have no `stars`/`is_fork` even though `metadata_fetched = 1`. These are flagged by `metadata_missing` and not dropped.

#### Why these rows are kept in the CSV
Filter these rows inside each analysis, not in the shared CSV. RQ2 has two outcomes, and only maintenance needs commit history.

- **Reuse doesn't need history.** `n_repos`, `n_owners` and `is_reused` are counted across the whole database and are filled in for every row. Dropping rows without history would cut the reuse sample from 11,154 to 2,602 (77% fewer rows).
- **Rows with history aren't a random subset.** They are copied more often, so a reuse analysis limited to them would lean toward heavily copied skills:

  | | No history | Has history |
  |---|---|---|
  | Rows | 8,552 | 2,602 |
  | Reused (in more than one repo) | 21.2% | 26.6% |
  | Mean repos per skill | 1.56 | 2.94 |
  | Median stars | 2 | 1 |
  | Median description words | 28 | 28 |

- **Maintenance does need the filter.** Its outcomes are blank without history, so that analysis uses only `history_fetched == 1`. Report that its results cover only skills with commit history, which are copied more often than the rest.
- **Missing metadata barely matters.** Only 5 rows lack stars. Most regression functions skip rows with a missing control such as `log_stars`, so these rows drop out of any model that uses stars. Removing them explicitly is harmless; filter on `metadata_missing == 1`, not `metadata_fetched`, which is 1 even for these rows.

```python
reuse_df = df                                  # 11,154 rows
maint_df = df[df["history_fetched"] == 1]      # 2,602 rows
```

### Not filtered, but worth considering
- **Description language:** 797 rows have `desc_non_ascii_ratio > 0.3`, but this character statistic does not reliably identify English. The selected RQ2 analysis uses RQ1 English labels instead; those labels describe whole-skill prose and may differ from a short description.
- **Test and template files:** fixtures such as "mock-skill" and "A user-installed skill" pass every filter and slightly inflate reuse counts.

## Primary analysis population

The selected RQ2 outputs are in `exp2/results_rq2_english/`.

The extraction table above is shared input, not the final RQ2 population. The primary analysis joins the RQ1 natural-language labels, retaining English-labelled whole-skill prose, then requires stars and usable description words. This leaves 9,571 hashes for reuse, 2,225 with history for maintenance, and 699 with multiple commits for average-gap correlations. **This English-filtered population is the only RQ2 population used for the project findings.** The previous non-ASCII-filtered results are archived for provenance; character share is not a reliable language identifier.

## Columns

### Identifiers
| Variable | Source / how computed |
|---|---|
| file_sha | `artifacts.file_sha`, the content hash (one row per value) |
| repo_name | `artifacts.repo_full_name` of the representative copy (`dedup_primary = 1`), i.e. the repository name as `owner/repo` |

### Description features (predictors)
| Variable | Source / how computed |
|---|---|
| description | `artifacts.description` (raw text, kept for checking) |
| desc_chars | Character count of the description |
| desc_words | Word count after spaCy tokenizing (alphabetic tokens only) |
| desc_unique_words | Distinct lowercased words |
| desc_mattr | Moving-average type-token ratio, window of 10 words. Falls back to a plain type-token ratio if there are 10 or fewer words. Blank if there are no words. Reduces the dependence of word variety on text length; see [About MATTR](#about-mattr) |
| n_action_verbs | Count of tokens spaCy tags as VERB (helpers like "is" are excluded) |
| has_action_verb | 1 if `n_action_verbs > 0` |
| desc_non_ascii_ratio | Share of non-ASCII characters. A character statistic; it does not reliably identify description language |

### Outcomes: maintenance (blank unless `history_fetched = 1`)
| Variable | Source / how computed |
|---|---|
| commit_count | `artifacts.commit_count`: commits touching the file in the representative repo |
| first_commit_at, last_commit_at | From the artifacts table (UTC timestamps) |
| commit_span_days | `last_commit_at − first_commit_at` in days |
| avg_days_between_commits | `commit_span_days / (commit_count − 1)`; blank if only a single commit |
| is_single_commit | 1 if `commit_count = 1`, otherwise 0 |

### Outcomes: reuse (counted over all copies, not just the representative)
| Variable | Source / how computed |
|---|---|
| n_repos | Distinct `repo_full_name` per hash |
| n_owners | Distinct `repos.owner` per hash |
| n_occurrences | Total rows per hash (sanity check) |
| n_repos_nonfork, n_owners_nonfork | Same counts excluding `is_fork = 1`. Intended for a fork robustness check, but identical to the plain counts in this sample because there are no forks |
| is_reused | 1 if `n_repos > 1`. An optional yes/no version of the reuse outcome |

### Controls
| Variable | Source / how computed |
|---|---|
| body_chars | `artifacts.body_chars`: length of the SKILL.md body. Heavily skewed, so use `log_body_chars` in models |
| log_body_chars | `log(1 + body_chars)` |
| stars | `repos.stars` of the representative repo. Heavily skewed, so use `log_stars` in models |
| log_stars | `log(1 + stars)` |
| is_fork | `repos.is_fork` of the representative repo. Always 0 or blank in this sample, so it can't be used as a control |
| skill_age_days | Days from `first_commit_at` to the snapshot date 2026-07-24 (the day after the latest commit in the DB). History rows only |
| repo_age_days | Days from `repo_created_at` to the snapshot date. Available for nearly all rows |
| repo_created_at | `repos.created_at` |
| pushed_at | `repos.pushed_at`: last push to the repo |
| language | `repos.language`: the repo's main programming language |

### Filter and quality flags
| Variable | Purpose |
|---|---|
| frontmatter_valid | Keep only valid rows. Always 1 after cleaning |
| history_fetched | Keep only rows with commit history for the maintenance analysis (2,602 rows) |
| metadata_fetched | Shows whether repository data was fetched. It is 1 even when stars and fork status are blank |
| metadata_missing | 1 if `stars` is blank (5 rows). Use this flag for missing repository data |

### Used during cleaning, then dropped (not in the CSV)
| Variable | Purpose |
|---|---|
| is_symlink | Flags symlinks, whose rows are removed. A symlink (symbolic link) is a file that points to another file or folder instead of holding its own data, much like a shortcut. In this database its content is just the target path (e.g. `../../caveman-compress/SKILL.md`), so it isn't a skill |
| content_fetched, content_sha_ok | Used to drop rows whose content wasn't fetched or didn't match its hash |
| content_len, content_head | Content length and first 200 characters, used to detect symlinks |

## About MATTR

MATTR (moving-average type-token ratio) measures lexical diversity using fixed-size windows to reduce dependence on total text length. The short-description fallback still uses plain TTR.

**Type-token ratio (TTR).** The number of unique words ("types") divided by the total number of words ("tokens"). "run the tests and run the build" has 7 words and 5 unique ones, so TTR = 5/7 ≈ 0.71.

**The problem with TTR.** It falls as text gets longer, because common words keep repeating. A 100-word description almost always scores lower than a 10-word one, even if it is just as varied. So raw TTR and `desc_unique_words` mostly measure length.

**How MATTR fixes this.**
1. Choose a window size, such as 10 words.
2. Slide the window one word at a time across the description.
3. Compute the TTR inside each window.
4. Average the window values.

For descriptions longer than the window, every window has the same length. This reduces length effects, but descriptions using the short-text fallback are not strictly comparable on that basis. A MATTR near 1 means almost every word in a window is different; a lower value means more repetition.

**Why it's included.** `desc_unique_words` rises with length. If descriptions with more unique words are reused more, that could just mean longer descriptions are reused more. Running the analysis with `desc_mattr` checks whether diversity matters beyond length.

**Details in `build_dataset.py`:**
- **Window size:** 10 (`MATTR_WINDOW`), because descriptions are short. The common default of 50 would leave most of them shorter than one window.
- **Short descriptions:** with 10 words or fewer there is no room to slide, so plain TTR is used.
- **High values are expected:** with a 10-word window most values are close to 1 (mean 0.97 in this data). What matters is the differences between skills.
