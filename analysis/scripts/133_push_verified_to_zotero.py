"""File the verified works cited in the Shaping History drafts into ShG's Zotero library, collection "Shaping History"
(under "library", key 6DY443NF). Never edits fields of existing items: an existing item only gains the collection.
New items get the tag "Shaping History verified" and a child note saying how they were verified.

Inputs: zotero_live_check.csv (script 131), $SH_WORK/zotero_missing_records.json (script 132), and the curated
records below (each checked by hand against the named source on 18 Dec 2026).
Before each create, the live library is searched by DOI and by title (q, qmode=titleCreatorYear) to avoid duplicates.
Output: paper/article/draft_long_18dec/zotero_push_log.csv. Dry run unless SH_ZOTERO_WRITE=1."""
import os, re, json, time, requests, pandas as pd
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); L = f'{ROOT}/paper/article/draft_long_18dec'
WORK = os.environ.get('SH_WORK', '/home/user/work'); UID = os.environ.get('ZOTERO_USER_ID', '6455883')
WRITE = os.environ.get('SH_ZOTERO_WRITE') == '1'; TAG = 'Shaping History verified'; PARENT = '6DY443NF'; DATE = '2026-12-18'
API = f'https://api.zotero.org/users/{UID}'
S = requests.Session(); S.headers.update({'Authorization': f"Bearer {os.environ.get('ZOTERO_API_KEY', 'dummy')}", 'Zotero-API-Version': '3'})

def call(method, url, **kw):
    for i in range(5):
        r = S.request(method, url, timeout=60, **kw)
        if r.status_code in (429, 503) or 'Backoff' in r.headers:
            time.sleep(int(r.headers.get('Retry-After', r.headers.get('Backoff', 5))));
            if r.status_code in (429, 503): continue
        return r
    r.raise_for_status()

def A(*names, kind='author'):
    """'Last, First' strings -> Zotero creators."""
    out = []
    for n in names:
        if ',' in n: last, first = [x.strip() for x in n.split(',', 1)]; out.append(dict(creatorType=kind, lastName=last, firstName=first))
        else: out.append(dict(creatorType=kind, name=n))
    return out

