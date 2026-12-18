"""Figures and Table 1 for the guide-based version of the article (Dec 2026), redrawn from the derived tables of
scripts 86, 99b, 100, 101 and 105 (data/derived/...). Nothing is recomputed: every number shown is read from those CSVs.
Style follows the Zhuang Liu lab figure guide: Arial-metric sans serif (Liberation Sans here; Arial on a Mac), pure black
text and axes, round tick values, landscape plots, vector PDF with tight crop, palette #483e8c / #1b76d2 / #dc8969.
Outputs (SH_FIGS, default <repo>/paper/figures_guides):
  Fig2_events.pdf/png      ten turning points, VAE and DINOv2, chance band, museum control
  Fig3_scan.pdf/png        blind change-point scan
  Fig4_archives.pdf/png    what shape groups follow inside 20 archives (NMI heatmap)
  Fig5_polity.pdf/png      polity indices against uniformity (14 periods)
  Table1_events.csv        the ten events with n, both representations, museum control and power
"""
import os, numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
D = os.path.join(REPO, 'data', 'derived')
FIG = os.environ.get('SH_FIGS', os.path.join(REPO, 'paper', 'figures_guides')); os.makedirs(FIG, exist_ok=True)
FONT = 'Arial' if any('Arial' in f.name for f in matplotlib.font_manager.fontManager.ttflist) else 'Liberation Sans'
plt.rcParams.update({'font.family': FONT, 'font.size': 8, 'axes.titlesize': 8, 'axes.labelsize': 8,
                     'xtick.labelsize': 7.5, 'ytick.labelsize': 7.5, 'legend.fontsize': 7.5,
                     'axes.edgecolor': 'black', 'axes.labelcolor': 'black', 'xtick.color': 'black', 'ytick.color': 'black',
                     'text.color': 'black', 'axes.linewidth': 0.6, 'axes.spines.top': False, 'axes.spines.right': False,
                     'pdf.fonttype': 42, 'savefig.bbox': 'tight', 'savefig.pad_inches': 0.02})
GRID = dict(color='#bbbbbb', lw=0.4, ls=(0, (3, 3)))
TYPE_COL = {'reform': '#483e8c', 'foundation': '#1b76d2', 'collapse': '#8fbce6', 'conquest': '#dc8969', 'succession': '#9c5b3e'}
LABEL = {'Urukagina': 'Urukagina, Lagaš (c. 2351)', 'Sulgi 21': 'Šulgi year 21 (2072)', 'Sulgi 39': 'Puzriš-Dagan founded (2054)',
         'Ibbi-Suen 3': 'Ibbi-Suen year 3 (2024)', 'Hammurabi 1763': 'Hammurabi takes Larsa (1763)',
         'Samsu-iluna 1739': 'Samsu-iluna loses south (1739)', 'Sargon II > Sennacherib': 'Sargon II to Sennacherib (705)',
         'Esarhaddon 681': 'Esarhaddon (681)', 'Cyrus 539': 'Cyrus takes Babylon (539)', 'Darius I 521': 'Darius I (521)'}

def save(fig, name):
    fig.savefig(f'{FIG}/{name}.pdf'); fig.savefig(f'{FIG}/{name}.png', dpi=300); plt.close(fig)

