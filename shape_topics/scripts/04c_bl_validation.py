"""Step 4c. Out-of-sample check of BabyLemmatizer on OUR pipeline: texts that eBL editors lemmatized (eBL is not in the
BabyLemmatizer training data, which comes from Oracc) are lemmatized again by BabyLemmatizer from their eBL transliteration;
agreement of the lemma (accents and mimation folded) and of the English concept is reported per model.
Usage: python 04c_bl_validation.py prepare   -> WORK/bl/val/val__<model>__000.conllu (+ index)
       (run 04b_run_bl.sh with ST_BL_DIR=WORK/bl/val)
       python 04c_bl_validation.py score     -> RES/04c_bl_validation.csv"""
import os, sys, re, unicodedata, numpy as np, pandas as pd
from _cfg import *
from _atf import to_bl, is_date_line
reset_checks()
OUT = f'{WORK}/bl/val'; os.makedirs(OUT, exist_ok=True)
fold = lambda s: re.sub(r'm$', '', ''.join(ch for ch in unicodedata.normalize('NFD', str(s)) if unicodedata.category(ch) != 'Mn').lower())
if sys.argv[1] == 'prepare':
    c = pd.read_parquet(f'{WORK}/corpus.parquet', columns=['id', 'P', 'period', 'genre'])
    e = pd.read_parquet(f'{WORK}/ebl_tokens.parquet').merge(c, on='id')
    D = pd.read_parquet(f'{WORK}/dict_ebl.parquet').set_index('ebl_id')
    e['gold'] = e.lemma.str.split('|').str[0].map(D.lemma); e['gold_gw'] = e.lemma.str.split('|').str[0].map(D.gw)
    lem = e.groupby('P').lemma.apply(lambda s: s.notna().mean()); ok = lem[lem > .8].index
    e = e[e.P.isin(ok) & (e.lang == 'AKKADIAN')]
    rng = np.random.default_rng(SEED); rows = []; files = {}
    for P_, g in e.groupby('P'):
        m = bl_model(g.period.iloc[0], 'akk', g.genre.iloc[0])
        if m is None or m.startswith('sumerian'): continue
        for li, l in g.groupby('line_i'):
            ws = [(to_bl(w), gd, gw) for w, gd, gw in zip(l.form, l.gold, l.gold_gw)]; ws = [x for x in ws if x[0]]
            if not ws or is_date_line([x[0] for x in ws]): continue
            fn = f'{OUT}/val__{m}__000.conllu'
            if fn not in files: files[fn] = open(fn, 'w', encoding='utf-8')
            sid = len(set(r[0] for r in rows)); files[fn].write(f'# sid = {sid}\n')
            for k, (w, gd, gw) in enumerate(ws, 1):
                files[fn].write(f'{k}\t{w}\t_\t_\t_\t_\t{0 if k == 1 else 1}\t{"root" if k == 1 else "child"}\t_\t_\n'); rows.append((sid, P_, m, k, w, gd, gw))
            files[fn].write('\n')
    for f in files.values(): f.close()
    V = pd.DataFrame(rows, columns=['sid', 'P', 'model', 'k', 'form', 'gold', 'gold_gw']); V.to_parquet(f'{OUT}/val_index.parquet', index=False)
    print(V.groupby('model').agg(texts=('P', 'nunique'), words=('k', 'size')))
else:
    V = pd.read_parquet(f'{OUT}/val_index.parquet'); out = []
    for m, g in V.groupby('model'):
        rows = []; sid = None
        for line in open(f'{OUT}/val__{m}__000_pp.conllu', encoding='utf-8'):
            if line.startswith('# sid = '): sid = int(line.split('=')[1]); continue
            if line.startswith('#') or not line.strip(): continue
            f = line.split('\t'); rows.append((sid, int(f[0]), None if f[2] == '_' else f[2], f[4], float(f[15]) if f[15] not in ('_', '') else np.nan))
        B = pd.DataFrame(rows, columns=['sid', 'k', 'lemma', 'pos', 'score']).merge(g, on=['sid', 'k'])
        gl = pd.read_parquet(f'{WORK}/lemma_gloss_{m}.parquet').set_index(['lemma', 'pos']).gw
        B['gw'] = [gl.get((l, p)) for l, p in zip(B.lemma, B.pos)]
        ev = B[B.gold.notna()]
        hit = ev.lemma.map(fold) == ev.gold.map(fold)
        cg = ev.gold_gw.notna() & ev.gw.notna(); chit = ev[cg].gw.str.lower().str.strip() == ev[cg].gold_gw.str.lower().str.strip()
        out.append(dict(model=m, texts=ev.P.nunique(), words=len(ev), lemma_agreement=hit.mean(), lemma_agreement_score_ge1=hit[ev.score >= 1].mean(),
                        concept_agreement=chit.mean() if len(chit) else np.nan))
    R = pd.DataFrame(out); R.to_csv(f'{RES}/04c_bl_validation.csv', index=False); print(R)
    # Hard stop only where the validation sample is big enough to judge (>=5,000 words); smaller samples are reported, flagged
    R['testable'] = R.words >= 5000; R.to_csv(f'{RES}/04c_bl_validation.csv', index=False)
    check((R[R.testable].lemma_agreement > .5).all(), 'BabyLemmatizer agrees with eBL lemmas on >50% of words for every model with >=5,000 validation words')
    for m in R[~R.testable].model: print(f'  NOTE {m}: only {int(R.set_index("model").words[m])} validation words in eBL - accuracy not established here')
