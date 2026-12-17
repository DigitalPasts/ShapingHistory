"""Link the article's period labels to PeriodO (https://perio.do).

Every corpus period label is mapped by hand to period definitions in four PeriodO authorities:
  CDLI (p07ffbf)      the periodisation of the Cuneiform Digital Library Initiative (Englund, Dahl, Lafont 2016), which
                      our labels come from;
  British Museum (p08m57h)  the BM collection thesaurus, so tablets can be joined to museum records;
  EAMENA (p0m64td)    the Endangered Archaeology in the Middle East and North Africa database, so tablets can be joined
                      to site and landscape records (regional definitions: Iraq/Kuwait, Iran, Syria, Levant);
  Pleiades (p03wskd)  the time periods of the Pleiades gazetteer, so tablets can be joined to place records.
Match types follow SKOS: exactMatch (same named period, bounds within about 50 years), closeMatch (same period
under another name, or with bounds that differ by more), broadMatch (the PeriodO period contains ours), narrowMatch (the PeriodO period is a part
of ours; the listed parts together cover it), relatedMatch (overlapping, neither contains the other).

The script downloads the current PeriodO dataset, checks that every mapped identifier exists, reads labels, dates
and spatial coverage from PeriodO itself, and writes:
  data/derived/periodo/period_periodo_crosswalk.csv   one row per (corpus period, PeriodO period)
  data/derived/periodo/period_periodo_crosswalk.ttl   the same as SKOS mappings from CDLI period URIs
  data/derived/periodo/tablet_periodo.csv.gz          tablet id, corpus period, CDLI period URI, PeriodO CDLI URI
  data/derived/periodo/si_table_periodo.csv           SI table (= exact, ~ close, > broader, < narrower, & overlapping)
  data/derived/periodo/periodo_version.json           PeriodO dataset version and download date
Run: python 110_periodo_crosswalk.py  (needs requests; zstandard if the server sends zstd-compressed JSON).
"""
import datetime
import json
import os

import pandas as pd
import requests

from _paths import REPO

OUT = os.path.join(REPO, 'data', 'derived', 'periodo')
DUMP_URL = 'https://data.perio.do/d.json'
ARK = 'http://n2t.net/ark:/99152/'
AUTH = {'CDLI': 'p07ffbf', 'British Museum': 'p08m57h', 'EAMENA': 'p0m64td', 'Pleiades': 'p03wskd'}

# corpus label -> CDLI period entity id (https://cdli.earth/periods/N), live CDLI time range (Nov 2026)
CDLI_LIVE = {
    'Uruk IV': (3, 'ca. 3350-3200 BC'), 'Uruk III': (4, 'ca. 3200-3000 BC'), 'Proto-Elamite': (5, 'ca. 3100-2900 BC'),
    'ED I-II': (6, 'ca. 2900-2700 BC'), 'ED IIIa': (7, 'ca. 2600-2500 BC'), 'ED IIIb': (8, 'ca. 2500-2340 BC'),
    'Ebla': (9, 'ca. 2350-2250 BC'), 'Old Akkadian': (10, 'ca. 2340-2200 BC'), 'Lagash II': (13, 'ca. 2200-2100 BC'),
    'Ur III': (15, 'ca. 2100-2000 BC'), 'Early Old Babylonian': (16, 'ca. 2000-1900 BC'),
    'Old Assyrian': (17, 'ca. 1950-1850 BC'), 'Old Babylonian': (18, 'ca. 1900-1600 BC'),
    'Middle Hittite': (19, 'ca. 1500-1100 BC'), 'Hittite': (19, 'ca. 1500-1100 BC'),
    'Middle Babylonian': (20, 'ca. 1400-1100 BC'), 'Middle Assyrian': (21, 'ca. 1400-1000 BC'),
    'Middle Elamite': (22, 'ca. 1500-1100 BC'), 'Neo-Assyrian': (23, 'ca. 911-612 BC'),
    'Neo-Babylonian': (35, 'ca. 626-539 BC'), 'Achaemenid': (26, '547-331 BC'), 'Hellenistic': (27, '323-63 BC'),
}

