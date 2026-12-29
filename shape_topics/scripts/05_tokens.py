"""Step 5. One token table for the whole corpus, choosing ONE text source per tablet.
Order (ShG, 28 Dec 2026): existing lemmatization first - eBL lemmas > Oracc lemmas (dump) > Oracc/ePSD2 lemmas kept in the
BabyLemmatizer CoNLL-U; otherwise BabyLemmatizer output on the best transliteration - OARE (specialised DB) > eBL > Oracc >
CDLI. Tablets with no transliteration are tier 'none' here (fallbacks come in step 7).
Lemma glosses: Oracc guide word; eBL guide word (eBL dictionary = CDA); for BabyLemmatizer lemmas the most frequent guide
word of that lemma+POS in the model's training data, else (Akkadian) the eBL entry with the same lemma.
Date-formula lines are flagged (date_line) in every source.
Writes WORK/tokens.parquet and RES/05_sources_by_period.csv, figure 05_sources_by_period.png."""
import os, re, glob, pandas as pd, numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from _cfg import *
from _atf import is_date_line
reset_checks()
c = pd.read_parquet(f'{WORK}/corpus.parquet', columns=['id', 'P', 'period', 'genre'])
P2id = dict(zip(c.P, c.id))
cols = ['P', 'source', 'model', 'line', 'k', 'form', 'lemma', 'pos', 'gw', 'lang', 'score']
def flag_dates(T):
    first = T.groupby(['P', 'line'], sort=False).form.transform('first')
    T['date_line'] = [is_date_line([f]) if isinstance(f, str) else False for f in first]; return T
parts = []
# 1. eBL lemmatized
E_ = pd.read_parquet(f'{WORK}/ebl_tokens.parquet'); E_['P'] = E_.id.map(lambda i: f'P{int(i):06d}')
D = pd.read_parquet(f'{WORK}/dict_ebl.parquet').set_index('ebl_id')
E_['lemma1'] = E_.lemma.str.split('|').str[0]
E_['gw'] = E_.lemma1.map(D.gw); E_['pos'] = E_.lemma1.map(D.pos).replace('', None)
E_['lemma_txt'] = E_.lemma1.map(D.lemma)
el = E_.groupby('P').lemma.apply(lambda s: s.notna().mean()); ebl_lem = set(el[el > .5].index)
x = E_[E_.P.isin(ebl_lem)].assign(source='ebl_lem', model=None, score=5.0, line=lambda d: d.line_i.astype(str),
       lang=lambda d: np.where(d.lang == 'SUMERIAN', 'sux', 'akk'))
x['lemma'] = x.lemma_txt; x['ebl_id'] = x.lemma1
parts.append(x[cols + ['ebl_id']])
# 2. Oracc dump lemmatized
O = pd.read_parquet(f'{WORK}/oracc_tokens.parquet')
ol = O.groupby(['P', 'project']).cf.apply(lambda s: s.notna().mean()).reset_index()
ol = ol[ol.cf > .5].sort_values('cf', ascending=False).drop_duplicates('P')
ol = ol[~ol.P.isin(ebl_lem)]
x = O.merge(ol[['P', 'project']], on=['P', 'project']).assign(source='oracc_lem', model=None, score=5.0)
x = x.rename(columns={'cf': 'lemma'}); x['lang'] = x.lang.fillna('').str[:3]
parts.append(x[cols])
have = ebl_lem | set(ol.P)
# 3. Oracc/ePSD2 lemmas inside BabyLemmatizer CoNLL-U
G = pd.read_parquet(f'{WORK}/gold_conllu_tokens.parquet'); G = G[~G.P.isin(have)]
G = G.sort_values(['P', 'project', 'sent']); G['k'] = G.groupby('P').cumcount()
x = G.assign(source='oracc_gold', score=5.0, line=G.sent.astype(str), lang=np.where(G.model.str.startswith('sumerian'), 'sux', 'akk'))
parts.append(x[cols]); have |= set(G.P)
# 4. BabyLemmatizer output
I = pd.concat([pd.read_parquet(f) for f in glob.glob(f'{WORK}/bl/in/index_*.parquet')])
gl = {m: pd.read_parquet(f'{WORK}/lemma_gloss_{m}.parquet').set_index(['lemma', 'pos']).gw for m in I.model.unique() if os.path.exists(f'{WORK}/lemma_gloss_{m}.parquet')}
eblgw = D.reset_index().drop_duplicates('lemma').set_index('lemma')
rows = []; missing = []
for fn in sorted(set(I.file)):
    b = f'{WORK}/bl/in/{fn[:-7]}_pp.conllu'
    if not os.path.exists(b): missing.append(fn); continue
    m = fn.split('__')[1]; sid = None
    for line in open(b, encoding='utf-8'):
        if line.startswith('# sid = '): sid = int(line.split('=')[1]); continue
        if line.startswith('#') or not line.strip(): continue
        f = line.rstrip('\n').split('\t')
        rows.append((fn, sid, int(f[0]), f[1], None if f[2] == '_' else f[2], f[4], float(f[15]) if len(f) > 15 and f[15] not in ('_', '') else np.nan))
