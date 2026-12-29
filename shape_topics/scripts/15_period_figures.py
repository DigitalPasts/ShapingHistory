"""Step 15. Readable period-by-period figures from step 13 (tests) and step 14 (outline canvases).
Outline = average silhouette (obverse + right edge, obverse scaled to one width, so proportions not size) of the tablets that
carry a keyword (coloured line), drawn over the average of COMPARABLE tablets of the same period without it (grey fill):
the comparison tablets are re-weighted to the keyword tablets' site x genre mix. Statistics come from step 13 (controls,
permutation thresholds); the outlines only show what the numbers mean.
  15_period_cards.png        every period (chronological): its strongest keyword links (family-wise significant, max 6),
                             each with the closest real tablet (P-number); periods with none say so
  15_shape_grid.png          recurrent keywords (rule of step 13) x periods: outline where >= MIN_CELL tablets, bold frame
                             where the period's test is passed
  15_keyword_timelines.png   one small panel per recurrent keyword: effect on thickness, height-to-width, corners per period
                             (filled = family-wise significant), turning points as vertical lines coloured by event type
  15_cross_millennia.png     similarity of the whole keyword-shape profile between successive periods (Babylonian and
                             Assyrian lines), with the political change between them; + full period x period matrix
Writes RES/15_*.csv."""
import json, numpy as np, pandas as pd, scipy.sparse as sp, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from _cfg import *; from _design import load
reset_checks()
MIN_CELL, OW, EW, GAP = 25, 40, 28, 6
rng = np.random.default_rng(SEED)
d = load(require_geom=True)
cv = np.load(f'{WORK}/canvases.npz'); cpos = pd.Series(np.arange(len(cv['ids'])), index=cv['ids'])
d = d[d.id.isin(cpos.index)].reset_index(drop=True); OBV, EDG = cv['obv'], cv['edge']
Z = sp.load_npz(f'{WORK}/concepts.npz').tocsr(); ix = json.load(open(f'{WORK}/concepts_index.json'))
row = pd.Series(np.arange(len(ix['ids'])), index=ix['ids']); d = d[d.id.isin(row.index)].reset_index(drop=True)
X = (Z[row.loc[d.id].values] > 0).tocsc(); vpos = {c: i for i, c in enumerate(ix['vocab'])}
E = pd.read_csv(f'{RES}/13_period_keyword_effects.csv'); R = pd.read_csv(f'{RES}/13_recurrent_keywords.csv'); SU = pd.read_csv(f'{RES}/13_period_summary.csv')
cw = pd.read_csv(f'{PKG}/G_periodo/period_periodo_crosswalk.csv'); cw = cw[cw.authority == 'CDLI'].groupby('corpus_period').first()
start, stop = -cw.periodo_start, -cw.periodo_stop; mid = (start + stop) / 2
periods = sorted(SU[SU.level == 'keyword'].period.unique(), key=lambda p: -mid[p])
EV = pd.read_csv(f'{PKGR}/04_turning_points/turning_point_events.csv')
MEAS_TXT = {'thickness': ('thicker', 'thinner'), 'height_to_width': ('taller', 'squatter'), 'corner_fullness': ('fuller corners', 'rounder corners')}
MCOL = {'thickness': PAL[0], 'height_to_width': PAL[1], 'corner_fullness': PAL[2]}
ETYPES = ['conquest', 'collapse', 'reform', 'foundation', 'succession']; ECOL = dict(zip(ETYPES, [PAL[7], PAL[4], PAL[5], PAL[6], PAL[3]]))
def has(p, c):
    m = (d.period == p).values; col = X[:, vpos[c]].toarray().ravel() > 0; return m & col, m & ~col
def mean_canvas(idx, w=None):
    pos = cpos.loc[d.id.values[idx]].values; w = np.ones(len(pos)) if w is None else w
    w = w / w.sum(); return np.tensordot(w, OBV[pos].astype(float), 1) / 255, np.tensordot(w, EDG[pos].astype(float), 1) / 255
def matched_weights(kw_idx, ref_idx):
    a = d.site_genre.values[kw_idx]; b = d.site_genre.values[ref_idx]
    na, nb = pd.Series(a).value_counts(), pd.Series(b).value_counts(); w = pd.Series(b).map(na / nb).fillna(0).values
    if w.sum() == 0: w = np.ones(len(b))
    return w
