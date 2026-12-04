#!/usr/bin/env python3
"""Build the cleaned skills table.

Steps:
  1. Run the SQL query against the GitSkills SQLite database -> pandas DataFrame
  2. Add description features with spaCy
  3. Clean (filters, symlink detection, derived columns)

Usage:
  python build_dataset.py --db agent_skills_sample.db \
      --sql skills_query.sql --out skills_clean.csv
"""
import argparse
import re
import sqlite3
import sys

import numpy as np
import pandas as pd
import spacy

MATTR_WINDOW = 10          # descriptions are short, so a small window
SYMLINK_MAX_LEN = 200      # a symlink's "content" is just a path
PATH_RE = r"^[\w./~-]+$"   # no spaces, path-like characters only
# exposure time is measured to the day after the latest commit in the database
SNAPSHOT_DATE = pd.Timestamp("2026-07-24", tz="UTC")


# --------------------------------------------------------------------------
# 1. Load
# --------------------------------------------------------------------------
def load_table(db_path: str, sql_path: str) -> pd.DataFrame:
    with open(sql_path, encoding="utf-8") as f:
        query = f.read()
    # open read-only so the dataset cannot be modified by accident
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        df = pd.read_sql_query(query, con)
    finally:
        con.close()
    if df["file_sha"].duplicated().any():
        raise ValueError("file_sha is not unique: expected one row per content hash")
    print(f"[load] {len(df):,} rows (one per content hash)")
    return df


# --------------------------------------------------------------------------
# 2. Description features (spaCy)
# --------------------------------------------------------------------------
def mattr(tokens: list[str], window: int = MATTR_WINDOW) -> float:
    """Moving-average type-token ratio; falls back to plain TTR if too short."""
    n = len(tokens)
    if n == 0:
        return np.nan
    if n <= window:
        return len(set(tokens)) / n
    ratios = [
        len(set(tokens[i:i + window])) / window for i in range(n - window + 1)
    ]
    return float(np.mean(ratios))


def add_description_features(df: pd.DataFrame) -> pd.DataFrame:
    # the parser, NER and lemmatizer are not needed for POS tags
    nlp = spacy.load("en_core_web_sm", disable=["parser", "ner", "lemmatizer"])

    descriptions = df["description"].fillna("").astype(str).tolist()
    words_per_doc, n_verbs = [], []
    for doc in nlp.pipe(descriptions, batch_size=256):
        words = [t.text.lower() for t in doc if t.is_alpha]
        words_per_doc.append(words)
        # "action verb" = any token tagged VERB (auxiliaries such as "is" are AUX)
        n_verbs.append(sum(t.pos_ == "VERB" for t in doc))

    df["desc_chars"] = [len(d) for d in descriptions]
    df["desc_words"] = [len(w) for w in words_per_doc]
    df["desc_unique_words"] = [len(set(w)) for w in words_per_doc]
    df["desc_mattr"] = [mattr(w) for w in words_per_doc]
    df["n_action_verbs"] = n_verbs
    df["has_action_verb"] = (df["n_action_verbs"] > 0).astype(int)
    # share of non-ASCII characters: flags non-English descriptions, where the
    # English spaCy model gives meaningless tokens and POS tags
    df["desc_non_ascii_ratio"] = [
        sum(ord(ch) > 127 for ch in d) / len(d) if d else np.nan
        for d in descriptions
    ]
    print("[features] added desc_chars, desc_words, desc_unique_words, "
          "desc_mattr, n_action_verbs, has_action_verb, desc_non_ascii_ratio")
    print(f"[features] has_action_verb mean = {df['has_action_verb'].mean():.3f}; "
          f"{(df['desc_words'] <= MATTR_WINDOW).mean():.1%} of descriptions "
          f"have <= {MATTR_WINDOW} words (MATTR falls back to plain TTR)")
    return df


# --------------------------------------------------------------------------
# 3. Clean
# --------------------------------------------------------------------------
def flag_symlinks(df: pd.DataFrame) -> pd.Series:
    """Heuristic: short, single-line, no front matter, path-like content."""
    head = df["content_head"].fillna("").astype(str).str.strip()
    return (
        (df["content_len"].fillna(0) < SYMLINK_MAX_LEN)
        & ~head.str.contains("\n")
        & ~head.str.startswith("---")
        & head.str.match(PATH_RE)
        & (head.str.len() > 0)
    )


def drop_rows(df: pd.DataFrame, mask: pd.Series, reason: str) -> pd.DataFrame:
    """Drop rows where mask is True and report how many were removed."""
    print(f"[clean] dropped {int(mask.sum()):>7,}  {reason}")
    return df.loc[~mask].copy()


def clean(df: pd.DataFrame) -> pd.DataFrame:
    start = len(df)

    # SQLite stores booleans as 0/1 (or NULL): make them plain 0/1 numbers
    flag_cols = ["frontmatter_valid", "content_fetched", "content_sha_ok",
                 "history_fetched", "metadata_fetched", "is_fork",
                 "has_scripts", "has_references"]
    for c in flag_cols:
        df[c] = pd.to_numeric(df[c], errors="coerce")

    # flag symlinks first: they also fail the front-matter check, so flagging
    # them later would always report 0
    df["is_symlink"] = flag_symlinks(df)
    df = drop_rows(df, df["is_symlink"], "likely symlinks (path-only content)")

    df = drop_rows(df, df["description"].isna()
                   | (df["description"].astype(str).str.strip() == ""),
                   "missing or empty description")
    df = drop_rows(df, df["frontmatter_valid"] != 1, "invalid front matter")
    df = drop_rows(df, (df["content_fetched"] != 1) | (df["content_sha_ok"] != 1),
                   "content not fetched or hash mismatch")

    # derived columns -------------------------------------------------------
    # maintenance outcomes are only meaningful when history was fetched
    maint = ["commit_count", "first_commit_at", "last_commit_at",
             "commit_span_days", "avg_days_between_commits"]
    df.loc[df["history_fetched"] != 1, maint] = np.nan

    # metadata_fetched = 1 does not guarantee stars / is_fork are present
    df["metadata_missing"] = df["stars"].isna().astype(int)

    # exposure time: newer skills have had less time to gain commits and copies
    first_commit = pd.to_datetime(df["first_commit_at"], utc=True)
    repo_created = pd.to_datetime(df["repo_created_at"], utc=True)
    df["skill_age_days"] = (SNAPSHOT_DATE - first_commit).dt.total_seconds() / 86400
    df["repo_age_days"] = (SNAPSHOT_DATE - repo_created).dt.total_seconds() / 86400

    # log versions of the skewed controls
    df["log_body_chars"] = np.log1p(df["body_chars"])
    df["log_stars"] = np.log1p(df["stars"])

    # helper columns no longer needed
    df = df.drop(columns=["content_len", "content_head", "content_fetched",
                          "content_sha_ok", "is_symlink"])

    print(f"[clean] kept {len(df):,} of {start:,} rows; "
          f"{int((df['history_fetched'] == 1).sum()):,} have commit history")
    return df


# --------------------------------------------------------------------------
def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--db", required=True, help="path to agent_skills_sample.db")
    p.add_argument("--sql", required=True, help="path to skills_query.sql")
    p.add_argument("--out", default="skills_clean.csv")
    args = p.parse_args()

    df = load_table(args.db, args.sql)
    df = add_description_features(df)
    df = clean(df)
    df.to_csv(args.out, index=False)
    print(f"[done] wrote {args.out}")


if __name__ == "__main__":
    sys.exit(main())
