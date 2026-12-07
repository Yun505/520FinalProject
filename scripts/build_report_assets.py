"""Build report tables and figure from saved experiment outputs; no models are refit."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


def read(path):
    with path.open(newline='', encoding='utf-8-sig') as stream:
        return list(csv.DictReader(stream))


def tex(value):
    return str(value).replace('–', '--').replace('&', r'\&').replace('%', r'\%').replace('#', r'\#').replace('_', r'\_')


def table(path, spec, headers, rows):
    text = [r'\begin{tabular}{' + spec + '}', r'\toprule', ' & '.join(headers) + r' \\', r'\midrule']
    text += [' & '.join(tex(v) for v in row) + r' \\' for row in rows]
    text += [r'\bottomrule', r'\end{tabular}']
    path.write_text('\n'.join(text) + '\n')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--repo', type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument('--out', type=Path, default=Path('/tmp/skillcats-report-assets'))
    args = parser.parse_args()
    repo = args.repo.resolve()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    stars = read(repo / 'exp1/popularity/results/findings.csv')
    langs = read(repo / 'exp1/programming_language/results/findings.csv')
    common = ['Repositories', 'Repository–hash pairs', 'English %', 'Unknown %', 'English % (unknowns removed)', 'Mean repository English % (unknowns removed)']
    for name, data, key in [('stars', stars, 'Stars'), ('languages', langs, 'Programming language')]:
        rows = [[r[key]] + [f'{int(r[c]):,}' if c in common[:2] else r[c] for c in common] for r in data]
        table(out / f'{name}.tex', 'lrrrrrr', [key if name == 'stars' else 'Code language', 'Repos.', 'Pairs', r'En.\%', r'Unk.\%', r'Adj.\%', r'Repo adj.\%'], rows)
    models = read(repo / 'exp2/results_rq2_english/models.csv')
    attrition = {r['step']: int(r['rows']) for r in read(repo / 'exp2/results_rq2_english/attrition.csv')}
    descriptions = read(repo / 'exp2/results_rq2_english/descriptives.csv')
    multi_commit_n = next(int(r['n']) for r in descriptions if r['variable'] == 'avg_days_between_commits')
    raw_n = len(read(repo / 'exp1/popularity/results/classifications.csv'))
    stages = [
        ('Raw representative contents', raw_n),
        ('After description/content-quality filters', attrition['rows_in_csv']),
        ('English according to RQ1', attrition['english_by_RQ1_classifier']),
        ('With required repository metadata', attrition['has_stars']),
        ('With usable description words (reuse sample)', attrition['has_description_words']),
        ('Fetched history (maintenance sample)', attrition['maintenance_subset (history_fetched=1)']),
        ('At least two commits (average-gap sample)', multi_commit_n),
    ]
    table(out / 'attrition.tex', 'lr', ['Stage', 'Hashes'], [[label, f'{n:,}'] for label, n in stages])
    names = {'z_log_desc_words': 'Log words (per SD)', 'z_desc_mattr': 'MATTR (per SD)', 'has_action_verb': 'Verb present'}
    outcomes = [('reuse_owners', 'Additional owners'), ('reuse_repos', 'Additional repositories'), ('maint_commits', 'Commits after first')]
    chosen = [r for o, _ in outcomes for r in models if r['outcome'] == o and r['model'] == 'm2_mattr_verb' and r['term'] in names]
    labels = dict(outcomes)
    table(out / 'regression.tex', 'llrrr', ['Outcome', 'Property', 'Rate ratio', r'95\% CI', r'Holm $p$'], [
        [labels[r['outcome']], names[r['term']], f"{float(r['effect']):.2f}", f"{float(r['ci_low']):.2f}--{float(r['ci_high']):.2f}", f"{float(r['p_holm']):.4f}"] for r in chosen])
    desc = read(repo / 'exp2/results_rq2_english/descriptives.csv')
    wanted = {'desc_words': 'Description words', 'desc_unique_words': 'Unique words', 'desc_mattr': 'MATTR', 'n_repos': 'Repositories per hash', 'n_owners': 'Owners per hash', 'commit_count': 'Commit count', 'commit_span_days': 'Commit span (days)', 'avg_days_between_commits': 'Mean commit gap (days)'}
    table(out / 'descriptives.tex', 'lrrrr', ['Measure', '$n$', 'Mean', 'Median', 'IQR'], [
        [wanted[r['variable']], f"{int(r['n']):,}", f"{float(r['mean']):.2f}", f"{float(r['median']):.2f}", f"{float(r['p25']):.2f}--{float(r['p75']):.2f}"] for r in desc if r['variable'] in wanted])
    plt.rcParams.update({'font.family': 'serif', 'font.size': 10, 'pdf.fonttype': 42})
    fig, axes = plt.subplots(1, 3, figsize=(8, 2.7), sharey=True)
    for ax, (outcome, label) in zip(axes, outcomes):
        rows = [next(r for r in chosen if r['outcome'] == outcome and r['term'] == term) for term in names]
        for y, r in zip([2, 1, 0], rows):
            effect, lo, hi = (float(r[k]) for k in ['effect', 'ci_low', 'ci_high'])
            ax.errorbar(effect, y, xerr=[[effect-lo], [hi-effect]], fmt='o', color='black', mfc='black' if float(r['p_holm']) < .05 else 'white', capsize=3)
        ax.axvline(1, color='gray', linestyle='--', linewidth=.8)
        ax.set_xscale('log')
        ax.set_xlim(.5, 4)
        ax.set_xticks([.5, 1, 2, 4], ['0.5', '1', '2', '4'])
        ax.minorticks_off()
        ax.set_title(label, fontsize=10)
        ax.set_xlabel('Rate ratio (95% CI)')
        ax.set_ylim(-.5, 2.5)
        ax.spines[['right', 'top']].set_visible(False)
    axes[0].set_yticks([2, 1, 0], ['Log words', 'MATTR', 'Verb present'])
    fig.tight_layout()
    fig.savefig(out / 'effects.pdf', bbox_inches='tight')
    fig.savefig(out / 'effects.png', dpi=180, bbox_inches='tight')
    plt.close(fig)
    print('Generated all five paper tables and the regression figure from saved CSV files.')


if __name__ == '__main__':
    main()