# corpus label -> {authority: [(periodo id, match, note)]}
E, C, B, N, R = 'exactMatch', 'closeMatch', 'broadMatch', 'narrowMatch', 'relatedMatch'
MAP = {
    'Uruk IV': {'CDLI': [('p07ffbfz8rq', E, '')],
                'British Museum': [('p08m57hcq7b', B, 'Late Uruk')],
                'EAMENA': [('p0m64td23dg', R, 'Late Chalcolithic 4'), ('p0m64tdczcn', R, 'Late Chalcolithic 5')],
                'Pleiades': [('p03wskdt55s', B, '')]},
    'Uruk III': {'CDLI': [('p07ffbf3bb5', E, '')],
                 'British Museum': [('p08m57hvj75', C, 'Uruk III = Jemdet Nasr'), ('p08m57hcq7b', R, '')],
                 'EAMENA': [('p0m64tddbc7', C, 'Uruk III = Jemdet Nasr')],
                 'Pleiades': [('p03wskdt55s', B, '')]},
    'Proto-Elamite': {'CDLI': [('p07ffbfn97j', E, '')],
                      'British Museum': [('p08m57hskps', C, 'BM dates 3200-3000 BC')],
                      'EAMENA': [('p0m64tdc53b', C, 'Susa III/Proto-Elamite, longer span')],
                      'Pleiades': [('p03wskddbqj', B, '')]},
    'ED I-II': {'CDLI': [('p07ffbfd3w3', E, '')],
                'British Museum': [('p08m57hw3wm', N, 'ED I'), ('p08m57hv8mb', N, 'ED II')],
                'EAMENA': [('p0m64tdzs88', N, 'ED I'), ('p0m64td7xqg', N, 'ED II')],
                'Pleiades': [('p03wskdsdnb', B, '')]},
    'ED IIIa': {'CDLI': [('p07ffbfx3sh', E, '')],
                'British Museum': [('p08m57hwzn2', B, 'ED III not subdivided')],
                'EAMENA': [('p0m64tdfq8d', B, 'ED III not subdivided')],
                'Pleiades': [('p03wskdsdnb', B, '')]},
    'ED IIIb': {'CDLI': [('p07ffbfjtm2', E, '')],
                'British Museum': [('p08m57hwzn2', B, 'ED III not subdivided')],
                'EAMENA': [('p0m64tdfq8d', B, 'ED III not subdivided')],
                'Pleiades': [('p03wskdsdnb', B, '')]},
    'Ebla': {'CDLI': [('p07ffbfh6rb', E, '')],
             'EAMENA': [('p0m64tdz5dr', B, 'Early Bronze Age 4, Syria/Lebanon')],
             'Pleiades': [('p03wskdvwkb', B, '3rd millennium BC')]},
    'Old Akkadian': {'CDLI': [('p07ffbfs7xt', E, '')],
                     'British Museum': [('p08m57hjhm5', E, '')],
                     'EAMENA': [('p0m64td7whf', C, 'EAMENA dates 2400-2150 BC')],
                     'Pleiades': [('p03wskdbvmg', B, '')]},
    'Lagash II': {'CDLI': [('p07ffbf9qf7', E, '')],
                  'British Museum': [('p08m57h5crt', E, '')],
                  'EAMENA': [('p0m64td7whf', R, 'no Lagash II period; overlaps Akkadian'),
                             ('p0m64tdkfpr', R, 'no Lagash II period; overlaps Ur III')],
                  'Pleiades': [('p03wskdbvmg', B, '')]},
    'Ur III': {'CDLI': [('p07ffbfhfkn', E, '')],
               'British Museum': [('p08m57hn3w3', E, 'Third Dynasty of Ur')],
               'EAMENA': [('p0m64tdkfpr', E, '')],
               'Pleiades': [('p03wskdbvmg', B, '')]},
    'Early Old Babylonian': {'CDLI': [('p07ffbftf7p', E, '')],
                             'British Museum': [('p08m57h9fsj', C, 'Isin-Larsa'), ('p08m57h2xz4', B, '')],
                             'EAMENA': [('p0m64tdw8bh', C, 'Middle Bronze Age 1, Iraq/Syria')],
                             'Pleiades': [('p03wskdr7sw', B, '')]},
    'Old Assyrian': {'CDLI': [('p07ffbfm56z', E, '')],
                     'British Museum': [('p08m57hxqkt', E, '')],
                     'EAMENA': [('p0m64tdw8bh', R, 'Middle Bronze Age 1, Iraq/Syria; EAMENA has no Anatolia')],
                     'Pleiades': [('p03wskdr7sw', B, ''), ('p03wskdnzgc', R, 'Early Bronze Age Anatolia (Kanesh)')]},
    'Old Babylonian': {'CDLI': [('p07ffbfw885', E, '')],
                       'British Museum': [('p08m57h2xz4', C, 'BM dates 2000-1600 BC, includes Early Old Babylonian')],
                       'EAMENA': [('p0m64td859f', E, '')],
                       'Pleiades': [('p03wskdr7sw', B, '')]},
    'Middle Hittite': {'CDLI': [('p07ffbf8qk6', E, '')],
                       'British Museum': [('p08m57h2cd7', C, 'Hittite'), ('p08m57hcgzq', R, 'Old Hittite')],
                       'Pleiades': [('p03wskdcmjz', C, ''), ('p03wskd2qsd', C, 'Late Bronze Age Anatolia')]},
    'Hittite': {'CDLI': [('p07ffbf8qk6', C, 'our label merges CDLI Middle Hittite; most photos are New Hittite script')],
                'British Museum': [('p08m57h2cd7', C, ''), ('p08m57hcgzq', R, 'Old Hittite')],
                'Pleiades': [('p03wskdtwgw', N, 'Old Hittite'), ('p03wskdcmjz', N, 'Middle Hittite'),
                             ('p03wskd2qsd', C, 'Late Bronze Age Anatolia')]},
    'Middle Babylonian': {'CDLI': [('p07ffbfch4f', E, '')],
                          'British Museum': [('p08m57hjzt9', C, 'BM dates 1600-1000 BC'), ('p08m57hbdv4', N, 'Kassite; bounds differ')],
                          'EAMENA': [('p0m64tdpvjc', E, ''), ('p0m64td282s', N, 'Kassite; bounds differ')],
                          'Pleiades': [('p03wskdfpqr', B, '')]},
    'Middle Assyrian': {'CDLI': [('p07ffbfnbsj', E, '')],
                        'British Museum': [('p08m57hg7gf', E, '')],
                        'EAMENA': [('p0m64tdcjqh', N, 'Late Bronze Age 2/Middle Assyrian'),
                                   ('p0m64td9rbc', N, 'Iron Age, Middle Assyrian')],
                        'Pleiades': [('p03wskdfpqr', B, '')]},
    'Middle Elamite': {'CDLI': [('p07ffbfknpj', E, 'PeriodO copy (2016) dates 1300-1000 BC; CDLI now 1500-1100 BC')],
                       'British Museum': [('p08m57hkvbk', C, 'BM dates 1500-1000 BC')],
                       'EAMENA': [('p0m64tdvvtt', E, 'same bounds as current CDLI')],
                       'Pleiades': [('p03wskddbqj', B, '')]},
    'Neo-Assyrian': {'CDLI': [('p07ffbfzf7k', E, '')],
                     'British Museum': [('p08m57htgkc', E, '')],
                     'EAMENA': [('p0m64td6qd2', E, 'Iron Age, Late/Neo-Assyrian')],
                     'Pleiades': [('p03wskd58xv', R, 'to 720 BC'), ('p03wskdxgnx', R, 'from 720 BC')]},
    'Neo-Babylonian': {'CDLI': [('p07ffbfqvg7', E, '')],
                       'British Museum': [('p08m57h3sk2', E, 'Neo-Babylonian Dynasty')],
                       'EAMENA': [('p0m64tdt67n', C, '650-550 BC')],
                       'Pleiades': [('p03wskdxgnx', B, '')]},
    'Achaemenid': {'CDLI': [('p07ffbfrzfw', E, '')],
                   'British Museum': [('p08m57hsmnr', E, 'Achaemenid Dynasty')],
                   'EAMENA': [('p0m64td3htc', C, 'defined for Iran')],
                   'Pleiades': [('p03wskds5dn', E, '')]},
    'Hellenistic': {'CDLI': [('p07ffbfhnns', E, '')],
                    'EAMENA': [('p0m64tds5x4', N, 'defined for the Levant'), ('p0m64td75gp', N, 'defined for the Levant')],
                    'Pleiades': [('p03wskd4rpp', C, 'Hellenistic Middle East, 330-140 BC'),
                                 ('p03wskddwzm', B, 'Hellenistic-Parthian')]},
}
NO_MATCH = {'Ebla': ['British Museum'], 'Middle Hittite': ['EAMENA'], 'Hittite': ['EAMENA'],
            'Hellenistic': ['British Museum']}
