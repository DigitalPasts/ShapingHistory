"""Step 1: go on training the published DINOv2 on the silhouettes, without any label (self-distillation as in DINO; only small LoRA
layers change). A light version for one GPU, not Meta's own training code.

    python adapt.py --seed 0 [--epochs 5] [--batch 64] [--lr 1e-4]        writes ../runs/adapted_s0/

A student sees 2 large and 6 small cut-outs of a tablet; a teacher, the slow average of the student, sees the 2 large ones; the
student learns to give the teacher's answer. What is different from photographs, on purpose:
- cut-outs keep their proportions and are never mirrored: proportions and the two sides are what we study;
- no colour changes or blur, because a silhouette has none;
- each cut-out comes from its own redrawing with edges up to 20% thinner or thicker.
Only training tablets are used to learn. Validation tablets give a loss without labels and a check that the numbers do not collapse.
"""
import argparse
import copy
import json
import math
import os
import time
import cv2
import numpy as np
import pandas as pd
import torch
from torch import nn
from torch.nn import functional as F
from model import NAME, add_lora, autocast, device, features, lora_state, published
from tablets import Tablets, to_model

LARGE, SMALL, N_SMALL = 224, 98, 6


def cutout(a, size, low, high):
    """A square piece with `low` to `high` of the picture's area, drawn again until it holds some tablet."""
    n = len(a)
    for _ in range(10):
        s = int(n * math.sqrt(low + (high - low) * torch.rand(1).item()))
        x, y = (int(torch.randint(0, n - s + 1, (1,))) for _ in 'xy')
        c = a[y:y + s, x:x + s]
        if c.mean() > 255 * .1: break
    return torch.from_numpy(cv2.resize(c, (size, size), interpolation=cv2.INTER_AREA if size < s else cv2.INTER_LINEAR))[None]


def views(d, i):
    return (torch.stack([cutout(d.draw(i), LARGE, .5, 1) for _ in range(2)]),
            torch.stack([cutout(d.draw(i), SMALL, .1, .4) for _ in range(N_SMALL)]))


class Head(nn.Module):
    def __init__(self, out=4096):
        super().__init__()
        self.mlp = nn.Sequential(nn.Linear(768, 2048), nn.GELU(), nn.Linear(2048, 2048), nn.GELU(), nn.Linear(2048, 256))
        self.last = nn.Parameter(torch.randn(256, out))

    def forward(self, x): return F.normalize(self.mlp(x), dim=1) @ F.normalize(self.last, dim=0)


@torch.no_grad()
def even(x, temp, steps=3):
    """Teacher targets spread evenly over the prototypes (Sinkhorn-Knopp), which prevents collapse."""
    x = x.float(); q = ((x - x.max()) / temp).exp()
    for _ in range(steps):
        q = q / q.sum(0, keepdim=True).clamp(min=1e-12) / q.shape[1]
        q = q / q.sum(1, keepdim=True).clamp(min=1e-12) / q.shape[0]
    return q * q.shape[0]


def spread(x):
    """KoLeo loss: pushes each tablet away from its nearest neighbour in the batch."""
    x = F.normalize(x.float(), dim=1); s = x @ x.T
    s = s.masked_fill(torch.eye(len(x), dtype=torch.bool, device=x.device), -2)
    return -(torch.linalg.vector_norm(x - x[s.argmax(1)], dim=1) + 1e-8).log().mean()


