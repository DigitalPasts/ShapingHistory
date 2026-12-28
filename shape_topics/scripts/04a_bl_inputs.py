"""Step 4a. BabyLemmatizer inputs for every corpus text that has a transliteration but no existing lemmatization.
Existing lemmatization (taken as is, step 3): eBL lemmas, Oracc lemmas (dump), ePSD2/Oracc lemmas kept in the
BabyLemmatizer CoNLL-U (step 2d). Transliteration used for the rest, by ShG's priority: specialised database (OARE for
Old Assyrian) > eBL > Oracc > CDLI. Here: OARE and CDLI ATF and unlemmatized Oracc (batch 1); eBL-only texts are added in
batch 2 (04a with arg 'ebl') once the harvest is parsed. One CoNLL-U sentence = one text line; date-formula lines
(year/month/day) are not lemmatized because they are left out of topic features anyway.
Writes WORK/bl/in/<model>__<chunk>.conllu and WORK/bl/in/index.parquet (sentence -> tablet, line)."""
import os, sys, re, pandas as pd
from _cfg import *
from _atf import words, is_date_line, to_bl
reset_checks()
batch = sys.argv[1] if len(sys.argv) > 1 else 'main'
OUT = f'{WORK}/bl/in'; os.makedirs(OUT, exist_ok=True)
c = pd.read_parquet(f'{WORK}/corpus.parquet', columns=['id', 'P', 'period', 'genre', 'language'])
gold = set(pd.read_parquet(f'{WORK}/gold_conllu_tokens.parquet', columns=['P']).P)
o = pd.read_parquet(f'{WORK}/oracc_tokens.parquet')
ol = o.groupby('P').cf.apply(lambda s: s.notna().mean()); gold |= set(ol[ol > .5].index)
if os.path.exists(f'{WORK}/ebl_tokens.parquet'):
    e = pd.read_parquet(f'{WORK}/ebl_tokens.parquet'); el = e.groupby('id').lemma.apply(lambda s: s.notna().mean())
    gold |= set(c[c.id.isin(el[el > .5].index)].P)
PER = dict(zip(c.P, c.period)); GEN = dict(zip(c.P, c.genre))
src = []   # (P, source, lang, line, [words])
if batch == 'main':
    # OARE (specialised DB) for Old Assyrian: one pseudo-line per 12 words (OARE release has no line breaks)
    oa = pd.read_parquet(f'{WORK}/oare_tokens.parquet')
    for P, g in oa.groupby('P'):
        if P in gold: continue
        ws = [to_bl(w) for w in g.form]
        ws = [w for w in ws if w]
        for k in range(0, len(ws), 12): src.append((P, 'oare', 'akk', f's{k // 12}', ws[k:k + 12]))
    done = {s[0] for s in src}
    # Oracc texts present but not lemmatized (cdli, rinap-sources...): forms are already Oracc Unicode
    for (P, line), g in o[~o.P.isin(gold | done)].groupby(['P', 'line'], sort=False):
        src.append((P, 'oracc', g.lang.iloc[0], line, [to_bl(w) for w in g.form.dropna()]))
    done |= {s[0] for s in src}
    D = pd.read_parquet(f'{WORK}/cdli_lines.parquet').merge(c[['id', 'P']], on='id')
    D = D[~D.P.isin(gold | done)]
    tl = D.groupby('P').lang.agg(lambda s: s.dropna().iloc[0] if s.notna().any() else None)
    for P, lab, a, sf in zip(D.P, D.label, D.atf, D.surface):
        src.append((P, 'cdli', tl.get(P), f'{sf}:{lab}', words(a)))
else:
    e = pd.read_parquet(f'{WORK}/ebl_tokens.parquet').merge(c[['id', 'P']], on='id')
    have = set(pd.read_parquet(f'{OUT}/index.parquet').P) if os.path.exists(f'{OUT}/index.parquet') else set()
    e = e[~e.P.isin(gold)]
    for (P, li), g in e.groupby(['P', 'line_i'], sort=False):
        lang = 'sux' if (g.lang == 'SUMERIAN').mean() > .5 else 'akk'
        src.append((P, 'ebl', lang, str(g.line.iloc[0]), [to_bl(w) for w in g.form.dropna()]))
rows = []; files = {}; nw = {}
for P, s, lang, line, ws in src:
    ws = [w for w in ws if w and w != '...']
    if not ws or is_date_line(ws): continue
    m = bl_model(PER.get(P), lang, GEN.get(P))
    if m is None: continue
    nw[m] = nw.get(m, 0) + len(ws); ch = nw[m] // 60000
    fn = f'{OUT}/{batch}__{m}__{ch:03d}.conllu'
    if fn not in files: files[fn] = open(fn, 'w', encoding='utf-8')
    sid = len(rows); files[fn].write(f'# sid = {sid}\n')
    for k, w in enumerate(ws, 1): files[fn].write(f'{k}\t{w}\t_\t_\t_\t_\t{0 if k == 1 else 1}\t{"root" if k == 1 else "child"}\t_\t_\n')
    files[fn].write('\n'); rows.append((sid, batch, P, s, lang, line, m, os.path.basename(fn), len(ws)))
for f in files.values(): f.close()
I = pd.DataFrame(rows, columns=['sid', 'batch', 'P', 'source', 'lang', 'line', 'model', 'file', 'n_words'])
print(I.groupby(['model', 'source']).agg(texts=('P', 'nunique'), words=('n_words', 'sum')))
check(I.groupby('file').sid.apply(lambda s: s.is_monotonic_increasing).all(), 'sentence ids increase inside every file')
I.to_parquet(f'{OUT}/index_{batch}.parquet', index=False)
manifest(f'04a_bl_inputs_{batch}', sentences=len(I), words=int(I.n_words.sum()), files=len(files))
