"""ShelfMade CREATIVE test (owner 2026-12-14, switch WB_CREATIVE=1; only with the hook-open test, never the daily run).

Owner's note on the hook-open test: "boring: it draws one room, walks through a door, draws the next; the figure looks flat;
no movement or styling; I want blot blot drawing creativity". What this adds on top of canvas_whiteboard (HOOK mode):
  1. Drawings come alive after they are drawn: each picture loops a small motion (bounce, wobble, pulse, buzz, swing).
  2. Ink: a paint splat spreads behind each finished picture, with flying droplets; the pencil adds scribble shading.
  3. Camera: a punch-in on every finished picture, a small shake on big moments, pans between rooms.
  4. Scene changes rotate between a page flip, the pencil drawing a path into the next room, and a dive into the
     last picture (replaces the door walk).
  5. Pip, a doodle buddy with a face, stands in the empty bottom corner: happy, shocked or thinking with the
     sentence, points at the newest picture, hops on big moments, blinks.
  6. The pencil never stops: between pictures it doodles small loops next to the last drawing.
Everything here is drawing math on numpy/OpenCV, free, about the same speed as the normal render.
"""
import math
import numpy as np, cv2

MOTIONS = ('bounce', 'spin', 'swing', 'pulse', 'wobble', 'buzz')
TRANSITIONS = ('morph', 'path', 'flip', 'dive')
HATCH = (150, 150, 162)    # colour of the scribble shading (it stays still; the picture moves)


def smooth(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)


def richer(ic, tr, S):
    """Extra strokes that make a simple icon look hand-drawn and finished: a thin sketchy second line beside every
    outline, a white shine on the biggest filled shape, and two little sparkles at the top right."""
    parts = []
    for col, pts in ic['strokes']:
        if len(pts) >= 2:
            parts.append(('s', (95, 95, 108), [(x + 3.0, y + 2.0) for x, y in tr(pts)], 2))
    if ic['fills']:
        big = max(ic['fills'], key=lambda f: (max(p[0] for p in f[1]) - min(p[0] for p in f[1])) * (max(p[1] for p in f[1]) - min(p[1] for p in f[1])))
        xs = [p[0] for p in big[1]]; ys = [p[1] for p in big[1]]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys); w, h = x1 - x0, y1 - y0
        if w > 14 and h > 14:
            arc = [(x0 + w * (0.22 + 0.2 * a), y0 + h * (0.42 - 0.24 * math.sin(a * math.pi / 2))) for a in np.linspace(0, 1, 7)]
            parts.append(('s', (255, 255, 255), tr(arc), 5))
    for (sx, sy, r) in ((104, 2, 7), (114, 20, 4.5)):
        parts.append(('s', (40, 190, 250), tr([(sx - r, sy), (sx + r, sy)]), 3)); parts.append(('s', (40, 190, 250), tr([(sx, sy - r), (sx, sy + r)]), 3))
    return parts


def blob(cx, cy, r, seed, n=30):
    """Irregular ink-splat outline (closed polygon) plus droplets [(x, y, radius)]."""
    rng = np.random.default_rng(seed)
    ph = rng.random(4) * 6.28
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n
        rr = r * (1 + 0.13 * math.sin(3 * a + ph[0]) + 0.08 * math.sin(5 * a + ph[1]) + 0.06 * math.sin(9 * a + ph[2]))
        if rng.random() < 0.18: rr *= 1.18          # little ink spikes
        pts.append((cx + rr * math.cos(a), cy + rr * 0.86 * math.sin(a)))
    drops = []
    for _ in range(6):
        a = rng.random() * 6.28; d = r * (1.12 + rng.random() * 0.5)
        drops.append((cx + d * math.cos(a), cy + d * 0.86 * math.sin(a), max(4.0, r * (0.05 + rng.random() * 0.07))))
    return np.array(pts, np.float32), drops


def splat_colour(room_bgr):
    """A light, friendly paint colour from the room's accent (BGR)."""
    c = np.array(room_bgr, np.float32)
    return tuple(int(v) for v in (c * 0.62 + 255 * 0.38))


