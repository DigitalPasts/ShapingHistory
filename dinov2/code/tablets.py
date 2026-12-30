"""Silhouettes for DINOv2: six views per tablet, put together as a fat cross at the size asked for.

    python tablets.py                 unpacks the images once into dinov2/cache/ (2.2 GB) and checks the data

The drawing is the same as for the project's VAE, so both models see the same pictures: equal distance between the views, the
tablet filling the frame. In training, the edge views are made up to 20% thinner or thicker at random, because thickness
measured on the photographs is unreliable by about that much. Validation tablets stay as they are.
"""
import glob
import os
import zipfile
import cv2
import numpy as np
import pandas as pd
import torch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA, CACHE = f'{ROOT}/data', os.environ.get('DINO_CACHE', f'{ROOT}/cache')
BOX = [f'{v}_{k}' for v in ('obverse', 'reverse', 'top', 'bottom', 'left', 'right') for k in 'xywh']
MEAN, STD = (0.485, 0.456, 0.406), (0.229, 0.224, 0.225)      # what the published DINOv2 expects
COUNTS = dict(train=46652, test=13324, val=6667, test_only=481, excluded_modern_fake=70)
cv2.setNumThreads(1)


def table():
    return pd.read_csv(f'{DATA}/tablets.csv.gz', low_memory=False)


def make_cache():
    t = table()
    assert t.split.value_counts().to_dict() == COUNTS, 'tablets.csv.gz is not the split of 23 December 2026'
    assert t[~t.split.isin(['train', 'val'])][['period_class', 'genre_class']].isna().all().all(), 'test labels must not be here'
    assert t.groupby('group').split.nunique().max() == 1, 'near-identical tablets are in different sets'
    parts = {os.path.basename(n): z for p in glob.glob(f'{DATA}/silhouettes_part*.zip') for z in [zipfile.ZipFile(p)] for n in z.namelist()}
    assert set(parts) == set(t.file), 'silhouettes are missing; are all four zip files there?'
    os.makedirs(CACHE, exist_ok=True)
    out = np.lib.format.open_memmap(f'{CACHE}/bits.tmp.npy', 'w+', np.uint8, (len(t), 512, 64))
    for i, f in enumerate(t.file):
        a = cv2.imdecode(np.frombuffer(parts[f].read('silhouettes/' + f), np.uint8), 0)
        assert a.shape == (512, 512), f
        out[i] = np.packbits(a > 127, axis=1)
    out.flush()
    del out
    os.replace(f'{CACHE}/bits.tmp.npy', f'{CACHE}/bits.npy')
    print(len(t), 'tablets ready in', CACHE)


def compose(image, boxes, size, factor=1.0, faces_only=False):
    """One fat cross at `size` px. `boxes` is 6 x (x, y, w, h) in the 512 px image; `factor` makes the edge views thicker or thinner."""
    gap, margin = round(size / 64), round(size * 12 / 512)
    b = boxes.astype(float)
    w, h = b[:, 2].copy(), b[:, 3].copy()
    h[2:4] *= factor
    w[4:6] *= factor
    dx = b[:, 0] + b[:, 2] / 2 - b[0, 0] - b[0, 2] / 2
    dy = b[:, 1] + b[:, 3] / 2 - b[0, 1] - b[0, 3] / 2

    def place(f):
        W, H = np.maximum(1, np.round(w * f)), np.maximum(1, np.round(h * f))
        x, y = np.round(dx * f - W / 2), np.round(dy * f - H / 2)
        x[4], x[5] = x[0] - gap - W[4], x[0] + W[0] + gap
        y[2], y[3] = y[0] - gap - H[2], y[0] + H[0] + gap
        y[1] = (y[0] + H[0] if faces_only else y[3] + H[3]) + gap
        use = [0, 1] if faces_only else range(6)
        x0, y0 = min(x[i] for i in use), min(y[i] for i in use)
        return x, y, W, H, x0, y0, max(x[i] + W[i] for i in use) - x0, max(y[i] + H[i] for i in use) - y0, use

    room, f = size - 2 * margin, size / 512
    for _ in range(4):
        *_, tw, th, _ = place(f)
        extra = (gap if faces_only else 3 * gap) if th >= tw else 2 * gap
        f *= (room - extra) / (max(tw, th) - extra)
    while True:
        x, y, W, H, x0, y0, tw, th, use = place(f)
        if max(tw, th) <= room: break
        f *= .998
    out = np.zeros((size, size), np.uint8)
    ox, oy = (size - tw) // 2 - x0, (size - th) // 2 - y0
    for i in use:
        bx, by, bw, bh = boxes[i]
        part = cv2.resize(image[by:by + bh, bx:bx + bw], (int(W[i]), int(H[i])), interpolation=cv2.INTER_AREA)
        px, py = int(x[i] + ox), int(y[i] + oy)
        spot = out[py:py + part.shape[0], px:px + part.shape[1]]
        np.maximum(spot, part, out=spot)
    return out


