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

MOTIONS = ('bounce', 'wobble', 'pulse', 'buzz', 'swing')
TRANSITIONS = ('flip', 'path', 'dive')


def smooth(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)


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


def motion_matrix(kind, t, t0, w, h, idx):
    """2x3 affine for a picture of size w x h, alive since t0 (it eases in over 0.4 s)."""
    age = t - t0; e = smooth(age / 0.4); ph = idx * 1.3
    cx, cy, ang, s, dx, dy = w / 2, h / 2, 0.0, 1.0, 0.0, 0.0
    if kind == 'bounce':
        dy = -abs(math.sin(age * 3.4 + ph)) * 14 * e; cy = h            # hops, squashes at the bottom
        s = 1 + 0.03 * math.sin(age * 6.8 + ph) * e
    elif kind == 'wobble':
        ang = 7 * math.sin(age * 3.0 + ph) * e; cy = h
    elif kind == 'pulse':
        s = 1 + 0.07 * math.sin(age * 4.2 + ph) * e
    elif kind == 'buzz':
        on = (age % 2.2) < 0.45                                          # buzzes in short bursts, like a phone
        dx = (math.sin(age * 90) * 4 if on else 0) * e; ang = (math.sin(age * 70) * 3 if on else 0) * e
    else:                                                                 # swing from the top, like a hanging sign
        ang = 9 * math.sin(age * 2.4 + ph) * e; cy = 0
    M = cv2.getRotationMatrix2D((cx, cy), ang, s)
    M[0, 2] += dx; M[1, 2] += dy
    return M


