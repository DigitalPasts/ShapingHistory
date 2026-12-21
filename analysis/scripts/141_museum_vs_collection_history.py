"""Is the museum signal in tablet shape photography, or the history of the collections (ShG, 21 Dec 2026)?

ShG's view: tablets reached museums in lots (purchases from dealers, excavation shares, whole archives), so a museum holds
coherent groups of tablets; a museum difference in shape is then collection history ("museum archaeology"), not a bias of
the photographs. The alternative: each museum was photographed in its own campaign (camera, scanner, resolution, lighting,
background), and the silhouettes carry that.

The two explanations predict different things, and this script tests five of them:
  T1 matching ladder. If museums differ because they hold different parts of the archives, the museum signal should fall
     as tablets are compared within finer archival context (site -> + record type -> + year -> + month). Imaging does not
     care about the archival context, so an imaging signal stays flat. Same tablets at every level.
  T2 photo-free measures. The catalogue's millimetre dimensions do not depend on the photograph. If museums differ in the
     catalogue h/w as much as in the photo h/w, the objects differ. The difference log(photo h/w) - log(catalogue h/w) is
     a direct measure of what the photography does to proportion; its museum signal is the imaging part.
  T3 resolution. Pixels per millimetre (photo height in px / catalogue height in mm) is a property of the imaging only.
     Does it differ by museum, does it move the VAE codes inside one museum and one archival cell, and how much of the
     museum signal goes when the VAE codes are adjusted for it?
  T4 lots inside one museum. The same museum, the same photographic campaign: do accession lots (British Museum
     registration groups: K, Sm, Rm, DT, dated lots; Penn: CBS purchases vs N/UM excavation numbers) differ in shape
     inside one period, site and genre?
  T5 split archives. Old Babylonian tablets of one Archibab archive and one document type held in several museums.

Statistic: museum (or lot) share of variance inside cells. Features are standardised (robust SD); inside each cell every
group with >= KMIN tablets is kept and cells need >= 2 groups. R2 = between-group SS / within-cell SS, summed over features.
Null: groups permuted inside cells (NPERM times). Excess R2 = R2 - mean null R2 (the part chance cannot give).
Outputs: WORK/museum/141_*.csv and a short text summary."""
from _paths import WORK
import os, re, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
R = WORK; O = f'{R}/museum'; os.makedirs(O, exist_ok=True)
H = os.path.dirname(os.path.abspath(__file__)); DD = f'{H}/../../data/derived/dating'
SHARED = os.environ.get('SH_SHARED', '/mnt/project-files/ShapingHistory/repro')
NPERM = int(os.environ.get('SH_NPERM', 300)); KMIN = int(os.environ.get('SH_KMIN', 3))
rng = np.random.default_rng(141)
X = [f'X{i}' for i in range(1, 13)]

d = pd.read_parquet(f'{R}/master_tablets.parquet')
a = pd.read_csv(f'{R}/artifacts.csv', usecols=['artifact_id', 'accession_no', 'thickness'], low_memory=False).rename(columns={'artifact_id': 'id'})
d = d.merge(a, on='id', how='left')
pix = pd.read_csv(f'{R}/zenodo/h_w_ratio_df_all.csv'); pix['id'] = pix.tablet_p_id_CDLI.str.lstrip('P').astype(int)
pix = pix.groupby('id')[['height', 'width']].mean().add_prefix('px_').reset_index()
d = d.merge(pix, on='id', how='left')
mq = pd.read_csv(f'{SHARED}/mask_quality.csv').rename(columns={'CDLI_id': 'id'})
d = d.merge(mq[['id', 'n_big_parts', 'hole_frac', 'fg_px']], on='id', how='left')
d = d[d.photo_hw.between(1 / 3, 3)].copy()
d['log_fg_px'] = np.log(d.fg_px); d['n_views'] = d.n_big_parts.clip(upper=6); d['log_hole'] = np.log1p(1000 * d.hole_frac)
IMG = ['log_fg_px', 'n_views', 'log_hole']   # imaging / documentation properties of the silhouette, available for all
d['log_cat_hw'] = np.log(d.cat_hw); d['log_photo_hw'] = np.log(d.photo_hw)
d['hw_gap'] = d.log_photo_hw - d.log_cat_hw                    # what the photograph does to proportion
d['log_px_mm'] = np.log(d.px_height / d.height)                 # imaging resolution
d.loc[~np.isfinite(d.log_px_mm), 'log_px_mm'] = np.nan
d['log_size_mm'] = np.log(d.height * d.width)

# ---- accession lots
def bm_lot(s):
    s = str(s).split('+')[0].split('(')[0].strip()
    m = re.match(r'^(\d{4}-\d{2}-\d{2}(?: Bu)?)', s)
    if m: return 'BM ' + m.group(1)
    m = re.match(r'^(Rm 2|Rm|Sm|K|DT|Bu|Ki|Th|AH|Sp)\b', s)
    return 'BM ' + m.group(1) if m else 'BM ?'