PAD = 4
def composite(o, e):
    H = o.shape[0]; out = np.zeros((H + 2 * PAD, OW + GAP + EW + 2 * PAD)); out[PAD:PAD + H, PAD:PAD + OW] = o; out[PAD:PAD + H, PAD + OW + GAP:PAD + OW + GAP + EW] = e; return out
def draw(ax, kw_idx, ref_idx, color, title=None, sig=False):
    ko, ke = mean_canvas(kw_idx); ro, re_ = mean_canvas(ref_idx, matched_weights(kw_idx, ref_idx))
    K, Rf = composite(ko, ke), composite(ro, re_)
    ax.contourf(Rf, levels=[.5, 2], colors=['#e6e6e6']); ax.contour(Rf, levels=[.5], colors=['#777'], linewidths=.9, linestyles='--')
    ax.contour(K, levels=[.5], colors=[color], linewidths=1.6)
    ax.set_xlim(0, K.shape[1]); ax.set_ylim(K.shape[0], 0); ax.set_aspect('equal'); ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values(): s.set_linewidth(2.2 if sig else .4); s.set_color('#111' if sig else '#bbb')
    if title: ax.set_title(title, fontsize=6.5, pad=2)
    return K
USED = set()
def closest(kw_idx, K):
    # the real tablet nearest the average outline, among the better-preserved half (damage <= period median), not shown before
    per = d.period.values[np.where(kw_idx)[0][0]]; dmed = d.damage[d.period == per].median()
    cand_ = kw_idx & (d.damage.values <= dmed) & ~d.P.isin(USED).values
    if cand_.sum() == 0: cand_ = kw_idx
    kw_idx = cand_
    pos = cpos.loc[d.id.values[kw_idx]].values
    C = np.concatenate([OBV[pos].reshape(len(pos), -1), EDG[pos].reshape(len(pos), -1)], 1).astype(float) / 255
    H = OBV.shape[1]; k = np.concatenate([K[PAD:PAD + H, PAD:PAD + OW].ravel(), K[PAD:PAD + H, PAD + OW + GAP:PAD + OW + GAP + EW].ravel()]); i = np.argmin(((C - k) ** 2).sum(1)); P_ = d.P.values[np.where(kw_idx)[0][i]]; USED.add(P_); return P_
def eff_txt(row):
    a, b = MEAS_TXT[row.measure]; return f"{a if row.effect_sd > 0 else b} {abs(row.effect_sd):.2f} SD"
# ---------- (a) period cards ----------
NC = 6; rows_out = []
import cv2
def thumb(ax, P):
    a = cv2.imread(f'{DL}/masks/images_b_w_tablets/{int(P[1:]):06d}.png', 0) > 127
    ys, xs = np.nonzero(a); a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    ax.imshow(~a, cmap='gray', interpolation='antialiased'); ax.set_xticks([]); ax.set_yticks([]); [s_.set_visible(False) for s_ in ax.spines.values()]
    ax.set_title(f'closest real tablet {P}', fontsize=5, pad=1, color='#444')
fig, AX = plt.subplots(2 * len(periods), NC + 1, figsize=(1.55 * (NC + 1), 2.9 * len(periods)), gridspec_kw=dict(width_ratios=[1.6] + [1] * NC, height_ratios=[1, .75] * len(periods)))
for i, p in enumerate(periods):
    axs = AX[2 * i:2 * i + 2].T.T; [a_.axis('off') for a_ in AX[2 * i + 1]]
    s = SU[(SU.level == 'keyword') & (SU.period == p)].iloc[0]; a0 = AX[2 * i, 0]; a0.axis('off')
    a0.text(0, .5, f"{p}\n{int(start[p])}-{int(stop[p])} BCE\n{int(s.n):,} tablets\n{int(s.units_tested)} keywords tested\n{int(s.n_sig_fwer)} links pass", fontsize=7, va='center')
    g = E[(E.period == p) & E.sig_fwer].copy(); g['a'] = g.r.abs(); g = g.sort_values('a', ascending=False).drop_duplicates('concept').head(NC)
    for j in range(NC):
        ax = AX[2 * i, j + 1]
        if j >= len(g):
            ax.axis('off')
            if j == 0: ax.text(.5, .5, 'no keyword passes\nthis period\'s test', ha='center', va='center', fontsize=6.5, color='#555', transform=ax.transAxes)
            continue
        r_ = g.iloc[j]; kw, ref = has(p, r_.concept)
        K = draw(ax, kw, ref, MCOL[r_.measure], f"{r_.concept}\n{eff_txt(r_)} (n={int(r_.n_with)})", sig=False)
        P = closest(kw, K); thumb(AX[2 * i + 1, j + 1], P); AX[2 * i + 1, j + 1].axis('on'); [s_.set_visible(False) for s_ in AX[2 * i + 1, j + 1].spines.values()]
        rows_out.append(dict(period=p, concept=r_.concept, measure=r_.measure, effect_sd=r_.effect_sd, r=r_.r, n_with=r_.n_with, closest_tablet=P))
