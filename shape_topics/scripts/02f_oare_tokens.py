"""Step 2f. Old Assyrian transliterations from OARE (Deep Past Challenge release of 'published_texts'; specialised
database, NOT redistributable - stays in WORK). Words of the 'transliteration' column, gaps dropped; AICC translation kept
as a fallback text. Writes WORK/oare_tokens.parquet, WORK/oare_translations.parquet."""
import re, pandas as pd
from _cfg import *
reset_checks()
O = pd.read_csv(f'{PKG}/E_companion_databases/old_assyrian/oare_published_texts_DeepPast_release.csv.gz', low_memory=False)
ids = set(pd.read_parquet(f'{WORK}/corpus.parquet', columns=['P']).P)
O = O[O.cdli_id.isin(ids) & O.transliteration.notna()]
rows = []
for P, t in zip(O.cdli_id, O.transliteration):
    for k, w in enumerate(re.sub(r'<gap>|…', ' ', str(t)).split()): rows.append((P, k, w))
T = pd.DataFrame(rows, columns=['P', 'k', 'form'])
check(T.P.nunique() > 1000, 'OARE: >1,000 corpus tablets with transliteration', n=T.P.nunique())
T.to_parquet(f'{WORK}/oare_tokens.parquet', index=False)
O[['cdli_id', 'genre_label', 'AICC_translation']].rename(columns={'cdli_id': 'P'}).to_parquet(f'{WORK}/oare_translations.parquet', index=False)
manifest('02f_oare_tokens', texts=int(T.P.nunique()), tokens=len(T))
