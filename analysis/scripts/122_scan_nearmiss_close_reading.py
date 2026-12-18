"""Close reading of the blind-scan peaks that the 18 Dec 2026 figure left unmarked (ShG, 18 Dec 2026):
Old Babylonian 1756/1757 (a few years after Hammurabi took Larsa), 1792 (Hammurabi's accession) and Neo-Babylonian 529
(Cambyses' accession).

For each peak year the before/after windows, strata and damage correction are exactly those of script 101. The script
reports:
  * strata:   site x document type, with tablet counts per side, each stratum's own shift (robust SD units, norm of the
              12 VAE dimensions) and its weight; the leave-one-stratum-out shift shows which strata carry the peak;
  * features: the weighted median shift of every VAE dimension and of the hand-measured features (proportion log h/w,
              corner fill, rectangularity, taper, side and end thickness), in robust SD units;
  * mix:      holding museum, CDLI archive label, king and year of the tablets on each side;
  * museum:   the observed shift again with strata of site x document type x holding museum (as script 100's control);
  * tablets:  the list of tablets in the windows (id, designation, site, genre, museum, archive, date).
Outputs (WORK/turning): nearmiss_strata.csv, nearmiss_features.csv, nearmiss_mix.csv, nearmiss_tablets.csv,
nearmiss_museum.csv."""
from _paths import WORK
from _reigns import in_window, REIGN
import numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
R = WORK; O = f'{R}/turning'; W = 10
d = pd.read_parquet(f'{R}/master_tablets.parquet').merge(
    pd.read_csv(f'{O}/tablet_dates_consolidated.csv')[['id', 'bce', 'king_final', 'year_final', 'year_known', 'date_source']], on='id', how='left')
ARCH = ['Administrative', 'Letter', 'Legal', 'Business / Contracts']
d = d[d.genre.isin(ARCH) & d.photo_hw.between(1/3, 3) & d.bce.notna()].copy()
d = d[d.year_known.fillna(False).astype(bool) | d.king_final.isin(REIGN)]
VAE = [f'X{i}' for i in range(1, 13)]
HAND = ['loghw', 'corner_fill', 'rect', 'taper', 'thick_side', 'thick_end']
PEAKS = [('Old Babylonian', ['Old Babylonian', 'Early Old Babylonian'], 1756), ('Old Babylonian', ['Old Babylonian', 'Early Old Babylonian'], 1757),
         ('Old Babylonian', ['Old Babylonian', 'Early Old Babylonian'], 1792), ('Neo-Babylonian and Achaemenid', ['Neo-Babylonian', 'Achaemenid'], 529)]

def mad(x): m = np.nanmedian(x, 0); return np.nanmedian(np.abs(x - m), 0)

def prep(g, cols):
    """as script 101: residualise on damage (1, dam, dam^2) over the whole stretch, scale by the robust SD"""
    X = g[cols].to_numpy(float).copy(); dam = g.damage.fillna(g.damage.median()).to_numpy(float)
    A = np.c_[np.ones(len(dam)), dam, dam ** 2]
    for j in range(X.shape[1]):
        k = ~np.isnan(X[:, j])
        if k.sum() < 10: continue
        b, *_ = np.linalg.lstsq(A[k], X[k, j], rcond=None); X[k, j] -= A[k] @ b
    s = 1.4826 * mad(X); return X / np.where(s > 0, s, 1)

def vec(X, post, idx):
    """stratum-weighted median shift per column; a stratum counts for a column only where both sides have values
    (the hand-measured features exist for about a quarter of the tablets)"""
    num = np.zeros(X.shape[1]); den = np.zeros(X.shape[1])
    for ix in idx:
        p = post[ix]; A, B = X[ix][p == 1], X[ix][p == 0]
        na, nb = (~np.isnan(A)).sum(0), (~np.isnan(B)).sum(0); ok = (na >= 3) & (nb >= 3)
        w = np.where(ok, nb * na / np.maximum(nb + na, 1), 0.0)
        with np.errstate(all='ignore'): dlt = np.nanmedian(A, 0) - np.nanmedian(B, 0)
        num += np.where(ok, w * dlt, 0.0); den += w
    return np.where(den > 0, num / np.where(den > 0, den, 1), np.nan)