fig.suptitle('Each period on its own: the keywords whose tablets differ most in shape from comparable tablets (same site and genre)\n'
             'dashed grey = comparable tablets without the keyword; coloured line = average outline of tablets with it (colour = measure that passes: blue thickness, orange height-to-width, green corners); obverse + right edge', fontsize=8)
fig.tight_layout(rect=(0, 0, 1, .975)); fig.savefig(f'{FIG}/15_period_cards.png', dpi=170); plt.close(fig)
pd.DataFrame(rows_out).to_csv(f'{RES}/15_period_cards.csv', index=False)
check(len(rows_out) >= 10, 'period cards show at least 10 significant keyword links', n=len(rows_out))
# ---------- (b) shape grid: recurrent keywords x periods ----------
REC = R[R.recurrent].concept.tolist()
fig, axs = plt.subplots(len(REC), len(periods), figsize=(1.05 * len(periods) + .6, 1.25 * len(REC) + .8))
grid = []
for i, c in enumerate(REC):
    for j, p in enumerate(periods):
        ax = axs[i, j]; kw, ref = has(p, c)
        if kw.sum() < MIN_CELL: ax.axis('off'); continue
        e = E[(E.period == p) & (E.concept == c)]; sig = bool(e.sig_fwer.any())
        best = e.loc[e.r.abs().idxmax()] if len(e) else None
        draw(ax, kw, ref, MCOL[best.measure] if sig else '#333', None, sig=sig)
        if sig: ax.text(.5, -.03, eff_txt(best), transform=ax.transAxes, ha='center', va='top', fontsize=5)
        grid.append(dict(concept=c, period=p, n=int(kw.sum()), sig=sig, measure=best.measure if best is not None else None, effect_sd=best.effect_sd if best is not None else np.nan))
        if j == 0 or not axs[i, j - 1].axison: pass
    axs[i, 0].text(-.15, .5, c, transform=axs[i, 0].transAxes, ha='right', va='center', fontsize=8)
for j, p in enumerate(periods): axs[0, j].set_title(f"{p}\n{int(start[p])}-{int(stop[p])}", fontsize=6.5)
fig.suptitle('Recurrent keywords (tested in >= 4 periods, passing the test in >= 2) across periods. Dashed grey = comparable tablets without the keyword;\n'
             'line = tablets with it; bold frame = the period\'s test is passed (text = strongest measure); empty = fewer than 25 tablets', fontsize=8)
