-- One row per unique content hash (file_sha).
-- Description, body size and commit history come from the representative
-- occurrence (artifacts.dedup_primary = 1). Reuse counts come from ALL occurrences.
-- Column names follow the gitskills-sample README; confirm with .schema.

-- Note: in agent_skills_sample.db no repo has is_fork = 1 (37 are NULL), so the
-- *_nonfork counts equal the plain counts. COALESCE treats unknown as non-fork.

WITH reuse AS (
    SELECT
        artifacts.file_sha,
        COUNT(*)                                          AS n_occurrences,
        COUNT(DISTINCT artifacts.repo_full_name)          AS n_repos,
        COUNT(DISTINCT repos.owner)                       AS n_owners,
        COUNT(DISTINCT CASE WHEN COALESCE(repos.is_fork, 0) = 0
                            THEN artifacts.repo_full_name END) AS n_repos_nonfork,
        COUNT(DISTINCT CASE WHEN COALESCE(repos.is_fork, 0) = 0
                            THEN repos.owner END)              AS n_owners_nonfork
    FROM artifacts
    LEFT JOIN repos ON repos.full_name = artifacts.repo_full_name
    GROUP BY artifacts.file_sha
)
SELECT
    -- identifiers
    artifacts.file_sha,
    artifacts.repo_full_name                       AS repo_name,
    artifacts.path                                 AS repo_path,
    artifacts.location_class,

    -- description and quality flags
    artifacts.description,
    artifacts.frontmatter_valid,
    artifacts.content_fetched,
    artifacts.content_sha_ok,
    LENGTH(artifacts.content)                      AS content_len,      -- for symlink detection
    SUBSTR(artifacts.content, 1, 200)              AS content_head,     -- for symlink detection

    -- controls
    artifacts.body_chars,
    artifacts.sibling_count,
    artifacts.sibling_bytes,
    artifacts.has_scripts,
    artifacts.has_references,
    repos.stars,
    repos.is_fork,
    repos.license,
    repos.language,
    repos.metadata_fetched,
    repos.created_at                               AS repo_created_at,  -- for exposure time
    repos.pushed_at,

    -- maintenance outcomes
    artifacts.history_fetched,
    artifacts.commit_count,
    artifacts.first_commit_at,
    artifacts.last_commit_at,
    julianday(artifacts.last_commit_at) - julianday(artifacts.first_commit_at)
                                                   AS commit_span_days,
    CASE WHEN artifacts.commit_count > 1
         THEN (julianday(artifacts.last_commit_at) - julianday(artifacts.first_commit_at))
              / (artifacts.commit_count - 1)
    END                                            AS avg_days_between_commits,
    CASE WHEN artifacts.history_fetched = 1 AND artifacts.commit_count = 1 THEN 1
         WHEN artifacts.history_fetched = 1 THEN 0
    END                                            AS is_single_commit,  -- NULL if no history

    -- reuse outcomes
    reuse.n_occurrences,
    reuse.n_repos,
    reuse.n_owners,
    reuse.n_repos_nonfork,
    reuse.n_owners_nonfork,
    CASE WHEN reuse.n_repos > 1 THEN 1 ELSE 0 END  AS is_reused
FROM artifacts
JOIN reuse ON reuse.file_sha = artifacts.file_sha
LEFT JOIN repos ON repos.full_name = artifacts.repo_full_name
WHERE artifacts.dedup_primary = 1;
