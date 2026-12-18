"""Check every citation key used in the guide-based drafts (A, B, Methods, SI) against ShG's Zotero export
(paper/Library300326.bib). For keys not in the export, look for the same work in the export by DOI or by
normalised title + year. Output: paper/article/draft_guides/bib_zotero_check.csv"""
import re, glob, os, pandas as pd
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); P = f'{ROOT}/paper'; H = f'{P}/article/draft_guides'
src = open(f'{H}/build_guides.py').read()
BIBS = sorted(set(glob.glob(f'{P}/**/*.bib', recursive=True)))
def load(p):
    """Small brace-aware BibTeX reader (no external parser): returns dicts with ID and lower-case field names."""
    s = open(p, encoding='utf-8', errors='replace').read(); out = []
    for m in re.finditer(r'@(\w+)\s*\{\s*([^,\s]+)\s*,', s):
        if m.group(1).lower() in ('comment', 'string', 'preamble'): continue
        i, depth = m.end(), 1
        while i < len(s) and depth:
            depth += {'{': 1, '}': -1}.get(s[i], 0); i += 1
        body = s[m.end():i - 1]; e = {'ID': m.group(2)}
        for f in re.finditer(r'(\w+)\s*=\s*', body):
            j = f.end()
            if j < len(body) and body[j] == '{':
                d, k = 1, j + 1
                while k < len(body) and d: d += {'{': 1, '}': -1}.get(body[k], 0); k += 1
                e.setdefault(f.group(1).lower(), body[j + 1:k - 1])
            elif j < len(body) and body[j] == '"':
                k = body.find('"', j + 1); e.setdefault(f.group(1).lower(), body[j + 1:k])
        out.append(e)
    return out
def norm(t): return re.sub(r'[^a-z0-9]', '', re.sub(r'[{}\\]', '', (t or '').lower()))[:60]
Z = load(f'{P}/Library300326.bib'); zk = {e['ID']: e for e in Z}
zdoi = {e.get('doi', '').lower(): e['ID'] for e in Z if e.get('doi')}
zt = {(norm(e.get('title')), e.get('year', e.get('date', ''))[:4]): e['ID'] for e in Z}
zt0 = {norm(e.get('title')): e['ID'] for e in Z}
other = {}
for b in BIBS:
    if b.endswith('Library300326.bib'): continue
    for e in load(b): other.setdefault(e['ID'], (e, os.path.relpath(b, P)))
used = {}
for f in ['A_main.md', 'B_main.md', 'methods.md', '_si.md']:
    if os.path.exists(f'{H}/{f}'):
        for k in re.findall(r'(?<![\w.])@([A-Za-z][\w:-]*\w)', open(f'{H}/{f}').read()): used.setdefault(k, set()).add(f)
rows = []
for k, fs in sorted(used.items()):
    if k.startswith(('fig-', 'tbl-', 'sec-', 'eq-')): continue
    if k in zk: rows.append(dict(key=k, status='in Zotero (same key)', zotero_key=k, source_bib='Library300326.bib', title=zk[k].get('title', '')[:90], files=';'.join(sorted(fs)))); continue
    e, b = other.get(k, ({}, ''))
    m = zdoi.get(e.get('doi', '').lower()) if e.get('doi') else None
    m = m or zt.get((norm(e.get('title')), e.get('year', e.get('date', ''))[:4])) or (zt0.get(norm(e.get('title'))) if len(norm(e.get('title'))) > 25 else None)
    st = 'in Zotero (other key)' if m else ('NOT in Zotero' if e else 'NO bib entry anywhere')
    rows.append(dict(key=k, status=st, zotero_key=m or '', source_bib=b, title=e.get('title', '')[:90], year=e.get('year', ''), doi=e.get('doi', ''), files=';'.join(sorted(fs))))
R = pd.DataFrame(rows); R.to_csv(f'{H}/bib_zotero_check.csv', index=False)
print(R.status.value_counts().to_string())
