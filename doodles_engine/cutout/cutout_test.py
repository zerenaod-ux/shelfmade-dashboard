"""Doodles CUT-OUT (puppet) test, owner request 2026-12-14. No AI video: Leo and Mia are cut once from an approved
Doodles frame (same faces and clothes) into a body layer and a head layer, then moved with code: squash and stretch,
lean, jump, fall, head bob with a small delay (secondary motion), blinks, wide shock eyes, raised brows, and a mouth
that opens with the voice (lip sync from loudness). Backgrounds are the same Doodles rooms with the characters
removed (inpainted and softened), a chase plate with speed lines, a top-down floor and an office corner.
Everything runs on a normal CPU (OpenCV + numpy). Voices: the Doodles Qwen3-TTS speakers (Leo = Ryan, Mia = Vivian),
made by .github/workflows/doodles-cutout-voice.yml on a free runner.

usage: python cutout_test.py <assets dir> <voices dir> <out.mp4>
assets dir holds: leo_full.png, mia_full.png (RGBA cutouts on the 1080x1920 source frame), bg_living.png,
bg_kitchen.png, src_office.png, src_living.png, office_plant.png (RGBA), floor.png.
"""
import json, math, subprocess, sys, wave
from pathlib import Path
import numpy as np, cv2

W, H, FPS = 1080, 1920, 30
SR = 24000
A = VO = OUT = None   # set by __main__ (lets cutout_final.py import the sound and timing helpers)

# ---------------- puppets ----------------
RIG = {
    'leo': {'head': [(100, 290), (590, 290), (590, 690), (470, 735), (400, 778), (330, 778), (260, 745), (200, 722), (100, 700)],
            'neck': (372, 790), 'foot': (265, 1920), 'eyes': [(313, 575, 30, 23), (420, 583, 27, 22)], 'mouth': (372, 683, 58),
            'brow': [(313, 522), (430, 528)]},
    'mia': {'head': [(615, 405), (1075, 405), (1075, 845), (965, 865), (880, 835), (830, 818), (705, 818), (645, 848), (600, 805)],
            'neck': (768, 845), 'foot': (800, 1920), 'eyes': [(697, 650, 32, 23), (817, 647, 33, 23)], 'mouth': (763, 731, 44),
            'brow': [(700, 596), (815, 592)]},
}


