"""Verify the bibliography entries that are not in ShG's Zotero export against Crossref: by DOI when the entry has
one, otherwise by a bibliographic query (title + first author + year). Records the Crossref title, authors, year,
container and DOI next to ours and flags disagreements. Books without a Crossref record are marked for manual
verification from the PDF or a library catalogue.
Input: paper/article/draft_guides/bib_zotero_check.csv (script 126), plus EXTRA (new citations of 18 Dec 2026).
Output: paper/article/draft_guides/refs_verification.csv"""
import os, re, time, json, urllib.request, urllib.parse, pandas as pd
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); H = f'{ROOT}/paper/article/draft_guides'
exec(open(f'{os.path.dirname(os.path.abspath(__file__))}/126_bib_vs_zotero.py').read().split('Z = load(')[0])  # load(), norm()
bibs = {}
for b in sorted(__import__('glob').glob(f'{ROOT}/paper/**/*.bib', recursive=True)):
    if b.endswith('Library300326.bib'): continue
    for e in load(b): bibs.setdefault(e['ID'], e)
C = pd.read_csv(f'{H}/bib_zotero_check.csv'); todo = C[C.status == 'NOT in Zotero'].key.tolist()
EXTRA = ['middekeConlinOldBabylonianShift2023', 'fietteDomaineRoyalHammurabi2018', 'brinkmanMSKH1976', 'sassmannshausenBaF212001',
         'simonsohnSpecificationCurve2020', 'cremaKandlerShennan2014', 'wagensonnerLarsaSchoolsPalaeographic2019']
todo += [k for k in EXTRA if k not in todo]
UA = {'User-Agent': 'refs-check/0.1 (research script)'}
def get(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r: return json.load(r)
    except Exception as ex: return {'error': str(ex)}
def surname(a): a = re.sub(r'[{}\\]', '', a or ''); return (a.split(' and ')[0].split(',')[0].split()[-1] if a else '').lower()
rows = []
for k in todo:
    e = bibs.get(k, {}); title = re.sub(r'[{}\\]', '', e.get('title', '')); au = e.get('author', e.get('editor', '')); yr = (e.get('year') or e.get('date', ''))[:4]
    doi = e.get('doi', '')
    if doi: r = get('https://api.crossref.org/works/' + urllib.parse.quote(doi)); it = r.get('message') if 'message' in r else None
    else:
        q = urllib.parse.urlencode({'query.bibliographic': f'{title} {surname(au)} {yr}', 'rows': 1})
        r = get('https://api.crossref.org/works?' + q); its = (r.get('message') or {}).get('items', []); it = its[0] if its else None
    ct = (it or {}).get('title', [''])[0] if it else ''; cy = ''
    if it:
        for f in ('published-print', 'published-online', 'issued'):
            if it.get(f, {}).get('date-parts'): cy = str(it[f]['date-parts'][0][0]); break
    ca = '; '.join(f"{a.get('family', '')}, {a.get('given', '')}" for a in (it or {}).get('author', [])[:4])
    tmatch = bool(ct) and (norm(ct)[:30] == norm(title)[:30] or norm(title)[:30] in norm(ct) or norm(ct)[:30] in norm(title))
    amatch = bool(ca) and surname(au) and surname(au) in ca.lower()
    st = 'verified (DOI)' if doi and tmatch else 'verified (Crossref match)' if tmatch and amatch and (not yr or yr == cy) else \
         'check: Crossref differs' if it else 'no Crossref record: verify from PDF/catalogue'
    rows.append(dict(key=k, ours_title=title[:120], ours_author=au[:80], ours_year=yr, ours_doi=doi, crossref_title=ct[:120],
                     crossref_authors=ca[:120], crossref_year=cy, crossref_doi=(it or {}).get('DOI', ''), crossref_container='; '.join((it or {}).get('container-title', []))[:80],
                     in_bib=bool(e), status=st if e else 'no bib entry yet'))
    time.sleep(0.3)
R = pd.DataFrame(rows); R.to_csv(f'{H}/refs_verification.csv', index=False); print(R.status.value_counts().to_string())
