"""Step 3. Dictionaries.
(a) eBL dictionary (public API, harvested in step 2a): 22.5k entries; for each: eBL id ('kaspu I'), lemma, guide word,
    POS, and the CDA meaning text (Concise Dictionary of Akkadian, Black, George, Postgate 2000, as served by eBL).
(b) Leipzig Akkadian Dictionary (LAD, Saxon Academy; data/indexes/autocomplete-entries.json, CC BY-NC-ND 4.0, fetched
    28 Dec 2026): lemma, variants, POS, English definition, semantic domain and topic.
(c) eBL <-> LAD link on the lemma (exact, then without diacritics/mimation), homonym number kept where both agree.
Writes WORK/dict_ebl.parquet, WORK/dict_lad.parquet, WORK/dict_link.parquet; RES/03_dictionary_summary.csv."""
import gzip, json, re, unicodedata, pandas as pd
from _cfg import *
from _domains import lad_domain
reset_checks()
W = []
with gzip.open(f'{DL}/ebl/words.jsonl.gz', 'rt') as f:
    for l in f:
        try: j = json.loads(l)
        except Exception: continue
        m = re.findall(r'"([^"]+)"', j.get('meaning') or '')
        W.append(dict(ebl_id=j['_id'], lemma=' '.join(j.get('lemma') or []), homonym=j.get('homonym'), gw=j.get('guideWord') or (m[0] if m else None),
                      cda_first=m[0] if m else None, pos='|'.join(j.get('pos') or []), cda_meaning=(j.get('meaning') or '')[:400],
                      origin='|'.join(j.get('origin') or [])))
E_ = pd.DataFrame(W).drop_duplicates('ebl_id')
ids = json.load(open(f'{DL}/ebl/words_all.json'))
check(len(E_) >= 0.98 * len(ids), 'eBL dictionary: >=98% of entries harvested', got=len(E_), listed=len(ids))
E_.to_parquet(f'{WORK}/dict_ebl.parquet', index=False)
L = pd.DataFrame(json.load(open(f'{DL}/lad/autocomplete-entries.json'))['entries'])
L = L[~L.deleted.astype(bool)]
L['en'] = L.definitions.map(lambda d: (d or {}).get('en', ''))
L['our_domain'] = L.domain.map(lad_domain)
L = L[['id', 'lemma', 'variants', 'pos', 'en', 'domain', 'topic', 'root', 'our_domain']]
L.to_parquet(f'{WORK}/dict_lad.parquet', index=False)
def key(s):
    s = unicodedata.normalize('NFD', str(s)); s = ''.join(c for c in s if unicodedata.category(c) != 'Mn').lower()
    return re.sub(r'\(m\)$|m$', '', s.strip())
E_['k'] = E_.lemma.map(key); L['k'] = L.lemma.map(key)
ex = E_.merge(L[['id', 'lemma', 'our_domain', 'domain']].rename(columns={'id': 'lad_id', 'lemma': 'lad_lemma'}), left_on='lemma', right_on='lad_lemma', how='inner').assign(how='exact')
rest = E_[~E_.ebl_id.isin(ex.ebl_id)].merge(L[['id', 'k', 'lemma', 'our_domain', 'domain']].rename(columns={'id': 'lad_id', 'lemma': 'lad_lemma'}), on='k', how='inner').assign(how='folded')
K = pd.concat([ex, rest])[['ebl_id', 'lemma', 'lad_id', 'lad_lemma', 'our_domain', 'domain', 'how']]
K = K.sort_values('lad_id').drop_duplicates('ebl_id')   # one LAD entry per eBL id (first LAD homonym)
K.to_parquet(f'{WORK}/dict_link.parquet', index=False)
S = pd.DataFrame([dict(item='eBL entries', n=len(E_)), dict(item='eBL entries with guide word', n=int(E_.gw.notna().sum())),
                  dict(item='LAD entries (not deleted)', n=len(L)), dict(item='LAD entries with a domain', n=int(L.our_domain.notna().sum())),
                  dict(item='eBL entries linked to LAD', n=len(K)), dict(item='... of which LAD domain', n=int(K.our_domain.notna().sum()))])
S.to_csv(f'{RES}/03_dictionary_summary.csv', index=False); print(S)
check(len(K) > 5000, 'eBL-LAD link covers >5,000 entries', n=len(K))
manifest('03_dictionaries', ebl=len(E_), lad=len(L), link=len(K))
