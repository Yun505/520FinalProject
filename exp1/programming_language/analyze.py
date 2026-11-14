"""RQ1 programming-language comparison. The source SQLite database is opened read-only.

Natural-language labels are reused from the popularity experiment so both RQ1
comparisons use identical classifications for every content hash.
"""
import argparse
import csv
import hashlib
import json
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path

NONE = 'No language'
OTHER = 'Other'
LANGUAGE_COLUMNS = ('language', 'primary_language', 'repo_language')
POPULARITY = Path(__file__).parent.parent / 'popularity' / 'results'


def normalize(language):
    if language is None or not str(language).strip():
        return NONE
    return str(language).strip()


def choose_groups(repo_languages, top):
    """Keep the `top` most common primary languages by repository count; ties break alphabetically."""
    counts = Counter(lang for lang in repo_languages.values() if lang != NONE)
    kept = sorted(counts, key=lambda lang: (-counts[lang], lang))[:top]
    groups = kept + ([OTHER] if len(counts) > len(kept) else []) + ([NONE] if NONE in repo_languages.values() else [])
    return groups, set(kept)


def language_group(language, kept):
    return language if language == NONE or language in kept else OTHER


def write_csv(path, rows, fields=None):
    with path.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fields or list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def summarize(pairs, classifications, groups):
    """pairs: (repository, group) -> list of hashes. Returns full table, binary table and repository rows."""
    counts, repos = defaultdict(Counter), defaultdict(Counter)
    for (repo, group), hashes in pairs.items():
        for sha in hashes:
            language = classifications[sha]
            counts[group][language] += 1
            repos[(repo, group)][language] += 1
    languages = sorted({lang for c in counts.values() for lang in c})
    table, binary, repository_rows = [], [], []
    for group in groups:
        total = sum(counts[group].values())
        for language in languages:
            n = counts[group][language]
            table.append(dict(programming_language=group, language=language, count=n, total=total, percent=100*n/total))
        en, unknown = counts[group]['en'], counts[group]['unknown']
        non_english = sorted((-n, lang) for lang, n in counts[group].items() if lang not in ('en', 'unknown'))
        n_top, top_lang = (-non_english[0][0], non_english[0][1]) if non_english else (0, '')
        binary.append(dict(programming_language=group, total=total, english=en, other=total-en-unknown,
                           unknown=unknown, english_percent=100*en/total,
                           english_percent_classified=100*en/(total-unknown) if total>unknown else '',
                           top_non_english=top_lang, top_non_english_percent=100*n_top/total))
    for (repo, group), counter in sorted(repos.items()):
        total = sum(counter.values())
        repository_rows.append(dict(repository=repo, programming_language=group,
            skills=total, unknown=counter['unknown'], english_percent=100*counter['en']/total,
            english_percent_classified=100*counter['en']/(total-counter['unknown']) if total>counter['unknown'] else ''))
    return table, binary, repository_rows


