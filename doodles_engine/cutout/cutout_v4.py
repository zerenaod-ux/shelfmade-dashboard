"""Doodles cut-out v4 (owner review 2026-12-14 19:24 CT: "make it 10/10, realistic; smoother mouths; normal
movement; different places; one walks over to the other").

What is new against v3:
- POSES ARE REAL DRAWINGS: every pose (frown, shout, grin, point, scratch, arms up, crossed arms, hand on hip,
  laugh) is a still made for free on Kaggle with FLUX.2 klein (the same model and the same approved frame as the
  Doodles pictures), aligned to that frame and cut out with rembg (v4_assets.py). Nothing is drawn by code.
- Pose changes are eased cross-fades (0.24 s) with a small settle, so arms and faces never pop.
- Mouths: real talking mouth stills (eh, ah, wide AH) blended level to level every frame with easing, driven by
  the voice (closed between words, normal on normal lines, wide on shouts).
- Places: hallway, living room, kitchen and the front door are empty plates in the same world (Kaggle stills).
  The camera tracks a walking character waist-up (the floor is never in shot, so nobody slides), and characters
  walk in and out of frame.
- Real blinks (the character's own lid slides down, rig.face) on every pose whose head did not move.
usage: python cutout_v4.py <v4 assets dir> <voices dir> <out.mp4> [preview times]
"""
import math, subprocess, sys, wave
from pathlib import Path
import numpy as np, cv2
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rig
from cutout_test import read_wav, sfx

W, H, FPS, SR = 1080, 1920, 30, 24000

POSES = {'leo': ['base', 'frown', 'shout', 'grin', 'point', 'scratch', 'armsup'],
         'mia': ['base', 'cross', 'frown', 'hip', 'laugh', 'point', 'shout']}
PICK = {'leo_point': 'leo_point_0', 'mia_point': 'mia_point_1'}
MOUTH_BOX = {'leo': (262, 620, 456, 800), 'mia': (668, 682, 846, 836)}
TIGHT_OK = {('leo', 'base'), ('mia', 'cross'), ('mia', 'hip')}   # cross/hip borrow Mia's smiling main-face set (same smile, small head shift)
DROP_LEVELS = {('mia', 'base'): ('m3',)}   # 2026-12-15: that wide-open still came out jagged; Mia's widest is then 'ah'
HAS_POSE_SET = {}   # set in main(): {who}_base_m* stills exist (made from that exact face, e.g. Mia's smile) -> lips-only   # 2026-12-14: lips-only mouth checked clean here (nose and chin stay still)
VOICE = {'v1': ('leo', 2.35), 'v2': ('mia', 7.25), 'v3': ('leo', 12.55), 'v4': ('leo', 19.1), 'v5': ('mia', 24.2),
         'v6': ('mia', 27.6), 'v7': ('leo', 31.9)}
GAIN = {'v1': 0.95, 'v2': 0.75, 'v3': 0.85, 'v4': 1.25, 'v5': 1.35, 'v6': 0.8, 'v7': 0.7}
DUR = 37.0


def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def lerp(a, b, t): return a + (b - a) * t


# ---------------- assets ----------------
HEAD_ZONE = {'mia': (600, 700, 730, 880)}   # Mia's hair tips next to Leo: lost in pose cuts where he overlapped them


