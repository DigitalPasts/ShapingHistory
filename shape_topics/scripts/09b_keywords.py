"""Step 9b. Keyword level: which words (concepts) sit with which shapes.
For the N_KW most widespread concepts (presence/absence per tablet), residualised on the controls (site x genre, length,
damage), correlate with the residualised shape canonical variates 1-2 (step 9) and with three readable measures
(side thickness / width, height / width, corner fill). Null: max |r| over all concepts with shape rows permuted within
period x genre (N_PERM). Writes RES/09b_keywords.csv; figure 09b_keyword_map.png (concepts placed by their correlation
with shape CV1 and CV2, coloured by semantic domain)."""
import os, json, numpy as np, pandas as pd, scipy.sparse as sp, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from _cfg import *; from _design import *; from _domains import DOMAINS, MACRO, MACRO_OF
reset_checks()
N_KW = int(os.environ.get('ST_NKW', 400)); N_PERM = int(os.environ.get('ST_NPERM', 200)); rng = np.random.default_rng(SEED)
d = load(require_geom=True); TOP = topic_cols(d)
M = sp.load_npz(f'{WORK}/concepts.npz').tocsr(); ix = json.load(open(f'{WORK}/concepts_index.json')); vocab = np.array(ix['vocab'])
pos = pd.Series(np.arange(len(ix['ids'])), index=ix['ids']); d = d[d.id.isin(pos.index)].reset_index(drop=True)
X = (M[pos[d.id].values] > 0).astype(float)
df_ = np.asarray(X.sum(0)).ravel(); top = np.argsort(-df_)[:N_KW]; K = X[:, top].toarray()
check(df_[top].min() >= 30, 'every keyword occurs on >= 30 analysed tablets', min_df=int(df_[top].min()))
C = controls(d); S, scol, _ = shape_matrix(d); Sr = residualize(S, C); Kr = residualize(K, C)
A_ = np.load(f'{WORK}/cca_weights_shape.npy')
Z = np.column_stack([(Sr - Sr.mean(0)) @ A_[:, :2], Sr[:, [scol.index('thick_side'), scol.index('hw'), scol.index('corner_fill')]]])
zn = ['shape_cv1', 'shape_cv2', 'thick_side', 'hw', 'corner_fill']
def corr(A, B):
    A = (A - A.mean(0)) / (A.std(0) + 1e-12); B = (B - B.mean(0)) / (B.std(0) + 1e-12); return A.T @ B / len(A)
R = corr(Kr, Z)
strata = d.strata.values; groups = pd.Series(np.arange(len(d))).groupby(strata).indices
def perm():
    out = np.arange(len(d))
    for g in groups.values(): out[g] = rng.permutation(g)
    return out
null = np.array([np.abs(corr(Kr, Z[perm()])).max(0) for _ in range(N_PERM)]); thr = np.quantile(null, .95, axis=0)
lex = pd.read_parquet(f'{WORK}/lexicon.parquet'); cdom = lex[lex.kind == 'content'].groupby('concept').domain.agg(lambda s: s.mode().iloc[0])
KW = pd.DataFrame(R, columns=zn); KW.insert(0, 'concept', vocab[top]); KW.insert(1, 'domain', [cdom.get(w, 'other') for w in vocab[top]]); KW.insert(2, 'tablets', df_[top].astype(int))
for j, z in enumerate(zn): KW[f'{z}_sig'] = np.abs(KW[z]) >= thr[j]
KW.to_csv(f'{RES}/09b_keywords.csv', index=False)
print('thresholds', dict(zip(zn, np.round(thr, 3)))); print(KW.sort_values('shape_cv1').head(12)[['concept', 'domain', 'shape_cv1']].to_string()); print(KW.sort_values('shape_cv1').tail(12)[['concept', 'domain', 'shape_cv1']].to_string())
KW['macro'] = KW.domain.map(MACRO_OF).fillna('other')
fig, ax = plt.subplots(figsize=(11, 9))
sig = KW.shape_cv1_sig | KW.shape_cv2_sig
ax.scatter(KW.shape_cv1[~sig], KW.shape_cv2[~sig], s=8, c='#dddddd', label='not beyond the null')
for k, m_ in enumerate(list(MACRO) + ['other']):
    g = KW[sig & (KW.macro == m_)]
    if len(g): ax.scatter(g.shape_cv1, g.shape_cv2, s=np.sqrt(g.tablets) * 1.6 + 8, color=PAL[k] if m_ != 'other' else GREY, label=m_, alpha=.9, edgecolors='white', linewidths=.8)
lab = KW[sig].assign(m=lambda t: np.hypot(t.shape_cv1, t.shape_cv2)).nlargest(70, 'm')
for _, r in lab.iterrows(): ax.annotate(r.concept, (r.shape_cv1, r.shape_cv2), fontsize=6.5, color='#191919', xytext=(3, 2), textcoords='offset points')
ax.axhline(0, c='grey', lw=.5); ax.axvline(0, c='grey', lw=.5)
ax.axvspan(-thr[0], thr[0], color='grey', alpha=.08); ax.axhspan(-thr[1], thr[1], color='grey', alpha=.08)
ax.set_xlabel('correlation with shape canonical variate 1 (residualised)'); ax.set_ylabel('correlation with shape canonical variate 2')
ax.legend(fontsize=7, loc='best', markerscale=.7, title='semantic domain group', title_fontsize=7)
ax.set_title(f'Keywords placed by their link to tablet shape (controls: site x genre, length, damage). Coloured = beyond the 95% permutation max-|r| ({thr[0]:.3f}/{thr[1]:.3f})', fontsize=8.5)
fig.tight_layout(); fig.savefig(f'{FIG}/09b_keyword_map.png', dpi=140)
manifest('09b_keywords', n=len(d), keywords=N_KW, significant_cv1=int(KW.shape_cv1_sig.sum()))
