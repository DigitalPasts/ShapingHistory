"""Match every work cited in the long draft (paper/article/draft_long_18dec/*.md) and the guide drafts
(paper/article/draft_guides/bib_zotero_check.csv) against ShG's LIVE Zotero library (Web API), not the March export.

Needs: Zotero API access (ZOTERO_USER_ID; the key header is injected by the cloud proxy, or set ZOTERO_API_KEY).
Cache: $SH_WORK/zotero_items.json (re-fetched if absent or SH_ZOTERO_REFRESH=1).
Output: paper/article/draft_long_18dec/zotero_live_check.csv
Match order: DOI, then 'Citation Key:' line in Extra, then normalised title + year, then normalised long title alone."""
import re, os, json, glob, time, unicodedata, requests, pandas as pd
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); P = f'{ROOT}/paper'
L = f'{P}/article/draft_long_18dec'; G = f'{P}/article/draft_guides'
WORK = os.environ.get('SH_WORK', '/home/user/work'); os.makedirs(WORK, exist_ok=True)
UID = os.environ.get('ZOTERO_USER_ID', '6455883'); KEY = os.environ.get('ZOTERO_API_KEY', 'dummy')
def load(p):
    """Brace-aware BibTeX reader (as in script 126), also keeping the entry type."""
    s = open(p, encoding='utf-8', errors='replace').read(); out = []
    for m in re.finditer(r'@(\w+)\s*\{\s*([^,\s]+)\s*,', s):
        if m.group(1).lower() in ('comment', 'string', 'preamble'): continue
        i, depth = m.end(), 1
        while i < len(s) and depth: depth += {'{': 1, '}': -1}.get(s[i], 0); i += 1
        body = s[m.end():i - 1]; e = {'ID': m.group(2), 'ENTRYTYPE': m.group(1).lower()}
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
def norm(t):
    """Fold LaTeX accents and Unicode diacritics to ASCII, keep letters and digits only (first 60)."""
    t = re.sub(r'\\[a-zA-Z]+\s*|[{}\\`\'"^~=.]', '', t or '')
    t = unicodedata.normalize('NFKD', t).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]', '', t)[:60]

def fetch():
    S = requests.Session(); S.headers.update({'Authorization': f'Bearer {KEY}', 'Zotero-API-Version': '3'})
    out, start = [], 0
    while True:
        r = S.get(f'https://api.zotero.org/users/{UID}/items', params=dict(limit=100, start=start, format='json')); r.raise_for_status()
        d = r.json(); out += d
        if len(d) < 100: return out
        start += 100; time.sleep(0.3)
cache = f'{WORK}/zotero_items.json'
if os.environ.get('SH_ZOTERO_REFRESH') or not os.path.exists(cache): json.dump(fetch(), open(cache, 'w'))
Z = [i['data'] for i in json.load(open(cache)) if i['data']['itemType'] not in ('note', 'attachment', 'annotation')]
def zyear(d): m = re.search(r'\d{4}', d.get('date', '')); return m.group(0) if m else ''
zdoi, zck, zt, zt0, zt30 = {}, {}, {}, {}, {}
for d in Z:
    doi = (d.get('DOI') or '').lower().strip()
    if not doi: m = re.search(r'DOI:\s*(\S+)', d.get('extra', '')); doi = m.group(1).lower() if m else ''
    if doi: zdoi.setdefault(doi, d['key'])
    m = re.search(r'Citation Key:\s*(\S+)', d.get('extra', ''))
    if m: zck.setdefault(m.group(1), d['key'])
    t = norm(d.get('title')); zt.setdefault((t, zyear(d)), d['key']); zt0.setdefault(t, d['key']); zt30.setdefault((t[:30], zyear(d)), d['key'])

# bib entries, in the long draft's priority order, then any other bib in paper/
bsrc = open(f'{L}/build_draft.py').read()
order = [b.replace("{P}", P).replace("{H}", L) for b in re.findall(r"f'(\{[PH]\}/[^']+\.bib)'", bsrc)]
order += sorted(set(glob.glob(f'{P}/**/*.bib', recursive=True)) - set(order))
E = {}
for b in order:
    if os.path.exists(b):
        for e in load(b): E.setdefault(e['ID'], (e, os.path.relpath(b, P)))

used = {}
for f in sorted(glob.glob(f'{L}/*.md')):
    for k in re.findall(r'(?<![\w.])@([A-Za-z][\w:-]*\w)', open(f).read()): used.setdefault(k, set()).add('long:' + os.path.basename(f))
for _, r in pd.read_csv(f'{G}/bib_zotero_check.csv').iterrows():
    used.setdefault(r.key, set()).update('guides:' + x for x in str(r.files).split(';'))
rows = []
for k, fs in sorted(used.items()):
    if k.startswith(('fig-', 'tbl-', 'sec-', 'eq-')): continue
    e, b = E.get(k, ({}, ''))
    doi = e.get('doi', '').lower().strip(); t = norm(e.get('title')); y = e.get('year', e.get('date', ''))[:4]
    m, how = None, ''
    for cand, h in [(zdoi.get(doi) if doi else None, 'DOI'), (zck.get(k), 'citation key'),
                    (zt.get((t, y)) if t else None, 'title+year'), (zt0.get(t) if len(t) > 25 else None, 'title'), (zt30.get((t[:30], y)) if len(t) >= 30 else None, 'title start+year')]:
        if cand: m, how = cand, h; break
    rows.append(dict(key=k, in_zotero=bool(m), zotero_item=m or '', matched_by=how, bib=b, entrytype=e.get('ENTRYTYPE', ''),
                     title=re.sub(r'[{}]', '', e.get('title', ''))[:120], year=y, doi=doi, cited_in=';'.join(sorted(fs))))
R = pd.DataFrame(rows); R.to_csv(f'{L}/zotero_live_check.csv', index=False)
print(len(R), 'works;', R.in_zotero.sum(), 'in live Zotero;', (~R.in_zotero).sum(), 'missing;', (R.bib == '').sum(), 'without bib entry')
print(R.matched_by.value_counts().to_string())
