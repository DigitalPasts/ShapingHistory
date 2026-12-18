"""Sign use (the syllabary) per tablet, from the transliterations: CDLI ATF (dump Dec 2026) for all periods except
Neo-Assyrian, Oracc (oracc-parser Zenodo 10.5281/zenodo.20625379, saao + atae) for Neo-Assyrian. One source per period,
so that edition conventions do not change inside a test.
Date formulae (year, month and day lines; Oracc lines with an eponym, month or day) are left out, since year names change
every year and would make the profile change every year. Per tablet: number of signs; logogram share (Akkadian: signs inside _..._ in ATF, upper case in Oracc); share of
syllabic values written with a non-default homophone (index >= 2, e.g. u2, t,a3); share of CVC syllabograms; share of
determinatives; and counts of every reading. Profile: per period family, the top 300 readings as relative frequencies,
square root (Hellinger), 12 principal components S1..S12, for tablets with >= 20 signs.
Writes WORK/signs/sign_tablets.parquet, WORK/signs/sign_profile_pca.parquet (id, S1..S12) and
data/derived/turning/sign_tablet_indices.csv.gz (no readings)."""
import os, re, glob, collections, numpy as np, pandas as pd
from _paths import WORK
ATF = os.environ.get('SH_ATF', '/home/user/dl/cdliatf/atf.atf'); OZ = os.environ.get('SH_ORACC_TXT', '/home/user/dl/oz')
NODATE = os.environ.get('SH_SIGNS_KEEPDATES') != '1'   # default: leave out the date formulae (year, month and day lines; eponym lines in Oracc)
OUT = f'{WORK}/signs'; os.makedirs(OUT, exist_ok=True)
V = set('aeiu')
UNI = str.maketrans({'š': 'sz', 'Š': 'SZ', 'ṣ': 's,', 'Ṣ': 'S,', 'ṭ': 't,', 'Ṭ': 'T,', 'ḫ': 'h', 'Ḫ': 'H', 'ŋ': 'j', 'ś': "s'",
                     '₀': '0', '₁': '1', '₂': '2', '₃': '3', '₄': '4', '₅': '5', '₆': '6', '₇': '7', '₈': '8', '₉': '9', 'ₓ': 'x'})
ACC = {'á': 'a2', 'é': 'e2', 'í': 'i2', 'ú': 'u2', 'à': 'a3', 'è': 'e3', 'ì': 'i3', 'ù': 'u3'}
def norm(s):  # one sign: accented vowels carry the homophone index (ú = u2, ù = u3)
    for k, v in ACC.items():
        if k in s: s = s.replace(k, v[0]) + v[1]
    return s.translate(UNI)
def phon(r):  # consonant-vowel skeleton of a syllabic value without its index
    b = re.sub(r'\d+$', '', r); b = b.replace('sz', 'S').replace('s,', 'Z').replace('t,', 'T').replace("s'", 'S')
    return ''.join('V' if c in V else 'C' for c in b)
CLEAN = re.compile(r"[\[\]⸢⸣#!?<>()*]|\$")
def signs_of(word, logo_mode):
    out = []; word = CLEAN.sub('', word)
    for det in re.findall(r'\{([^}]*)\}', word): out.append(('det', det.lower()))
    word = re.sub(r'\{[^}]*\}', '-', word)
    for s in re.split(r'[-.+:]', word):
        if not s or s in ('x', 'X', '...') or re.match(r'^\d', s) or s.startswith('n('): continue
        s = norm(s); logo = logo_mode or (s[:1].isupper())
        out.append(('logo' if logo else 'syl', s.lower()))
    return out

