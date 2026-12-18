"""Does the 1756 BCE change survive when the strata use Archibab's document type instead of CDLI's genre?
Old Babylonian tablets matched to Archibab (script 138 matching: project links, then museum number); scan of script 101
at 1756 with strata site x Archibab type, with and without museum, against the same tablets stratified by CDLI genre.
Writes data/derived/turning/scan_1756_archibab_strata.csv."""
import os, re, pandas as pd
os.environ.setdefault('SH_NPERM', '10000')
H = os.path.dirname(os.path.abspath(__file__)); DD = f'{H}/../../data/derived/dating'
src = open(f'{H}/101_blind_changepoint_scan.py').read(); src = src[:src.index('Y, G = [], []')]
ns = {'__file__': __file__}; exec(src, ns); d, scan, STRETCH = ns['d'], ns['scan'], ns['STRETCH']
A = pd.read_csv(os.environ.get('SH_ARCHIBAB', '/mnt/project-files/ShapingHistory/repro/archibab/archibab_textes_v2.csv'), dtype=str)
norm = lambda s: re.sub(r'[^a-z0-9]', '', str(s).lower().replace('x', '.').replace('910.209', '910209'))
L = pd.concat([pd.read_csv(f'{DD}/archibab_cdli_links_ids_only.csv').rename(columns={'CDLI_id': 'id'})[['id', 'archibab_id']],
               pd.read_csv(f'{DD}/archibab_links_used_ids_only.csv')[['id', 'archibab_id']]]).drop_duplicates('id')
g = d[d.period.isin(STRETCH['Old Babylonian'][0])].copy()
g = g.merge(L, on='id', how='left'); km = dict(zip(A.museum_no.map(norm), A.id))
g['archibab_id'] = g.archibab_id.fillna(g.museum_no.map(lambda s: km.get(norm(s))))
g = g.merge(A[['id', 'type']].rename(columns={'id': 'archibab_id', 'type': 'atype'}), on='archibab_id', how='left')
h = g[g.atype.notna()].copy(); print('matched OB dated archival tablets', len(h), 'of', len(g))
rows = []
for keys, lab in [(['site', 'genre'], 'site x CDLI genre (matched tablets)'), (['site', 'atype'], 'site x Archibab type'),
                  (['site', 'genre', 'museum'], 'site x CDLI genre x museum (matched)'), (['site', 'atype', 'museum'], 'site x Archibab type x museum')]:
    S = scan(h, 1756, 1756, keys); rows.append((S if len(S) else pd.DataFrame([dict(year=1756)])).assign(strata=lab))
R = pd.concat(rows); R.to_csv(f'{H}/../../data/derived/turning/scan_1756_archibab_strata.csv', index=False)
print(R[['strata', 'n_before', 'n_after', 'excess', 'p']].round(4).to_string(index=False))
