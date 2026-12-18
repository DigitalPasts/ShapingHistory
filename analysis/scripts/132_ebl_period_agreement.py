"""eBL as a fifth period scheme, tablet by tablet (ShG 18 Dec 2026). eBL assigns each fragment a script period
(palaeographic), CDLI a historical period; we compare them for every photographed tablet with an eBL record.
eBL labels mapped to CDLI where the names differ: Fara = ED IIIa, Presargonic = ED IIIb, Sargonic = Old Akkadian,
Persian = Achaemenid; 'Late Babylonian' counts as agreeing with Neo-Babylonian and Achaemenid, and eBL 'Old Babylonian'
with CDLI 'Early Old Babylonian'. Reads data/derived/dating/ebl_dates.csv.gz (script 98h; with script 131's modifier
file where present) and WORK/master_tablets.parquet (site). Writes data/derived/periodo/ebl_agreement.csv and
ebl_disagreements_top.csv."""
from _paths import WORK
import os, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); D = f'{H}/../../data/derived'
E = pd.read_csv(f'{D}/dating/ebl_dates.csv.gz')[['id', 'period', 'ebl', 'ebl_period']]
E = E[E.ebl_period.notna() & (E.period != 'other')]
S = pd.read_parquet(f'{WORK}/master_tablets.parquet')[['id', 'site', 'genre']]; E = E.merge(S, on='id', how='left')
M = {'Fara': 'ED IIIa', 'Presargonic': 'ED IIIb', 'Sargonic': 'Old Akkadian', 'Persian': 'Achaemenid'}
e = E.ebl_period.replace(M)
E['agree'] = (e == E.period) | ((E.period == 'Early Old Babylonian') & (e == 'Old Babylonian')) | \
             (E.period.isin(['Neo-Babylonian', 'Achaemenid']) & (e == 'Late Babylonian'))
def top(g):
    d = g[~g.agree].ebl_period.value_counts()
    return pd.Series({'tablets': len(g), 'agree': g.agree.mean(), 'disagree': int((~g.agree).sum()),
                      'eBL instead (most frequent)': '; '.join(f'{k} {v}' for k, v in d.head(2).items())})
A = E.groupby('period').apply(top).sort_values('tablets', ascending=False).reset_index()
A.to_csv(f'{D}/periodo/ebl_agreement.csv', index=False)
X = E[~E.agree].groupby(['period', 'ebl_period', 'site', 'genre']).size().rename('tablets').reset_index().sort_values('tablets', ascending=False)
X.head(30).to_csv(f'{D}/periodo/ebl_disagreements_top.csv', index=False)
print(len(E), f'{E.agree.mean():.3f}'); print(A.to_string()); print(X.head(12).to_string())
