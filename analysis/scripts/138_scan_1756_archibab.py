"""The tablets on either side of 1756 BCE (script 136) in Archibab: document type, archive, dossier summary, place,
date, as exported from www.archibab.fr (repro/archibab/archibab_textes_v2.csv, 9 Nov 2026, run on ShG's Mac).
Match: the project's Archibab links (data/derived/dating) first, then museum number. Also counts every Archibab text
of Larsa or without provenance dated Ha 27 - Si 3, photographed or not, by type and side.
Writes data/derived/turning/scan_1756_archibab.csv and scan_1756_archibab_types.csv."""
import os, re, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); T = f'{H}/../../data/derived/turning'; DD = f'{H}/../../data/derived/dating'
A = pd.read_csv(os.environ.get('SH_ARCHIBAB', '/mnt/project-files/ShapingHistory/repro/archibab/archibab_textes_v2.csv'), dtype=str)
x = pd.read_csv(f'{T}/scan_1756_metadata.csv')
L = pd.concat([pd.read_csv(f'{DD}/archibab_cdli_links_ids_only.csv').rename(columns={'CDLI_id': 'id'})[['id', 'archibab_id']],
               pd.read_csv(f'{DD}/archibab_links_used_ids_only.csv')[['id', 'archibab_id']]]).drop_duplicates('id')
norm = lambda s: re.sub(r'[^a-z0-9]', '', str(s).lower().replace('x', '.').replace('910.209', '910209'))
A['k'] = A.museum_no.map(norm)
m = pd.read_parquet(f'{os.environ.get("SH_WORK", "/home/user/work")}/master_tablets.parquet', columns=['id', 'museum_no'])
x = x.merge(m, on='id', how='left').merge(L, on='id', how='left')
km = dict(zip(A.k, A.id))
x['archibab_id'] = x.archibab_id.fillna(x.museum_no.map(lambda s: km.get(norm(s))))
x = x.merge(A[['id', 'type', 'archives', 'summary', 'from_to', 'date', 'reference']].rename(columns={'id': 'archibab_id'}), on='archibab_id', how='left')
x.to_csv(f'{T}/scan_1756_archibab.csv', index=False)
print(x.groupby('side').archibab_id.apply(lambda s: f'{s.notna().sum()} of {len(s)}'))
print(pd.crosstab(x.type.fillna('not in Archibab'), x.side))
print(pd.crosstab(x.archives.fillna('—').str[:60], x.side))
print(x.groupby(['side', x.type.fillna('n/a')]).photo_hw.median().round(2))
# all Archibab texts of Larsa / unknown place in the windows (Ha 27-36 before, Ha 37-Si 3 after)
def yr(s):
    m_ = re.match(r'.*?(Hammu-rabi|Samsu-iluna) (\d+)', str(s));
    if not m_: return None
    k, n = m_.group(1), int(m_.group(2)); return n if k == 'Hammu-rabi' else 43 + n
A['hy'] = A.date.map(yr)
A['larsa'] = A.from_to.fillna('').str.contains('Larsa') | A.from_to.fillna('').eq('')
W = A[A.larsa & A.hy.between(27, 46) & A.type.notna() & (A.type != 'lettre')].copy()
W['side'] = W.hy.map(lambda y: 'before' if y <= 36 else 'after')
C = pd.crosstab(W.type, W.side); C['share_before'] = (C.before / C.before.sum()).round(3); C['share_after'] = (C.after / C.after.sum()).round(3)
C.to_csv(f'{T}/scan_1756_archibab_types.csv'); print(C.sort_values('before', ascending=False).head(20))