class Buddy:
    """Pip: a round doodle character with a face, drawn fresh each frame (anti-aliased OpenCV shapes)."""
    INK = (40, 35, 35)

    def __init__(self, accent_bgr, H):
        self.acc = tuple(int(v) for v in accent_bgr); self.s = H / 1280.0

    def draw(self, out, x, y, mood, t, point=None, hop=0.0):
        """x, y: feet position on the output frame. point: (px, py) target on the output frame or None."""
        s = self.s * 0.95; k = lambda v: int(round(v * s)); I = self.INK; L = cv2.LINE_AA
        y = y - hop * k(26)
        sway = math.sin(t * 2.2) * k(3)
        hx, hy = int(x + sway), int(y - k(150))                         # head centre
        # legs and body
        cv2.line(out, (int(x - k(14)), int(y - k(60))), (int(x - k(20)), int(y)), I, max(2, k(6)), L)
        cv2.line(out, (int(x + k(14)), int(y - k(60))), (int(x + k(22)), int(y)), I, max(2, k(6)), L)
        cv2.ellipse(out, (int(x - k(24)), int(y)), (k(14), k(6)), 0, 0, 360, I, -1, L)
        cv2.ellipse(out, (int(x + k(26)), int(y)), (k(14), k(6)), 0, 0, 360, I, -1, L)
        body = np.array([(x - k(34) + sway * .5, y - k(55)), (x + k(34) + sway * .5, y - k(55)), (x + k(24) + sway, y - k(108)), (x - k(24) + sway, y - k(108))], np.int32)
        cv2.fillPoly(out, [body], self.acc, L); cv2.polylines(out, [body], True, I, max(2, k(4)), L)
        # arms: one points at the newest picture, the other waves or rests (thinking: hand on chin)
        sh_r, sh_l = (int(x + k(26) + sway), int(y - k(98))), (int(x - k(26) + sway), int(y - k(98)))
        if point is not None:
            dx, dy = point[0] - sh_r[0], point[1] - sh_r[1]; d = math.hypot(dx, dy) or 1
            ex = (int(sh_r[0] + dx / d * k(58)), int(sh_r[1] + dy / d * k(58)))
        else:
            ex = (int(sh_r[0] + k(40)), int(sh_r[1] + k(26)))
        cv2.line(out, sh_r, ex, I, max(2, k(6)), L); cv2.circle(out, ex, k(7), I, -1, L)
        if mood == 'think':
            lx = (int(hx - k(6)), int(hy + k(46)))
        elif mood in ('wow', 'happy'):
            lx = (int(sh_l[0] - k(36)), int(sh_l[1] - k(40) - abs(math.sin(t * 9)) * k(10)))   # waving
        else:
            lx = (int(sh_l[0] - k(34)), int(sh_l[1] + k(30)))
        cv2.line(out, sh_l, lx, I, max(2, k(6)), L); cv2.circle(out, lx, k(7), I, -1, L)
        # head
        R = k(50)
        cv2.circle(out, (hx, hy), R, (252, 252, 250), -1, L); cv2.circle(out, (hx, hy), R, I, max(2, k(4)), L)
        cv2.ellipse(out, (hx, hy - R + k(6)), (k(30), k(12)), 0, 180, 360, I, -1, L)            # a tuft of hair
        blink = (t % 3.3) < 0.12
        lookx = 0 if point is None else int(max(-1, min(1, (point[0] - hx) / k(200))) * k(5))
        looky = -k(5) if mood == 'think' else (0 if point is None else int(max(-1, min(1, (point[1] - hy) / k(200))) * k(4)))
        for ex_ in (-k(18), k(18)):
            c = (hx + ex_, hy - k(6))
            if blink:
                cv2.line(out, (c[0] - k(8), c[1]), (c[0] + k(8), c[1]), I, max(2, k(3)), L); continue
            rr = k(13) if mood == 'wow' else k(10)
            cv2.circle(out, c, rr, (255, 255, 255), -1, L); cv2.circle(out, c, rr, I, max(1, k(2)), L)
            cv2.circle(out, (c[0] + lookx, c[1] + looky), k(5), I, -1, L)
        # brows
        bh = k(24) if mood == 'wow' else k(18)
        tilt = k(4) if mood == 'think' else 0
        cv2.line(out, (hx - k(28), hy - bh - tilt), (hx - k(10), hy - bh), I, max(2, k(3)), L)
        cv2.line(out, (hx + k(10), hy - bh), (hx + k(28), hy - bh + tilt), I, max(2, k(3)), L)
        # mouth
        m = (hx, hy + k(22))
        if mood == 'wow':
            cv2.ellipse(out, m, (k(9), k(13)), 0, 0, 360, (60, 40, 150), -1, L); cv2.ellipse(out, m, (k(9), k(13)), 0, 0, 360, I, max(1, k(2)), L)
        elif mood == 'happy':
            cv2.ellipse(out, (m[0], m[1] - k(6)), (k(18), k(14)), 0, 10, 170, I, max(2, k(4)), L)
        elif mood == 'think':
            cv2.line(out, (m[0] - k(10), m[1] + k(2)), (m[0] + k(12), m[1] - k(3)), I, max(2, k(3)), L)
        else:
            cv2.ellipse(out, (m[0], m[1] - k(4)), (k(12), k(8)), 0, 20, 160, I, max(2, k(3)), L)
        cv2.circle(out, (hx - k(32), hy + k(14)), k(7), (170, 170, 245), -1, L); cv2.circle(out, (hx + k(32), hy + k(14)), k(7), (170, 170, 245), -1, L)
        if mood == 'think':      # thought dots
            for j, r in enumerate((k(5), k(8), k(12))):
                cv2.circle(out, (hx + k(48) + j * k(18), hy - k(52) - j * k(20)), r, I, max(1, k(2)), L)
        if mood == 'wow':        # surprise marks
            for a in (-0.5, 0.0, 0.5):
                cv2.line(out, (int(hx + math.sin(a) * k(66)), int(hy - math.cos(a) * k(66))), (int(hx + math.sin(a) * k(86)), int(hy - math.cos(a) * k(86))), I, max(2, k(4)), L)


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