def hatch(cx, cy, w, n=6):
    """Scribble shading strokes under a picture (world coords): short slanted lines like a pencil shadow."""
    out = []
    for k in range(n):
        x = cx - w / 2 + w * (k + 0.5) / n
        out.append([(x - 12, cy + 10), (x + 12, cy - 10)])
    return out


def motion_matrix(kind, t, t0, w, h, idx, bottom=None):
    """2x3 affine for a picture drawn on a w x h sprite canvas, alive since t0 (eases in over 0.3 s).
    bottom: y of the picture's base inside the canvas (bounces and wobbles pivot there)."""
    age = t - t0; e = smooth(age / 0.3); ph = idx * 1.7
    by = h * 0.75 if bottom is None else bottom
    cx, cy, ang, sx, sy, dx, dy = w / 2, h / 2, 0.0, 1.0, 1.0, 0.0, 0.0
    if kind == 'bounce':                     # real hops: stretch going up, squash on landing
        per = 1.15; u = ((age + ph) % per) / per; hgt = 4 * u * (1 - u)
        dy = -hgt * 46 * e; cy = by
        if u < 0.12 or u > 0.88: sx, sy = 1 + 0.14 * e, 1 - 0.16 * e
        else: sx, sy = 1 - 0.05 * hgt * e, 1 + 0.08 * hgt * e
    elif kind == 'spin':                     # a quick full turn every 3.4 s, a soft bob in between
        u = (age + ph) % 3.4
        ang = -360 * smooth(u / 0.7) * e if u < 0.7 else 0.0
        dy = -abs(math.sin(age * 3 + ph)) * 8 * e
    elif kind == 'swing':                    # swings from the top like a hanging sign
        ang = 16 * math.sin(age * 2.6 + ph) * e; cy = h * 0.2
    elif kind == 'pulse':                    # breathes, a big heartbeat
        u = (age + ph) % 1.1; beat = math.exp(-((u - 0.1) / 0.07) ** 2) + 0.6 * math.exp(-((u - 0.32) / 0.07) ** 2)
        sx = sy = 1 + 0.15 * beat * e
    elif kind == 'wobble':                   # rocks on its base like a toy
        ang = 13 * math.sin(age * 3.4 + ph) * e; cy = by
    else:                                    # buzz in bursts, like a phone on a table
        on = ((age + ph) % 1.9) < 0.5
        dx = (math.sin(age * 95) * 7 if on else 0) * e; ang = (math.sin(age * 77) * 6 if on else 0) * e
    M = cv2.getRotationMatrix2D((cx, cy), ang, 1.0)
    S = np.array([[sx, 0, cx * (1 - sx)], [0, sy, cy * (1 - sy)], [0, 0, 1]], np.float64)
    M = (np.vstack([M, [0, 0, 1]]) @ S)[:2]
    M[0, 2] += dx; M[1, 2] += dy
    return M


