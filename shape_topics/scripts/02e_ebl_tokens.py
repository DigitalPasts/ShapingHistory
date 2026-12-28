"""Step 2e. Words from the harvested eBL fragments (step 2a): per text line, each Word token's transliteration
(cleanValue), language and eBL lemma (uniqueLemma = eBL dictionary id, i.e. a CDA entry such as 'kaspu I').
Writes WORK/ebl_tokens.parquet and RES/02e_ebl_coverage.csv."""
import gzip, json, glob, os, pandas as pd
from _cfg import *
reset_checks()
fs = glob.glob(f'{DL}/ebl/fragments/*.json.gz')
check(len(fs) > 40000 or os.environ.get('ST_PARTIAL') == '1', 'eBL harvest complete (>40k fragment files)', n=len(fs))
rows = []; cov = []
for f in fs:
    J = json.load(gzip.open(f)); j = J['data']
    if not j: cov.append((J['cdli_id'], J['ebl'], 0, 0)); continue
    nl = nlem = 0
    for li, l in enumerate(j['text']['lines']):
        if l.get('type') != 'TextLine': continue
        nl += 1
        for k, t in enumerate(l.get('content', [])):
            if t.get('type') not in ('Word', 'LoneDeterminative'): continue
            lem = t.get('uniqueLemma') or []
            nlem += bool(lem)
            rows.append((J['cdli_id'], J['ebl'], li, l.get('prefix'), k, t.get('cleanValue'), t.get('language'), '|'.join(lem) or None))
    cov.append((J['cdli_id'], J['ebl'], nl, nlem))
T = pd.DataFrame(rows, columns=['id', 'ebl', 'line_i', 'line', 'k', 'form', 'lang', 'lemma'])
C = pd.DataFrame(cov, columns=['id', 'ebl', 'text_lines', 'lemmatized_words']); C.to_csv(f'{RES}/02e_ebl_coverage.csv', index=False)
print('fragments', len(C), 'with lines', (C.text_lines > 0).sum(), 'with lemmas', (C.lemmatized_words > 0).sum())
T.to_parquet(f'{WORK}/ebl_tokens.parquet', index=False)
manifest('02e_ebl_tokens', fragments=len(C), with_lines=int((C.text_lines > 0).sum()), with_lemmas=int((C.lemmatized_words > 0).sum()))
