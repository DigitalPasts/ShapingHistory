"""Step 16c. Confirmation of 16b: events on DINOv2 (12 PCs) beside the VAE, on every tablet with a word count; and the growth of
outline height/width with text length around the Sargonic break, by site. Usage: 16c_b1_confirm.py events|sites. Exploratory."""
import sys, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
from _cfg import *; from _design import robust_z
rng = np.random.default_rng(SEED); part = sys.argv[1]
def dm(A, g): A = pd.DataFrame(np.asarray(A, float)); return (A - A.groupby(np.asarray(g)).transform('mean')).values
d = pd.read_parquet(f'{WORK}/corpus.parquet').merge(pd.read_parquet(f'{WORK}/text_features.parquet')[['id', 'n_words', 'source']], on='id'); d = d[d.is_tablet & (d.n_words >= 3)].copy()
d['lw'] = np.log(d.n_words); d['museum'] = d.museum_no.astype(str).str.extract(r'^\s*([^\W\d_]+)')[0].fillna('none'); d['damage'] = d.damage.fillna(d.damage.median()); k = d.king_final.astype(str); yk = d.year_known.fillna(False).astype(bool)
if part == 'events':
    from sklearn.decomposition import PCA
    z = np.load(f'{PKG}/B_silhouettes_and_features/dinov2_vitb14_224_masked_cls.npz', allow_pickle=True); print({f: z[f].shape for f in z.files})
    ids_ = np.array([int(''.join(ch for ch in str(i) if ch.isdigit())) for i in z['ids']]); pos = pd.Series(np.arange(len(ids_)), index=ids_); D = z['X'].astype(np.float32); s_ = rng.choice(len(D), 20000, replace=False)
    pc = PCA(12, random_state=0, svd_solver='randomized').fit(D[s_]); ok = d.id.isin(pos.index); d = d[ok]; k, yk = k[ok], yk[ok]; dn = pd.DataFrame(pc.transform(D[pos.loc[d.id].values]), index=d.index); out = []
    for nm, p, b_, a_ in [('Urukagina', 'ED IIIb', k.isin(['Lugalanda', 'Enentarzi']), k.str.startswith('Urukagina')), ('Šulgi 39', 'Ur III', yk & d.bce.between(2055, 2074), yk & d.bce.between(2035, 2054))]:
        h = d[(d.period == p) & (b_ | a_) & d.genre.isin(['Administrative', 'Letter', 'Legal', 'Business / Contracts'])].copy(); h['post'] = a_[h.index].astype(float)
        for sl, st in [('site x type', h.site + '|' + h.genre), ('+ museum', h.site + '|' + h.genre + '|' + h.museum)]:
            g = h.assign(st=st); q = g.groupby('st').post.agg(lambda v: v.sum() >= 3 and (1 - v).sum() >= 3); g = g[g.st.isin(q[q].index)]; s = g.st.values; idx = list(pd.Series(range(len(s))).groupby(s).indices.values()); dam, lw = robust_z(g[['damage']]), robust_z(g[['lw']])
            for rep, Y in [('VAE', g[VAE].values), ('DINOv2', dn.loc[g.index].values)]:
                for lab, C in [('none', [dam, dam ** 2]), ('text length', [dam, dam ** 2, lw, lw ** 2])]:
                    Q = np.linalg.qr(dm(np.column_stack(C), s))[0]; y, x = dm(robust_z(Y), s), dm(g[['post']], s); y0, xr = y - Q @ (Q.T @ y), (x - Q @ (Q.T @ x))[:, 0]; obs = np.linalg.norm(xr @ y0) / (xr @ xr); nul = []
                    for _ in range(300):
                        pi = np.arange(len(s))
                        for i in idx: pi[i] = rng.permutation(i)
                        nul.append(np.linalg.norm(xr @ y0[pi]) / (xr @ xr))
                    out.append(dict(event=nm, strata=sl, rep=rep, control=lab, before=int((1 - g.post).sum()), after=int(g.post.sum()), shift=obs, null=np.median(nul), excess=obs - np.median(nul), p=(np.sum(np.array(nul) >= obs) + 1) / 301))
    R = pd.DataFrame(out); R.to_csv(f'{RES}/16c_events.csv', index=False); print(R.round(3).to_string())
else:
    d = d[d.hw.between(1/3, 3) & d.genre.eq('Administrative') & (d.n_words >= 5)]; out = []
    def bs(g, B=300):
        s = (g.site + '|' + g.museum); g = g[s.map(s.value_counts()) >= 4]; s = (g.site + '|' + g.museum).values; A = np.column_stack([g.lw, np.log(g.hw)])
        if len(g) < 40: return None
        def f(i): Z = dm(A[i], s[i]); return Z[:, 0] @ Z[:, 1] / (Z[:, 0] @ Z[:, 0])
        b = [f(rng.integers(0, len(g), len(g))) for _ in range(B)]; return len(g), f(np.arange(len(g))), np.quantile(b, .025), np.quantile(b, .975)
    for q, sel in [('all', d.damage > -1), ('better-preserved half', d.damage <= d.groupby('period').damage.transform('median'))]:
        for p in ['ED IIIb', 'Old Akkadian', 'Lagash II', 'Ur III', 'Early Old Babylonian', 'Old Babylonian']:
            for site in ['ALL', 'Girsu', 'Umma', 'Adab', 'Nippur', 'not Girsu']:
                g = d[sel & (d.period == p) & ((site == 'ALL') | (d.site == site) | ((site == 'not Girsu') & (d.site != 'Girsu')))]; r = bs(g)
                if r: out.append(dict(sample=q, period=p, site=site, n=r[0], slope=r[1], lo=r[2], hi=r[3], hw_short=g[g.n_words <= 20].hw.median(), hw_long=g[g.n_words >= 60].hw.median(), n_long=int((g.n_words >= 60).sum())))
        um = d[sel & (d.period == 'Ur III') & (d.site == 'Umma')]
    R = pd.DataFrame(out); R.to_csv(f'{RES}/16c_growth_sites.csv', index=False); print(R.round(2).to_string())
    g = d[(d.period.isin(['ED IIIb', 'Old Akkadian'])) & (d.site == 'Girsu')]; print(g.groupby(['period', 'museum']).size().sort_values(ascending=False).head(10)); print(g[g.period == 'Old Akkadian'].source.value_counts().to_dict())
