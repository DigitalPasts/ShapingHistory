"""Step 1. The corpus: every silhouette that has a VAE vector (92,876), joined to the CDLI catalogue (Oct 2026 export),
the silhouette geometry, damage and mask quality, and the consolidated dates.
Writes WORK/corpus.parquet and figure 01_corpus_by_period.png."""
import re, numpy as np, pandas as pd, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from _cfg import *
reset_checks()
B = f'{PKG}/B_silhouettes_and_features'
v = pd.concat([pd.read_csv(f'{B}/vae_encoding_df_April16_w_class_{s}.csv' + ('.gz' if s == 'train' else '')).assign(split=s)
               for s in ('train', 'val', 'test')], ignore_index=True)
check(len(v) == 92876, 'VAE vectors: 92,876 tablets', n=len(v))
check(v.CDLI_id.is_unique, 'one VAE vector per CDLI id')
check(v[VAE].notna().all().all(), 'no missing VAE values')
v = v.rename(columns={'CDLI_id': 'id', 'Period_Name': 'period_2024', 'Genre_Name': 'genre_2024'}).drop(columns=['Period', 'Genre'])

cat = pd.read_csv(f'{PKG}/A_cdli_catalogue/cdli_artifacts_export_2026-10.csv.gz', low_memory=False,
                  usecols=['artifact_id', 'museum_no', 'designation', 'provenience', 'period', 'genres', 'languages', 'artifact_type',
                           'archive', 'external_resources', 'external_resources_key', 'artifact_preservation', 'is_school_text'])
cat = cat.rename(columns={'artifact_id': 'id'}).drop_duplicates('id')
d = v.merge(cat, on='id', how='left')
check(d.period.notna().mean() > 0.99, 'catalogue period found for >99% of tablets', share=round(d.period.notna().mean(), 4))
d['period'] = d.period.fillna('').str.replace(r'\s*\(.*\)$', '', regex=True).replace('', np.nan)
d['site'] = d.provenience.fillna('').str.replace(r'\s*\(.*\)$', '', regex=True).str.replace(r'\s*\?$', '', regex=True).replace('', 'unknown')
g = d.genres.fillna('').str.split(';').str[0].str.strip()
d['genre'] = g.str.replace(r'\s*\(.*$', '', regex=True).str.replace(r'\s*\?$', '', regex=True).replace('', 'unknown')
d['subgenre'] = g.str.extract(r'\((.*)\)')[0]
d['language'] = d.languages.fillna('').str.split(';').str[0].str.strip().str.replace(r'\s*\?$', '', regex=True).replace('', 'unknown')
d['P'] = 'P' + d.id.astype(int).astype(str).str.zfill(6)

C = f'{PKG}/C_measurements'
geo = pd.read_csv(f'{C}/silhouette_geometry_all.csv.gz')
check(geo.id.is_unique, 'geometry: one row per mask')
d = d.merge(geo, on='id', how='left')
dam = pd.read_csv(f'{C}/damage_score.csv.gz')[['CDLI_id', 'damage']].rename(columns={'CDLI_id': 'id'})
mq = pd.read_csv(f'{C}/mask_quality.csv.gz').rename(columns={'CDLI_id': 'id'})
d = d.merge(dam, on='id', how='left').merge(mq, on='id', how='left')
dt = pd.read_csv(f'{PKG}/F_dates_consolidated/tablet_dates_consolidated.csv.gz', low_memory=False,
                 usecols=['id', 'king_final', 'year_final', 'bce', 'year_known', 'date_source'])
d = d.merge(dt.drop_duplicates('id'), on='id', how='left')
check(len(d) == 92876 and d.id.is_unique, 'still 92,876 unique tablets after joins', n=len(d))
check(d.hw.notna().mean() > 0.75, 'geometry for >75% of tablets', share=round(d.hw.notna().mean(), 3))
d['is_tablet'] = d.artifact_type.fillna('').str.contains('tablet', case=False) | d.artifact_type.isna()
d.to_parquet(f'{WORK}/corpus.parquet', index=False)
summ = d.groupby('period').agg(n=('id', 'size'), geometry=('hw', lambda s: s.notna().mean()), dated=('bce', lambda s: s.notna().mean())).sort_values('n', ascending=False)
summ.to_csv(f'{RES}/01_corpus_by_period.csv')
print(summ.head(25)); print(d.genre.value_counts().head(15)); print(d.language.value_counts().head(10))
fig, ax = plt.subplots(figsize=(8, 6)); s = summ[summ.n >= 100]
ax.barh(s.index[::-1], s.n[::-1], color='#4C72B0'); ax.set_xscale('log'); ax.set_xlabel('tablets with a VAE vector (log)')
ax.set_title('Step 1: corpus by period'); fig.tight_layout(); fig.savefig(f'{FIG}/01_corpus_by_period.png', dpi=120)
manifest('01_corpus', rows=len(d), out='corpus.parquet')
