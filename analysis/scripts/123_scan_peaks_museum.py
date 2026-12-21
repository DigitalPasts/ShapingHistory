"""RETIRED 21 Dec 2026 (ShG): the museum layer was removed from the study; kept for the record of earlier drafts.
Peaks of the blind scan (script 101) re-tested with the holding museum as an extra stratum (site x document type x
museum), 10,000 permutations, for the years examined in script 122. Uses script 101's functions unchanged.
Output: WORK/turning/nearmiss_museum_test.csv"""
import os, re, numpy as np, pandas as pd
os.environ.setdefault('SH_NPERM', '10000')
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '101_blind_changepoint_scan.py')).read()
src = src[:src.index('Y, G = [], []')]          # definitions only, no scan
ns = {'__file__': __file__}; exec(src, ns)
d, scan, STRETCH, O = ns['d'], ns['scan'], ns['STRETCH'], ns['O']
PEAKS = {'Old Babylonian': [1792, 1757, 1756, 1755], 'Neo-Babylonian and Achaemenid': [531, 530, 529]}
rows = []
for name, yrs in PEAKS.items():
    pers = STRETCH[name][0]; g = d[d.period.isin(pers)]
    for y in yrs:
        for keys, lab in [(['site', 'genre'], 'site x type'), (['site', 'genre', 'museum'], 'site x type x museum')]:
            S = scan(g, y, y, keys)
            if len(S): rows.append(S.assign(stretch=name, strata_by=lab))
            else: rows.append(pd.DataFrame([dict(year=y, stretch=name, strata_by=lab, note='fewer than 30 per side after stratifying')]))
R = pd.concat(rows); R.to_csv(f'{O}/nearmiss_museum_test.csv', index=False)
print(R[['stretch', 'year', 'strata_by', 'n_before', 'n_after', 'strata', 'excess', 'p']].round(4).to_string(index=False))
