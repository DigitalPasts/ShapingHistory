"""SI figure: how four PeriodO authorities cut the time of the corpus periods.
One row per corpus period (CDLI label), ordered by date; in each row, the period definitions matched to it by
CDLI, the British Museum, EAMENA and Pleiades (script 110 crosswalk), drawn as thin bars and shaded by SKOS match type.
Right margin: photographed tablets of that period. Reads data/derived/periodo/period_periodo_crosswalk.csv and
si_table_periodo.csv. Writes paper/figures_guides/FigS_periodo.pdf/png in the style of script 120."""
import os, numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Patch
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); PD = f'{REPO}/data/derived/periodo'
FIG = os.environ.get('SH_FIGS', f'{REPO}/paper/figures_guides'); os.makedirs(FIG, exist_ok=True)
FONT = 'Arial' if any('Arial' in f.name for f in matplotlib.font_manager.fontManager.ttflist) else 'Liberation Sans'
plt.rcParams.update({'font.family': FONT, 'font.size': 7.5, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.linewidth': 0.6, 'pdf.fonttype': 42, 'savefig.bbox': 'tight', 'savefig.pad_inches': 0.02})
X = pd.read_csv(f'{PD}/period_periodo_crosswalk.csv')
N = pd.read_csv(f'{PD}/si_table_periodo.csv').set_index('Period (CDLI label)').Tablets
AUTH = ['CDLI', 'British Museum', 'EAMENA', 'Pleiades']
COL = {'exactMatch': '#483e8c', 'closeMatch': '#1b76d2', 'narrowMatch': '#8fbce6', 'broadMatch': '#dc8969', 'relatedMatch': '#c9c9c9'}
LAB = {'exactMatch': 'exact', 'closeMatch': 'close', 'narrowMatch': 'narrower (parts)', 'broadMatch': 'broader', 'relatedMatch': 'overlapping'}
cdli = X[X.authority == 'CDLI'].groupby('corpus_period').periodo_start.min()
per = [p for p in cdli.sort_values().index if p in N.index]
fig, ax = plt.subplots(figsize=(7.0, 0.27 * len(per) + 0.6))
h = 0.8 / len(AUTH)
for i, p in enumerate(per):
    for j, a in enumerate(AUTH):
        r = X[(X.corpus_period == p) & (X.authority == a) & X.periodo_start.notna()]
        for _, q in r.iterrows():
            ax.barh(i - 0.4 + h * (j + 0.5), q.periodo_stop - q.periodo_start, left=q.periodo_start, height=h * 0.85,
                    color=COL.get(q.match, '#c9c9c9'), lw=0, alpha=0.9 if q.match in COL else 0.5)
    ax.text(1, i, f'{N[p]:,}', va='center', ha='left', fontsize=6.5)
ax.set_yticks(range(len(per))); ax.set_yticklabels(per); ax.invert_yaxis()
ax.set_xlim(-4100, 0); ax.set_xticks(range(-4000, 1, 500)); ax.set_xticklabels([str(-t) for t in range(-4000, 1, 500)])
ax.set_xlabel('year BCE'); ax.grid(axis='x', color='#bbbbbb', lw=0.4, ls=(0, (3, 3))); ax.set_axisbelow(True)
ax.text(1, -1.1, 'tablets', ha='left', fontsize=6.5)
ax.text(-4080, -1.1, 'bars in each row, top to bottom: CDLI, British Museum, EAMENA, Pleiades', fontsize=6.5, ha='left')
ax.legend(handles=[Patch(color=COL[k], label=LAB[k]) for k in COL], loc='lower left', frameon=False, ncol=5, fontsize=6.5,
          bbox_to_anchor=(0, -0.1))
fig.savefig(f'{FIG}/FigS_periodo.pdf'); fig.savefig(f'{FIG}/FigS_periodo.png', dpi=300); print('written', FIG)