# ---- curated records (source checked by hand, 18 Dec 2026) --------------------------------------------------------
# key: (zotero data, status, checked against, note on differences from the paper's bib)
OAH = A('Radner, Karen', 'Moeller, Nadine', 'Potts, D. T.', kind='editor')
CUR = {
 'bozzoloOrnatoHistoireLivreManuscrit1980': (dict(itemType='book', title='Pour une histoire du livre manuscrit au Moyen Âge: trois essais de codicologie quantitative', creators=A('Bozzolo, Carla', 'Ornato, Ezio'), date='1980', publisher='Éditions du CNRS', place='Paris'),
     'OK', 'Open Library OL6130242W (title, 1980, Éditions du CNRS, Paris)', ''),
 'brinkmanMaterialsStudiesKassite1976': (dict(itemType='book', title='Materials and Studies for Kassite History, Vol. I: A Catalogue of Cuneiform Sources Pertaining to Specific Monarchs of the Kassite Dynasty', creators=A('Brinkman, J. A.'), date='1976', publisher='The Oriental Institute of the University of Chicago', place='Chicago'),
     'OK', 'title page of the OI PDF (Dropbox /Pdf Articles/B/Brinkman/mskh1.pdf), checked 18 Dec 2026', ''),
 'cdliContributors2024': (dict(itemType='webpage', title='Cuneiform Digital Library Initiative (CDLI)', creators=A('CDLI contributors'), url='https://cdli.mpiwg-berlin.mpg.de', websiteTitle='CDLI'),
     'OK', 'live site https://cdli.mpiwg-berlin.mpg.de (HTTP 200)', 'website; the paper cites the 2024 data export'),
 'clanchyMemoryWrittenRecord1979': (dict(itemType='book', title='From Memory to Written Record: England 1066-1307', creators=A('Clanchy, M. T.'), date='1979', publisher='Edward Arnold', place='London'),
     'OK', 'Open Library OL2710291W (1979, Edward Arnold, London)', ''),
 'costinCraftSpecialization1991': (dict(itemType='bookSection', title='Craft Specialization: Issues in Defining, Documenting, and Explaining the Organization of Production', creators=A('Costin, Cathy Lynne') + A('Schiffer, Michael B.', kind='editor'), bookTitle='Archaeological Method and Theory', volume='3', date='1991', pages='1-56', publisher='University of Arizona Press', place='Tucson'),
     'MISMATCH', 'ISEA ArchaeoBib record 25800', 'Archaeological Method and Theory 3 is an edited annual (ed. M. B. Schiffer, Univ. of Arizona Press), so this is a book chapter, not a journal article as in the bib'),
 'englundCDLIPeriodisation2016': (dict(itemType='dataset', title='Cuneiform Digital Library Initiative (CDLI) period authority', creators=A('Englund, Robert K.', 'Dahl, Jacob L.', 'Lafont, Bertrand'), date='2016', repository='PeriodO', url='http://n2t.net/ark:/99152/p07ffbf'),
     'OK', 'PeriodO authority record https://data.perio.do/7ffbf.json (creators Englund, Dahl, Lafont; 2016)', 'PeriodO gives the title as "Cuneiform Digital Library Initiative (CDLI)"'),
 'gelbAllegedTempleState1969': (dict(itemType='bookSection', title='On the Alleged Temple and State Economies in Ancient Mesopotamia', creators=A('Gelb, Ignace J.'), bookTitle='Studi in onore di Edoardo Volterra', volume='6', date='1969', pages='137-154', publisher='Giuffrè', place='Milan'),
     'PARTLY VERIFIED', 'KEIBI KEI00085097 and DAI Zenon 000307593 (title, vol. 6, 1969, pp. 137-154)', 'publisher and place (Giuffrè, Milan) not shown in either catalogue record'),
 'georgeGeometryEarlyQuranic2010': (dict(itemType='journalArticle', title="The Geometry of Early Qur'anic Manuscripts", creators=A('George, Alain'), publicationTitle="Journal of Qur'anic Studies", volume='9', issue='1', date='2007', pages='78-110', DOI='10.3366/jqs.2007.9.1.78'),
     'MISMATCH', 'Crossref DOI 10.3366/jqs.2007.9.1.78', 'bib has year 2010, pages 1-2 and DOI 10.3366/jqs.2010.0104, which belongs to an article by J. J. Elias; correct is 2007, JQS 9(1), 78-110'),
 'gordinMattersGenreStyle2025': (dict(itemType='bookSection', title='Matters of Genre, Style and Orthography: Hittite Scribal Habits through the Stylometric Lens', creators=A('Gordin, Shai', 'Yavasan, Emma', 'Romach, Avital') + A('Görke, Susanne', 'Kryszeń, Adam', 'Müller, Gerfrid G. W.', 'Steitler, Charles W.', kind='editor'),
          bookTitle='The Tablets and Their Scribes: The Palaeography of Hittite Cuneiform and Writing Practices in Hittite Anatolia', series='Studien zu den Boğazköy-Texten', seriesNumber='73', date='2025', pages='107-124', publisher='Harrassowitz', place='Wiesbaden', ISBN='978-3-447-12382-2'),
     'PARTLY VERIFIED', 'publisher front matter and table of contents (media.hugendubel.de cover scan PDF)', 'chapter starts p. 107 and the next starts p. 125, so the end page (123 in the bib) is not confirmed; the bib omits the fourth editor, Charles W. Steitler, and the subtitle'),
 'hernaizStudiesLinguisticOrthographic2020': (dict(itemType='book', title='Studies on Linguistic and Orthographic Variation in Old Babylonian Letters', creators=A('Hernáiz, Rodrigo'), series='Alter Orient und Altes Testament', seriesNumber='465', date='2020', publisher='Ugarit-Verlag', place='Münster', ISBN='978-3-86835-309-9'),
     'OK', 'Open Library OL25146819W (Ugarit-Verlag 2020) and the earlier check of the thesis PDF (hdl 2445/180370)', ''),
 'herreroHaftTepeChoix1990': (None, 'OK', '', ''),  # from Crossref record
 'metEA15': (dict(itemType='artwork', title='Amarna letter: Royal Letter from Ashur-uballit, the king of Assyria, to the king of Egypt', creators=A('The Metropolitan Museum of Art'), date='ca. 1347-1330 BCE', archive='The Metropolitan Museum of Art', archiveLocation='24.2.11', url='https://www.metmuseum.org/art/collection/search/544695', rights='Public domain (CC0)'),
     'MISMATCH', 'Met Collection API object 544695', 'the museum title is "Amarna letter: Royal Letter from Ashur-uballit, the king of Assyria, to the king of Egypt" (acc. 24.2.11), not the title in the bib'),
 'monsonFiscalRegimesPolitical2015': (dict(itemType='book', title='Fiscal Regimes and the Political Economy of Premodern States', creators=A('Monson, Andrew', 'Scheidel, Walter', kind='editor'), date='2015', publisher='Cambridge University Press', place='Cambridge', DOI='10.1017/CBO9781316105436'),
     'MISMATCH', 'Crossref chapter records 10.1017/cbo9781316105436.001 (Monson and Scheidel, "Studying fiscal regimes")', 'bib DOI 10.1017/CBO9781316106020 resolves to a different book (Denon, Travels in Upper and Lower Egypt); the book DOI is 10.1017/CBO9781316105436'),
 'oquabDINOv2LearningRobust2023': (dict(itemType='journalArticle', title='DINOv2: Learning Robust Visual Features without Supervision', publicationTitle='Transactions on Machine Learning Research', date='2024', url='https://openreview.net/forum?id=a68SUt6zFt',
          creators=A('Oquab, Maxime', 'Darcet, Timothée', 'Moutakanni, Théo', 'Vo, Huy V.', 'Szafraniec, Marc', 'Khalidov, Vasil', 'Fernandez, Pierre', 'Haziza, Daniel', 'Massa, Francisco', 'El-Nouby, Alaaeldin', 'Assran, Mido', 'Ballas, Nicolas', 'Galuba, Wojciech', 'Howes, Russell', 'Huang, Po-Yao', 'Li, Shang-Wen', 'Misra, Ishan', 'Rabbat, Michael', 'Sharma, Vasu', 'Synnaeve, Gabriel', 'Xu, Hu', 'Jegou, Hervé', 'Mairal, Julien', 'Labatut, Patrick', 'Joulin, Armand', 'Bojanowski, Piotr')),
     'OK', 'ML Anthology record tmlr/2024/oquab2024tmlr-dinov2 (OpenReview a68SUt6zFt)', 'bib key says 2023 (arXiv); published TMLR 2024'),
 'pedersenArchivesLibrariesCity1985': (dict(itemType='book', title='Archives and Libraries in the City of Assur: A Survey of the Material from the German Excavations, Part I', creators=A('Pedersén, Olof'), series='Studia Semitica Upsaliensia', seriesNumber='6', date='1985', publisher='Almqvist & Wiksell', place='Uppsala', ISBN='91-554-1743-4'),
     'OK', 'Open Library OL13564285W (1985, Uppsala, Almqvist & Wiksell, ISBN 9155417434)', ''),
 'robertsonRedistributiveEconomiesAncient1981': (dict(itemType='thesis', title='Redistributive Economies in Ancient Mesopotamian Society: A Case Study from Isin-Larsa Period Nippur', creators=A('Robertson, John F.'), date='1981', thesisType='PhD dissertation', numPages='xiii, 422 leaves'),
     'PARTLY VERIFIED', 'Texas A&M library catalogue record in00000909285; KEIBI KEI00065892', 'the catalogue does not name the university'),
 'sarriMaterialAspectsLetter2018': (dict(itemType='book', title='Material Aspects of Letter Writing in the Graeco-Roman World: 500 BC - AD 300', creators=A('Sarri, Antonia'), series='Materiale Textkulturen', seriesNumber='12', date='2017', publisher='De Gruyter', place='Berlin', ISBN='9783110426953', DOI='10.1515/9783110426953'),
     'MISMATCH', 'Crossref DOI 10.1515/9783110426953', 'Crossref dates it 2017 (print 20 Nov 2017); the bib has 2018. Series number taken from the De Gruyter listing, not yet seen on the title page'),
 'schrakampUrukaginaUndGeschichte2015': (dict(itemType='bookSection', title='Urukagina und die Geschichte von Lagaš am Ende der präsargonischen Zeit', creators=A('Schrakamp, Ingo') + A('Dittmann, Reinhard', 'Selz, Gebhard J.', kind='editor'), bookTitle="It's a Long Way to a Historiography of the Early Dynastic Period(s)", series='Altertumskunde des Vorderen Orients', seriesNumber='15', date='2015', pages='303-386', publisher='Ugarit-Verlag', place='Münster'),
     'OK', 'KEIBI KEI00128517 (AVO 15, 2015, pp. 303-386)', 'KEIBI lists only Dittmann as editor'),
}
# Crossref/DataCite-backed items: (status, note)
CR = {
 'arnoldTiltonDistantViewing2019': ('OK', ''), 'blackmanStandardizationHypothesisCeramic1993': ('OK', ''), 'cameronGelbachMillerBootstrap2008': ('OK', ''),
 'capocciaKelemenCriticalJunctures2007': ('OK', ''), 'cocquerillatApercusPhoeniciculture1967': ('OK', 'cited via Fiette 2018, p. 265 n.'),
 'deridderATMAPDataset2026': ('OK', ''), 'deridderArchivalTextsMiddle2026': ('OK', ''),
 'fosterNewLookSumerian1981': ('OK', 'Crossref gives issue 1, the bib issue 3; pages 225-241 agree'), 'goldenShawPeriodO2016': ('OK', ''),
 'herreroHaftTepeChoix1990': ('OK', 'DOI 10.2143/ia.25.0.2002138 found by search'), 'kestemontArtificialPaleography2017': ('OK', ''),
 'kingmaVAE2013': ('OK', 'arXiv 1312.6114 (DataCite)'), 'klammPhotographicPracticesMuseum2022': ('OK', ''),
 'mandellCanaaniteScribalCreativity2026': ('OK', ''), 'mannAutonomousPowerState1984': ('OK', ''),
 'mannSourcesSocialPower1986': ('OK', 'DOI 10.1017/CBO9780511570896 found by search'), 'phipsonPermutationPvaluesShould2010': ('OK', ''),
 'pierson2004politics': ('OK', ''), 'riceEvolutionSpecializedPottery1981': ('OK', 'DOI 10.1086/202661 found by search'),
 'schrakampReevaluatingReformsUrukagina2025': ('OK', 'the bib omits the subtitle'), 'stevensonIntroductionMuseumArchaeology2022': ('OK', 'Crossref title "Introduction: Museum Archaeology"'),
 'turchinSeshatGlobalHistory2015': ('OK', 'Crossref has no pages; 77-107 from the bib'), 'webbReworkingWildBootstrap2023': ('OK', ''),
 'yoffeeMythsArchaicState2005': ('OK', ''),
}
EXTRA_DOI = {'herreroHaftTepeChoix1990': '10.2143/ia.25.0.2002138', 'mannSourcesSocialPower1986': '10.1017/cbo9780511570896', 'riceEvolutionSpecializedPottery1981': '10.1086/202661'}
PAGES = {'turchinSeshatGlobalHistory2015': '77-107'}
# Works found in Zotero by author + year after script 131 (title in the bib differs): key -> Zotero item
MANUAL_MATCH = {'chenDistributionShift2024': '4IZ6DC9B', 'garfinkleKingdomUr2022': 'GQQIHQQ2', 'jursaNeoBabylonianEmpire2023': 'G6YM5PMX',
                'mabillonDeReDiplomatica1681': 'P4PQG6BS', 'moranAmarnaLetters1992': 'DHAPNBMF', 'paulusKassiteBabylonia2022': 'P9WGGMI4',
                'veldhuisLevelsLiteracy2011': 'KJG98JQ5'}