fig.tight_layout(rect=(.04, 0, 1, .96)); fig.savefig(f'{FIG}/15_shape_grid.png', dpi=170); plt.close(fig)
pd.DataFrame(grid).to_csv(f'{RES}/15_shape_grid.csv', index=False)
# ---------- (c) keyword timelines ----------
nc = 4; nr = int(np.ceil(len(REC) / nc))
fig, axs = plt.subplots(nr, nc, figsize=(4.2 * nc, 2.4 * nr), sharex=True, sharey=True); axs = np.atleast_2d(axs)
for k, c in enumerate(REC):
    ax = axs.flat[k]
    for _, e in EV.iterrows():
        t = e.event_type if e.event_type in ECOL else None
        ax.axvline(e.date_bce, color=ECOL.get(t, '#eeeeee'), lw=.7 if t else .4, alpha=.6 if t else 1, zorder=0)
    ax.axhline(0, c='#888', lw=.5)
    em = E[(E.concept == c)].groupby('measure').sig_fwer.sum(); dm = em.idxmax()   # the measure on which the keyword passes most often
    for mname, col in [(dm, MCOL[dm])]:
        g = E[(E.concept == c) & (E.measure == mname)].copy(); g['x'] = g.period.map(mid)
        g = g.sort_values('x', ascending=False)
        ax.plot(g.x, g.effect_sd, '-', c=col, lw=.8, alpha=.5)
        ax.scatter(g.x[~g.sig_fwer], g.effect_sd[~g.sig_fwer], s=18, facecolors='white', edgecolors=col, lw=1, zorder=3)
        ax.scatter(g.x[g.sig_fwer], g.effect_sd[g.sig_fwer], s=30, c=col, zorder=4, label=mname.replace('_', ' ') if k == 0 else None)
    ax.set_title(f"{c}: {dm.replace('_', ' ')}", fontsize=9); ax.set_xlim(2600, 250)
for ax in axs.flat[len(REC):]: ax.axis('off')
for ax in axs[-1]: ax.set_xlabel('year BCE (period midpoints)')
for ax in axs[:, 0]: ax.set_ylabel('difference (SD)')
h = [plt.Line2D([], [], marker='o', ls='', c=MCOL[m], label=m.replace('_', ' ')) for m in MCOL] + \
    [plt.Line2D([], [], marker='o', ls='', mfc='white', mec='#555', label='not significant')] + [plt.Line2D([], [], c=ECOL[t], label=f'turning point: {t}') for t in ETYPES]
fig.legend(handles=h, loc='lower center', ncol=5, fontsize=7, frameon=False)
fig.suptitle('Recurrent keywords through time: how much their tablets differ from comparable tablets (same period, site and genre), in SD units.\nFilled = passes the period\'s family-wise test. Vertical lines = turning-point candidates by type (grey = untyped)', fontsize=9)
fig.tight_layout(rect=(0, .06, 1, .95)); fig.savefig(f'{FIG}/15_keyword_timelines.png', dpi=160); plt.close(fig)
# ---------- (d) cross-millennia similarity ----------
# raw r between two periods' effect profiles is capped by how reliable each profile is (split-half, step 13); the corrected
# value r / sqrt(rel_a * rel_b) is reported only where both periods have a clear profile (reliability >= REL_MIN)
REL_MIN = 0.4
rel = SU[SU.level == 'keyword'].set_index('period').reliability; clear = [p for p in periods if rel[p] >= REL_MIN]
P = E.pivot_table(index=['concept', 'measure'], columns='period', values='effect_sd')
def sim(a, b, B=500):
    m = P[[a, b]].dropna(); kws = m.index.get_level_values(0).unique().values
    if len(kws) < 10: return dict(r=np.nan, lo=np.nan, hi=np.nan, shared_keywords=len(kws))
    r = np.corrcoef(m[a], m[b])[0, 1]; bs = []
    for _ in range(B):
        mm = pd.concat([m.loc[[k]] for k in rng.choice(kws, len(kws))]); bs.append(np.corrcoef(mm[a], mm[b])[0, 1])
    lo, hi = np.nanquantile(bs, [.025, .975]); return dict(r=r, lo=lo, hi=hi, shared_keywords=len(kws))
def corr(v, a, b):
    if rel[a] < REL_MIN or rel[b] < REL_MIN or not np.isfinite(v): return np.nan
    return float(np.clip(v / np.sqrt(rel[a] * rel[b]), -1, 1))
def events_between(a, b):
    ev = EV[EV.date_bce.between(start[b] - 30, start[b] + 30) & EV.periods.apply(lambda s_: a in s_ or b in s_)]
    return ev
M = pd.DataFrame(index=periods, columns=periods, dtype=float); MC = M.copy()
for a in periods:
    for b in periods:
        if a == b: continue
        m = P[[a, b]].dropna()
        if m.index.get_level_values(0).nunique() >= 10: M.loc[a, b] = np.corrcoef(m[a], m[b])[0, 1]; MC.loc[a, b] = corr(M.loc[a, b], a, b)