class Buddy:
    """Pip: a doodle kid with a face, drawn fresh each frame with anti-aliased OpenCV shapes, outlines as thick as the
    pictures. Moods: idle, happy, wow, think. Walks (legs and arms swing) when walk is a phase, points at the newest picture."""
    INK = (40, 35, 35)
    SKIN = (196, 222, 250)
    HAIR = (40, 60, 110)

    def __init__(self, accent_bgr, H):
        self.acc = tuple(int(v) for v in accent_bgr); self.s = H / 1280.0

    def draw(self, out, x, y, mood, t, point=None, hop=0.0, walk=None, facing=1):
        s = self.s * 1.05; k = lambda v: v * s; I = self.INK; L = cv2.LINE_AA; T = max(2, int(round(k(5))))
        P = lambda a, b: (int(round(a)), int(round(b)))
        y = y - hop * k(34)
        bob = (abs(math.sin(walk * math.pi)) * k(6)) if walk is not None else math.sin(t * 2.2) * k(2)
        y = y - bob
        sw = math.sin(walk * math.pi) if walk is not None else 0.0          # -1..1 stride
        hip = (x, y - k(62)); sh = (x, y - k(112))
        # legs with shoes
        for side in (-1, 1):
            ang = side * sw * 0.45
            kx, ky = hip[0] + side * k(12), hip[1]
            fx, fy = kx + math.sin(ang) * k(60), ky + math.cos(ang) * k(60)
            cv2.line(out, P(kx, ky), P(fx, fy), I, T, L)
            cv2.ellipse(out, P(fx + facing * k(8), fy), (int(k(17)), int(k(9))), 0, 0, 360, (60, 50, 50), -1, L)
            cv2.ellipse(out, P(fx + facing * k(8), fy), (int(k(17)), int(k(9))), 0, 0, 360, I, max(1, T - 2), L)
        # body: a rounded shirt with a collar and a button
        body = np.array([P(x - k(36), y - k(58)), P(x + k(36), y - k(58)), P(x + k(28), y - k(116)), P(x - k(28), y - k(116))], np.int32)
        cv2.fillPoly(out, [body], self.acc, L); cv2.polylines(out, [body], True, I, T, L)
        cv2.line(out, P(x - k(14), y - k(116)), P(x, y - k(100)), I, max(2, T - 2), L); cv2.line(out, P(x + k(14), y - k(116)), P(x, y - k(100)), I, max(2, T - 2), L)
        cv2.circle(out, P(x, y - k(82)), int(k(3.5)), I, -1, L)
        # arms with elbows and hands
        def arm(shoulder, hand, elbow_out):
            mx, my = (shoulder[0] + hand[0]) / 2 + elbow_out[0], (shoulder[1] + hand[1]) / 2 + elbow_out[1]
            cv2.line(out, P(*shoulder), P(mx, my), I, T, L); cv2.line(out, P(mx, my), P(*hand), I, T, L)
            cv2.circle(out, P(*hand), int(k(9)), self.SKIN, -1, L); cv2.circle(out, P(*hand), int(k(9)), I, max(1, T - 2), L)
            cv2.circle(out, P(hand[0] + k(6), hand[1] - k(6)), int(k(3.5)), self.SKIN, -1, L)    # thumb
        shR, shL = (x + k(28), y - k(108)), (x - k(28), y - k(108))
        if walk is not None:
            arm(shR, (shR[0] - sw * k(30), shR[1] + k(52)), (k(8), 0)); arm(shL, (shL[0] + sw * k(30), shL[1] + k(52)), (-k(8), 0))
        else:
            if point is not None:
                dx, dy = point[0] - shR[0], point[1] - shR[1]; d = math.hypot(dx, dy) or 1
                arm(shR, (shR[0] + dx / d * k(64), shR[1] + dy / d * k(64)), (0, k(6)))
            else:
                arm(shR, (shR[0] + k(30), shR[1] + k(46)), (k(10), 0))
            hx0, hy0 = x, y - k(165)
            if mood == 'think': arm(shL, (hx0 - k(10), hy0 + k(52)), (-k(26), k(14)))              # hand on chin
            elif mood in ('wow', 'happy'): arm(shL, (shL[0] - k(40), shL[1] - k(48) - abs(math.sin(t * 9)) * k(12)), (-k(16), 0))   # waving
            else: arm(shL, (shL[0] - k(26), shL[1] + k(48)), (-k(10), 0))
        # head
        hx, hy = x + (k(4) * facing if walk is not None else 0), y - k(168); R = k(52)
        cv2.circle(out, P(hx, hy), int(R), self.SKIN, -1, L); cv2.circle(out, P(hx, hy), int(R), I, T, L)
        cv2.circle(out, P(hx - R * 0.98, hy + k(4)), int(k(11)), self.SKIN, -1, L); cv2.circle(out, P(hx - R * 0.98, hy + k(4)), int(k(11)), I, max(1, T - 2), L)  # ear
        cv2.circle(out, P(hx + R * 0.98, hy + k(4)), int(k(11)), self.SKIN, -1, L); cv2.circle(out, P(hx + R * 0.98, hy + k(4)), int(k(11)), I, max(1, T - 2), L)
        # hair: a swoopy cap with spiky strands
        hair = [P(hx - R * 1.02, hy - k(2))]
        for j in range(9):
            a = math.pi * (1.02 + 0.96 * j / 8); rr = R * (1.22 if j % 2 else 1.04)
            hair.append(P(hx + math.cos(a) * rr + k(4), hy + math.sin(a) * rr - k(4)))
        hair.append(P(hx + R * 1.02, hy - k(4))); hair.append(P(hx + k(18), hy - R * 0.55)); hair.append(P(hx - k(10), hy - R * 0.38)); hair.append(P(hx - k(30), hy - R * 0.55))
        hp = np.array(hair, np.int32); cv2.fillPoly(out, [hp], self.HAIR, L); cv2.polylines(out, [hp], True, I, max(2, T - 1), L)
        for j in range(3):                     # strand lines
            cv2.line(out, P(hx - k(20) + j * k(18), hy - R * 0.9), P(hx - k(12) + j * k(18), hy - R * 0.55), (80, 100, 160), max(1, T - 3), L)
        # face
        blink = (t % 3.3) < 0.12 and mood != 'wow'
        lookx = 0 if point is None or walk is not None else max(-1, min(1, (point[0] - hx) / k(200))) * k(5)
        looky = -k(6) if mood == 'think' else (0 if point is None or walk is not None else max(-1, min(1, (point[1] - hy) / k(200))) * k(4))
        if walk is not None: lookx = facing * k(5)
        for side in (-1, 1):
            c = (hx + side * k(19), hy - k(2))
            if blink:
                cv2.line(out, P(c[0] - k(9), c[1]), P(c[0] + k(9), c[1]), I, max(2, T - 2), L); continue
            if mood == 'happy':                 # smiling closed eyes
                cv2.ellipse(out, P(*c), (int(k(10)), int(k(8))), 0, 200, 340, I, max(2, T - 1), L); continue
            rx, ry = (k(13), k(15)) if mood == 'wow' else (k(10), k(12))
            cv2.ellipse(out, P(*c), (int(rx), int(ry)), 0, 0, 360, (255, 255, 255), -1, L); cv2.ellipse(out, P(*c), (int(rx), int(ry)), 0, 0, 360, I, max(1, T - 3), L)
            pr = k(4) if mood == 'wow' else k(5.5)
            cv2.circle(out, P(c[0] + lookx, c[1] + looky), int(pr), I, -1, L)
            cv2.circle(out, P(c[0] + lookx + k(2), c[1] + looky - k(2)), max(1, int(k(1.6))), (255, 255, 255), -1, L)
        # brows
        for side in (-1, 1):
            bx = hx + side * k(19); byy = hy - (k(26) if mood == 'wow' else k(20))
            tilt = (k(6) * side if mood == 'think' and side > 0 else 0) + (-k(3) * side if mood == 'happy' else 0)
            cv2.line(out, P(bx - k(10), byy + (tilt if side < 0 else 0)), P(bx + k(10), byy - (tilt if side > 0 else 0)), I, max(2, T - 1), L)
        # mouth
        m = (hx + (k(6) if mood == 'think' else 0), hy + k(24))
        if mood == 'wow':
            cv2.ellipse(out, P(*m), (int(k(10)), int(k(14))), 0, 0, 360, (70, 50, 160), -1, L); cv2.ellipse(out, P(*m), (int(k(10)), int(k(14))), 0, 0, 360, I, max(2, T - 2), L)
        elif mood == 'happy':
            pts = cv2.ellipse2Poly(P(m[0], m[1] - k(8)), (int(k(20)), int(k(16))), 0, 0, 180, 10)
            cv2.fillPoly(out, [pts], (70, 50, 160), L); cv2.polylines(out, [pts], True, I, max(2, T - 2), L)
            cv2.ellipse(out, P(m[0], m[1] + k(4)), (int(k(8)), int(k(3))), 0, 0, 180, (130, 120, 240), -1, L)    # tongue
        elif mood == 'think':
            cv2.ellipse(out, P(*m), (int(k(10)), int(k(5))), -12, 200, 340, I, max(2, T - 2), L)
        else:
            cv2.ellipse(out, P(m[0], m[1] - k(4)), (int(k(13)), int(k(9))), 0, 20, 160, I, max(2, T - 2), L)
        cv2.circle(out, P(hx - k(34), hy + k(14)), int(k(8)), (175, 175, 250), -1, L); cv2.circle(out, P(hx + k(34), hy + k(14)), int(k(8)), (175, 175, 250), -1, L)
        if mood == 'think' and walk is None:
            for j, r in enumerate((k(5), k(8), k(12))):
                cv2.circle(out, P(hx + k(52) + j * k(18), hy - k(58) - j * k(20)), int(r), (255, 255, 255), -1, L); cv2.circle(out, P(hx + k(52) + j * k(18), hy - k(58) - j * k(20)), int(r), I, max(1, T - 3), L)
        if mood == 'wow' and walk is None:
            for a in (-0.55, 0.0, 0.55):
                cv2.line(out, P(hx + math.sin(a) * k(74), hy - math.cos(a) * k(74)), P(hx + math.sin(a) * k(96), hy - math.cos(a) * k(96)), I, T, L)