def clash(boxes):
    """True when the box of one view reaches into another (about 0.3% of tablets); their thickness is not varied."""
    b = boxes.reshape(6, 4)
    return any(min(p[0] + p[2], q[0] + q[2]) > max(p[0], q[0]) and min(p[1] + p[3], q[1] + q[3]) > max(p[1], q[1])
               for i, p in enumerate(b) for q in b[i + 1:])


class Tablets(torch.utils.data.Dataset):
    """Pictures as uint8 (1, size, size), or whatever `view` makes of them. `labels`: Series id -> class number."""

    def __init__(self, splits, size=224, vary=0.0, faces_only=False, limit=None, labels=None, view=None, final_test=False):
        closed = set(splits) - {'train', 'val'}
        assert not closed or final_test, f'{closed}: the test set is closed until ShG opens it'
        t = table()
        k = t.split.isin(splits) & (True if labels is None else t.id.isin(labels.index))
        rows = np.flatnonzero(k)
        if limit: rows = np.sort(np.random.default_rng(0).choice(rows, min(limit, len(rows)), replace=False))
        self.rows, self.ids, self.split = rows, t.id.values[rows], t.split.to_numpy(object)[rows]
        v = pd.read_csv(f'{DATA}/views.csv.gz').set_index('id')
        self.boxes = v.loc[self.ids, BOX].values.astype(int)
        self.clash = np.array([clash(b) for b in self.boxes], bool)
        self.labels = None if labels is None else labels.loc[self.ids].values.astype(int)
        self.size, self.vary, self.faces_only, self.view, self.bits = size, vary, faces_only, view, None

    def __len__(self): return len(self.rows)

    def image(self, i, factor=1.0):
        if self.bits is None: self.bits = np.load(f'{CACHE}/bits.npy', mmap_mode='r')
        a = np.unpackbits(self.bits[self.rows[i]], axis=1) * 255
        if self.clash[i] and not self.faces_only:
            return cv2.resize(a, (self.size, self.size), interpolation=cv2.INTER_AREA)
        return compose(a, self.boxes[i].reshape(6, 4), self.size, factor, self.faces_only)

    def draw(self, i):
        """The tablet as training sees it: thickness changed anew each time."""
        return self.image(i, 1 + self.vary * (2 * torch.rand(1).item() - 1) if self.vary else 1.0)

    def __getitem__(self, i):
        if self.view: return self.view(self, i)
        x = torch.from_numpy(self.draw(i))[None]
        return x if self.labels is None else (x, self.labels[i])


def to_model(x, dev):
    """uint8 (n, 1, h, w) to the three normalised channels DINOv2 expects."""
    x = x.to(dev, non_blocking=True).float().div(255).expand(-1, 3, -1, -1)
    return (x - x.new_tensor(MEAN)[:, None, None]) / x.new_tensor(STD)[:, None, None]


if __name__ == '__main__':
    make_cache()
