"""1756 BCE change point without particular blocks of tablets (script 136 lists them): the eleven harvest reports
TEBA 1-11 (Ha 32), the unpublished Royal Ontario Museum tablets ROM 910x209.* and ROM 925.* (13 after, 10 before), the
VS 18 tablets, and all three; and within the Ashmolean's OECT 15 alone. Uses script 101's scan unchanged.
Writes data/derived/turning/scan_1756_subsets.csv."""
import os, numpy as np, pandas as pd
os.environ.setdefault('SH_NPERM', '10000')
H = os.path.dirname(os.path.abspath(__file__))
src = open(f'{H}/101_blind_changepoint_scan.py').read(); src = src[:src.index('Y, G = [], []')]
ns = {'__file__': __file__}; exec(src, ns); d, scan, STRETCH = ns['d'], ns['scan'], ns['STRETCH']
g = d[d.period.isin(STRETCH['Old Babylonian'][0])].copy(); des = g.designation.fillna('')
teba = des.str.match(r'^TEBA (0?[1-9]|1[01])$'); rom = des.str.match(r'^ROM 9(10x209|25)'); vs = des.str.startswith('VS 18')
rows = []
for lab, mask in [('all', des.eq('#')), ('without TEBA 1-11', teba), ('without unpublished ROM', rom), ('without VS 18', vs),
                  ('without all three', teba | rom | vs), ('OECT 15 only (Ashmolean)', ~des.str.startswith('OECT 15'))]:
    for keys, st in [(['site', 'genre'], 'site x type'), (['site', 'genre', 'museum'], 'site x type x museum')]:
        S = scan(g[~mask], 1756, 1756, keys)
        rows.append((S if len(S) else pd.DataFrame([dict(year=1756)])).assign(subset=lab, strata_by=st, dropped=int(mask.sum())))
R = pd.concat(rows); R.to_csv(f'{H}/../../data/derived/turning/scan_1756_subsets.csv', index=False)
print(R[['subset', 'strata_by', 'n_before', 'n_after', 'excess', 'p']].round(4).to_string(index=False))
