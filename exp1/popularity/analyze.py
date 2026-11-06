"""RQ1 popularity comparison. The source SQLite database is opened read-only."""
import argparse
import csv
import hashlib
import html
import json
import random
import re
import sqlite3
from collections import Counter, defaultdict
from importlib.metadata import version
from pathlib import Path

GROUPS = ['0', '1–9', '10–99', '100–999', '1,000+']


def star_group(stars):
    if stars is None:
        return None
    return GROUPS[0 if stars == 0 else 1 if stars < 10 else 2 if stars < 100 else 3 if stars < 1000 else 4]


def clean(text):
    text = re.sub(r'^---\s*\n.*?\n---\s*(?:\n|$)', '', text, count=1, flags=re.S)
    lines, fence = [], None
    for line in text.splitlines():
        marker = re.match(r'^\s*(`{3,}|~{3,})', line)
        if marker:
            if fence is None:
                fence = marker[1][0]
            elif marker[1][0] == fence:
                fence = None
            continue
        if fence or line.startswith(('    ', '\t')):
            continue
        lines.append(line)
    text = '\n'.join(lines)
    text = re.sub(r'`+[^`]*`+', ' ', text)
    text = re.sub(r'!\[[^\]]*\]\([^)]*\)', ' ', text)
    text = re.sub(r'\[([^\]]+)\]\([^)]*\)', r'\1', text)
    text = re.sub(r'https?://\S+|<[^>]*>', ' ', text)
    return re.sub(r'\s+', ' ', html.unescape(text)).strip()


