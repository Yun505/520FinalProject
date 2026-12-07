"""RQ2 analysis on skills_clean.csv: description properties vs. reuse and maintenance.

Steps: descriptives -> Spearman (Holm-adjusted) -> negative binomial / OLS models with controls
(owner-clustered SEs) -> robustness variants -> repeated random owner-level half-samples for stability.
Unit: one row per unique file_sha (as built by build_dataset.py). Reads the CSV only; nothing is modified.
"""
import argparse
import csv
import hashlib
import json
import textwrap
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 520
PREDICTORS = ['desc_chars', 'desc_words', 'desc_unique_words', 'desc_mattr', 'n_action_verbs', 'has_action_verb']
REUSE_OUTCOMES = ['n_repos', 'n_owners']
MAINT_OUTCOMES = ['commit_count', 'commit_span_days', 'avg_days_between_commits']
INTEREST = ['z_log_desc_words', 'z_desc_mattr', 'z_desc_unique_words', 'has_action_verb', 'z_n_action_verbs']


def zs(s):
    sd = s.std()
    return (s - s.mean()) / sd if sd and sd == sd else s * 0.0


def write_csv(path, rows):
    rows = list(rows)
    if rows:
        pd.DataFrame(rows).to_csv(path, index=False)


def prepare(args):
    df = pd.read_csv(args.csv)
    attrition = [('rows_in_csv', len(df))]
    if args.classifications:
        lang = pd.read_csv(args.classifications)[['file_sha', 'language']]
        lang = lang.rename(columns={'language': 'skill_language'})
        df = df.merge(lang, on='file_sha', how='left', validate='one_to_one')
        if df['skill_language'].isna().any():
            raise ValueError('Some skill hashes have no natural-language classification')
        df = df[df['skill_language'] == 'en']
        attrition.append(('english_by_RQ1_classifier', len(df)))
    else:
        df = df[df['desc_non_ascii_ratio'].fillna(1) <= args.max_non_ascii]
        attrition.append((f'non_ascii_ratio<={args.max_non_ascii}', len(df)))
    df = df[df['metadata_missing'] == 0]
    attrition.append(('has_stars', len(df)))
    df = df.dropna(subset=['desc_mattr']).copy()
    attrition.append(('has_description_words', len(df)))
    df['owner'] = df['repo_name'].str.split('/').str[0]
    df['log_desc_words'] = np.log1p(df['desc_words'])
    df['log_age'] = np.log1p(df['skill_age_days'])
    df['reuse_repos'] = df['n_repos'] - 1      # every skill is in >= 1 repo by construction
    df['reuse_owners'] = df['n_owners'] - 1
    df['maint_commits'] = df['commit_count'] - 1  # commits after the first
    df['log_span'] = np.log1p(df['commit_span_days'])
    for c in ['log_desc_words', 'desc_mattr', 'desc_unique_words', 'n_action_verbs',
              'log_body_chars', 'log_stars', 'log_age']:
        df['z_' + c] = zs(df[c])
    maint = df[df['history_fetched'] == 1].copy()
    for c in ['log_desc_words', 'desc_mattr', 'desc_unique_words', 'n_action_verbs',
              'log_body_chars', 'log_stars', 'log_age']:
        maint['z_' + c] = zs(maint[c])  # re-standardise on the subset so coefficients are per SD of this sample
    attrition.append(('maintenance_subset (history_fetched=1)', len(maint)))
    return df, maint, attrition


def fit_model(d, y, rhs, kind):
    """Return dict(params, bse, p, ci_low, ci_high, n, alpha, converged) or None on failure."""
    import statsmodels.formula.api as smf
    rhs = [r for r in rhs if d[r].nunique() > 1]
    d = d.dropna(subset=[y] + rhs)
    if len(d) < 50:
        return None
    groups = pd.factorize(d['owner'])[0]
    formula = f'{y} ~ ' + ' + '.join(rhs)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            if kind == 'nb':
                model = smf.negativebinomial(formula, data=d)
                try:
                    fit = model.fit(maxiter=300, disp=0, cov_type='cluster', cov_kwds={'groups': groups})
                except Exception:
                    fit = model.fit(method='bfgs', maxiter=500, disp=0, cov_type='cluster', cov_kwds={'groups': groups})
                converged = bool(fit.mle_retvals.get('converged', True))
            else:
                fit = smf.ols(formula, data=d).fit(cov_type='cluster', cov_kwds={'groups': groups})
                converged = True
    except Exception:
        return None
    ci = fit.conf_int()
    names = [n for n in fit.params.index if n != 'alpha']
    return dict(n=len(d), converged=converged,
                alpha=float(fit.params['alpha']) if 'alpha' in fit.params.index else np.nan,
                terms={n: dict(coef=fit.params[n], se=fit.bse[n], p=fit.pvalues[n],
                               lo=ci.loc[n, 0], hi=ci.loc[n, 1]) for n in names})


