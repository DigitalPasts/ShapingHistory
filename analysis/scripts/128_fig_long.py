"""Map and tablet-proportion figures redrawn in the style of the guide-based figures (script 120; Zhuang Liu lab figure
guide): Arial-metric sans serif, pure black text, round ticks, palette #483e8c / #1b76d2 / #dc8969, vector PDF.
Data are unchanged from scripts 104 (map) and 36 (proportions):
  map  : master_tablets.parquet, resnet_masked_test_predictions.csv, Natural Earth 1:50m land and rivers (WORK/geo)
  strip: fig5_period_formats.csv (script 36; cleaned catalogue dimensions of archival tablets)
Outputs (SH_FIGS, default <repo>/paper/figures_guides): FigMap_millennia.pdf/png, FigProportions.pdf/png"""
import os, json, numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyBboxPatch
from _paths import WORK, SHARED
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
FIG = os.environ.get('SH_FIGS', os.path.join(REPO, 'paper', 'figures_guides')); os.makedirs(FIG, exist_ok=True)
FONT = 'Arial' if any('Arial' in f.name for f in matplotlib.font_manager.fontManager.ttflist) else 'Liberation Sans'
plt.rcParams.update({'font.family': FONT, 'font.size': 8, 'axes.titlesize': 8, 'axes.labelsize': 8,
                     'xtick.labelsize': 7.5, 'ytick.labelsize': 7.5, 'legend.fontsize': 7.5,
                     'axes.edgecolor': 'black', 'axes.labelcolor': 'black', 'xtick.color': 'black', 'ytick.color': 'black',
                     'text.color': 'black', 'axes.linewidth': 0.6, 'axes.spines.top': False, 'axes.spines.right': False,
                     'pdf.fonttype': 42, 'savefig.bbox': 'tight', 'savefig.pad_inches': 0.02})
def save(fig, name): fig.savefig(f'{FIG}/{name}.pdf'); fig.savefig(f'{FIG}/{name}.png', dpi=300); plt.close(fig)
def find(name):
    for p in [f'{SHARED}/{name}', f'{WORK}/{name}', f'/mnt/project-files/ShapingHistory/repro/{name}']:
        if os.path.exists(p): return p
    raise FileNotFoundError(name)

# ---------- proportions: median tablet of each period to scale ----------
D = pd.read_csv(find('fig5_period_formats.csv'), keep_default_na=False, na_values={'hw': ['']})  # 'NA' is Neo-Assyrian, not missing
D = D[D.period != 'Hittite'].assign(trad=lambda x: x.trad.replace({'Syrian and Anatolian': 'Syrian'}))  # Ḫattuša left out, as in the 10 Nov figure (too few archival tablets measured)
for c in ['mid', 'h', 'w', 'hw']: D[c] = pd.to_numeric(D[c])
COL = {'Babylonian': '#483e8c', 'Assyrian': '#1b76d2', 'Elamite': '#dc8969', 'Syrian': '#9c5b3e'}
TR = list(COL); K = 2.2; ROW = {t: -i * 175 for i, t in enumerate(TR)}
fig, ax = plt.subplots(figsize=(7.0, 4.4))
for t in TR:
    ax.axhline(ROW[t], color='#bbbbbb', lw=0.5, zorder=0); ax.text(-3480, ROW[t] + 20, t, ha='right', va='bottom', fontsize=8, clip_on=False)
for _, r in D.iterrows():
    x0 = r.mid - r.w * K / 2; y0 = ROW[r.trad]
    ax.add_patch(FancyBboxPatch((x0, y0), r.w * K, r.h, boxstyle='round,pad=0,rounding_size=4', mutation_aspect=1 / K,
                                fc=COL[r.trad], ec='white', lw=1.0))
    dy = -6 - (58 if r.ab in ('ED IIIb', 'EOB', 'Uruk III') else 0)
    ax.text(r.mid, y0 + dy, f'{r.ab}\n{r.hw:.2f}', ha='center', va='top', fontsize=6.5)
ax.set_xlim(-3450, 0); ax.set_ylim(ROW[TR[-1]] - 70, 100); ax.set_yticks([]); ax.set_aspect(K)
ax.set_xticks(range(-3000, 1, 500)); ax.set_xticklabels([f'{-x}' if x else '0' for x in range(-3000, 1, 500)]); ax.set_xlabel('year BCE')
ax.spines['left'].set_visible(False)
ax.plot([-400, -400 + 50 * K], [ROW[TR[-1]] - 30] * 2, color='black', lw=1); ax.text(-400 + 25 * K, ROW[TR[-1]] - 27, '50 mm', ha='center', va='bottom', fontsize=6.5)
save(fig, 'FigProportions')