def write_csv(path, rows, fields=None):
    with path.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fields or list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def classify(detector, text):
    letters = sum(c.isalpha() for c in text)
    result = dict(language='unknown', candidate='', score=0.0, margin=0.0,
                  reason='short', letters=letters)
    if letters < 100:
        return result
    # Sample start, middle and end rather than only the opening instructions.
    width = 1000
    offsets = sorted(set([0, max(0, (len(text)-width)//2), max(0, len(text)-width)])) if len(text) > width else [0]
    windows = [text[i:i+width] for i in offsets]
    values = detector.compute_language_confidence_values(' '.join(windows))
    top, second = values[:2]
    result.update(candidate=top.language.iso_code_639_1.name.lower(), score=top.value,
                  margin=top.value-second.value, reason='low_score')
    if top.value < .80 or top.value-second.value < .20:
        return result
    for window in windows:
        if sum(c.isalpha() for c in window) < 100:
            continue
        scores = detector.compute_language_confidence_values(window)
        if scores[0].language != top.language and scores[0].value >= .80:
            result['reason'] = 'window_disagreement'
            return result
    result.update(language=result['candidate'], reason='accepted')
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--db', type=Path, default=Path('agent_skills_sample.db'))
    parser.add_argument('--out', type=Path, default=Path(__file__).parent / 'results')
    args = parser.parse_args()
    from lingua import LanguageDetectorBuilder
    detector = LanguageDetectorBuilder.from_all_languages().with_low_accuracy_mode().build()
    db = sqlite3.connect(args.db.resolve().as_uri() + '?mode=ro', uri=True)
    contents = {}
    for sha, content, description in db.execute('select file_sha, content, description from artifacts order by repo_full_name, path'):
        if not sha:
            raise ValueError('Artifact missing file_sha')
        if content and content.strip():
            if sha in contents and contents[sha][0] != content:
                raise ValueError('Conflicting content for ' + sha)
            contents.setdefault(sha, (content, description or ''))
    pairs = db.execute('''select distinct a.repo_full_name, a.file_sha, r.stars
        from artifacts a join repos r on a.repo_full_name=r.full_name
        order by a.repo_full_name, a.file_sha''').fetchall()
    instances = db.execute('select count(*) from artifacts').fetchone()[0]
    unmatched = db.execute('''select count(*) from artifacts a left join repos r
        on a.repo_full_name=r.full_name where r.full_name is null''').fetchone()[0]
    if unmatched:
        raise ValueError('Unmatched repositories')
    args.out.mkdir(parents=True, exist_ok=True)
    classifications, prose = {}, {}
    for i, sha in enumerate(sorted(contents)):
        body, description = contents[sha]
        text = clean(body)
        description = clean(description)
        if description and description not in text:
            text = description + '\n' + text
        prose[sha] = text
        classifications[sha] = dict(file_sha=sha, **classify(detector, text))
        if (i+1) % 1000 == 0:
            print(f'Classified {i+1}/{len(contents)}', flush=True)
    write_csv(args.out / 'classifications.csv', list(classifications.values()))
    counts, repos, missing = defaultdict(Counter), defaultdict(Counter), set()
    for repo, sha, stars in pairs:
        language = classifications[sha]['language']
        group = star_group(stars)
        if group is None:
            missing.add(repo)
            continue
        counts[group][language] += 1
        repos[(repo, stars, group)][language] += 1
    languages = sorted({lang for c in counts.values() for lang in c})
    table, binary, repository_rows = [], [], []
    for group in GROUPS:
        total = sum(counts[group].values())
        for language in languages:
            n = counts[group][language]
            table.append(dict(star_group=group, language=language, count=n, total=total, percent=100*n/total))
        en, unknown = counts[group]['en'], counts[group]['unknown']
        binary.append(dict(star_group=group, total=total, english=en, other=total-en-unknown,
                           unknown=unknown, english_percent=100*en/total,
                           english_percent_classified=100*en/(total-unknown) if total>unknown else ''))
    for (repo, stars, group), counter in repos.items():
        total = sum(counter.values())
        repository_rows.append(dict(repository=repo, stars=stars, star_group=group,
            skills=total, unknown=counter['unknown'], english_percent=100*counter['en']/total,
            english_percent_classified=100*counter['en']/(total-counter['unknown']) if total>counter['unknown'] else ''))
    write_csv(args.out / 'language_by_stars.csv', table)
    write_csv(args.out / 'english_by_stars.csv', binary)
    write_csv(args.out / 'repository_english.csv', repository_rows)
    rng = random.Random(520)
    hashes = sorted(classifications)
    random_sample = rng.sample(hashes, min(30, len(hashes)))
    uncertain = [s for s in hashes if classifications[s]['language']=='unknown' and s not in random_sample]
    other = [s for s in hashes if classifications[s]['language'] not in ('en', 'unknown') and s not in random_sample]
    review = []
    for stratum, pool, n in [('random', random_sample, 30), ('unknown', uncertain, 15), ('other', other, 15)]:
        for sha in pool if stratum=='random' else rng.sample(pool, min(n,len(pool))):
            review.append(dict(stratum=stratum, **classifications[sha], prose=prose[sha],
                               human_language='', reviewer_notes=''))
    write_csv(args.out / 'manual_review.csv', review)
    coverage = dict(artifact_instances=instances, unique_hashes=len(contents), repository_hash_pairs=len(pairs),
        repositories=len({r for r, _, _ in pairs}), missing_star_repositories=len(missing),
        missing_star_instances=db.execute('''select count(*) from artifacts a join repos r
          on a.repo_full_name=r.full_name where r.stars is null''').fetchone()[0],
        missing_star_pairs=sum(stars is None for _,_,stars in pairs),
        hash_languages=dict(Counter(c['language'] for c in classifications.values())),
        unknown_reasons=dict(Counter(c['reason'] for c in classifications.values() if c['language']=='unknown')),
        database_sha256=hashlib.file_digest(args.db.open('rb'), 'sha256').hexdigest(),
        detector_version=version('lingua-language-detector'), seed=520)
    (args.out / 'coverage.json').write_text(json.dumps(coverage, indent=2)+'\n')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), layout='constrained')
    bottom = [0.0]*len(GROUPS)
    for key, label, color in [('english','English','#4477aa'),('other','Other languages','#228833'),('unknown','Unknown','#bbbbbb')]:
        values = [100*r[key]/r['total'] for r in binary]
        axes[0].bar(GROUPS, values, bottom=bottom, label=label, color=color)
        bottom = [a+b for a,b in zip(bottom,values)]
    axes[0].set_title('Distinct repository–hash pairs')
    axes[0].set_ylabel('Share of skills (%)')
    axes[0].legend(fontsize=8)
    means = [sum(r['english_percent'] for r in repository_rows if r['star_group']==g)/sum(r['star_group']==g for r in repository_rows) for g in GROUPS]
    classified_means = []
    excluded_repos = []
    for group in GROUPS:
        eligible = [r['english_percent_classified'] for r in repository_rows
                    if r['star_group']==group and r['english_percent_classified'] != '']
        classified_means.append(sum(eligible)/len(eligible) if eligible else None)
        excluded_repos.append(sum(r['star_group']==group and r['english_percent_classified']=='' for r in repository_rows))
    axes[1].bar(GROUPS, means, color='#4477aa')
    axes[1].set_title('Mean repository English percentage')
    axes[1].set_ylabel('English skills / all repository skills (%)')
    for ax in axes:
        ax.set_ylim(0,100)
        ax.set_xlabel('GitHub stars')
    fig.suptitle('Skill language by repository popularity', fontsize=11)
    fig.savefig(args.out / 'language_by_stars.png', dpi=160)
    plt.close(fig)
    lines = ['# Popularity results', '',
        '| Stars | Repositories | Repository–hash pairs | English % | Unknown % | Mean repository English % | English % (unknowns removed) | Mean repository English % (unknowns removed) |',
        '|---|---:|---:|---:|---:|---:|---:|---:|']
    for row, mean, adjusted_mean in zip(binary, means, classified_means):
        g = row['star_group']
        nrepos = sum(r['star_group']==g for r in repository_rows)
        adjusted = f"{row['english_percent_classified']:.2f}" if row['english_percent_classified'] != '' else 'N/A'
        adjusted_repo = f"{adjusted_mean:.2f}" if adjusted_mean is not None else 'N/A'
        lines.append(f"| {g} | {nrepos} | {row['total']} | {row['english_percent']:.2f} | {100*row['unknown']/row['total']:.2f} | {mean:.2f} | {adjusted} | {adjusted_repo} |")
    lines += ['', 'Original percentages include unknowns in the denominator. The two adjusted columns exclude unknowns. Repository means give each eligible repository equal weight; repositories with no classified skills are excluded only from the adjusted mean.', '',
        f'Excluded {len(missing)} repositories with missing stars; see coverage.json for occurrence and pair counts.', '',
        'These descriptive associations concern this sample and the stored star counts. They do not establish causation or represent all GitHub skills. Reused hashes connect repositories, so observations are not independent. Single-label detection can miss mixed-language content; technical prose and unsupported languages can be misclassified. Thresholds are heuristic and scores are not calibrated accuracy probabilities.']
    lines += ['', 'Repositories excluded from adjusted means (no classified skills): ' + ', '.join(f'{g}: {n}' for g, n in zip(GROUPS, excluded_repos)) + '.']
    largest = max((r for r in repository_rows if r['star_group']==GROUPS[-1]), key=lambda r:r['skills'])
    lines += ['', '## Descriptive observations', '',
        'The automated estimates do not increase steadily with stars. In the 1,000+ group, English is '
        f"{binary[-1]['english_percent']:.2f}% of repository–hash pairs, while the mean repository English share is {means[-1]:.2f}%. "
        f"The largest repository in that group, {largest['repository']}, contributes {largest['skills']} of {binary[-1]['total']} pairs "
        f"and has {largest['english_percent']:.2f}% English skills. This concentration makes the counting unit consequential; "
        'neither summary alone establishes that more popular repositories favor English.']
    table_lines = [line for line in lines if line.startswith('|')]
    table_cells = [[cell.strip() for cell in line.strip('|').split('|')] for line in table_lines]
    write_csv(args.out / 'findings.csv',
              [dict(zip(table_cells[0], cells)) for cells in table_cells[2:]])
    (args.out / 'findings.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps(coverage, indent=2))


if __name__ == '__main__':
    main()