def windows(g, y, keys):
    b = g[in_window(g, y, y + W) & ~(g.year_known.fillna(False).astype(bool) & g.bce.eq(y))].assign(post=0)
    a = g[in_window(g, y - W + 1, y)].assign(post=1)
    h = pd.concat([b, a]); h['st'] = h[keys].astype(str).agg('|'.join, axis=1)
    ok = h.groupby('st').post.agg(lambda v: v.sum() >= 3 and (1 - v).sum() >= 3); return h[h.st.isin(ok[ok].index)]

S, F, M, T, MU = [], [], [], [], []
for stretch, pers, y in PEAKS:
    g = d[d.period.isin(pers)].copy(); g['_r'] = np.arange(len(g))
    XV, XH = prep(g, VAE), prep(g, HAND)
    h = windows(g, y, ['site', 'genre']); post = h.post.values; sts = list(h.st.unique())
    idx = [np.where(h.st.values == k)[0] for k in sts]
    Xv = XV[h._r.values]; Xh = XH[h._r.values]
    full = np.linalg.norm(vec(Xv, post, idx))
    for k, ix in zip(sts, idx):
        p = post[ix]; nb, na = int((p == 0).sum()), int((p == 1).sum())
        rest = [j for j in idx if j is not ix]
        S.append(dict(stretch=stretch, year=y, stratum=k, n_before=nb, n_after=na, weight=nb * na / (nb + na),
                      shift_stratum=np.linalg.norm(vec(Xv, post, [ix])), shift_all=full,
                      shift_without=np.linalg.norm(vec(Xv, post, rest)) if rest else np.nan))
    for name, v in zip(VAE + HAND, np.r_[vec(Xv, post, idx), vec(Xh, post, idx)]):
        F.append(dict(stretch=stretch, year=y, feature=name, shift_rsd=v))
    for col in ['museum', 'archive', 'king_final', 'site', 'genre']:
        c = h.groupby(['post', col]).size().unstack(0, fill_value=0).rename(columns={0: 'before', 1: 'after'}).reset_index()
        M.append(c.rename(columns={col: 'value'}).assign(stretch=stretch, year=y, field=col))
    hm = windows(g, y, ['site', 'genre', 'museum']); pm = hm.post.values
    im = [np.where(hm.st.values == k)[0] for k in hm.st.unique()]
    MU.append(dict(stretch=stretch, year=y, n_before=int((pm == 0).sum()), n_after=int(pm.sum()), strata=len(im),
                   shift_site_type=full, shift_site_type_museum=np.linalg.norm(vec(XV[hm._r.values], pm, im)) if len(im) else np.nan))
    T.append(h.assign(stretch=stretch, peak=y, side=np.where(h.post == 1, 'after', 'before'))[
        ['stretch', 'peak', 'side', 'id', 'designation', 'site', 'genre', 'museum', 'museum_no', 'archive', 'king_final', 'year_final', 'bce', 'date_source', 'photo_hw', 'damage']])
    print(f'{stretch} {y}: before {(post == 0).sum()}, after {post.sum()}, strata {len(idx)}, shift {full:.2f}')

pd.DataFrame(S).to_csv(f'{O}/nearmiss_strata.csv', index=False)
pd.DataFrame(F).to_csv(f'{O}/nearmiss_features.csv', index=False)
pd.concat(M).to_csv(f'{O}/nearmiss_mix.csv', index=False)
pd.concat(T).to_csv(f'{O}/nearmiss_tablets.csv', index=False)
pd.DataFrame(MU).to_csv(f'{O}/nearmiss_museum.csv', index=False)
