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

# ---- Early/Late modifier and eBL's 'uncertain' flag (script 131 pull), checked against the dates of the tablets
MOD = f'{D}/periodo/ebl_script_periods.csv.gz'
if os.path.exists(MOD):
    import numpy as np
    Mx = pd.read_csv(MOD)[['id', 'ebl_period', 'ebl_modifier', 'ebl_uncertain']].rename(columns={'ebl_period': 'ebl_period_api'})
    E2 = E.merge(Mx, on='id', how='inner')
    print('\nwith modifier record', len(E2), '| uncertain', int(E2.ebl_uncertain.fillna(False).astype(bool).sum()))
    U = E2.groupby('agree').ebl_uncertain.apply(lambda s: s.fillna(False).astype(bool).mean()).rename('share_uncertain')
    print(U)
    Dt = pd.read_csv(f'{WORK}/turning/tablet_dates_consolidated.csv')[['id', 'bce', 'year_known', 'king_final']]
    E2 = E2.merge(Dt, on='id', how='left')
    rows = []
    for per, cd in [('Old Babylonian', ['Old Babylonian', 'Early Old Babylonian']), ('Persian', ['Achaemenid', 'Neo-Babylonian'])]:
        g = E2[(E2.ebl_period_api == per)]
        for mod, h in g.groupby(g.ebl_modifier.fillna('None')):
            dd = h[h.bce.notna()]
            rows.append(dict(ebl_period=per, modifier=mod, tablets=len(h),
                             cdli_early_ob=int((h.period == 'Early Old Babylonian').sum()) if per == 'Old Babylonian' else np.nan,
                             dated=len(dd), median_bce=dd.bce.median() if len(dd) else np.nan,
                             q25_bce=dd.bce.quantile(.75) if len(dd) else np.nan, q75_bce=dd.bce.quantile(.25) if len(dd) else np.nan,
                             uncertain=int(h.ebl_uncertain.fillna(False).astype(bool).sum())))
    Mt = pd.DataFrame(rows); Mt.to_csv(f'{D}/periodo/ebl_modifier_dates.csv', index=False); print(Mt.to_string())
    # OB: rough check of the eBL Early/Late call against the year: Early = before Hammurabi's conquest of Larsa (1763), Late = from Samsu-iluna (1749)
    ob = E2[(E2.ebl_period_api == 'Old Babylonian') & E2.ebl_modifier.isin(['Early', 'Late']) & E2.bce.notna()]
    if len(ob):
        ok = np.where(ob.ebl_modifier == 'Early', ob.bce > 1763, ob.bce <= 1749)
        print('OB Early/Late consistent with dates:', int(ok.sum()), 'of', len(ob)); print(ob.groupby('ebl_modifier').bce.describe())
    # tablets dated to the year only: Early/Late against fixed boundaries (OB: 1763 conquest of Larsa, 1749 Samsu-iluna;
    # Persian: 486 BCE, end of Darius I)
    y = E2[E2.year_known.fillna(False).astype(bool) & E2.bce.notna()]
    for per, early, late in [('Old Babylonian', lambda b: b > 1763, lambda b: b <= 1749), ('Persian', lambda b: b >= 486, lambda b: b < 486)]:
        g = y[y.ebl_period_api == per]; e_ = g[g.ebl_modifier == 'Early'].bce; l_ = g[g.ebl_modifier == 'Late'].bce
        print(per, 'year-dated Early consistent', int(early(e_).sum()), 'of', len(e_), '| Late consistent', int(late(l_).sum()), 'of', len(l_))