def page_flip(old, new, u):
    """Page turn from right to left: a slanted fold sweeps across; the new page shows on the right of the fold, the old page
    stays on the left, the turned page's back is a light curled flap just left of the fold, and it throws a shadow on the new page."""
    H, W = new.shape[:2]
    xf = W * 1.15 - u * W * 1.45                     # fold position at mid-height (starts off the right edge)
    ys = np.arange(H, dtype=np.float32)[:, None]; xs = np.arange(W, dtype=np.float32)[None, :]
    line = xf + (ys / H - 0.5) * W * 0.32
    d = xs - line                                     # > 0: right of the fold (new page)
    o = old.astype(np.float32).copy()
    right = np.broadcast_to(d >= 0, (H, W))
    o[right] = new[right]
    sh = np.broadcast_to((d >= 0) & (d < 70), (H, W)); k = np.broadcast_to(np.clip(1 - d / 70, 0, 1) * 0.38, (H, W))
    o[sh] = o[sh] * (1 - k[sh][:, None])             # shadow of the lifted page on the new page
    fw = 30 + 0.2 * W * (1 - abs(2 * u - 1))          # the flap is widest mid-turn
    flap = np.broadcast_to((d < 0) & (d > -fw), (H, W))
    sv = np.broadcast_to(232 + 18 * np.clip(-d / fw, 0, 1), (H, W))
    o[flap] = sv[flap][:, None]
    edge = np.broadcast_to(np.abs(d + fw) < 2.0, (H, W)); o[edge] = (150, 150, 155)
    return np.clip(o, 0, 255).astype(np.uint8)


