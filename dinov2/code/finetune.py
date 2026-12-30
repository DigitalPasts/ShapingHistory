"""Step 2: train the whole published DINOv2 on period or genre labels.

    python finetune.py --task period --seed 0        writes ../runs/period_s0/

Weighted cross-entropy (rare classes count more), up to 10 epochs, stops after 3 without a better validation loss.
"""
import argparse
import json
import os
import time
import numpy as np
import pandas as pd
import torch
from torch.nn import functional as F
from model import NAME, Classifier, autocast, device
from tablets import Tablets, table, to_model

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--task', choices=['period', 'genre'], required=True); p.add_argument('--seed', type=int, default=0)
    p.add_argument('--epochs', type=int, default=10); p.add_argument('--patience', type=int, default=3); p.add_argument('--batch', type=int, default=64)
    p.add_argument('--lr', type=float, default=1e-5); p.add_argument('--head-lr', type=float, default=1e-3); p.add_argument('--workers', type=int, default=8)
    p.add_argument('--limit', type=int); p.add_argument('--tag', default=''); p.add_argument('--out', default='../runs')
    a = p.parse_args(); run = f'{a.out}/{a.task}_s{a.seed}' + (f'_{a.tag}' if a.tag else '')
    if os.path.exists(run + '/done'): raise SystemExit(run + ' is already finished')
    os.makedirs(run, exist_ok=True); torch.manual_seed(a.seed); np.random.seed(a.seed); dev = device()
    t = table().set_index('id'); c = t[t.split.isin(['train', 'val'])][a.task + '_class'].dropna(); n = c[t.split.loc[c.index] == 'train'].value_counts()
    classes = sorted(n.index); y = c.map({k: i for i, k in enumerate(classes)})
    w = torch.tensor([n.sum() / len(n) / n[k] for k in classes], dtype=torch.float32, device=dev)
    tr, va = Tablets(['train'], vary=.2, labels=y, limit=a.limit), Tablets(['val'], labels=y, limit=a.limit and max(32, a.limit // 7))
    kw = dict(num_workers=a.workers, persistent_workers=a.workers > 0, pin_memory=dev == 'cuda')
    dl, vl = torch.utils.data.DataLoader(tr, a.batch, shuffle=True, drop_last=True, **kw), torch.utils.data.DataLoader(va, 128, **kw)
    json.dump(dict(vars(a), kind='finetuned', start=NAME, classes=classes, device=dev, torch=torch.__version__, train=len(tr), val=len(va)), open(run + '/settings.json', 'w'), indent=1)
    m = Classifier(len(classes)).to(dev)
    opt = torch.optim.AdamW([dict(params=m.net.parameters(), lr=a.lr), dict(params=m.head.parameters(), lr=a.head_lr)], weight_decay=.05)
    best, since, log = np.inf, 0, []
    for ep in range(1, a.epochs + 1):
        m.train(); t0, S = time.time(), []
        for x, k in dl:
            with autocast(dev): o = m(to_model(x, dev))
            loss = F.cross_entropy(o.float(), k.to(dev), w)
            if not torch.isfinite(loss): raise SystemExit('the loss is no longer a number; stopped')
            opt.zero_grad(set_to_none=True); loss.backward(); torch.nn.utils.clip_grad_norm_(m.parameters(), 1.); opt.step(); S.append(loss.item())
        m.eval(); O, K = [], []
        with torch.no_grad(), autocast(dev):
            for x, k in vl: O.append(m(to_model(x, dev)).float().cpu()); K.append(k)
        O, K = torch.cat(O), torch.cat(K); v = F.cross_entropy(O, K, w.cpu()).item()
        bal = pd.Series((O.argmax(1) == K).numpy().astype(float)).groupby(K.numpy()).mean().mean()
        log.append(dict(epoch=ep, train_loss=np.mean(S), val_loss=v, val_balanced_accuracy=bal, seconds=time.time() - t0))
        print({k: round(float(x), 4) for k, x in log[-1].items()}, flush=True); pd.DataFrame(log).to_csv(run + '/log.csv', index=False)
        if v < best: best, since = v, 0; torch.save(m.state_dict(), run + '/best.pt')
        else:
            since += 1
            if since >= a.patience: print('stopped: no improvement in', a.patience, 'epochs'); break
    open(run + '/done', 'w').write(f'{ep} epochs, best validation loss {best}\n')