def crossref_item(doi):
    cache = f'{WORK}/crossref_{re.sub(r"[^A-Za-z0-9]", "_", doi)}.json'
    if not os.path.exists(cache):
        for i in range(6):
            r = requests.get(f'https://api.crossref.org/works/{doi}', timeout=30); time.sleep(1.5)
            if r.status_code == 200: open(cache, 'w').write(r.text); break
            time.sleep(5 * (i + 1))
    m = json.load(open(cache))['message']
    t = re.sub(r'<[^>]+>', '', ' '.join(m.get('title', [''])) + ((': ' + m['subtitle'][0]) if m.get('subtitle') else ''))
    cr = [dict(creatorType='author', lastName=c['family'], firstName=c.get('given', '')) if c.get('family') else dict(creatorType='author', name=c.get('name', '')) for c in m.get('author', [])]
    cr += [dict(creatorType='editor', lastName=c['family'], firstName=c.get('given', '')) for c in m.get('editor', []) if c.get('family')]
    y = str((m.get('issued', {}).get('date-parts') or [[None]])[0][0] or ''); typ = m.get('type')
    if typ == 'journal-article':
        return dict(itemType='journalArticle', title=t, creators=cr, publicationTitle=' '.join(m.get('container-title', [''])), volume=m.get('volume', ''), issue=m.get('issue', ''), pages=m.get('page', ''), date=y, DOI=m['DOI'])
    if typ == 'book-chapter':
        return dict(itemType='bookSection', title=t, creators=cr, bookTitle=' '.join(m.get('container-title', [''])), pages=m.get('page', ''), date=y, publisher=m.get('publisher', ''), ISBN=' '.join(m.get('ISBN', [])), DOI=m['DOI'])
    return dict(itemType='book', title=t, creators=cr, date=y, publisher=m.get('publisher', ''), ISBN=' '.join(m.get('ISBN', [])), DOI=m['DOI'])
