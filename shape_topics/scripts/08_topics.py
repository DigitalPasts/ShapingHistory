"""Step 8. Topics from the lemmas, and their check against genre / text type.
Topic model: NMF on sublinear TF-IDF of the concept bag (step 7), K chosen among KS by stability: for each K, NMF from
N_SEEDS random starts; topics of each run are matched to the first run (Hungarian on cosine of topic-word vectors);
stability = mean matched cosine. The most stable K (ties -> larger K) is used; its first run is kept.
Checks (secondary, as ShG asked): normalised mutual information of the dominant topic with CDLI genre and subgenre and with
the specialised text-type labels (BDTNS for Ur III, Archibab for Old Babylonian, OARE for Old Assyrian); and how much of each
topic's weight genre + period explain (R^2) - the rest is what topics add beyond genre.
Writes WORK/topics_W.parquet (tablet x topic weights), RES/08_topics.csv (top words, domain mix, genre mix),
RES/08_k_selection.csv, RES/08_genre_checks.csv; figures 08_k_selection.png, 08_topics_vs_genre.png, 08_topic_words.png."""
import os, json, numpy as np, pandas as pd, scipy.sparse as sp, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from sklearn.decomposition import NMF
from sklearn.feature_extraction.text import TfidfTransformer
from sklearn.metrics import normalized_mutual_info_score as nmi
from sklearn.linear_model import LinearRegression
from scipy.optimize import linear_sum_assignment
from _cfg import *
reset_checks()
KS = [int(k) for k in os.environ.get('ST_KS', '12,16,20,24,30').split(',')]; N_SEEDS = int(os.environ.get('ST_SEEDS', 4))
M = sp.load_npz(f'{WORK}/concepts.npz'); ix = json.load(open(f'{WORK}/concepts_index.json')); vocab = np.array(ix['vocab']); ids = np.array(ix['ids'])
X = TfidfTransformer(sublinear_tf=True).fit_transform(M)
check(X.shape[0] > 10000, 'concept matrix has >10k tablets', shape=str(X.shape))
F = pd.read_parquet(f'{WORK}/text_features.parquet').set_index('id').loc[ids]
c = pd.read_parquet(f'{WORK}/corpus.parquet').set_index('id').loc[ids]
def fit(k, s):
    m = NMF(k, init='nndsvdar' if s == 0 else 'random', random_state=SEED + s, max_iter=400, beta_loss='frobenius', alpha_W=0.0, l1_ratio=0)
    W = m.fit_transform(X); return m, W
sel = []; keep = {}
for k in KS:
    runs = [fit(k, s) for s in range(N_SEEDS)]
    H0 = runs[0][0].components_; H0n = H0 / np.linalg.norm(H0, axis=1, keepdims=True); sims = []
    for m, _ in runs[1:]:
        H = m.components_ / np.linalg.norm(m.components_, axis=1, keepdims=True); S = H0n @ H.T
        r, cc = linear_sum_assignment(-S); sims.append(S[r, cc].mean())
    sel.append(dict(K=k, stability=float(np.mean(sims)), stability_min=float(np.min(sims)), recon_err=float(runs[0][0].reconstruction_err_)))
    keep[k] = runs[0]; print(sel[-1], flush=True)
S = pd.DataFrame(sel); S.to_csv(f'{RES}/08_k_selection.csv', index=False)
K = int(S.sort_values(['stability', 'K'], ascending=[False, False]).K.iloc[0])
check(S.set_index('K').stability[K] > 0.6, 'chosen K is stable (mean matched cosine > 0.6)', K=K, stability=round(S.set_index('K').stability[K], 3))
m, W = keep[K]; H = m.components_
Wn = W / np.maximum(W.sum(1, keepdims=True), 1e-12)
lex = pd.read_parquet(f'{WORK}/lexicon.parquet'); cdom = lex[lex.kind == 'content'].groupby('concept').domain.agg(lambda s: s.mode().iloc[0])
rows = []
for t in range(K):
    top = np.argsort(-H[t])[:12]; words = vocab[top]
    dmix = pd.Series(H[t][top], index=[cdom.get(w, 'other') for w in words]).groupby(level=0).sum().sort_values(ascending=False)
    dom_t = Wn.argmax(1) == t
    rows.append(dict(topic=t, label='T%02d %s' % (t, ' / '.join(words[:3])), top_words=', '.join(words), main_domain=dmix.index[0],
                     n_dominant=int(dom_t.sum()), mean_weight=float(Wn[:, t].mean()),
                     genre_mix='; '.join(f'{g} {v:.0%}' for g, v in c.genre[dom_t].value_counts(normalize=True).head(3).items()),
                     period_mix='; '.join(f'{g} {v:.0%}' for g, v in c.period[dom_t].value_counts(normalize=True).head(3).items())))
