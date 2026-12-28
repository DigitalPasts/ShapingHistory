"""ATF (CDLI ASCII or Unicode) -> BabyLemmatizer word forms, using BabyLemmatizer's own normaliser (txt2conllu.normalize:
sz->š, s,->ṣ, t,->ṭ, determinatives lower case, h unified, index digits -> subscripts)."""
import re, sys, os
BL = os.environ.get('ST_BL', '/home/user/BabyLemmatizer'); sys.path.insert(0, BL)
_cwd = os.getcwd(); os.chdir(BL)
import txt2conllu, preprocessing as PP
os.chdir(_cwd)
DAM = re.compile(r"[\[\]⸢⸣#!?*<>]")
def balance(w):
    """Drop braces when they do not pair up (BabyLemmatizer crashes on '{d' etc.)."""
    if w.count('{') != w.count('}') or re.search(r'\{\}|\}[^{]*\}|\{[^}]*\{', w): w = w.replace('{', '').replace('}', '')
    return w.strip('-.:')
def to_bl(w, logo=False):
    w = balance(DAM.sub('', w))
    if not w: return ''
    if logo: w = w.upper().replace('-', '.').replace('SZ', 'Š').replace('S,', 'Ṣ').replace('T,', 'Ṭ')
    w = re.sub(r'\{([^}]*)\}', lambda m: '{' + m.group(1).lower() + '}', w)
    try:
        w = balance(txt2conllu.normalize(w))
        PP.lowercase_determinatives(w); PP.unify_h(w); PP.subscribe_indices(w)   # what BabyLemmatizer itself will do
        return w
    except Exception:
        return ''
def words(atf_line):
    """Split an ATF line into words; Akkadian logograms written _..._ in CDLI ATF become upper case (KU₃.BABBAR)."""
    s = re.sub(r'\(\$.*?\$\)|\$[^$]*\$|<<.*?>>|\(#.*?#\)', ' ', atf_line)
    out = []; logo = False
    for w in s.split():
        if re.fullmatch(r'\[?\.\.\.\]?|…', w): out.append('x'); continue
        # a word can open and/or close a logogram stretch, possibly mid-word (_ku3-babbar_-szu)
        parts = re.split(r'(_)', w); buf = ''
        for p in parts:
            if p == '_': logo = not logo; continue
            if p: buf += to_bl(p, logo)
        if buf: out.append(buf)
    return out
def is_date_line(ws):
    """Year / month / day formula lines (left out of topic features: year names change every year)."""
    if not ws: return False
    f = ws[0].lower()
    return f in ('mu', 'iti', 'itid', 'u₄', 'ud') or f.startswith('{iti}') or f.startswith('iti') or f == 'mu-us₂-sa₂'
