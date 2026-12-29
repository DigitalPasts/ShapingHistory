"""Step 9. Which measurable shape features go with which text topics, beyond period, place, genre, text length and damage.
(a) Partial correlations: shape features (12 VAE dims + 12 silhouette measures) and text targets (topic weights; semantic
    domain shares) are each residualised on the controls (site x genre fixed effects - these nest period -, log words,
    damage, views); correlations of the residuals. Null: shape rows permuted within period x genre strata (N_PERM times);
    max-|r| over the whole matrix gives family-wise thresholds; also BH-FDR per cell from the permutation p-values.
(b) Canonical correlation between residualised shape and residualised topics (ridge 1e-3), with the same permutation null.
(c) Topic clusters: hierarchical clustering of topics by their partial-correlation profile over shape features.
Variants: 'main' (all controls), 'no_length' (drop text length), 'no_controls' (period only) to show what controls do.
Writes RES/09_partial_corr_<target>_<variant>.csv, RES/09_cca.csv, RES/09_topic_clusters.csv; figures 09_*.png."""
import os, numpy as np, pandas as pd, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from scipy.cluster.hierarchy import linkage, leaves_list, fcluster
from _cfg import *; from _design import *
reset_checks()
N_PERM = int(os.environ.get('ST_NPERM', 200)); rng = np.random.default_rng(SEED)
d = load(require_geom=True)
check(len(d) > 8000 or os.environ.get('ST_PARTIAL') == '1', 'analysis sample with shape geometry: >8,000 tablets', n=len(d))
S, scol, _ = shape_matrix(d)
TOP = topic_cols(d); DOM = domain_cols()
def perm_within(n, strata):
    idx = np.arange(n); out = idx.copy()
    for s, g in pd.Series(idx).groupby(strata.values): out[g.values] = rng.permutation(g.values)
    return out
def corr(A, B):
    A = (A - A.mean(0)) / (A.std(0) + 1e-12); B = (B - B.mean(0)) / (B.std(0) + 1e-12); return A.T @ B / len(A)
def cca_r(A, B, k=3, lam=1e-3):
    A = A - A.mean(0); B = B - B.mean(0); n = len(A)
    Caa = A.T @ A / n + lam * np.eye(A.shape[1]); Cbb = B.T @ B / n + lam * np.eye(B.shape[1]); Cab = A.T @ B / n
    ia = np.linalg.inv(np.linalg.cholesky(Caa)); ib = np.linalg.inv(np.linalg.cholesky(Cbb))
    U, s, Vt = np.linalg.svd(ia @ Cab @ ib.T, full_matrices=False)
    return s[:k], ia.T @ U[:, :k], ib.T @ Vt[:k].T
variants = {'main': dict(length=True, damage=True, fe=True), 'no_length': dict(length=False, damage=True, fe=True),
            'period_only': dict(length=False, damage=False, fe=False)}
out = {}
for v, o in variants.items():
    C = controls(d, length=o['length'], damage=o['damage']) if o['fe'] else pd.get_dummies(d.period, drop_first=True).astype(float).values
    Sr = residualize(S, C)
    for tname, cols in [('topics', TOP), ('domains', DOM)]:
        Y = residualize(d[cols].values, C); R = corr(Sr, Y)
        if v == 'main':
            null = np.empty(N_PERM); cnt = np.zeros_like(R)
            for p in range(N_PERM):
                Rp = corr(Sr[perm_within(len(d), d.strata)], Y); null[p] = np.abs(Rp).max(); cnt += np.abs(Rp) >= np.abs(R)
            pcell = (cnt + 1) / (N_PERM + 1); thr = np.quantile(null, .95)
            q = pcell.flatten(); o_ = np.argsort(q); bh = np.empty_like(q); m = len(q)
            bh[o_] = np.minimum.accumulate((q[o_] * m / np.arange(1, m + 1))[::-1])[::-1]; bh = bh.reshape(R.shape)
            out[(tname, 'thr')] = thr; out[(tname, 'q')] = bh
        df = pd.DataFrame(R, index=scol, columns=cols); df.to_csv(f'{RES}/09_partial_corr_{tname}_{v}.csv')
        out[(tname, v)] = df
        if v == 'main':
            pd.DataFrame(out[(tname, 'q')], index=scol, columns=cols).to_csv(f'{RES}/09_partial_corr_{tname}_main_q.csv')
    print(v, 'max |r| topics', round(np.abs(out[('topics', v)].values).max(), 3), 'domains', round(np.abs(out[('domains', v)].values).max(), 3), flush=True)
