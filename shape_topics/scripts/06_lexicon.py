"""Step 6. Lexicon: every distinct lemma in the token table gets a content flag, an English concept and ONE semantic domain.
Content = nouns, verbs, adjectives (Oracc / BabyLemmatizer POS N, V, V/t, V/i, AJ; eBL Akkadian lemmas with a guide
word). Proper names, numbers and function words are not content; their shares are kept as separate text features.
Concept = cleaned English guide word (so Sumerian udu[sheep] and Akkadian immeru 'sheep' meet), verbs prefixed 'v:'.
Domain: LAD domain (Akkadian, through the eBL-LAD link) > hand-checked override table for frequent glosses
(06_gloss_overrides.csv, made by reading the 400 most frequent concepts) > WordNet rules (_domains.py) > 'other'.
Writes WORK/lexicon.parquet; RES/06_top_concepts.csv (top 400 concepts with domain and how it was set)."""
import os, re, pandas as pd, numpy as np
from _cfg import *
from _domains import wordnet_domain, clean_gloss, DOMAINS
reset_checks()
T = pd.read_parquet(f'{WORK}/tokens.parquet', columns=['source', 'lemma', 'pos', 'gw', 'lang', 'date_line', 'ebl_id'])
T = T[T.lemma.notna() & ~T.date_line]
NAMES = {'PN', 'DN', 'GN', 'RN', 'SN', 'TN', 'MN', 'WN', 'FN', 'ON', 'LN', 'QN', 'YN', 'EN', 'CN', 'AN', 'KN', 'ln', 'PNF', 'TPN'}
NUM = {'n', 'NU', 'NUM', 'num'}
CONTENT = {'N', 'V', 'V/t', 'V/i', 'AJ', 'NA'}
T['pos'] = T.pos.fillna('')
U = T.groupby(['lang', 'lemma', 'pos', 'gw', 'ebl_id'], dropna=False).size().rename('n').reset_index()
U['kind'] = np.select([U.pos.isin(NAMES), U.pos.isin(NUM) | U.lemma.str.fullmatch(r'n|\d+.*', na=False),
                       U.pos.isin(CONTENT) | ((U.pos == '') & U.gw.notna() & U.ebl_id.notna())], ['name', 'number', 'content'], 'function')
U['vb'] = U.pos.str.startswith('V')
U['concept'] = [('v:' if v else '') + (clean_gloss(g) if isinstance(g, str) and clean_gloss(g) else f'{l}:{lem}')
                for v, g, l, lem in zip(U.vb, U.gw, U.lang, U.lemma)]
# LAD domain for Akkadian lemmas through eBL ids (token's own eBL id, else eBL entry with the same lemma, homonym I)
link = pd.read_parquet(f'{WORK}/dict_link.parquet')
by_id = link.dropna(subset=['our_domain']).set_index('ebl_id').our_domain
by_lem = link.dropna(subset=['our_domain']).drop_duplicates('lemma').set_index('lemma').our_domain
U['lad'] = [by_id.get(e) if isinstance(e, str) else (by_lem.get(l) if lg == 'akk' else None) for e, l, lg in zip(U.ebl_id, U.lemma, U.lang)]
OV = f'{HERE}/06_gloss_overrides.csv'
ov = pd.read_csv(OV).set_index('concept').domain if os.path.exists(OV) else pd.Series(dtype=str)
check(ov.isin(DOMAINS).all(), 'override table uses only the fixed domain list', bad=list(ov[~ov.isin(DOMAINS)].unique()))
wn_cache = {}
def wd(g, v):
    k = (g, v)
    if k not in wn_cache: wn_cache[k] = wordnet_domain(g, 'V' if v else 'N')
    return wn_cache[k]
dom, how = [], []
for kind, lad, con, g, v in zip(U.kind, U.lad, U.concept, U.gw, U.vb):
    if kind != 'content': dom.append(kind); how.append('pos'); continue
    if isinstance(lad, str): dom.append(lad); how.append('LAD'); continue
    if con in ov.index: dom.append(ov[con]); how.append('override'); continue
    d, ln = wd(g, v) if isinstance(g, str) else (None, None)
    dom.append(d or 'other'); how.append('wordnet' if d else 'none')
U['domain'] = dom; U['domain_how'] = how
check(U[U.kind == 'content'].domain.isin(DOMAINS).all(), 'every content lemma has a domain from the fixed list')
U.to_parquet(f'{WORK}/lexicon.parquet', index=False)
C = U[U.kind == 'content'].groupby('concept').agg(n=('n', 'sum'), domain=('domain', lambda s: s.mode().iloc[0]), how=('domain_how', lambda s: s.mode().iloc[0]),
                                                  langs=('lang', lambda s: '|'.join(sorted(set(map(str, s)))))).sort_values('n', ascending=False)
C.head(400).to_csv(f'{RES}/06_top_concepts.csv')
cov = U[U.kind == 'content'].groupby('domain_how').n.sum() / U[U.kind == 'content'].n.sum()
print(U.kind.value_counts(), cov.round(3), U[U.kind == 'content'].groupby('domain').n.sum().sort_values(ascending=False).round(0), sep='\n')
check(cov.get('none', 0) < .25, 'domain left unset (other/none) for <25% of content tokens', share=round(float(cov.get('none', 0)), 3))
manifest('06_lexicon', lemmas=len(U), content=int((U.kind == 'content').sum()))
