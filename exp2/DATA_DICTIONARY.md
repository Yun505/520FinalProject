# Data dictionary: `skills_clean.csv`

Built by `build_dataset.py` from `skills_query.sql` run against `agent_skills_sample.db`:

```
python build_dataset.py --db ../agent_skills_sample.db --sql skills_query.sql --out skills_clean.csv
```

The output has one row per unique skill file (`file_sha`): 11,154 rows and 43 columns.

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

### Not filtered, but worth considering
- **Non-English descriptions:** 797 rows have `desc_non_ascii_ratio > 0.3`. The English spaCy model gives unreliable word and verb features for these.
- **Test and template files:** fixtures such as "mock-skill" and "A user-installed skill" pass every filter and slightly inflate reuse counts.

## Columns

### Identifiers
| Variable | Source / how computed |
|---|---|
| file_sha | `artifacts.file_sha`, the content hash (one row per value) |
| repo_name | `artifacts.repo_full_name` of the representative copy (`dedup_primary = 1`) |
| repo_path | `artifacts.path`, the file path of SKILL.md inside that repo |
| location_class | `artifacts.location_class`: where the file sits (`skills-dir`, `canonical`, `other`) |

### Description features (predictors)
| Variable | Source / how computed |
|---|---|
| description | `artifacts.description` (raw text, kept for checking) |
| desc_chars | Character count of the description |
| desc_words | Word count after spaCy tokenizing (alphabetic tokens only) |
| desc_unique_words | Distinct lowercased words |
| desc_mattr | Moving-average type-token ratio, window of 10 words. Falls back to a plain type-token ratio if there are 10 or fewer words. Blank if there are no words |
| n_action_verbs | Count of tokens spaCy tags as VERB (helpers like "is" are excluded) |
| has_action_verb | 1 if `n_action_verbs > 0` |
| desc_non_ascii_ratio | Share of non-ASCII characters. A high value flags non-English descriptions |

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
| n_repos_nonfork, n_owners_nonfork | Same counts excluding `is_fork = 1`. Identical to the plain counts in this sample because there are no forks |
| is_reused | 1 if `n_repos > 1` |

### Controls
| Variable | Source / how computed |
|---|---|
| body_chars | `artifacts.body_chars`: length of the SKILL.md body |
| log_body_chars | `log(1 + body_chars)` |
| stars | `repos.stars` of the representative repo |
| log_stars | `log(1 + stars)` |
| is_fork | `repos.is_fork` of the representative repo. Always 0 or blank in this sample, so it can't be used as a control |
| skill_age_days | Days from `first_commit_at` to the snapshot date 2026-07-24 (the day after the latest commit in the DB). History rows only |
| repo_age_days | Days from `repo_created_at` to the snapshot date. Available for nearly all rows |
| repo_created_at | `repos.created_at` |
| pushed_at | `repos.pushed_at`: last push to the repo |

### Optional extra controls
| Variable | Source / how computed |
|---|---|
| sibling_count | `artifacts.sibling_count`: files next to SKILL.md in its folder |
| sibling_bytes | `artifacts.sibling_bytes`: total size of those files |
| has_scripts | `artifacts.has_scripts`: 1 if the skill folder contains scripts |
| has_references | `artifacts.has_references`: 1 if the skill folder contains reference files |
| license | `repos.license` |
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
| is_symlink | Flags files whose content is only a path to another file; those rows are removed |
| content_fetched, content_sha_ok | Used to drop rows whose content wasn't fetched or didn't match its hash |
| content_len, content_head | Content length and first 200 characters, used to detect symlinks |