M.to_csv(f'{RES}/15_period_similarity_matrix.csv'); MC.to_csv(f'{RES}/15_period_similarity_corrected.csv')
LINES = {'Babylonia': ['ED IIIb', 'Old Akkadian', 'Ur III', 'Early Old Babylonian', 'Old Babylonian', 'Middle Babylonian', 'Neo-Babylonian', 'Achaemenid'],
         'Assyria': ['Old Assyrian', 'Middle Assyrian', 'Neo-Assyrian', 'Neo-Babylonian']}
tr = []
for line, seq in LINES.items():
    seq = [p for p in seq if p in periods]
    for a, b in zip(seq[:-1], seq[1:]):
        sm = sim(a, b); ev = events_between(a, b)
        tr.append(dict(line=line, from_=a, to=b, **sm, rel_from=rel[a], rel_to=rel[b], r_corrected=corr(sm['r'], a, b),
                       lo_corrected=corr(sm['lo'], a, b), hi_corrected=corr(sm['hi'], a, b),
                       events='; '.join(f"{x} ({t if t in ECOL else 'untyped'})" for x, t in zip(ev.short, ev.event_type)),
                       types='; '.join(sorted(set(t for t in ev.event_type if t in ECOL)))))
T = pd.DataFrame(tr); T.to_csv(f'{RES}/15_transitions.csv', index=False)
print(T[['line', 'from_', 'to', 'r', 'r_corrected', 'lo_corrected', 'hi_corrected', 'shared_keywords', 'events']].to_string())
check(T.r.notna().sum() >= 5, 'similarity computed for >= 5 period transitions', n=int(T.r.notna().sum()))
check(len(clear) >= 4, 'at least 4 periods with a clear (reliable) keyword-shape profile', clear=clear)
fig = plt.figure(figsize=(15, 7.5)); gs = fig.add_gridspec(1, 2, width_ratios=[1.7, 1])
ax = fig.add_subplot(gs[0]); y = 0; yt, yl = [], []
for line in LINES:
    t = T[T.line == line]
    ax.text(-1.02, y - .2, line, fontsize=9, fontweight='bold'); y += .8
    for _, r_ in t.iterrows():
        col = ECOL.get(r_.types.split('; ')[0], '#555') if r_.types else '#555'
        if np.isfinite(r_.r_corrected):
            ax.errorbar(r_.r_corrected, y, xerr=[[r_.r_corrected - r_.lo_corrected], [r_.hi_corrected - r_.r_corrected]], fmt='o', c=col, ms=8, capsize=3, lw=1.4)
        else:
            ax.text(0, y, 'not judged: one period has no clear profile', fontsize=6.5, color='#888', va='center', ha='center')
        yt.append(y); evs = r_.events.split('; ') if r_.events else []
        yl.append(f"{r_.from_} > {r_.to}\n" + ('; '.join(evs[:2]) + (f' +{len(evs) - 2}' if len(evs) > 2 else '') if evs else 'no candidate event at the boundary')); y += 1
    y += .4
ax.axvline(0, c='#888', lw=.6); ax.set_yticks(yt); ax.set_yticklabels(yl, fontsize=6.3); ax.set_ylim(y, -.8); ax.set_xlim(-1.05, 1.05)
ax.set_xlabel('similarity of the keyword-shape profile, corrected for reliability (1 = same links, 0 = unrelated, -1 = reversed)')
h = [plt.Line2D([], [], marker='o', ls='', c=ECOL[t], label=t) for t in ETYPES] + [plt.Line2D([], [], marker='o', ls='', c='#555', label='untyped / none')]
ax.legend(handles=h, title='turning point at the boundary', fontsize=7, title_fontsize=7, loc='lower right', ncol=2)
ax.set_title('Successive periods: are the same words still written on the same shapes?', fontsize=9, loc='left')
ax = fig.add_subplot(gs[1]); V = MC.loc[clear, clear].values.astype(float); im = ax.imshow(V, cmap='RdBu_r', vmin=-1, vmax=1)
ax.set_xticks(range(len(clear))); ax.set_xticklabels(clear, rotation=60, ha='right', fontsize=7); ax.set_yticks(range(len(clear))); ax.set_yticklabels(clear, fontsize=7)
for i_ in range(len(clear)):
    for j_ in range(len(clear)):
        v = V[i_, j_]
        if np.isfinite(v): ax.text(j_, i_, f'{v:.2f}', ha='center', va='center', fontsize=6.5, color='white' if abs(v) > .55 else '#222')