NO_MATCH_NOTE = {'British Museum': 'no Near Eastern period in this authority',
                 'EAMENA': 'EAMENA periods do not cover Anatolia'}


def load_periodo():
    r = requests.get(DUMP_URL, timeout=120, headers={'Accept-Encoding': 'zstd, gzip'})
    r.raise_for_status()
    raw = r.content
    if raw[:4] == b'\x28\xb5\x2f\xfd':  # zstd frame not decoded by the HTTP client
        import zstandard
        raw = zstandard.ZstdDecompressor().stream_reader(raw).read()
    version = {'url': DUMP_URL, 'etag': r.headers.get('ETag'), 'last_modified': r.headers.get('Last-Modified'),
               'downloaded': datetime.date.today().isoformat()}
    return json.loads(raw), version


def year(t):
    i = t.get('in', {})
    if 'year' in i:
        return int(i['year']), int(i['year'])
    return int(i['earliestYear']), int(i['latestYear'])


def bce(y):
    return f'{1 - y} BCE' if y <= 0 else f'{y} CE'


def main():
    os.makedirs(OUT, exist_ok=True)
    pdo, version = load_periodo()
    rows = []
    for label, auths in MAP.items():
        cid, crange = CDLI_LIVE[label]
        for auth, items in auths.items():
            a = pdo['authorities'][AUTH[auth]]
            for pid, match, note in items:
                p = a['periods'][pid]  # KeyError here means the identifier no longer exists in PeriodO
                s, e = year(p['start'])[0], year(p['stop'])[1]
                rows.append({'corpus_period': label, 'cdli_period_uri': f'https://cdli.earth/periods/{cid}',
                             'cdli_time_range': crange, 'authority': auth, 'periodo_id': pid,
                             'periodo_uri': ARK + pid, 'periodo_label': p['label'],
                             'periodo_start': s, 'periodo_stop': e, 'periodo_span': f'{bce(s)} to {bce(e)}',
                             'periodo_spatial': '; '.join(x.get('label', '') for x in p.get('spatialCoverage', [])),
                             'match': match, 'note': note})
        for auth in NO_MATCH.get(label, []):
            rows.append({'corpus_period': label, 'cdli_period_uri': f'https://cdli.earth/periods/{cid}',
                         'cdli_time_range': crange, 'authority': auth, 'match': 'none',
                         'note': NO_MATCH_NOTE[auth]})
    cw = pd.DataFrame(rows)
    cw[['periodo_start', 'periodo_stop']] = cw[['periodo_start', 'periodo_stop']].astype('Int64')
    cw.to_csv(os.path.join(OUT, 'period_periodo_crosswalk.csv'), index=False)

    # SKOS mappings in Turtle, subject = CDLI period entity
    ttl = ['@prefix skos: <http://www.w3.org/2004/02/skos/core#> .', '@prefix pdo: <http://n2t.net/ark:/99152/> .',
           '@prefix cdli: <https://cdli.earth/periods/> .', '']
    # 'Hittite' is the 2024 corpus label that merged into CDLI Middle Hittite; the CDLI entity takes the Middle Hittite rows
    for uri, g in cw[(cw.match != 'none') & (cw.corpus_period != 'Hittite')].groupby('cdli_period_uri', sort=False):
        lab = g.corpus_period.iloc[0]
        objs = [f'    skos:{m} pdo:{pid}' for m, pid in g[['match', 'periodo_id']].drop_duplicates().itertuples(index=False)]
        ttl.append(f'cdli:{uri.rsplit("/", 1)[1]} skos:prefLabel "{lab}"@en ;\n' + ' ;\n'.join(objs) + ' .\n')
    open(os.path.join(OUT, 'period_periodo_crosswalk.ttl'), 'w').write('\n'.join(ttl))

    # per tablet
    t = pd.read_csv(os.path.join(REPO, 'data', 'derived', 'dating', 'tablet_dates_consolidated_public.csv.gz'),
                    usecols=['id', 'period'])
    cdli = cw[(cw.authority == 'CDLI') & (cw.match != 'none')].drop_duplicates('corpus_period')
    t = t.merge(cdli[['corpus_period', 'cdli_period_uri', 'periodo_uri']], left_on='period',
                right_on='corpus_period', how='left').drop(columns='corpus_period')
    t = t.rename(columns={'periodo_uri': 'periodo_cdli_uri'})
    t.to_csv(os.path.join(OUT, 'tablet_periodo.csv.gz'), index=False)

    # SI table: one row per corpus period, tablets, and the PeriodO ids per authority with a match symbol
    sym = {'exactMatch': '=', 'closeMatch': '~', 'broadMatch': '>', 'narrowMatch': '<', 'relatedMatch': '&'}
    n = t.period.value_counts()
    si = []
    for label in MAP:
        g = cw[cw.corpus_period == label]
        row = {'Period (CDLI label)': label, 'Tablets': int(n.get(label, 0))}
        for auth in AUTH:
            h = g[(g.authority == auth) & (g.match != 'none')]
            row[auth] = '; '.join(f'{sym[m]} {lab} ({pid})' for m, lab, pid in
                                  h[['match', 'periodo_label', 'periodo_id']].itertuples(index=False)) or '-'
        si.append(row)
    pd.DataFrame(si).sort_values('Tablets', ascending=False).to_csv(os.path.join(OUT, 'si_table_periodo.csv'),
                                                                    index=False)

    version['periodo_periods_used'] = int(cw.periodo_id.nunique())
    json.dump(version, open(os.path.join(OUT, 'periodo_version.json'), 'w'), indent=1)

    print(version)
    print(cw.groupby(['authority', 'match']).size().unstack(fill_value=0))
    print('tablets linked:', t.periodo_cdli_uri.notna().sum(), 'of', len(t),
          '| unlinked labels:', t[t.periodo_cdli_uri.isna()].period.value_counts().to_dict())


if __name__ == '__main__':
    main()