# ---------- Fig 2: ten events ----------
T = os.path.join(D, 'turning')
fig, axs = plt.subplots(1, 2, figsize=(7.0, 3.3), sharey=True, gridspec_kw=dict(wspace=0.12))
rows = {}
for ax, suf, title in zip(axs, ['', '_dinov2'], ['VAE shape features', 'DINOv2 features (no period labels)']):
    P = pd.read_csv(f'{T}/tp_power{suf}.csv'); E = pd.read_csv(f'{T}/tp_protocol_events{suf}.csv')
    E1 = E[E.control.eq('site x type, damage')].set_index('event'); Em = E[E.control.str.contains('museum')].set_index('event')
    for i, r in enumerate(P.itertuples()):
        y = len(P) - 1 - i; t = E1.loc[r.event, 'type']; c = TYPE_COL[t]
        ax.barh(y, r.null_95, height=0.55, color='#e6e6e6', edgecolor='none', zorder=1)
        q = E1.loc[r.event, 'q_vae_shift']; sig = q < 0.05
        qm = Em.loc[r.event, 'q_vae_shift'] if r.event in Em.index else np.nan
        ax.scatter(r.observed, y, s=36, color=c if sig else 'white', edgecolor=c, linewidth=1.3, zorder=3,
                   marker='o')
        if not np.isnan(qm) and qm < 0.05:
            ax.text(min(r.observed, 1.9) + 0.07, y, 'm', va='center', fontsize=6.5)
        key = 'vae' if suf == '' else 'dino'
        d = rows.setdefault(r.event, dict(event=LABEL[r.event], type=t, year=int(E1.loc[r.event, 'year']),
                                         n_before=int(r.n_before), n_after=int(r.n_after)))
        d[f'{key}_excess'] = round(E1.loc[r.event, 'vae_shift_excess'], 2); d[f'{key}_q'] = round(q, 3)
        d[f'{key}_museum_q'] = None if np.isnan(qm) else round(qm, 3)
        d[f'{key}_power_at_Puzris-Dagan'] = r.power_at_Sulgi39_excess
    ax.set_xlim(0, 2.0); ax.set_xticks([0, 0.5, 1.0, 1.5]); ax.set_title(title, loc='left')
    ax.set_xlabel('change in tablet form (robust SD units)')
    ax.set_yticks(range(len(P))); ax.set_yticklabels([LABEL[e] for e in P.event[::-1]])
    ax.grid(axis='x', **GRID); ax.set_axisbelow(True); ax.tick_params(axis='y', length=0)
h = [Line2D([], [], marker='o', ls='', color=c, label=t) for t, c in TYPE_COL.items()]
h += [Patch(color='#e6e6e6', label='chance (95%)'), Line2D([], [], marker='o', ls='', mfc='white', mec='black', label='q ≥ 0.05')]
fig.legend(handles=h, loc='lower center', ncol=7, frameon=False, bbox_to_anchor=(0.55, -0.1), handletextpad=0.3, columnspacing=1.0)
save(fig, 'Fig2_events')
tab = pd.DataFrame(rows.values()).sort_values('year', ascending=False)
tab.to_csv(f'{FIG}/Table1_events.csv', index=False)

# ---------- Fig 3: blind scan ----------
import glob  # 10,000-permutation runs (18 Dec 2026) when present, one file per stretch; else the 300-permutation run
def _cat(pat, fb):
    fs = sorted(glob.glob(f'{T}/{pat}')); return pd.concat([pd.read_csv(f) for f in fs]) if fs else pd.read_csv(f'{T}/{fb}')
Y = _cat('cp_scan_years_10kg_*.csv', 'cp_scan_years.csv'); Pp = _cat('cp_scan_points_10kg_*.csv', 'cp_scan_points.csv')
Pp['group'] = Pp['group'].fillna('all sites and types') if 'group' in Pp else 'all sites and types'
ORDER = ['Ur III', 'Old Babylonian', 'Neo-Assyrian', 'Neo-Babylonian and Achaemenid']
Y['_o'] = Y.stretch.map({k: i for i, k in enumerate(ORDER)}); Y = Y.sort_values(['_o', 'year'])
EVENTS = {2072: 'Š21', 2054: 'Š39', 2044: 'AS', 2035: 'ŠS', 2024: 'IS3', 1822: 'RS', 1792: 'Ha', 1763: 'Larsa', 1749: 'Si',
          1739: 'S lost', 745: 'TP III', 722: 'Sar II', 705: 'Senn', 681: 'Esarh', 669: 'Asb', 652: 'revolt', 626: 'Nabop',
          605: 'Nbk', 556: 'Nbn', 539: 'Cyrus', 530: 'Camb', 521: 'Dar I', 484: 'Xerxes'}
st = list(Y.stretch.unique())
# period boundaries of the four PeriodO authorities (script 110) for the corpus periods of each stretch
XW = pd.read_csv(f'{REPO}/data/derived/periodo/period_periodo_crosswalk.csv')
XW = XW[XW.match.isin(['exactMatch', 'closeMatch', 'narrowMatch'])]
SPER = {'Ur III': ['Ur III'], 'Old Babylonian': ['Old Babylonian', 'Early Old Babylonian'], 'Neo-Assyrian': ['Neo-Assyrian'],
        'Neo-Babylonian and Achaemenid': ['Neo-Babylonian', 'Achaemenid']}
