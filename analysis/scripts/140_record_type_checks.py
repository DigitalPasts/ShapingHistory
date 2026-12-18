"""The 1756 check (scripts 136-139) applied to every turning point where form changed: is the change a change in the kinds
of record kept, or does it hold within one kind of record?

For each event, the tablets of the protocol (script 100; Kassite: script 124) get a finer record type from the specialist
source of their era, never from CDLI's broad genre:
  ED IIIb (Urukagina)        keyword types read from the CDLI transliterations (rules below; no catalogue of types exists)
  Ur III (Sulgi 21, 39, IS3) BDTNS text types (script 37: messenger text, loan, letter-order, basket tag, legal, sale),
                             otherwise the keyword types of script 34 (receipt, transfer, delivery, expenditure, labour,
                             offerings, balanced account), otherwise 'other'
  Old Babylonian             Archibab document type (export of 9 Nov 2026; matched as in script 138)
  Neo-Assyrian               Oracc/SAA genre (Administrative Letter, Legal Transaction, Administrative Record, ...)
  Kassite (Nippur)           the content sections of Sassmannshausen, BaFo 21 (2001) (tax lists, grain issues, rations,
                             livestock, crafts, legal, ...), by catalogue number
Then, on the typed tablets only:
  (1) composition: share of each record type before and after; total variation distance; chi-square p by permutation
      of the before/after labels inside sites;
  (2) the protocol's shape test with strata site x CDLI genre (as in the paper) and site x record type, each with and
      without the holding museum. A change that is a change of record kinds falls (or becomes untestable) when the
      strata are record types; a change inside record kinds survives.
Writes data/derived/turning/record_type_events.csv (one row per event x strata) and record_type_mix.csv."""
import os, re, numpy as np, pandas as pd
os.environ.setdefault('SH_NPERM', '2000')
H = os.path.dirname(os.path.abspath(__file__)); T = f'{H}/../../data/derived/turning'; DD = f'{H}/../../data/derived/dating'
ATF = os.environ.get('SH_ATF', '/home/user/dl/cdliatf/atf.atf')
src = open(f'{H}/100_turning_point_protocol.py').read(); src = src[:src.index('E, F, C = [], [], []')]
ns = {'__file__': f'{H}/100_turning_point_protocol.py'}; exec(src, ns)
d, EV, run = ns['d'], ns['EV'], ns['run']
rng = np.random.default_rng(140)
KEEP = ['Urukagina', 'Sulgi 21', 'Sulgi 39', 'Ibbi-Suen 3', 'Hammurabi 1763', 'Samsu-iluna 1739', 'Sargon II > Sennacherib', 'Esarhaddon 681']
EV = [e for e in EV if e[1] in KEEP] + [('Larsa 1756 (scan change point)', 'Larsa 1756 (scan)', 'scan', ['Old Babylonian'], *ns['win'](1756), 1756)]

# ---- transliterations (ED IIIb and Ur III keyword types)
need = set(d[d.period.isin(['ED IIIb', 'Ur III'])].id.astype(int))
txt, cur = {}, None
for l in open(ATF, encoding='utf-8', errors='ignore'):
    if l.startswith('&P'):
        try: k = int(l[2:8])
        except ValueError: cur = None; continue
        cur = k if k in need else None
        if cur: txt[cur] = []
    elif cur and re.match(r"^\d+[\'’]*\.", l): txt[cur].append(l.split('.', 1)[1].strip())
UR3 = [('balanced account', r'nig2-ka9'), ('messenger text', r'(lu2-kin-gi4-a|kas4).*(ninda|kasz|i3)|(ninda|kasz).*(lu2-kin-gi4-a|kas4)'),
       ('labour', r'(gurusz|geme2).*u4 \d|u4 \d.*(gurusz|geme2)|a2 (lu2|gurusz|geme2)'), ('delivery (mu-DU)', r'mu-ku\(x\)|mu-kux|mu-DU'),
       ('transfer (i-dab)', r'i3-dab5'), ('expenditure (ba-zi)', r'(?<!ki )(?<!ugula )(?<!\{d\})\bba-zi\b(?![-\w])'),
       ('receipt (szu ba-ti)', r'szu ba(-an)?-ti'), ('offerings', r'sa2-du11|nig2-dab5')]
