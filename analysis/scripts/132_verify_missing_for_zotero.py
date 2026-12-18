"""Verify, from an external record, each cited work that script 131 found missing from ShG's live Zotero library.
Sources tried in order: DOI record (Crossref; DataCite for Zenodo/arXiv DOIs), Crossref bibliographic search
(accepted only if normalised title, first-author surname and year all agree), Open Library (books; title= and author=).
Writes the source record next to our bib fields so differences are visible.
Input: paper/article/draft_long_18dec/zotero_live_check.csv (script 131) + the bib files.
Output: paper/article/draft_long_18dec/zotero_missing_verification.csv and $SH_WORK/zotero_missing_records.json"""
import re, os, json, time, glob, unicodedata, requests, pandas as pd
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); P = f'{ROOT}/paper'; L = f'{P}/article/draft_long_18dec'
WORK = os.environ.get('SH_WORK', '/home/user/work')
ns = {}; exec(open(f'{ROOT}/analysis/scripts/131_zotero_live_check.py').read().split('def fetch')[0].replace('__file__', repr(__file__)), ns)
load = ns['load']
S = requests.Session(); S.headers['User-Agent'] = 'ShapingHistory-citation-check/1.0 (research script)'

def plain(s):
    s = re.sub(r'\\[a-zA-Z]+\s*|[{}\\`\'"^~=.]', '', s or ''); return unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
def nt(s): return re.sub(r'[^a-z0-9]', '', plain(s))
def surname(a): a = (a or '').split(' and ')[0]; return nt(a.split(',')[0] if ',' in a else a.split()[-1] if a.split() else '')
def get(url, **kw):
    for i in range(4):
        try:
            r = S.get(url, timeout=30, **kw)
            if r.status_code == 429: time.sleep(3 * (i + 1)); continue
            return r
        except requests.RequestException: time.sleep(2)
    return None

def crossref_doi(doi):
    r = get(f'https://api.crossref.org/works/{doi}'); time.sleep(1)
    if not r or r.status_code != 200: return None
    m = r.json()['message']
    return dict(source=f'Crossref DOI {doi}', title=' '.join(m.get('title', [''])) + ((': ' + m['subtitle'][0]) if m.get('subtitle') else ''),
                authors=[(c.get('family', c.get('name', '')), c.get('given', '')) for c in m.get('author', [])],
                editors=[(c.get('family', ''), c.get('given', '')) for c in m.get('editor', [])],
                year=str((m.get('issued', {}).get('date-parts') or [[None]])[0][0] or ''), container=' '.join(m.get('container-title', [''])),
                volume=m.get('volume', ''), issue=m.get('issue', ''), pages=m.get('page', ''), publisher=m.get('publisher', ''),
                doi=m.get('DOI', ''), isbn=';'.join(m.get('ISBN', [])), type=m.get('type', ''))
def datacite(doi):
    r = get(f'https://api.datacite.org/dois/{doi}')
    if not r or r.status_code != 200: return None
    a = r.json()['data']['attributes']
    return dict(source=f'DataCite DOI {doi}', title=a['titles'][0]['title'], authors=[(c.get('familyName', c.get('name', '')), c.get('givenName', '')) for c in a.get('creators', [])],
                editors=[], year=str(a.get('publicationYear', '')), container='', volume='', issue='', pages='', publisher=a.get('publisher', '') if isinstance(a.get('publisher'), str) else a.get('publisher', {}).get('name', ''),
                doi=a['doi'], isbn='', type=a.get('types', {}).get('resourceTypeGeneral', ''))
def crossref_search(e):
    r = get('https://api.crossref.org/works', params={'query.bibliographic': plain(e.get('title'))[:200], 'query.author': plain(e.get('author', e.get('editor', '')).split(' and ')[0]), 'rows': 5}); time.sleep(1)
    if not r or r.status_code != 200: return None
    for m in r.json()['message']['items']:
        t = nt(' '.join(m.get('title', ['']))); ours = nt(e.get('title'))
        fam = nt((m.get('author') or m.get('editor') or [{}])[0].get('family', ''))
        yr = str((m.get('issued', {}).get('date-parts') or [[None]])[0][0] or '')
        if t and (ours.startswith(t[:40]) or t.startswith(ours[:40])) and fam == surname(e.get('author', e.get('editor', ''))) and (not e.get('year') or yr == e['year']):
            return crossref_doi(m['DOI'])
    return None