def lot(r):
    if r.museum == 'British Museum': return bm_lot(r.accession_no)
    m = re.match(r'^(UM \d+-\d+|[A-Za-z]+)', str(r.museum_no))
    return m.group(1) if m else '?'
d['lot'] = [lot(r) for r in d[['museum', 'accession_no', 'museum_no']].itertuples()]
# inventory block: the accession lot where the number carries one (SM 1911.10.x -> SM 1911.10; UM 29-16-x), else blocks of
# 500 consecutive inventory numbers (a rough stand-in for acquisition where no lot is recorded)
def inv_block(r):
    m = re.match(r'^([A-Za-z]+(?: [A-Z](?=\d))?)\s*0*([\d.\-]+)', str(r.museum_no))
    if not m: return np.nan
    parts = [p for p in re.split(r'[.\-]', m.group(2)) if p]
    if not parts: return np.nan
    if len(parts) >= 3: return f'{m.group(1)} {parts[0]}.{parts[1]}'
    if len(parts) == 2: return f'{m.group(1)} {parts[0]}.{int(parts[1]) // 500}'
    return f'{m.group(1)} {int(parts[0]) // 500}'
d['inv_block'] = [inv_block(r) for r in d[['museum_no']].itertuples()]


def robust_z(F):
    F = F.astype(float); med = np.nanmedian(F, 0); s = np.nanmedian(np.abs(F - med), 0) * 1.4826
    s[s == 0] = np.nanstd(F, 0)[s == 0]; return (F - med) / s


def prep(df, cells, group, feats):
    df = df.dropna(subset=list(cells) + [group] + feats).copy()
    if len(df) == 0: return df
    df['_cell'] = df[cells].astype(str).agg('|'.join, axis=1)
    n = df.groupby(['_cell', group]).id.transform('size'); df = df[n >= KMIN]
    k = df.groupby('_cell')[group].transform('nunique'); return df[k >= 2]


def r2(df, group, feats, nperm=NPERM, adjust=None):
    """Between-group share of within-cell variance; permutation null; optional per-cell linear adjustment for covariates."""
    if len(df) == 0: return dict(n=0)
    F = robust_z(df[feats].values); cell = pd.factorize(df._cell)[0]; g = pd.factorize(df[group])[0]
    Fc = F - pd.DataFrame(F).groupby(cell).transform('mean').values
    if adjust is not None:   # residualise on covariates inside cells (pooled slope)
        Z = df[adjust].values.astype(float); Zc = Z - pd.DataFrame(Z).groupby(cell).transform('mean').values
        beta = np.linalg.lstsq(Zc, Fc, rcond=None)[0]; Fc = Fc - Zc @ beta
    tot = (Fc ** 2).sum()
    G = g.max() + 1; srt = np.argsort(cell, kind='stable')
    def ss(gl):
        key = cell * G + gl; kk, inv = np.unique(key, return_inverse=True); nk = np.bincount(inv)
        S = np.stack([np.bincount(inv, weights=Fc[:, j]) for j in range(Fc.shape[1])], 1)
        return float(((S ** 2) / nk[:, None]).sum() / tot)
    obs = ss(g); null = []
    for _ in range(nperm):
        o = np.lexsort((rng.random(len(g)), cell)); gp = np.empty_like(g); gp[srt] = g[o]; null.append(ss(gp))
    null = np.array(null)
    return dict(n=len(df), cells=len(np.unique(cell)), groups=df[group].nunique(), r2=obs, null=null.mean(),
                excess=obs - null.mean(), p=(1 + (null >= obs).sum()) / (nperm + 1))


rows = []
def add(test, level, res, **kw): rows.append(dict(test=test, level=level, **kw, **res)); print(test, level, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in res.items()})

# ================= T1 matching ladder, Ur III (BDTNS date with month; record type from scripts 34/37)
b = pd.read_csv(f'{DD}/ur3_bdtns_dates.csv.gz')[['id', 'b_date']]
mo = b.b_date.str.extract(r'^([A-Z]{2})(\d{2}) - (\d{2})')
b['reign'] = mo[0]; b['yr'] = pd.to_numeric(mo[1]); b['month'] = pd.to_numeric(mo[2])
b.loc[(b.yr == 0) | b.reign.isna(), ['reign', 'yr']] = np.nan; b.loc[b.month == 0, 'month'] = np.nan
b['year'] = b.reign + b.yr.astype('Int64').astype(str)
ty = pd.read_csv(f'{SHARED}/s4_ur3_tablets_bdtns.csv')[['artifact_id', 'type']].rename(columns={'artifact_id': 'id', 'type': 'rtype'})
u = d[d.period == 'Ur III'].merge(b[['id', 'year', 'month']], on='id', how='left').merge(ty, on='id', how='left')
u = u[u.genre == 'Administrative']
u.loc[u.rtype == 'other', 'rtype'] = np.nan
LAD = [('site', ['site']), ('+ record type', ['site', 'rtype']), ('+ year', ['site', 'rtype', 'year'])]
for site in ['Umma', 'Puzriš-Dagan', 'Girsu', 'all']:
    s = u if site == 'all' else u[u.site == site]
    base = prep(s, LAD[-1][1], 'museum', X)     # the same tablets at every level
    for lev, cells in LAD:
        add('T1 ladder Ur III ' + site, lev, r2(prep(base, cells, 'museum', X), 'museum', X))
