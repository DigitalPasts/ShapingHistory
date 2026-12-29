"""Step 16. Checks made for the ERC B1 (29 Dec 2026). Exploratory: designed AFTER seeing the results of steps 13-15.
links    step 13's family-wise links retested (a) within museum and (b) in Ur III, without BDTNS messenger texts
growth   does the tablet grow with its text? log(mm height), log(mm width) and outline height/width on log(words), better-
         preserved tablets, site x genre x museum fixed effects, by period and, in Ur III, by BDTNS text type
events   the ten turning points: shift in 12 VAE numbers inside site x type (x museum) with and without text length and the 20
         text topics. Topic slopes are fitted jointly with the before/after term, so the event cannot be absorbed by them
sim      similarity of keyword-shape profiles between periods against a null (shape rows permuted within strata), which
         keeps keyword co-occurrence; the keyword bootstrap in step 15 treated co-occurring keywords as independent
Usage: python 16_b1_checks.py links|growth|events|sim     Writes RES/16_<part>.csv"""
import sys, os, json, numpy as np, pandas as pd, scipy.sparse as sp, warnings; warnings.filterwarnings('ignore')
from _cfg import *; from _design import load, robust_z, residualize, topic_cols
part = sys.argv[1]; rng = np.random.default_rng(SEED)
d = load(require_geom=part != 'growth')
d['museum'] = d.museum_no.astype(str).str.extract(r'^\s*([^\W\d_]+)')[0].fillna('none')
bd = pd.read_csv(f'{PKG}/E_companion_databases/bdtns/bdtns_types.csv').dropna(subset=['CDLI_id']); bd = bd[bd.field == 'tipotexto']
d['bdtns'] = d.id.map(bd.drop_duplicates('CDLI_id').set_index('CDLI_id').label)
def dm(A, g):                                    # demean within groups
    A = pd.DataFrame(np.asarray(A, float)); return (A - A.groupby(np.asarray(g)).transform('mean')).values
def shape3(g): return robust_z(np.column_stack([np.log(g.thick_side.clip(lower=1e-3)), np.log(g.hw.clip(lower=1e-3)), g.corner_fill]))
def num(g): return robust_z(g[['log_words', 'damage', 'n_big_parts']].values)
MEAS = ['thickness', 'height_to_width', 'corner_fullness']
if part in ('links', 'sim'):
    Z = sp.load_npz(f'{WORK}/concepts.npz').tocsr(); ix = json.load(open(f'{WORK}/concepts_index.json'))
    row = pd.Series(np.arange(len(ix['ids'])), index=ix['ids']); d = d[d.id.isin(row.index)].reset_index(drop=True)
    X = (Z[row.loc[d.id].values] > 0).astype(float).tocsc(); v = {c: i for i, c in enumerate(ix['vocab'])}
    E = pd.read_csv(f'{RES}/13_period_keyword_effects.csv')
def pcorr(g, xk, st):
    keep = pd.Series(st).map(pd.Series(st).value_counts()).values >= 5; g, xk, st = g[keep], xk[keep], np.asarray(st)[keep]
    C, S, x = dm(num(g), st), dm(shape3(g), st), dm(xk, st)
    fit = lambda Y: Y - C @ np.linalg.lstsq(C, Y, rcond=None)[0]
    S, x = fit(S), fit(x); S /= np.linalg.norm(S, axis=0); n = np.linalg.norm(x, axis=0); x = x / np.where(n > 1e-9, n, np.nan); return x, S, st
if part == 'links':
    out = []
    for p, e in E[E.sig_fwer].groupby('period'):
        m = (d.period == p).values; g = d[m].reset_index(drop=True); ks = e.concept.unique(); xk = X[m][:, [v[k] for k in ks]].toarray()
        for lab, sel, st in [('site x genre', np.ones(len(g), bool), g.site_genre), ('+ museum', np.ones(len(g), bool), g.site_genre + '|' + g.museum),
                             ('+ museum, no messenger texts', (g.bdtns != 'Messenger Text').values, g.site_genre + '|' + g.museum)]:
            if 'messenger' in lab and p != 'Ur III': continue
            x, S, s_ = pcorr(g[sel].reset_index(drop=True), xk[sel], st[sel].values); r = x.T @ S; idx = list(pd.Series(range(len(s_))).groupby(s_).indices.values()); ge = np.zeros_like(r)
            for b in range(500):
                pi = np.arange(len(s_))
                for i in idx: pi[i] = rng.permutation(i)
                ge += np.abs(x.T @ S[pi]) >= np.abs(r)
            for _, q in e.iterrows():
                i, j = list(ks).index(q.concept), MEAS.index(q.measure); out.append(dict(period=p, concept=q.concept, measure=q.measure, control=lab, r_step13=q.r, r=r[i, j], p=(ge[i, j] + 1) / 501, n=len(s_)))
    R = pd.DataFrame(out); R['holds'] = (R.p < .05) & (np.sign(R.r) == np.sign(R.r_step13)); R.to_csv(f'{RES}/16_links.csv', index=False)
    print(R.groupby(['period', 'control']).holds.agg(['sum', 'size']).to_string()); print(R[(R.period != 'Ur III') & (R.control == '+ museum')].round(3).to_string())
    print(R[(R.period == 'Ur III') & R.concept.isin(['potash', 'garlic', 'oil', 'beer', 'bread', 'seal', 'scribe', 'overseer', 'sheep'])].round(3).to_string())
