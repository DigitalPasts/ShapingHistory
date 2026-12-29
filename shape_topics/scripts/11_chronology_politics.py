"""Step 11. Chronology, turning points and political (centralization) scores.
Time: a tablet's year BCE from the consolidated dates where known, else the midpoint of its period (CDLI time range, PeriodO
crosswalk). (a) Long-run figure: shares of the shape-defined topic clusters (step 9c) and the mean shape and text canonical
variates (step 9b) per 50-year bin (bins with >= MIN_BIN tablets), with all 29 turning-point candidates as markers.
(b) Within the dated periods (Ur III, Old Babylonian, Neo-Assyrian, Neo-Babylonian/Achaemenid): the same per 10/20-year bins,
dated tablets only. (c) Per period: shape-topic coupling = within-period CCA r1 minus its permutation-null mean, against the
centralization codebook (mean of the 12 parameters, and STD - standardisation - alone). Spearman with n = periods; exploratory.
Writes RES/11_*.csv and figures 11_longrun.png, 11_dated_periods.png, 11_coupling_vs_centralization.png."""
import os, re, numpy as np, pandas as pd, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from scipy.stats import spearmanr
from _cfg import *; from _design import *
reset_checks()
MIN_BIN = 30; rng = np.random.default_rng(SEED); N_PERM = int(os.environ.get('ST_NPERM_PER', 100))
d = load(require_geom=True); TOP = topic_cols(d)
cw = pd.read_csv(f'{PKG}/G_periodo/period_periodo_crosswalk.csv'); cw = cw[cw.authority == 'CDLI']
mid = cw.groupby('corpus_period').apply(lambda g: -(g.periodo_start.iloc[0] + g.periodo_stop.iloc[0]) / 2)
d['year'] = d.bce.where(d.bce.notna(), d.period.map(mid)); d['dated'] = d.bce.notna()
check(d.year.notna().mean() > .95, 'a year (date or period midpoint) for >95% of analysed tablets', share=round(d.year.notna().mean(), 3))
C = controls(d); S, scol, _ = shape_matrix(d); Sr = residualize(S, C); Yr = residualize(d[TOP].values, C)
A_ = np.load(f'{WORK}/cca_weights_shape.npy'); B_ = np.load(f'{WORK}/cca_weights_topics.npy')
d['shape_cv1'] = (Sr - Sr.mean(0)) @ A_[:, 0]; d['text_cv1'] = (Yr - Yr.mean(0)) @ B_[:, 0]
for v in ('shape_cv1', 'text_cv1'): d[v] = (d[v] - d[v].mean()) / d[v].std()
TC = pd.read_csv(f'{RES}/09_topic_clusters.csv'); cl = dict(zip(TC.topic, TC.cluster))
d['cluster'] = [cl[TOP[k]] for k in d[TOP].values.argmax(1)]
EV = pd.read_csv(f'{PKGR}/04_turning_points/turning_point_events.csv')
def markers(ax, lo, hi, labels=True):
    for _, e in EV.iterrows():
        if lo <= e.date_bce <= hi:
            ax.axvline(e.date_bce, color='#b03a2e', lw=.6, alpha=.6)
            if labels: ax.text(e.date_bce, 1.0, e.short, rotation=90, fontsize=5.5, va='top', ha='right', color='#b03a2e', transform=ax.get_xaxis_transform())
