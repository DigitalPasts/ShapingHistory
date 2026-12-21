"""Kassite successions at Nippur through the turning-point protocol of script 100 (ShG, 18 Dec 2026: test all of them).

Dates: Brinkman, MSKH I (1976) and Sassmannshausen, BaFo 21 (2001), parsed by analysis/harvesters/kassite/, plus CDLI
(data/derived/dating/kassite/kassite_dates_photographed.csv). Regnal years are turned into BCE with Brinkman's chronology
(first full year of each reign). Kurigalzu is taken as Kurigalzu II (the Nippur archives begin after Burna-Buriaš II);
Kadašman-Enlil with a year above 9 is Kadašman-Enlil I. Windows, strata, damage control, museum control, statistics and
permutations are exactly those of script 100 (VAE only: the DINOv2 components are not in this container).
Outputs (WORK/turning): tp_kassite_events.csv, tp_kassite_features.csv, tp_kassite_counts.csv"""
import os, numpy as np, pandas as pd
os.environ.setdefault('SH_NPERM', '2000')
here = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(here, '100_turning_point_protocol.py')).read()
src = src[:src.index('E, F, C = [], [], []')]
ns = {'__file__': os.path.join(here, '100_turning_point_protocol.py')}; exec(src, ns)
run, bh, O, R, FE = ns['run'], ns['bh'], ns['O'], ns['R'], ns['FE']
import _reigns
CH = {'Burna-Buriaš': (1359, 1333), 'Kurigalzu': (1332, 1308), 'Nazi-Maruttaš': (1307, 1282), 'Kadašman-Turgu': (1281, 1264),
      'Kadašman-Enlil': (1263, 1255), 'Kudur-Enlil': (1254, 1246), 'Šagarakti-šuriaš': (1245, 1233), 'Kaštiliaš': (1232, 1225)}
_reigns.REIGN.update(CH)
K = pd.read_csv(os.environ.get('SH_KASSITE', os.path.join(here, '..', '..', 'data', 'derived', 'dating', 'kassite', 'kassite_dates_photographed.csv')))
K = K[K.king.isin(CH)].copy()
K['year_known'] = K.year.notna()
K.loc[(K.king == 'Kadašman-Enlil') & (K.year > 9), 'king'] = 'Kadašman-Enlil I'
K.loc[K.king == 'Kadašman-Enlil I', 'bce'] = 1374 - (K.year - 1)
_reigns.REIGN['Kadašman-Enlil I'] = (1374, 1360)
K['bce'] = np.where(K.year_known, K.bce, K.king.map(lambda k: _reigns.REIGN[k][0]))
d = pd.read_parquet(f'{R}/master_tablets.parquet')
d = d[d.genre.isin(['Administrative', 'Letter', 'Legal', 'Business / Contracts']) & d.photo_hw.between(1/3, 3)].copy()
d['loghw'] = np.log(d.photo_hw)
d = d.merge(K[['id', 'king', 'bce', 'year_known']].rename(columns={'king': 'king_final'}), on='id', how='inner')
d = d[d.site == 'Nippur']
from _reigns import in_window
def win(yr):
    yk = lambda g: g.year_known.fillna(False).astype(bool)
    return (lambda g: in_window(g, yr, yr + 20) & ~(yk(g) & g.bce.eq(yr))), (lambda g: in_window(g, yr - 19, yr))
EV = [('Kurigalzu II installed after the murder of Kara-hardaš (Assyrian intervention)', 'Kurigalzu II 1332', 'succession', 1332),
      ('Nazi-Maruttaš succeeds Kurigalzu II', 'Nazi-Maruttaš 1307', 'succession', 1307),
      ('Kadašman-Turgu succeeds Nazi-Maruttaš', 'Kadašman-Turgu 1281', 'succession', 1281),
      ('Kadašman-Enlil II succeeds Kadašman-Turgu', 'Kadašman-Enlil II 1263', 'succession', 1263),
      ('Kudur-Enlil succeeds Kadašman-Enlil II', 'Kudur-Enlil 1254', 'succession', 1254),
      ('Šagarakti-šuriaš succeeds Kudur-Enlil', 'Šagarakti-šuriaš 1245', 'succession', 1245),
      ('Kaštiliaš IV succeeds Šagarakti-šuriaš', 'Kaštiliaš IV 1232', 'succession', 1232),
      ('Tukulti-Ninurta I takes Babylon', 'Tukulti-Ninurta I 1225', 'conquest', 1225)]