def morph(old, new, u):
    """One drawing turns into the next: the old close-up spins, shrinks and melts away while the new one swells in
    from the centre with a soft ink ring."""
    H, W = new.shape[:2]
    M = cv2.getRotationMatrix2D((W / 2, H / 2), -40 * u, 1 - 0.75 * u)
    ow = cv2.warpAffine(old, M, (W, H), borderMode=cv2.BORDER_CONSTANT)
    om = cv2.warpAffine(np.full((H, W), 255, np.uint8), M, (W, H), borderMode=cv2.BORDER_CONSTANT).astype(np.float32) / 255.0
    s = 0.6 + 0.4 * u
    N = cv2.getRotationMatrix2D((W / 2, H / 2), 25 * (1 - u), 1 / s if s > 0 else 1)
    nw = cv2.warpAffine(new, N, (W, H), borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    # round 13: the old card stays solid while it spins away (no see-through double picture), and only melts at the very end
    k = min(1.0, max(0.0, (u - 0.7) / 0.25)); a = (om * (1 - k * k * (3 - 2 * k)))[..., None]
    o = nw * (1 - a) + ow.astype(np.float32) * a
    r = int((0.1 + 0.9 * u) * max(W, H) * 0.6)
    if u < 0.9:
        ring = np.zeros((H, W), np.uint8); cv2.circle(ring, (W // 2, H // 2), r, 255, 10, cv2.LINE_AA)
        rk = (ring.astype(np.float32) / 255.0 * 0.5 * (1 - u))[..., None]
        o = o * (1 - rk) + np.array((60, 60, 70), np.float32) * rk
    return np.clip(o, 0, 255).astype(np.uint8)
