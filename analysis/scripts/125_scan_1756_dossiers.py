"""Does the 1756 BCE change point (script 101) survive without the Samas-hazir royal-domain dossiers identified by
Fiette 2018 (Archibab 3; HSR 49, pp. 37-41)? Dossiers: harvest reports of iii-Ha 32 (TEBA 1-11, Ellis JCS 29 1-7,
OECT 15 107) and harvest registers / yield tables of Ha 35-36 (OECT 15 6, 12, 15, 16, 17, 121, 122, 134; TCL 11 151;
ROM 910.209.443(70), ROM 967.287.079). Also drops every tablet whose archive label is Shamash-hazir.
Uses script 101's functions unchanged. Output: WORK/turning/scan_1756_dossiers.csv"""
import os, re, numpy as np, pandas as pd
os.environ.setdefault('SH_NPERM', '10000')
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '101_blind_changepoint_scan.py')).read()
src = src[:src.index('Y, G = [], []')]
ns = {'__file__': __file__}; exec(src, ns)
d, scan, STRETCH, O = ns['d'], ns['scan'], ns['STRETCH'], ns['O']
g = d[d.period.isin(STRETCH['Old Babylonian'][0])].copy()
des = g.designation.fillna('').str.replace(r'\s+', ' ', regex=True)
mno = g.museum_no.fillna('').astype(str) if 'museum_no' in g else pd.Series('', index=g.index)
harvest = des.str.match(r'^TEBA (0?[1-9]|1[01])$') | des.str.match(r'^(JCS 29|Ellis JCS 29).*\b[1-7]$') | des.str.match(r'^OECT 15,? 0*107$')
regs = des.str.match(r'^OECT 15,? 0*(6|12|15|16|17|121|122|134)$') | des.str.match(r'^TCL 11,? 0*151$') | \
       mno.str.contains(r'910.209.443|967.287.079')
arch = g.get('archive', pd.Series('', index=g.index)).fillna('').str.contains('hazir', case=False)
print('flagged: harvest', harvest.sum(), 'registers', regs.sum(), 'archive label', arch.sum())
rows = []
for lab, mask in [('all tablets', pd.Series(False, index=g.index)), ('without harvest reports', harvest),
                  ('without registers', regs), ('without both dossiers', harvest | regs),
                  ('without dossiers and Samas-hazir label', harvest | regs | arch)]:
    for keys, st in [(['site', 'genre'], 'site x type'), (['site', 'genre', 'museum'], 'site x type x museum')]:
        S = scan(g[~mask], 1756, 1756, keys)
        rows.append((S if len(S) else pd.DataFrame([dict(year=1756)])).assign(subset=lab, strata_by=st, dropped=int(mask.sum())))
R = pd.concat(rows); R.to_csv(f'{O}/scan_1756_dossiers.csv', index=False)
print(R[['subset', 'strata_by', 'dropped', 'n_before', 'n_after', 'excess', 'p']].round(4).to_string(index=False))