def binned(g, w):
    g = g.assign(bin=(g.year // w) * w + w / 2); n = g.groupby('bin').size(); ok = n[n >= MIN_BIN].index
    sh = pd.crosstab(g.bin, g.cluster, normalize='index').loc[ok]
    m = g.groupby('bin')[['shape_cv1', 'text_cv1']].agg(['mean', 'sem']).loc[ok]; return sh, m, n.loc[ok]
cols = PAL + [GREY] * 20
def panel(axs, g, w, lo, hi, title):
    sh, m, n = binned(g, w); lo, hi = sh.index.min() - w, sh.index.max() + w  # axis = bins that have data
    ax = axs[0]; bottom = np.zeros(len(sh)); x = sh.index.values
    for k, c_ in enumerate(sh.columns): ax.bar(x, sh[c_].values, width=w * .9, bottom=bottom, color=cols[k % 10], label=f'cluster {c_}'); bottom += sh[c_].values
    ax.set_ylabel('share of tablets'); ax.set_title(title, fontsize=9); markers(ax, lo, hi)
    if title.startswith('Ur III'): ax.legend(fontsize=6.5, loc='lower left')
    ax = axs[1]
    for v, c_ in (('shape_cv1', PAL[0]), ('text_cv1', PAL[1])):
        ax.errorbar(x, m[(v, 'mean')], yerr=1.96 * m[(v, 'sem')], fmt='o-', ms=3, lw=1, color=c_, label=v.replace('_cv1', ' canonical variate 1'))
    ax.axhline(0, c='grey', lw=.5); ax.set_ylabel('mean canonical variate (z, 95% CI)'); markers(ax, lo, hi, labels=False)
    if title.startswith('Ur III'): ax.legend(fontsize=6.5, loc='lower right')
    for a in axs: a.set_xlim(hi, lo)
    axs[1].set_xlabel('year BCE'); return sh, m, n
# (c) coupling vs centralization
def cca_r1(A, B, lam=1e-3):
    A = A - A.mean(0); B = B - B.mean(0); n = len(A)
    Caa = A.T @ A / n + lam * np.eye(A.shape[1]); Cbb = B.T @ B / n + lam * np.eye(B.shape[1])
    ia = np.linalg.inv(np.linalg.cholesky(Caa)); ib = np.linalg.inv(np.linalg.cholesky(Cbb))
    return np.linalg.svd(ia @ (A.T @ B / n) @ ib.T, compute_uv=False)[0]
cz = pd.read_csv(f'{PKGR}/03_centralization_codebook/scores_wide.csv').set_index('period'); par = [c for c in cz.columns]
pr = []
for per, g in d.groupby('period'):
    if len(g) < 200: continue
    i = g.index.values; A = Sr[i]; Bm = Yr[i]; keepc = Bm.std(0) > 1e-6; Bm = Bm[:, keepc]
    r1 = cca_r1(A, Bm); null = [cca_r1(A[rng.permutation(len(i))], Bm) for _ in range(N_PERM)]
    pr.append(dict(period=per, n=len(i), r1=r1, null_mean=np.mean(null), null95=np.quantile(null, .95), coupling=r1 - np.mean(null),
                   entropy=float(-(pd.Series(g[TOP].values.argmax(1)).value_counts(normalize=True) * np.log(pd.Series(g[TOP].values.argmax(1)).value_counts(normalize=True))).sum())))
PR = pd.DataFrame(pr).set_index('period'); PR = PR.join(cz.mean(1).rename('centralization_mean')).join(cz['STD'].rename('STD'))
PR.to_csv(f'{RES}/11_coupling_by_period.csv'); print(PR)
ok = PR.dropna(subset=['centralization_mean'])
sp_ = dict(n=len(ok), rho_mean=spearmanr(ok.coupling, ok.centralization_mean)[0], p_mean=spearmanr(ok.coupling, ok.centralization_mean)[1],
           rho_std=spearmanr(ok.coupling, ok.STD)[0], p_std=spearmanr(ok.coupling, ok.STD)[1])
pd.DataFrame([sp_]).to_csv(f'{RES}/11_coupling_vs_centralization.csv', index=False); print(sp_)
# (a) long run, period by period (undated tablets cannot be placed inside their period, so periods are the unit here)
pst = cw.groupby('corpus_period').apply(lambda g: pd.Series(dict(start=-g.periodo_start.iloc[0], stop=-g.periodo_stop.iloc[0])))
per_n = d.period.value_counts(); pers = [p for p in pst.loc[pst.index.isin(per_n[per_n >= MIN_BIN].index)].sort_values('start', ascending=False).index]
sh = pd.crosstab(d.period, d.cluster, normalize='index').loc[pers]
m = d.groupby('period')[['shape_cv1', 'text_cv1']].agg(['mean', 'sem']).loc[pers]
fig, axs = plt.subplots(3, 1, figsize=(13, 10), sharex=True, gridspec_kw=dict(height_ratios=[3, 2, 1.4])); x = np.arange(len(pers)); bottom = np.zeros(len(pers))
for k, c_ in enumerate(sh.columns): axs[0].bar(x, sh[c_].values, bottom=bottom, color=cols[k % 10], label=f'topic cluster {c_}'); bottom += sh[c_].values
axs[0].set_ylabel('share of tablets (dominant topic)'); axs[0].legend(ncol=6, fontsize=7, loc='lower left', bbox_to_anchor=(0, -0.13))
pr_ = PR.reindex(pers)
axs[1].bar(x, pr_.r1, color=PAL[0], label='CCA r1 shape x topics within period'); axs[1].plot(x, pr_.null95, 'k_', ms=14, label='95% permutation null')
axs[1].set_ylabel('canonical correlation'); axs[1].legend(fontsize=6.5, loc='upper left', ncol=2)
axs[2].plot(x, cz.mean(1).reindex(pers).values, 's-', c=PAL[6], ms=5, lw=1.5, label='centralization (mean of 12 codebook parameters)')
axs[2].plot(x, cz['STD'].reindex(pers).values, 'd-', c=PAL[1], ms=5, lw=1.5, label='STD (standardisation parameter)'); axs[2].set_ylabel('codebook score'); axs[2].set_ylim(.8, 3.2)
axs[2].legend(fontsize=6.5, loc='lower right', ncol=2)
ev_by = {p: [] for p in pers}
for _, e in EV.iterrows():
    for p in str(e.periods).split(';')[:1]:
        p = p.strip()
        if p in ev_by: ev_by[p].append(f"{e.short}")
for i, p in enumerate(pers):
    if ev_by[p]:
        ev_ = sorted(set(ev_by[p]), key=lambda t: -float(t.split()[-1]) if t.split()[-1].isdigit() else 0)
        axs[0].text(i, 1.02, '\n'.join(ev_[:3]) + (f"\n+{len(ev_) - 3} more" if len(ev_) > 3 else ''), fontsize=5.6, linespacing=1.25, color='#b03a2e', va='bottom', ha='center')
axs[0].set_ylim(0, 1.38); axs[0].set_yticks([0, .2, .4, .6, .8, 1])
axs[2].set_xticks(x); axs[2].set_xticklabels([f"{p}\n{int(pst.start[p])}-{int(pst.stop[p])}\n(n={per_n[p]})" for p in pers], fontsize=6.5)
fig.suptitle('Long run, period by period. Top: topic clusters (topics grouped by their shape profile); red = turning-point candidates in the period.\nBottom: strength of the shape-topic link within each period, with the political (centralization) scores', fontsize=9)
fig.tight_layout(rect=(0, 0, 1, .93)); fig.savefig(f'{FIG}/11_longrun.png', dpi=140)
pd.concat([sh.add_prefix('cluster_'), m.set_axis(['_'.join(c) for c in m.columns], axis=1), per_n.rename('n')], axis=1).loc[pers].to_csv(f'{RES}/11_longrun_periods.csv')
# (b) dated periods
groups = [('Ur III', ['Ur III'], 5), ('Old Babylonian', ['Old Babylonian', 'Early Old Babylonian'], 10), ('Neo-Assyrian', ['Neo-Assyrian'], 10),
          ('Neo-Babylonian & Achaemenid', ['Neo-Babylonian', 'Achaemenid'], 10), ('Middle Babylonian', ['Middle Babylonian'], 10)]
groups = [gr for gr in groups if (d.period.isin(gr[1]) & d.dated).sum() >= 3 * MIN_BIN]  # groups with too few dated tablets are left out
print('dated groups:', [gr[0] for gr in groups])
fig, axs = plt.subplots(2, len(groups), figsize=(4.4 * len(groups), 6.8)); rows = []
for j, (name, per, w) in enumerate(groups):
    g = d[d.period.isin(per) & d.dated]
    lo, hi = g.year.quantile(.005), g.year.quantile(.995); g = g[g.year.between(lo, hi)]
    sh, m, n = panel(axs[:, j], g, w, lo, hi, f'{name} (dated, {len(g)} tablets)')
    rows.append(pd.concat([sh.add_prefix('cluster_'), m, n.rename('n')], axis=1).assign(group=name))
fig.tight_layout(); fig.savefig(f'{FIG}/11_dated_periods.png', dpi=140)
if rows: pd.concat(rows).to_csv(f'{RES}/11_dated_period_bins.csv')
fig, axs = plt.subplots(1, 2, figsize=(10, 4.2))
for ax, col in zip(axs, ['centralization_mean', 'STD']):
    ax.scatter(ok[col], ok.coupling, s=np.sqrt(ok.n) * 2, alpha=.7)
    for p_, r_ in ok.iterrows(): ax.annotate(p_, (r_[col], r_.coupling), fontsize=7)
    ax.set_xlabel(col + ' (codebook score)'); ax.set_ylabel('shape-topic coupling (CCA r1 minus null)')
fig.suptitle(f"Coupling vs political scores (Spearman: mean {sp_['rho_mean']:.2f}, p={sp_['p_mean']:.2f}; STD {sp_['rho_std']:.2f}, p={sp_['p_std']:.2f}; n={sp_['n']})", fontsize=9)
fig.tight_layout(); fig.savefig(f'{FIG}/11_coupling_vs_centralization.png', dpi=140)
manifest('11_chronology_politics', n=len(d), periods=len(PR))