def holm(ps):
    ps = [1.0 if p != p else p for p in ps]
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj, run = [0.0] * len(ps), 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - rank) * ps[i]))
        adj[i] = run
    return adj


LABELS = {'desc_chars': 'Description length (characters)', 'desc_words': 'Description length (words)',
          'desc_unique_words': 'Unique words', 'desc_mattr': 'Lexical diversity (MATTR)',
          'n_action_verbs': 'Action-verb count', 'has_action_verb': 'Has an action verb (0/1)'}
REUSE_COLS = [('n_repos', 'Repositories\ncontaining the content'), ('n_owners', 'Distinct owners\ncontaining the content')]
MAINT_COLS = [('commit_count', 'Commit count'), ('commit_span_days', 'Commit span\n(days, first to latest)'),
              ('avg_days_between_commits', 'Average days\nbetween commits')]
DESC_TERMS = [('z_log_desc_words', 'Description length\n(log words, per SD)'),
              ('z_desc_mattr', 'Lexical diversity\n(MATTR, per SD)'),
              ('has_action_verb', 'Has action verb\n(yes vs. no)')]
CONTROL_TERMS = [('z_log_body_chars', 'CONTROL: skill body size\n(log characters, per SD)'),
                 ('z_log_stars', 'CONTROL: repository stars\n(log, per SD)'),
                 ('z_log_age', 'CONTROL: skill age\n(log days, per SD)')]


def caption_layout(ncols, width, height, caption, cap_height=1.15):
    """Figure with ncols plot panels on top and a wrapped caption underneath."""
    import matplotlib.pyplot as plt
    fig = plt.figure(figsize=(width, height + cap_height), layout='constrained')
    gs = fig.add_gridspec(2, ncols, height_ratios=[height, cap_height])
    axes = [fig.add_subplot(gs[0, i]) for i in range(ncols)]
    cap = fig.add_subplot(gs[1, :])
    cap.axis('off')
    wrapped = '\n'.join(textwrap.fill(par, width=int(width * 12.5)) for par in caption.split('\n'))
    cap.text(0, 1, wrapped, va='top', ha='left', fontsize=8.5, linespacing=1.35)
    return fig, axes


def spearman_figure(res, group, outcomes, path, caption, limit):
    import matplotlib.pyplot as plt
    fig, (ax,) = caption_layout(1, 4.6 + 1.5 * len(outcomes), 4.2, caption, cap_height=1.5)
    sub = res[res['group'] == group]
    mat = np.array([[sub[(sub.outcome == o) & (sub.predictor == p)]['rho'].iloc[0] for o, _ in outcomes]
                    for p in LABELS], dtype=float)
    im = ax.imshow(mat, cmap='RdBu_r', vmin=-limit, vmax=limit, aspect='auto')
    for i, p in enumerate(LABELS):
        for j, (o, _) in enumerate(outcomes):
            r = sub[(sub.outcome == o) & (sub.predictor == p)].iloc[0]
            if r['rho'] == r['rho']:
                star = '*' if r['p_holm'] < 0.05 else ''
                ax.text(j, i, f"{r['rho']:.2f}{star}", ha='center', va='center', fontsize=10,
                        color='white' if abs(r['rho']) > 0.65 * limit else 'black')
            else:
                ax.text(j, i, 'n/a', ha='center', va='center', fontsize=9, color='gray')
    ns = {o: int(sub[sub.outcome == o]['n'].max()) for o, _ in outcomes}
    ax.set_xticks(range(len(outcomes)))
    ax.set_xticklabels([f"{lab}\n(n = {ns[o]:,})" for o, lab in outcomes], fontsize=9)
    ax.xaxis.tick_top()
    ax.set_yticks(range(len(LABELS)))
    ax.set_yticklabels(list(LABELS.values()), fontsize=9)
    ax.tick_params(length=0)
    fig.colorbar(im, ax=ax, label='Spearman rho', shrink=0.8)
    fig.suptitle(f"Spearman correlations: description properties vs. {group}", fontsize=11)
    fig.savefig(path, dpi=160)
    plt.close(fig)


