"""Shared design matrices for steps 9-11: analysed tablets x (shape features, controls, text targets)."""
import numpy as np, pandas as pd
from _cfg import *
from _domains import DOMAINS
MIN_GROUP = 30
def load(require_geom=False):
    c = pd.read_parquet(f'{WORK}/corpus.parquet')
    F = pd.read_parquet(f'{WORK}/text_features.parquet').drop(columns=['P', 'period', 'genre'])
    W = pd.read_parquet(f'{WORK}/topics_W.parquet')
    d = c.merge(F, on='id').merge(W, on='id')
    d = d[d.analysis & d.is_tablet & d.period.notna()].copy()
    if require_geom: d = d.dropna(subset=GEOM)
    # site x genre groups with >= MIN_GROUP tablets, rest pooled per period
    d['site_genre'] = d.period + '|' + d.site + '|' + d.genre
    vc = d.site_genre.value_counts(); d.loc[d.site_genre.map(vc) < MIN_GROUP, 'site_genre'] = d.period + '|other'
    pc = d.period.value_counts(); d = d[d.period.map(pc) >= MIN_GROUP]
    d['log_words'] = np.log1p(d.n_words)
    d['damage'] = d.damage.fillna(d.damage.median()); d['n_big_parts'] = d.n_big_parts.fillna(d.n_big_parts.median())
    d['strata'] = d.period + '|' + d.genre
    return d.reset_index(drop=True)
def robust_z(X):
    X = np.asarray(X, float); med = np.nanmedian(X, 0); mad = np.nanmedian(np.abs(X - med), 0) * 1.4826
    Z = (X - med) / np.where(mad > 0, mad, 1); return np.clip(Z, -5, 5)
def shape_matrix(d, which='vae+geom'):
    cols = (VAE if 'vae' in which else []) + (GEOM if 'geom' in which else [])
    X = d[cols].copy()
    for g in ('hw', 'taper', 'side_bulge', 'end_bulge', 'thick_side', 'thick_end', 'rev_obv'):
        if g in X: X[g] = np.log(X[g].clip(lower=1e-3))
    Z = robust_z(X.values); miss = np.isnan(Z); Z[miss] = 0
    return Z, cols, miss
def controls(d, length=True, damage=True):
    parts = [pd.get_dummies(d.site_genre, drop_first=True).astype(float)]
    num = []
    if length: num += ['log_words']
    if damage: num += ['damage', 'n_big_parts']
    if num: parts.append(pd.DataFrame(robust_z(d[num].values), columns=num))
    return np.column_stack([p.values for p in parts]) if parts else np.zeros((len(d), 0))
def residualize(Y, C):
    """OLS residuals of Y on [1, C] (C already includes the fixed effects)."""
    A = np.column_stack([np.ones(len(C)), C]); beta, *_ = np.linalg.lstsq(A, Y, rcond=None); return Y - A @ beta
def topic_cols(d): return [c for c in d.columns if c.startswith('T') and c[1:3].isdigit()]
def domain_cols(): return [f'd_{x}' for x in DOMAINS if x != 'other'] + ['has_seal', 'sh_name', 'sh_number']
