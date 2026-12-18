"""Text coverage around the turning points (no sign analysis). For each tested event (script 100 windows, archival
tablets, sites present on both sides) count photographed tablets that have a transliteration in: CDLI ATF (dump of
Dec 2026, WORK/../dl/cdliatf/atf.atf, at least one numbered line), BDTNS (in_bdtns), Oracc (catalogue match from the
9 Nov harvest), Archibab (linked text), eBL (fragment exists; whether eBL holds a transliteration is not in our pull).
NaBuCCo and Prosobab are catalogues without text and are counted only as metadata.
Writes data/derived/turning/text_coverage_events.csv."""
import os, re, sys, numpy as np, pandas as pd
from _paths import WORK
H = os.path.dirname(os.path.abspath(__file__)); DD = f'{H}/../../data/derived/dating'
ATF = os.environ.get('SH_ATF', '/home/user/dl/cdliatf/atf.atf')
src = open(f'{H}/100_turning_point_protocol.py' if os.path.exists(f'{H}/100_turning_point_protocol.py') else
           [f'{H}/{f}' for f in os.listdir(H) if f.startswith('100_')][0]).read()
sys.path.insert(0, H); from _reigns import in_window
ns = {'in_window': in_window, 'pd': pd, 'np': np}
exec(src[src.index('def win(yr)'):src.index('def mad(')], ns); EV = ns['EV']
EV.append(('Larsa 1756 (scan change point, not an event)', 'Larsa 1756 (scan)', 'scan', ['Old Babylonian'], *ns['win'](1756), 1756))

d = pd.read_parquet(f'{WORK}/master_tablets.parquet')
D = pd.read_csv(f'{WORK}/turning/tablet_dates_consolidated.csv', low_memory=False)[['id', 'king_final', 'bce', 'year_known']]
d = d.merge(D, on='id', how='left')
d = d[d.genre.isin(['Administrative', 'Letter', 'Legal', 'Business / Contracts'])]

# sources
atf = set(); cur = None
for line in open(ATF, encoding='utf-8', errors='ignore'):
    if line.startswith('&P'): cur = int(re.match(r'&P(\d+)', line).group(1))
    elif cur is not None and re.match(r'\d+[\'.]', line): atf.add(cur); cur = None
bd = pd.read_csv(f'{DD}/ur3_bdtns_dates.csv.gz'); bd = set(bd[bd.in_bdtns.astype(bool)].id)
orc = set(pd.read_csv(f'{DD}/oracc_matched.csv', low_memory=False).id)
arb = set(pd.read_csv(f'{DD}/archibab_links_used_ids_only.csv').id) | set(pd.read_csv(f'{DD}/archibab_cdli_links_ids_only.csv').CDLI_id)
ebl = set(pd.read_csv(f'{DD}/ebl_dates.csv.gz', low_memory=False).id)
OD = os.environ.get('SH_ORACC_CAT', '/home/user/dl/opz/cat')   # oracc-parser dump catalogues (BALT, Borsippa, babcity, CAMS, ...)
import glob
norm = lambda x: re.sub(r'[^a-z0-9]', '', str(x).lower())
oc = []
for fn in glob.glob(f'{OD}/*.csv'):
    c = pd.read_csv(fn, low_memory=False, dtype=str)
    if 'id_text' in c: oc.append(c.assign(proj=os.path.basename(fn)[:-4])[['proj', 'id_text'] + (['museum_no'] if 'museum_no' in c else [])])
oc = pd.concat(oc); oc = oc[oc.id_text.fillna('').str.startswith('P')]
mus = d0 = pd.read_parquet(f'{WORK}/master_tablets.parquet', columns=['id', 'museum_no']); mus['k'] = mus.museum_no.map(norm)
byP = dict(zip(oc.id_text.str[1:].astype(int), oc.proj)); km = dict(zip(oc.museum_no.dropna().map(norm), oc.proj.loc[oc.museum_no.notna()]))
ocproj = {i: byP.get(i) or km.get(k) for i, k in zip(mus.id, mus.k) if (byP.get(i) or (k and km.get(k)))}
orc = orc | set(ocproj)
meta = set(pd.read_csv(f'{DD}/nabucco_matched.csv').id) | set(pd.read_csv(f'{DD}/prosobab_matched.csv').id)

rows = []
for name, short, typ, per, fb, fa, yr in EV:
    g = d[d.period.isin(per)]
    b, a = g[fb(g)].assign(side='before'), g[fa(g)].assign(side='after')
    sites = set(b.site) & set(a.site); h = pd.concat([b, a]); h = h[h.site.isin(sites)]
    for (site, side), x in h.groupby(['site', 'side']):
        i = set(x.id); t = {k: len(i & s) for k, s in [('cdli_atf', atf), ('bdtns', bd), ('oracc', orc), ('archibab', arb), ('ebl', ebl), ('nabucco_prosobab_meta', meta)]}
        anytext = len(i & (atf | bd | orc | arb))
        rows.append(dict(event=short, year=yr, site=site, side=side, tablets=len(i), **t, any_text=anytext, any_text_or_ebl=len(i & (atf | bd | orc | arb | ebl))))
R = pd.DataFrame(rows)
NBW = []
for name, short, typ, per, fb, fa, yr in EV:
    if 'Neo-Babylonian' not in per: continue
    g = d[d.period.isin(per)]; b, a = g[fb(g)].assign(side='before'), g[fa(g)].assign(side='after')
    sites = set(b.site) & set(a.site); h = pd.concat([b, a]); h = h[h.site.isin(sites)]
    NBW.append(h.assign(event=short, oracc_project=h.id.map(ocproj)))
NBW = pd.concat(NBW); print(NBW.groupby(['event', 'side', 'site']).agg(n=('id', 'size'), oracc=('oracc_project', 'count')).to_string())
print(NBW.oracc_project.value_counts()); R.to_csv(f'{H}/../../data/derived/turning/text_coverage_events.csv', index=False)
S = R.groupby(['event', 'side'], sort=False)[['tablets', 'cdli_atf', 'bdtns', 'oracc', 'archibab', 'ebl', 'any_text', 'any_text_or_ebl']].sum()
S['share'] = (S.any_text / S.tablets).round(2); print(S.to_string()); print(len(atf), 'CDLI P-numbers with text')
