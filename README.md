# GitSkills Analysis

CS 520 final project by **Team Skillcats**.

We will analyze the GitSkills sample dataset to study the natural languages used in agent skills and how skill descriptions relate to reuse and maintenance.

## Research Questions

1. In which natural languages are agent skills written, and does language vary by repository programming language or popularity?
2. Which measurable properties of a skill's description are associated with reuse and subsequent maintenance?

## Dataset

`agent_skills_sample.db` is a SQLite database containing 29,786 skill instances across 11,841 repositories, with 13,000 distinct content hashes.

- `artifacts`: skill content, content hashes (`file_sha`), descriptions, and available skill-file commit histories.
- `repos`: repository metadata, including owner, programming language, and star count.

We use the sample because the full dataset is approximately 41 GB. The sample retains duplicate instances of selected skills so we can measure reuse.

## Planned Analysis

- Detect skills' natural languages and compare their distributions across repository programming languages and star-count groups.
- Measure description length, unique-word count, and the presence of action verbs, then examine their associations with reuse and maintenance.
- Treat each unique content hash as one skill for the description analysis. Measure reuse by the number of distinct repositories and owners containing that hash.
- Measure maintenance using skill-file commit counts and the time between first and latest recorded commits, using only records where `history_fetched = 1`.

We will apply length and confidence filters to language detection and manually check a small sample of uncertain and randomly selected results.

## Status

The popularity portion of Experiment 1 is implemented in [exp1/popularity](exp1/popularity/README.md), with reproducible scripts and results. Manual validation is complete; other comparisons remain planned. The sample database is local and excluded from Git.
