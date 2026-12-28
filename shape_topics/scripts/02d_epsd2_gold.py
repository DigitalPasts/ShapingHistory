"""Step 2d. Existing Oracc lemmatizations that are not in the oracc-parser dump (chiefly ePSD2 admin and literary
corpora) survive in the training/dev/test CoNLL-U files of the BabyLemmatizer pretrained models (Sahala; Hugging Face
asahala/BabyLemmatizer-*). Each word row there names its Oracc project and text (column 10). For corpus tablets we take
those words as existing (gold) lemmatization: form, lemma, POS, guide word (column 11).
Writes WORK/gold_conllu_tokens.parquet; also builds WORK/lemma_gloss_<model>.parquet, the lemma+POS -> guide word table
of each model (most frequent guide word), used to gloss BabyLemmatizer output in step 5."""
import glob, os, re, collections, pandas as pd
from _cfg import *
reset_checks()
BL = os.environ.get('ST_BL', '/home/user/BabyLemmatizer')
ids = set(pd.read_parquet(f'{WORK}/corpus.parquet', columns=['P']).P)
rows = []
for m in sorted(os.listdir(f'{BL}/models')):
    if not os.path.isdir(f'{BL}/models/{m}/conllu'): continue
    gl = collections.Counter()
    for part in ('train', 'dev', 'test'):
        fn = f'{BL}/models/{m}/conllu/{part}.conllu'
        if not os.path.exists(fn): continue
        sent = 0
        for line in open(fn, encoding='utf-8'):
            if not line.strip(): sent += 1; continue
            if line.startswith('#'): continue
            c = line.rstrip('\n').split('\t')
            if len(c) < 11: continue
            form, lemma, xpos, misc, eng = c[1], c[2], c[4], c[9], c[10]
            if lemma not in ('_', ''): gl[(lemma, xpos, eng)] += 1
            P = re.search(r'(P\d{6})', misc)
            if P and P.group(1) in ids:
                rows.append((P.group(1), misc.rsplit('/', 1)[0], m, part, sent, form, None if lemma == '_' else lemma, xpos, None if eng == '_' else eng, c[12] if len(c) > 12 else None))
    G = pd.DataFrame([(l, x, e, n) for (l, x, e), n in gl.items()], columns=['lemma', 'pos', 'gw', 'n'])
    G = G.sort_values('n', ascending=False).drop_duplicates(['lemma', 'pos'])
    G.to_parquet(f'{WORK}/lemma_gloss_{m}.parquet', index=False); print(m, 'gloss table', len(G), flush=True)
T = pd.DataFrame(rows, columns=['P', 'project', 'model', 'part', 'sent', 'form', 'lemma', 'pos', 'gw', 'lang'])
T = T.drop_duplicates(['P', 'project', 'sent', 'form', 'lemma'], keep='first') if len(T) else T
print(T.groupby('model').P.nunique(), T.project.str.split('/').str[:2].str.join('/').value_counts().head(15))
check(T.P.isin(ids).all(), 'gold CoNLL-U tokens only for corpus tablets', texts=T.P.nunique())
T.to_parquet(f'{WORK}/gold_conllu_tokens.parquet', index=False)
manifest('02d_epsd2_gold', texts=int(T.P.nunique()), tokens=len(T))