rows = []; cnt = {}
def add(i, src, lang, toks):
    c = collections.Counter(f'{k}:{r}' for k, r in toks); cnt[i] = c
    syl = [r for k, r in toks if k == 'syl']; n = len(toks)
    N = sum(c.values()); inv = np.nan
    if N >= 40:   # sign inventory: expected number of distinct readings in 40 signs drawn from the tablet (rarefaction)
        from math import lgamma
        lc = lambda a, b: lgamma(a + 1) - lgamma(b + 1) - lgamma(a - b + 1)
        inv = sum(1 - (np.exp(lc(N - v, 40) - lc(N, 40)) if N - v >= 40 else 0) for v in c.values())
    rows.append(dict(id=i, source=src, lang=lang, n_signs=n, inventory40=inv,
                     logo_share=sum(k == 'logo' for k, _ in toks) / n if n else np.nan,
                     det_share=sum(k == 'det' for k, _ in toks) / n if n else np.nan,
                     nondefault_share=np.mean([bool(re.search(r'[2-9]$|\d\d$', r)) for r in syl]) if syl else np.nan,
                     cvc_share=np.mean([phon(r) == 'CVC' for r in syl]) if syl else np.nan))

# CDLI ATF
cur = None; lang = None; toks = []
def flush():
    if cur is not None and toks: add(cur, 'cdli_atf', lang, toks)
for line in open(ATF, encoding='utf-8', errors='ignore'):
    if line.startswith('&P'):
        flush(); cur = int(re.match(r'&P(\d+)', line).group(1)); lang = None; toks = []; continue
    if line.startswith('#atf: lang'): lang = line.split()[-1].strip(); continue
    m = re.match(r"^\d+[\'.]?[a-z]?\.\s+(.*)", line)
    if cur is None or not m: continue
    body = m.group(1); logo = False
    if NODATE and re.match(r'^(\[?\.*\]?\s*)?(mu|iti|itu|u4|ud|mu-us2-sa|mu\.us2\.sa)[\s.\-]', body.lower()): continue   # date formulae
    for w in body.split():
        parts = w.split('_')
        for j, p in enumerate(parts):
            if j > 0: logo = not logo
            if p: toks += signs_of(p, logo and lang != 'sux')
flush()
# Oracc (Neo-Assyrian corpora)
for f in glob.glob(f'{OZ}/saao/*/*.csv') + glob.glob(f'{OZ}/atae/*/*.csv'):
    try: t = pd.read_csv(f, usecols=['text_id', 'signs_reading', 'lang', 'line', 'lemma_form'], dtype=str)
    except Exception: continue
    if not len(t) or not str(t.text_id.iloc[0]).startswith('P'): continue
    if NODATE:   # leave out every line that holds an eponym or month name (limmu, arhu) or a day (ūmu with a number)
        dl = t[t.lemma_form.fillna('').str.match(r'^(limmu|līmu|arhu|warhu|ūmu|šattu)$')].line.unique()
        t = t[~t.line.isin(dl)]
    tk = []
    for r in t.signs_reading.dropna(): tk += signs_of(r, False)
    if tk: add(int(t.text_id.iloc[0][1:]) + 0, 'oracc', str(t.lang.dropna().iloc[0]) if t.lang.notna().any() else '', tk)

T = pd.DataFrame(rows)
m = pd.read_parquet(f'{WORK}/master_tablets.parquet', columns=['id', 'period'])
T = T.merge(m, on='id', how='inner')
FAM = {'ED IIIb': 'ED', 'ED IIIa': 'ED', 'Ur III': 'Ur III', 'Old Babylonian': 'OB', 'Neo-Assyrian': 'NA',
       'Neo-Babylonian': 'NB', 'Achaemenid': 'NB', 'Middle Babylonian': 'MB'}
