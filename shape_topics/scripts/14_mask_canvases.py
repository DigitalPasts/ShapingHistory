"""Step 14. Normalised outline canvases from the silhouette masks, for average-outline figures.
Masks: Zenodo 10.5281/zenodo.12787746 images_b_w_tablets.zip (md5 1af7a1eaf5ac2c2b23879292025cbc02), unzipped in DL/masks.
Per tablet (same view finding as the package's script 56): obverse = upper of the two largest views; right edge view = the
side view to the right of the obverse. Both are scaled by the SAME factor so that the obverse is OW px wide (photos share no
scale, so outlines show proportions, not size): obverse on a H x OW canvas, edge on a H x EW canvas, centred.
Writes WORK/canvases.npz (ids, obverse uint8, edge uint8) for the analysed tablets with silhouette measures."""
import os, numpy as np, pandas as pd, cv2
from concurrent.futures import ProcessPoolExecutor
from _cfg import *
reset_checks()
IMG = f'{DL}/masks/images_b_w_tablets'; H, OW, EW = 96, 40, 28
def place(crop, f, W):
    h, w = crop.shape; nh, nw = max(1, int(round(h * f))), max(1, int(round(w * f)))
    if nh > H or nw > W: s = min(H / nh, W / nw); nh, nw = max(1, int(nh * s)), max(1, int(nw * s))
    r = cv2.resize(crop.astype(np.uint8) * 255, (nw, nh), interpolation=cv2.INTER_AREA)
    out = np.zeros((H, W), np.uint8); y0, x0 = (H - nh) // 2, (W - nw) // 2; out[y0:y0 + nh, x0:x0 + nw] = r; return out
def one(pid):
    f = f'{IMG}/{pid:06d}.png'
    if not os.path.exists(f): return None
    a = cv2.imread(f, 0) > 127
    if a.mean() > .5: a = ~a
    n, lab, st, cen = cv2.connectedComponentsWithStats(a.astype(np.uint8))
    if n < 2: return None
    comp = sorted([i for i in range(1, n) if st[i, 4] > .02 * st[1:, 4].max()], key=lambda i: -st[i, 4])[:6]
    if len(comp) < 4: return None
    obv = min(comp[:2], key=lambda i: cen[i, 1]); rev = max(comp[:2], key=lambda i: cen[i, 1])
    ox, oy, ow, oh = st[obv, :4]
    right = [i for i in comp if i not in (obv, rev) and cen[i, 0] > ox + ow]
    if not right: return None
    e = max(right, key=lambda i: st[i, 4]); ex, ey, ew, eh = st[e, :4]
    fac = OW / ow
    O = place(lab[oy:oy + oh, ox:ox + ow] == obv, fac, OW); E = place(lab[ey:ey + eh, ex:ex + ew] == e, fac, EW)
    return pid, O, E
if __name__ == '__main__':
    from _design import load
    d = load(require_geom=True); ids = sorted(d.id.astype(int).unique())
    check(os.path.isdir(IMG), 'mask folder present (download Zenodo 12787746 images_b_w_tablets.zip to DL/masks)')
    with ProcessPoolExecutor(4) as ex: out = [r for r in ex.map(one, ids, chunksize=300) if r]
    check(len(out) > .9 * len(ids), 'outline canvases for >90% of analysed tablets with measures', n=len(out), of=len(ids))
    np.savez_compressed(f'{WORK}/canvases.npz', ids=np.array([o[0] for o in out]), obv=np.stack([o[1] for o in out]), edge=np.stack([o[2] for o in out]))
    manifest('14_mask_canvases', n=len(out))
    print(len(out), 'of', len(ids))
