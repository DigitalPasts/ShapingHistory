"""Fig. 1 (teaser) of the guide-based rebuild: concrete tablets before and after two turning points.
(A) one tablet: CDLI photograph and its silhouette (Zenodo mask).
(B) Puzriš-Dagan founded (Šulgi 39, 2054 BCE): the three clean archival tablets nearest the median VAE code of the 20 years
    before (2074-2055) and of the 20 years from the event (2054-2035), within site x genre strata present on both sides
    with >= 3 tablets each. (C) Hammurabi takes Larsa (1763 BCE), the same way (1783-1764 vs 1763-1744).
Only tablets dated to the year are used here (reign-only dates are left out of this illustration). "Clean" = six separate
views, obverse solidity >= 0.97, mask holes < 0.1% (mask_quality.csv, script 05). The excess values printed on the panels
are read from data/derived/turning/tp_protocol_events*.csv (script 100), not recomputed.
Inputs: SH_WORK/zenodo (masks and VAE encodings from Zenodo 10.5281/zenodo.12787746), mask_quality.csv,
data/derived/dating/tablet_dates_consolidated_public.csv.gz. Output: SH_FIGS/Fig1_teaser.pdf/png, Fig1_teaser_tablets.csv"""
import os, io, numpy as np, pandas as pd, urllib.request
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from PIL import Image

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
WORK = os.environ.get('SH_WORK', os.path.join(REPO, 'work')); Z = f'{WORK}/zenodo'
FIG = os.environ.get('SH_FIGS', os.path.join(REPO, 'paper', 'figures_guides')); os.makedirs(FIG, exist_ok=True)
MQ = os.environ.get('SH_MASKQ', '/mnt/project-files/ShapingHistory/repro/mask_quality.csv')
FONT = 'Arial' if any('Arial' in f.name for f in matplotlib.font_manager.fontManager.ttflist) else 'Liberation Sans'
plt.rcParams.update({'font.family': FONT, 'font.size': 8, 'text.color': 'black', 'pdf.fonttype': 42,
                     'savefig.bbox': 'tight', 'savefig.pad_inches': 0.02})
X = [f'X{i}' for i in range(1, 13)]
V = pd.concat([pd.read_csv(f'{Z}/vae_encoding_df_April16_w_class_{s}.csv') for s in ['train', 'val', 'test']])
D = pd.read_csv(f'{REPO}/data/derived/dating/tablet_dates_consolidated_public.csv.gz')
D = D[D.year_known.astype(bool) & D.genre.isin(['Administrative', 'Legal', 'Letter', 'Business / Contracts'])]
D = D[~D.site.isin(['unknown', 'uncertain'])]
Q = pd.read_csv(MQ); Q['clean'] = (Q.n_big_parts == 6) & (Q.main_solidity >= 0.97) & (Q.hole_frac < 0.001)
d = D.merge(V[['CDLI_id'] + X], left_on='id', right_on='CDLI_id').merge(Q[['CDLI_id', 'clean']], on='CDLI_id', how='left')
E = pd.read_csv(f'{REPO}/data/derived/turning/tp_protocol_events.csv'); E2 = pd.read_csv(f'{REPO}/data/derived/turning/tp_protocol_events_dinov2.csv')
def exc(t, ev): r = t[(t.event == ev) & (t.control == 'site x type, damage')].iloc[0]; return r.vae_shift_excess, r.q_vae_shift

def window(year):
    g = d[(d.bce > year - 21) & (d.bce < year + 20)].copy(); g['side'] = np.where(g.bce > year, 'before', 'after')
    k = g.groupby(['site', 'genre', 'side']).size().unstack(fill_value=0)
    keep = k[(k.get('before', 0) >= 3) & (k.get('after', 0) >= 3)].index
    g = g.set_index(['site', 'genre']).loc[lambda x: x.index.isin(keep)].reset_index()
    z = (g[X] - g[X].median()) / (1.4826 * (g[X] - g[X].median()).abs().median())
    g['dist'] = 0.0
    for s in ['before', 'after']:
        m = z[g.side == s].median(); g.loc[g.side == s, 'dist'] = np.sqrt(((z[g.side == s] - m) ** 2).sum(1))
    return g

