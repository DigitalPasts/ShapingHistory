"""Turn every training and validation tablet into 1536 numbers with one model.

    python embed.py --model published --size 224 --out ../runs/published_224
    python embed.py --model ../runs/adapted_s0 --out ../runs/adapted_s0
    python embed.py --model published --size 224 --faces-only --out ../runs/published_224_faces

Writes OUT/features.npz (ids, split, features as float16, and logits for a fine-tuned model). `--final-test` encodes the test
tablets instead, into OUT/features_test.npz: only after ShG has opened the test set.
"""
import argparse
import os
import time
import numpy as np
import torch
from model import autocast, device, features, load
from tablets import Tablets, to_model

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--model', required=True); p.add_argument('--out', required=True); p.add_argument('--size', type=int, default=224)
    p.add_argument('--faces-only', action='store_true'); p.add_argument('--batch', type=int, default=128); p.add_argument('--workers', type=int, default=8)
    p.add_argument('--limit', type=int); p.add_argument('--final-test', action='store_true')
    a = p.parse_args()
    out = f"{a.out}/features{'_test' if a.final_test else ''}.npz"
    if os.path.exists(out): raise SystemExit(out + ' is already there')
    dev = device(); net, head = load(a.model); net.to(dev)
    if head: head.to(dev)
    d = Tablets(['test', 'test_only'] if a.final_test else ['train', 'val'], a.size, faces_only=a.faces_only, limit=a.limit, final_test=a.final_test)
    F, L, t0 = [], [], time.time()
    with torch.inference_mode(), autocast(dev):
        for x in torch.utils.data.DataLoader(d, a.batch, num_workers=a.workers):
            f = features(net, to_model(x, dev)).float(); F.append(f.cpu().numpy().astype(np.float16))
            if head: L.append(head(f).float().cpu().numpy())
    F = np.concatenate(F); assert np.isfinite(F).all()
    os.makedirs(a.out, exist_ok=True)
    np.savez(out, ids=d.ids, split=np.array(list(d.split), 'U'), features=F, **(dict(logits=np.concatenate(L)) if head else {}))
    print(out, F.shape, f'{time.time() - t0:.0f} s')