# ED IIIb Girsu (Lugalanda-Urukagina): main record kinds of the e2-mi2 / e2-{d}ba-ba6 archive, first match wins
ED = [('barley/wool/oil rations', r'\b(sze|siki|i3|ninda)-ba\b'), ('offerings', r'nig2-dab5|sa2-du11|siskur|ezem'),
      ('fields', r'\b(gan2|asza5)\b'), ('fish', r'\bku6\b'), ('livestock', r'\b(udu|masz2|sila4|gu4|ansze|u8)\b'),
      ('deliveries', r'mu-DU|mu-ku\(x\)|mu-kux'), ('barley', r'\bsze\b'), ('textiles/wool', r'\b(siki|tug2)\b')]
def kw(i, rules):
    if i not in txt: return np.nan
    t = ' '.join(txt[i])
    for n, rx in rules:
        if re.search(rx, t): return n
    return 'other'
B = pd.read_csv(f'{H}/../../data/derived/corpus_sections2-5/bdtns_types.csv')
B = B[B.field == 'tipotexto'].dropna(subset=['CDLI_id']).drop_duplicates('CDLI_id')
bd = dict(zip(B.CDLI_id.astype(int), B.label))

# ---- Archibab
A = pd.read_csv(os.environ.get('SH_ARCHIBAB', '/mnt/project-files/ShapingHistory/repro/archibab/archibab_textes_v2.csv'), dtype=str)
norm = lambda s: re.sub(r'[^a-z0-9]', '', str(s).lower().replace('x', '.').replace('910.209', '910209'))
L = pd.concat([pd.read_csv(f'{DD}/archibab_cdli_links_ids_only.csv').rename(columns={'CDLI_id': 'id'})[['id', 'archibab_id']],
               pd.read_csv(f'{DD}/archibab_links_used_ids_only.csv')[['id', 'archibab_id']]]).drop_duplicates('id')
la = dict(zip(L.id, L.archibab_id.astype(str))); km = dict(zip(A.museum_no.map(norm), A.id)); at = dict(zip(A.id, A.type))
def ob(r):
    a = la.get(r.id) or km.get(norm(r.museum_no)); return at.get(a, np.nan) if a else np.nan

# ---- Oracc
Oc = pd.read_csv(f'{DD}/oracc_matched.csv'); og = dict(zip(Oc.id, Oc.genre))

def rtype(r):
    if r.period == 'ED IIIb': return kw(r.id, ED)
    if r.period == 'Ur III': return bd.get(r.id) or kw(r.id, UR3)
    if r.period == 'Old Babylonian': return ob(r)
    if r.period == 'Neo-Assyrian': return og.get(r.id, np.nan)
    return np.nan

def mix_test(h, nperm=2000):
    """total variation distance between the type mixes before and after, p from permuting sides inside sites"""
    types = sorted(h.rtype.unique()); ix = {t: i for i, t in enumerate(types)}; y = h.rtype.map(ix).to_numpy(); s = h.site.to_numpy()
    def tvd(p):
        a = np.bincount(y[p == 1], minlength=len(types)); b = np.bincount(y[p == 0], minlength=len(types))
        return 0.5 * np.abs(a / max(a.sum(), 1) - b / max(b.sum(), 1)).sum()
    post = h.post.to_numpy(); obs = tvd(post); grp = [np.where(s == k)[0] for k in np.unique(s)]; n = 0
    for _ in range(nperm):
        pp = post.copy()
        for g in grp: pp[g] = rng.permutation(pp[g])
        n += tvd(pp) >= obs
    return round(obs, 3), (n + 1) / (nperm + 1)