def forest(ax, fit, ranges, title, with_age):
    """Rate-ratio plot: description properties (blue), controls (gray), half-sample ranges (red)."""
    from matplotlib.ticker import FixedFormatter, FixedLocator, NullLocator
    by_term = {r['term']: r for r in fit['rows']}
    items = [(t, lab, False) for t, lab in DESC_TERMS if t in by_term]
    items += [(t, lab, True) for t, lab in CONTROL_TERMS if t in by_term and (t != 'z_log_age' or with_age)]
    ypos, labels, y = [], [], 0
    for k, (t, lab, is_control) in enumerate(items):
        if is_control and (k == 0 or not items[k - 1][2]):
            y += 0.6
            ax.axhline(y - 0.5, color='lightgray', lw=1)
        r = by_term[t]
        color = '#888888' if is_control else '#2b5a8a'
        sig = not (r['lo'] <= 1 <= r['hi'])
        ax.errorbar(r['rr'], y, xerr=[[r['rr'] - r['lo']], [r['hi'] - r['rr']]], fmt='o', color=color, capsize=3,
                    markerfacecolor=color if sig else 'white', markersize=7, zorder=3)
        if t in ranges:
            ax.plot(ranges[t], [y + 0.25] * 2, color='#cc6677', lw=3, alpha=.85, solid_capstyle='butt')
        ax.annotate(f"{r['rr']:.2f}", (r['hi'], y), xytext=(6, 0), textcoords='offset points', va='center',
                    fontsize=8, color=color)
        ypos.append(y)
        labels.append(lab)
        y += 1
    ax.axvline(1, color='black', ls='--', lw=1)
    ax.set_xscale('log')
    lows = [by_term[t]['lo'] for t, _, _ in items] + [ranges[t][0] for t, _, _ in items if t in ranges]
    highs = [by_term[t]['hi'] for t, _, _ in items] + [ranges[t][1] for t, _, _ in items if t in ranges]
    lo, hi = min(min(lows), 0.8), max(max(highs), 1.25)
    ax.set_xlim(lo / 1.1, hi * 1.35)  # room for the value labels
    ticks = [t for t in (0.25, 0.5, 0.67, 0.8, 1, 1.25, 1.5, 2, 3, 4, 6, 10, 20) if lo / 1.1 <= t <= hi * 1.35]
    ax.xaxis.set_major_locator(FixedLocator(ticks))
    ax.xaxis.set_major_formatter(FixedFormatter([f'{t:g}' for t in ticks]))
    ax.xaxis.set_minor_locator(NullLocator())
    ax.set_yticks(ypos)
    ax.set_yticklabels(labels, fontsize=8.5)
    ax.invert_yaxis()
    ax.set_xlabel('Rate ratio (log scale; 1 = no association)')
    ax.set_title(f"{title}\n(n = {fit['n']:,})", fontsize=10)