def datacite_item(doi):
    a = requests.get(f'https://api.datacite.org/dois/{doi}', timeout=30).json()['data']['attributes']
    cr = [dict(creatorType='author', lastName=c['familyName'], firstName=c.get('givenName', '')) if c.get('familyName') else dict(creatorType='author', name=c['name']) for c in a['creators']]
    pub = a.get('publisher'); pub = pub if isinstance(pub, str) else (pub or {}).get('name', '')
    if 'arxiv' in doi.lower():
        return dict(itemType='preprint', title=a['titles'][0]['title'], creators=cr, date=str(a['publicationYear']), repository='arXiv', archiveID='arXiv:' + doi.split('arXiv.')[-1], DOI=a['doi'], url='https://arxiv.org/abs/' + doi.split('arXiv.')[-1])
    return dict(itemType='dataset', title=a['titles'][0]['title'], creators=cr, date=str(a['publicationYear']), repository=pub, DOI=a['doi'], versionNumber=a.get('version', '') or '')

def find_existing(data):
    if data.get('DOI'):
        r = call('GET', f'{API}/items', params=dict(q=data['DOI'], qmode='everything', limit=5, format='json')).json()
        r = [i for i in r if (i['data'].get('DOI') or '').lower() == data['DOI'].lower()]
        if r: return r[0]['key']
    q = re.sub(r'[^\w\s]', ' ', data['title']).split(); q = ' '.join(q[:6])
    for i in call('GET', f'{API}/items', params=dict(q=q, qmode='titleCreatorYear', limit=25, format='json', itemType='-attachment || note')).json():
        if i['data']['itemType'] == data['itemType'] and re.sub(r'\W', '', i['data'].get('title', '').lower())[:80] == re.sub(r'\W', '', data['title'].lower())[:80]: return i['key']
    return None

