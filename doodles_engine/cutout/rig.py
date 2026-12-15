"""Leo & Mia cut-out rig (owner request 2026-12-14, final version after the 4/10 review).

The characters are cut once from an approved Doodles frame so they look exactly the same. Parts:
  body (torso + legs), head (with the neck, down under the collar), collar (the fabric around the neck, drawn ON
  TOP of the head so the neck joint is never visible), upper arm and forearm+hand of one arm (Leo's right-hand arm
  on screen, Mia's outer arm), with the elbow hidden under the upper arm.
Face moves only the character's REAL pixels, never drawn shapes:
  blink   = the real upper lid and lash line slide down over the eye (closed = lid skin), same size and place;
  wide    = the real eye area scaled a little (max 6%); brows = the real brow area lifted;
  look    = the real iris shifted inside the eye opening;
  mouth   = jaw drop: the real lower lip and chin move down under the real mouth line; the gap is filled with
            a mouth inside (dark, top teeth, tongue). Closed = the original frame, pixel for pixel.
Limits keep it believable: head tilt max 3 degrees around the base of the neck.
"""
import math
import numpy as np, cv2

W, H = 1080, 1920
HEAD_MAX = 3.0

RIG = {
    'leo': {
        'head': [(100, 290), (590, 290), (590, 690), (470, 735), (400, 778), (338, 770), (260, 745), (200, 722), (100, 700)],
        'neck': [(205, 740), (338, 768), (332, 800), (320, 850), (288, 862), (270, 832), (238, 800), (200, 780)],
        'band': (190, 760, 480, 945), 'pivot': (300, 868),
        'eyes': [(317, 574, 30, 20), (422, 582, 22, 20)], 'brows': [(313, 522, 40), (430, 528, 34)],
        'mouth': (306, 409, 0, 0, 22), 'mpts': [(306, 669), (318, 676), (330, 682), (352, 690), (372, 693), (392, 692), (409, 688)],
        'arm': None,   # both Leo arms are unusable as separate pieces: the left one is cut by the frame edge, the right one is seen edge-on
        'shoulder': None, 'elbow': None, 'cuff': None, 'foot': (265, 1920), 'waist': (265, 1585),
        'hands': [(125, 1690, 95, 110), (488, 1640, 52, 90)],
    },
    'mia': {
        'head': [(615, 405), (1075, 405), (1075, 845), (965, 865), (880, 835), (830, 818), (705, 818), (645, 848), (600, 805)],
        'neck': None,   # Mia's neck is found by skin colour inside the band
        'band': (660, 815, 950, 965), 'pivot': (800, 905), 'skin_at': (800, 830),
        'eyes': [(692, 652, 30, 22), (817, 645, 33, 19)], 'brows': [(700, 596, 42), (815, 592, 44)],
        'mouth': (708, 804, 0, 0, 17), 'mpts': [(708, 731), (728, 735), (750, 737), (775, 734), (790, 729), (804, 722)],
        'arm': [(870, 860), (1000, 868), (1050, 930), (1063, 1100), (1063, 1300), (1061, 1450), (1056, 1546), (985, 1560),
                (968, 1640), (955, 1726), (903, 1723), (896, 1640), (899, 1560), (889, 1540), (887, 1400), (879, 1200),
                (874, 1000), (866, 900)],
        'shoulder': (955, 915), 'elbow': (968, 1262), 'cuff': 1545, 'foot': (800, 1920), 'waist': (800, 1540),
        'hands': [(585, 1640, 55, 95)],
    },
}


def poly_mask(pts, blur=1.2):
    m = np.zeros((H, W), np.float32); cv2.fillPoly(m, [np.array(pts, np.int32)], 1.0, cv2.LINE_AA)
    return cv2.GaussianBlur(m, (0, 0), blur) if blur else m


def crop(img):
    yy, xx = np.where(img[:, :, 3] > 2)
    x0, x1, y0, y1 = xx.min(), xx.max() + 1, yy.min(), yy.max() + 1
    return img[y0:y1, x0:x1].copy(), (int(x0), int(y0))


def with_alpha(full, m):
    out = full.copy(); out[:, :, 3] = np.clip(full[:, :, 3].astype(np.float32) * m, 0, 255).astype(np.uint8); return out