TP = pd.DataFrame(rows)
# genre checks
dom = Wn.argmax(1); g = []
for name, lab in [('CDLI genre', c.genre), ('CDLI subgenre', c.subgenre), ('period', c.period)]:
    lab = lab.fillna('unknown').astype(str); ok = (lab != 'unknown').values
    if ok.sum() < 50: g.append(dict(label=name, n=int(ok.sum()), nmi=np.nan)); continue
    g.append(dict(label=name, n=int(ok.sum()), nmi=float(nmi(lab.values[ok], dom[ok]))))
pk = f'{PKG}/E_companion_databases'
spec = []
b = pd.read_csv(f'{pk}/bdtns/bdtns_types.csv', dtype={'bdtns_id': str}); b = b[b.field == 'tipotexto'].dropna(subset=['CDLI_id']).drop_duplicates('CDLI_id')
spec.append(('BDTNS text type (Ur III)', b.set_index(b.CDLI_id.astype(int)).label))
a = pd.read_csv(f'{pk}/archibab/archibab_cdli_match_v2.csv').dropna(subset=['type']).drop_duplicates('CDLI_id'); spec.append(('Archibab type (OB)', a.set_index('CDLI_id').type))
o = pd.read_csv(f'{pk}/old_assyrian/oare_matched.csv').dropna(subset=['oare_genre']).drop_duplicates('id'); spec.append(('OARE genre (OA)', o.set_index('id').oare_genre))
for name, s in spec:
    s = s[s.index.isin(ids)]; pos = pd.Series(np.arange(len(ids)), index=ids)
    if len(s) < 50: g.append(dict(label=name, n=len(s), nmi=np.nan)); continue
    g.append(dict(label=name, n=len(s), nmi=float(nmi(s.astype(str).values, dom[pos[s.index].values]))))
    TP[f'top_{name.split()[0]}'] = [s[dom[pos[s.index].values] == t].value_counts().index[0] if (dom[pos[s.index].values] == t).any() else '' for t in range(K)]
# R^2 of each topic weight on genre + period dummies: what topics carry beyond genre
D = pd.get_dummies(c[['genre', 'period']].fillna('unknown').astype(str), drop_first=True).astype(float).values
TP['r2_genre_period'] = [LinearRegression().fit(D, Wn[:, t]).score(D, Wn[:, t]) for t in range(K)]
G = pd.DataFrame(g); G.to_csv(f'{RES}/08_genre_checks.csv', index=False); print(G)
TP.to_csv(f'{RES}/08_topics.csv', index=False); print(TP[['label', 'main_domain', 'n_dominant', 'genre_mix', 'r2_genre_period']].to_string())
check(G.set_index('label').nmi['CDLI genre'] > 0.1, 'topics carry genre information (NMI with genre > 0.1)')
check((TP.n_dominant > 0).all(), 'every topic is the dominant topic of some tablets')
pd.DataFrame(Wn, index=ids, columns=TP.label).rename_axis('id').reset_index().to_parquet(f'{WORK}/topics_W.parquet', index=False)
# figures
fig, ax = plt.subplots(figsize=(5, 3.5)); ax.plot(S.K, S.stability, 'o-'); ax.axvline(K, ls=':', c='k'); ax.set_xlabel('K'); ax.set_ylabel('stability (matched cosine)')
fig.tight_layout(); fig.savefig(f'{FIG}/08_k_selection.png', dpi=120)
gs = c.genre.value_counts(); gs = gs[(gs >= 100) & (gs.index != 'unknown')].index
ct = pd.crosstab(pd.Series(TP.label.values[dom], index=ids), c.genre)[gs]; ct = ct.div(ct.sum(0), axis=1)
fig, ax = plt.subplots(figsize=(1 + .6 * len(gs), .35 * K + 2)); im = ax.imshow(ct.values, aspect='auto', cmap='magma_r')
ax.set_yticks(range(K)); ax.set_yticklabels(ct.index, fontsize=7); ax.set_xticks(range(len(gs))); ax.set_xticklabels(gs, rotation=60, ha='right', fontsize=8)
fig.colorbar(im, label='share of the genre\'s tablets'); ax.set_title('Step 8: dominant topic vs CDLI genre'); fig.tight_layout(); fig.savefig(f'{FIG}/08_topics_vs_genre.png', dpi=120)
manifest('08_topics', K=K, tablets=len(ids))