ABBR = {'CDLI': 'CDLI', 'British Museum': 'BM', 'EAMENA': 'EAMENA', 'Pleiades': 'Pleiades'}
def bounds(s, lo, hi):
    x = XW[XW.corpus_period.isin(SPER[s])]; b = {}
    for _, r in x.iterrows():
        for v in (r.periodo_start, r.periodo_stop):
            if pd.notna(v) and lo <= -int(v) <= hi: b.setdefault(-int(v), set()).add(ABBR[r.authority])
    return b
fig, axs = plt.subplots(2, 2, figsize=(7.0, 3.6), gridspec_kw=dict(hspace=0.65, wspace=0.18))
ymax = np.ceil(Y.excess.max() * 2) / 2
for ax, s in zip(axs.flat, st):
    g = Y[Y.stretch == s].sort_values('year')
    ax.plot(g.year, g.excess, color='#483e8c', lw=1.0)
    ax.fill_between(g.year, 0, g.excess.clip(lower=0), color='#483e8c', alpha=0.15, lw=0)
    cp = Pp[(Pp.stretch == s) & (Pp.group == 'all sites and types')]
    ax.scatter(cp.year, cp.excess, s=22, color='#dc8969', edgecolor='black', linewidth=0.5, zorder=3)
    for yr, lab in EVENTS.items():
        if g.year.min() - 1 <= yr <= g.year.max() + 1:
            ax.axvline(yr, color='#1b76d2', lw=0.6, ls=(0, (2, 2)))
            ax.text(yr, ymax * 1.02, lab, fontsize=6.5, color='#1b76d2', ha='center', va='bottom')
    ax.set_xlim(g.year.max() + 2, g.year.min() - 2); ax.set_ylim(min(-0.5, np.floor(g.excess.min() * 2) / 2), ymax)
    ax.axhline(0, color='black', lw=0.5)
    y0 = ax.get_ylim()[0] - 0.35; ax.set_ylim(y0, ax.get_ylim()[1]); ax.set_yticks([t for t in ax.get_yticks() if t >= y0 + 0.35 and t <= ymax]); bb = bounds(s, g.year.min() - 2, g.year.max() + 2)
    ax.axhspan(y0, y0 + 0.12, color='#9c5b3e', alpha=0.12, lw=0)
    for yr, au in sorted(bb.items()):
        ax.plot([yr, yr], [y0, y0 + 0.12], color='#9c5b3e', lw=1.2, solid_capstyle='butt')
    if bb:
        au = sorted(set().union(*bb.values()), key=['CDLI', 'BM', 'EAMENA', 'Pleiades'].index)
        lab = f'period boundaries, {max(bb)}' + (f' to {min(bb)}' if len(bb) > 1 else '') + f' BCE ({", ".join(au)})'
    else:
        lab = 'one period in all four authorities'
    ax.text(g.year.max() + 1, y0 + 0.23, lab, fontsize=5.5, color='#9c5b3e', ha='left', va='center', bbox=dict(fc='white', ec='none', pad=0.6))
    ax.set_title(f'{s}: {len(cp)} change point{"s" if len(cp) != 1 else ""}', loc='left', pad=12)
    ax.grid(axis='y', **GRID); ax.set_axisbelow(True)
for ax in axs[:, 0]: ax.set_ylabel('excess change (SD)')
for ax in axs[1]: ax.set_xlabel('year BCE')
save(fig, 'Fig3_scan')

# ---------- Fig 4: archives ----------
A = pd.read_csv(os.path.join(T, 'archive_within.csv'))  # 10 Nov version (script 99b), 20 archives
NICE = {'Larsa/?/Hammu-rabi/Šamaš-hazir': 'Šamaš-ḫazir, Larsa', 'Babylone/Merkes/A2': 'Merkes A2, Babylon',
        'Ea-ilūtu-bāni, Ilī-bāni, Nanāhu': 'Ea-ilūtu-bāni, Borsippa', 'Eanna temple': 'Eanna, Uruk',
        '006 - Northwest Palace, Room ZT 4': 'Northwest Palace ZT 4, Kalḫu', '012 - Governor’s Palace': 'Governor’s Palace, Kalḫu',
        'Shulgi-simti': 'Šulgi-simti', 'Aššur-kašid archive': 'Aššur-kašid, Assur', 'Murašû': 'Murašû, Nippur'}