def mouth_line(full, box):
    """The real mouth line: the darkest pixel per column inside the box (smoothed)."""
    x0, x1, y0, y1, _ = box
    g = cv2.cvtColor(full[:, :, :3], cv2.COLOR_BGR2GRAY).astype(np.float32)
    g = cv2.GaussianBlur(g, (0, 0), 1.2)
    xs = np.arange(x0, x1); ys = np.array([y0 + int(np.argmin(g[y0:y1, x])) for x in xs], np.float32)
    ys = np.convolve(np.pad(ys, 4, mode='edge'), np.ones(9) / 9, 'valid')
    return xs, ys


def load(name, full):
    r = RIG[name]
    hm = poly_mask(r['head'])
    bx0, by0, bx1, by1 = r['band']
    band = np.zeros((H, W), np.float32); band[by0:by1, bx0:bx1] = 1; band = cv2.GaussianBlur(band, (0, 0), 3)
    if r['neck']:
        nm = poly_mask(r['neck'], 1.5)
    else:   # skin by colour inside the band (Mia)
        lab = cv2.cvtColor(full[:, :, :3], cv2.COLOR_BGR2LAB).astype(np.float32)
        sx, sy = r['skin_at']; s = lab[sy - 4:sy + 4, sx - 4:sx + 4].reshape(-1, 3).mean(0)
        d = np.sqrt(((lab - s)[:, :, 1:] ** 2).sum(2))
        nm = ((d < 12).astype(np.float32) * (band > 0.5)).astype(np.float32)
        nm = cv2.morphologyEx(nm, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)); nm = cv2.GaussianBlur(nm, (0, 0), 1.5)
    headneck = np.maximum(hm, nm)
    am = poly_mask(r['arm'], 1.0) if r['arm'] else np.zeros((H, W), np.float32)
    collar = band * (1 - headneck) * (1 - hm) * (1 - am)
    # arm pieces
    ex, ey = r['elbow'] if r['elbow'] else (0, 0)
    yy = np.arange(H, dtype=np.float32)[:, None]
    upper_w = np.clip((ey + 28 - yy) / 12, 0, 1); lower_w = np.clip((yy - (ey - 30)) / 6, 0, 1)
    arm_up = am * upper_w; arm_lo = am * lower_w
    # body: everything else; under the arm a mirrored strip of torso so a raised arm shows clothing, not a hole
    body = full.copy()
    armbin = (am > 0.5).astype(np.uint8)
    fill = np.zeros((H, W), np.float32)
    for y in range(H if r['arm'] else 0):
        xs = np.where(armbin[y])[0]
        if len(xs) < 3: continue
        bxe = xs[0]
        reach = 42 if y <= r['cuff'] else 140   # v3: under the hand the jeans continue (mirrored), so a moving arm never shows a hole
        for x in range(bxe, min(bxe + reach, xs[-1] + 1)):
            sx = 2 * bxe - x
            if 0 <= sx < W:
                body[y, x, :3] = full[y, sx, :3]; fill[y, x] = 1.0
    fill = cv2.GaussianBlur(fill, (0, 0), 1.5)
    body_alpha_mul = np.clip((1 - am) + fill, 0, 1)
    inner = cv2.erode((headneck > 0.5).astype(np.uint8), np.ones((21, 21), np.uint8)).astype(np.float32)
    inner = cv2.GaussianBlur(inner, (0, 0), 3)
    body = with_alpha(body, body_alpha_mul * (1 - inner))
    # extend the jeans downward so jumps never show the bottom cut
    def extend(img, o):
        if o[1] + img.shape[0] < H - 2: return img
        ext = np.repeat(img[-6:-5], 700, axis=0).astype(np.float32)
        ext[:, :, :3] *= np.linspace(1.0, 0.82, 700, dtype=np.float32)[:, None, None]
        return np.vstack([img, ext.astype(np.uint8)])
    P = {'name': name, 'rig': r}
    wy = r['waist'][1]
    yy2 = np.arange(H, dtype=np.float32)[:, None]
    hands = np.zeros((H, W), np.float32)
    for (hx, hy, ha, hb) in r.get('hands', []):
        cv2.ellipse(hands, (hx, hy), (ha, hb), 0, 0, 360, 1.0, -1)
    hands = cv2.GaussianBlur(hands, (0, 0), 4)
    up = np.broadcast_to(np.clip((wy + 22 - yy2) / 8, 0, 1), (H, W))
    torso = with_alpha(body, np.maximum(up, hands))            # hands travel with the arms
    core = cv2.GaussianBlur(cv2.erode((hands > 0.5).astype(np.uint8), np.ones((15, 15), np.uint8)).astype(np.float32), (0, 0), 1.5)
    legs = with_alpha(body, np.broadcast_to(np.clip((yy2 - (wy - 40)) / 8, 0, 1), (H, W)) * (1 - core))   # full cover under the hand's soft edge
    img, o = crop(torso); P['torso'], P['torso_o'] = img, o
    img, o = crop(legs); P['legs'], P['legs_o'] = extend(img, o), o
    for key, m in (('body', None), ('head', headneck), ('collar', collar), ('arm_up', arm_up), ('arm_lo', arm_lo)):
        if key.startswith('arm') and not r['arm']:
            P[key] = None; continue
        layer = body if key == 'body' else with_alpha(full, m)
        img, o = crop(layer)
        if key == 'body': img = extend(img, o)
        P[key], P[key + '_o'] = img, o
    xs = np.arange(r['mouth'][0], r['mouth'][1] + 1, dtype=np.float32)   # the real mouth line, traced by hand
    P['mline'] = (xs, np.interp(xs, [p[0] for p in r['mpts']], [p[1] for p in r['mpts']]).astype(np.float32))
    return P