def nb_figure(panels, path, caption, with_age):
    """panels: list of (fit dict or None, ranges dict, title)."""
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    fig, axes = caption_layout(len(panels), max(9.0, 5.6 * len(panels)), 4.4, caption, cap_height=2.3)
    for ax, (fit, ranges, title) in zip(axes, panels):
        if fit is None:
            ax.axis('off')
            ax.set_title(f'{title}\n(model could not be fit)', fontsize=10)
            continue
        forest(ax, fit, ranges, title, with_age)
    handles = [Line2D([], [], marker='o', color='#2b5a8a', label='Full-sample estimate (95% CI)'),
               Line2D([], [], color='#cc6677', lw=3, label='Random half-samples (2.5–97.5%)')]
    axes[0].legend(handles=handles, fontsize=7.5, loc='upper center', bbox_to_anchor=(0.5, -0.2), ncol=2, frameon=False)
    fig.suptitle('Negative binomial regression: description properties with controls held fixed', fontsize=11)
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--csv', type=Path, default=Path('skills_clean.csv'))
    p.add_argument('--out', type=Path, default=Path(__file__).parent / 'results_rq2_analysis')
    p.add_argument('--classifications', type=Path, default=None,
                   help='RQ1 classifications.csv; keeps language == en (otherwise a non-ASCII ratio filter is used)')
    p.add_argument('--max-non-ascii', type=float, default=0.3)
    p.add_argument('--subsets', type=int, default=200, help='number of random owner-level half-samples')
    p.add_argument('--cap-percentile', type=float, default=99, help='robustness: drop skills above this n_repos percentile')
    args = p.parse_args()
    from scipy import stats
    import statsmodels
    args.out.mkdir(parents=True, exist_ok=True)
    df, maint, attrition = prepare(args)
    write_csv(args.out / 'attrition.csv', [dict(step=k, rows=v) for k, v in attrition])
    if len(df) < 100:
        raise SystemExit('Too few rows after filtering; see attrition.csv')

    # ---- 1. Descriptives ----
    desc_rows = []
    for pool_name, pool, cols in [('all', df, PREDICTORS + REUSE_OUTCOMES + ['body_chars', 'stars']),
                                  ('history', maint, MAINT_OUTCOMES + ['skill_age_days'])]:
        for c in cols:
            s = pool[c].dropna()
            desc_rows.append(dict(pool=pool_name, variable=c, n=len(s), mean=s.mean(), median=s.median(),
                                  p25=s.quantile(.25), p75=s.quantile(.75), max=s.max(),
                                  share_at_minimum=(s == s.min()).mean(), variance_over_mean=s.var() / s.mean() if s.mean() else np.nan))
    write_csv(args.out / 'descriptives.csv', desc_rows)
    verb_share = float(df['has_action_verb'].mean())
    df[PREDICTORS].corr(method='spearman').to_csv(args.out / 'predictor_correlations.csv')

    # ---- 2. Spearman ----
    sp_rows = []
    for pool, outs in [(df, REUSE_OUTCOMES), (maint, MAINT_OUTCOMES)]:
        for o in outs:
            for pr in PREDICTORS:
                d = pool[[pr, o]].dropna()
                rho, pv = stats.spearmanr(d[pr], d[o]) if d[pr].nunique() > 1 and d[o].nunique() > 1 else (np.nan, np.nan)
                sp_rows.append(dict(group='reuse' if pool is df else 'maintenance', outcome=o, predictor=pr, n=len(d), rho=rho, p=pv))
    for r, adj in zip(sp_rows, holm([r['p'] for r in sp_rows])):
        r['p_holm'] = adj
    write_csv(args.out / 'spearman.csv', sp_rows)

    # ---- 3. Models ----
    controls = ['z_log_body_chars', 'z_log_stars']
    specs = {  # model id -> predictors of interest
        'm1_length': ['z_log_desc_words'],
        'm2_mattr_verb': ['z_log_desc_words', 'z_desc_mattr', 'has_action_verb'],
        'm2b_unique_verb': ['z_log_desc_words', 'z_desc_unique_words', 'has_action_verb']}
    outcomes = [('reuse_owners', df, 'nb', []), ('reuse_repos', df, 'nb', []),
                ('maint_commits', maint, 'nb', ['z_log_age']), ('log_span', maint, 'ols', ['z_log_age'])]
    model_rows, vif_rows, fits = [], [], {}

    def record(model_id, outcome, d, kind, rhs, group='main'):
        f = fit_model(d, outcome, rhs, kind)
        if f is None:
            model_rows.append(dict(group=group, model=model_id, outcome=outcome, term='FAILED'))
            return None
        for term, t in f['terms'].items():
            model_rows.append(dict(group=group, model=model_id, outcome=outcome, family=kind, n=f['n'], term=term,
                                   coef=t['coef'], effect=np.exp(t['coef']) if kind == 'nb' else t['coef'],
                                   ci_low=np.exp(t['lo']) if kind == 'nb' else t['lo'],
                                   ci_high=np.exp(t['hi']) if kind == 'nb' else t['hi'],
                                   se=t['se'], p=t['p'], alpha=f['alpha'], converged=f['converged']))
        return f

    for outcome, pool, kind, extra in outcomes:
        for model_id, preds in specs.items():
            rhs = preds + controls + extra
            fits[(outcome, model_id)] = record(model_id, outcome, pool, kind, rhs)
            if outcome == 'reuse_owners':
                d = pool.dropna(subset=rhs)
                import statsmodels.api as sm
                from statsmodels.stats.outliers_influence import variance_inflation_factor
                X = sm.add_constant(d[[r for r in rhs if d[r].nunique() > 1]].astype(float))
                vif_rows += [dict(model=model_id, term=c, vif=variance_inflation_factor(X.values, i))
                             for i, c in enumerate(X.columns) if c != 'const']
        # robustness variants of the full model
        rhs = specs['m2_mattr_verb'] + controls + extra
        if kind == 'nb' and outcome.startswith('reuse'):
            cap = pool['n_repos'].quantile(args.cap_percentile / 100)
            record('m2_drop_mass_copied', outcome, pool[pool['n_repos'] <= cap], kind, rhs, 'robustness')
        record('m2_verb_count', outcome, pool, kind,
               ['z_log_desc_words', 'z_desc_mattr', 'z_n_action_verbs'] + controls + extra, 'robustness')
    # Holm across the predictor-of-interest terms of the main models
    idx = [i for i, r in enumerate(model_rows) if r['group'] == 'main' and r.get('term') in INTEREST]
    for i, adj in zip(idx, holm([model_rows[i]['p'] for i in idx])):
        model_rows[i]['p_holm'] = adj
    write_csv(args.out / 'models.csv', model_rows)
    write_csv(args.out / 'vif.csv', vif_rows)

    # ---- 4. Random owner-level half-samples ----
    rng = np.random.default_rng(SEED)
    stab_sp, stab_nb, failures = [], [], 0
    sp_targets = [(df, 'n_owners'), (df, 'n_repos'), (maint, 'commit_count'), (maint, 'commit_span_days'),
                  (maint, 'avg_days_between_commits')]
    nb_targets = [('reuse_owners', df, 'nb', []), ('reuse_repos', df, 'nb', []), ('maint_commits', maint, 'nb', ['z_log_age'])]
    for k in range(args.subsets):
        for pool, o in sp_targets:
            owners = pool['owner'].unique()
            keep = set(rng.choice(owners, size=len(owners) // 2, replace=False))
            half = pool[pool['owner'].isin(keep)]
            for pr in PREDICTORS:
                d = half[[pr, o]].dropna()
                if d[pr].nunique() > 1 and d[o].nunique() > 1:
                    stab_sp.append(dict(run=k, outcome=o, predictor=pr, value=stats.spearmanr(d[pr], d[o])[0]))
        for o, pool, kind, extra in nb_targets:
            owners = pool['owner'].unique()
            keep = set(rng.choice(owners, size=len(owners) // 2, replace=False))
            f = fit_model(pool[pool['owner'].isin(keep)], o, specs['m2_mattr_verb'] + controls + extra, kind)
            if f is None or not f['converged']:
                failures += 1
                continue
            for term, t in f['terms'].items():
                stab_nb.append(dict(run=k, outcome=o, term=term, coef=t['coef'], p=t['p']))

    def stability(rows, keys, value, full):
        if not rows:
            return []
        s = pd.DataFrame(rows)
        out = []
        for key, g in s.groupby(keys):
            key = key if isinstance(key, tuple) else (key,)
            ref = full.get(key, np.nan)
            same = (np.sign(g[value]) == np.sign(ref)).mean() if ref == ref and ref != 0 else np.nan
            row = dict(zip(keys, key), runs=len(g), full_sample=ref, median=g[value].median(),
                       q025=g[value].quantile(.025), q975=g[value].quantile(.975), share_same_sign_as_full=same)
            if 'p' in g:
                row['share_p_below_05'] = (g['p'] < .05).mean()
            out.append(row)
        return out
    full_sp = {(r['outcome'], r['predictor']): r['rho'] for r in sp_rows}
    full_nb = {(r['outcome'], r['term']): r['coef'] for r in model_rows
               if r['group'] == 'main' and r['model'] == 'm2_mattr_verb' and 'coef' in r}
    stab_sp_rows = stability(stab_sp, ['outcome', 'predictor'], 'value', full_sp)
    stab_nb_rows = stability(stab_nb, ['outcome', 'term'], 'coef', full_nb)
    write_csv(args.out / 'stability_spearman.csv', stab_sp_rows)
    write_csv(args.out / 'stability_models.csv', stab_nb_rows)

    def f3(x, d=3):
        return '' if x is None or (isinstance(x, float) and np.isnan(x)) else f'{x:.{d}f}'

    # ---- 5. Figures (each carries a short description) ----
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    res = pd.DataFrame(sp_rows)
    limit = max(0.2, float(np.nanmax(np.abs(res['rho']))))
    n_tests = len(sp_rows)
    sp_note = ('Each cell is the Spearman rank correlation (rho) between a description property (rows) and an outcome (columns). '
               'Red = positive, blue = negative, white = no association; * = still significant after Holm correction across all '
               f'{n_tests} correlations tested. Rho ranks the values, so it is not distorted by a few heavily copied or edited skills. '
               'These are simple pairwise correlations with no controls, and they show association, not cause. ')
    cap_sp_reuse = sp_note + (f'Reuse = how many repositories (left) or distinct owners (right) contain identical content. All {len(df):,} skills.')
    cap_sp_maint = sp_note + ('Maintenance = commits to the skill file, days from its first to latest commit, and average days between commits. '
                              f'Only skills with commit history are included ({len(maint):,}); the average gap exists only for skills with 2+ commits, '
                              'so its n is smaller.')
    spearman_figure(res, 'reuse', REUSE_COLS, args.out / 'spearman_reuse.png', cap_sp_reuse, limit)
    spearman_figure(res, 'maintenance', MAINT_COLS, args.out / 'spearman_maintenance.png', cap_sp_maint, limit)

    def nb_fit(outcome):
        rows = [r for r in model_rows if r['group'] == 'main' and r['model'] == 'm2_mattr_verb'
                and r['outcome'] == outcome and 'coef' in r]
        if not rows:
            return None
        return dict(n=rows[0]['n'], rows=[dict(term=r['term'], rr=r['effect'], lo=r['ci_low'], hi=r['ci_high']) for r in rows])

    def nb_ranges(outcome):
        return {r['term']: (float(np.exp(r['q025'])), float(np.exp(r['q975']))) for r in stab_nb_rows if r['outcome'] == outcome}
    nb_common = ('Each point is the rate ratio from a negative binomial regression, a model for counts where a few values are very large. '
                 'A rate ratio above 1 (right of the dashed line) means a higher expected count for each one-standard-deviation increase in the '
                 'property (for the verb flag: skills with an action verb vs. without). Bars are 95% confidence intervals with standard errors '
                 'clustered by repository owner; filled points have intervals that exclude 1. Blue rows are the description properties of interest. '
                 f'Red bars show the range of the estimate across {args.subsets} random half-samples drawn by owner: a bar that stays on one side of 1 '
                 'means the direction held regardless of which owners were sampled. ')
    cap_nb_reuse = nb_common + ('Gray rows are the CONTROLS held fixed in the same model: skill body size and repository stars, so the blue estimates are '
                                'what remains after accounting for them. Outcomes are counted as extra copies (repositories or owners minus 1). '
                                f'All {len(df):,} skills.')
    cap_nb_maint = nb_common + ('Gray rows are the CONTROLS held fixed in the same model: skill body size, repository stars and skill age (newer skills have had '
                                'less time to collect commits). The outcome is commits after the first. '
                                f'Only skills with commit history ({len(maint):,}).')
    nb_figure([(nb_fit('reuse_owners'), nb_ranges('reuse_owners'), 'Reuse: extra owners (n_owners − 1)'),
               (nb_fit('reuse_repos'), nb_ranges('reuse_repos'), 'Reuse: extra repositories (n_repos − 1)')],
              args.out / 'nb_reuse.png', cap_nb_reuse, False)
    nb_figure([(nb_fit('maint_commits'), nb_ranges('maint_commits'), 'Maintenance: commits after the first')],
              args.out / 'nb_maintenance.png', cap_nb_maint, True)

    cap_q = ('Skills are split into five equal groups by description length (Q1 = shortest, Q5 = longest). Left: the share of skills found under more than '
             'one owner. Right: mean commits after the first (skills with commit history only). These are raw group averages with no controls, so they '
             'show the overall pattern but not the effect of length once body size, stars and age are held fixed.')
    fig, axes = caption_layout(2, 10, 3.8, cap_q, cap_height=1.0)
    for ax, pool, col, title, ylab in [
            (axes[0], df, 'n_owners', 'Share of skills reused across owners', '% of skills'),
            (axes[1], maint, 'maint_commits', 'Mean maintenance commits', 'Commits after the first')]:
        q = pd.qcut(pool['desc_words'].rank(method='first'), 5, labels=[f'Q{i}' for i in range(1, 6)])
        vals = (pool.groupby(q, observed=True)[col].apply(lambda s: 100 * (s > 1).mean()) if col == 'n_owners'
                else pool.groupby(q, observed=True)[col].mean())
        ax.bar(vals.index.astype(str), vals.values, color='#4477aa' if col == 'n_owners' else '#228833')
        ax.set_title(title)
        ax.set_ylabel(ylab)
        ax.set_xlabel('Description length quintile')
    fig.savefig(args.out / 'length_quintiles.png', dpi=160)
    plt.close(fig)
    figs = [('spearman_reuse.png', cap_sp_reuse), ('spearman_maintenance.png', cap_sp_maint),
            ('nb_reuse.png', cap_nb_reuse), ('nb_maintenance.png', cap_nb_maint), ('length_quintiles.png', cap_q)]
    (args.out / 'figure_descriptions.md').write_text('\n'.join(
        ['# Figure descriptions', ''] + [x for n, c in figs for x in (f'## {n}', '', f'![{n}]({n})', '', c, '')]))

    # ---- Tested findings: a rule-based summary of the full model, half-samples and robustness check ----
    def find_row(outcome, term, model='m2_mattr_verb', group='main'):
        return next((r for r in model_rows if r['group'] == group and r['model'] == model and r['outcome'] == outcome
                     and r.get('term') == term and 'coef' in r), None)
    tested = []
    for outcome in ['reuse_owners', 'reuse_repos', 'maint_commits']:
        for term, label in DESC_TERMS:
            r = find_row(outcome, term)
            if not r:
                continue
            s = next((x for x in stab_nb_rows if x['outcome'] == outcome and x['term'] == term), None)
            rb = find_row(outcome, term, 'm2_drop_mass_copied', 'robustness')
            same = s['share_same_sign_as_full'] if s else np.nan
            rb_ok = None if rb is None else bool(np.sign(rb['coef']) == np.sign(r['coef']) and rb['p'] < .05)
            sig = r.get('p_holm', r['p']) < .05
            if not sig:
                verdict = 'Not significant after Holm correction'
            elif same != same:
                verdict = 'Significant (stability not tested)'
            elif same >= .95 and rb_ok in (True, None):
                verdict = 'Supported: ' + ('higher' if r['effect'] > 1 else 'lower') + ' with this property'
            else:
                verdict = 'Significant but not stable'
            tested.append({'Outcome': outcome, 'Property': label.replace('\n', ' '),
                           'Rate ratio (95% CI)': f"{r['effect']:.2f} ({r['ci_low']:.2f}–{r['ci_high']:.2f})",
                           'p (unadjusted)': f3(r['p'], 4), 'Holm p': f3(r.get('p_holm', r['p']), 4),
                           'Same sign in half-samples': f3(same, 2),
                           'Holds without mass-copied skills': 'n/a' if rb_ok is None else ('yes' if rb_ok else 'no'),
                           'Verdict': verdict})
    write_csv(args.out / 'tested_findings.csv', tested)
    tested_lines = ['## Tested findings (summary)', '',
                    'Each row is one description property in the full model, with controls held fixed (body size and stars; plus skill age for maintenance). '
                    'The Holm correction covers every description-property test in the main models (all outcomes and model versions), so it is deliberately strict. A property is labelled **Supported** only if it (1) is significant after Holm correction, (2) keeps the same sign in at least 95% of '
                    'the random half-samples, and (3) for reuse outcomes, stays significant with the same sign after dropping the most heavily copied skills. '
                    'This is a rule of thumb for how much confidence to place in an association, not a proof of cause.', '']
    if tested:
        keys = list(tested[0])
        tested_lines += ['| ' + ' | '.join(keys) + ' |', '|---|---|---|---:|---:|---:|---|---|']
        tested_lines += ['| ' + ' | '.join(str(t[k]) for k in keys) + ' |' for t in tested]

    # ---- 6. Coverage + findings ----
    coverage = dict(attrition=dict(attrition), has_action_verb_share=verb_share, seed=SEED, subsets=args.subsets,
                    subset_failures=failures, statsmodels=statsmodels.__version__,
                    csv_sha256=hashlib.file_digest(args.csv.open('rb'), 'sha256').hexdigest(),
                    english_filter='RQ1 classifier' if args.classifications else f'non_ascii_ratio<={args.max_non_ascii}')
    (args.out / 'coverage.json').write_text(json.dumps(coverage, indent=2) + '\n')

    L = ['# RQ2 analysis results', '',
         f'Skills analysed: {len(df)} (reuse) and {len(maint)} with commit history (maintenance). '
         f'Language filter: {coverage["english_filter"]}. `has_action_verb` = 1 for {100 * verb_share:.1f}% of skills'
         + (' (almost no variance, so treat the verb results with caution).' if verb_share > .95 or verb_share < .05 else '.'), '',
         *tested_lines, '',
         '## Spearman correlations', '', '| Outcome | Predictor | n | rho | p (Holm) |', '|---|---|---:|---:|---:|']
    L += [f"| {r['outcome']} | {r['predictor']} | {r['n']} | {f3(r['rho'])} | {f3(r['p_holm'], 4)} |" for r in sp_rows]
    for name, cap in figs[:2]:
        L += ['', f'![{name}]({name})', '', f'*{cap}*']
    L += ['', 'Many skills share the minimum value of each outcome (one repository, one commit), and these ties pull rho toward zero. '
          'Length, unique words and characters are strongly correlated with each other (`predictor_correlations.csv`).', '',
          '## Regression: full model (`m2_mattr_verb`)', '',
          'Count outcomes are modelled as the count minus its minimum (extra repositories, extra owners, commits after the first) with a negative '
          'binomial model; the effect is a rate ratio per one standard deviation (or for verb present vs. absent). Standard errors are clustered by owner. '
          'Controls: body size and stars (and skill age for maintenance).', '',
          '| Outcome | Term | Rate ratio | 95% CI | p | Holm p | n |', '|---|---|---:|---|---:|---:|---:|']
    for r in model_rows:
        if r['group'] == 'main' and r['model'] == 'm2_mattr_verb' and r.get('term') in INTEREST and r['outcome'] != 'log_span':
            L.append(f"| {r['outcome']} | {r['term']} | {f3(r['effect'])} | {f3(r['ci_low'])}–{f3(r['ci_high'])} | "
                     f"{f3(r['p'], 4)} | {f3(r.get('p_holm'), 4)} | {r['n']} |")
    for name, cap in figs[2:]:
        L += ['', f'![{name}]({name})', '', f'*{cap}*']
    L += ['', 'Other specifications (length only, unique words instead of MATTR, mass-copied skills dropped, verb count, and the log span OLS '
          'model) are in `models.csv`; variance inflation factors are in `vif.csv`.', '',
          '## Stability across random half-samples', '',
          f'{args.subsets} random half-samples were drawn at the owner level so that one owner never appears in both halves '
          f'({failures} model fits did not converge and were skipped). A stable estimate keeps its sign and its range stays on one side of 1 (rate ratio) or 0 (rho).', '',
          '| Outcome | Term | Full-sample coef | Median | 2.5–97.5% | Same sign | p < .05 |', '|---|---|---:|---:|---|---:|---:|']
    for r in stab_nb_rows:
        if r['term'] in INTEREST:
            L.append(f"| {r['outcome']} | {r['term']} | {f3(r['full_sample'])} | {f3(r['median'])} | "
                     f"{f3(r['q025'])}–{f3(r['q975'])} | {f3(r['share_same_sign_as_full'], 2)} | {f3(r['share_p_below_05'], 2)} |")
    L += ['', 'Spearman half-sample results are in `stability_spearman.csv`.', '',
          '## Caveats', '',
          'These are associations in this sample, not causal effects: popular repositories or experienced authors may produce both better descriptions '
          'and more reusable, better-maintained skills. The half-samples come from the same data, so they show stability rather than independent replication, '
          'and they have less power than the full sample. Maintenance results cover only skills with `history_fetched = 1`, which are copied more often than the rest. '
          'Commit history follows the file\'s current path, so renamed files undercount. `has_action_verb` is spaCy\'s VERB tag, which fires on most descriptions. '
          'Unique-word count is collinear with length; interpret it with the VIFs. Mass-copied skills can dominate reuse counts (see the `m2_drop_mass_copied` rows).']
    (args.out / 'findings.md').write_text('\n'.join(L) + '\n')
    print(json.dumps(coverage, indent=2))


if __name__ == '__main__':
    main()