def openlibrary(e):
    r = get('https://openlibrary.org/search.json', params={'title': plain(e.get('title')).split(':')[0][:80], 'author': surname(e.get('author', e.get('editor', ''))), 'limit': 5})
    if not r or r.status_code != 200: return None
    for d in r.json().get('docs', []):
        if nt(d.get('title', ''))[:30] == nt(e.get('title'))[:30] and (not e.get('year') or e['year'] in [str(y) for y in d.get('publish_year', [])]):
            return dict(source=f"Open Library {d.get('key')}", title=d.get('title', '') + (': ' + d['subtitle'] if d.get('subtitle') else ''),
                        authors=[(n.split()[-1], ' '.join(n.split()[:-1])) for n in d.get('author_name', [])], editors=[],
                        year=e.get('year') or str(d.get('first_publish_year', '')), container='', volume='', issue='', pages='',
                        publisher=';'.join(d.get('publisher', [])[:3]), doi='', isbn=';'.join(d.get('isbn', [])[:2]), type='book')
    return None

E = {}
for b in sorted(glob.glob(f'{P}/**/*.bib', recursive=True)):
    for e in load(b): E.setdefault(e['ID'], e)
bsrc = open(f'{L}/build_draft.py').read()
for b in reversed([b.replace('{P}', P).replace('{H}', L) for b in re.findall(r"f'(\{[PH]\}/[^']+\.bib)'", bsrc)]):  # long-draft priority wins
    if os.path.exists(b):
        for e in load(b): E[e['ID']] = e
R = pd.read_csv(f'{L}/zotero_live_check.csv', keep_default_na=False); R = R[R.in_zotero.astype(str) == 'False']
recs, rows = {}, []
for k in R.key:
    e = E[k]; doi = e.get('doi', '').strip(); rec = None
    if doi: rec = datacite(doi) if doi.startswith(('10.5281', '10.48550')) else crossref_doi(doi)
    if not rec and e.get('eprint') and 'arxiv' in e.get('archiveprefix', '').lower(): rec = datacite(f"10.48550/arXiv.{e['eprint']}")
    if not rec: rec = crossref_search(e)
    if not rec and e['ENTRYTYPE'] in ('book',): rec = openlibrary(e)
    recs[k] = dict(bib=e, record=rec)
    diffs = []
    if rec:
        if nt(rec['title'])[:40] != nt(e.get('title'))[:40]: diffs.append('title')
        if e.get('year') and rec['year'] and rec['year'] != e['year']: diffs.append(f"year {e['year']}->{rec['year']}")
        if rec['authors'] and surname(e.get('author', '')) and nt(rec['authors'][0][0]) != surname(e.get('author', '')): diffs.append('first author')
        bp = re.sub(r'-+', '-', e.get('pages', ''));
        if rec['pages'] and bp and rec['pages'] != bp: diffs.append(f"pages {bp}->{rec['pages']}")
    rows.append(dict(key=k, entrytype=e['ENTRYTYPE'], bib_title=plain(e.get('title'))[:90], bib_year=e.get('year', ''), bib_note=e.get('note', '')[:120],
                     source=rec['source'] if rec else '', src_title=(rec or {}).get('title', '')[:90], src_year=(rec or {}).get('year', ''),
                     src_authors='; '.join(f'{a} {b}' for a, b in (rec or {}).get('authors', []))[:120], src_container=(rec or {}).get('container', ''),
                     differences=', '.join(diffs)))
    print(k, '|', rows[-1]['source'] or 'NO RECORD', '|', rows[-1]['differences'])
json.dump(recs, open(f'{WORK}/zotero_missing_records.json', 'w'), ensure_ascii=False, indent=1)
pd.DataFrame(rows).to_csv(f'{L}/zotero_missing_verification.csv', index=False)