def check(short, h, rows, mixes):
    h = h.copy(); h['rtype'] = h.apply(rtype, axis=1) if 'rtype' not in h else h.rtype
    cov = (h.rtype.notna().groupby(h.post).mean()).round(3)
    t = h[h.rtype.notna()].copy()
    m = pd.crosstab(t.rtype, t.post).reindex(columns=[0, 1], fill_value=0); m.columns = ['before', 'after']
    m['share_before'] = (m.before / max(m.before.sum(), 1)).round(3); m['share_after'] = (m.after / max(m.after.sum(), 1)).round(3)
    mixes.append(m.reset_index().assign(event=short))
    tv, ptv = mix_test(t) if t.post.nunique() == 2 else (np.nan, np.nan)
    print(f'\n== {short}: typed {len(t)} of {len(h)} (before {cov.get(0)}, after {cov.get(1)}); type-mix TVD {tv} p {ptv}')
    print(m.sort_values('before', ascending=False).head(12).to_string())
    for keys, lab in [(['site', 'genre'], 'site x CDLI genre'), (['site', 'rtype'], 'site x record type'),
                      (['site', 'genre', 'museum'], 'site x CDLI genre x museum'), (['site', 'rtype', 'museum'], 'site x record type x museum')]:
        ev, _ = run(t, keys, lab)
        base = dict(event=short, control=lab, n_typed=len(t), n_all=len(h), cover_before=cov.get(0), cover_after=cov.get(1), mix_tvd=tv, p_mix=ptv)
        if ev is None: rows.append({**base, 'note': 'too few in shared strata'}); print(f'  {lab}: untestable'); continue
        rows.append({**base, **{k: ev[k] for k in ['n_before', 'n_after', 'strata', 'vae_shift', 'vae_shift_excess', 'p_vae_shift']}})
        print(f"  {lab}: n {ev['n_before']}/{ev['n_after']} strata {ev['strata']} shift {ev['vae_shift']} excess {ev['vae_shift_excess']} p {ev['p_vae_shift']:.4f}")

PART = os.environ.get('SH_RT_PART', 'all')   # 'main', 'kassite' or 'all'
rows, mixes = [], []
for name, short, typ, pers, fb, fa, yr in (EV if PART != 'kassite' else []):
    g = d[d.period.isin(pers)]
    h = pd.concat([g[fb(g)].assign(post=0), g[fa(g)].assign(post=1)])
    check(short, h, rows, mixes)

# ---- Kassite (script 124's data and windows; BaFo 21 content sections)
if PART == 'main': KEV = []
ks = open(f'{H}/124_kassite_turning_points.py').read(); ks = ks[:ks.rindex('E, F, C = [], [], []')]
kn = {'__file__': f'{H}/124_kassite_turning_points.py'}; exec(ks, kn); kd, kwin, KEV = kn['d'], kn['win'], kn['EV']
SEC = [(1, 7, 'letters'), (8, 29, 'legal'), (30, 74, 'tax lists'), (75, 83, 'grain as material'), (84, 122, 'ration lists'),
       (123, 130, 'fodder'), (131, 194, 'issues of grain, flour'), (195, 269, 'issues of beer, malt'), (270, 311, 'issues of other food'),
       (312, 362, 'livestock'), (363, 401, 'textiles, dye, wood'), (402, 419, 'metals, personnel'), (420, 467, 'fragments, other')]
Bf = pd.read_csv('/home/user/dl/bafo21/bafo21_matched.csv').dropna(subset=['id'])
sec = lambda n: next((s for a, b, s in SEC if a <= n <= b), np.nan)
bk = dict(zip(Bf.id.astype(int), Bf.nr.map(sec)))
kd['rtype'] = kd.id.map(bk)
for name, short, typ, yr in (KEV if PART != 'main' else []):
    if short.split()[0] not in ('Nazi-Maruttaš', 'Kadašman-Enlil', 'Šagarakti-šuriaš', 'Kudur-Enlil', 'Kadašman-Turgu', 'Kaštiliaš'): continue
    fb, fa = kwin(yr); h = pd.concat([kd[fb(kd)].assign(post=0), kd[fa(kd)].assign(post=1)])
    if h.rtype.notna().sum() < 30: print('\n==', short, 'typed', h.rtype.notna().sum(), 'of', len(h), '- too few'); rows.append(dict(event=short, n_all=len(h), n_typed=int(h.rtype.notna().sum()), note='too few typed')); continue
    check(short, h, rows, mixes)

SX = '' if PART == 'all' else f'_{PART}'
R = pd.DataFrame(rows); R.to_csv(f'{T}/record_type_events{SX}.csv', index=False)
pd.concat(mixes).to_csv(f'{T}/record_type_mix{SX}.csv', index=False)
print('\n', R.drop(columns=[c for c in ['note'] if c in R and R[c].isna().all()]).to_string())
