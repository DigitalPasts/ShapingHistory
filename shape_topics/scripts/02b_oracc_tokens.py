"""Step 2b. Tokens from the Oracc JSON dump (oracc-parser Zenodo 10.5281/zenodo.20625379, 138 project bundles).
For every text whose id is a P number in our corpus, write one row per word: project, line label, transliterated form,
and, where the editors lemmatized it, citation form (cf), guide word (gw), sense, POS, language.
Writes WORK/oracc_tokens.parquet and RES/02b_oracc_projects.csv (per project: texts in corpus, share lemmatized)."""
import zipfile, json, glob, os, re, pandas as pd
from _cfg import *
reset_checks()
ids = set(pd.read_parquet(f'{WORK}/corpus.parquet', columns=['P']).P)
rows = []; stat = []
def walk(n, ctx, out):
    if isinstance(n, dict):
        t = n.get('node')
        if t == 'd' and n.get('type') == 'line-start': ctx['line'] = n.get('label')
        elif t == 'l':
            f = n.get('f', {})
            out.append((ctx['line'], f.get('form', n.get('frag')), f.get('cf'), f.get('gw'), f.get('sense'), f.get('pos'), f.get('epos'), f.get('lang'), f.get('norm')))
        for v in n.get('cdl', []): walk(v, ctx, out)
for z in sorted(glob.glob(f'{DL}/oracc/jz/jsonzip/*.zip')):
    proj = os.path.basename(z)[:-4]; nt = nl = 0
    with zipfile.ZipFile(z) as Z:
        for nm in Z.namelist():
            m = re.search(r'corpusjson/(P\d{6})\.json$', nm)
            if not m or m.group(1) not in ids: continue
            try: j = json.loads(Z.read(nm))
            except Exception: continue
            out = []; walk(j, {'line': None}, out)
            if not out: continue
            nt += 1; lem = sum(1 for o in out if o[2]); nl += lem > 0
            rows += [(m.group(1), proj, k) + o for k, o in enumerate(out)]
    stat.append(dict(project=proj, texts_in_corpus=nt, lemmatized_texts=nl))
    if nt: print(proj, nt, nl, flush=True)
T = pd.DataFrame(rows, columns=['P', 'project', 'k', 'line', 'form', 'cf', 'gw', 'sense', 'pos', 'epos', 'lang', 'norm'])
S = pd.DataFrame(stat); S.to_csv(f'{RES}/02b_oracc_projects.csv', index=False)
check(len(T) > 0 and T.P.isin(ids).all(), 'Oracc tokens only for corpus tablets', tokens=len(T), texts=T.P.nunique())
T.to_parquet(f'{WORK}/oracc_tokens.parquet', index=False)
lt = T.groupby(['P', 'project']).cf.apply(lambda s: s.notna().mean())
print('texts', T.P.nunique(), 'text-project pairs', len(lt), 'lemmatized (>50% tokens)', (lt > .5).sum())
manifest('02b_oracc_tokens', tokens=len(T), texts=int(T.P.nunique()))