# ---------- map: three millennia ----------
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '104_fig_map.py')).read()
src = src[src.index('C = ['):src.index("land = json.load")]
src = src.replace("S.to_csv(f'{G}/site_coordinates.csv', index=False)", '').replace("L.to_csv(f'{G}/map_links.csv', index=False); print(L.to_string())", '')
src = src.replace("f'{SHARED}/resnet_masked_test_predictions.csv') if os.path.exists(f'{SHARED}/resnet_masked_test_predictions.csv') else \\\n    pd.read_csv('/mnt/project-files/ShapingHistory/repro/resnet_masked_test_predictions.csv')", "find('resnet_masked_test_predictions.csv'))")
ns = dict(globals()); exec(src, ns); S, L, cnt, HEART = ns['S'], ns['L'], ns['cnt'], ns['HEART']
G = f'{WORK}/geo'; land = json.load(open(f'{G}/ne_50m_land.geojson')); riv = json.load(open(f'{G}/ne_50m_rivers.geojson'))
def base(ax):
    for f in land['features']:
        g = f['geometry']; parts = [g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']
        for poly in parts:
            r = np.array(poly[0]); ax.fill(r[:, 0], r[:, 1], color='#f2f2f2', lw=0, zorder=0); ax.plot(r[:, 0], r[:, 1], color='#bbbbbb', lw=0.4, zorder=1)
    for f in riv['features']:
        nm = f['properties'].get('name') or ''
        if not any(k in nm for k in ('Tigris', 'Euphrates', 'Nile', 'Karun', 'Diyala', 'Khabur', 'Zab', 'Shatt al Arab', 'Kızılırmak', 'Halys')): continue
        g = f['geometry']; parts = [g['coordinates']] if g['type'] == 'LineString' else g['coordinates']
        for r in parts: r = np.array(r); ax.plot(r[:, 0], r[:, 1], color='#8fbce6', lw=0.7, zorder=1)
    ax.set_xlim(33.5, 54); ax.set_ylim(28.3, 41.5); ax.set_aspect(1 / np.cos(np.radians(34))); ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values(): s.set_visible(True); s.set_color('#bbbbbb'); s.set_linewidth(0.5)
cm = LinearSegmentedColormap.from_list('acc', ['#ece9f4', '#8f86c2', '#483e8c', '#1e1a3c'])
SZ = lambda n: np.sqrt(n) * 1.4
LAB = {'Nineveh': (5, 3), 'Assur': (5, -8), 'Nippur': (7, -2), 'Umma': (7, -4), 'Girsu': (6, -10), 'Ur': (5, -9), 'Uruk': (-20, -10),
       'Larsa': (6, 2), 'Puzriš-Dagan': (-14, 9), 'Kalhu': (6, -3), 'Alalakh': (-14, 5), 'Tuttul': (-4, 7), 'Susa': (4, 4),
       'Anšan': (-22, 5), 'Pārśa': (-18, 6), 'Hattusa': (4, 1)}
fig, axs = plt.subplots(1, 3, figsize=(7.0, 2.3), gridspec_kw=dict(wspace=0.04))
for ax, mil, title in zip(axs, [3, 2, 1], ['Third millennium', 'Second millennium', 'First millennium']):
    base(ax); c = cnt[cnt.mil == mil].sort_values('n', ascending=False)
    for _, l in L[L.mil == mil].iterrows():
        p1 = S.set_index('site').loc[l.site]; p2 = S.set_index('site').loc[l.nearest]
        ax.plot([p1.lon, p2.lon], [p1.lat, p2.lat], color='black', lw=0.6, ls=(0, (2, 2)), zorder=2)
    sc = ax.scatter(c.lon, c.lat, s=SZ(c.n), c=c.acc.fillna(-1), cmap=cm, vmin=0, vmax=1, edgecolor='black', linewidth=0.3, zorder=3)
    na = c[c.acc.isna()]; ax.scatter(na.lon, na.lat, s=SZ(na.n), color='white', edgecolor='black', linewidth=0.3, zorder=3)
    top = set(c.head(4).site)
    for _, r in c.iterrows():
        if r.site in HEART and r.site not in top: continue
        ax.annotate('Akhetaten (Egypt)' if r.site == 'Akhetaten' else r.site, (r.lon, r.lat), xytext=LAB.get(r.site, (4, 2)), textcoords='offset points', fontsize=5.8, zorder=4, annotation_clip=False)
    ax.set_title(f'{title} BCE\n{int(c.n.sum()):,} tablets, {len(c)} sites', fontsize=7.5)
cax = fig.add_axes([0.91, 0.25, 0.01, 0.5]); cb = fig.colorbar(sc, cax=cax, ticks=[0, 0.5, 1]); cb.outline.set_linewidth(0.4)
cb.set_label('period recognised\n(share of test tablets)', fontsize=7)
hs = [axs[0].scatter([], [], s=SZ(n_), color='white', edgecolor='black', linewidth=0.4) for n_ in [100, 1000, 10000]]
fig.legend(hs, ['100 tablets', '1,000', '10,000'], loc='lower left', bbox_to_anchor=(0.12, 0.02), ncol=3, frameon=False, columnspacing=1.5)
save(fig, 'FigMap_millennia')
print('written', FIG)