# without record type (keeps far more tablets: site -> year -> month)
LAD2 = [('site', ['site']), ('+ year', ['site', 'year']), ('+ month', ['site', 'year', 'month'])]
for site in ['Umma', 'Puzriš-Dagan', 'Girsu']:
    base = prep(u[u.site == site], LAD2[-1][1], 'museum', X)
    for lev, cells in LAD2:
        add('T1b ladder (no type) Ur III ' + site, lev, r2(prep(base, cells, 'museum', X), 'museum', X))

# ================= T2 photo-free measures and T3 resolution (Ur III admin; tablets with catalogue mm)
m = u.dropna(subset=['log_cat_hw', 'log_px_mm'])
for cells, lab in [(['site'], 'site'), (['site', 'year'], 'site + year')]:
    for f, nm in [(['log_cat_hw'], 'catalogue h/w (mm, no photo)'), (['log_photo_hw'], 'photo h/w'),
                  (['hw_gap'], 'photo minus catalogue h/w (imaging)'), (['log_size_mm'], 'catalogue size (mm)'),
                  (['log_px_mm'], 'pixels per mm (imaging)'), (X, 'VAE codes'), (X, 'VAE codes adjusted for px/mm')]:
        res = r2(prep(m, cells, 'museum', f + ['log_px_mm']), 'museum', f,
                 adjust=['log_px_mm'] if 'adjusted' in nm else None)
        add('T2/T3 Ur III admin with mm', lab, res, feature=nm)
# how much of the photo h/w museum effect is imaging: variance of hw_gap vs catalogue h/w across museum means
g = prep(m, ['site'], 'museum', ['log_cat_hw'])
mm = g.groupby(['site', 'museum'])[['log_cat_hw', 'log_photo_hw', 'hw_gap', 'log_px_mm']].median()
mm.to_csv(f'{O}/141_ur3_museum_medians.csv')
dev = mm - mm.groupby('site').transform('median')
print('Ur III museum medians, deviations from site median (log units):\n', dev.round(3).to_string())
wts = g.groupby(['site', 'museum']).size()
for c in ['log_cat_hw', 'log_photo_hw', 'hw_gap']:
    print('weighted SD of museum medians around site median', c, round(float(np.sqrt(np.average(dev[c] ** 2, weights=wts))), 4))
print('weighted corr cat vs photo museum deviations', round(float(np.corrcoef(dev.log_cat_hw * np.sqrt(wts), dev.log_photo_hw * np.sqrt(wts))[0, 1]), 3))
print('corr(museum dev catalogue h/w, museum dev photo h/w)=', round(dev.log_cat_hw.corr(dev.log_photo_hw), 3),
      ' SD cat', round(dev.log_cat_hw.std(), 3), ' SD gap', round(dev.hw_gap.std(), 3))
# T3b: inside one museum and one archival cell, does resolution move the VAE codes?
within = m.dropna(subset=['year']).copy(); within['_cell'] = within[['site', 'museum', 'year']].astype(str).agg('|'.join, axis=1)
within = within[within.groupby('_cell').id.transform('size') >= 10]
Fz = robust_z(within[X].values); Fz = Fz - pd.DataFrame(Fz).groupby(within._cell.values).transform('mean').values
pz = within.log_px_mm - within.groupby('_cell').log_px_mm.transform('mean')
cz = within.log_cat_hw - within.groupby('_cell').log_cat_hw.transform('mean')
sz = within.log_size_mm - within.groupby('_cell').log_size_mm.transform('mean')
Zc = np.c_[cz, sz]; Fr = Fz - Zc @ np.linalg.lstsq(Zc, Fz, rcond=None)[0]   # after real proportion and size
rr = [abs(np.corrcoef(pz, Fr[:, j])[0, 1]) for j in range(12)]
add('T3b resolution vs VAE inside museum x site x year (after mm h/w and size)', 'mean |r| over 12 codes',
    dict(n=len(within), r2=float(np.mean(np.square(rr))), excess=np.nan), feature='max |r| %.3f' % max(rr))