def repository_means(repository_rows, groups):
    means, classified_means, excluded = [], [], []
    for group in groups:
        rows = [r for r in repository_rows if r['programming_language']==group]
        means.append(sum(r['english_percent'] for r in rows)/len(rows))
        eligible = [r['english_percent_classified'] for r in rows if r['english_percent_classified'] != '']
        classified_means.append(sum(eligible)/len(eligible) if eligible else None)
        excluded.append(len(rows)-len(eligible))
    return means, classified_means, excluded


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--db', type=Path, default=Path('agent_skills_sample.db'))
    parser.add_argument('--out', type=Path, default=Path(__file__).parent / 'results')
    parser.add_argument('--classifications', type=Path, default=POPULARITY / 'classifications.csv',
                        help='Per-hash labels written by exp1/popularity/analyze.py')
    parser.add_argument('--top', type=int, default=10, help='Number of programming languages shown separately')
    args = parser.parse_args()
    db = sqlite3.connect(args.db.resolve().as_uri() + '?mode=ro', uri=True)
    database_sha256 = hashlib.file_digest(args.db.open('rb'), 'sha256').hexdigest()
    # The labels must come from the same database the popularity experiment classified.
    popularity_coverage = args.classifications.parent / 'coverage.json'
    if popularity_coverage.exists():
        expected = json.loads(popularity_coverage.read_text())['database_sha256']
        if expected != database_sha256:
            raise ValueError('Classifications were produced from a different database; rerun exp1/popularity first')
    with args.classifications.open(newline='', encoding='utf-8') as f:
        classifications = {row['file_sha']: row['language'] for row in csv.DictReader(f)}
    columns = [row[1] for row in db.execute('pragma table_info(repos)')]
    column = next((c for c in LANGUAGE_COLUMNS if c in columns), None)
    if column is None:
        raise ValueError(f'No programming-language column in repos; found {columns}')
    unmatched = db.execute('''select count(*) from artifacts a left join repos r
        on a.repo_full_name=r.full_name where r.full_name is null''').fetchone()[0]
    if unmatched:
        raise ValueError('Unmatched repositories')
    # Same unit and query as the popularity comparison: distinct repository–hash pairs.
    rows = db.execute(f'''select distinct a.repo_full_name, a.file_sha, r.{column}
        from artifacts a join repos r on a.repo_full_name=r.full_name
        order by a.repo_full_name, a.file_sha''').fetchall()
    missing = {sha for _, sha, _ in rows} - set(classifications)
    if missing:
        raise ValueError(f'{len(missing)} hashes have no classification; rerun exp1/popularity first')
    repo_languages = {repo: normalize(lang) for repo, _, lang in rows}
    groups, kept = choose_groups(repo_languages, args.top)
    pairs = defaultdict(list)
    for repo, sha, _ in rows:
        pairs[(repo, language_group(repo_languages[repo], kept))].append(sha)
    table, binary, repository_rows = summarize(pairs, classifications, groups)
    means, classified_means, excluded_repos = repository_means(repository_rows, groups)
    args.out.mkdir(parents=True, exist_ok=True)
    raw = Counter(repo_languages.values())
    write_csv(args.out / 'programming_language_groups.csv',
              [dict(programming_language=lang, group=language_group(lang, kept), repositories=n)
               for lang, n in sorted(raw.items(), key=lambda x: (-x[1], x[0]))])
    write_csv(args.out / 'language_by_programming_language.csv', table)
    write_csv(args.out / 'english_by_programming_language.csv', binary)
    write_csv(args.out / 'repository_english.csv', repository_rows)
    instances = db.execute('select count(*) from artifacts').fetchone()[0]
    coverage = dict(artifact_instances=instances, unique_hashes=len({sha for _, sha, _ in rows}),
        repository_hash_pairs=len(rows), repositories=len(repo_languages),
        language_column=column, distinct_programming_languages=len(raw)-(NONE in raw),
        no_language_repositories=raw[NONE],
        no_language_pairs=sum(len(h) for (_, g), h in pairs.items() if g == NONE),
        other_group_repositories=sum(n for lang, n in raw.items() if language_group(lang, kept) == OTHER),
        top=args.top, groups=groups,
        database_sha256=database_sha256,
        classifications_sha256=hashlib.file_digest(args.classifications.open('rb'), 'sha256').hexdigest())
    (args.out / 'coverage.json').write_text(json.dumps(coverage, indent=2)+'\n')

    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    labels = [f"{g}\n(n={sum(r['programming_language']==g for r in repository_rows)})" for g in groups]
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8), layout='constrained')
    bottom = [0.0]*len(groups)
    for key, label, color in [('english','English','#4477aa'),('other','Other languages','#228833'),('unknown','Unknown','#bbbbbb')]:
        values = [100*r[key]/r['total'] for r in binary]
        axes[0].bar(labels, values, bottom=bottom, label=label, color=color)
        bottom = [a+b for a,b in zip(bottom,values)]
    axes[0].set_title('Distinct repository–hash pairs')
    axes[0].set_ylabel('Share of skills (%)')
    axes[0].legend(fontsize=8)
    axes[1].bar(labels, means, color='#4477aa')
    axes[1].set_title('Mean repository English percentage')
    axes[1].set_ylabel('English skills / all repository skills (%)')
    for ax in axes:
        ax.set_ylim(0,100)
        ax.set_xlabel('Repository primary programming language (n = repositories)')
        ax.tick_params(axis='x', labelsize=7, labelrotation=60)
    fig.suptitle('Skill language by repository programming language', fontsize=11)
    fig.savefig(args.out / 'language_by_programming_language.png', dpi=160)
    plt.close(fig)

    # Heatmap of the most common non-English languages, to compare full distributions beyond English.
    overall = Counter()
    for row in table:
        overall[row['language']] += row['count']
    shown = [lang for lang, _ in overall.most_common() if lang not in ('en', 'unknown')][:8]
    if shown:
        lookup = {(r['programming_language'], r['language']): r['percent'] for r in table}
        grid = [[lookup[(g, lang)] for lang in shown] for g in groups]
        fig, ax = plt.subplots(figsize=(1.1*len(shown)+2.5, 0.42*len(groups)+1.6), layout='constrained')
        image = ax.imshow(grid, cmap='Blues', aspect='auto')
        ax.set_xticks(range(len(shown)), shown)
        ax.set_yticks(range(len(groups)), groups)
        limit = max(max(row) for row in grid) or 1
        for i, row in enumerate(grid):
            for j, value in enumerate(row):
                ax.text(j, i, f'{value:.1f}', ha='center', va='center', fontsize=7,
                        color='white' if value > limit/2 else 'black')
        ax.set_xlabel('Detected natural language (ISO 639-1)')
        ax.set_ylabel('Repository primary programming language')
        ax.set_title('Non-English skills: share of repository–hash pairs (%)', fontsize=10)
        fig.colorbar(image, ax=ax, label='%')
        fig.savefig(args.out / 'non_english_heatmap.png', dpi=160)
        plt.close(fig)

    lines = ['# Programming-language results', '',
        '| Programming language | Repositories | Repository–hash pairs | English % | Unknown % | Mean repository English % | English % (unknowns removed) | Mean repository English % (unknowns removed) | Top non-English language | Top non-English % |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---|---:|']
    nrepos = {g: sum(r['programming_language']==g for r in repository_rows) for g in groups}
    for row, mean, adjusted_mean in zip(binary, means, classified_means):
        g = row['programming_language']
        adjusted = f"{row['english_percent_classified']:.2f}" if row['english_percent_classified'] != '' else 'N/A'
        adjusted_repo = f"{adjusted_mean:.2f}" if adjusted_mean is not None else 'N/A'
        top_lang = row['top_non_english'] or 'N/A'
        lines.append(f"| {g} | {nrepos[g]} | {row['total']} | {row['english_percent']:.2f} | {100*row['unknown']/row['total']:.2f} | {mean:.2f} | {adjusted} | {adjusted_repo} | {top_lang} | {row['top_non_english_percent']:.2f} |")
    lines += ['', 'Original percentages include unknowns in the denominator. The two adjusted columns exclude unknowns. Repository means give each eligible repository equal weight; repositories with no classified skills are excluded only from the adjusted mean.', '',
        f"Primary language is GitHub's stored `{column}` value. The {args.top} languages with the most repositories are shown separately; "
        f"{coverage['other_group_repositories']} repositories with other languages form {OTHER}. "
        f"{raw[NONE]} repositories with no detected primary language (often documentation-only) form {NONE!r} and are reported rather than excluded. "
        'See programming_language_groups.csv for the full mapping.', '',
        'Natural-language labels are the per-hash classifications from the popularity experiment, verified against the same database fingerprint, so its thresholds and manual validation apply here unchanged.', '',
        'These descriptive associations concern this sample and the stored primary-language metadata. They do not establish causation or represent all GitHub skills. A repository\'s primary language reflects its code by bytes, not necessarily its skills. Reused hashes connect repositories, so observations are not independent and no hypothesis tests are performed. Single-label detection can miss mixed-language content; technical prose and unsupported languages can be misclassified. Thresholds are heuristic and scores are not calibrated accuracy probabilities.']
    lines += ['', 'Repositories excluded from adjusted means (no classified skills): ' + ', '.join(f'{g}: {n}' for g, n in zip(groups, excluded_repos)) + '.']
    named = [(row, mean) for row, mean in zip(binary, means) if row['programming_language'] not in (OTHER, NONE)]
    if named:
        low = min(named, key=lambda x: x[0]['english_percent'])
        high = max(named, key=lambda x: x[0]['english_percent'])
        gap = max(zip(binary, means), key=lambda x: abs(x[0]['english_percent']-x[1]))
        g = gap[0]['programming_language']
        largest = max((r for r in repository_rows if r['programming_language']==g), key=lambda r: r['skills'])
        named_means = [mean for _, mean in named]
        tops = {row['top_non_english'] for row in binary if row['top_non_english']}
        small = [row for row in binary if row['total'] < 200]
        text = []
        if min(row['english_percent'] for row in binary) > 50:
            text.append('English is the majority language in every group. ')
        text.append(
            f"Among the named programming languages, the English share of repository–hash pairs ranges from {low[0]['english_percent']:.2f}% "
            f"({low[0]['programming_language']}) to {high[0]['english_percent']:.2f}% ({high[0]['programming_language']}), a spread of "
            f"{high[0]['english_percent']-low[0]['english_percent']:.2f} percentage points; mean repository English shares range from "
            f"{min(named_means):.2f}% to {max(named_means):.2f}%. ")
        if len(tops) == 1:
            text.append(f"The most common non-English language is {tops.pop()} in every group. ")
        if small:
            text.append(', '.join(f"{r['programming_language']} ({r['total']} pairs)" for r in small)
                        + (' has' if len(small) == 1 else ' have') + ' fewer than 200 repository–hash pairs, so a few repositories can move their percentages by several points. ')
        text.append(
            f"The largest difference between the pair-weighted and repository-weighted English shares is in {g} "
            f"({gap[0]['english_percent']:.2f}% versus {gap[1]:.2f}%). Its largest repository, {largest['repository']}, contributes "
            f"{largest['skills']} of {gap[0]['total']} pairs ({100*largest['skills']/gap[0]['total']:.2f}%) and has {largest['english_percent']:.2f}% English skills. "
            'Where the two summaries disagree, a few large repositories drive the pair-weighted figure, so neither summary alone establishes '
            'that a programming-language community favors a natural language.')
        lines += ['', '## Descriptive observations', '', ''.join(text)]
    table_lines = [line for line in lines if line.startswith('|')]
    table_cells = [[cell.strip() for cell in line.strip('|').split('|')] for line in table_lines]
    write_csv(args.out / 'findings.csv',
              [dict(zip(table_cells[0], cells)) for cells in table_cells[2:]])
    (args.out / 'findings.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps(coverage, indent=2))


if __name__ == '__main__':
    main()