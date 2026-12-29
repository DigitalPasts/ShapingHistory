"""Step 7. Text features per tablet (date-formula lines left out).
- counts: words, content words, and shares of names / numbers / function words;
- concept bag (English concept of each content lemma, step 6) -> sparse matrix;
- domain shares (26 semantic domains + 'other');
- fallback for tablets without a transliteration: English translation (CDLI #tr.en) -> WordNet domains on its nouns/verbs
  (tier 'translation'). Tablets with neither are tier 'none' (only metadata; they are left out of the topic analysis).
Text tiers: 'lemma_gold' (existing lemmatization), 'lemma_bl' (BabyLemmatizer), 'translation', 'none'.
Analysis sample: tablets with >= MIN_CONTENT content words (default 5).
Writes WORK/text_features.parquet, WORK/concepts.npz (+ vocabulary), RES/07_tiers_by_period.csv, figure 07_domains_by_period.png."""
import os, re, json, numpy as np, pandas as pd, scipy.sparse as sp, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from _cfg import *
from _domains import DOMAINS, wordnet_domain
reset_checks()
MIN_CONTENT = int(os.environ.get('ST_MIN_CONTENT', 5)); MIN_SCORE = float(os.environ.get('ST_MIN_SCORE', 1))
c = pd.read_parquet(f'{WORK}/corpus.parquet', columns=['id', 'P', 'period', 'genre'])
T = pd.read_parquet(f'{WORK}/tokens.parquet', columns=['id', 'source', 'lemma', 'pos', 'gw', 'lang', 'date_line', 'ebl_id', 'form', 'score', 'seal_line'])
T = T[~T.date_line & ~T.seal_line]   # date formulae and seal legends are left out of the topic features
T.loc[T.score < MIN_SCORE, ['lemma', 'gw']] = None   # BabyLemmatizer analyses it marks as least reliable (score 0) count as unlemmatized
L = pd.read_parquet(f'{WORK}/lexicon.parquet')
T['pos'] = T.pos.fillna('')
T = T.merge(L[['lang', 'lemma', 'pos', 'gw', 'ebl_id', 'kind', 'concept', 'domain']], on=['lang', 'lemma', 'pos', 'gw', 'ebl_id'], how='left')
T['kind'] = T.kind.fillna(pd.Series(np.where(T.form.fillna('').str.match(r'^\d|^x$|^n$'), 'number', 'unlemmatized'), index=T.index))
g = T.groupby('id')
F = pd.DataFrame({'n_words': g.size(), 'source': g.source.first()})
for k in ('content', 'name', 'number', 'function', 'unlemmatized'): F[f'sh_{k}'] = g.kind.apply(lambda s, k=k: (s == k).mean())
F['n_content'] = g.kind.apply(lambda s: (s == 'content').sum())
Cn = T[T.kind == 'content']
dom = pd.crosstab(Cn.id, Cn.domain); dom = dom.reindex(columns=DOMAINS, fill_value=0)
F = F.join(dom.div(dom.sum(1), axis=0).add_prefix('d_'))
F['tier'] = np.where(F.source.isin(['ebl_lem', 'oracc_lem', 'oracc_gold']), 'lemma_gold', 'lemma_bl')
# fallback: CDLI English translations for tablets with no (usable) transliteration
tr = pd.read_parquet(f'{WORK}/cdli_tr.parquet'); tr = tr[~tr.id.isin(F[F.n_content >= MIN_CONTENT].index)]
STOP = set('the a an of and to in for from by with on at is was be his her their its this that which who as or not he she it they them him one two three four five six seven eight nine ten month day year x'.split())
rows = []
for i, txt in tr.groupby('id').tr.apply(' '.join).items():
    for w in re.findall(r"[a-z]+", txt.lower()):
        if w in STOP or len(w) < 3: continue
        rows.append((i, w))
W = pd.DataFrame(rows, columns=['id', 'w'])
wd = {w: wordnet_domain(w, 'N')[0] for w in W.w.unique()}
W['domain'] = W.w.map(wd); W = W[W.domain.isin(DOMAINS)]
td = pd.crosstab(W.id, W.domain).reindex(columns=DOMAINS, fill_value=0)
td = td[td.sum(1) >= MIN_CONTENT]
TF = td.div(td.sum(1), axis=0).add_prefix('d_'); TF['tier'] = 'translation'; TF['n_content'] = td.sum(1); TF['source'] = 'cdli_translation'
F = pd.concat([F, TF[~TF.index.isin(F.index)]])
F.index.name = 'id'; F = F.reset_index()
F = c.merge(F, on='id', how='left'); F['tier'] = F.tier.fillna('none')
SEAL = set(pd.read_parquet(f'{WORK}/cdli_lines.parquet', columns=['id', 'surface']).query("surface == 'seal'").id)
F['has_seal'] = F.id.isin(SEAL).astype(float)   # CDLI ATF has a seal-impression legend: a diplomatic feature, kept apart from topics
F['analysis'] = (F.n_content >= MIN_CONTENT) & (F.tier != 'none')
check(F.id.is_unique and len(F) == len(c), 'one feature row per corpus tablet')
dcols = [f'd_{d}' for d in DOMAINS]
check(np.allclose(F.loc[F.analysis, dcols].sum(1), 1), 'domain shares sum to 1 for analysed tablets')
F.to_parquet(f'{WORK}/text_features.parquet', index=False)
# sparse concept matrix for analysed lemma tablets
A = Cn[Cn.id.isin(F[F.analysis & F.tier.str.startswith('lemma')].id)]
vocab = A.concept.value_counts(); vocab = vocab[vocab >= 5].index.tolist(); vi = {v: k for k, v in enumerate(vocab)}
ids = sorted(A.id.unique()); ii = {v: k for k, v in enumerate(ids)}
A = A[A.concept.isin(vi)]
M = sp.coo_matrix((np.ones(len(A)), (A.id.map(ii), A.concept.map(vi))), shape=(len(ids), len(vocab))).tocsr()
sp.save_npz(f'{WORK}/concepts.npz', M); json.dump({'ids': [int(i) for i in ids], 'vocab': vocab}, open(f'{WORK}/concepts_index.json', 'w'), ensure_ascii=False)
tab = pd.crosstab(F.period, [F.tier]).loc[lambda d: d.sum(1).sort_values(ascending=False).index]
tab['analysed'] = F.groupby('period').analysis.sum(); tab.to_csv(f'{RES}/07_tiers_by_period.csv'); print(tab.head(20))
print('analysed tablets', int(F.analysis.sum()), 'concept matrix', M.shape)
P = F[F.analysis].groupby('period')[dcols].mean(); P = P[F[F.analysis].period.value_counts().reindex(P.index) >= 100]
fig, ax = plt.subplots(figsize=(12, 6)); im = ax.imshow(P.values, aspect='auto', cmap='viridis')
ax.set_yticks(range(len(P))); ax.set_yticklabels(P.index); ax.set_xticks(range(len(dcols))); ax.set_xticklabels(DOMAINS, rotation=70, fontsize=8)
fig.colorbar(im, label='mean share of content words'); ax.set_title('Step 7: semantic domains by period (check plot)'); fig.tight_layout()
fig.savefig(f'{FIG}/07_domains_by_period.png', dpi=120)
manifest('07_text_features', analysed=int(F.analysis.sum()), vocab=len(vocab))