E, F, C = [], [], []
for name, short, typ, yr in EV:
    fb, fa = win(yr); b = d[fb(d)].assign(post=0); a = d[fa(d)].assign(post=1); h = pd.concat([b, a])
    C.append(h.groupby(['site', 'genre', 'post']).size().rename('n').reset_index().assign(event=short))
    CTRL = [(['site', 'genre'], 'site x type, damage')] + ([(['site', 'genre', 'museum'], 'site x type x museum, damage')] if os.environ.get('SH_MUSEUM') else [])
    for keys, label in CTRL:  # museum run only with SH_MUSEUM=1 (museum layer removed 21 Dec 2026)
        ev, ft = (None, None) if min(len(b), len(a)) < 15 else run(h, keys, label)
        if ev is None:
            E.append(dict(event=short, name=name, type=typ, year=yr, control=label, n_before=len(b), n_after=len(a), note='too few tablets')); continue
        E.append(dict(event=short, name=name, type=typ, year=yr, **ev)); F.append(ft.assign(event=short, type=typ, year=yr))
    print(short, len(b), len(a), E[-2].get('vae_shift_excess'), E[-2].get('p_vae_shift'), '| museum:', E[-1].get('vae_shift_excess'), E[-1].get('p_vae_shift'))
E = pd.DataFrame(E); F = pd.concat(F)
for lab in E.control.unique():
    k = E.control.eq(lab) & E.p_vae_shift.notna(); E.loc[k, 'q_vae_shift'] = bh(E.loc[k, 'p_vae_shift']); E.loc[k, 'q_vae_disp'] = bh(E.loc[k, 'p_vae_disp'])
    k = F.control.eq(lab) & F.p_shift.notna(); F.loc[k, 'q_shift'] = bh(F.loc[k, 'p_shift'])
E.to_csv(f'{O}/tp_kassite_events.csv', index=False); F.to_csv(f'{O}/tp_kassite_features.csv', index=False); pd.concat(C).to_csv(f'{O}/tp_kassite_counts.csv', index=False)
print(E[['event', 'control', 'n_before', 'n_after', 'strata', 'vae_shift_excess', 'p_vae_shift', 'q_vae_shift', 'vae_disp', 'q_vae_disp']].to_string())
print(F[(F.q_shift < 0.05)].groupby(['event', 'control']).feature.apply(list).to_string())

# Placebo check: the same test at every year of the archive (not only at successions). If most years show a shift, the
# events record a steady drift rather than turning points.
if os.environ.get('SH_KASSITE_PLACEBO', '1') == '1':
    ns['NPERM'] = int(os.environ.get('SH_NPERM_PLACEBO', 500)); P = []
    for yr in range(1325, 1235, -1):
        fb, fa = win(yr); b = d[fb(d)].assign(post=0); a = d[fa(d)].assign(post=1)
        if min(len(b), len(a)) < 30: continue
        ev, _ = run(pd.concat([b, a]), ['site', 'genre'], 'site x type, damage')
        if ev: P.append(dict(year=yr, succession=yr in [e[3] for e in EV], **ev))
    P = pd.DataFrame(P); P['q'] = bh(P.p_vae_shift); P.to_csv(f'{O}/tp_kassite_placebo.csv', index=False)
    print('years tested', len(P), '| share p<0.05', round((P.p_vae_shift < 0.05).mean(), 2),
          '| median excess', round(P.vae_shift_excess.median(), 3), '| successions:', P[P.succession][['year', 'vae_shift_excess', 'p_vae_shift']].to_dict('records'))
    P['rank'] = P.vae_shift_excess.rank(ascending=False); print(P[P.succession][['year', 'rank']].to_string(), 'of', len(P))
