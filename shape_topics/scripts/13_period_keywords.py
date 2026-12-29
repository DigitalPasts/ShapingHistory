"""Step 13. Keyword x shape analysis INSIDE each period, on one shared rule, so periods can be compared.
For every period with >= MIN_PERIOD analysed tablets that have silhouette measures:
  keywords  = glossed nouns (English guide word), domain not 'other' / names / numbers-measures, on >= MIN_KW tablets of the period
  shape     = three readable measures: thickness (side view / obverse width, log), height-to-width (log), corner fullness
  controls  = site x genre fixed effects of the period, log text length, damage, number of views
  effect    = mean controlled shape of tablets WITH the keyword minus WITHOUT it, in robust SD units of the period
  test      = partial correlation; null = shape rows permuted within site x genre (N_PERM); family-wise threshold = 95% quantile
              of max |r| over all keywords x 3 measures of the period; plus BH q-values
Then the cross-period list: keywords tested in >= MIN_TESTED periods and family-wise significant in >= MIN_SIG periods.
Also the same test one level up: semantic domains ('text largely about X' = >= 20% of content words in domain X).
Writes RES/13_period_domain_effects.csv, RES/13_period_keyword_effects.csv (all tests), RES/13_period_summary.csv, RES/13_recurrent_keywords.csv."""
import os, json, numpy as np, pandas as pd, scipy.sparse as sp
from _cfg import *; from _design import load, robust_z, residualize
reset_checks()
N_PERM = int(os.environ.get('ST_NPERM_PER', 300)); MIN_PERIOD, MIN_KW, MIN_TESTED, MIN_SIG = 300, 25, 4, 2; N_SPLIT = 20
MEAS = {'thickness': 'thick_side', 'height_to_width': 'hw', 'corner_fullness': 'corner_fill'}
rng = np.random.default_rng(SEED)
d = load(require_geom=True)
# concept presence matrix aligned to d
Z = sp.load_npz(f'{WORK}/concepts.npz').tocsr(); ix = json.load(open(f'{WORK}/concepts_index.json'))
row = pd.Series(np.arange(len(ix['ids'])), index=ix['ids']); keep = d.id.isin(row.index); d = d[keep].reset_index(drop=True)
X = (Z[row.loc[d.id].values] > 0).astype(np.float32).tocsc(); vocab = np.array(ix['vocab'])
# concept -> domain (majority by token count), keyword rule
L = pd.read_parquet(f'{WORK}/lexicon.parquet'); L = L[L.kind == 'content']
dom = L.groupby(['concept', 'domain']).n.sum().reset_index().sort_values('n').drop_duplicates('concept', keep='last').set_index('concept').domain
def is_kw(c):
    return (':' not in c) and dom.get(c, 'other') not in ('other', 'name', 'measures_numbers') and len(c) > 1
