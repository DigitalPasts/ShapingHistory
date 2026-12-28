"""Step 2c. CDLI ATF dump (github.com/cdli-gh/data, cdliatf_unblocked.atf, downloaded 28 Dec 2026, md5 recorded).
For corpus tablets: one row per numbered text line (surface, line label, raw ATF, language of the text block, and any
inline #lem line) and one row per English translation line (#tr.en). Date formula lines are kept and flagged later.
Writes WORK/cdli_lines.parquet, WORK/cdli_tr.parquet."""
import re, pandas as pd
from _cfg import *
reset_checks()
ATF = f'{DL}/cdli/cdliatf_unblocked.atf'
ids = set(pd.read_parquet(f'{WORK}/corpus.parquet', columns=['id']).id)
L, TR = [], []; cur = None; lang = None; surf = None; n = 0
for line in open(ATF, encoding='utf-8', errors='replace'):
    line = line.rstrip('\n').rstrip()
    if line.startswith('&P'):
        m = re.match(r'&P(\d+)', line); cur = int(m.group(1)) if m else None; lang = None; surf = None; n += 1
        if cur not in ids: cur = None
        continue
    if cur is None or not line: continue
    if line.startswith('#atf: lang'): lang = line.split()[-1]; continue
    if line.startswith('@'): surf = line[1:].split()[0] if len(line) > 1 else surf; continue
    if line.startswith('#tr.en'): TR.append((cur, line.split(':', 1)[-1].strip())); continue
    if line.startswith('#lem:') and L and L[-1][0] == cur: L[-1] = L[-1][:5] + (line[5:].strip(),); continue
    m = re.match(r"^([0-9]+[0-9'a-z.]*?)\.\s+(.*)$", line)
    if m: L.append((cur, surf, m.group(1), m.group(2), lang, None))
check(n > 130000, 'ATF dump has >130k texts', texts=n)
D = pd.DataFrame(L, columns=['id', 'surface', 'label', 'atf', 'lang', 'lem'])
T = pd.DataFrame(TR, columns=['id', 'tr'])
check(D.id.isin(ids).all(), 'lines only for corpus tablets')
print('corpus tablets with ATF lines:', D.id.nunique(), 'with translation:', T.id.nunique(), 'with #lem:', D[D.lem.notna()].id.nunique())
print(D.groupby('id').lang.first().value_counts().head(10))
D.to_parquet(f'{WORK}/cdli_lines.parquet', index=False); T.to_parquet(f'{WORK}/cdli_tr.parquet', index=False)
manifest('02c_cdli_atf', atf_md5=md5(ATF), texts_in_dump=n, corpus_texts=int(D.id.nunique()), translated=int(T.id.nunique()))
