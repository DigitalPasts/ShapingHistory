"""eBL script periods for our photographed tablets, with the Early/Late modifier and eBL's own 'uncertain' flag
(ShG, 18 Dec 2026: eBL as a fifth period scheme, tablet by tablet). eBL keys come from CDLI's external-resource links
(data/derived/dating/ebl_dates.csv.gz, script 98h). Public API www.ebl.lmu.de/api/fragments/<number>.
Usage: python3 131_ebl_script_periods.py <worker> <n_workers>  (resumable; WORK/ebl131/ebl_<w>.jsonl)
       python3 131_ebl_script_periods.py merge  -> data/derived/periodo/ebl_script_periods.csv.gz"""
from _paths import WORK
import json, os, sys, time, requests, pandas as pd
API = 'https://www.ebl.lmu.de/api/fragments/'; D = f'{WORK}/ebl131'; os.makedirs(D, exist_ok=True)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../data/derived/periodo/ebl_script_periods.csv.gz')
if sys.argv[1] == 'merge':
    rows = [json.loads(l) for f in sorted(os.listdir(D)) if f.endswith('.jsonl') for l in open(f'{D}/{f}') if l.strip()]
    X = pd.DataFrame(rows).drop_duplicates('id'); X.to_csv(OUT, index=False); print(len(X), X.status.value_counts().to_dict()); sys.exit()
w, n = int(sys.argv[1]), int(sys.argv[2])
E = pd.read_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../data/derived/dating/ebl_dates.csv.gz'))[['id', 'period', 'ebl']]
E = E[E.ebl.notna()].drop_duplicates('id').sort_values('id').iloc[w::n]
out = f'{D}/ebl_{w}.jsonl'; done = {json.loads(l)['id'] for l in open(out)} if os.path.exists(out) else set()
S = requests.Session(); S.headers['User-Agent'] = 'shaping-history-research (period metadata)'
f = open(out, 'a'); k = 0
for r in E.itertuples():
    if r.id in done: continue
    rec = {'id': int(r.id), 'period_cdli': r.period, 'ebl': r.ebl, 'status': 'error'}
    for attempt in range(4):
        try:
            x = S.get(API + requests.utils.quote(str(r.ebl), safe=''), timeout=60); rec['status'] = x.status_code
            if x.status_code == 200:
                s = x.json().get('script') or {}
                rec.update(ebl_period=s.get('period'), ebl_modifier=s.get('periodModifier'), ebl_uncertain=s.get('uncertain'),
                           ebl_legacy=x.json().get('legacyScript')); break
            if x.status_code in (400, 404): break
        except Exception: pass
        time.sleep(5 * (attempt + 1))
    f.write(json.dumps(rec, ensure_ascii=False) + '\n'); k += 1
    if k % 500 == 0: f.flush(); print(w, k, flush=True)
    time.sleep(0.2)
f.close(); print('worker', w, 'done', k)