def decontam(img):
    """Edge clean-up for rembg cut-outs: pull the matte in ~1.5 px and replace edge colours with colours from inside
    (removes the light halo of the old background around hair and sleeves)."""
    a = img[:, :, 3].astype(np.float32) / 255.0
    a = np.clip((cv2.GaussianBlur(a, (0, 0), 1.2) - 0.22) / 0.78, 0, 1)
    core = cv2.erode((a > 0.97).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(np.float32)
    col = img[:, :, :3].astype(np.float32)
    # spread inner colours outwards (normalised blur), used only in the thin edge band
    fill_c = col * core[..., None]; fill_w = core.copy()
    for _ in range(4):
        fill_c = cv2.GaussianBlur(fill_c, (0, 0), 1.5); fill_w = cv2.GaussianBlur(fill_w, (0, 0), 1.5)
    fill = fill_c / np.maximum(fill_w, 1e-4)[..., None]
    band = np.clip(1 - core, 0, 1)
    band = cv2.GaussianBlur(band, (0, 0), 1.0)[..., None]
    out = col * (1 - band) + fill * band
    return np.dstack([np.clip(out, 0, 255), a * 255]).astype(np.uint8)


def load_layers(A):
    L = {}
    for who, ps in POSES.items():
        for p in ps:
            key = f'{who}_{p}'
            f = A / (PICK.get(key, key + ('' if p == 'base' else '_0')) + '.png')
            im = cv2.imread(str(f), cv2.IMREAD_UNCHANGED)
            if im is None: raise FileNotFoundError(f)
            L[key] = im
    for who, ps in POSES.items():
        base = L[f'{who}_base']
        for p in ps:
            if p == 'base': continue
            key = f'{who}_{p}'
            im = decontam(L[key])
            # Mia's hair tips next to Leo: where the pose cut lost them, take the base (head shift is under 3 px)
            if who in HEAD_ZONE:
                x0, y0, x1, y1 = HEAD_ZONE[who]
                pa = im[y0:y1, x0:x1, 3:4].astype(np.float32) / 255; ba = base[y0:y1, x0:x1, 3:4].astype(np.float32) / 255
                need = np.clip(ba - pa, 0, 1)
                im[y0:y1, x0:x1, :3] = (im[y0:y1, x0:x1, :3] * (1 - need) + base[y0:y1, x0:x1, :3] * need).astype(np.uint8)
                im[y0:y1, x0:x1, 3] = (np.maximum(pa, ba)[..., 0] * 255).astype(np.uint8)
            # soft seam at the bottom of the zone
            L[key] = im
    return L


def head_shift(base, img, who):
    """How far the head moved in this pose (pixels), from the face box (phase correlation)."""
    x0, y0, x1, y1 = (220, 380, 520, 820) if who == 'leo' else (630, 480, 900, 860)
    a = cv2.cvtColor(base[y0:y1, x0:x1, :3], cv2.COLOR_BGR2GRAY).astype(np.float32)
    b = cv2.cvtColor(img[y0:y1, x0:x1, :3], cv2.COLOR_BGR2GRAY).astype(np.float32)
    (dx, dy), resp = cv2.phaseCorrelate(a, b)
    return dx, dy, resp


EYE_BOX = {'leo': (262, 508, 488, 648), 'mia': (636, 562, 884, 716)}


def load_blinks(A, L):
    """Real eyes-closed stills (Kaggle, edited from each pose's own still): patch + soft mask over the eyes."""
    B = {}
    for key in L:
        who, pose = key.split('_', 1)
        f = A / (f'{who}_blink_1.png' if pose == 'base' else f'{who}_{pose}blink_0.png')
        im = cv2.imread(str(f), cv2.IMREAD_UNCHANGED)
        if im is None: continue
        x0, y0, x1, y1 = EYE_BOX[who]
        src = L[key][y0:y1, x0:x1, :3].astype(np.float32); bl = im[y0:y1, x0:x1, :3].astype(np.float32)
        d = np.abs(bl - src).max(2)
        m = (d > 30).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
        # each eye (with its brow) as one filled hull, so no half brows are left at the mask edge
        n, lab, st, _ = cv2.connectedComponentsWithStats(m)
        hull = np.zeros_like(m)
        for i in range(1, n):
            if st[i, cv2.CC_STAT_AREA] < 150: continue
            pts = cv2.findNonZero((lab == i).astype(np.uint8))
            cv2.fillConvexPoly(hull, cv2.convexHull(pts), 1)
        m = cv2.dilate(hull, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (19, 19))).astype(np.float32)
        ell = np.zeros_like(m); h, w = m.shape
        cv2.ellipse(ell, (w // 2, h // 2), (int(w * 0.5), int(h * 0.5)), 0, 0, 360, 1.0, -1)
        mask = cv2.GaussianBlur(m * cv2.GaussianBlur(ell, (0, 0), 8), (0, 0), 5)
        ring = (cv2.dilate(m, np.ones((25, 25), np.uint8)) > 0) & (m == 0)
        if ring.sum() > 50:
            g = (src[ring].mean(0) + 1) / (bl[ring].mean(0) + 1); bl = np.clip(bl * g, 0, 255)
        B[key] = {'patch': bl, 'mask': mask[..., None]}
    return B


def load_mouths(A, L):
    """Talking mouths. Per pose when stills exist ({who}_{pose}_m1/m2/m3/mo_0.png, 2026-12-15), else the main-face set
    ({who}_mo/m1/m2/m3_0.png). Returns {who: {pose: set}}; pose 'base' is always tried first."""
    M = {}
    for who in ('leo', 'mia'):
        M[who] = {}
        for pose in ['base'] + [p for p in POSES[who] if p != 'base']:
            names = [f'{who}_{pose}_{k}_0.png' for k in ('mo', 'm1', 'm2', 'm3')] if pose != 'base' else []
            if pose == 'base':
                names = [f'{who}_base_{k}_0.png' for k in ('mo', 'm1', 'm2', 'm3')]
                if not all((A / n).is_file() for n in names): names = [f'{who}_{k}_0.png' for k in ('mo', 'm1', 'm2', 'm3')]
            names = [n for n in names if not any(n.endswith(f'_{d}_0.png') for d in DROP_LEVELS.get((who, pose), ()))]
            if not all((A / n).is_file() for n in names): continue
            st = mouth_set(A, L, who, pose, names)
            if st: M[who][pose] = st
        if not M[who]: M[who] = None
    return M


def nose_shift(face, im, who):
    """(dx, dy) of the still against the face: the shift where the skin AROUND the mouth (nose, cheeks, chin) matches
    best, with the mouth itself left out (it is the part that changes). Candidates near the eye-based head shift and a
    nose template match; 2026-12-15 (stills move the head 20 to 35 px and change the eyes)."""
    x0, y0, x1, y1 = MOUTH_BOX[who]; P = 40
    F = cv2.cvtColor(face[y0 - P:y1 + P, x0 - P:x1 + P, :3], cv2.COLOR_BGR2GRAY).astype(np.float32)
    keep = np.ones_like(F); cv2.ellipse(keep, ((x1 - x0) // 2 + P, (y1 - y0) // 2 + P + 10), ((x1 - x0) // 3, (y1 - y0) // 4), 0, 0, 360, 0, -1)
    G = cv2.cvtColor(im[:, :, :3], cv2.COLOR_BGR2GRAY).astype(np.float32)
    def score(dx, dy):
        w = G[y0 - P + dy:y1 + P + dy, x0 - P + dx:x1 + P + dx]
        if w.shape != F.shape: return -9
        a_, b_ = F[keep > 0], w[keep > 0]; a_ = a_ - a_.mean(); b_ = b_ - b_.mean()
        return float((a_ * b_).sum() / (np.sqrt((a_ * a_).sum() * (b_ * b_).sum()) + 1e-6))
    hx, hy = (int(round(v)) for v in head_shift(face, im, who)[:2])
    cx = (x0 + x1) // 2; tpl = cv2.cvtColor(face[y0 - 70:y0 + 25, cx - 60:cx + 60, :3], cv2.COLOR_BGR2GRAY); R = 60
    win = cv2.cvtColor(im[y0 - 70 - R:y0 + 25 + R, cx - 60 - R:cx + 60 + R, :3], cv2.COLOR_BGR2GRAY)
    _, _, _, (bx, by) = cv2.minMaxLoc(cv2.matchTemplate(win, tpl, cv2.TM_CCOEFF_NORMED)); nx, ny = bx - R, by - R
    best = max(((score(cx_ + ddx, cy_ + ddy), cx_ + ddx, cy_ + ddy) for cx_, cy_ in ((hx, hy), (nx, ny), (0, 0))
                for ddx in range(-6, 7, 2) for ddy in range(-6, 7, 2)))
    return best[1], best[2]


def mouth_set(A, L, who, pose, names):
    x0, y0, x1, y1 = MOUTH_BOX[who]
    face = L[f'{who}_{pose}']
    base = face[y0:y1, x0:x1, :3].astype(np.float32)
    levs = []
    for nm in names:
        im = cv2.imread(str(A / nm), cv2.IMREAD_UNCHANGED)
        if im is None: continue
        dx, dy = nose_shift(face, im, who)   # 2026-12-15: lock on the nose (eyes and brows change between stills)
        Mt = np.float32([[1, 0, -dx], [0, 1, -dy]])
        im = cv2.warpAffine(im, Mt, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        levs.append(im[y0:y1, x0:x1, :3].astype(np.float32))
    if len(levs) < 2: return None
    # a set whose mouths never open (the picture maker kept the lips closed) is not used: the pose borrows the main set
    if max(int((np.abs(l - levs[0]).max(2) > 30).sum()) for l in levs[1:]) < 400: return None
    # mask (owner 2026-12-14: "the whole chin, nose and around the mouth move; only the mouth should"):
    # LIPS ONLY. Find the lips from where the open mouths differ from the closed one, and keep a tight feathered
    # oval around them; the nose, cheeks and chin always stay the pose's own.
    closed = levs[0]
    diff = np.max([np.abs(l - closed).max(2) for l in levs[1:]] or [np.abs(levs[0] - base).max(2)], axis=0)
    m = (diff > 30).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lab, st, cen = cv2.connectedComponentsWithStats(m)
    bw_, bh_ = x1 - x0, y1 - y0
    if n > 1:
        # the lips: the biggest changing blob near the middle of the box (not hair, neck or chin edges)
        ok = [j for j in range(1, n) if 0.2 * bh_ < cen[j][1] < 0.62 * bh_ and abs(cen[j][0] - bw_ / 2) < 0.3 * bw_]
        i = max(ok or range(1, n), key=lambda j: st[j, 4]); mcx, mcy = cen[i]
        ty = st[i, 1]   # top of the open mouth: the nose sits above it and is never touched
    else:
        mcx, mcy, ty = bw_ / 2, bh_ * 0.6, bh_ * 0.45
    keep = cv2.dilate((lab == i).astype(np.uint8) if n > 1 else m, np.ones((9, 9), np.uint8)).astype(np.float32)
    ell = np.zeros((bh_, bw_), np.float32)
    cv2.ellipse(ell, (int(mcx), int(mcy)), (int(bw_ * 0.30), int(bh_ * 0.24)), 0, 0, 360, 1.0, -1)
    core = np.zeros_like(ell)   # always cover the closed lip line too, so the base pose's smile never shows under a talking mouth
    # the closed smile line of the base pose (darkest line across the lower face) is covered end to end
    g0 = cv2.GaussianBlur(base.mean(2), (0, 0), 2); band = g0[int(ty):int(min(bh_, mcy + bh_ * 0.2))]
    sw = int(bw_ * 0.27)
    if band.size:
        cols = np.where((band < np.percentile(band, 6)).any(0))[0]
        if cols.size: sw = int(max(sw, min(bw_ * 0.42, max(abs(cols.min() - mcx), abs(cols.max() - mcx)) + 8)))
    cv2.ellipse(core, (int(mcx), int(mcy) - 4), (sw, int(bh_ * 0.10)), 0, 0, 360, 1.0, -1)
    mask = np.maximum(keep * ell, core)
    mask[:max(0, int(ty) - 10), :] = 0   # nothing above the upper lip
    mask = cv2.GaussianBlur(mask, (0, 0), 4)
    # colour-match each level to this face's own skin around the lips (lighting drift between stills)
    ring = (cv2.dilate((mask > 0.05).astype(np.uint8), np.ones((15, 15), np.uint8)) > 0) & (mask < 0.05)
    out = []
    bl = cv2.GaussianBlur(base, (0, 0), 14)
    for l in levs:
        g = (base[ring].mean(0) + 1) / (l[ring].mean(0) + 1); l = l * g
        # local skin match: the soft tone of the still is pulled to this face's own tone (no grey cast or smudge
        # around the lips); the lips, teeth and tongue keep their own detail
        lo = cv2.GaussianBlur(l, (0, 0), 14); skin = np.clip(1 - np.abs(l - base).max(2, keepdims=True) / 90, 0, 1)
        out.append(np.clip(l + (bl - lo) * (0.35 + 0.65 * skin), 0, 255))
    # the old wide mask (v4 as Naod rated it 9/10) stays for poses and faces where the tight lips mask shows a seam
    d2 = np.max([np.abs(l - base).max(2) for l in levs], axis=0); m2 = cv2.dilate((d2 > 28).astype(np.uint8), np.ones((15, 15), np.uint8))
    e2 = np.zeros((bh_, bw_), np.float32); cv2.ellipse(e2, (bw_ // 2, bh_ // 2 + 10), (int(bw_ * 0.46), int(bh_ * 0.46)), 0, 0, 360, 1.0, -1)
    b2 = np.zeros_like(e2); cv2.ellipse(b2, (bw_ // 2, bh_ // 2 + 4), (int(bw_ * 0.40), int(bh_ * 0.40)), 0, 0, 360, 1.0, -1)
    wide = np.maximum(cv2.GaussianBlur(m2.astype(np.float32) * e2, (0, 0), 6), cv2.GaussianBlur(b2, (0, 0), 9))
    return {'levels': out, 'mask': mask[..., None], 'wide': wide[..., None]}




def mouth_track(a, gain):
    """Per frame mouth opening 0..1.35: closed between words, eased in and out (attack 2 frames, release 3)."""
    n = int(len(a) / SR * FPS) + 1
    rms = np.array([math.sqrt(float((a[int(i * SR / FPS):int((i + 1) * SR / FPS)] ** 2).mean() or 0)) for i in range(n)])
    pk = np.percentile(rms[rms > 0], 96) if (rms > 0).any() else 1.0
    gate = 0.10 * pk
    o = np.clip((rms - gate) / (pk - gate + 1e-6), 0, 1.1) ** 0.75 * gain
    out = np.zeros_like(o); cur = 0.0
    for i, v in enumerate(o):
        cur = cur + (v - cur) * (0.62 if v > cur else 0.48)
        out[i] = cur if cur > 0.05 else 0.0
    return np.convolve(out, [0.2, 0.6, 0.2], 'same')


# ---------------- character state over time ----------------
# pose keys: (time, pose) for each character; a change cross-fades over XF seconds
XF = 0.24
EYE_OK = {}
BLINK = {}
POSE_KEYS = {
    'leo': [(0, 'frown'), (5.2, 'base'), (12.4, 'frown'), (15.6, 'point'), (17.8, 'base'), (19.05, 'frown'),
            (21.15, 'armsup'), (24.55, 'shout'), (25.6, 'base'), (31.5, 'scratch'), (34.3, 'grin')],
    'mia': [(0, 'base'), (8.6, 'cross'), (16.4, 'frown'), (17.8, 'cross'), (23.6, 'base'), (24.15, 'shout'),
            (25.3, 'base'), (27.4, 'hip'), (33.6, 'laugh')],
}


def pose_at(who, t):
    keys = POSE_KEYS[who]
    cur, prev, tk = keys[0][1], keys[0][1], -9
    for k, p in keys:
        if t >= k: prev, cur, tk = cur, p, k
    w = ease((t - tk) / XF) if t - tk < XF else 1.0
    return prev, cur, w


BLINKS = {'leo': [1.0, 4.4, 8.1, 11.9, 14.9, 18.4, 23.3, 27.0, 30.1, 33.4, 36.0],
          'mia': [1.6, 5.9, 9.9, 13.3, 16.8, 20.7, 26.2, 29.1, 32.2, 35.4]}


def blink_v(who, t):
    v = 0.0
    for b in BLINKS[who]:
        u = t - b   # lids close fast (2 frames), stay shut 1 frame, open slower (4 frames)
        if 0 <= u < 0.07: v = max(v, ease(u / 0.07))
        elif 0.07 <= u < 0.11: v = 1.0
        elif 0.11 <= u < 0.24: v = max(v, 1 - ease((u - 0.11) / 0.13))
    return v


# ---------------- shots ----------------
# each shot: plate, camera (zoom, pan x), and per character: visible, x offset (px in frame space), scale, walk
SHOTS = [
    # A: hallway, Leo walks in (camera tracks him, waist-up), looks around, asks for his keys
    (0.0, 6.9, 'plate_hall_0', 'walk_in_leo'),
    # B: living room, Mia sits down on the sofa (close shot, the sofa back behind her shoulders), calm
    (6.9, 10.6, 'plate_sofa_1', 'mia_sits'),
    # C1: Leo walks across the living room to her (camera tracks him waist-up: a walk, never a slide)
    (10.6, 12.25, 'plate_sofa_1', 'leo_walks_over'),
    # C2: cut on the stop to the two shot; "Obviously. I checked my pocket."
    (12.25, 18.6, 'plate_sofa_1', 'leo_joins'),
    # D: kitchen, Leo searches, panics: "Not here. Not here! NOT HERE!"
    (18.6, 23.7, 'plate_kitchen_0', 'kitchen_leo'),
    # E1: Mia strides in (waist-up, tracked)
    (23.7, 24.12, 'plate_kitchen_0', 'mia_strides'),
    # E2: two shot: "LEO!"
    (24.12, 26.9, 'plate_kitchen_0', 'kitchen_both'),
    # F: front door, keys in the lock: "They're in the door."
    (26.9, 29.5, 'plate_doorkeys_0', 'door_keys'),
    (29.5, 31.2, 'plate_doorkeys_0', 'keys_insert'),
    # G: by the door, two shot: "I knew that." Mia laughs
    (31.2, 37.0, 'plate_hall_1', 'end_two'),
]


def shot_at(t):
    for s in SHOTS:
        if s[0] <= t < s[1]: return s
    return SHOTS[-1]


STEP = 0.55   # seconds per step (about 1.8 steps a second, a normal walk)


def walk_bob(t, t0, t1):
    """Vertical bob and sway while walking between t0 and t1 (eased start and stop)."""
    if not (t0 <= t <= t1 + 0.35): return 0.0, 0.0
    amp = ease((t - t0) / 0.3) * (1 - ease((t - t1) / 0.35))
    ph = (t - t0) / STEP * math.pi
    return -abs(math.sin(ph)) * 14 * amp, math.sin(ph) * 1.1 * amp


def steps_in(t0, t1): return [t0 + STEP * (k + 0.5) for k in range(int((t1 - t0) / STEP))]


def layout(t):
    """Camera and character placement for time t. Returns plate key, cam (zoom, panx, pany), chars list."""
    t0, t1, plate, kind = shot_at(t); u = t - t0
    chars = []
    if kind == 'walk_in_leo':
        # waist-up tracking shot: head top near y=240; Leo walks from off-left to centre in 2.6 s
        k = ease(u / 2.6)
        x = lerp(-760, 0, k); by, rot = walk_bob(t, 0.0, 2.6)
        # he stops, looks left then right (small turns of the whole body)
        look = math.sin(clamp((u - 3.0) / 2.4) * math.pi * 2) * 1.2 if u > 3.0 else 0.0
        chars.append(('leo', 1.42, 260 + x + look * 6, by, rot + look * 0.6))
        cam = (1.10, -60 + k * 60, 0)
    elif kind == 'mia_sits':
        # she drops into the sofa in the first 0.55 s (a small sink and settle), then sits; the frame cuts at her waist
        k = ease(u / 0.55); settle = math.sin(clamp((u - 0.45) / 0.35) * math.pi) * 10
        chars.append(('mia', 1.60, -430, -500 + 110 * k + settle, -1.2 * (1 - k)))
        cam = (1.25 + 0.02 * u / 3.7, 0, 214)
    elif kind == 'leo_walks_over':
        k = ease(u / 1.65)
        x = lerp(-760, 300, k); by, rot = walk_bob(t, t0, t0 + 1.65)
        chars.append(('leo', 1.40, x, by, rot))
        cam = (1.12, 70 - 140 * k, 0)
    elif kind == 'leo_joins':
        # Mia gets up from the sofa as he arrives (eased rise in the first 0.5 s)
        rise = 150 * (1 - ease(u / 0.5))
        chars.append(('mia', 0.97, 20, rise, 0.0))
        chars.append(('leo', 0.97, -20, 0, 0.0))
        cam = (1.03 + 0.04 * ease((u - 1) / 6), 0, 0)
    elif kind == 'kitchen_leo':
        # Leo searches: turns left and right (body sway), panic grows; camera punches in on NOT HERE
        sway = math.sin(u * 2.6) * (6 + 10 * ease((u - 1.5) / 2))
        chars.append(('leo', 1.30, 120 + sway, 0, math.sin(u * 2.6) * 0.8))
        punch = ease((t - 21.15) / 0.25) if t > 21.15 else 0
        shake = math.sin(t * 61) * 5 * max(0, 1 - (t - 21.15) / 0.6) if t > 21.15 else 0
        cam = (1.04 + 0.10 * punch, shake, shake * 0.5)
    elif kind == 'mia_strides':
        k = ease(u / 0.42)
        x = lerp(260, -200, k); by, rot = walk_bob(t, t0, t0 + 0.42)
        chars.append(('mia', 1.36, x, by, rot))
        cam = (1.10, 0, 0)
    elif kind == 'kitchen_both':
        chars.append(('leo', 1.0, -40, 0, 0.0))
        chars.append(('mia', 1.0, 40, 0, 0.0))
        cam = (1.06, 0, 0)
    elif kind == 'door_keys':
        # Mia by the front door, hand on hip; the keys hang in the lock at the left of frame
        k = ease(u / 2.6)
        chars.append(('mia', 1.45, -70 - 20 * k, 0, 0.0))
        cam = (1.0 + 0.05 * k, 0, 0)
    elif kind == 'keys_insert':
        # close-up insert: the keys in the door (slow push in)
        k = ease(u / 1.7); z = 2.3 + 0.25 * k; kx, ky = 470, 1010
        cam = (z, (W / 2 - kx) * z, (H / 2 - ky) * z)
    else:  # end_two
        chars.append(('mia', 0.97, 25, 0, 0.0))
        chars.append(('leo', 0.97, -25, 0, 0.0))
        cam = (1.05 + 0.03 * ease(u / 5.8), 0, 0)
    return plate, cam, chars


# ---------------- drawing ----------------
def char_layer(L, M, shifts, who, t, mouth):
    prev, cur, w = pose_at(who, t)
    a = L[f'{who}_{prev}'].astype(np.float32)
    img = a if w >= 1 or prev == cur else a * (1 - w) + L[f'{who}_{cur}'].astype(np.float32) * w
    if w >= 1: img = L[f'{who}_{cur}'].astype(np.float32)
    pose = cur if w > 0.5 else prev
    dx, dy = shifts[f'{who}_{pose}']
    img = img.copy()
    # blink: real eyes-closed still of this same pose, eased in over the eyes
    b = blink_v(who, t)
    if b > 0.01 and f'{who}_{pose}' in BLINK:
        x0, y0, x1, y1 = EYE_BOX[who]; P = BLINK[f'{who}_{pose}']; mk = P['mask'] * b
        img[y0:y1, x0:x1, :3] = img[y0:y1, x0:x1, :3] * (1 - mk) + P['patch'] * mk
    # talking mouth: blend real mouth levels (0 = this pose's own closed mouth)
    own = (M.get(who) or {}).get(pose)   # this pose's own talking mouths (2026-12-15) -> lips-only mask
    S_ = own or (M.get(who) or {}).get('base')
    if mouth > 0.0 and S_ and pose not in ('shout', 'armsup', 'laugh') and (own or (abs(dx) < 18 and abs(dy) < 18)):
        lv = S_['levels']; n = len(lv)
        if own: dx = dy = 0   # the set was aligned to this pose's own face
        mk = S_['mask'] if (own and (pose != 'base' or HAS_POSE_SET.get(who))) or (who, pose) in TIGHT_OK else S_['wide']
        x0, y0, x1, y1 = MOUTH_BOX[who]; ix, iy = int(round(dx)), int(round(dy))
        reg = img[y0 + iy:y1 + iy, x0 + ix:x1 + ix, :3]
        # 0 -> pose's own mouth, 0.08 -> neutral closed (mo), then eh / ah / wide AH
        m = clamp(mouth, 0, 1.0)
        f = 0.0 if m <= 0 else (m / 0.08 if m < 0.08 else 1 + (m - 0.08) / 0.92 * (n - 1))
        i = int(f); fr = f - i
        fr = ease((fr - 0.3) / 0.4)   # short dissolve between mouth shapes (no doubled lips)
        def lev(k): return reg if k == 0 else lv[min(k, n) - 1]
        pat = lev(i) * (1 - fr) + lev(min(i + 1, n)) * fr
        img[y0 + iy:y1 + iy, x0 + ix:x1 + ix, :3] = reg * (1 - mk) + pat * mk
    return img


def place(canvas, layer, scale, x, y, rot):
    """Scale about the head top so faces stay framed; the body runs off the bottom of the frame."""
    cx, cy = W / 2, 150.0
    M = cv2.getRotationMatrix2D((cx, cy + 900), rot, 1.0)
    M = np.vstack([M, [0, 0, 1]]).astype(np.float32)
    S = np.float32([[scale, 0, cx - cx * scale + x], [0, scale, (240 - cy * scale) + y], [0, 0, 1]])
    A = (S @ M)[:2]
    warped = cv2.warpAffine(layer, A, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    a = warped[:, :, 3:4] / 255.0
    canvas[:] = canvas * (1 - a) + warped[:, :, :3] * a


def cam_plate(plate, cam):
    z, px, py = cam
    M = np.float32([[z, 0, W / 2 - W / 2 * z + px], [0, z, H / 2 - H / 2 * z + py]])
    return cv2.warpAffine(plate, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT).astype(np.float32)


def main(A, VO, OUT, preview=None):
    A, VO, OUT = Path(A), Path(VO), Path(OUT)
    L = load_layers(A)
    plates = {}
    for s in SHOTS:
        f = A / f'{s[2]}.png'
        if not f.exists(): f = A / 'plate_door_0.png'
        plates[s[2]] = cv2.imread(str(f))
    shifts = {}
    for who, ps in POSES.items():
        for p in ps:
            dx, dy, _ = head_shift(L[f'{who}_base'], L[f'{who}_{p}'], who)
            shifts[f'{who}_{p}'] = (dx, dy)
    for who, ps in POSES.items():
        for p in ps:
            d = 0.0
            for (ex, ey, a, b) in rig.RIG[who]['eyes']:
                x0, x1, y0, y1 = ex - a - 6, ex + a + 6, ey - b - 20, ey + b + 8
                d = max(d, float(np.abs(L[f'{who}_{p}'][y0:y1, x0:x1, :3].astype(np.float32) - L[f'{who}_base'][y0:y1, x0:x1, :3].astype(np.float32)).mean()))
            EYE_OK[f'{who}_{p}'] = d < 14
    print('eyes ok', EYE_OK)
    M = load_mouths(A, L)
    for w_ in ('leo', 'mia'): HAS_POSE_SET[w_] = (A / f'{w_}_base_m1_0.png').is_file()
    print('mouth sets', {w_: sorted((M[w_] or {}).keys()) for w_ in M})
    BLINK.update(load_blinks(A, L)); print('blinks for', sorted(BLINK))
    print('head shifts', {k: (round(a), round(b)) for k, (a, b) in shifts.items()}, 'mouths', {k: (v is not None) for k, v in M.items()})
    voices = {k: read_wav(VO / f'{k}.wav') for k in VOICE}
    tracks = {k: mouth_track(voices[k], GAIN[k]) for k in VOICE}

    def mouth(who, t):
        """0..0.08: pose mouth -> neutral closed lips while a line is on (closed between words); above: open levels."""
        v = 0.0
        for k, (w, at) in VOICE.items():
            if w != who: continue
            dur = len(tracks[k]) / FPS
            inl = clamp(min((t - at + 0.07) / 0.07, (at + dur + 0.12 - t) / 0.07), 0, 1)   # 2 frame switch: no ghost mouth
            if inl <= 0: continue
            inl = ease(inl)
            i = int(round((t - at) * FPS))
            tr = tracks[k][i] if 0 <= i < len(tracks[k]) else 0.0
            v = max(v, 0.08 * inl + 0.92 * clamp(tr, 0, 1.0) * inl)
        return v

    times = preview if preview else [i / FPS for i in range(int(DUR * FPS))]
    enc = None
    if not preview:
        enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS),
                                '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p',
                                str(OUT.with_suffix('.video.mp4'))], stdin=subprocess.PIPE)
    for fi, t in enumerate(times):
        plate, cam, chars = layout(t)
        frame = cam_plate(plates[plate], cam)
        if chars:   # shallow depth of field: the room softens behind the characters (more in close shots)
            sig = 2.4 if max(c[1] for c in chars) > 1.2 else 1.3
            frame = cv2.GaussianBlur(frame, (0, 0), sig)
        z, px, py = cam
        for who, sc, x, y, rot in chars:
            mo = mouth(who, t)
            lay = char_layer(L, M, shifts, who, t, mo)
            ph = 0.0 if who == 'leo' else 1.7
            sc = sc * (1 + 0.0035 * math.sin(2 * math.pi * t / 3.6 + ph))   # breathing
            y = y - 4 * mo; rot = rot + 0.35 * math.sin(t * 5.3 + ph) * min(mo, 1)   # small talking nod
            # the camera zoom applies to characters too (same world)
            place(frame, lay, sc * z, x * z + px, y + py, rot)
        # gentle vignette and cut flash-free hard cuts
        frame = np.clip(frame, 0, 255).astype(np.uint8)
        if preview:
            cv2.imwrite(str(OUT.parent / f'pv_{t:05.2f}.png'), frame); continue
        enc.stdin.write(frame.tobytes())
        if fi % 150 == 0: print('frame', fi, flush=True)
    if preview: return
    enc.stdin.close(); enc.wait()
    # ---------------- sound ----------------
    n = int(DUR * SR); voice = np.zeros(n, np.float32); fxa = np.zeros(n, np.float32)
    for k, (who, at) in VOICE.items():
        a = voices[k].copy(); fr = a[:len(a) // 480 * 480].reshape(-1, 480); rr = np.sqrt((fr ** 2).mean(1))
        tgt = 0.15 if GAIN[k] > 1 else 0.11
        a *= tgt / (float(np.sqrt((rr[rr > rr.max() * 0.2] ** 2).mean())) + 1e-6)
        i = int(at * SR); voice[i:i + len(a)] += a[:max(0, n - i)]

    def add(s, at, vol):
        s = s.astype(np.float32); s = s / (np.abs(s).max() + 1e-6) * vol; i = int(at * SR)
        if i < n: fxa[i:i + len(s)] += s[:max(0, n - i)]
    step = sfx('steps')[:int(0.12 * SR)]
    for st in steps_in(0.0, 2.6) + steps_in(10.6, 12.25) + [23.75, 24.0]: add(step, st, 0.22)
    rng = np.random.default_rng(4)
    def rustle(d=0.25):
        x = rng.standard_normal(int(SR * d)); x = np.convolve(x, np.ones(30) / 30, 'same'); return x * np.sin(np.linspace(0, math.pi, len(x)))
    for who in POSE_KEYS:
        for k, p in POSE_KEYS[who][1:]: add(rustle(), k, 0.05)
    add(rustle(0.4), 6.95, 0.12); add(rustle(0.3), 12.25, 0.08)   # sofa cushion as Mia sits, and as she gets up
    def clink():   # drawer / cupboard knocks while Leo searches
        t = np.arange(int(SR * 0.18)) / SR
        return (np.sin(2 * math.pi * 820 * t) * 0.5 + np.sin(2 * math.pi * 1320 * t) * 0.3) * np.exp(-t * 28) + rng.standard_normal(len(t)) * np.exp(-t * 60) * 0.3
    for at in (18.8, 19.9, 20.6, 21.1): add(clink(), at, 0.12)
    def jingle():
        out = np.zeros(int(SR * 0.7))
        for j in range(7):
            t = np.arange(int(SR * 0.12)) / SR; f = rng.uniform(3200, 5200)
            s = np.sin(2 * math.pi * f * t) * np.exp(-t * 40); i = int(SR * rng.uniform(0, 0.5)); out[i:i + len(s)] += s
        return out
    add(jingle(), 29.55, 0.2)
    add(sfx('whoosh'), 21.05, 0.10)
    # soft room tone so cuts never fall to silence
    tone = np.convolve(rng.standard_normal(n), np.ones(400) / 400, 'same'); fxa += tone / (np.abs(tone).max() + 1e-6) * 0.006
    for nm, arr in (('voice', voice), ('fx', fxa)):
        with wave.open(str(OUT.with_suffix('')) + f'.{nm}.wav', 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(arr, -1, 1) * 32767).astype(np.int16).tobytes())
    base = str(OUT.with_suffix(''))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(OUT.with_suffix('.video.mp4')), '-i', base + '.voice.wav', '-i', base + '.fx.wav',
                    '-filter_complex', '[1:a][2:a]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11[a]',
                    '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', str(OUT)], check=True)
    print('done', OUT)


if __name__ == '__main__':
    pv = [float(x) for x in sys.argv[4].split(',')] if len(sys.argv) > 4 else None
    main(sys.argv[1], sys.argv[2], sys.argv[3], pv)
