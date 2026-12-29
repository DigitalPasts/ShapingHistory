"""Step 16b. Follow-up to 16: what removes or keeps the event shifts (length, topics, matching on length), and a tablet-level
bootstrap of height vs width growth. Usage: 16b_b1_followup.py events|growth. Writes RES/16b_<part>.csv. Exploratory."""
import sys, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
from _cfg import *; from _design import load, robust_z, topic_cols
rng = np.random.default_rng(SEED); part = sys.argv[1]
def dm(A, g): A = pd.DataFrame(np.asarray(A, float)); return (A - A.groupby(np.asarray(g)).transform('mean')).values
d = load(require_geom=False); d['museum'] = d.museum_no.astype(str).str.extract(r'^\s*([^\W\d_]+)')[0].fillna('none')
if part == 'events':
    d = d[d.genre.isin(['Administrative', 'Letter', 'Legal', 'Business / Contracts']) & d.hw.between(1/3, 3)]; T = topic_cols(d); k = d.king_final.astype(str); yk = d.year_known.fillna(False).astype(bool); out = []
    EV = [('Urukagina', 'ED IIIb', k.isin(['Lugalanda', 'Enentarzi']), k.str.startswith('Urukagina')), ('Urukagina vs Lugalanda only', 'ED IIIb', k.eq('Lugalanda'), k.str.startswith('Urukagina')), ('Šulgi 39', 'Ur III', yk & d.bce.between(2055, 2074), yk & d.bce.between(2035, 2054))]
    for nm, p, b_, a_ in EV:
        h = d[(d.period == p) & (b_ | a_)].copy(); h['post'] = a_[h.index].astype(float); h['st'] = h.site + '|' + h.genre; ok = h.groupby('st').post.agg(lambda z: z.sum() >= 3 and (1 - z).sum() >= 3); h = h[h.st.isin(ok[ok].index)]
        print('\n==', nm, 'sources', h.groupby('post').source.value_counts().to_dict()); print(h.groupby('post')[['n_words', 'hw', 'thick_side', 'corner_fill', 'damage']].median().round(2).to_string()); h['len_bin'] = pd.qcut(h.n_words, 5, duplicates='drop')
        print(h.groupby(['len_bin', 'post']).agg(n=('hw', 'size'), hw=('hw', 'median'), thick=('thick_side', 'median'), corner=('corner_fill', 'median')).round(2).unstack().to_string())
        print('dominant topic share', h.assign(t=h[T].idxmax(axis=1)).groupby('post').t.value_counts(normalize=True).round(2).groupby(level=0).head(5).to_dict())
        W = h[T].values; W = W / np.maximum(W.sum(1, keepdims=True), 1e-9); W = W[:, W.std(0) > 1e-3][:, :-1]; dam, lw = robust_z(h[['damage']]), robust_z(h[['log_words']]); D = [dam, dam ** 2]; L = [lw, lw ** 2]
        lb = pd.qcut(h.log_words.rank(method='first'), 20, labels=False).astype(str)
        for lab, C, st in [('none', D, h.st), ('length', D + L, h.st), ('topics', D + [W], h.st), ('length + topics', D + L + [W], h.st), ('matched on length (20 bins)', D, h.st + '|' + lb), ('matched on main topic', D, h.st + '|' + h[T].idxmax(axis=1)), ('matched on main topic, + length', D + L, h.st + '|' + h[T].idxmax(axis=1))]:
            s = st.values; C = dm(np.column_stack(C), s); y, x = dm(robust_z(h[VAE].values), s), dm(h[['post']], s); Q = np.linalg.qr(C)[0]; y0, xr = y - Q @ (Q.T @ y), (x - Q @ (Q.T @ x))[:, 0]
            obs = np.linalg.norm(xr @ y0) / (xr @ xr); idx = list(pd.Series(range(len(s))).groupby(s).indices.values()); nul = []
            for _ in range(500):
                pi = np.arange(len(s))
                for i in idx: pi[i] = rng.permutation(i)
                nul.append(np.linalg.norm(xr @ y0[pi]) / (xr @ xr))
            out.append(dict(event=nm, control=lab, n=len(h), shift=obs, null=np.median(nul), excess=obs - np.median(nul), p=(np.sum(np.array(nul) >= obs) + 1) / 501, post_variance_left=(xr @ xr) / (x[:, 0] @ x[:, 0])))
    R = pd.DataFrame(out); R.to_csv(f'{RES}/16b_events.csv', index=False); print(R.round(3).to_string())
else:
    q = pd.read_csv(f'{PKG}/D_corrections/dimension_corrections.csv.gz'); q = q[q.use_in_analysis.astype(str) == 'True'].drop_duplicates('artifact_id').set_index('artifact_id')
    d['H'], d['W'] = d.id.map(q.height_corr), d.id.map(q.width_corr); d = d[(d.n_words >= 5) & (d.H > 0) & (d.W > 0) & (d.damage <= d.groupby('period').damage.transform('median'))]; T = topic_cols(d); d['top'] = d[T].idxmax(axis=1); out = []
    for lab, st in [('site x genre', d.site_genre), ('+ main topic', d.site_genre + '|' + d.top)]:
        for p, g in d.groupby('period'):
            s = st[g.index]; g = g[s.map(s.value_counts()) >= 4]; s = st[g.index].values
            if len(g) < 60: continue
            A = np.column_stack([np.log(g.n_words), np.log(g.H), np.log(g.W)])
            def f(i): Z = dm(A[i], s[i]); x = Z[:, 0]; return x @ Z[:, 1] / (x @ x), x @ Z[:, 2] / (x @ x)
            o = f(np.arange(len(g))); B = np.array([f(rng.integers(0, len(g), len(g))) for _ in range(300)]); diff = B[:, 0] - B[:, 1]
            out.append(dict(strata=lab, period=p, n=len(g), height=o[0], h_lo=np.quantile(B[:, 0], .025), h_hi=np.quantile(B[:, 0], .975), width=o[1], w_lo=np.quantile(B[:, 1], .025), w_hi=np.quantile(B[:, 1], .975), diff=o[0] - o[1], d_lo=np.quantile(diff, .025), d_hi=np.quantile(diff, .975)))
    R = pd.DataFrame(out); R.to_csv(f'{RES}/16b_growth.csv', index=False); print(R.round(2).to_string())