check(len(missing) == 0 or os.environ.get('ST_PARTIAL') == '1', 'every BabyLemmatizer chunk has output', missing=len(missing), files=len(set(I.file)))
B = pd.DataFrame(rows, columns=['file', 'sid', 'k', 'form', 'lemma', 'pos', 'score']).merge(I[['sid', 'batch', 'file', 'P', 'source', 'lang', 'line', 'model']], on=['file', 'sid'])
B['source'] = 'bl_' + B.source
rank = {'bl_oare': 0, 'bl_ebl': 1, 'bl_oracc': 2, 'bl_cdli': 3}
best = B.groupby('P').source.agg(lambda s: min(s.unique(), key=rank.get)); B = B[B.source == B.P.map(best)]
B = B[~B.P.isin(have)]
def gw_of(lem, pos, m):
    t = gl.get(m)
    if t is not None and (lem, pos) in t.index: return t.loc[(lem, pos)]
    if not m.startswith('sumerian') and lem in eblgw.index: return eblgw.loc[lem, 'gw']
    return None
u = B[['lemma', 'pos', 'model']].drop_duplicates()
u['gw'] = [gw_of(l, p, m) for l, p, m in zip(u.lemma, u.pos, u.model)]
B = B.merge(u, on=['lemma', 'pos', 'model'], how='left'); B['k'] = B.groupby('P').cumcount()
parts.append(B[cols])
T = pd.concat(parts, ignore_index=True)
T['lang'] = T.lang.fillna('').str.lower().str[:3].replace({'': None})
T = flag_dates(T); T['id'] = T.P.map(P2id)
T['seal_line'] = (T.source == 'bl_cdli') & T.line.astype(str).str.startswith('seal:')   # seal legends: not the text's topic
check(T.id.notna().all(), 'every token belongs to a corpus tablet')
check(T.groupby('P').source.nunique().max() == 1, 'exactly one source per tablet')
T.to_parquet(f'{WORK}/tokens.parquet', index=False)
src = T.groupby('P').source.first(); c['source'] = c.P.map(src).fillna('none')
tab = pd.crosstab(c.period, c.source); tab = tab.loc[tab.sum(1).sort_values(ascending=False).index]
tab.to_csv(f'{RES}/05_sources_by_period.csv'); print(tab.head(20)); print(c.source.value_counts())
top = tab[tab.sum(1) >= 150]; sh = top.div(top.sum(1), axis=0)
order = ['ebl_lem', 'oracc_lem', 'oracc_gold', 'bl_oare', 'bl_ebl', 'bl_oracc', 'bl_cdli', 'none']
sh = sh[[o for o in order if o in sh]]
fig, ax = plt.subplots(figsize=(9, 6)); left = np.zeros(len(sh))
pal = dict(zip(order, ['#1b9e77', '#66a61e', '#a6d854', '#7570b3', '#8da0cb', '#e7298a', '#fc8d62', '#d9d9d9']))
for col in sh: ax.barh(sh.index[::-1], sh[col][::-1], left=left[::-1], color=pal[col], label=col); left += sh[col].values
ax.legend(ncol=4, fontsize=8, loc='lower center', bbox_to_anchor=(.5, 1.0)); ax.set_xlabel('share of tablets')
fig.tight_layout(); fig.savefig(f'{FIG}/05_sources_by_period.png', dpi=120)
manifest('05_tokens', tokens=len(T), tablets=int(T.P.nunique()))