def collection():
    cols = []; start = 0
    while True:
        r = call('GET', f'{API}/collections', params=dict(limit=100, start=start)).json(); cols += r
        if len(r) < 100: break
        start += 100
    for c in cols:
        if c['data']['name'] == 'Shaping History' and c['data']['parentCollection'] == PARENT: return c['key']
    if not WRITE: return 'NEWCOLL'
    r = call('POST', f'{API}/collections', json=[dict(name='Shaping History', parentCollection=PARENT)]).json()
    return r['successful']['0']['key']

def add_to_collection(key, coll):
    it = call('GET', f'{API}/items/{key}').json()
    if coll in it['data'].get('collections', []): return 'already in collection'
    if not WRITE: return 'would add to collection'
    r = call('PATCH', f'{API}/items/{key}', json=dict(collections=it['data'].get('collections', []) + [coll]), headers={'If-Unmodified-Since-Version': str(it['version'])})
    return 'added to collection' if r.status_code == 204 else f'ERROR {r.status_code} {r.text[:100]}'

def note_html(k, cited, status, against, diff):
    return (f'<p><b>Shaping History citation check, {DATE}</b></p><p>Cited in: {cited}<br/>Status: {status}<br/>Checked against: {against}<br/>'
            f'Note: {diff or "matches the paper bibliography"}<br/>Paper citation key: {k}</p>')