def load_puppet(name):
    full = cv2.imread(str(A / f'{name}_full.png'), cv2.IMREAD_UNCHANGED)
    r = RIG[name]
    hm = np.zeros((H, W), np.uint8); cv2.fillPoly(hm, [np.array(r['head'])], 255, cv2.LINE_AA)
    hm = cv2.GaussianBlur(hm, (0, 0), 1.5)
    head = full.copy(); head[:, :, 3] = (full[:, :, 3].astype(np.uint16) * hm // 255).astype(np.uint8)
    # body keeps a neck stump under the jaw so a turning head never shows a gap
    nx, ny = r['neck']; stump = np.zeros((H, W), np.uint8)
    cv2.ellipse(stump, (nx, ny - 40), (70, 90), 0, 0, 360, 255, -1); stump = cv2.GaussianBlur(stump, (0, 0), 6)
    inner = cv2.erode(hm, np.ones((25, 25), np.uint8))   # body stays opaque under the head's soft edge: no seam
    keep = np.maximum(255 - inner, stump)
    body = full.copy(); body[:, :, 3] = (full[:, :, 3].astype(np.uint16) * keep // 255).astype(np.uint8)
    # neck stump colour: fill transparent-but-stump pixels of the body with neck skin so it reads as neck
    skin = full[ny - 70:ny - 40, nx - 20:nx + 20, :3].reshape(-1, 3).mean(0)
    ys, xs = np.where(full[:, :, 3] > 200)
    # crop to bounding boxes to speed up warps
    def crop(img):
        yy, xx = np.where(img[:, :, 3] > 3); x0, x1, y0, y1 = xx.min(), xx.max() + 1, yy.min(), yy.max() + 1
        return img[y0:y1, x0:x1].copy(), (x0, y0)
    hb, ho = crop(head); bb, bo = crop(body)
    # longer legs: the source frame cuts the jeans at the bottom edge, so jumps and falls would show a straight cut.
    # Extend the last rows downward (jeans keep going) so the edge never shows.
    ext = np.repeat(bb[-6:-5], 700, axis=0).astype(np.float32)
    shade = np.linspace(1.0, 0.82, 700, dtype=np.float32)[:, None, None]
    ext[:, :, :3] *= shade
    bb = np.vstack([bb, ext.astype(np.uint8)])
    return {'name': name, 'head': hb, 'head_o': ho, 'body': bb, 'body_o': bo, 'rig': r, 'skin': skin}


def lid_color(img, ox, oy, ex, ey, a, b):
    y0 = int(ey - b * 1.55 - oy); x0 = int(ex - a * 0.5 - ox)
    p = img[max(0, y0):y0 + 6, max(0, x0):x0 + int(a), :3].reshape(-1, 3)
    return p.mean(0) if len(p) else np.array([150, 170, 210])


def face(p, mouth=0.0, blink=0.0, wide=0.0, brow=0.0, look=0.0):
    """Return the head layer with the face set: mouth open 0..1, blink 0..1, wide eyes 0..1, brows up 0..1, look -1..1."""
    img = p['head'].copy(); ox, oy = p['head_o']; r = p['rig']
    if brow > 0 or wide > 0:
        for (ex, ey, a, b), (bx, by) in zip(r['eyes'], r['brow']):
            # move the brow and eye area up a little (raised brows) and scale the eye (wide eyes)
            cx, cy = ex - ox, ey - oy
            x0, y0, x1, y1 = int(cx - a * 2.1), int(cy - b * 4.2), int(cx + a * 2.1), int(cy + b * 1.9)
            x0, y0 = max(0, x0), max(0, y0); x1, y1 = min(img.shape[1], x1), min(img.shape[0], y1)
            patch = img[y0:y1, x0:x1].copy()
            s = 1 + 0.22 * wide; dy = -14 * brow - 4 * wide
            M = np.float32([[s, 0, (cx - x0) * (1 - s)], [0, s, (cy - y0) * (1 - s) + dy]])
            warped = cv2.warpAffine(patch, M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            fm = np.zeros(patch.shape[:2], np.float32)
            cv2.ellipse(fm, (int(cx - x0), int(cy - y0 - b * 1.3)), (int(a * 1.75), int(b * 3.0)), 0, 0, 360, 1.0, -1)
            fm = cv2.GaussianBlur(fm, (0, 0), 6)[:, :, None]
            img[y0:y1, x0:x1, :3] = (warped[:, :, :3] * fm + patch[:, :, :3] * (1 - fm)).astype(np.uint8)
    if look != 0:
        for (ex, ey, a, b) in r['eyes']:
            cx, cy = ex - ox, ey - oy
            x0, y0, x1, y1 = int(cx - a), int(cy - b), int(cx + a), int(cy + b)
            patch = img[y0:y1, x0:x1].copy()
            M = np.float32([[1, 0, look * a * 0.35], [0, 1, 0]])
            warped = cv2.warpAffine(patch, M, (x1 - x0, y1 - y0), borderMode=cv2.BORDER_REPLICATE)
            fm = np.zeros(patch.shape[:2], np.float32); cv2.ellipse(fm, (a, b), (int(a * 0.9), int(b * 0.85)), 0, 0, 360, 1.0, -1)
            fm = cv2.GaussianBlur(fm, (0, 0), 2)[:, :, None]
            img[y0:y1, x0:x1, :3] = (warped[:, :, :3] * fm + patch[:, :, :3] * (1 - fm)).astype(np.uint8)
    if blink > 0.02:
        S = 4
        for (ex, ey, a, b) in r['eyes']:
            a2, b2 = a * (1 + 0.22 * wide), b * (1 + 0.22 * wide)
            cx, cy = ex - ox, ey - oy - 4 * wide
            col = lid_color(img, 0, 0, cx, cy, a2, b2)
            x0, y0 = int(cx - a2 - 6), int(cy - b2 - 6); w, h = int(2 * a2 + 12), int(2 * b2 + 12)
            big = np.zeros((h * S, w * S), np.uint8)
            cv2.ellipse(big, (int((cx - x0) * S), int((cy - y0) * S)), (int((a2 + 2) * S), int((b2 + 2) * S)), 0, 0, 360, 255, -1)
            cut = int((cy - y0 - b2 - 2 + (2 * b2 + 4) * blink) * S)
            big[max(0, cut):] = 0
            lid = cv2.resize(big, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32)[:, :, None] / 255
            roi = img[y0:y0 + h, x0:x0 + w, :3].astype(np.float32)
            roi = roi * (1 - lid) + col * lid
            if blink > 0.5:   # lash line where the lid meets
                yl = int(cy - y0 - b2 + (2 * b2) * blink)
                lash = np.zeros((h * S, w * S), np.uint8)
                cv2.ellipse(lash, (int((cx - x0) * S), int((yl - 1) * S)), (int(a2 * S * 0.95), int(3 * S)), 0, 0, 180, 255, int(2.5 * S))
                lm = cv2.resize(lash, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32)[:, :, None] / 255
                roi = roi * (1 - lm * 0.85) + np.array([40, 35, 45]) * lm * 0.85
            img[y0:y0 + h, x0:x0 + w, :3] = np.clip(roi, 0, 255).astype(np.uint8)
    if mouth > 0.04:
        mx, my, mw = r['mouth']; cx, cy = mx - ox, my - oy
        S = 4; w, h = int(mw * 2.4), int(mw * 1.8); x0, y0 = int(cx - w / 2), int(cy - h * 0.35)
        big = np.zeros((h * S, w * S, 4), np.uint8)
        rx = mw * (0.55 + 0.25 * mouth); ry = mw * 0.55 * mouth
        c = (int((cx - x0) * S), int((cy - y0 + ry * 0.35) * S))
        skin = img[int(cy + mw * 0.55):int(cy + mw * 0.65), int(cx - 8):int(cx + 8), :3].reshape(-1, 3).mean(0)
        lip = tuple(int(v) for v in (skin * np.array([0.62, 0.62, 0.82])))
        cv2.ellipse(big, c, (int((rx + 3) * S), int((ry + 3) * S)), 0, 0, 360, lip + (255,), -1, cv2.LINE_AA)
        cv2.ellipse(big, c, (int(rx * S), int(ry * S)), 0, 0, 360, (38, 22, 52, 255), -1, cv2.LINE_AA)
        # top teeth and a hint of tongue
        tm = np.zeros(big.shape[:2], np.uint8); cv2.ellipse(tm, c, (int(rx * S), int(ry * S)), 0, 0, 360, 255, -1)
        teeth = np.zeros_like(tm); cv2.rectangle(teeth, (0, 0), (big.shape[1], int(c[1] - ry * S * 0.45)), 255, -1)
        tt = (tm > 0) & (teeth > 0); big[tt] = (232, 236, 240, 255)
        tongue = np.zeros_like(tm); cv2.ellipse(tongue, (c[0], int(c[1] + ry * S * 0.75)), (int(rx * S * 0.6), int(ry * S * 0.45)), 0, 0, 360, 255, -1)
        big[(tm > 0) & (tongue > 0)] = (90, 80, 190, 255)
        sm = cv2.resize(big, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32)
        al = sm[:, :, 3:] / 255
        roi = img[y0:y0 + h, x0:x0 + w, :3].astype(np.float32)
        img[y0:y0 + h, x0:x0 + w, :3] = (roi * (1 - al) + sm[:, :, :3] * al).astype(np.uint8)
    return img


def place(canvas, layer, M, alpha_mul=1.0):
    """Warp an RGBA layer with the 2x3 matrix M (layer pixel -> canvas pixel) and blend it over the canvas (float32 BGR)."""
    h, w = layer.shape[:2]
    pts = np.array([[0, 0, 1], [w, 0, 1], [0, h, 1], [w, h, 1]], np.float32) @ M.T
    x0, y0 = np.floor(pts.min(0)).astype(int); x1, y1 = np.ceil(pts.max(0)).astype(int)
    x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, canvas.shape[1]), min(y1, canvas.shape[0])
    if x1 <= x0 or y1 <= y0: return
    M2 = M.copy(); M2[:, 2] -= (x0, y0)
    wl = cv2.warpAffine(layer, M2, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    a = wl[:, :, 3:].astype(np.float32) / 255 * alpha_mul
    roi = canvas[y0:y1, x0:x1]
    roi *= (1 - a); roi += wl[:, :, :3].astype(np.float32) * a


def aff(sx=1, sy=1, rot=0, px=0, py=0, tx=0, ty=0):
    """Scale/rotate about pivot (px,py) then move by (tx,ty)."""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    R = np.array([[c * sx, -s * sy], [s * sx, c * sy]], np.float32)
    t = np.array([px, py], np.float32) - R @ np.array([px, py], np.float32) + np.array([tx, ty], np.float32)
    return np.hstack([R, t[:, None]]).astype(np.float32)


def draw_puppet(canvas, p, st, world):
    """st: dict with x,y (move), sx,sy (squash/stretch at the feet), rot (lean, degrees), hrot (head tilt), hdy (head lag),
    face params, alpha, flip. world: 2x3 extra transform (room scale)."""
    r = p['rig']; fx, fy = r['foot']; nx, ny = r['neck']
    B = aff(st.get('sx', 1), st.get('sy', 1), st.get('rot', 0), fx, fy, st.get('x', 0), st.get('y', 0))
    if st.get('flip'):
        F = np.float32([[-1, 0, 2 * fx], [0, 1, 0]]); B = (np.vstack([B, [0, 0, 1]]) @ np.vstack([F, [0, 0, 1]]))[:2]
    Wm = np.vstack([world, [0, 0, 1]])
    bo = p['body_o']; Tb = np.float32([[1, 0, bo[0]], [0, 1, bo[1]], [0, 0, 1]])
    MB = (Wm @ np.vstack([B, [0, 0, 1]]) @ Tb)[:2].astype(np.float32)
    place(canvas, p['body'], MB, st.get('alpha', 1))
    neck = (np.vstack([B, [0, 0, 1]]) @ np.array([nx, ny, 1.0]))[:2]
    Hh = aff(1, 1, st.get('rot', 0) * 0.6 + st.get('hrot', 0), nx, ny, neck[0] - nx, neck[1] - ny + st.get('hdy', 0))
    if st.get('flip'):
        F = np.float32([[-1, 0, 2 * nx], [0, 1, 0]]); Hh = (np.vstack([Hh, [0, 0, 1]]) @ np.vstack([F, [0, 0, 1]]))[:2]
    ho = p['head_o']; Th = np.float32([[1, 0, ho[0]], [0, 1, ho[1]], [0, 0, 1]])
    MH = (Wm @ np.vstack([Hh, [0, 0, 1]]) @ Th)[:2].astype(np.float32)
    img = face(p, st.get('mouth', 0), st.get('blink', 0), st.get('wide', 0), st.get('brow', 0), st.get('look', 0))
    place(canvas, img, MH, st.get('alpha', 1))


# ---------------- easing and helpers ----------------
def clamp(x, a=0, b=1): return max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def back(x, s=1.7): x = clamp(x) - 1; return 1 + x * x * ((s + 1) * x + s)
def spring(t, f=3.0, d=4.0): return math.exp(-d * t) * math.cos(2 * math.pi * f * t) if t >= 0 else 0.0
def blink_at(t, times, dur=0.16):
    for b in times:
        if b <= t <= b + dur: return math.sin(math.pi * (t - b) / dur)
    return 0.0


# ---------------- audio: voices, lip sync, sound effects ----------------
def read_wav(p):
    with wave.open(str(p)) as w:
        sr = w.getframerate(); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        if w.getnchannels() > 1: a = a.reshape(-1, w.getnchannels()).mean(1)
    if sr != SR: a = np.interp(np.linspace(0, len(a) - 1, int(len(a) * SR / sr)), np.arange(len(a)), a)
    return a.astype(np.float32)


def env_per_frame(a):
    n = int(len(a) / SR * FPS) + 1; out = np.zeros(n)
    for i in range(n):
        s = a[int(i * SR / FPS):int((i + 1) * SR / FPS)]
        out[i] = math.sqrt(float((s * s).mean())) if len(s) else 0
    out = out / (np.percentile(out, 95) + 1e-6)
    out = np.convolve(out, [0.25, 0.5, 0.25], 'same')
    return np.clip((out - 0.08) * 1.25, 0, 1)


rng = np.random.default_rng(14)
def tt(d): return np.arange(int(SR * d)) / SR
def sfx(name):
    if name == 'whoosh':
        n = rng.standard_normal(int(SR * 0.45)); f = np.linspace(400, 3000, len(n))
        y = np.zeros_like(n); a = 0.0
        for i in range(len(n)):   # sweeping one-pole low-pass
            k = f[i] / SR * 2 * math.pi; a += (n[i] - a) * min(1, k); y[i] = a
        return y * np.sin(np.linspace(0, math.pi, len(y))) * 2.2
    if name == 'thud':
        t = tt(0.5); return (np.sin(2 * math.pi * (70 - 40 * t) * t) * np.exp(-t * 9) * 1.2 + rng.standard_normal(len(t)) * np.exp(-t * 40) * 0.4)
    if name == 'boing':
        t = tt(0.6); f = 220 + 140 * np.sin(2 * math.pi * 7 * t) * np.exp(-t * 4); ph = 2 * math.pi * np.cumsum(f) / SR
        return np.sin(ph) * np.exp(-t * 4) * 0.8
    if name == 'pop':
        t = tt(0.12); return np.sin(2 * math.pi * (900 - 5000 * t) * t) * np.exp(-t * 45)
    if name == 'tiptoe':
        out = np.zeros(int(SR * 0.6))
        for k in range(3):
            t = tt(0.05); s = np.sin(2 * math.pi * 1400 * t) * np.exp(-t * 120) * 0.5
            i = int(SR * 0.2 * k); out[i:i + len(s)] += s
        return out
    if name == 'crickets':
        t = tt(2.0); car = np.sin(2 * math.pi * 4300 * t); gate = (np.sin(2 * math.pi * 26 * t) > 0.3) * (np.sin(2 * math.pi * 1.6 * t) > 0)
        return car * gate * 0.18
    if name == 'trombone':
        out = []
        for f0, d in ((294, 0.35), (277, 0.35), (262, 0.35), (247, 1.0)):
            t = tt(d); vib = 1 + 0.012 * np.sin(2 * math.pi * 6 * t) * (d > 0.5)
            ph = 2 * math.pi * np.cumsum(f0 * vib) / SR
            s = (np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.3 * np.sin(3 * ph)) * np.minimum(1, t * 30) * np.exp(-t * (1.2 if d > 0.5 else 3))
            out.append(s * 0.35)
        return np.concatenate(out)
    if name == 'sting':
        t = tt(1.2); s = sum(np.sin(2 * math.pi * f * t) for f in (110, 116.5, 164.8)) * np.minimum(1, t * 8) * np.exp(-t * 1.5)
        return s * 0.35
    if name == 'skid':
        t = tt(0.55); return np.sin(2 * math.pi * (1800 + 300 * np.sin(2 * math.pi * 30 * t)) * t) * np.exp(-t * 3) * 0.35 + rng.standard_normal(len(t)) * np.exp(-t * 4) * 0.15
    if name == 'slide_up':
        t = tt(0.5); f = 400 + 1400 * t / 0.5; return np.sin(2 * math.pi * np.cumsum(f) / SR) * 0.5 * np.sin(np.linspace(0, math.pi, len(t)))
    if name == 'yelp':
        t = tt(0.7); f = 900 + 700 * np.sin(2 * math.pi * 3 * t); return np.sign(np.sin(2 * math.pi * np.cumsum(f) / SR)) * 0.18 * np.exp(-t * 2.5)
    if name == 'steps':
        out = np.zeros(int(SR * 2.4))
        for k in range(12):
            t = tt(0.08); s = (rng.standard_normal(len(t)) * 0.6 + np.sin(2 * math.pi * 160 * t)) * np.exp(-t * 60) * 0.6
            i = int(SR * 0.19 * k); out[i:i + len(s)] += s
        return out
    if name == 'boom':
        t = tt(0.9); return np.sin(2 * math.pi * (55 + 30 * np.exp(-t * 6)) * t) * np.exp(-t * 3.5) * 1.3 + rng.standard_normal(len(t)) * np.exp(-t * 14) * 0.5
    if name == 'sparkle':
        out = np.zeros(int(SR * 1.2))
        for k, f in enumerate((1568, 2093, 2637, 3136, 2637)):
            t = tt(0.35); s = np.sin(2 * math.pi * f * t) * np.exp(-t * 10) * 0.25; i = int(SR * 0.12 * k); out[i:i + len(s)] += s
        return out
    raise KeyError(name)


# ---------------- story: 18 shots, 4 lines ----------------
LINES = {'l1': ('leo', 0.25), 'l2': ('leo', 7.75), 'l3': ('mia', 12.25), 'l4': ('leo', 19.85)}
SFX = [('tiptoe', 2.6), ('tiptoe', 3.4), ('tiptoe', 4.2), ('tiptoe', 5.2), ('tiptoe', 6.1), ('slide_up', 7.25), ('boom', 7.7),
       ('crickets', 9.7), ('trombone', 14.7), ('whoosh', 17.2), ('thud', 17.75), ('sparkle', 19.4), ('sting', 22.5),
       ('slide_up', 25.0), ('whoosh', 25.4), ('steps', 27.4), ('whoosh', 27.6), ('boing', 30.1), ('whoosh', 30.3),
       ('skid', 32.4), ('whoosh', 35.0), ('thud', 35.35), ('pop', 36.4), ('tiptoe', 37.8), ('pop', 40.2), ('boing', 40.25),
       ('yelp', 40.4), ('whoosh', 42.6)]
SHOTS = [0, 2.4, 5.0, 7.4, 9.6, 12.0, 14.6, 17.0, 19.4, 22.4, 25.0, 27.4, 30.0, 32.4, 35.0, 37.6, 40.2, 42.8, 45.6]
DUR = SHOTS[-1]


def main():
    P = {n: load_puppet(n) for n in ('leo', 'mia')}
    plates = {k: cv2.imread(str(A / f'{k}.png')) for k in ('bg_living', 'bg_kitchen', 'floor', 'office')}
    plant = None   # (a cut-out office plant did not separate cleanly; Leo peeks from the frame edge instead)
    # chase plate: the living room smeared sideways (speed) - lines added per frame
    sm = cv2.resize(plates['bg_living'], (40, H), interpolation=cv2.INTER_AREA)
    plates['chase'] = cv2.resize(cv2.resize(sm, (40, 60)), (W * 2, H), interpolation=cv2.INTER_CUBIC)
    voices = {k: read_wav(VO / f'{k}.wav') for k in LINES}
    mouth = {}
    for k, (who, at) in LINES.items():
        e = env_per_frame(voices[k]); f0 = int(at * FPS)
        for i, v in enumerate(e): mouth[(who, f0 + i)] = max(mouth.get((who, f0 + i), 0), float(v))

    PREVIEW = [float(x) for x in sys.argv[4].split(',')] if len(sys.argv) > 4 else None
    enc = None if PREVIEW else subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', str(OUT.with_suffix('.video.mp4'))],
                           stdin=subprocess.PIPE)
    nfr = int(DUR * FPS)
    order = [int(x * FPS) for x in PREVIEW] if PREVIEW else range(nfr)
    shake_events = [(7.75, 22), (17.75, 30), (35.35, 22), (40.25, 18)]
    for fi in order:
        t = fi / FPS
        k = max(i for i, s in enumerate(SHOTS[:-1]) if t >= s); u = t - SHOTS[k]; L = SHOTS[k + 1] - SHOTS[k]
        mo = {n: mouth.get((n, fi), 0) for n in ('leo', 'mia')}
        leo = {'mouth': mo['leo'], 'blink': blink_at(t, [3.1, 8.9, 15.6, 23.9, 33.8, 41.6])}
        mia = {'mouth': mo['mia'], 'blink': blink_at(t, [1.4, 5.8, 10.6, 13.9, 26.1, 38.9])}
        plate, cam, cast, world, fx = 'bg_living', (540, 960, 1.0), [], np.float32([[1, 0, 0], [0, 1, 0]]), []
        breathe = 0.006 * math.sin(2 * math.pi * 0.35 * t)
        if k == 0:    # hook: Leo leans into camera, whispering
            leo.update(sy=1 + breathe, rot=-4 * ease(u / 1.2), hrot=-6, look=0.6 * math.sin(u * 3), brow=0.4)
            cast = [('mia', dict(mia)), ('leo', leo)]; cam = (380, 640, 1.9 + 0.25 * ease(u / L))
        elif k == 1:  # tiptoe across the room
            step = abs(math.sin(math.pi * u / 0.8)); leo.update(x=70 * ease(u / L), y=-26 * step, sy=1 - 0.03 * (1 - step), sx=1 + 0.02 * (1 - step), rot=6, hrot=-3 * step, look=0.8)
            mia.update(hrot=2 * math.sin(u), look=-0.3)
            cast = [('mia', mia), ('leo', leo)]; cam = (560, 900, 1.12)
        elif k == 2:  # crouch, sneaky
            sq = ease(u / 0.6); step = abs(math.sin(math.pi * u / 0.55))
            leo.update(x=70 + 40 * ease(u / L), y=-14 * step, sy=1 - 0.10 * sq, sx=1 + 0.05 * sq, rot=10 * sq, hrot=-8, blink=0.45, look=1.0)
            mia.update(look=-0.4)
            cast = [('mia', mia), ('leo', leo)]; cam = (480, 900, 1.45)
        elif k == 3:  # BOO! big stretch jump
            j = back(u / 0.35); fall = ease((u - 1.2) / 0.6)
            leo.update(x=110, y=-70 * j * (1 - fall), sy=1 + 0.08 * j * (1 - fall) - 0.06 * spring(u - 1.8), sx=1 - 0.07 * j * (1 - fall), rot=-8 * j,
                       hrot=8 * spring(u, 2.5, 3), wide=1, brow=1, hdy=-10 * j)
            mia.update(look=-0.2)
            cast = [('mia', mia), ('leo', leo)]; cam = (560, 960, 1.0 + 0.04 * ease(u / 0.3))
            fx.append(('flash', clamp(1 - u / 0.25)))
        elif k == 4:  # Mia: not even a flinch (crickets)
            mia.update(blink=max(mia['blink'], blink_at(u, [1.0], 0.5) * 0.9), hrot=2 * ease(u / L), look=-0.5)
            cast = [('leo', dict(leo, x=110, sy=1.0)), ('mia', mia)]; cam = (790, 700, 2.0)
        elif k == 5:  # "I saw you in the window."
            mia.update(hrot=-3 + 2 * math.sin(u * 2), brow=0.25 * ease(u / 1.0), look=-0.6)
            cast = [('leo', dict(leo, x=110)), ('mia', mia)]; cam = (790, 700, 2.0 - 0.1 * ease(u / L))
        elif k == 6:  # Leo deflates (sad trombone)
            d = ease(u / 1.8); leo.update(x=110, sy=1 - 0.14 * d, sx=1 + 0.05 * d, rot=4 * d, hrot=9 * d, hdy=6 * d, look=-0.5, blink=0.35 * d)
            cast = [('mia', mia), ('leo', leo)]; cam = (380, 760, 1.7)
        elif k == 7:  # topples backwards out of frame
            f = clamp((u - 0.25) / 0.55) ** 2
            leo.update(x=110 - 120 * f, rot=-85 * f, wide=1, brow=1, hrot=-10 * f, look=0.4)
            cast = [('mia', mia), ('leo', leo)]; cam = (420, 900, 1.3)
            fx.append(('dust', clamp((u - 0.75) / 0.8)))
        elif k == 8:  # top-down: Leo on the floor, dizzy stars, "Best of three?"
            plate = 'floor'; world = np.float32([[0.6, 0, -203], [0, 0.6, -216]]); leo.update(rot=90, wide=0.2, look=math.sin(u * 4) * 0.8)
            cast = [('leo', leo)]; cam = (560, 980, 1.0 + 0.1 * ease(u / L)); fx.append(('stars', u))
        elif k == 9:  # Mia leans in over him from the top (ominous)
            plate = 'floor'; world = np.float32([[0.6, 0, -203], [0, 0.6, -216]]); leo.update(rot=90, wide=1, brow=1)
            lean = ease(u / 1.4)
            mia.update(rot=180, x=568, y=-1800 + 260 * lean, hrot=-6 * lean, brow=0.5, blink=max(mia['blink'], 0.35 * lean))
            cast = [('leo', leo), ('mia', mia)]; cam = (560, 900, 1.05 + 0.2 * lean)
        elif k == 10:  # Leo shoots up and dashes off
            up = back(u / 0.3); go = ease((u - 0.9) / 0.6)
            leo.update(x=110 + 900 * go, y=-40 * up * (1 - go), sy=1 + 0.12 * (1 - up) * 0 + 0.1 * spring(u, 3, 5), sx=1 + 0.12 * go, rot=18 * go, wide=1, brow=1, hrot=-6 * go)
            cast = [('mia', dict(mia, blink=0.4)), ('leo', leo)]; cam = (560, 860, 1.15)
            fx.append(('blur', go * (1 - clamp((u - 1.6) / 0.4))))
        elif k == 11:  # chase: Leo runs through the speed lines
            plate = 'chase'; run = math.sin(u * 2 * math.pi * 3.2)
            leo.update(x=-420 + 520 * (u / L), y=-20 * abs(run) - 60, rot=16 + 3 * run, hrot=-4 * run, wide=1, brow=1, look=-1.0, mouth=0.65 + 0.2 * run)
            cast = [('leo', leo)]; cam = (540, 960, 1.05); fx.append(('lines', t))
        elif k == 12:  # Mia strolls after him, calm
            plate = 'chase'; step = math.sin(u * 2 * math.pi * 1.4)
            mia.update(x=-560 + 420 * (u / L), y=-14 * abs(step) - 60, rot=3, hrot=3 * step, look=1.0, brow=0.2)
            cast = [('mia', mia)]; cam = (540, 960, 1.05); fx.append(('lines', t * 0.4))
        elif k == 13:  # kitchen: skid in, look left and right
            plate = 'bg_kitchen'; world = aff(1.08, 1.08, 0, 540, 1920)
            sk = 1 - (1 - clamp(u / 0.5)) ** 3
            leo.update(x=-500 + 500 * sk, rot=-12 * (1 - sk) + 6 * spring(u - 0.5, 2, 3), sx=1 + 0.08 * (1 - sk), wide=1, look=math.copysign(1, math.sin(u * 5)) if u > 0.8 else 0,
                       hrot=8 * math.sin(u * 5) * clamp(u - 0.8))
            mia.update(look=-0.9, brow=0.2)   # gag: Mia is somehow already in the kitchen
            cast = [('mia', mia), ('leo', leo)]; cam = (500, 900, 1.12); fx.append(('dust', clamp(u / 0.6) * 0.8))
        elif k == 14:  # dives down behind the counter; Mia slides in
            plate = 'bg_kitchen'; world = aff(1.08, 1.08, 0, 540, 1920)
            d = back(clamp((u - 0.2) / 0.35))
            leo.update(y=380 * d, sy=1 - 0.08 * d, sx=1 + 0.05 * d, rot=-6 * d, wide=1, brow=1, look=0.8, hrot=-6 * d)   # 'hiding' badly
            mia.update(look=-1.0, hrot=-8 * ease((u - 0.8) / 0.6), brow=0.3, blink=max(mia['blink'], 0.3))
            cast = [('mia', mia), ('leo', leo)]; cam = (560, 980, 1.12)
        elif k == 15:  # office: Leo peeks from behind the plant, sweating
            plate = 'office'; peek = ease(u / 0.8)
            leo.update(x=1000 - 180 * peek, y=60, rot=-10 * peek, wide=0.6, look=-1.0, blink=0.2)
            cast = [('leo', leo)]; cam = (560, 960, 1.0); fx += [('sweat', u)]
        elif k == 16:  # Mia pops up right behind him; Leo jumps
            plate = 'office'; pop = back(clamp(u / 0.3)); j = back(clamp((u - 0.05) / 0.25)); dn = ease((u - 1.2) / 0.6)
            leo.update(x=780, y=60 - 140 * j * (1 - dn), sy=1 + 0.10 * j * (1 - dn), sx=1 - 0.08 * j * (1 - dn), wide=1, brow=1, mouth=0.9 * j * (1 - dn), hrot=10 * spring(u, 3, 4))
            mia.update(x=-560, y=900 - 840 * pop, look=1.0, brow=0.4, hrot=-5)
            cast = [('mia', mia), ('leo', leo)]; cam = (560, 960, 1.0); pass
        else:         # back to the start: Leo leans in again (loop)
            leo.update(sy=1 + breathe, rot=-4 * ease(u / 1.2 + 1), hrot=-6, look=0.6 * math.sin(u * 3), brow=0.4)
            cast = [('mia', dict(mia)), ('leo', leo)]; cam = (380 + 0 * u, 640, 1.9 - 0.0 * u)
            if L - u < 0.5: cam = (380, 640, 1.9)
        # ------- render world -------
        base = plates[plate]
        if plate == 'chase':
            off = int((t * 2600) % W); canvas = base[:, off:off + W].astype(np.float32)
        else:
            canvas = base.astype(np.float32).copy()
        for kind, v in fx:
            if kind == 'lines':
                r2 = np.random.default_rng(int(v * 30))
                for _ in range(16):
                    y = int(r2.uniform(80, H - 80)); x = int(r2.uniform(-200, W)); ln = int(r2.uniform(250, 700))
                    cv2.line(canvas, (x, y), (x + ln, y), (255, 255, 255), int(r2.uniform(3, 9)), cv2.LINE_AA)
        for name, st in cast:
            draw_puppet(canvas, P[name], st, world)
        for kind, v in fx:
            if kind == 'plant' and plant is not None:
                place(canvas, plant, np.float32([[1.2, 0, 560], [0, 1.2, 760]]))
            if kind == 'lines_front':
                r2 = np.random.default_rng(int(v * 30))
                for _ in range(16):
                    y = int(r2.uniform(80, H - 80)); x = int(r2.uniform(-200, W)); ln = int(r2.uniform(250, 700))
                    cv2.line(canvas, (x, y), (x + ln, y), (255, 255, 255), int(r2.uniform(3, 9)), cv2.LINE_AA)
            if kind == 'dust' and 0 < v < 1:
                for i in range(9):
                    ang = math.pi * (0.1 + 0.8 * i / 8); rr = 60 + 260 * v
                    c = (int(380 + rr * math.cos(ang) * 1.6), int(1780 - rr * math.sin(ang) * 0.6))
                    ov = canvas.copy(); cv2.circle(ov, c, int(50 + 70 * v), (205, 215, 225), -1, cv2.LINE_AA)
                    canvas = canvas * (0.75 + 0.25 * v) + ov * (0.25 - 0.25 * v)
            if kind == 'stars':
                for i in range(5):
                    a = v * 4 + i * 2 * math.pi / 5; cx, cy = 860 + 170 * math.cos(a), 1000 + 60 * math.sin(a)
                    pts = [(cx + (34 if j % 2 == 0 else 14) * math.cos(j * math.pi / 5 - math.pi / 2), cy + (34 if j % 2 == 0 else 14) * math.sin(j * math.pi / 5 - math.pi / 2)) for j in range(10)]
                    cv2.fillPoly(canvas, [np.array(pts, np.int32)], (80, 215, 255), cv2.LINE_AA)
                    cv2.polylines(canvas, [np.array(pts, np.int32)], True, (40, 120, 200), 3, cv2.LINE_AA)
            if kind == 'sweat':
                for i in range(2):
                    ph = (v * 1.3 + i * 0.5) % 1; cx, cy = 650 + 40 * i, int(560 + 160 * ph)
                    cv2.ellipse(canvas, (cx, cy), (11, 17), 0, 0, 360, (250, 225, 190), -1, cv2.LINE_AA)
                    cv2.ellipse(canvas, (cx - 3, cy - 5), (3, 5), 0, 0, 360, (255, 255, 255), -1, cv2.LINE_AA)
        # ------- camera -------
        cx, cy, z = cam
        sx = sy = 0.0
        for at, amp in shake_events:
            if 0 <= t - at < 0.6:
                e = amp * math.exp(-(t - at) * 7); sx += e * math.sin((t - at) * 95); sy += e * math.cos((t - at) * 77)
        cx = clamp(cx, W / 2 / z, W - W / 2 / z); cy = clamp(cy, H / 2 / z, H - H / 2 / z)
        M = np.float32([[z, 0, W / 2 - cx * z + sx], [0, z, H / 2 - cy * z + sy]])
        frame = cv2.warpAffine(np.clip(canvas, 0, 255).astype(np.uint8), M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        for kind, v in fx:
            if kind == 'flash' and v > 0:
                frame = cv2.addWeighted(frame, 1 - 0.5 * v, np.full_like(frame, 255), 0.5 * v, 0)
            if kind == 'blur' and v > 0.05:
                kn = int(5 + 60 * v) | 1; kk = np.zeros((1, kn), np.float32); kk[0] = 1 / kn
                frame = cv2.filter2D(frame, -1, kk)
        # gentle vignette for depth
        if 'VG' not in globals():
            global VG
            yy, xx = np.mgrid[0:H, 0:W]; vg = 1 - 0.22 * (((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.75)) ** 2)
            VG = np.clip(vg, 0.7, 1).astype(np.float32)[:, :, None]
        frame = (frame.astype(np.float32) * VG).astype(np.uint8)
        if PREVIEW:
            cv2.imwrite(str(OUT.parent / f'pv_{t:05.1f}.png'), cv2.resize(frame, (270, 480), interpolation=cv2.INTER_AREA)); continue
        enc.stdin.write(frame.tobytes())
        if fi % 150 == 0: print('frame', fi, '/', nfr, flush=True)
    if PREVIEW: return
    enc.stdin.close(); enc.wait()

    # ------- audio mix -------
    n = int(DUR * SR); voice = np.zeros(n, np.float32); fxa = np.zeros(n, np.float32)
    for k, (who, at) in LINES.items():
        a = voices[k].copy(); fr = a[:len(a) // 480 * 480].reshape(-1, 480); rr = np.sqrt((fr ** 2).mean(1))
        a *= 0.12 / (float(np.sqrt((rr[rr > rr.max() * 0.2] ** 2).mean())) + 1e-6)   # every line equally loud (the whisper too)
        i = int(at * SR); voice[i:i + len(a)] += a[:max(0, n - i)]
    for name, at in SFX:
        s = sfx(name).astype(np.float32); s = s / (np.abs(s).max() + 1e-6) * 0.5; i = int(at * SR); fxa[i:i + len(s)] += s[:max(0, n - i)]
    tmp = OUT.with_suffix('')
    for nm, arr in (('voice', voice), ('fx', fxa)):
        with wave.open(str(tmp) + f'.{nm}.wav', 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(arr, -1, 1) * 32767).astype(np.int16).tobytes())
    print('video and audio stems written')


if __name__ == '__main__':
    A, VO, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    main()