check(np.isfinite(out[('topics', 'main')].values).all(), 'partial correlations are finite')
# VAE only, on every analysed tablet (the silhouette measures are missing for ~45% of Neo-Assyrian tablets)
da = load(require_geom=False); Sa, scol_a, _ = shape_matrix(da, 'vae'); Ca = controls(da)
Ra = corr(residualize(Sa, Ca), residualize(da[TOP].values, Ca)); pd.DataFrame(Ra, index=scol_a, columns=TOP).to_csv(f'{RES}/09_partial_corr_topics_vae_allsample.csv')
common = out[('topics', 'main')].loc[VAE].values.ravel()
check(len(da) >= len(d), 'VAE-only sample is at least as large', n_all=len(da), n_geom=len(d))
print('VAE-only full sample', len(da), 'agreement with geometry sample (r of the 12xK correlations):', round(np.corrcoef(common, Ra.ravel())[0, 1], 3))
manifest('09_vae_allsample', n=len(da), agreement=float(np.corrcoef(common, Ra.ravel())[0, 1]))
# (b) CCA, main controls
C = controls(d); Sr = residualize(S, C); Yr = residualize(d[TOP].values, C)
r, A_, B_ = cca_r(Sr, Yr); nullr = np.array([cca_r(Sr[perm_within(len(d), d.strata)], Yr, k=1)[0][0] for _ in range(N_PERM)])
cca = pd.DataFrame(dict(component=[1, 2, 3], r=r, null95=np.quantile(nullr, .95), p=[(np.sum(nullr >= x) + 1) / (N_PERM + 1) for x in r]))
cca.to_csv(f'{RES}/09_cca.csv', index=False); print(cca)
load_s = pd.DataFrame(corr(Sr, Sr @ A_), index=scol, columns=['cv1', 'cv2', 'cv3']); load_t = pd.DataFrame(corr(Yr, Yr @ B_), index=TOP, columns=['cv1', 'cv2', 'cv3'])
load_s.to_csv(f'{RES}/09_cca_loadings_shape.csv'); load_t.to_csv(f'{RES}/09_cca_loadings_topics.csv')
np.save(f'{WORK}/cca_weights_shape.npy', A_); np.save(f'{WORK}/cca_weights_topics.npy', B_)
# (c) topic clusters by shape profile
R = out[('topics', 'main')]; Z = linkage(R.T.values, 'average', metric='correlation'); cl = fcluster(Z, t=float(os.environ.get('ST_CLUST_T', 0.9)), criterion='distance')
TC = pd.DataFrame(dict(topic=TOP, cluster=cl)); TC.to_csv(f'{RES}/09_topic_clusters.csv', index=False); print(TC.groupby('cluster').topic.apply(list))
# figures: heatmaps with significance marks
def heat(df, q, thr, fn, title):
    rz = linkage(df.values, 'average', metric='correlation'); cz = linkage(df.T.values, 'average', metric='correlation')
    D = df.iloc[leaves_list(rz), leaves_list(cz)]; Q = pd.DataFrame(q, index=df.index, columns=df.columns).loc[D.index, D.columns]
    vm = np.abs(D.values).max(); fig, ax = plt.subplots(figsize=(.32 * D.shape[1] + 3, .3 * D.shape[0] + 2.5))
    im = ax.imshow(D.values, cmap='RdBu_r', vmin=-vm, vmax=vm, aspect='auto')
    for i in range(D.shape[0]):
        for j in range(D.shape[1]):
            if abs(D.values[i, j]) >= thr: ax.text(j, i, '**', ha='center', va='center', fontsize=7)
            elif Q.values[i, j] < .05: ax.text(j, i, '*', ha='center', va='center', fontsize=7)
    ax.set_xticks(range(D.shape[1])); ax.set_xticklabels(D.columns, rotation=75, ha='right', fontsize=7)
    ax.set_yticks(range(D.shape[0])); ax.set_yticklabels(D.index, fontsize=8)
    fig.colorbar(im, label='partial correlation (controls: site x genre, length, damage)', shrink=.6)
    ax.set_title(title + '\n** family-wise 5% (permutation max-|r|), * FDR 5%', fontsize=9); fig.tight_layout(); fig.savefig(fn, dpi=130)
heat(out[('topics', 'main')], out[('topics', 'q')], out[('topics', 'thr')], f'{FIG}/09_shape_x_topics.png', 'Shape features x text topics')
heat(out[('domains', 'main')], out[('domains', 'q')], out[('domains', 'thr')], f'{FIG}/09_shape_x_domains.png', 'Shape features x semantic domains (+ seal legend present, share of names, share of numbers)')
# what controls do: strongest |r| per variant
fig, ax = plt.subplots(figsize=(6, 3.5))
for v in variants: ax.hist(np.abs(out[('topics', v)].values).ravel(), bins=40, histtype='step', label=v)
ax.axvline(out[('topics', 'thr')], c='k', ls=':'); ax.set_xlabel('|partial r| shape x topic'); ax.legend(); fig.tight_layout(); fig.savefig(f'{FIG}/09_controls_effect.png', dpi=120)
manifest('09_shape_text_association', n=len(d), K=len(TOP), cca_r1=float(r[0]), thr_topics=float(out[('topics', 'thr')]))