if __name__ == '__main__':
    R = pd.read_csv(f'{L}/zotero_live_check.csv', keep_default_na=False)
    coll = collection(); print('collection', coll, '(write)' if WRITE else '(dry run)')
    log = []
    for _, r in R.iterrows():
        k = r.key; cited = r.cited_in.replace('long:', 'long draft ').replace('guides:', 'guide drafts ').replace(';', '; ')
        zkey = r.zotero_item or MANUAL_MATCH.get(k)
        if zkey:
            log.append(dict(key=k, action=add_to_collection(zkey, coll), zotero_item=zkey, status='existing item', checked_against='')); time.sleep(0.2); continue
        if k in CUR and CUR[k][0] is not None:
            data, status, against, diff = CUR[k]
        else:
            status, diff = CR[k]; rec = json.load(open(f'{WORK}/zotero_missing_records.json'))[k]['record']
            doi = EXTRA_DOI.get(k) or rec['doi']; dc = bool(rec) and rec['source'].startswith('DataCite')
            data = datacite_item(doi) if dc else crossref_item(doi)
            if k in PAGES: data['pages'] = PAGES[k]
            against = f"{'DataCite' if dc else 'Crossref'} DOI {doi}"
        data = dict(data); data['citationKey'] = k
        ex = find_existing(data)
        if ex:
            log.append(dict(key=k, action=add_to_collection(ex, coll) + ' (found by API search)', zotero_item=ex, status=status, checked_against=against)); continue
        data.update(collections=[coll], tags=[dict(tag=TAG)], extra=f'Verified {DATE}: {against}')
        if not WRITE:
            log.append(dict(key=k, action='would create', zotero_item='', status=status, checked_against=against, note=diff, title=data['title'])); continue
        res = call('POST', f'{API}/items', json=[data]).json()
        if '0' not in res.get('successful', {}): log.append(dict(key=k, action=f"ERROR {res.get('failed')}", status=status)); continue
        new = res['successful']['0']['key']
        call('POST', f'{API}/items', json=[dict(itemType='note', parentItem=new, note=note_html(k, cited, status, against, diff), tags=[dict(tag=TAG)])])
        log.append(dict(key=k, action='created', zotero_item=new, status=status, checked_against=against, note=diff, title=data['title'])); time.sleep(0.5)
        print(k, '->', new)
    G = pd.DataFrame(log); G.to_csv(f'{L}/zotero_push_log.csv', index=False); print(G.action.value_counts().to_string())