kwmask = np.array([is_kw(c) for c in vocab])
check(kwmask.sum() > 500, 'enough glossed noun keywords in the vocabulary', n=int(kwmask.sum()))
pc = d.period.value_counts(); periods = [p for p in pc.index if pc[p] >= MIN_PERIOD]
check(len(periods) >= 8, 'at least 8 periods with enough analysed tablets', periods=periods)
def run(Xall, names, okmask, label, min_n):
    rows, summ = [], []
    for p in periods:
        m = (d.period == p).values; g = d[m].reset_index(drop=True); Xp = Xall[m]
        n_kw = np.asarray(Xp.sum(0)).ravel(); cand = np.where(okmask & (n_kw >= min_n) & (n_kw <= .9 * len(g)))[0]
        if len(cand) == 0: continue
        sg = g.site_genre.values; vc = pd.Series(sg).value_counts(); sg = np.where(pd.Series(sg).map(vc) >= 30, sg, 'other')
        C = np.column_stack([pd.get_dummies(sg, drop_first=True).astype(float).values, robust_z(g[['log_words', 'damage', 'n_big_parts']].values)])
        S = np.column_stack([np.log(g.thick_side.clip(lower=1e-3)), np.log(g.hw.clip(lower=1e-3)), g.corner_fill]).astype(float)
        ok = ~np.isnan(S).any(1); g, C, S, sg = g[ok].reset_index(drop=True), C[ok], S[ok], sg[ok]
        Xk = Xp[ok][:, cand]; Xk = Xk.toarray() if sp.issparse(Xk) else np.asarray(Xk, float)
        S = robust_z(S); Sr = residualize(S, C); Xr = residualize(Xk, C)
        Sn = Sr / np.linalg.norm(Sr, axis=0); Xn = Xr / np.linalg.norm(Xr, axis=0)
        r = Xn.T @ Sn
        eff = np.array([[Sr[Xk[:, j] > 0, k].mean() - Sr[Xk[:, j] == 0, k].mean() for k in range(3)] for j in range(len(cand))])
        groups = pd.Series(np.arange(len(g))).groupby(sg).indices
        mx = []
        for _ in range(N_PERM):
            pi = np.arange(len(g))
            for idx in groups.values(): pi[idx] = rng.permutation(idx)
            mx.append(np.abs(Xn.T @ Sn[pi]).max())
        thr = float(np.quantile(mx, .95))
        from scipy.stats import norm
        pz = 2 * norm.sf(np.abs(r) * np.sqrt(len(g) - C.shape[1] - 2)); flat = pz.ravel(); o = np.argsort(flat); q = np.empty_like(flat)
        q[o] = np.minimum.accumulate((flat[o] * len(flat) / np.arange(1, len(flat) + 1))[::-1])[::-1]; q = q.reshape(pz.shape)
        for j, c in enumerate(cand):
            for k, mname in enumerate(MEAS):
                rows.append(dict(period=p, concept=names[c], domain=dom.get(names[c], names[c]), measure=mname, n_with=int((Xk[:, j] > 0).sum()), n_period=len(g),
                                 r=r[j, k], effect_sd=eff[j, k], thr_fwer=thr, sig_fwer=abs(r[j, k]) >= thr, q_bh=q[j, k]))
        # split-half reliability of the period's effect profile (halves drawn within site x genre), Spearman-Brown corrected
        def effects(idx):
            Sh = residualize(S[idx], C[idx]); Xh = Xk[idx]
            return np.array([[Sh[Xh[:, j] > 0, k].mean() - Sh[Xh[:, j] == 0, k].mean() if 0 < (Xh[:, j] > 0).sum() < len(idx) else np.nan for k in range(3)] for j in range(len(cand))]).ravel()
        rel = []
        for _ in range(N_SPLIT):
            half = np.zeros(len(g), bool)
            for idx in groups.values(): half[rng.permutation(idx)[:len(idx) // 2]] = True
            a_, b_ = effects(np.where(half)[0]), effects(np.where(~half)[0]); ok_ = np.isfinite(a_) & np.isfinite(b_)
            rel.append(np.corrcoef(a_[ok_], b_[ok_])[0, 1])
        r_half = float(np.nanmean(rel)); rel_sb = 2 * r_half / (1 + r_half) if r_half > -1 else np.nan
        summ.append(dict(level=label, period=p, n=len(g), units_tested=len(cand), reliability=rel_sb, thr_fwer=thr, n_sig_fwer=int((np.abs(r) >= thr).sum()), n_sig_q05=int((q < .05).sum())))
        print(label, p, len(g), len(cand), round(thr, 3), int((np.abs(r) >= thr).sum()), flush=True)
    return pd.DataFrame(rows), pd.DataFrame(summ)
# level 1: semantic domains ("text largely about X" = domain share of content words >= DOM_SHARE)
DOM_SHARE = 0.2
DCOLS = [c for c in d.columns if c.startswith('d_') and c not in ('d_other', 'd_measures_numbers')]
XD = (d[DCOLS].fillna(0).values >= DOM_SHARE).astype(float); dnames = np.array([c[2:] for c in DCOLS])
ED, SD = run(XD, dnames, np.ones(len(DCOLS), bool), 'domain', MIN_KW)
ED.to_csv(f'{RES}/13_period_domain_effects.csv', index=False)
# level 2: single keywords
E, SU = run(X, vocab, kwmask, 'keyword', MIN_KW)
SU = pd.concat([SD, SU]); rows = None
E.to_csv(f'{RES}/13_period_keyword_effects.csv', index=False)
SU.to_csv(f'{RES}/13_period_summary.csv', index=False); print(SU)
check((SU.level == 'keyword').sum() >= 8 and (SU.level == 'domain').sum() >= 8, 'per-period tests ran for >= 8 periods', n=len(SU))
check(np.isfinite(E.r).all() and np.isfinite(E.effect_sd).all(), 'all per-period statistics are finite')
# cross-period: keyword-level (any of the 3 measures)
K = E.groupby(['concept', 'period']).agg(sig=('sig_fwer', 'any'), domain=('domain', 'first')).reset_index()
R = K.groupby('concept').agg(domain=('domain', 'first'), periods_tested=('period', 'nunique'), periods_sig=('sig', 'sum')).reset_index()
R['sig_periods'] = R.concept.map(K[K.sig].groupby('concept').period.apply(lambda s: '; '.join(sorted(s))))
# direction consistency for thickness and h/w among significant periods
for mname in MEAS:
    s = E[(E.measure == mname) & E.sig_fwer].groupby('concept').effect_sd
    R[f'{mname}_sig_pos'] = R.concept.map(s.apply(lambda x: (x > 0).sum())).fillna(0).astype(int)
    R[f'{mname}_sig_neg'] = R.concept.map(s.apply(lambda x: (x < 0).sum())).fillna(0).astype(int)
R['recurrent'] = (R.periods_tested >= MIN_TESTED) & (R.periods_sig >= MIN_SIG)
R = R.sort_values(['recurrent', 'periods_sig', 'periods_tested'], ascending=False); R.to_csv(f'{RES}/13_recurrent_keywords.csv', index=False)
print(R[R.recurrent].head(40).to_string())
check(R.recurrent.sum() >= 6, 'at least 6 recurrent keywords (tested in >=4 periods, significant in >=2)', n=int(R.recurrent.sum()))
manifest('13_period_keywords', rows=len(E), recurrent=int(R.recurrent.sum()))