if part == 'growth':
    q = pd.read_csv(f'{PKG}/D_corrections/dimension_corrections.csv.gz'); q = q[q.use_in_analysis.astype(str) == 'True'].drop_duplicates('artifact_id').set_index('artifact_id')
    d['H'], d['W'] = d.id.map(q.height_corr), d.id.map(q.width_corr); d = d[(d.n_words >= 5)]
    d['good'] = d.damage <= d.groupby('period').damage.transform('median'); d['complete'] = d.artifact_preservation.astype(str).str.contains('complete|intact', case=False)
    def slope(g, col):
        g = g.dropna(subset=[col]); g = g[(g[col] > 0)]; st = g.site_genre + '|' + g.museum; g = g[st.map(st.value_counts()) >= 5]; st = (g.site_genre + '|' + g.museum).values
        if len(g) < 40: return np.nan, np.nan, len(g)
        y, x = dm(np.log(g[[col]]), st)[:, 0], dm(np.log(g[['n_words']]), st)[:, 0]; b = x @ y / (x @ x); e = y - b * x
        cl = pd.Series(x * e).groupby(st).sum(); return b, np.sqrt((cl ** 2).sum()) / (x @ x), len(g)      # cluster-robust SE
    out = []
    G = [('period', p, g) for p, g in d.groupby('period')] + [('Ur III type', t, g) for t, g in d[(d.period == 'Ur III')].assign(bdtns=lambda z: z.bdtns.fillna('no BDTNS label')).groupby('bdtns')]
    for sm, f in [('better-preserved outline', lambda g: g[g.good]), ('catalogued complete', lambda g: g[g.complete])]:
        for lv, nm, g in G:
            for c in ['H', 'W', 'hw']: b, se, n = slope(f(g), c); out.append(dict(sample=sm, level=lv, group=nm, outcome=c, slope=b, se=se, n=n))
    R = pd.DataFrame(out).dropna(); R.to_csv(f'{RES}/16_growth.csv', index=False); R['txt'] = R.slope.map('{:+.2f}'.format) + ' ±' + (1.96 * R.se).map('{:.2f}'.format) + ' n' + R.n.astype(str)
    print(R.pivot_table(index=['sample', 'level', 'group'], columns='outcome', values='txt', aggfunc='first').to_string())
