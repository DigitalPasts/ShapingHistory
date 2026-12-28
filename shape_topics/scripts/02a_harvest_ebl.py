"""Step 2a. Harvest from the eBL public API (no login): (1) every fragment of our corpus that eBL holds (eBL numbers from
the package, 42,796, matched in Nov 2026 through CDLI external resources), saving the raw JSON with transliteration lines
and lemmatization; (2) every dictionary word (eBL dictionary = Concise Dictionary of Akkadian, CDA), meanings and POS.
Raw responses go to DL/ebl/fragments/*.json.gz and DL/ebl/words.jsonl.gz. Re-running skips what is already saved.
Usage: python 02a_harvest_ebl.py fragments|words"""
import os, sys, json, gzip, time, urllib.parse, concurrent.futures as cf, requests, pandas as pd
from _cfg import *
API = 'https://www.ebl.lmu.de/api'
S = requests.Session(); S.headers['User-Agent'] = 'research-harvest (shape-topics experiment)'
def get(url, tries=4):
    for k in range(tries):
        try:
            r = S.get(url, timeout=60)
            if r.status_code == 200: return r.json()
            if r.status_code in (404, 422): return None
        except Exception: pass
        time.sleep(2 ** k)
    return 'ERR'
what = sys.argv[1]
if what == 'fragments':
    out = f'{DL}/ebl/fragments'; os.makedirs(out, exist_ok=True)
    e = pd.read_csv(f'{PKG}/E_companion_databases/ebl/ebl_dates.csv.gz', usecols=['id', 'ebl'], low_memory=False).dropna().drop_duplicates('ebl')
    todo = [(i, n) for i, n in zip(e.id, e.ebl) if not os.path.exists(f'{out}/{n}.json.gz')]
    print(len(e), 'fragments,', len(todo), 'to fetch', flush=True)
    def one(a):
        i, n = a; j = get(f'{API}/fragments/{urllib.parse.quote(n, safe="")}')
        if j == 'ERR': return n, 'err'
        with gzip.open(f'{out}/{n}.json.gz', 'wt') as f: json.dump({'cdli_id': int(i), 'ebl': n, 'data': j}, f)
        return n, 'ok' if j else 'none'
    with cf.ThreadPoolExecutor(6) as ex:
        for k, (n, s) in enumerate(ex.map(one, todo)):
            if k % 2000 == 0: print(k, n, s, time.strftime('%H:%M:%S'), flush=True)
elif what == 'words':
    ids = json.load(open(f'{DL}/ebl/words_all.json')) if os.path.exists(f'{DL}/ebl/words_all.json') else get(f'{API}/words/all')
    p = f'{DL}/ebl/words.jsonl.gz'; done = set()
    if os.path.exists(p):
        with gzip.open(p, 'rt') as f: done = {json.loads(l)['_id'] for l in f}
    todo = [w for w in ids if w not in done]; print(len(ids), 'words,', len(todo), 'to fetch', flush=True)
    with gzip.open(p, 'at') as f, cf.ThreadPoolExecutor(6) as ex:
        for k, j in enumerate(ex.map(lambda w: get(f'{API}/words/{urllib.parse.quote(w, safe="")}'), todo)):
            if isinstance(j, dict): f.write(json.dumps(j, ensure_ascii=False) + '\n')
            if k % 2000 == 0: print(k, time.strftime('%H:%M:%S'), flush=True)