T['family'] = T.period.map(FAM)
T = T[T.family.notna() & ((T.family != 'NA') | (T.source == 'oracc')) & ((T.family == 'NA') | (T.source == 'cdli_atf'))]
T = T.sort_values('n_signs', ascending=False).drop_duplicates('id')
T.to_parquet(f'{OUT}/sign_tablets.parquet')
T.drop(columns=[]).to_csv(f'{os.path.dirname(os.path.abspath(__file__))}/../../data/derived/turning/sign_tablet_indices.csv.gz', index=False)
P = []
for fam, g in T[T.n_signs >= 20].groupby('family'):
    tot = collections.Counter()
    for i in g.id: tot.update(cnt[i])
    voc = [k for k, _ in tot.most_common(300)]; ix = {k: j for j, k in enumerate(voc)}
    M = np.zeros((len(g), len(voc)))
    for r, i in enumerate(g.id):
        c = cnt[i]; s = sum(c.values())
        for k, v in c.items():
            if k in ix: M[r, ix[k]] = v / s
    M = np.sqrt(M); M -= M.mean(0)
    U, S, Vt = np.linalg.svd(M, full_matrices=False); Z = U[:, :12] * S[:12]
    P.append(pd.DataFrame(Z, columns=[f'S{j}' for j in range(1, 13)]).assign(id=g.id.values, family=fam))
    print(fam, len(g), 'tablets; variance in 12 PCs', round(float((S[:12] ** 2).sum() / (S ** 2).sum()), 2))
pd.concat(P).to_parquet(f'{OUT}/sign_profile_pca.parquet')
# homophone choice (Akkadian syllabic writing only: Old and Middle Babylonian, Neo-Assyrian): for the 12 most frequent
# syllables written with more than one homophone in the period, the share of the period's usual sign on each tablet
# (NaN where the syllable occurs fewer than twice). Texts tagged Akkadian; bare vowels left out. Index-free in Sumerian, where an index marks another word.
HP, HS = [], []
for fam, g in T[T.family.isin(['OB', 'MB', 'NA']) & T.lang.fillna('').str.startswith('akk')].groupby('family'):   # Akkadian texts only
    tot = collections.Counter()
    for i in g.id: tot.update({k[4:]: v for k, v in cnt[i].items() if k.startswith('syl:')})
    base = collections.defaultdict(collections.Counter)
    for r, v in tot.items():
        b = re.sub(r'\d+$', '', r)
        if re.fullmatch(r"[a-z,']+", b) and re.search(r"[^aeiu]", b): base[b][r] += v   # syllables with a consonant (bare vowels are mostly Sumerian words)
    amb = [(b, c) for b, c in base.items() if len(c) > 1 and sorted(c.values())[-2] / sum(c.values()) >= 0.02]
    amb = sorted(amb, key=lambda bc: -sum(bc[1].values()))[:12]
    for j, (b, c) in enumerate(amb, 1):
        dflt = c.most_common(1)[0][0]
        HS.append(dict(family=fam, col=f'H{j}', syllable=b, usual=dflt, variants=', '.join(f'{k} {v}' for k, v in c.most_common(4)), share_usual=round(c[dflt] / sum(c.values()), 3)))
    rows_h = []
    for i in g.id:
        r = {'id': i, 'family': fam}
        for j, (b, c) in enumerate(amb, 1):
            dflt = c.most_common(1)[0][0]; n = sum(cnt[i].get(f'syl:{k}', 0) for k in c); r[f'H{j}'] = cnt[i].get(f'syl:{dflt}', 0) / n if n >= 2 else np.nan
        rows_h.append(r)
    HP.append(pd.DataFrame(rows_h))
pd.concat(HP).to_parquet(f'{OUT}/homophone_shares.parquet')
pd.DataFrame(HS).to_csv(f'{os.path.dirname(os.path.abspath(__file__))}/../../data/derived/turning/homophone_sets.csv', index=False)
print(pd.DataFrame(HS).to_string())
print(T.groupby(['family', 'source']).agg(n=('id', 'size'), med_signs=('n_signs', 'median'), logo=('logo_share', 'median'), nondef=('nondefault_share', 'median'), inv40=('inventory40', 'median'), cvc=('cvc_share', 'median')).round(3))