# ---------------- face (real pixels only) ----------------
def _remap_patch(img, x0, y0, x1, y1, fy, fx=None):
    """fy/fx(X, Y) return source coords (full-canvas space) for a patch of the head layer (head offset already removed)."""
    x0, y0 = max(0, x0), max(0, y0); x1, y1 = min(img.shape[1], x1), min(img.shape[0], y1)
    if x1 <= x0 or y1 <= y0: return
    X, Y = np.meshgrid(np.arange(x0, x1, dtype=np.float32), np.arange(y0, y1, dtype=np.float32))
    sy = fy(X, Y); sx = fx(X, Y) if fx else X
    img[y0:y1, x0:x1] = cv2.remap(img, sx, sy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def face(P, mouth=0.0, blink=0.0, wide=0.0, brow=0.0, look=0.0):
    img = P['head'].copy(); ox, oy = P['head_o']; r = P['rig']
    src = img.copy()
    if brow > 0.01:
        for (bx, by, bw) in r['brows']:
            cx, cy = bx - ox, by - oy; lift = 9 * brow
            def fy(X, Y, cx=cx, cy=cy, bw=bw, lift=lift):
                w = np.clip(1 - ((X - cx) / (bw * 1.35)) ** 2 - ((Y - cy) / 30.0) ** 2, 0, 1) ** 0.7
                return Y + lift * w
            _remap_patch(img, int(cx - bw * 1.4), int(cy - 34), int(cx + bw * 1.4), int(cy + 34), fy)
    if wide > 0.01:
        for (ex, ey, a, b) in r['eyes']:
            cx, cy = ex - ox, ey - oy; s = 1 + 0.06 * wide
            def fy(X, Y, cx=cx, cy=cy, a=a, b=b, s=s):
                w = np.clip(1 - ((X - cx) / (a * 1.6)) ** 2 - ((Y - cy) / (b * 1.9)) ** 2, 0, 1) ** 0.5
                return cy + (Y - cy) / (1 + (s - 1) * w)
            def fx(X, Y, cx=cx, cy=cy, a=a, b=b, s=s):
                w = np.clip(1 - ((X - cx) / (a * 1.6)) ** 2 - ((Y - cy) / (b * 1.9)) ** 2, 0, 1) ** 0.5
                return cx + (X - cx) / (1 + (s - 1) * w)
            _remap_patch(img, int(cx - a * 1.7), int(cy - b * 2), int(cx + a * 1.7), int(cy + b * 2), fy, fx)
    if abs(look) > 0.01:
        for (ex, ey, a, b) in r['eyes']:
            cx, cy = ex - ox, ey - oy; dx = look * a * 0.28
            def fx(X, Y, cx=cx, cy=cy, a=a, b=b, dx=dx):
                w = np.clip(1 - ((X - cx) / (a * 0.95)) ** 2 - ((Y - cy) / (b * 0.95)) ** 2, 0, 1) ** 0.6
                return X - dx * w
            _remap_patch(img, int(cx - a), int(cy - b), int(cx + a), int(cy + b), lambda X, Y: Y, fx)
    if blink > 0.02:
        cur = img.copy(); g = cv2.GaussianBlur(cv2.cvtColor(cur[:, :, :3], cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 1.0)
        for (ex, ey, a, b) in r['eyes']:
            cx, cy = ex - ox, ey - oy; a = a * 1.08   # reach the eye corners
            x0, x1 = int(cx - a - 3), int(cx + a + 4)
            y0, y1 = int(cy - b - 26), int(cy + b + 6)
            cols = np.arange(x0, x1)
            # per column: the real upper lash line (darkest pixel in the upper part of the eye)
            lash = np.array([int(cy - b * 1.35) + int(np.argmin(g[int(cy - b * 1.35):int(cy - b * 0.2), x])) for x in cols], np.float32)
            # the upper lid is a smooth arc: fit a parabola and drop outliers (the dark pupil can look like lash)
            keep = np.ones(len(cols), bool)
            for _ in range(4):
                cf = np.polyfit(cols[keep], lash[keep], 2); res = lash - np.polyval(cf, cols)
                keep = res < 2.5   # the pupil pulls the estimate DOWN; keep the higher (smaller y) points
                if keep.sum() < 6: break
            lash = np.polyval(cf, cols).astype(np.float32)
            q = np.clip(1 - ((cols - cx) / a) ** 2, 0, 1)
            bot = cy + b * np.sqrt(q)
            dl = blink * np.clip(bot - lash + 1, 0, None) * np.clip(q * 3.5, 0, 1)
            kz = np.exp(-np.arange(-6, 7) ** 2 / 8.0); kz /= kz.sum()
            dl = np.convolve(np.pad(dl, 6, mode='edge'), kz, 'valid')   # no sudden steps between columns
            Y = np.arange(y0, y1, dtype=np.float32)[:, None]; L = lash[None, :]; D = dl[None, :]
            P0 = L - 18
            sy = Y.copy() * np.ones_like(L)
            stretch = (Y >= P0) & (Y < L - 3 + D)
            sy = np.where(stretch, P0 + (Y - P0) * (L - 3 - P0) / np.maximum(L - 3 + D - P0, 1), sy)
            band = (Y >= L - 3 + D) & (Y < L + 5 + D)
            sy = np.where(band, Y - D, sy)
            X = np.broadcast_to(cols[None, :].astype(np.float32), sy.shape).copy()
            img[y0:y1, x0:x1] = cv2.remap(cur, X, sy.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    if mouth > 0.03 and P.get('mlib') is not None:
        img = _real_mouth(P, img, mouth)
    elif mouth > 0.03:
        x0m, x1m, _, _, hmax = r['mouth']; xs, ys = P['mline']
        cur = img.copy()
        lx0, lx1 = x0m - ox, x1m - ox
        top = int(ys.min() - oy) - 2; bottom = int(ys.max() - oy) + hmax + 70
        Xg, Yg = np.meshgrid(np.arange(lx0, lx1, dtype=np.float32), np.arange(top, bottom, dtype=np.float32))
        line = np.interp(Xg[0] + ox, xs, ys)[None, :] - oy
        t = (Xg - lx0) / (lx1 - lx0)
        prof = np.clip(np.sin(np.pi * t), 0, 1) ** 0.7
        h = mouth * hmax * prof
        below = Yg > line + h
        rel = Yg - line - h
        fall = np.clip(1 - (rel - 14) / 60, 0, 1)
        sy = np.where(below, Yg - h * fall, Yg).astype(np.float32)
        warped = cv2.remap(cur, Xg, sy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        # mouth inside, anti-aliased by its soft edges
        gap = np.clip(np.minimum(Yg - line, line + h - Yg) + 0.5, 0, 1) * (h > 0.6)
        inner_col = np.array([34, 22, 52], np.float32)
        teeth_h = np.minimum(h * 0.32, 7)
        teeth = np.clip(np.minimum(Yg - line - 0.5, line + teeth_h - Yg) + 0.5, 0, 1) * (prof > 0.25)
        tongue = np.clip(1 - ((Xg - (lx0 + lx1) / 2) / ((lx1 - lx0) * 0.3)) ** 2 - ((Yg - (line + h)) / np.maximum(h * 0.45, 1)) ** 2, 0, 1)
        col = np.broadcast_to(inner_col, warped.shape[:2] + (3,)).copy()
        col = col * (1 - teeth[..., None]) + np.array([214, 220, 228], np.float32) * teeth[..., None]
        col = col * (1 - tongue[..., None] * 0.9) + np.array([92, 88, 176], np.float32) * tongue[..., None] * 0.9
        out = warped[:, :, :3].astype(np.float32) * (1 - gap[..., None]) + col * gap[..., None]
        warped[:, :, :3] = np.clip(out, 0, 255).astype(np.uint8)
        y0c, x0c = max(0, top), max(0, lx0)
        img[y0c:bottom, x0c:lx1] = warped[y0c - top:, x0c - lx0:]
    return img


# ---------------- real mouths (v3, owner review 2026-12-14 17:27: "mouths open too small") ----------------
# Mouth shapes are REAL frames of Leo and Mia talking (lip-synced Doodles footage), aligned to the cut-out frame
# with ECC and colour-matched (mouthlib.npz, built by doodles_engine/cutout/mouthlib.py). Level 0 = the original
# closed mouth; levels 1..N open wider. Values above 1 (shouts) stretch the real open mouth and drop the jaw.
MOUTH_TOP = {'leo': 676, 'mia': 727}   # the upper lip line (full-frame y): the stretch for shouts starts below it


def load_mouths(P, path):
    d = np.load(path)
    n = P['name']
    P['mlib'] = {'patch': d[n + '_patch'], 'mask': d[n + '_mask'], 'box': d[n + '_box']}
    return P


def _real_mouth(P, img, m):
    L = P['mlib']; x0, y0, x1, y1 = [int(v) for v in L['box']]; ox, oy = P['head_o']
    lx0, ly0 = x0 - ox, y0 - oy
    # the head layer can be smaller than the library box (it is cropped to the head's alpha): clip both
    cx0, cy0 = max(0, -lx0), max(0, -ly0)
    cx1, cy1 = min(x1 - x0, img.shape[1] - lx0), min(y1 - y0, img.shape[0] - ly0)
    if cx1 <= cx0 or cy1 <= cy0: return img
    reg = img[ly0 + cy0:ly0 + cy1, lx0 + cx0:lx0 + cx1, :3]
    pats = L['patch'][:, cy0:cy1, cx0:cx1]; nlev = len(pats)
    L = dict(L, mask=L['mask'][cy0:cy1, cx0:cx1])
    y0 += cy0
    f = min(m, 1.0) * nlev            # 0 = closed (original), nlev = widest real frame
    i = int(np.floor(f)); w = f - i
    def lev(k): return reg.astype(np.float32) if k == 0 else pats[min(k, nlev) - 1].astype(np.float32)
    pat = lev(i) * (1 - w) + lev(min(i + 1, nlev)) * w if w > 0.01 else lev(i)
    mask = L['mask']
    if m > 1.0:                       # shout: the widest real mouth, scaled open (taller, a little wider), pasted on top
        k = min(m - 1.0, 0.4)   # beyond this the chin and nose distort (checked frame by frame)
        g = cv2.cvtColor(np.clip(pat, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY)
        dk = ((g < 70) & (mask > 0.5)).astype(np.uint8)
        dk[:max(0, MOUTH_TOP[P['name']] - 10 - y0)] = 0   # never the nostrils
        if dk.sum() > 30:
            ys, xs = np.nonzero(dk)
            bx0, bx1, by0, by1 = xs.min() - 12, xs.max() + 12, ys.min() - 10, ys.max() + 18
            bx0, by0 = max(bx0, 0), max(by0, 0); bx1, by1 = min(bx1, pat.shape[1]), min(by1, pat.shape[0])
            sub = pat[by0:by1, bx0:bx1]
            sh, sw = sub.shape[:2]
            nh, nw = int(sh * (1 + 1.0 * k)), int(sw * (1 + 0.12 * k))
            big = cv2.resize(sub, (nw, nh), interpolation=cv2.INTER_CUBIC)
            px0 = bx0 - (nw - sw) // 2; py0 = by0
            em = np.zeros((nh, nw), np.float32)
            cv2.ellipse(em, (nw // 2, nh // 2), (nw // 2 - 3, nh // 2 - 3), 0, 0, 360, 1.0, -1)
            em = cv2.GaussianBlur(em, (0, 0), 5)
            qx0, qy0 = max(px0, 0), max(py0, 0); qx1, qy1 = min(px0 + nw, pat.shape[1]), min(py0 + nh, pat.shape[0])
            if qx1 > qx0 and qy1 > qy0:
                bb = big[qy0 - py0:qy1 - py0, qx0 - px0:qx1 - px0]; ee = em[qy0 - py0:qy1 - py0, qx0 - px0:qx1 - px0, None]
                pat = pat.copy(); pat[qy0:qy1, qx0:qx1] = pat[qy0:qy1, qx0:qx1] * (1 - ee) + bb * ee
                mask = mask.copy(); mask[qy0:qy1, qx0:qx1] = np.maximum(mask[qy0:qy1, qx0:qx1], ee[..., 0])
    mm = mask[..., None].astype(np.float32)
    out = reg.astype(np.float32) * (1 - mm) + pat * mm
    img[ly0:ly0 + (y1 - y0), lx0:lx0 + (x1 - x0), :3] = np.clip(out, 0, 255).astype(np.uint8)
    return img


# ---------------- transforms and drawing ----------------
def aff(sx=1, sy=1, rot=0, px=0, py=0, tx=0, ty=0):
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    R = np.array([[c * sx, -s * sy], [s * sx, c * sy]], np.float32)
    t = np.array([px, py], np.float32) - R @ np.array([px, py], np.float32) + np.array([tx, ty], np.float32)
    return np.vstack([np.hstack([R, t[:, None]]), [0, 0, 1]]).astype(np.float32)


def place(canvas, layer, M3):
    M = M3[:2].astype(np.float32)
    h, w = layer.shape[:2]
    pts = np.array([[0, 0, 1], [w, 0, 1], [0, h, 1], [w, h, 1]], np.float32) @ M.T
    x0, y0 = np.floor(pts.min(0)).astype(int); x1, y1 = np.ceil(pts.max(0)).astype(int)
    x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, canvas.shape[1]), min(y1, canvas.shape[0])
    if x1 <= x0 or y1 <= y0: return
    M2 = M.copy(); M2[:, 2] -= (x0, y0)
    wl = cv2.warpAffine(layer, M2, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    a = wl[:, :, 3:].astype(np.float32) / 255
    roi = canvas[y0:y1, x0:x1]; roi *= (1 - a); roi += wl[:, :, :3].astype(np.float32) * a


def T(o): return np.array([[1, 0, o[0]], [0, 1, o[1]], [0, 0, 1]], np.float32)


def draw(canvas, P, st, world=None):
    """st: x, y, sx, sy, rot (lean about the feet), head (tilt, clamped to 3 degrees), sh (shoulder angle), el (elbow
    angle), face: mouth, blink, wide, brow, look."""
    r = P['rig']; fx, fy = r['foot']
    Wm = world if world is not None else np.eye(3, dtype=np.float32)
    B0 = Wm @ aff(st.get('sx', 1), st.get('sy', 1), st.get('rot', 0), fx, fy, st.get('x', 0), st.get('y', 0))
    place(canvas, P['legs'], B0 @ T(P['legs_o']))
    B = B0 @ aff(1, 1, max(-8, min(8, st.get('bend', 0))), *r['waist'])   # upper body bends at the waist (hem hides the joint)
    place(canvas, P['torso'], B @ T(P['torso_o']))
    if P['arm_up'] is not None:
        S = B @ aff(1, 1, st.get('sh', 0), *r['shoulder'])
        E = S @ aff(1, 1, st.get('el', 0), *r['elbow'])
        place(canvas, P['arm_lo'], E @ T(P['arm_lo_o']))
        place(canvas, P['arm_up'], S @ T(P['arm_up_o']))
    hd = max(-HEAD_MAX, min(HEAD_MAX, st.get('head', 0)))
    Hm = B @ aff(1, 1, hd, *r['pivot'])
    img = face(P, st.get('mouth', 0), st.get('blink', 0), st.get('wide', 0), st.get('brow', 0), st.get('look', 0))
    place(canvas, img, Hm @ T(P['head_o']))
    place(canvas, P['collar'], B @ T(P['collar_o']))
