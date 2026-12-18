"""Sign-use indices around the turning points (and the 1756 scan window): sign inventory (distinct readings in 40
signs), logogram share, share of non-default homophones, share of CVC syllabograms (script 134), and homophone choice: the mean share of the period's usual sign over the 12 syllables most often
written with more than one homophone (Akkadian texts of the Old and Middle Babylonian and Neo-Assyrian periods). Windows and strata as
in script 100 (site x document type, archival tablets); shift = stratum-weighted difference of medians, in robust SD of
the index; p from 2,000 permutations of before/after inside strata; BH over events per index.
Writes data/derived/turning/sign_indices_events.csv."""
import os, sys, numpy as np, pandas as pd
from _paths import WORK
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from _reigns import in_window
src = open(f'{H}/100_turning_point_protocol.py').read()
ns = {'in_window': in_window, 'pd': pd, 'np': np, 'os': os}
exec(src[src.index('def win(yr)'):src.index('def mad(')], ns); EV = ns['EV'] + [('Larsa 1756', 'Larsa 1756 (scan)', 'scan', ['Old Babylonian'], *ns['win'](1756), 1756)]
NPERM = int(os.environ.get('SH_NPERM', 2000)); rng = np.random.default_rng(11)
IDX = ['inventory40', 'logo_share', 'nondefault_share', 'cvc_share', 'usual_homophone']
d = pd.read_parquet(f'{WORK}/master_tablets.parquet', columns=['id', 'period', 'site', 'genre'])
D = pd.read_csv(f'{WORK}/turning/tablet_dates_consolidated.csv', low_memory=False)[['id', 'king_final', 'bce', 'year_known']]
S = pd.read_parquet(f'{WORK}/signs/sign_tablets.parquet')[['id', 'n_signs'] + IDX[:4]]
Hs = pd.read_parquet(f'{WORK}/signs/homophone_shares.parquet'); hc = [f'H{i}' for i in range(1, 13)]
# homophone choice: mean share of the period's usual sign over the syllables present (>= 2 of the 12), Akkadian texts
Hs['usual_homophone'] = Hs[hc].mean(1).where(Hs[hc].notna().sum(1) >= 2)
S = S.merge(Hs[['id', 'usual_homophone']], on='id', how='left')
d = d.merge(D, on='id').merge(S, on='id')
d = d[d.genre.isin(['Administrative', 'Letter', 'Legal', 'Business / Contracts']) & (d.n_signs >= 20)]
def shift(x, post, idx):
    num = den = 0.0
    for ix in idx:
        p = post[ix]; xb, xa = x[ix][p == 0], x[ix][p == 1]; xb, xa = xb[~np.isnan(xb)], xa[~np.isnan(xa)]
        if len(xb) < 3 or len(xa) < 3: continue
        w = len(xb) * len(xa) / (len(xb) + len(xa)); num += w * (np.median(xa) - np.median(xb)); den += w
    return num / den if den else np.nan
rows = []
for name, short, typ, per, fb, fa, yr in EV:
    g = d[d.period.isin(per)]; h = pd.concat([g[fb(g)].assign(post=0), g[fa(g)].assign(post=1)])
    h['st'] = h.site.astype(str) + '|' + h.genre
    ok = h.groupby('st').post.agg(lambda v: v.sum() >= 3 and (1 - v).sum() >= 3); h = h[h.st.isin(ok[ok].index)]
    if h.post.sum() < 15 or (1 - h.post).sum() < 15:
        rows.append(dict(event=short, year=yr, note='too few transliterated tablets in shared strata', n_before=int((1 - h.post).sum()), n_after=int(h.post.sum()))); continue
    post = h.post.to_numpy(); idx = [np.where(h.st.to_numpy() == k)[0] for k in h.st.unique()]
    for c in IDX:
        if h[c].notna().groupby(h.post).sum().min() < 15:
            rows.append(dict(event=short, year=yr, index=c, n_before=int(h.loc[h.post == 0, c].notna().sum()), n_after=int(h.loc[h.post == 1, c].notna().sum()), note='too few tablets with this index')); continue
        x = h[c].to_numpy(float); s = 1.4826 * np.nanmedian(np.abs(x - np.nanmedian(x))) or np.nanstd(x); x = x / s
        obs = shift(x, post, idx); null = []
        for _ in range(NPERM):
            pp = post.copy()
            for ix in idx: pp[ix] = rng.permutation(pp[ix])
            null.append(shift(x, pp, idx))
        null = np.array(null); p = (np.sum(np.abs(null) >= abs(obs)) + 1) / (NPERM + 1)
        med = lambda v: float(np.nanmedian(h.loc[h.post == v, c]))
        rows.append(dict(event=short, year=yr, index=c, n_before=int(h.loc[h.post == 0, c].notna().sum()), n_after=int(h.loc[h.post == 1, c].notna().sum()), strata=len(idx),
                         median_before=round(med(0), 3), median_after=round(med(1), 3), shift_sd=round(obs, 3), p=p))
R = pd.DataFrame(rows)
for c in IDX:
    k = R['index'].eq(c) & R.p.notna(); p = R.loc[k, 'p'].to_numpy(); o = np.argsort(p); m = len(p)
    q = np.empty(m); q[o] = np.minimum.accumulate((p[o] * m / np.arange(1, m + 1))[::-1])[::-1]; R.loc[k, 'q'] = np.minimum(q, 1)
R.to_csv(f'{H}/../../data/derived/turning/sign_indices_events.csv', index=False); print(R.to_string())