def mask(i):
    im = np.array(Image.open(f'{Z}/imgs/images_b_w_tablets/{int(i):06d}.png').convert('L')) > 127
    if im.mean() > 0.5: im = ~im
    ys, xs = np.where(im); return im[ys.min():ys.max() + 1, xs.min():xs.max() + 1]

rows = []
fig = plt.figure(figsize=(7.0, 3.4))
gs = fig.add_gridspec(2, 9, width_ratios=[1.3, 0.15, 1, 1, 1, 0.15, 1, 1, 1], hspace=0.35, wspace=0.08)
def panel(col0, year, ev, letter, title):
    g = window(year); n = g.side.value_counts()
    v, q = exc(E, ev); v2, q2 = exc(E2, ev)
    for r, s in enumerate(['before', 'after']):
        c = g[(g.side == s) & g.clean.fillna(False)].nsmallest(3, 'dist')
        for j, t in enumerate(c.itertuples()):
            ax = fig.add_subplot(gs[r, col0 + j]); ax.imshow(~mask(t.id), cmap='gray'); ax.set_axis_off()
            ax.text(0.5, -0.04, f'P{int(t.id):06d}', transform=ax.transAxes, ha='center', va='top', fontsize=6.5)
            rows.append(dict(panel=letter, event=ev, side=s, id=f'P{int(t.id):06d}', site=t.site, genre=t.genre, bce=int(t.bce), dist=round(t.dist, 2)))
            if j == 0:
                lab = f'{s} (n = {n.get(s, 0):,})'
                ax.text(-0.08, 0.5, lab, transform=ax.transAxes, rotation=90, ha='right', va='center', fontsize=7.5)
                if r == 0:
                    ax.set_title(f'{letter}   {title}', loc='left', fontsize=8, x=0)
    fig.text(0, 0, '', fontsize=1)
    return f'change beyond chance {v:.2f} SD (q = {q:.3f}) VAE; {v2:.2f} SD (q = {q2:.3f}) DINOv2'

tb = panel(2, 2054, 'Sulgi 39', 'B', 'Puzriš-Dagan founded, 2054 BCE')
tc = panel(6, 1763, 'Hammurabi 1763', 'C', 'Hammurabi takes Larsa, 1763 BCE')
# (A) photograph and silhouette of one Puzriš-Dagan receipt
ex = [r for r in rows if r['panel'] == 'B' and r['side'] == 'after'][0]['id']
axp = fig.add_subplot(gs[0, 0]); axm = fig.add_subplot(gs[1, 0])
try:
    req = urllib.request.Request(f'https://cdli.earth/dl/photo/{ex}.jpg', headers={'User-Agent': 'research-figure-script'})
    axp.imshow(Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=60).read())).convert('RGB'))
except Exception as e:
    axp.text(0.5, 0.5, 'photo not available', ha='center', va='center')
axm.imshow(~mask(int(ex[1:])), cmap='gray')
axp.set_axis_off(); axm.set_axis_off(); axp.set_title('A   Photograph', loc='left', fontsize=8, x=0)
axm.set_title('Silhouette', loc='left', fontsize=8, x=0)
axm.text(0.5, -0.04, ex, transform=axm.transAxes, ha='center', va='top', fontsize=6.5)

for col, t in [(2, tb), (6, tc)]:
    bb = fig.add_subplot(gs[1, col]).get_position(); fig.axes[-1].remove()
    fig.text(bb.x0, 0.02, t.replace('; ', '\n'), fontsize=7, va='top')
fig.savefig(f'{FIG}/Fig1_teaser.pdf'); fig.savefig(f'{FIG}/Fig1_teaser.png', dpi=300)
pd.DataFrame(rows).to_csv(f'{FIG}/Fig1_teaser_tablets.csv', index=False)
print('B:', tb); print('C:', tc)