def distil(net, head, teacher, thead, big, small, dev, temp):
    """Loss of one batch. big (n, 2, 1, 224, 224), small (n, 6, 1, 98, 98), uint8."""
    n = len(big)
    b = to_model(big.transpose(0, 1).flatten(0, 1), dev)
    with autocast(dev):
        with torch.no_grad(): t = thead(teacher.forward_features(b)[:, 0])
        cb = net.forward_features(b)[:, 0]
        cs = net.forward_features(to_model(small.transpose(0, 1).flatten(0, 1), dev))[:, 0]
        s = head(torch.cat([cb, cs]))
    t = [even(k, temp) for k in t.chunk(2)]
    s = (s.float() / .1).log_softmax(1).split(n)
    pairs = [(i, j) for i in range(2) for j in range(len(s)) if i != j]
    loss = -sum((t[i] * s[j]).sum(1).mean() for i, j in pairs) / len(pairs)
    return loss, sum(spread(c) for c in cb.chunk(2)) / 2


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--seed', type=int, default=0); p.add_argument('--epochs', type=int, default=5); p.add_argument('--batch', type=int, default=64)
    p.add_argument('--lr', type=float, default=1e-4); p.add_argument('--rank', type=int, default=8); p.add_argument('--workers', type=int, default=8)
    p.add_argument('--limit', type=int); p.add_argument('--tag', default=''); p.add_argument('--out', default='../runs')
    a = p.parse_args(); run = f'{a.out}/adapted_s{a.seed}' + (f'_{a.tag}' if a.tag else '')
    if os.path.exists(run + '/done'): raise SystemExit(run + ' is already finished')
    os.makedirs(run, exist_ok=True); torch.manual_seed(a.seed); np.random.seed(a.seed); dev = device()
    tr = Tablets(['train'], 448, vary=.2, limit=a.limit, view=views); va = Tablets(['val'], 448, limit=a.limit and max(32, a.limit // 7), view=views)
    kw = dict(num_workers=a.workers, persistent_workers=a.workers > 0, drop_last=True, pin_memory=dev == 'cuda')
    dl, vl = torch.utils.data.DataLoader(tr, a.batch, shuffle=True, **kw), torch.utils.data.DataLoader(va, min(a.batch, len(va)), **kw)
    net, head = add_lora(published(), a.rank).to(dev), Head().to(dev)
    teacher, thead = copy.deepcopy(net).requires_grad_(False), copy.deepcopy(head).requires_grad_(False)
    json.dump(dict(vars(a), kind='adapted', start=NAME, device=dev, torch=torch.__version__, train=len(tr)), open(run + '/settings.json', 'w'), indent=1)
    lora = [q for q in net.parameters() if q.requires_grad]
    opt = torch.optim.AdamW([dict(params=lora, lr=a.lr, base=a.lr), dict(params=head.parameters(), lr=a.lr * 5, base=a.lr * 5)], weight_decay=.04)
    total, warm, step, log = a.epochs * len(dl), max(1, len(dl) // 2), 0, []
    for ep in range(1, a.epochs + 1):
        t0, S = time.time(), []
        for big, small in dl:
            part = step / total; up = min(1, (step + 1) / warm)
            for g in opt.param_groups: g['lr'] = g['base'] * up * (.01 + .99 * (1 + math.cos(math.pi * part)) / 2)
            loss, kol = distil(net, head, teacher, thead, big, small, dev, .04 + .03 * min(1, 3 * part))
            if not torch.isfinite(loss + kol): raise SystemExit('the loss is no longer a number; stopped')
            opt.zero_grad(set_to_none=True); (loss + .1 * kol).backward()
            torch.nn.utils.clip_grad_norm_(lora + list(head.parameters()), 3.); opt.step()
            m = 1 - (1 - .996) * (1 + math.cos(math.pi * part)) / 2
            with torch.no_grad():
                for q, k in zip([*teacher.parameters(), *thead.parameters()], [*net.parameters(), *head.parameters()]):
                    if k.requires_grad: q.lerp_(k, 1 - m)
            S.append(loss.item()); step += 1
        torch.manual_seed(10_000)      # the same validation cut-outs in every epoch
        with torch.no_grad():
            V = [distil(net, head, teacher, thead, b, s, dev, .07)[0].item() for b, s in vl]
            f = torch.cat([features(teacher, to_model(b[:, 0], dev)).float().cpu() for b, _ in vl])
        torch.manual_seed(a.seed * 1000 + ep)
        # feature_spread: near 0 means every tablet gets the same numbers (collapse)
        log.append(dict(epoch=ep, train_loss=np.mean(S), val_loss=np.mean(V), feature_spread=F.normalize(f, dim=1).std(0).mean().item() * f.shape[1] ** .5, seconds=time.time() - t0))
        print({k: round(float(v), 4) for k, v in log[-1].items()}, flush=True)
        pd.DataFrame(log).to_csv(run + '/log.csv', index=False)
        torch.save(lora_state(teacher), run + '/best.pt')      # fixed length: the last epoch counts
    open(run + '/done', 'w').write(f'{a.epochs} epochs\n')
