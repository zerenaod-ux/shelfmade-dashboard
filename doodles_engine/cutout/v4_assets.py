"""Doodles cut-out v4 assets (2026-12-14): turn the free Kaggle stills (FLUX.2 klein edits of the approved frame)
into aligned character layers.
- every still is aligned to ref_base.png (ECC affine on the unchanged room)
- people are cut out with rembg (u2net_human_seg, CPU)
- Leo and Mia are split with a watershed from two seeds; in a still where only one character changed, the other one
  is taken from the reference so both stay identical between poses
Output dir: leo_<pose>.png, mia_<pose>.png (RGBA, 1080x1920, same frame as the reference), plate_<name>.png (1080x1920).
usage: python v4_assets.py <ref_base.png> <stills dir ...> <out dir>"""
import sys, glob, os
from pathlib import Path
import numpy as np, cv2
from PIL import Image
from rembg import new_session, remove

W, H = 1080, 1920
SEED = {'leo': (260, 1000), 'mia': (820, 1000)}
_s = None


def person_mask(bgr):
    global _s
    _s = _s or new_session('u2net_human_seg')
    m = np.array(remove(Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)), session=_s, only_mask=True, post_process_mask=True))
    # keep the two biggest blobs (drops bits of furniture)
    n, lab, st, _ = cv2.connectedComponentsWithStats((m > 127).astype(np.uint8))
    keep = np.zeros_like(m)
    order = sorted(range(1, n), key=lambda i: -st[i, cv2.CC_STAT_AREA])[:2]
    for i in order:
        if st[i, cv2.CC_STAT_AREA] > 20000: keep[lab == i] = 1
    return (m.astype(np.float32) / 255.0) * keep


def align(img, ref):
    a = cv2.resize(img, (W, H), interpolation=cv2.INTER_AREA)
    g1 = cv2.cvtColor(ref, cv2.COLOR_BGR2GRAY).astype(np.float32)
    g2 = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY).astype(np.float32)
    M = np.eye(2, 3, dtype=np.float32)
    try:
        _, M = cv2.findTransformECC(g1, g2, M, cv2.MOTION_AFFINE, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 100, 1e-5), None, 5)
    except cv2.error:
        pass
    return cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_LINEAR + cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)


def split(bgr, m):
    """Erode the people mask until Leo and Mia come apart, then grow each one back inside the mask (geodesic)."""
    mb = (m > 0.5).astype(np.uint8)
    lab = None
    for k in range(3, 120, 4):
        e = cv2.erode(mb, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
        n, l, st, cen = cv2.connectedComponentsWithStats(e)
        big = [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] > 4000]
        if len(big) >= 2:
            big = sorted(big, key=lambda i: -st[i, cv2.CC_STAT_AREA])[:2]
            big = sorted(big, key=lambda i: cen[i][0])
            lab = np.zeros(mb.shape, np.int32)
            lab[l == big[0]] = 1; lab[l == big[1]] = 2
            break
    if lab is None:
        xs = np.arange(mb.shape[1])[None, :].repeat(mb.shape[0], 0)
        return {'leo': (mb > 0) & (xs < 540), 'mia': (mb > 0) & (xs >= 540)}
    k3 = np.ones((3, 3), np.uint8)
    for _ in range(200):
        grown = False
        for v in (1, 2):
            d = cv2.dilate((lab == v).astype(np.uint8), k3) & mb & (lab == 0)
            if d.any(): lab[d > 0] = v; grown = True
        if not grown: break
    return {'leo': lab == 1, 'mia': lab == 2}


def soft(region, m):
    r = cv2.dilate(region.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(np.float32)
    r = cv2.GaussianBlur(r, (0, 0), 1.0)
    return np.clip(m * r, 0, 1)


def rgba(bgr, a):
    out = np.dstack([bgr, (a * 255).astype(np.uint8)])
    return out


def main(ref_path, dirs, out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    ref = cv2.imread(ref_path)
    rm = person_mask(ref); rs = split(ref, rm)
    base = {w: soft(rs[w], rm) for w in ('leo', 'mia')}
    for w in base: cv2.imwrite(str(out / f'{w}_base.png'), rgba(ref, base[w]))
    for d in dirs:
        for f in sorted(glob.glob(f'{d}/*.png')):
            name = Path(f).stem
            img = cv2.imread(f)
            if name.startswith('plate_'):
                cv2.imwrite(str(out / f'{name}.png'), cv2.resize(img, (W, H), interpolation=cv2.INTER_AREA)); continue
            who = name.split('_')[0]
            if who not in base: continue
            other = 'mia' if who == 'leo' else 'leo'
            v = align(img, ref)
            m = person_mask(v)
            sp = split(v, m)
            mine = sp[who]
            cv2.imwrite(str(out / f'{name}.png'), rgba(v, soft(mine, m)))
            print('ok', name, int(mine.sum()))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2:-1], sys.argv[-1])