fig.colorbar(im, ax=ax, shrink=.6, label='corrected similarity'); ax.set_title(f'All pairs of clear periods\n(reliability >= {REL_MIN})', fontsize=9)
fig.suptitle('Across the millennia: similarity of each period\'s keyword-shape links (all keywords tested in both; thickness, height-to-width, corners).\n'
             'Point = similarity with 95% bootstrap interval over keywords, divided by the ceiling set by each period\'s split-half reliability', fontsize=9)
fig.tight_layout(rect=(0, 0, 1, .93)); fig.savefig(f'{FIG}/15_cross_millennia.png', dpi=160); plt.close(fig)
# ---------- (e) main strip: clear periods in time, their strongest links, and the continuity between neighbours ----------
NR = 3; cols_ = clear
fig = plt.figure(figsize=(2.35 * len(cols_), 2.0 * NR + 2.2)); gs = fig.add_gridspec(NR + 1, 2 * len(cols_), height_ratios=[.55] + [1] * NR, width_ratios=[1, .62] * len(cols_), hspace=.55, wspace=.08)
strip = []; USED.clear()
for j, p in enumerate(cols_):
    hd = fig.add_subplot(gs[0, 2 * j:2 * j + 2]); hd.axis('off')
    s_ = SU[(SU.level == 'keyword') & (SU.period == p)].iloc[0]
    hd.text(.5, .75, p, ha='center', fontsize=9, fontweight='bold', transform=hd.transAxes)
    hd.text(.5, .3, f"{int(start[p])}-{int(stop[p])} BCE  ·  {int(s_.n):,} tablets\nreliability {rel[p]:.2f}  ·  {int(s_.n_sig_fwer)} links pass", ha='center', fontsize=6.5, color='#444', transform=hd.transAxes)
    if j > 0:
        a = cols_[j - 1]; v = MC.loc[a, p]; ev = events_between(a, p)
        txt = (f"similarity {v:+.2f}" if np.isfinite(v) else 'similarity n/a') + ('\n' + '\n'.join(ev.short.head(2)) if len(ev) else '')
        hd.annotate(txt, xy=(-.02, .05), xycoords='axes fraction', ha='center', va='top', fontsize=6, color=ECOL.get(ev.event_type.iloc[0], '#555') if len(ev) else '#555')
        strip.append(dict(from_=a, to=p, similarity_corrected=v, events='; '.join(ev.short)))
    g = E[(E.period == p) & E.sig_fwer].copy(); g['a'] = g.r.abs(); g = g.sort_values('a', ascending=False).drop_duplicates('concept').head(NR)
    for i in range(NR):
        ax = fig.add_subplot(gs[i + 1, 2 * j]); axr = fig.add_subplot(gs[i + 1, 2 * j + 1])
        if i >= len(g): ax.axis('off'); axr.axis('off'); continue
        r_ = g.iloc[i]; kw, ref = has(p, r_.concept)
        K = draw(ax, kw, ref, MCOL[r_.measure], f"{r_.concept}: {eff_txt(r_)}", sig=False); Pn = closest(kw, K); thumb(axr, Pn); axr.set_title(Pn, fontsize=5, pad=1, color='#444')
fig.suptitle('Tablet shape and what the text is about, period by period (periods with a clear keyword-shape profile, in time order).\n'
             'Outline: tablets with the keyword (colour = measure: blue thickness, orange height-to-width, green corners) over comparable tablets of the same site and genre without it (dashed grey);\n'
             'beside it the real tablet closest to that average. Between periods: how far the next period keeps the same links (corrected similarity) and the turning point at the boundary', fontsize=8)
fig.savefig(f'{FIG}/15_main_strip.png', dpi=170, bbox_inches='tight'); plt.close(fig)
pd.DataFrame(strip).to_csv(f'{RES}/15_main_strip.csv', index=False)
manifest('15_period_figures', cards=len(rows_out), transitions=len(T), clear=len(clear))
