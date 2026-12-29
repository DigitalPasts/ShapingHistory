"""Paths and shared helpers for the shape-topics experiment (started 28 Dec 2026).
Every script reads inputs from PKG (the clean data package of 22 Dec 2026) and DL (raw downloads),
writes data to WORK and check figures to FIG. Set the env vars to move them."""
import os, json, hashlib, time, sys
import numpy as np, pandas as pd
PKG  = os.environ.get('ST_PKG', '/mnt/project-files/ShapingHistory_package/02_data')
PKGR = os.path.dirname(PKG)
DL   = os.environ.get('ST_DL', '/home/user/dl')
WORK = os.environ.get('ST_WORK', '/home/user/st_work')
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FIG  = os.environ.get('ST_FIG', os.path.join(ROOT, 'figures'))
RES  = os.environ.get('ST_RES', os.path.join(ROOT, 'results'))   # small, public, aggregated outputs
for d in (WORK, FIG, RES): os.makedirs(d, exist_ok=True)
SEED = 20261228
VAE = [f'X{i}' for i in range(1, 13)]
GEOM = ['hw', 'rect', 'solidity', 'circ', 'corner_fill', 'taper', 'side_bulge', 'end_bulge',
        'thick_side', 'thick_end', 'rev_obv', 'rev_corner_fill']

class CheckFailed(AssertionError): pass
_LOG = []
def check(cond, msg, **info):
    """Hard stop: raise if cond is false; every check is logged to WORK/checks_<script>.jsonl."""
    rec = dict(script=os.path.basename(sys.argv[0]), ok=bool(cond), msg=msg, **{k: (v if isinstance(v, (int, float, str, bool, type(None))) else str(v)) for k, v in info.items()})
    _LOG.append(rec)
    with open(os.path.join(WORK, f"checks_{os.path.basename(sys.argv[0]).replace('.py','')}.jsonl"), 'a') as f:
        f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    print(('  ok   ' if cond else '  FAIL ') + msg + (f'  {info}' if info else ''), flush=True)
    if not cond: raise CheckFailed(msg)

def reset_checks():
    p = os.path.join(WORK, f"checks_{os.path.basename(sys.argv[0]).replace('.py','')}.jsonl")
    if os.path.exists(p): os.remove(p)

def md5(path, n=1 << 20):
    h = hashlib.md5()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(n), b''): h.update(b)
    return h.hexdigest()

def manifest(name, **kw):
    """Record inputs/outputs of a step (path, md5, rows) in WORK/manifest.json."""
    p = os.path.join(WORK, 'manifest.json'); m = json.load(open(p)) if os.path.exists(p) else {}
    m[name] = dict(time=time.strftime('%Y-%m-%d %H:%M:%S'), **kw); json.dump(m, open(p, 'w'), indent=1, ensure_ascii=False)

# ---- routing of texts to BabyLemmatizer pretrained models (Sahala; HF asahala/BabyLemmatizer-*) ----
SUX_LIT_GENRES = {'Literary', 'Lexical', 'Prayer', 'Wisdom or proverb', 'Official or display', 'Liturgy', 'Ritual',
                  'Incantation', 'Hymn', 'Royal/Monumental', 'Scientific', 'Divination', 'Medical'}
def bl_model(period, lang, genre):
    """Choose the pretrained model for one text. None = no suitable model (proto-cuneiform, Elamite, Hittite...)."""
    p = period if isinstance(period, str) else ''; l = lang.strip('_ ').lower() if isinstance(lang, str) else ''
    if l.startswith('qpc') or l.startswith('qpe') or l in ('elx', 'hit', 'xhu', 'urartian', 'qcu'): return None
    if l.startswith('sux') or l == 'qeb' or (l == '' and p in ('Ur III', 'ED IIIa', 'ED IIIb', 'Lagash II', 'ED I-II', 'Ebla')):
        return 'sumerian-lit' if genre in SUX_LIT_GENRES else 'sumerian-adm'
    if p == 'Neo-Assyrian': return 'neo-assyrian'
    if p == 'Middle Assyrian': return 'middle-assyrian'
    if p in ('Neo-Babylonian', 'Achaemenid', 'Hellenistic', 'Early Neo-Babylonian', 'Neo-Elamite'): return 'babylonian-1st'
    if l.startswith('akk') or l == '' or p in ('Old Babylonian', 'Middle Babylonian', 'Old Assyrian', 'Early Old Babylonian', 'Old Akkadian', 'Middle Hittite', 'Middle Elamite'):
        return 'babylonian-2nd'
    return None

# categorical palette (fixed order, never cycled; dataviz skill default, validated for CVD on white)
PAL = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2', '#ec4647']
GREY = '#b0b0b0'