PER = {'Ur III': 'Ur III', 'Old Babylonian': 'OB', 'Middle Assyrian': 'MA', 'Neo-Assyrian': 'NA', 'Neo-Babylonian': 'NB', 'Achaemenid': 'Ach'}
def nice(a):
    if a in NICE: return NICE[a]
    if a.startswith('Ur III ') and 'provincial' in a: return a.replace('Ur III ', '').replace(' provincial archive', ' province')
    if a.startswith('M ') and a.endswith('Archive'): return 'Assur ' + a.replace(' Archive', '').replace('M 0', 'M ')
    return a
A['label'] = A.archive.map(nice) + ' (' + A.period.map(PER) + ')'
cols = ['text type', 'genre', 'museum', 'site', 'reign', 'decade', 'damage']
M = A.pivot_table(index='label', columns='variable', values='nmi').reindex(columns=cols)
Q = A.pivot_table(index='label', columns='variable', values='q').reindex(columns=cols)
order = M['text type'].fillna(0).sort_values(ascending=True).index; M = M.loc[order]; Q = Q.loc[order]
fig, ax = plt.subplots(figsize=(7.0, 5.2))
vmax = 0.4
im = ax.imshow(M.values, cmap='Purples', vmin=0, vmax=vmax, aspect='auto')
for i in range(M.shape[0]):
    for j in range(M.shape[1]):
        v = M.values[i, j]
        if np.isnan(v): continue
        star = '*' if Q.values[i, j] < 0.05 else ''
        ax.text(j, i, f'{v:.2f}{star}', ha='center', va='center', fontsize=6.5, color='white' if v > 0.22 else 'black')
ax.set_xticks(range(len(cols))); ax.set_xticklabels(cols); ax.xaxis.tick_top(); ax.tick_params(length=0)
ax.set_yticks(range(len(order))); ax.set_yticklabels(order)
for s in ax.spines.values(): s.set_visible(False)
cb = fig.colorbar(im, ax=ax, fraction=0.03, pad=0.02, ticks=[0, 0.1, 0.2, 0.3, 0.4]); cb.set_label('normalised mutual information'); cb.outline.set_linewidth(0.5)
save(fig, 'Fig4_archives')

# ---------- Fig 5: polity ----------
C = os.path.join(D, 'centralization')
TP = pd.read_csv(f'{C}/stats_period_table.csv', index_col=0); S = pd.read_csv(f'{C}/stats_spearman.csv')
AB = {'ED IIIa': 'ED IIIa', 'ED IIIb': 'ED IIIb', 'Ebla': 'Ebla', 'Old Akkadian': 'OAkk', 'Ur III': 'Ur III', 'Early Old Babylonian': 'EOB',
      'Old Babylonian': 'OB', 'Old Assyrian': 'OA', 'Middle Babylonian': 'MB', 'Middle Assyrian': 'MA', 'Neo-Assyrian': 'NA',
      'Neo-Babylonian': 'NB', 'Achaemenid': 'Ach', 'Hellenistic': 'Hell'}
IDX = [('A_polity_reach', 'A, polity reach'), ('B_institutional_economy', 'B, institutional economy'), ('C_control_of_writing', 'C, control of writing')]
OUT = [('MAD_in_museum', 'proportion\nvariation'), ('VAEd_in_museum', 'outline\nvariation')]
fig, axs = plt.subplots(2, 3, figsize=(7.0, 3.9), sharey='row', sharex='col', gridspec_kw=dict(hspace=0.35, wspace=0.08))
for i, (o, ol) in enumerate(OUT):
    for j, (k, kl) in enumerate(IDX):
        ax = axs[i, j]; ax.scatter(TP[k], TP[o], s=20, color='#1b76d2', edgecolor='black', linewidth=0.4, zorder=3)
        for p, r in TP.iterrows(): ax.annotate(AB.get(p, p), (r[k], r[o]), xytext=(3, 2), textcoords='offset points', fontsize=6.5)
        s = S[(S.outcome == o) & (S['index'] == k)].iloc[0]
        ax.set_title(f'ρ = {s.rho:.2f}, p = {s.p_perm:.2f}', loc='left', fontsize=7.5)
        ax.set_xlim(0, 3.3); ax.set_xticks([0, 1, 2, 3])
        if i == 1: ax.set_xlabel(kl + ' (0 to 3)')
        if j == 0: ax.set_ylabel(ol)
        ax.grid(**GRID); ax.set_axisbelow(True)
save(fig, 'Fig5_polity')
print('font', FONT, '; written to', FIG)