if part == 'events':
    d = d[d.genre.isin(['Administrative', 'Letter', 'Legal', 'Business / Contracts']) & d.hw.between(1/3, 3)]; T = topic_cols(d); yk = d.year_known.fillna(False).astype(bool); k = d.king_final
    win = lambda y: (yk & (d.bce > y) & (d.bce <= y + 20), yk & (d.bce <= y) & (d.bce > y - 20))
    EV = [('Urukagina', ['ED IIIb'], (k.isin(['Lugalanda', 'Enentarzi']), k.astype(str).str.startswith('Urukagina'))), ('Šulgi 21', ['Ur III'], win(2072)), ('Šulgi 39', ['Ur III'], win(2054)), ('Ibbi-Suen 3', ['Ur III'], win(2024)),
          ('Hammurabi 1763', ['Old Babylonian'], win(1763)), ('Samsu-iluna 1739', ['Old Babylonian'], win(1739)), ('Sargon II > Sennacherib', ['Neo-Assyrian'], (k == 'Sargon2', k == 'Sennacherib')), ('Esarhaddon 681', ['Neo-Assyrian'], win(681)),
          ('Cyrus 539', ['Neo-Babylonian', 'Achaemenid'], win(539)), ('Darius I 521', ['Neo-Babylonian', 'Achaemenid'], win(521))]
    out = []
    for nm, per, (b_, a_) in EV:
        h = d[d.period.isin(per) & (b_ | a_)].copy(); h['post'] = a_[h.index].astype(int)
        for ctl, st in [('site x type', h.site + '|' + h.genre), ('site x type x museum', h.site + '|' + h.genre + '|' + h.museum)]:
            t = h.assign(st=st); ok = t.groupby('st').post.agg(lambda z: z.sum() >= 3 and (1 - z).sum() >= 3); t = t[t.st.isin(ok[ok].index)]
            nb, na = int((1 - t.post).sum()), int(t.post.sum())
            if min(nb, na) < 15: out.append(dict(event=nm, strata=ctl, content='-', n_before=nb, n_after=na)); continue
            s = t.st.values; Y = robust_z(t[VAE].values); post = t.post.values.astype(float); W = t[T].values; W = W / np.maximum(W.sum(1, keepdims=True), 1e-9); W = W[:, W.std(0) > 1e-3][:, :-1]
            lw, dam = robust_z(t[['log_words']].values), robust_z(t[['damage']].values)
            for lab, C in [('none', [dam, dam ** 2]), ('length + topics', [dam, dam ** 2, lw, lw ** 2, W])]:
                C = dm(np.column_stack(C), s); y, x = dm(Y, s), dm(post[:, None], s); B = np.linalg.lstsq(np.column_stack([x, C]), y, rcond=None)[0]; y2 = y - C @ B[1:]
                idx = list(pd.Series(range(len(s))).groupby(s).indices.values()); xr = x[:, 0] - C @ np.linalg.lstsq(C, x[:, 0], rcond=None)[0]
                obs = np.linalg.norm(B[0]); y0 = y - C @ np.linalg.lstsq(C, y, rcond=None)[0]; nul = []
                for _ in range(500):                       # Freedman-Lane: permute reduced-model residuals within strata
                    pi = np.arange(len(s))
                    for i in idx: pi[i] = rng.permutation(i)
                    nul.append(np.linalg.norm(xr @ y0[pi] / (xr @ xr)))
                out.append(dict(event=nm, strata=ctl, content=lab, n_before=nb, n_after=na, shift=obs, null_median=np.median(nul), excess=obs - np.median(nul), p=(np.sum(np.array(nul) >= obs) + 1) / 501))
    R = pd.DataFrame(out); R.to_csv(f'{RES}/16_events.csv', index=False); print(R.round(3).to_string())
if part == 'sim':
    PAIRS = [('Old Akkadian', 'Ur III'), ('Ur III', 'Early Old Babylonian'), ('Early Old Babylonian', 'Old Babylonian'), ('Old Babylonian', 'Middle Assyrian'), ('Middle Assyrian', 'Neo-Assyrian'), ('Neo-Assyrian', 'Neo-Babylonian')]
    kw = E.groupby('period').concept.unique(); out = []
    def prep(p, ks):
        m = (d.period == p).values; g = d[m].reset_index(drop=True); xk = X[m][:, [v[k] for k in ks]].toarray(); s = g.site_genre.values
        C = np.column_stack([pd.get_dummies(s, drop_first=True).astype(float).values, num(g)]); Sr = residualize(shape3(g), C); w = xk / xk.sum(0) - (1 - xk) / (1 - xk).sum(0); return w, Sr, list(pd.Series(range(len(s))).groupby(s).indices.values())
    for a, b in PAIRS:
        ks = sorted(set(kw[a]) & set(kw[b])); wa, Sa, ia = prep(a, ks); wb, Sb, ib = prep(b, ks); cr = lambda A, B: np.corrcoef(A.ravel(), B.ravel())[0, 1]
        ea, eb = wa.T @ Sa, wb.T @ Sb; obs = cr(ea, eb); nul = []
        for _ in range(500):
            pi = np.arange(len(Sb))
            for i in ib: pi[i] = rng.permutation(i)
            nul.append(cr(ea, wb.T @ Sb[pi]))
        nul = np.array(nul); out.append(dict(a=a, b=b, keywords=len(ks), r=obs, null_lo=np.quantile(nul, .025), null_hi=np.quantile(nul, .975), p=(np.sum(np.abs(nul) >= abs(obs)) + 1) / 501))
    R = pd.DataFrame(out); R.to_csv(f'{RES}/16_sim.csv', index=False); print(R.round(3).to_string())
