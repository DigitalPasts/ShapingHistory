"""Step 17. Figure for the ERC B1: (top) average outline of short vs long administrative texts before and after the Sargonic break;
(bottom left) height/width by text length; (bottom right) event shift with and without text length (step 16c, within museum)."""
import numpy as np, pandas as pd, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from _cfg import *
reset_checks(); rng = np.random.default_rng(SEED)
d = pd.read_parquet(f'{WORK}/corpus.parquet').merge(pd.read_parquet(f'{WORK}/text_features.parquet')[['id', 'n_words']], on='id')
d = d[d.is_tablet & d.genre.eq('Administrative') & (d.n_words >= 5) & d.hw.between(1/3, 3)]
d = d[d.damage.fillna(d.damage.median()) <= d.groupby('period').damage.transform('median')]
cv = np.load(f'{WORK}/canvases.npz'); pos = pd.Series(np.arange(len(cv['ids'])), index=cv['ids']); O = cv['obv']
PER = {'ED IIIb': PAL[7], 'Old Akkadian': PAL[3], 'Ur III': PAL[0], 'Old Babylonian': PAL[2]}
fig = plt.figure(figsize=(11, 7.6)); gs = fig.add_gridspec(2, 4, height_ratios=[.8, 1.25], hspace=.12, wspace=.5)
for j, (p, c) in enumerate(PER.items()):
    ax = fig.add_subplot(gs[0, j]); g = d[(d.period == p) & d.id.isin(pos.index)]
    for sel, ls, col, lw in [(g.n_words <= 20, '--', '#777', 1.4), (g.n_words >= 60, '-', c, 2.4)]:
        m = np.pad(O[pos.loc[g[sel].id].values].astype(float).mean(0) / 255, 4); ax.contour(m, levels=[.5], colors=[col], linestyles=ls, linewidths=lw)
    ax.set_ylim(m.shape[0], 0); ax.set_aspect('equal'); ax.axis('off'); a, b = int((g.n_words <= 20).sum()), int((g.n_words >= 60).sum())
    check(min(a, b) >= 20, f'{p}: >=20 short and long tablets', short=a, long=b); ax.set_title(f'{p}\nshort {a:,} (dashed), long {b:,}', fontsize=9)
ax = fig.add_subplot(gs[1, :2]); edges = [5, 10, 20, 35, 60, 100, 1e5]; xl = ['5-9', '10-19', '20-34', '35-59', '60-99', '100+']
for p, c in PER.items():
    g = d[d.period == p]; b = pd.cut(g.n_words, edges, right=False, labels=False); xs, ys, lo, hi = [], [], [], []
    for i in range(6):
        v = g.hw[b == i].values
        if len(v) < 15: continue
        bs = np.median(rng.choice(v, (500, len(v))), 1); xs.append(i); ys.append(np.median(v)); lo.append(np.quantile(bs, .025)); hi.append(np.quantile(bs, .975))
    ax.fill_between(xs, lo, hi, color=c, alpha=.15, lw=0); ax.plot(xs, ys, 'o-', c=c, lw=2, label=p)
ax.set_xticks(range(6)); ax.set_xticklabels(xl); ax.set_xlabel('words on the tablet'); ax.set_ylabel('height / width (median, 95% interval)'); ax.legend(frameon=False, fontsize=8.5); ax.set_title('Does the tablet get taller as the text gets longer?', loc='left', fontsize=10)
ax2 = fig.add_subplot(gs[1, 2:]); R = pd.read_csv(f'{RES}/16c_events.csv'); R = R[R.strata == '+ museum']; y = 0; yt, yl = [], []
for ev, lab in [('Urukagina', 'Urukagina'), ('Šulgi 39', 'Puzriš-Dagan')]:
    for rep in ['VAE', 'DINOv2']:
        r = R[(R.event == ev) & (R.rep == rep)].set_index('control').excess
        ax2.barh(y - .19, r['none'], .34, color=GREY, label='as in the B1' if y == 0 else None); ax2.barh(y + .19, r['text length'], .34, color=PAL[0], label='same text length' if y == 0 else None)
        ax2.text(r['none'] + .01, y - .19, f"{r['none']:.2f}", va='center', fontsize=8); ax2.text(r['text length'] + .01, y + .19, f"{r['text length']:.2f}", va='center', fontsize=8); yt.append(y); yl.append(f'{lab}\n({rep})'); y += 1
ax2.set_yticks(yt); ax2.set_yticklabels(yl, fontsize=8.5); ax2.invert_yaxis(); ax2.set_xlim(0, .75); ax2.set_xlabel('change in tablet form beyond chance (SD units)'); ax2.legend(frameon=False, fontsize=8.5, loc='lower right'); ax2.set_title('Change in form at two turning points', loc='left', fontsize=10)
for a in (ax, ax2): a.spines[['top', 'right']].set_visible(False)
fig.savefig(f'{FIG}/17_b1_length_and_events.png', dpi=200, bbox_inches='tight')
t = pd.read_parquet(f'{WORK}/tokens.parquet', columns=['id', 'lemma', 'gw']); print(t[t.id.isin(pd.read_parquet(f'{WORK}/corpus.parquet').query("period=='Ur III'").id) & t.gw.eq('seal')].lemma.value_counts().head(4).to_dict())