# ================= T3c imaging covariates available for every tablet (views photographed, mask fill, mask holes)
for lab, s_, cells in [('Ur III admin', u, ['site', 'year']), ('Ur III admin', u, ['site']),
                       ('Old Babylonian', d[d.period == 'Old Babylonian'], ['site', 'genre']),
                       ('Neo-Babylonian', d[d.period == 'Neo-Babylonian'], ['site', 'genre'])]:
    base = prep(s_, cells, 'museum', X + IMG)
    for f, nm, adj in [(IMG, 'imaging covariates themselves', None), (X, 'VAE codes', None), (X, 'VAE codes adjusted for imaging', IMG),
                       (X, 'VAE codes adjusted for imaging + damage', IMG + ['damage'])]:
        b2 = base.dropna(subset=['damage']) if 'damage' in nm else base
        add('T3c imaging covariates ' + lab, ' x '.join(cells), r2(b2, 'museum', f, adjust=adj), feature=nm)

# ================= T4 lots inside one museum (same photography)
for per, site, mus in [('Neo-Assyrian', 'Nineveh', 'British Museum'), ('Old Babylonian', 'Nippur', 'Penn Museum'),
                       ('Ur III', 'Nippur', 'Penn Museum'), ('Old Babylonian', 'Sippar-Yahrurum', 'British Museum'),
                       ('Middle Babylonian', 'Nippur', 'Penn Museum')]:
    s = d[(d.period == per) & (d.site == site) & (d.museum == mus)]
    add('T4 lots inside one museum', f'{per} {site} {mus} (cells: genre)', r2(prep(s, ['genre'], 'lot', X), 'lot', X))
    add('T4 lots inside one museum', f'{per} {site} {mus} (cells: genre, damage tertile)',
        r2(prep(s.assign(dq=pd.qcut(s.damage, 3, labels=False, duplicates='drop')), ['genre', 'dq'], 'lot', X), 'lot', X))
# Ur III: inventory blocks inside one museum (rough acquisition groups)
for mus in ['State Hermitage Museum', 'Siegfried H. Horn Museum', 'Harvard Museum of the Ancient Near East',
            'Institute for the Study of Ancient Cultures West Asia & North Africa Museum', 'Princeton Theological Seminary',
            'Spurlock Museum', 'Ashmolean Museum', 'John Rylands Library']:
    s = u[u.museum == mus]
    base = prep(s, ['site', 'year'], 'inv_block', X + IMG)
    for f, nm, adj in [(X, 'VAE codes', None), (IMG, 'imaging covariates', None), (X, 'VAE adjusted for imaging', IMG)]:
        add('T4 inventory blocks inside one museum', f'Ur III {mus} (cells: site x year)', r2(base, 'inv_block', f, adjust=adj), feature=nm)
    add('T4 inventory blocks inside one museum', f'Ur III {mus} (cells: site x year)',
        r2(prep(s, ['site', 'year'], 'inv_block', ['log_cat_hw']), 'inv_block', ['log_cat_hw']), feature='catalogue h/w (mm)')
# yardstick: museums, same periods and sites, same cell definition
for per, site in [('Ur III', 'Umma'), ('Ur III', 'Puzriš-Dagan'), ('Old Babylonian', 'Nippur'), ('Old Babylonian', 'Sippar-Yahrurum')]:
    s = d[(d.period == per) & (d.site == site)]
    add('T4 yardstick: museums', f'{per} {site} (cells: genre)', r2(prep(s, ['genre'], 'museum', X), 'museum', X))

# ================= T5 split archives, Old Babylonian (Archibab)
am = pd.read_csv(f'{SHARED}/archibab_cdli_match.csv').rename(columns={'CDLI_id': 'id'})[['id', 'type', 'archives', 'date']]
am['reign'] = am.date.astype(str).str.extract(r'([A-Z][\w\-šŠḫḪ]+) \d')[0]
ob = d[d.period.isin(['Old Babylonian', 'Early Old Babylonian'])].merge(am.drop_duplicates('id'), on='id', how='inner')
ob['archive'] = ob.archives.fillna('none'); ob['dtype'] = ob['type'].fillna('?')
LAD3 = [('site', ['site']), ('+ document type', ['site', 'dtype']), ('+ archive', ['site', 'dtype', 'archive'])]
base = prep(ob[ob.archive != 'none'], LAD3[-1][1], 'museum', X)
for lev, cells in LAD3: add('T5 OB Archibab archives', lev, r2(prep(base, cells, 'museum', X), 'museum', X))
base = prep(ob, ['site', 'dtype'], 'museum', X)
for lev, cells in LAD3[:2]: add('T5b OB Archibab all typed', lev, r2(prep(base, cells, 'museum', X), 'museum', X))

r = pd.DataFrame(rows); r.to_csv(f'{O}/141_museum_vs_collection.csv', index=False)
print(r.round(4).to_string())
