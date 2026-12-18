"""What are the tablets on either side of the 1756 BCE change point? Same ten-year windows as the scan (script 101):
before = Hammurabi 27-36, after = Hammurabi 37 - Samsu-iluna 3, Old Babylonian administrative tablets from Larsa and
without findspot (the two strata that carry the change). Compares CDLI genre/subgenre, archive, museum, publication
series, catalogue size, dating source, Archibab link, and the kind of record read from the transliteration (CDLI ATF)
by keyword. Writes data/derived/turning/scan_1756_metadata.csv (one row per tablet, ids and labels only) and
scan_1756_metadata_summary.csv."""
import os, re, numpy as np, pandas as pd
os.environ.setdefault('SH_NPERM', '10')
H = os.path.dirname(os.path.abspath(__file__))
src = open(f'{H}/101_blind_changepoint_scan.py').read(); src = src[:src.index('Y, G = [], []')]
ns = {'__file__': __file__}; exec(src, ns); d, STRETCH, W = ns['d'], ns['STRETCH'], ns['W']
from _reigns import in_window
g = d[d.period.isin(STRETCH['Old Babylonian'][0]) & d.genre.eq('Administrative') & d.site.isin(['Larsa', 'unknown', 'uncertain'])].copy()
yk = g.year_known.fillna(False).astype(bool)
b = g[in_window(g, 1756, 1756 + W) & ~(yk & g.bce.eq(1756))].assign(side='before'); a = g[in_window(g, 1756 - W + 1, 1756)].assign(side='after')
h = pd.concat([b, a])
m = pd.read_parquet(f'{ns["R"]}/master_tablets.parquet', columns=['id', 'genres', 'designation', 'collections', 'archive', 'height', 'width', 'dates'])
h = h.drop(columns=[c for c in ['genres', 'designation', 'collections', 'archive', 'height', 'width', 'dates'] if c in h]).merge(m, on='id', how='left')
DD = f'{H}/../../data/derived/dating'
arb = set(pd.read_csv(f'{DD}/archibab_cdli_links_ids_only.csv').CDLI_id) | set(pd.read_csv(f'{DD}/archibab_links_used_ids_only.csv').id)
h['archibab'] = h.id.isin(arb)
h['series'] = h.designation.fillna('').str.extract(r'^([A-Za-z]+(?: [A-Za-z]+)?(?: \d+)?)')[0]
# kind of record from the CDLI transliteration (keywords; Old Babylonian Sumerographic administrative formulary)
atf = {}; cur = None; buf = []
for line in open(os.environ.get('SH_ATF', '/home/user/dl/cdliatf/atf.atf'), encoding='utf-8', errors='ignore'):
    if line.startswith('&P'):
        if cur in set(h.id): atf[cur] = ' '.join(buf)
        cur = int(re.match(r'&P(\d+)', line).group(1)); buf = []
    elif re.match(r"^\d+[\'.]", line): buf.append(line.lower())
KIND = [('loan / debt', r'ur5-ra|masz2|ki .* szu ba-an-ti.*(isz|i-isz)|u4 buru14'), ('receipt', r'szu ba-an-ti|mu-du|ma-hi-ir|mahrum'),
        ('expenditure', r'zi-ga|ba-zi|na-di-in'), ('rations / wages', r'sza3-gal|sze-ba|a2 lu2|a2-bi|i3-ba|siskur|kasz'),
        ('field / harvest', r'a-sza3|gan2|sze gur|buru14|zu2-lum|gisz-kiri6|nig2-gar'), ('livestock', r'udu|gu4|masz2-gal|ab2|u8')]
def kind(i):
    t = atf.get(i)
    if t is None: return 'no transliteration'
    for k, p in KIND:
        if re.search(p, t): return k
    return 'other'
h['record_kind'] = h.id.map(kind)
h['size_mm'] = np.sqrt(h.height * h.width)
out = h[['id', 'side', 'site', 'designation', 'series', 'genres', 'archive', 'museum', 'bce', 'king_final', 'archibab', 'record_kind', 'height', 'width', 'photo_hw']]
T = f'{H}/../../data/derived/turning'; out.to_csv(f'{T}/scan_1756_metadata.csv', index=False)
rows = []
for col in ['site', 'genres', 'archive', 'museum', 'series', 'record_kind', 'archibab']:
    ct = pd.crosstab(h[col].fillna('—').astype(str), h.side)
    for k, r in ct.iterrows(): rows.append(dict(field=col, value=k, before=int(r.get('before', 0)), after=int(r.get('after', 0))))
S = pd.DataFrame(rows); S.to_csv(f'{T}/scan_1756_metadata_summary.csv', index=False)
for col in ['site', 'record_kind', 'museum', 'series', 'archive', 'genres']:
    print(S[S.field == col].assign(tot=lambda x: x.before + x.after).sort_values('tot', ascending=False).head(10).to_string(index=False))
print(h.groupby(['side', 'site']).agg(n=('id', 'size'), hw=('photo_hw', 'median'), size=('size_mm', 'median'), h=('height', 'median'), w=('width', 'median')).round(2))
print(h.groupby(['side', 'record_kind']).photo_hw.agg(['size', 'median']).round(2))
