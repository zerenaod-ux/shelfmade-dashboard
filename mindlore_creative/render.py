"""MindLore CREATIVE test (owner 2026-12-14). Test only: the daily MindLore runs never call this file.

Owner's note: MindLore is boring, mostly emoji and flat cards with subtitles, nothing happens on screen. This renderer
acts the idea out as a little neon story instead:
  * Mo, a doodle character with a face (nervous, roaring, calm, proud), acts the story on a stage, in a lab, in a crowd.
  * Every drawing is drawn on by a glowing light pen, then stays alive (bob, pulse, spin) with a neon paint splat behind.
  * Camera: punch-ins on key words, a shake on big moments; transitions rotate: dive, page flip, whip pan.
  * Something new lands every 2 to 3 seconds (anchored to the narration's word times). Frame 1 is already moving.
  * No subtitles. Only the MINDLORE mark and a short title at the top. The ending melts back into frame 1 (loop).
Free: cairo vector drawing + OpenCV glow on CPU. Voice: same edge-tts Jenny voice as MindLore (voice_edge.py, made on a
free GitHub runner). Usage: python mindlore_creative/render.py <voice_dir> <out.mp4>
"""
import json, math, os, re, subprocess, sys, wave
from pathlib import Path
import numpy as np, cv2, cairocffi as cairo

W, H, FPS = 1080, 1920, 30
BASE = Path(__file__).resolve().parent
FONT = str(BASE.parent / 'tools' / 'fonts' / 'FredokaOne-Regular.ttf')
# MindLore neon palette (dark indigo night, neon accents), colours as 0..1 RGB
BG0, BG1 = (0.075, 0.06, 0.16), (0.03, 0.025, 0.08)
GREEN, MAG, CYAN, YEL, PURP, ORNG, RED = (0.33, 1, 0.55), (1, 0.27, 0.8), (0.28, 0.87, 1), (1, 0.86, 0.25), (0.6, 0.45, 1), (1, 0.55, 0.2), (1, 0.25, 0.3)
WHITE, SKIN, INK = (0.97, 0.96, 1), (0.98, 0.93, 0.88), (0.08, 0.06, 0.16)


# ---------------- timing ----------------
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def smooth(x): x = clamp(x); return x * x * (3 - 2 * x)
def back(x):
    x = clamp(x); c = 1.9; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def ease_out(x): x = clamp(x); return 1 - (1 - x) ** 3
def prog(t, t0, dur): return clamp((t - t0) / dur) if dur > 0 else float(t >= t0)


# Where each scene event falls inside its slot when the narration does not contain the word (daily stories,
# owner 2026-12-14): fraction of the slot's spoken span.
FRAC = {('l01', 'whisper'): .75, ('l01', 'shrinks'): .35, ('l02', 'crowd'): .3, ('l02', 'roar'): .7, ('l02', 'suddenly'): .15,
        ('l03', 'zajonc'): .45, ('l03', 'why'): .85, ('l03', 'in'): .05, ('l04', 'watching'): .25, ('l04', 'faster'): .55,
        ('l04', 'know'): .9, ('l05', 'brain'): .15, ('l05', 'gear'): .6, ('l05', 'higher'): .45, ('l06', 'scanned'): .4,
        ('l06', 'stress'): .8, ('l06', 'then'): .05, ('l07', 'shock'): .3, ('l07', 'alone'): .45, ('l07', 'holding'): .65,
        ('l07', 'hand'): .8, ('l08', 'alarm'): .3, ('l08', 'quieter'): .7, ('l08', 'hand'): .5, ('l08', 'holding'): .2,
        ('l09', 'smaller'): .4, ('l09', 'shared'): .7, ('l09', 'fear'): .1, ('l10', 'courage'): .4, ('l10', 'yours'): .85,
        ('l11', 'speak'): .3, ('l11', 'bring'): .6, ('l11', 'people'): .85}
# Scene -> the story slots it acts out (slot keys are the original test story's line ids)
SCENE_SLOTS = {'stage': ['l01', 'l02'], 'topic': ['lt'], 'lab65': ['l03'], 'watched': ['l04'], 'gearup': ['l05'], 'scanner': ['l06', 'l07'],
               'alarm': ['l08'], 'storm': ['l09'], 'finale': ['l10', 'l11']}
DEFAULT_ORDER = ['stage', 'lab65', 'watched', 'gearup', 'scanner', 'alarm', 'storm', 'finale']


class Timeline:
    """Absolute time of every narrated word (from voice timings), lines laid out with small gaps.
    Slots (2026-12-14, daily stories): each scene reads story slots ('l01'..'l11'); a slot can hold one or more real
    lines. With no 'slots' in the config, every line id is its own slot (the original test story)."""
    def __init__(self, voice_dir, lines, gaps, slots=None):
        tm = json.load(open(Path(voice_dir) / 'timings.json'))
        start, words, self.wavs, cur = {}, {}, [], 0.0
        self.text = {ln['id']: ln['text'] for ln in lines}
        for i, ln in enumerate(lines):
            lid = ln['id']; ws = tm[lid]
            start[lid] = cur
            words[lid] = [(w['w'].lower().strip(".,'!?\u2019\";:"), cur + w['s'], cur + w['e']) for w in ws]
            self.wavs.append((Path(voice_dir) / f'{lid}.wav', cur, ws[-1]['e'] + 0.12))
            cur += ws[-1]['e'] + gaps[i]
        self.end_voice = cur
        self.lwords = words
        self.slots = slots or {ln['id']: [ln['id']] for ln in lines}
        self._words = {k: [w for lid in v for w in words[lid]] for k, v in self.slots.items()}
        self.start = {k: start[v[0]] for k, v in self.slots.items()}
        self.lstarts = {k: [start[lid] for lid in v] for k, v in self.slots.items()}
        self._end = {k: words[v[-1]][-1][2] for k, v in self.slots.items()}
        self.words = self._words
        self.vis = {k: max(0.0, v - 0.9) for k, v in self.start.items()}   # drawings start as the transition begins

    def w(self, lid, word, n=0):
        """Start time of the n-th occurrence of a word (prefix match) in a slot; if the narration does not say it,
        the event falls at its usual place in the slot (FRAC)."""
        hits = [s for (x, s, e) in self._words[lid] if x.startswith(word.lower())]
        if hits: return hits[min(n, len(hits) - 1)]
        f = FRAC.get((lid, word.lower()), 0.5)
        return self.start[lid] + f * (self._end[lid] - self.start[lid])

    def end(self, lid): return self._end[lid]

    def line_starts(self, lid): return self.lstarts[lid]

    def year(self, *keys):
        """A year said in these slots (for the year stamp), or None (no stamp)."""
        if V4['on']: return None   # look v4: the fact chip shows the year together with who found it
        for k in keys:
            for lid in self.slots.get(k, []):
                m = re.search(r'\b(1[5-9]\d\d|20[0-4]\d)\b', self.text.get(lid, ''))
                if m: return m.group(1)
        return None


# ---------------- drawing helpers ----------------
def rgba(ctx, c, a=1.0): ctx.set_source_rgba(c[0], c[1], c[2], a)


def poly_len(pts):
    return sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1))


def partial(pts, p):
    """First p (0..1) of a polyline by length, and the pen tip."""
    if p >= 1: return pts, pts[-1]
    L = poly_len(pts) * p; out = [pts[0]]
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]; d = math.hypot(b[0] - a[0], b[1] - a[1])
        if d >= L:
            k = L / d if d else 0; tip = (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k); out.append(tip); return out, tip
        out.append(b); L -= d
    return out, pts[-1]


def stroke(ctx, pts, col, w, a=1.0, p=1.0, close=False):
    if p <= 0 or len(pts) < 2: return None
    pp, tip = partial(pts, p)
    ctx.move_to(*pp[0])
    for q in pp[1:]: ctx.line_to(*q)
    if close and p >= 1: ctx.close_path()
    rgba(ctx, col, a); ctx.set_line_width(w); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke()
    return tip


def fill_poly(ctx, pts, col, a=1.0):
    ctx.move_to(*pts[0])
    for q in pts[1:]: ctx.line_to(*q)
    ctx.close_path(); rgba(ctx, col, a); ctx.fill()


def circle_pts(cx, cy, r, n=48, a0=-math.pi / 2, ry=None):
    ry = r if ry is None else ry
    return [(cx + r * math.cos(a0 + 2 * math.pi * k / n), cy + ry * math.sin(a0 + 2 * math.pi * k / n)) for k in range(n + 1)]


def disc(ctx, x, y, r, col, a=1.0):
    ctx.arc(x, y, r, 0, 2 * math.pi); rgba(ctx, col, a); ctx.fill()


def pen_tip(ctx, tip, col):
    """The glowing light pen that draws everything."""
    if tip is None: return
    x, y = tip
    disc(ctx, x, y, 22, col, 0.25); disc(ctx, x, y, 11, col, 0.8); disc(ctx, x, y, 5, WHITE, 1)


def splat(ctx, cx, cy, r, col, p, seed, a=0.33):
    """Neon paint splat that spreads behind a finished drawing, with droplets."""
    if p <= 0: return
    rng = np.random.default_rng(seed); ph = rng.random(4) * 6.28; s = ease_out(p) * r
    pts = []
    for k in range(40):
        ang = 2 * math.pi * k / 40
        rr = s * (1 + 0.14 * math.sin(3 * ang + ph[0]) + 0.08 * math.sin(5 * ang + ph[1]) + 0.05 * math.sin(11 * ang + ph[2]))
        pts.append((cx + rr * math.cos(ang), cy + rr * 0.85 * math.sin(ang)))
    fill_poly(ctx, pts, col, a)
    for k in range(7):
        ang = rng.random() * 6.28; d = s * (1.15 + rng.random() * 0.45)
        disc(ctx, cx + d * math.cos(ang), cy + d * 0.85 * math.sin(ang), max(3, r * (0.04 + rng.random() * 0.06)) * ease_out(p), col, a + 0.15)


def text(ctx, s, x, y, size, col, a=1.0, center=True):
    ctx.set_font_face(FONTFACE); ctx.set_font_size(size)
    xb, yb, ew, eh, xa, ya = ctx.text_extents(s); x0 = x - ew / 2 - xb if center else x
    ctx.move_to(x0, y); rgba(ctx, col, a); ctx.show_text(s)
    return ew


# ---------------- Mo, the character ----------------
POSES = {   # shoulder/elbow angles in degrees (0 = straight down, positive = outward), hips/knees, torso lean, head tilt
    'idle':    dict(la=12, le=10, ra=12, re=10, ll=6, lk=0, rl=6, rk=0, lean=0, tilt=0),
    'nervous': dict(la=-18, le=-95, ra=-18, re=-95, ll=-3, lk=8, rl=-3, rk=8, lean=4, tilt=-8),
    'roar':    dict(la=140, le=10, ra=140, re=10, ll=16, lk=0, rl=16, rk=0, lean=-6, tilt=6),
    'point':   dict(la=12, le=10, ra=95, re=0, ll=6, lk=0, rl=6, rk=0, lean=0, tilt=4),
    'run':     dict(la=50, le=-70, ra=-5, re=-100, ll=-35, lk=50, rl=40, rk=10, lean=12, tilt=4),
    'run2':    dict(la=-5, le=-100, ra=50, re=-70, ll=40, lk=10, rl=-35, rk=50, lean=12, tilt=4),
    'cheer':   dict(la=150, le=-20, ra=60, re=-30, ll=10, lk=0, rl=10, rk=0, lean=0, tilt=-6),
    'reach':   dict(la=12, le=10, ra=70, re=-10, ll=6, lk=0, rl=6, rk=0, lean=6, tilt=6),
    'proud':   dict(la=35, le=-120, ra=35, re=-120, ll=10, lk=0, rl=10, rk=0, lean=-4, tilt=0),
    'lie':     dict(la=-20, le=-95, ra=-20, re=-95, ll=-10, lk=14, rl=16, rk=-24, lean=0, tilt=-4),   # hands on the tummy, knees soft (both bend the same way when lying)
}


def pose_mix(a, b, k):
    A, B = POSES[a], POSES[b]; return {n: A[n] + (B[n] - A[n]) * k for n in A}


def pose_at(track, t):
    """track: [(time, pose)] -> blended pose dict (0.25 s eased blends)."""
    cur = track[0][1]; d = dict(POSES[cur])
    for i in range(1, len(track)):
        tt, ps = track[i]
        if t >= tt:
            k = smooth((t - tt) / 0.25); d = {n: d[n] + (POSES[ps][n] - d[n]) * k for n in d}
    return d


def limb(ctx, x, y, a1, a2, L1, L2, side, col, w):
    """Two-segment limb from (x, y); angles measured from straight down, mirrored by side (-1 left, +1 right)."""
    t1 = math.radians(a1) * side; t2 = t1 + math.radians(a2) * side
    ex, ey = x + L1 * math.sin(t1), y + L1 * math.cos(t1)
    hx, hy = ex + L2 * math.sin(t2), ey + L2 * math.cos(t2)
    pts = [(x, y), (ex, ey), (hx, hy)]
    stroke(ctx, pts, INK, w + 10); stroke(ctx, pts, col, w)
    return hx, hy


LIPS = {'on': False, 'env': None}   # v3 (owner 2026-12-14): the narrator is not Mo, so his mouth only moves when he roars


def voice_open(t):
    """0..1 mouth opening from the narration loudness at time t (smoothed, with small viseme flutter)."""
    env = LIPS['env']
    if env is None: return 0.0
    i = int(t * FPS)
    if i < 0 or i >= len(env): return 0.0
    v = env[i]
    return clamp(v * (0.8 + 0.2 * math.sin(t * 31))) if v > 0.08 else 0.0


def mo(ctx, x, feet, s, pose, face, col, t, talk=0.0, look=0.0, shake=0.0, hair=0, hair_col=None, skin=None, pants=None, phase=0.0):
    """Draw Mo: x = centre, feet = ground y, s = scale. face: mood in {nervous, roar, calm, happy, proud, worried}."""
    sh = math.sin(t * 55) * shake * 5 * s
    p = pose; bob = math.sin(t * 6.0 + phase) * 3 * s
    SKIN = skin or globals()['SKIN']; HAIR = hair_col or INK
    hip = (x + sh, feet - 150 * s + bob)
    lean = math.radians(p['lean'])
    neck = (hip[0] + 150 * s * math.sin(lean), hip[1] - 150 * s * math.cos(lean))
    OW = 6 * s                       # one outline weight for every part of Mo
    PANTS, SHOE, DARK = pants or (0.17, 0.2, 0.45), (0.96, 0.96, 1.0), (col[0] * 0.62, col[1] * 0.62, col[2] * 0.62)

    def tube(pts, c, wd):            # a limb with volume: outline, colour, then a soft highlight along it
        stroke(ctx, pts, INK, wd + 2 * OW); stroke(ctx, pts, c, wd)
        stroke(ctx, [(q[0] - wd * 0.18, q[1] - wd * 0.12) for q in pts], WHITE, wd * 0.22, 0.25)

    def joint(x0, y0, a1, a2, L1, L2, side):
        t1 = math.radians(a1) * side; t2 = t1 + math.radians(a2) * side
        ex, ey = x0 + L1 * math.sin(t1), y0 + L1 * math.cos(t1)
        return [(x0, y0), (ex, ey), (ex + L2 * math.sin(t2), ey + L2 * math.cos(t2))]

    # legs: navy trousers and white sneakers
    for side, a1, a2 in ((-1, p['ll'], p['lk']), (1, p['rl'], p['rk'])):
        lg = joint(hip[0] + side * 16 * s, hip[1], a1, a2, 78 * s, 74 * s, side)
        tube(lg, PANTS, 30 * s)
        fx, fy = lg[2]
        ctx.save(); ctx.translate(fx + side * 12 * s, fy + 4 * s); ctx.scale(1, 0.55)
        disc(ctx, 0, 0, 27 * s + OW, INK); disc(ctx, 0, 0, 27 * s, SHOE); ctx.restore()
        stroke(ctx, [(fx - 14 * s + side * 12 * s, fy + 10 * s), (fx + 26 * s + side * 12 * s, fy + 10 * s)], (0.55, 0.6, 0.9), 4 * s)
    # torso: a hoodie with volume (rounded shape, darker right side, hood collar, pocket, zip)
    bw = 52 * s
    body = [(hip[0] - bw * 0.95, hip[1] + 10 * s), (hip[0] - bw * 1.02, hip[1] - 40 * s), (neck[0] - bw * 1.05, neck[1] + 30 * s),
            (neck[0] - bw * 0.7, neck[1] - 2 * s), (neck[0] + bw * 0.7, neck[1] - 2 * s), (neck[0] + bw * 1.05, neck[1] + 30 * s),
            (hip[0] + bw * 1.02, hip[1] - 40 * s), (hip[0] + bw * 0.95, hip[1] + 10 * s)]
    ctx.move_to(*body[0])
    for q in body[1:]: ctx.line_to(*q)
    ctx.close_path(); rgba(ctx, INK); ctx.set_line_width(2 * OW); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke_preserve(); rgba(ctx, col); ctx.fill()
    shade = [((neck[0] + hip[0]) / 2 + 8 * s, neck[1] + 4 * s), (neck[0] + bw * 0.7, neck[1] - 2 * s), (neck[0] + bw * 1.05, neck[1] + 30 * s),
             (hip[0] + bw * 1.02, hip[1] - 40 * s), (hip[0] + bw * 0.95, hip[1] + 10 * s), (hip[0] + 10 * s, hip[1] + 10 * s)]
    fill_poly(ctx, shade, DARK, 0.55)
    fill_poly(ctx, [(hip[0] - bw * 0.95, hip[1] - 4 * s), (hip[0] + bw * 0.95, hip[1] - 4 * s), (hip[0] + bw * 0.95, hip[1] + 10 * s), (hip[0] - bw * 0.95, hip[1] + 10 * s)], DARK, 0.9)   # waistband
    ctx.save(); ctx.translate(neck[0], neck[1] + 6 * s); ctx.scale(1, 0.45)
    disc(ctx, 0, 0, bw * 0.72 + OW, INK); disc(ctx, 0, 0, bw * 0.72, DARK); ctx.restore()                       # hood collar
    zip_ = [(neck[0], neck[1] + 20 * s), ((neck[0] + hip[0]) / 2, (neck[1] + hip[1]) / 2), (hip[0], hip[1] - 6 * s)]
    stroke(ctx, zip_, WHITE, 3.5 * s, 0.75)
    for sx in (-1, 1):
        stroke(ctx, [(neck[0] + sx * 12 * s, neck[1] + 18 * s), (neck[0] + sx * 16 * s, neck[1] + 50 * s)], WHITE, 3 * s, 0.85)   # hood strings
    pk = [(hip[0] - bw * 0.62, hip[1] - 52 * s), (hip[0] + bw * 0.62, hip[1] - 52 * s), (hip[0] + bw * 0.72, hip[1] - 12 * s), (hip[0] - bw * 0.72, hip[1] - 12 * s)]
    stroke(ctx, pk + [pk[0]], DARK, 4 * s)                                                                        # front pocket
    # arms: sleeves in the hoodie colour, hands with a thumb
    hands = []
    for side, a1, a2, sh_ in ((-1, p['la'], p['le'], (neck[0] - bw * 0.82, neck[1] + 20 * s)), (1, p['ra'], p['re'], (neck[0] + bw * 0.82, neck[1] + 20 * s))):
        ar = joint(sh_[0], sh_[1], a1, a2, 64 * s, 58 * s, side)
        tube(ar, col, 26 * s)
        cx_, cy_ = ar[2]; ux, uy = ar[2][0] - ar[1][0], ar[2][1] - ar[1][1]; n = math.hypot(ux, uy) or 1; ux, uy = ux / n, uy / n
        disc(ctx, cx_, cy_, 13 * s, DARK)                                                                         # cuff
        hx, hy = cx_ + ux * 14 * s, cy_ + uy * 14 * s
        disc(ctx, hx, hy, 17 * s + OW, INK); disc(ctx, hx, hy, 17 * s, SKIN)
        tx, ty = hx - uy * side * 13 * s, hy + ux * side * 13 * s
        disc(ctx, tx, ty, 7 * s + OW * 0.6, INK); disc(ctx, tx, ty, 7 * s, SKIN)                                 # thumb
        hands.append((hx, hy))
    hl, hr = hands
    # neck
    stroke(ctx, [(neck[0], neck[1] + 4 * s), (neck[0], neck[1] - 14 * s)], INK, 26 * s); stroke(ctx, [(neck[0], neck[1] + 4 * s), (neck[0], neck[1] - 14 * s)], SKIN, 18 * s)
    # head
    tilt = math.radians(p['tilt']); hr_ = 62 * s
    hc = (neck[0] + (hr_ + 4 * s) * math.sin(lean + tilt * 0.3), neck[1] - (hr_ + 4 * s) * math.cos(lean))
    ctx.save(); ctx.translate(*hc); ctx.rotate(tilt)
    for sx in (-1, 1):
        disc(ctx, sx * hr_ * 0.98, hr_ * 0.08, hr_ * 0.2 + 6 * s, INK); disc(ctx, sx * hr_ * 0.98, hr_ * 0.08, hr_ * 0.2, SKIN)   # ears
    disc(ctx, 0, 0, hr_ + 6 * s, INK); disc(ctx, 0, 0, hr_, SKIN)
    # hair: style 0 = Mo's swoop with a cowlick; 1 = bun; 2 = long bob; 3 = curls; 4 = short crop
    if hair == 0:
        hp = [(-hr_ * 0.95, -hr_ * 0.15), (-hr_ * 0.9, -hr_ * 0.75), (-hr_ * 0.35, -hr_ * 1.12), (hr_ * 0.25, -hr_ * 1.18),
              (hr_ * 0.85, -hr_ * 0.85), (hr_ * 1.0, -hr_ * 0.2), (hr_ * 0.55, -hr_ * 0.62), (hr_ * 0.05, -hr_ * 0.55),
              (-hr_ * 0.4, -hr_ * 0.68), (-hr_ * 0.7, -hr_ * 0.4)]
        fill_poly(ctx, hp, HAIR)
        stroke(ctx, [(-hr_ * 0.35, -hr_ * 1.05), (-hr_ * 0.1, -hr_ * 1.45), (hr_ * 0.2, -hr_ * 1.15)], HAIR, 9 * s)   # cowlick
    elif hair == 1:
        disc(ctx, 0, -hr_ * 1.12, hr_ * 0.36 + OW, INK); disc(ctx, 0, -hr_ * 1.12, hr_ * 0.36, HAIR)              # bun
        hp = circle_pts(0, -hr_ * 0.05, hr_ * 1.02, 30, math.pi, hr_ * 1.02)[:16]
        fill_poly(ctx, hp + [(hr_ * 0.5, -hr_ * 0.55), (-hr_ * 0.5, -hr_ * 0.55)], HAIR)
    elif hair == 2:
        hp = circle_pts(0, -hr_ * 0.02, hr_ * 1.08, 30, math.pi, hr_ * 1.1)[:16]
        fill_poly(ctx, [(-hr_ * 1.08, hr_ * 0.55)] + hp + [(hr_ * 1.08, hr_ * 0.55), (hr_ * 0.82, hr_ * 0.55), (hr_ * 0.78, -hr_ * 0.35),
                        (-hr_ * 0.1, -hr_ * 0.62), (-hr_ * 0.78, -hr_ * 0.35), (-hr_ * 0.82, hr_ * 0.55)], HAIR)          # long bob with a fringe
    elif hair == 3:
        for k in range(9):
            a = math.pi + math.pi * k / 8
            disc(ctx, hr_ * 0.9 * math.cos(a), -hr_ * 0.15 + hr_ * 0.9 * math.sin(a), hr_ * 0.3 + OW * 0.5, INK)
        for k in range(9):
            a = math.pi + math.pi * k / 8
            disc(ctx, hr_ * 0.9 * math.cos(a), -hr_ * 0.15 + hr_ * 0.9 * math.sin(a), hr_ * 0.3, HAIR)            # curls
    else:
        hp = circle_pts(0, -hr_ * 0.02, hr_ * 1.0, 30, math.pi, hr_ * 0.98)[:16]
        fill_poly(ctx, hp + [(hr_ * 0.7, -hr_ * 0.45), (-hr_ * 0.7, -hr_ * 0.45)], HAIR)                           # short crop
    for k in range(4):   # hair shine strands
        x0 = -hr_ * 0.55 + k * hr_ * 0.32
        stroke(ctx, [(x0, -hr_ * 0.95 + abs(k - 1.5) * hr_ * 0.08), (x0 + hr_ * 0.18, -hr_ * 0.72 + abs(k - 1.5) * hr_ * 0.06)],
               tuple(min(1, c + 0.3) for c in HAIR), 4 * s, 0.9)
    # eyes
    blink = 0.12 if ((t + phase * 0.7) % 3.1) < 0.12 else 1.0
    mood = face
    ey = -hr_ * 0.12; ex = hr_ * 0.36; er = hr_ * (0.24 if mood in ('roar', 'shock') else 0.19)
    for sx in (-1, 1):
        ctx.save(); ctx.translate(sx * ex, ey); ctx.scale(1, blink)
        disc(ctx, 0, 0, er + 2 * s, INK); disc(ctx, 0, 0, er, WHITE)
        disc(ctx, look * er * 0.45, er * 0.1, er * 0.55, INK); disc(ctx, look * er * 0.45 - er * 0.18, -er * 0.12, er * 0.18, WHITE)
        ctx.restore()
    # brows
    bt = {'nervous': 22, 'worried': 22, 'roar': -24, 'proud': -10, 'calm': 0, 'happy': 6, 'shock': 14}.get(mood, 0)
    for sx in (-1, 1):
        cx, cy = sx * ex, ey - er - 14 * s
        inner = (cx - sx * 20 * s, cy - bt * 0.55 * s); outer = (cx + sx * 20 * s, cy + bt * 0.55 * s)
        stroke(ctx, [inner, outer], INK, 7 * s)
    # mouth (lip sync: opens with the voice loudness unless the face is a fixed roar)
    my = hr_ * 0.45
    if LIPS['on'] and mood != 'roar': talk = max(talk, voice_open(t))
    if mood in ('roar', 'shock') or talk > 0.08:
        o = max(talk, 0.55) if mood in ('roar', 'shock') else 0.12 + 0.75 * talk
        ctx.save(); ctx.translate(0, my); ctx.scale(1, 0.4 + o)
        disc(ctx, 0, 0, hr_ * (0.22 + 0.12 * o), INK); disc(ctx, 0, hr_ * 0.08, hr_ * 0.12, (0.95, 0.35, 0.45))
        ctx.restore()
    elif mood in ('nervous', 'worried'):
        pts = [(-hr_ * 0.3 + k * hr_ * 0.06, my + math.sin(k * 1.6 + t * 14) * 4 * s) for k in range(11)]
        stroke(ctx, pts, INK, 6 * s)
    else:
        big = {'happy': 0.32, 'proud': 0.36, 'calm': 0.2}.get(mood, 0.24)
        pts = [(hr_ * (-big + 2 * big * k / 12), my - 6 * s + math.sin(math.pi * k / 12) * hr_ * big * 0.6) for k in range(13)]
        stroke(ctx, pts, INK, 7 * s)
    # cheeks
    for sx in (-1, 1): disc(ctx, sx * hr_ * 0.62, hr_ * 0.28, hr_ * 0.13, (1, 0.55, 0.65), 0.55)
    if mood in ('nervous', 'worried'):   # sweat drop
        dy = (t * 60) % 40
        fill_poly(ctx, [(hr_ * 0.95, -hr_ * 0.2 + dy * s), (hr_ * 1.05, hr_ * 0.02 + dy * s), (hr_ * 0.95, hr_ * 0.1 + dy * s), (hr_ * 0.85, hr_ * 0.02 + dy * s)], CYAN, 0.9)
    ctx.restore()
    if PROP['on'] and TOPIC['icon'] and hair == 0 and skin is None:   # v3.2: the topic object rides beside Mo's hand
        bx, by = neck[0] + 135 * s, neck[1] + 55 * s   # beside the shoulder, clear of the face whatever the arms do
        disc(ctx, bx, by, 52 * s, (0.12, 0.1, 0.26), 0.9); stroke(ctx, circle_pts(bx, by, 52 * s, 28), WHITE, 4 * s, 0.9)
        draw_icon(ctx, TOPIC['icon'], bx, by, 0.3 * s, 1.0, t)
    return dict(hl=hl, hr=hr, head=hc, neck=neck)


CROWD_LOOK = [   # hair style, hair colour, skin, trousers: every crowd member is drawn with Mo's own drawer
    (1, (0.35, 0.2, 0.12), (0.87, 0.68, 0.52), (0.25, 0.18, 0.4)),
    (3, (0.1, 0.08, 0.12), (0.55, 0.38, 0.27), (0.15, 0.3, 0.35)),
    (2, (0.95, 0.78, 0.35), (0.98, 0.88, 0.8), (0.3, 0.2, 0.2)),
    (4, (0.45, 0.28, 0.16), (0.72, 0.52, 0.38), (0.2, 0.22, 0.3)),
    (2, (0.2, 0.12, 0.1), (0.66, 0.46, 0.33), (0.35, 0.25, 0.45)),
    (4, (0.85, 0.45, 0.2), (0.95, 0.84, 0.76), (0.18, 0.25, 0.4)),
]


def buddy(ctx, x, feet, s, col, t, phase, mood='happy', arms='wave', pop=1.0):
    """A crowd member, drawn at Mo's quality (same body, hoodie, hands, face) with their own hair, skin and clothes.
    Pops in with an overshoot; waves or throws both arms up."""
    if pop <= 0: return
    i = int(phase) % len(CROWD_LOOK); hs, hc, sk, pa = CROWD_LOOK[i]
    k = back(pop); ctx.save(); ctx.translate(x, feet); ctx.scale(k, k)
    if arms == 'up':
        pose = dict(POSES['cheer']); pose['la'] = 145 + 8 * math.sin(t * 7 + phase); pose['ra'] = 145 + 8 * math.sin(t * 7 + phase + 1.5)
        pose['le'] = -15; pose['re'] = -15
    else:
        pose = dict(POSES['idle']); pose['ra'] = 140; pose['re'] = -25 + 28 * math.sin(t * 8 + phase * 1.3)
    mo(ctx, 0, 0, 0.62 * s, pose, mood, col, t, hair=hs, hair_col=hc, skin=sk, pants=pa, phase=phase * 1.7)
    ctx.restore()


# ---------------- opening variety (owner 2026-12-14) ----------------
# Naod: "the first open page in every video should be different, so it is not flagged". YouTube does not pay for
# mass-produced, template-looking videos, so the first seconds change per video: the setting, where Mo stands, his
# pose and face, the colours and the camera move are all picked from the title (same title = same picture, so a
# rebuild is identical) and the day (videos on different days use a different setting and colour set).
OPEN_SETS = ['stage', 'window', 'sunrise', 'city', 'doorway']
OPEN_PALETTES = [((0.075, 0.06, 0.16), (0.03, 0.025, 0.08)), ((0.02, 0.1, 0.14), (0.01, 0.035, 0.06)),
                 ((0.14, 0.04, 0.1), (0.05, 0.012, 0.04)), ((0.04, 0.07, 0.18), (0.01, 0.02, 0.07))]
OPEN_LOOKS = [('nervous', 'nervous'), ('idle', 'calm'), ('point', 'happy'), ('reach', 'shock'), ('cheer', 'happy')]
OPEN = {'set': 'stage', 'x': 520, 'pose': 'nervous', 'face': 'nervous', 'light': YEL, 'zoom': 0.0, 'pal': 0}


def choose_opening(title, day=None):
    import datetime, hashlib
    h = int(hashlib.sha1(title.strip().lower().encode()).hexdigest(), 16)
    d = (day or datetime.date.today()).toordinal()
    o = {'set': OPEN_SETS[(d + h) % len(OPEN_SETS)], 'x': (320, 520, 720)[(h >> 8) % 3],
         'pal': (d + (h >> 4)) % len(OPEN_PALETTES), 'light': (YEL, CYAN, MAG, ORNG)[(h >> 12) % 4], 'zoom': (0.0, 0.14)[(h >> 16) % 2]}
    o['pose'], o['face'] = OPEN_LOOKS[(h >> 20) % len(OPEN_LOOKS)]
    return o


def open_ground(ctx, t, col, lines=True):
    """Fills the bottom under the new opening sets: a dark floor with perspective lines that drift, plus a soft glow."""
    fill_poly(ctx, [(0, 1462), (1080, 1462), (1080, 1920), (0, 1920)], (0.025, 0.022, 0.06), 0.9)
    if lines:
        for k in range(-8, 9): stroke(ctx, [(540 + k * 70, 1462), (540 + k * 420, 1960)], col, 3, 0.22)
        for k in range(6):
            q = ((k + (t * 0.5) % 1) / 6) ** 2; y = 1462 + q * 470
            stroke(ctx, [(0, y), (1080, y)], col, 3, 0.08 + 0.3 * q)
    ctx.save(); ctx.translate(540, 1470); ctx.scale(1, 0.12); disc(ctx, 0, 0, 520, col, 0.12); ctx.restore()


def set_window(ctx, t, x, light):
    cx = 1080 - x if x != 520 else 300   # the window stands on the other side from Mo
    w, h = 300, 420; x0, y0 = cx - w / 2, 560
    fill_poly(ctx, [(x0, y0), (x0 + w, y0), (x0 + w, y0 + h), (x0, y0 + h)], (0.02, 0.03, 0.09), 0.95)
    disc(ctx, cx + 60, y0 + 110, 55, (0.95, 0.93, 0.8), 0.95)   # the moon
    for k in range(14):   # falling rain streaks inside the glass
        rx = x0 + 18 + (k * 37) % (w - 30); ry = y0 + ((t * 420 + k * 71) % h)
        stroke(ctx, [(rx, ry), (rx - 8, min(y0 + h, ry + 34))], CYAN, 3, 0.55)
    stroke(ctx, [(x0, y0), (x0 + w, y0), (x0 + w, y0 + h), (x0, y0 + h)], light, 9, 1, 1, True)
    stroke(ctx, [(cx, y0), (cx, y0 + h)], light, 6, 0.8); stroke(ctx, [(x0, y0 + h / 2), (x0 + w, y0 + h / 2)], light, 6, 0.8)
    stroke(ctx, [(40, 1460), (1040, 1460)], light, 8, 0.9)


def set_sunrise(ctx, t, x, light):
    sy = 1180 - 40 * smooth(prog(t, 0, 2.5))
    for k in range(12):   # slow turning rays
        a = k * math.pi / 6 + t * 0.15
        stroke(ctx, [(540 + 260 * math.cos(a), sy + 260 * math.sin(a)), (540 + 520 * math.cos(a), sy + 520 * math.sin(a))], light, 8, 0.35)
    disc(ctx, 540, sy, 230, light, 0.85)
    fill_poly(ctx, [(0, 1460), (1080, 1460), (1080, 1920), (0, 1920)], (0.03, 0.03, 0.08), 1)
    for i, (hx, hr) in enumerate(((180, 380), (820, 420))):   # two rolling hills in front of the sun
        ctx.save(); ctx.translate(hx, 1520); ctx.scale(1, 0.32); disc(ctx, 0, 0, hr, (0.06, 0.05, 0.14), 1); ctx.restore()
        stroke(ctx, circle_pts(hx, 1520, hr, 64, ry=hr * 0.32)[34:62], GREEN if i else CYAN, 6, 0.8)


def set_city(ctx, t, x, light):
    import random
    rnd = random.Random(7)
    xx = 0
    while xx < 1080:   # skyline of neon buildings with blinking windows
        bw = rnd.randint(110, 190); bh = rnd.randint(380, 760); col = (PURP, CYAN, MAG, GREEN)[rnd.randint(0, 3)]
        fill_poly(ctx, [(xx, 1460 - bh), (xx + bw, 1460 - bh), (xx + bw, 1460), (xx, 1460)], (0.035, 0.03, 0.09), 1)
        stroke(ctx, [(xx, 1460), (xx, 1460 - bh), (xx + bw, 1460 - bh), (xx + bw, 1460)], col, 5, 0.7)
        for wy in range(int(1460 - bh + 40), 1420, 70):
            for wx in range(xx + 22, xx + bw - 30, 48):
                on = math.sin(t * 2 + wx * 0.07 + wy * 0.03) > -0.3
                fill_poly(ctx, [(wx, wy), (wx + 22, wy), (wx + 22, wy + 30), (wx, wy + 30)], light, 0.65 if on else 0.12)
        xx += bw + rnd.randint(6, 22)
    stroke(ctx, [(0, 1460), (1080, 1460)], light, 9, 1)


def set_doorway(ctx, t, x, light):
    dx = 1080 - x if x != 520 else 760; op = smooth(prog(t, 0.1, 1.2))
    w, h = 280, 640; x0, y0 = dx - w / 2, 1460 - h
    g = cairo.LinearGradient(dx, y0, dx, 1460); g.add_color_stop_rgba(0, *light, 0.42 * op); g.add_color_stop_rgba(1, *light, 0.12 * op)
    ctx.rectangle(x0, y0, w * op, h); ctx.set_source(g); ctx.fill()   # light pours out as the door opens
    fill_poly(ctx, [(x0 + w * op, y0), (x0 + w * op + 30, y0 + 20), (x0 + w * op + 30, 1460), (x0 + w * op, 1460)], (0.1, 0.08, 0.2), 1)
    stroke(ctx, [(x0, 1460), (x0, y0), (x0 + w, y0), (x0 + w, 1460)], light, 9, 1)
    fill_poly(ctx, [(x0 - 120, 1460), (x0 + w + 120, 1460), (x0 + w + 260, 1700), (x0 - 260, 1700)], light, 0.12 * op)   # light on the floor
    stroke(ctx, [(40, 1460), (1040, 1460)], PURP, 8, 0.9)


def set_room(ctx, t, x, light):
    """2026-12-20: an indoor room (back wall, side walls, door, a picture, a ceiling lamp) for act scenes whose sentence
    happens in a room, a class or an office. Before this, a 'room' was drawn as a house icon (card #706)."""
    bx0, bx1, by0, by1 = 170, 910, 470, 1300
    fill_poly(ctx, [(bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1)], (0.045, 0.04, 0.1), 0.95)
    for a, b in (((0, 300), (bx0, by0)), ((1080, 300), (bx1, by0)), ((0, 1700), (bx0, by1)), ((1080, 1700), (bx1, by1))):
        stroke(ctx, [a, b], light, 6, 0.55)
    stroke(ctx, [(bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1)], light, 7, 0.9, 1, True)
    dx0, dy0 = bx1 - 190, by1 - 400   # the door, ajar, light coming through
    fill_poly(ctx, [(dx0, dy0), (dx0 + 140, dy0), (dx0 + 140, by1), (dx0, by1)], light, 0.16 + 0.05 * math.sin(t * 2))
    stroke(ctx, [(dx0, by1), (dx0, dy0), (dx0 + 140, dy0), (dx0 + 140, by1)], light, 7, 0.95)
    disc(ctx, dx0 + 118, dy0 + 210, 9, light, 0.9)
    px, py = bx0 + 90, by0 + 120   # a picture on the wall
    stroke(ctx, [(px, py), (px + 170, py), (px + 170, py + 120), (px, py + 120)], MAG, 5, 0.75, 1, True)
    stroke(ctx, [(px + 20, py + 100), (px + 70, py + 45), (px + 110, py + 85), (px + 150, py + 30)], CYAN, 4, 0.7)
    stroke(ctx, [(540, 300), (540, 380)], light, 4, 0.6)   # ceiling lamp
    stroke(ctx, _arc(540, 400, 40, math.pi, 2 * math.pi, 12), light, 6, 0.85)
    for k in range(9):   # floor boards in perspective
        stroke(ctx, [(bx0 + k * (bx1 - bx0) / 8, by1), (-200 + k * 185, 1920)], light, 3, 0.22)


def set_stage(ctx, t, x, light):
    stage_floor(ctx, t, 1.0, light); spotlight(ctx, 760, 0.8)


ACT_SETTINGS = [   # the place a sentence happens in, first match wins; drawn behind the act scene's objects
    (r"\b(spotlight|stage|audience|on show)\b", 'stage'),
    (r"\b(room|class(room)?|office|lecture|meeting|party|hallway|lab)\b", 'room'),
    (r"\b(night|sleep|slept|bed|bedroom|dark|a\.?m\b|midnight|dream)", 'window'),
    (r"\b(street|city|town|crowd(ed)?|subway|train|station|mall)\b", 'city'),
    (r"\b(morning|sunrise|wake|woke|dawn|sun)\b", 'sunrise'),
    (r"\b(door|doorway|entered|enter|walked in)\b", 'doorway'),
]


def act_setting(text):
    low = str(text).lower()
    for rx, name in ACT_SETTINGS:
        if re.search(rx, low): return name
    return None


# ---------------- scenes ----------------
class Ctx:
    """Per-frame drawing context: neon layer (glows) and plain layer, plus camera punch requests."""
    pass


def audience(ctx, t, a=1.0):
    """Front row of audience heads (dark silhouettes with a neon rim) filling the bottom of the stage scenes."""
    for k in range(9):
        x = 60 + k * 120 + (30 if k % 2 else 0); y = 1800 + (k % 3) * 25 + math.sin(t * 3 + k) * 6
        disc(ctx, x, y, 70, (0.05, 0.04, 0.11), a)
        ctx.new_path(); ctx.arc(x, y, 70, math.pi * 1.1, math.pi * 1.9); rgba(ctx, [PURP, CYAN, MAG][k % 3], 0.55 * a); ctx.set_line_width(5); ctx.stroke()
        fill_poly(ctx, [(x - 95, y + 60), (x + 95, y + 60), (x + 110, 1940), (x - 110, 1940)], (0.05, 0.04, 0.11), a)


def stage_floor(ctx, t, p=1.0, col=PURP):
    # stage edge, boards and a big round spotlight pool
    stroke(ctx, [(60, 1450), (1020, 1450)], col, 10, 1, p)
    for k in range(7):
        x = 120 + k * 140; stroke(ctx, [(x, 1450), (x - 60, 1560)], col, 5, 0.5, p)


def spotlight(ctx, x, a=1.0, flick=0.0):
    pts = [(x - 70, 330), (x + 70, 330), (x + 330, 1470), (x - 330, 1470)]
    g = cairo.LinearGradient(0, 330, 0, 1470)
    g.add_color_stop_rgba(0, 1, 0.95, 0.7, 0.5 * a * (1 - flick)); g.add_color_stop_rgba(1, 1, 0.95, 0.7, 0.08 * a * (1 - flick))
    ctx.move_to(*pts[0])
    for q in pts[1:]: ctx.line_to(*q)
    ctx.close_path(); ctx.set_source(g); ctx.fill()
    ctx.save(); ctx.translate(x, 1470); ctx.scale(1, 0.18); disc(ctx, 0, 0, 340, YEL, 0.22 * a); ctx.restore()
    # the lamp
    fill_poly(ctx, [(x - 70, 330), (x - 50, 270), (x + 50, 270), (x + 70, 330)], (0.3, 0.3, 0.42))


def mic(ctx, x, t, p=1.0):
    tip = stroke(ctx, [(x, 1450), (x, 1150)], (0.75, 0.75, 0.85), 10, 1, p)
    if p >= 1:
        disc(ctx, x, 1130, 34, INK); disc(ctx, x, 1130, 28, (0.55, 0.55, 0.65))
        for k in range(-2, 3): stroke(ctx, [(x - 22, 1130 + k * 9), (x + 22, 1130 + k * 9)], INK, 3, 0.7)
    return tip


def waves(ctx, x, y, t, n, col, k=1.0, dir=1):
    for i in range(n):
        q = (t * 260 + i * 90) % 360
        r = 60 + q * k; a = clamp(1 - q / 360)
        for a0 in (0.0, math.pi):
            ctx.new_path(); ctx.arc(x, y, r, a0 - 0.6, a0 + 0.6)
            rgba(ctx, col, a); ctx.set_line_width(9); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke()


def bubble(ctx, x, y, r, col, p, tail=(-1, 1)):
    if p <= 0: return
    k = back(p); ctx.save(); ctx.translate(x, y); ctx.scale(k, k)
    fill_poly(ctx, [(tail[0] * r * 0.3, r * 0.7), (tail[0] * r * 1.0, r * 1.35), (tail[0] * r * 0.65, r * 0.55)], WHITE)
    disc(ctx, 0, 0, r + 5, INK); disc(ctx, 0, 0, r, WHITE)
    ctx.restore()


def eye_drawing(ctx, x, y, r, t, p, phase):
    """A big watching eye (draws on, then blinks and looks around)."""
    if p <= 0: return None
    lid = circle_pts(x, y, r, 40, math.pi, r * 0.55)
    tip = stroke(ctx, lid, CYAN, 9, 1, p)
    if p >= 1:
        ctx.save(); ctx.translate(x, y); bl = 0.15 if ((t + phase) % 2.6) < 0.12 else 1; ctx.scale(1, 0.55 * bl)
        disc(ctx, 0, 0, r, WHITE); lx = math.sin(t * 1.7 + phase) * r * 0.35
        disc(ctx, lx, 0, r * 0.45, CYAN); disc(ctx, lx, 0, r * 0.22, INK); disc(ctx, lx - r * 0.12, -r * 0.12, r * 0.08, WHITE)
        ctx.restore(); stroke(ctx, lid, CYAN, 9)
    return tip


def brain(ctx, cx, cy, s, p, col=MAG):
    pts = []
    for k in range(81):
        a = math.pi * 2 * k / 80
        rr = 1 + 0.09 * math.sin(a * 7) + 0.05 * math.sin(a * 13)
        pts.append((cx + 230 * s * rr * math.cos(a), cy + 170 * s * rr * math.sin(a)))
    tip = stroke(ctx, pts, col, 11, 1, p)
    if p >= 1:
        fill_poly(ctx, pts, col, 0.18)
        for k in range(4):
            yy = cy - 90 * s + k * 55 * s
            stroke(ctx, [(cx - 170 * s + j * 30 * s, yy + math.sin(j * 1.3 + k) * 18 * s) for j in range(12)], col, 6, 0.8)
        stroke(ctx, [(cx, cy - 170 * s), (cx + 8 * s, cy + 165 * s)], col, 7, 0.8)
    return tip, pts


def gear(ctx, cx, cy, r, ang, col, p=1.0, teeth=10):
    pts = []
    for k in range(teeth * 4 + 1):
        a = ang + 2 * math.pi * k / (teeth * 4)
        rr = r * (1.0 if (k % 4) in (1, 2) else 0.8)
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    tip = stroke(ctx, pts, col, 9, 1, p)
    if p >= 1:
        fill_poly(ctx, pts, col, 0.35); disc(ctx, cx, cy, r * 0.28, INK); disc(ctx, cx, cy, r * 0.16, col)
    return tip


def bolt(ctx, x, y, s, col, p=1.0, a=1.0):
    pts = [(x - 40 * s, y - 120 * s), (x + 30 * s, y - 120 * s), (x - 5 * s, y - 25 * s), (x + 45 * s, y - 25 * s),
           (x - 45 * s, y + 120 * s), (x - 5 * s, y + 10 * s), (x - 55 * s, y + 10 * s), (x - 40 * s, y - 120 * s)]
    tip = stroke(ctx, pts, col, 9, a, p)
    if p >= 1: fill_poly(ctx, pts, col, 0.6 * a)
    return tip


def cloud(ctx, cx, cy, s, col, a=1.0, p=1.0):
    pts = []
    for k in range(61):
        ang = 2 * math.pi * k / 60
        rr = 1 + 0.18 * abs(math.sin(ang * 3.5))
        pts.append((cx + 170 * s * rr * math.cos(ang), cy + 80 * s * rr * math.sin(ang)))
    tip = stroke(ctx, pts, col, 8, a, p)
    if p >= 1: fill_poly(ctx, pts, (0.18, 0.16, 0.3), 0.92 * a); stroke(ctx, pts, col, 8, a)
    return tip


def hand(ctx, x, y, s, ang, col):
    ctx.save(); ctx.translate(x, y); ctx.rotate(ang)
    stroke(ctx, [(-260 * s, 0), (-40 * s, 0)], INK, 46 * s); stroke(ctx, [(-260 * s, 0), (-40 * s, 0)], col, 34 * s)
    ctx.save(); ctx.scale(1, 0.8); disc(ctx, 0, 0, 52 * s, INK); disc(ctx, 0, 0, 44 * s, SKIN); ctx.restore()
    for k in range(4): stroke(ctx, [(20 * s, (-30 + k * 20) * s), (58 * s, (-30 + k * 20) * s)], INK, 17 * s); stroke(ctx, [(20 * s, (-30 + k * 20) * s), (56 * s, (-30 + k * 20) * s)], SKIN, 10 * s)
    ctx.restore()


def meter(ctx, cx, cy, r, val, col, p=1.0, label_col=RED):
    """Half-dial gauge, needle at val (0..1)."""
    arc = [(cx + r * math.cos(math.pi + math.pi * k / 30), cy + r * math.sin(math.pi + math.pi * k / 30)) for k in range(31)]
    tip = stroke(ctx, arc, col, 10, 1, p)
    if p >= 1:
        for k in range(7):
            a = math.pi + math.pi * k / 6
            stroke(ctx, [(cx + r * 0.82 * math.cos(a), cy + r * 0.82 * math.sin(a)), (cx + r * 0.95 * math.cos(a), cy + r * 0.95 * math.sin(a))], col, 6)
        a = math.pi + math.pi * clamp(val)
        stroke(ctx, [(cx, cy), (cx + r * 0.78 * math.cos(a), cy + r * 0.78 * math.sin(a))], label_col, 10)
        disc(ctx, cx, cy, 16, label_col)
    return tip


# ---------------- the story ----------------
# ---------------- topic icons (2026-12-14, daily stories: a drawable object for each story's topic) ----------------
TOPIC = {'icon': None}
ACTS = []   # 2026-12-20: act scenes from the plan (cfg['acts'])
PROP = {'on': False}   # v3.2: Mo carries a small copy of the topic object through the middle scenes   # set from the plan ('icon'); None = the original test story (no topic object)


def _arc(cx, cy, r, a0, a1, n=24, ry=None):
    ry = r if ry is None else ry
    return [(cx + r * math.cos(a0 + (a1 - a0) * k / n), cy + ry * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]


def _wave(x0, y0, x1, y1, amp, k=2.0, n=20):
    return [(x0 + (x1 - x0) * i / n + amp * math.sin(i / n * math.pi * 2 * k), y0 + (y1 - y0) * i / n) for i in range(n + 1)]


def icon_strokes(name):
    """Unit drawing (about -1..1) for each topic icon: list of (polyline, colour, width)."""
    C = {'cloud_face': CYAN, 'flower_jar': MAG, 'music': YEL, 'drop': CYAN, 'heart': MAG, 'phone': CYAN, 'clock': YEL,
         'moon': PURP, 'cup': ORNG, 'apple': RED, 'book': YEL, 'bulb': YEL, 'ear': ORNG, 'eye': CYAN, 'thermo': RED,
         'flame': ORNG, 'coin': YEL, 'people': GREEN, 'blush_face': MAG, 'lungs': CYAN, 'speech': MAG, 'photo': ORNG, 'mail': CYAN, 'leaf': GREEN, 'check': GREEN, 'hourglass': YEL, 'chart': CYAN, 'globe': CYAN, 'house': ORNG, 'medic': RED, 'brain_ic': MAG, 'scale': CYAN, 'star': YEL, 'lamp': YEL, 'shirt': MAG}.get(name, YEL)
    S = []
    if name == 'cloud_face':
        S += [(_arc(-.45, .1, .42, math.pi * .55, math.pi * 1.55) + _arc(-.05, -.25, .5, math.pi * 1.1, math.pi * 1.95) +
               _arc(.45, .05, .42, math.pi * 1.4, math.pi * 2.45) + [(.45, .47), (-.45, .52)], C, 9),
              (_arc(-.25, .02, .07, 0, 2 * math.pi, 12), WHITE, 8), (_arc(.25, .02, .07, 0, 2 * math.pi, 12), WHITE, 8),
              (_arc(0, .12, .22, .15 * math.pi, .85 * math.pi, 12), WHITE, 7)]
    elif name == 'blush_face':
        S += [(_arc(0, 0, .78, 0, 2 * math.pi, 40), (0.98, 0.86, 0.8), 10), (_arc(-.27, -.12, .07, 0, 2 * math.pi, 10), WHITE, 9),
              (_arc(.27, -.12, .07, 0, 2 * math.pi, 10), WHITE, 9), (_arc(0, .22, .2, .2 * math.pi, .8 * math.pi, 10), WHITE, 7),
              (_arc(-.45, .15, .14, 0, 2 * math.pi, 14, .09), RED, 12), (_arc(.45, .15, .14, 0, 2 * math.pi, 14, .09), RED, 12),
              (_wave(-.95, -.6, -.75, -.95, .04), RED, 5), (_wave(.95, -.6, .75, -.95, .04), RED, 5)]
    elif name == 'flower_jar':
        S += [([(-.4, .15), (-.45, .9), (.45, .9), (.4, .15), (-.4, .15)], C, 9), ([(-.32, .15), (-.32, .02), (.32, .02), (.32, .15)], WHITE, 7),
              ([(0, .02), (0, -.45)], GREEN, 7), (_arc(0, -.62, .17, 0, 2 * math.pi, 16), MAG, 8)]
        for a in range(5): S.append((_arc(.0 + .27 * math.cos(a * 1.257), -.62 + .27 * math.sin(a * 1.257), .11, 0, 2 * math.pi, 12), YEL, 6))
        S += [(_wave(-.55, -.2, -.6, -.95, .07), WHITE, 5), (_wave(.55, -.2, .6, -.95, .07), WHITE, 5)]
    elif name == 'music':
        S += [(_arc(-.45, .55, .2, 0, 2 * math.pi, 16, .15), C, 10), (_arc(.35, .4, .2, 0, 2 * math.pi, 16, .15), C, 10),
              ([(-.27, .52), (-.27, -.55)], C, 9), ([(.53, .37), (.53, -.7)], C, 9), ([(-.27, -.55), (.53, -.7)], C, 14),
              ([(-.27, -.35), (.53, -.5)], C, 10), (_wave(-.85, -.2, -.7, -.8, .06), MAG, 5), (_wave(.85, .2, .75, -.3, .06), MAG, 5)]
    elif name == 'drop':
        S += [([(0, -.85)] + _arc(0, .25, .45, -math.pi * .1, math.pi * 1.1, 24) + [(0, -.85)], C, 10), (_arc(-.15, .3, .18, math.pi * .6, math.pi * 1.1, 8), WHITE, 7)]
    elif name == 'heart':
        S += [([(0, .75), (-.7, .0)] + _arc(-.37, -.25, .37, math.pi * .85, math.pi * 1.95, 16) + _arc(.37, -.25, .37, math.pi * 1.05, math.pi * 2.15, 16) + [(.7, .0), (0, .75)], C, 11)]
    elif name == 'phone':
        S += [([(-.42, -.85), (.42, -.85), (.42, .85), (-.42, .85), (-.42, -.85)], C, 10), ([(-.3, -.65), (.3, -.65), (.3, .55), (-.3, .55), (-.3, -.65)], WHITE, 5),
              (_arc(0, .7, .06, 0, 2 * math.pi, 10), WHITE, 6), ([(.6, -.5), (.75, -.6)], YEL, 6), ([(.62, -.25), (.8, -.25)], YEL, 6), ([(-.6, -.5), (-.75, -.6)], YEL, 6)]
    elif name == 'photo':   # an old photo: frame, mountains, sun, a bent corner
        S += [([(-.8, -.6), (.8, -.6), (.8, .6), (-.8, .6), (-.8, -.6)], C, 10), ([(-.65, -.45), (.65, -.45), (.65, .45), (-.65, .45), (-.65, -.45)], WHITE, 5),
              ([(-.6, .4), (-.25, -.05), (.0, .2), (.25, -.15), (.6, .4)], GREEN, 8), (_arc(.35, -.22, .1, 0, 2 * math.pi, 12), YEL, 7),
              ([(.55, .6), (.8, .35)], C, 7)]
    elif name == 'mail':    # an envelope with a heart seal (news, letters, messages)
        S += [([(-.8, -.5), (.8, -.5), (.8, .55), (-.8, .55), (-.8, -.5)], C, 10), ([(-.8, -.5), (0, .1), (.8, -.5)], C, 9),
              ([(0, .3), (-.15, .15)] + _arc(-.08, .07, .08, math.pi * .85, math.pi * 1.95, 8) + _arc(.08, .07, .08, math.pi * 1.05, math.pi * 2.15, 8) + [(.15, .15), (0, .3)], MAG, 6)]
    elif name == 'leaf':    # nature: a leaf with veins and a small sprout
        S += [([(0, .8), (-.55, .2), (-.5, -.4), (0, -.85), (.5, -.4), (.55, .2), (0, .8)], C, 10), ([(0, .85), (0, -.6)], WHITE, 6),
              ([(0, .3), (-.3, .05)], WHITE, 5), ([(0, .3), (.3, .05)], WHITE, 5), ([(0, -.05), (-.28, -.3)], WHITE, 5), ([(0, -.05), (.28, -.3)], WHITE, 5)]
    elif name == 'check':   # yes / agreeing / decisions: a big check mark in a ring
        S += [(_arc(0, 0, .78, 0, 2 * math.pi, 40), C, 10), ([(-.4, .02), (-.1, .32), (.45, -.35)], WHITE, 14)]
    elif name == 'clock':
        S += [(_arc(0, 0, .78, 0, 2 * math.pi, 40), C, 11), ([(0, 0), (0, -.55)], WHITE, 9), ([(0, 0), (.38, .15)], WHITE, 9)]
        for k in range(12): a = k * math.pi / 6; S.append(([(.62 * math.cos(a), .62 * math.sin(a)), (.7 * math.cos(a), .7 * math.sin(a))], C, 5))
    elif name == 'moon':
        S += [(_arc(0, 0, .7, math.pi * .35, math.pi * 1.65, 30) + _arc(.28, 0, .52, math.pi * 1.55, math.pi * .45, 24), C, 10),
              ([(.45, -.75), (.7, -.75), (.45, -.5), (.7, -.5)], WHITE, 6), ([(.72, -.35), (.88, -.35), (.72, -.2), (.88, -.2)], WHITE, 5)]
    elif name == 'cup':
        S += [([(-.5, -.15), (-.42, .7), (.32, .7), (.4, -.15), (-.5, -.15)], C, 10), (_arc(.48, .2, .2, -math.pi * .5, math.pi * .5, 12), C, 9),
              (_wave(-.2, -.3, -.25, -.9, .06), WHITE, 6), (_wave(.1, -.3, .05, -.95, .06), WHITE, 6)]
    elif name == 'apple':
        body = []
        for k in range(49):
            a = -math.pi / 2 + 2 * math.pi * k / 48; x = .62 * math.cos(a); y = .2 + .6 * math.sin(a)
            y += .16 * math.exp(-(x / .16) ** 2) * (1 if math.sin(a) < 0 else 0)   # the dip at the top
            y -= .05 * math.exp(-(x / .2) ** 2) * (1 if math.sin(a) > 0 else 0)    # a small dip at the bottom
            body.append((x, y))
        S += [(body, C, 10), ([(0, -.22), (.06, -.62)], GREEN, 8), (_arc(.28, -.55, .2, math.pi, math.pi * 2, 10, .1), GREEN, 7),
              (_arc(-.25, .05, .22, math.pi * 1.1, math.pi * 1.5, 8), WHITE, 6)]
    elif name == 'book':
        S += [([(0, -.5), (-.8, -.65), (-.8, .55), (0, .7), (.8, .55), (.8, -.65), (0, -.5), (0, .7)], C, 10)]
        for k in range(3): S += [([(-.65, -.35 + k * .25), (-.15, -.25 + k * .25)], WHITE, 5), ([(.15, -.25 + k * .25), (.65, -.35 + k * .25)], WHITE, 5)]
    elif name == 'bulb':
        S += [(_arc(0, -.2, .5, math.pi * .75, math.pi * 2.25, 30) + [(.2, .45), (-.2, .45), (-.27, .25)], C, 10), ([(-.2, .55), (.2, .55)], WHITE, 7), ([(-.15, .68), (.15, .68)], WHITE, 7),
              ([(-.12, .2), (-.05, -.2), (.05, .05), (.12, -.2)], WHITE, 5)]
        for k in range(5): a = math.pi * (1.1 + .2 * k); S.append(([(.68 * math.cos(a), -.2 + .68 * math.sin(a)), (.88 * math.cos(a), -.2 + .88 * math.sin(a))], YEL, 6))
    elif name == 'ear':
        S += [(_arc(0, -.1, .55, math.pi * 1.0, math.pi * 2.3, 26, .65) + [(.1, .7), (-.15, .75)], C, 10), (_arc(.05, -.1, .25, math.pi * 1.1, math.pi * 2.2, 14, .3), C, 7),
              (_arc(-.85, 0, .2, -.6, .6, 8), WHITE, 5), (_arc(-.85, 0, .38, -.6, .6, 8), WHITE, 5)]
    elif name == 'eye':
        xs = [(-.85 + 1.7 * k / 24) for k in range(25)]
        S += [([(x, -.45 * (1 - (x / .85) ** 2)) for x in xs] + [(x, .45 * (1 - (x / .85) ** 2)) for x in xs[::-1]], C, 10),
              (_arc(0, 0, .25, 0, 2 * math.pi, 18), C, 9), (_arc(0, 0, .1, 0, 2 * math.pi, 10), WHITE, 9)]
    elif name == 'thermo':
        S += [([(-.12, .3), (-.12, -.75)] + _arc(0, -.75, .12, math.pi, 2 * math.pi, 8) + [(.12, .3)] + _arc(0, .5, .25, -math.pi * .35, math.pi * 1.35, 20) + [(-.12, .3)], C, 9),
              ([(0, .45), (0, -.2)], RED, 12)] + [([(.2, -.6 + k * .2), (.35, -.6 + k * .2)], WHITE, 5) for k in range(4)]
    elif name == 'flame':
        S += [([(0, .75), (-.45, .3), (-.3, -.25), (-.15, .0), (0, -.8), (.2, -.2), (.3, -.4), (.48, .25), (0, .75)], C, 10), ([(0, .55), (-.15, .3), (0, -.1), (.15, .3), (0, .55)], YEL, 7)]
    elif name == 'coin':
        S += [(_arc(0, 0, .75, 0, 2 * math.pi, 36), C, 11), ([(.25, -.35), (-.15, -.38), (-.25, -.15), (.2, .08), (.25, .3), (-.25, .35)], WHITE, 9), ([(0, -.55), (0, .55)], WHITE, 7)]
    elif name == 'people':
        for i, x in enumerate((-.55, 0, .55)):
            y = .1 if i != 1 else -.05
            S += [(_arc(x, y - .3, .17, 0, 2 * math.pi, 14), (GREEN, CYAN, MAG)[i], 8), (_arc(x, y + .35, .3, math.pi, 2 * math.pi, 14), (GREEN, CYAN, MAG)[i], 9)]
    elif name == 'lungs':   # windpipe, two rounded lobes, a breath of air curling out
        def lobe(sg):
            pts = [(sg * (.12 + .55 * math.cos(a) ** .8), .22 + .55 * math.sin(a)) for a in [math.pi * (-.5 + k / 30) for k in range(31)]]
            return pts + [pts[0]]
        S += [([(0, -.82), (0, -.3)], WHITE, 8), ([(-.24, -.08), (0, -.3), (.24, -.08)], WHITE, 7),
              (lobe(-1), C, 10), (lobe(1), C, 10),
              ([(.22, -.72), (.48, -.82), (.7, -.74)] + _arc(.7, -.58, .16, -math.pi / 2, math.pi * .8, 12), WHITE, 6)]
    elif name == 'hourglass':   # 2026-12-20 act scenes: time, seconds, length
        S += [([(-.5, -.75), (.5, -.75), (.08, -.05), (.5, .75), (-.5, .75), (-.08, -.05), (-.5, -.75)], C, 10),
              ([(-.6, -.82), (.6, -.82)], WHITE, 8), ([(-.6, .82), (.6, .82)], WHITE, 8), ([(-.25, .62), (0, .35), (.25, .62), (-.25, .62)], YEL, 7), ([(0, -.05), (0, .35)], YEL, 4)]
    elif name == 'chart':       # numbers, half, most, percent
        S += [([(-.8, .7), (.8, .7)], WHITE, 7), ([(-.8, .7), (-.8, -.8)], WHITE, 7)]
        for i, (x, h, col) in enumerate(((-.5, .55, CYAN), (-.05, 1.0, MAG), (.4, 1.35, YEL))):
            S += [([(x, .7), (x, .7 - h), (x + .3, .7 - h), (x + .3, .7)], col, 9)]
    elif name == 'globe':       # countries, cultures, the world
        S += [(_arc(0, 0, .75, 0, 2 * math.pi, 40), C, 10), (_arc(0, 0, .75, 0, 2 * math.pi, 30, .28), WHITE, 5),
              (_arc(0, 0, .32, 0, 2 * math.pi, 30, .75), WHITE, 5), ([(-.75, 0), (.75, 0)], WHITE, 5)]
    elif name == 'house':       # home, room, family
        S += [([(-.7, -.05), (0, -.75), (.7, -.05)], C, 10), ([(-.55, -.15), (-.55, .7), (.55, .7), (.55, -.15)], C, 10),
              ([(-.15, .7), (-.15, .25), (.15, .25), (.15, .7)], YEL, 7), ([(.25, .05), (.45, .05), (.45, .25), (.25, .25), (.25, .05)], WHITE, 5)]
    elif name == 'medic':       # doctors, patients, hospital
        S += [(_arc(0, 0, .75, 0, 2 * math.pi, 36), C, 9), ([(-.12, -.5), (.12, -.5), (.12, -.12), (.5, -.12), (.5, .12), (.12, .12), (.12, .5), (-.12, .5),
              (-.12, .12), (-.5, .12), (-.5, -.12), (-.12, -.12), (-.12, -.5)], WHITE, 8)]
    elif name == 'brain_ic':    # brain: two lobes with folds, a stem
        S += [(_arc(-.28, -.05, .5, math.pi * .45, math.pi * 1.62, 22) + _arc(.0, -.48, .3, math.pi * 1.05, math.pi * 1.95, 10) +
               _arc(.28, -.05, .5, math.pi * 1.38, math.pi * 2.55, 22) + [(-.28, .42)], C, 10),
              ([(0, -.72), (0, .38)], C, 7), ([(-.55, -.2), (-.35, -.05), (-.5, .15)], WHITE, 6), ([(-.25, -.5), (-.15, -.25), (-.3, -.1)], WHITE, 6),
              ([(.55, -.2), (.35, -.05), (.5, .15)], WHITE, 6), ([(.25, -.5), (.15, -.25), (.3, -.1)], WHITE, 6), ([(-.05, .42), (-.05, .78)], C, 9)]
    elif name == 'scale':       # compare, judge, weigh, choose
        S += [([(0, -.7), (0, .65)], WHITE, 8), ([(-.4, .7), (.4, .7)], WHITE, 8), ([(-.7, -.45), (.7, -.35)], C, 9),
              (_arc(-.65, -.1, .25, 0, math.pi, 12), YEL, 8), (_arc(.65, 0, .25, 0, math.pi, 12), MAG, 8)]
    elif name == 'star':        # famous, best, success
        S += [([(math.cos(math.pi * (-.5 + .4 * k)) * (.8 if k % 2 == 0 else .35), math.sin(math.pi * (-.5 + .4 * k)) * (.8 if k % 2 == 0 else .35)) for k in range(11)], C, 10)]
    elif name == 'lamp':        # spotlight: a lamp up left, a beam, a pool of light with a small figure in it
        S += [(_arc(-.55, -.62, .2, 0, 2 * math.pi, 16), WHITE, 8), ([(-.42, -.5), (-.05, .55)], YEL, 6), ([(-.66, -.45), (-.62, .62)], YEL, 6),
              (_arc(-.3, .6, .42, 0, 2 * math.pi, 26, .13), YEL, 7), (_arc(-.32, .18, .1, 0, 2 * math.pi, 12), C, 7), ([(-.32, .28), (-.32, .5)], C, 7),
              ([(-.45, .36), (-.19, .36)], C, 6)] + [([(.1 + .12 * k, -.75 + .1 * k), (.3 + .12 * k, -.85 + .1 * k)], YEL, 5) for k in range(3)]
    elif name == 'shirt':       # clothes, wearing
        S += [([(-.3, -.7), (-.8, -.4), (-.6, -.05), (-.42, -.15), (-.42, .72), (.42, .72), (.42, -.15), (.6, -.05), (.8, -.4), (.3, -.7)], C, 10),
              (_arc(0, -.7, .3, 0, math.pi, 12), WHITE, 7), (_arc(0, .15, .18, 0, 2 * math.pi, 14), YEL, 6)]
    elif name == 'speech':  # speech bubble with a heart inside (compliments, praise, kind words)
        S += [(_arc(0, -.1, .72, math.pi * .62, math.pi * 2.45, 36) + [(-.45, .75), (-.3, .52)], C, 10),
              ([(0, .22), (-.3, -.05)] + _arc(-.15, -.18, .16, math.pi * .85, math.pi * 1.95, 12) + _arc(.15, -.18, .16, math.pi * 1.05, math.pi * 2.15, 12) + [(.3, -.05), (0, .22)], WHITE, 8)]
    else:
        return icon_strokes('bulb')
    return S


def draw_icon(ctx, name, cx, cy, s, p, t=0.0, alive=True):
    """Draw a topic icon with the light pen (p 0..1 over all its strokes), alive after it is drawn. Returns the pen tip."""
    if not name or p <= 0: return None
    S = icon_strokes(name); L = [poly_len(pts) for pts, c, w in S]; tot = sum(L) or 1
    bob = math.sin(t * 2.6) * 0.06 if (alive and p >= 1) else 0.0
    pulse = 1 + (0.05 * math.sin(t * 5.2) if (alive and p >= 1) else 0.0)
    ctx.save(); ctx.translate(cx, cy + bob * 140 * s); ctx.rotate(math.sin(t * 1.7) * 0.06 if (alive and p >= 1) else 0); ctx.scale(140 * s * pulse, 140 * s * pulse)
    done, tip = p * tot, None
    for (pts, col, w), l in zip(S, L):
        if done <= 0: break
        q = min(1.0, done / l) if l else 1.0
        tp = stroke(ctx, pts, col, w / (140 * s), 1, q)
        if tp is not None: tip = tp
        done -= l
    m = ctx.get_matrix(); ctx.restore()
    if tip is None: return None
    return (m.xx * tip[0] + m.xy * tip[1] + m.x0, m.yx * tip[0] + m.yy * tip[1] + m.y0)


ICON_WORDS = [   # topic words -> icon (first match wins: title, then hook, then theme). Each word must START a word
    (r'blush|cheek|embarrass|ashamed|shy', 'blush_face'), (r'anger|angry|rage|jealous|furious|mad\b', 'flame'),
    (r'breath|breathe|lung|inhale|exhale|oxygen|sigh', 'lungs'), (r'compliment|praise|flatter|apolog|thank|gossip|talk', 'speech'),
    (r'photo|picture|selfie|camera|album|nostalg|old memor', 'photo'), (r'nature|forest|tree|park\b|plant|garden|outdoor|green space|hik', 'leaf'), (r'saying yes|yes\b|agree|people.pleas|obey|pressure|say no|saying no', 'check'), (r'smell|scent|nose|perfume|odou?r|aroma', 'flower_jar'), (r'cloud|sky\b|rain|weather|storm', 'cloud_face'),
    (r'song|music|melod|tune|hum\b|humm|sing(?:s|ing)?\b|chill|goosebump|playlist', 'music'), (r'sweat|water|cry\b|cries|crying|tears?\b|drink|shower|swim', 'drop'),
    (r'deadline|clock|late\b|wait|queue|minute|procrastin|time', 'clock'), (r'news|letter|e-?mail|mail\b|message|inbox|text back', 'mail'), (r'food|eat|hungry|sugar|bite|meal|snack|fridge|taste|chocolate|lunch|dinner|breakfast|carb|diet|appetite', 'apple'), (r'sleep|dream|nap\b|naps|night|tired|yawn|bed\b|insomnia|fatigue|drows|exhaust', 'moon'),
    (r'coffee|tea\b|caffeine|morning', 'cup'),
    (r'love|kind|heart|hug\b|hugs|grati|touch|altruis|car(e|ing)\b', 'heart'), (r'phone|scroll|notification|social media|screen|text|online', 'phone'),
    (r'expression|facial|faces?\b', 'eye'), (r'book|read|learn|language|story|write|handwrit|memor', 'book'), (r'sound|noise|voice|names?\b|hear|silence|ears?\b|laugh', 'ear'),
    (r'look|see\b|seeing|face|stare|watched|eyes?\b|smile|mirror|déjà|deja', 'eye'), (r'cold|hot\b|heat|temperature|warm|fever', 'thermo'),
    (r'fire|burn', 'flame'), (r'money|buy|price|cost|gift|sample|spend|rich(?:er|est|es)?\b|happiness', 'coin'),   # 2026-12-21: bare 'rich' matched the NAME Richard and drew a coin labelled RICHARD (test mltest-creative-20261221-2018, 6.5 s)
    (r'friend|group|crowd|stranger|people|team|together|copy|belong|lonel|brave', 'people'),
    (r'idea|creativ|think|curio|decid|choice|brain|mind|focus', 'bulb')]


# 2026-12-20 ACT SCENES: words that call an object in ONE sentence (extra objects first, then the topic words)
ACT_WORDS = [(r'ice\b|icy|freez|frozen', 'thermo'), (r'second|hour|long(er)?\b|length|duration|years? later|lasted', 'hourglass'), (r'half|quarter|percent|majority|most\b|average|twice|double|third', 'chart'),
             (r'countr|culture|world|nation|global|societ', 'globe'), (r'home|room|house|famil|parent|kitchen', 'house'),
             (r'doctor|patient|hospital|medic|nurse|surgery|colonoscop|clinic|pain', 'medic'), (r'brain|memor|remember|mind|neuron|recall', 'brain_ic'),
             (r'compar|judg|weigh|choos|chose|choice|repeat|prefer|pick', 'scale'), (r'famous|celebrit|star\b|singer|success|winner', 'star'),
             (r'notic|spotted', 'eye'), (r'spotlight|center|centre|attention|onstage', 'lamp'), (r'everyone|everybody|others\b|else\b|strangers?|classmates?|peers?', 'people'), (r'shirt|clothes|dress|outfit|wear|jacket|uniform', 'shirt')] + ICON_WORDS


FRAC_WORDS = [(r'nobody|none\b|no one', 0.0), (r'everyone|everybody|all\b', 1.0), (r'half', 0.5), (r'quarter', 0.25), (r'third', 1 / 3),
              (r'majority|most\b', 0.75), (r'few\b|handful', 2 / 12), (r'twice|double', 1.0)]


def act_fraction(text):
    """A share of people one sentence states (words or N percent): (fraction, the word, label) or None. Only what is said."""
    low = str(text).lower()
    m = re.search(r'(\d+(?:\.\d+)?)\s*(?:%|percent)', low)
    if m and float(m.group(1)) <= 100: return (float(m.group(1)) / 100, m.group(1), m.group(1) + '%')
    for rx, f in FRAC_WORDS[2:6] + FRAC_WORDS[:2] + FRAC_WORDS[6:]:
        m = re.search(r'\b((?:about|only|almost|nearly|just|over|under)\s+)?(?:a\s+|one\s+)?(' + rx + ')', low)
        if m:
            if f in (0.0, 1.0) and not re.search(r'room|people|students|peers|everyone|everybody|nobody|participants|class', low): continue
            lab = ((m.group(1) or '') + ('A ' if 'quarter' in m.group(2) or 'third' in m.group(2) else '') + m.group(2)).upper().strip()
            q = (m.group(1) or '').strip()
            if q in ('almost', 'nearly') and f == 0.0: f = 1 / 12    # almost nobody: one person
            if q in ('almost', 'nearly') and f == 1.0: f = 11 / 12   # almost everyone: all but one
            return (f, m.group(2), lab)
    return None


# 2026-12-21 (viewer-test builds mltest-creative-20261221-2018 and -2032-r230): three kinds of wrong picture were found.
# 1. A NAME drew an object: Richard a coin (rich), Tai Sing Lee a music note (sing). A capitalised word that does not start
#    a sentence is a name and now draws nothing. 2. "single brain cells" drew a music note: sing now needs a word end.
# 3. A word used in another sense: "letters" of a word drew an envelope, a "longer" LINE drew an hourglass. A viewer-test
#    script names the objects that are wrong for it in VT_ICON_SKIP; plan() and render set ICON_SKIP from the story's effect.
ICON_SKIP = set()
VT_ICON_SKIP = {'muller_lyer': {'hourglass'}, 'ponzo': {'hourglass'}, 'jumbled': {'mail', 'coin'}, 'kanizsa': {'flame'}}


def set_icon_skip(vtest_key):
    ICON_SKIP.clear(); ICON_SKIP.update(VT_ICON_SKIP.get(str(vtest_key or ''), ()))


def act_icons(text, limit=3, avoid=()):
    """The objects one sentence names, in the order they are said: [(icon, the word that calls it)]. Each icon once."""
    out, seen = [], set(ICON_SKIP)
    raw = str(text).split()
    toks = [w.lower().strip('.,;:!?"\'()\u2019') for w in raw]
    for i, w in enumerate(toks):
        if i and raw[i].lstrip('"\'(')[:1].isupper() and not raw[i - 1].rstrip('"\')\u2019').endswith(('.', '!', '?', ':')): continue   # a name
        two = w + ' ' + (toks[i + 1] if i + 1 < len(toks) else '')
        for rx, name in ACT_WORDS:
            if name in seen: continue
            if re.match(r'(?:' + rx + ')', w) or re.match(r'(?:' + rx + ')', two):
                out.append((name, w)); seen.add(name); break
        if len(out) >= 6: break
    fresh = out[:1] + [x for x in out[1:] if x[0] not in avoid]   # keep the sentence's first object; do not repeat the others from the scene before
    return fresh[:limit]


def _no_names(text):
    """The text without names: capitalised words that do not start a sentence. A Title Case line (most words
    capitalised, e.g. a video title) is left as it is. 2026-12-21: pick_icon drew a music note for Tai Sing Lee
    (test mltest-creative-20261221-2040-r231) after act_icons had already learned to skip names."""
    raw = str(text or '').split()
    caps = sum(1 for w in raw if w.lstrip('"\'(')[:1].isupper())
    if len(raw) < 4 or caps * 2 > len(raw): return str(text or '')
    return ' '.join(w for i, w in enumerate(raw) if not (i and w.lstrip('"\'(')[:1].isupper() and not raw[i - 1].rstrip('"\')\u2019').endswith(('.', '!', '?', ':'))))


def pick_icon(*texts):
    for t in texts:
        low = _no_names(t).lower()
        for rx, name in ICON_WORDS:
            if name not in ICON_SKIP and re.search(r'\b(?:' + rx + ')', low): return name
    return 'bulb'



# ---------------- D6 MOTION KITS (2026-12-20, idea D6 for MindLore) ----------------
# Owner 2026-12-19: "more advanced, more creative" visuals. A small kit of ANIMATED explanations reused across stories:
# brain (signals travel between lit points), memory (cards fly into a head, most fade, one stays lit), habit loop
# (cue, routine, reward on a circle with a dot running round it) and social mirror (two figures, the right one copies the
# left a beat later). Pictures only, no words: nothing new is claimed. A kit replaces the object row of ONE act scene
# whose sentence names the idea (kit_for). Switch: cfg['kits'] from systems/mindlore/rules.yml motion_kits (plan.py).
KITS = {'on': False, 'used': set()}
KIT_WORDS = [('habit', r'\bhabit|\broutine|every time|again and again|\bloop\b|\bcue\b|\breward'),
             ('mirror', r'\bcop(y|ies|ied)\b|\bmimic|\bmirror|\bimitat|\bcontagious|\bcatch(es)? (a |the )?(yawn|smile|mood)|people around'),
             ('memory', r'\bmemor|\bremember|\bforget|\bforgot|\brecall|\bstored?\b'),
             ('brain', r'\bbrain|\bneuron|\bsignal|\bwired|\bnerve')]


def kit_for(txt):
    for name, rx in KIT_WORDS:
        if name not in KITS['used'] and re.search(rx, str(txt).lower()): return name
    return None


def _kit_brain(ctx, t, t0, cx, cy):
    p = prog(t, t0 + 0.2, 0.8)
    brain(ctx, cx, cy, 1.05, p, MAG)
    if p < 1: return
    nodes = [(-150, -40), (-60, -110), (70, -95), (160, -20), (90, 70), (-40, 80), (-130, 50)]
    nodes = [(cx + x, cy + y) for x, y in nodes]
    for i, (x, y) in enumerate(nodes):
        lit = 0.5 + 0.5 * math.sin(t * 5 - i * 0.9)
        disc(ctx, x, y, 16 + 8 * lit, YEL, 0.35 + 0.6 * lit)
    for k in range(3):   # three signals, each runs node to node
        ph = (t - t0) * 1.6 + k * 2.3
        i = int(ph) % len(nodes); f = smooth(ph % 1)
        (x0, y0), (x1, y1) = nodes[i], nodes[(i + 3) % len(nodes)]
        mx_, my_ = (x0 + x1) / 2, (y0 + y1) / 2 - 60
        pts = [((1 - u) ** 2 * x0 + 2 * (1 - u) * u * mx_ + u * u * x1, (1 - u) ** 2 * y0 + 2 * (1 - u) * u * my_ + u * u * y1) for u in [j / 16 for j in range(17)]]
        stroke(ctx, pts, CYAN, 5, 0.55, f)
        q = pts[int(f * 16)]; disc(ctx, q[0], q[1], 14, WHITE, 0.95)


def _kit_memory(ctx, t, t0, cx, cy):
    hx, hy = cx - 120, cy
    p = prog(t, t0 + 0.2, 0.7)
    stroke(ctx, circle_pts(hx, hy, 230, 64), CYAN, 9, 1, p); fill_poly(ctx, circle_pts(hx, hy, 230, 64), CYAN, 0.1 * p)
    brain(ctx, hx, hy + 10, 0.62, p, MAG)   # 2026-12-20: the head reads as a mind, not an empty ring
    for k in range(5):   # cards fly in one by one; four fade inside, the third stays lit
        tk = t0 + 0.3 + k * 0.35; q = prog(t, tk, 0.5)   # 2026-12-20: faster, so the one kept memory glows within about 2.5 s (the scene can be short)
        if q <= 0: continue
        x = cx + 330 - (cx + 330 - hx) * smooth(q); y = cy - 260 + k * 110 - (cy - 260 + k * 110 - hy) * smooth(q)
        keep = k == 2; fade = 1.0 if keep else 1 - prog(t, tk + 0.6, 0.6)
        if fade <= 0: continue
        grow = 1 + 0.5 * prog(t, tk + 0.6, 0.5) if keep else 1.0   # the one memory that stays grows as the others fade
        w_, h_ = 120 * grow, 80 * grow; col = YEL if keep else WHITE
        _rrect(ctx, x - w_ / 2, y - h_ / 2, w_, h_, 14); rgba(ctx, (0.1, 0.08, 0.24), 0.9 * fade); ctx.fill_preserve()
        rgba(ctx, col, fade); ctx.set_line_width(6); ctx.stroke()
        for j in range(2): stroke(ctx, [(x - 40 * grow, y + (-12 + j * 24) * grow), (x + 40 * grow, y + (-12 + j * 24) * grow)], col, 4, 0.8 * fade)
        if keep and q >= 1: disc(ctx, x, y, (70 + 10 * math.sin(t * 6)) * grow, YEL, 0.25)


def _kit_habit(ctx, t, t0, cx, cy):
    R = 300; cy = cy - 40; pts = [(cx + R * math.cos(-math.pi / 2 + k * 2 * math.pi / 3), cy + R * math.sin(-math.pi / 2 + k * 2 * math.pi / 3)) for k in range(3)]
    p = prog(t, t0 + 0.2, 0.9)
    stroke(ctx, circle_pts(cx, cy, R, 90), PURP, 8, 0.8, p)
    for k, (x, y) in enumerate(pts):
        q = prog(t, t0 + 0.3 + k * 0.35, 0.6)
        if q <= 0: continue
        disc(ctx, x, y, 105 * back(q), (0.1, 0.08, 0.24), 0.95); stroke(ctx, circle_pts(x, y, 105 * back(q), 40), WHITE, 6, q)
        e_ = t - t0 - 1.1; a_ = (-math.pi / 2 + 2 * math.pi * (0.45 * e_ + 0.06 * e_ * e_)) % (2 * math.pi)
        a_k = (-math.pi / 2 + k * 2 * math.pi / 3) % (2 * math.pi); near = max(0.0, 1 - abs((a_ - a_k + math.pi) % (2 * math.pi) - math.pi) / 0.5) if e_ > 0 else 0.0
        if near > 0: disc(ctx, x, y, (125 + 30 * near) * back(q), (YEL, CYAN, YEL)[k], 0.28 * near)   # the stop glows as the dot passes it
        if k == 1: gear(ctx, x, y, 62 * back(q), t * 2.5, CYAN, q)
        else: draw_icon(ctx, ('bulb', None, 'star')[k], x, y, 0.62 * back(q), q, t)
    if p >= 1:   # the dot runs the loop, a little faster each round
        e = t - t0 - 1.1; ang = -math.pi / 2 + 2 * math.pi * (0.45 * e + 0.06 * e * e)
        x, y = cx + R * math.cos(ang), cy + R * math.sin(ang)
        for j in range(6): disc(ctx, cx + R * math.cos(ang - j * 0.07), cy + R * math.sin(ang - j * 0.07), 18 - j * 2.5, YEL, 0.9 - j * 0.14)


def _kit_mirror(ctx, t, t0, cx, cy):
    seq = ['idle', 'cheer', 'point', 'proud', 'reach', 'idle']
    def pose_at_(tt):
        e = max(0.0, tt - t0 - 0.3) * 1.3; i = int(e) % (len(seq) - 1); return pose_mix(seq[i], seq[i + 1], smooth(e % 1))
    feet = cy + 300; p = prog(t, t0 + 0.1, 0.5)
    if p <= 0: return
    stroke(ctx, [(cx, cy - 300), (cx, feet + 20)], CYAN, 5, 0.5 * p)   # the mirror line between them
    mo(ctx, cx - 210, feet, 0.95, pose_at_(t), 'happy', GREEN, t)
    ctx.save(); ctx.translate(2 * (cx + 210), 0); ctx.scale(-1, 1)
    mo(ctx, cx + 210, feet, 0.95, pose_at_(t - 0.45), 'happy', MAG, t, phase=1.0)   # the copy is a beat late
    ctx.restore()


def draw_kit(ctx, name, t, t0, cx=600, cy=820):
    {'brain': _kit_brain, 'memory': _kit_memory, 'habit': _kit_habit, 'mirror': _kit_mirror}[name](ctx, t, t0, cx, cy)


# ---------------- look v4 (2026-12-20): hook words on screen, fact chips, depth ----------------
# Owner 2026-12-19: "topic mix and more intro and creativity ... more advanced ... more attractive". Measured reason
# (frame strip of the build of 2026-12-19, 'Why Lunch Triggers Sudden Fatigue'): the first 2.5 s were one still pose
# with a small icon, and all middle scenes were the same for every topic. v4 adds, on top of the existing scenes:
#   1. HOOK WORDS: the hook sentence lands word by word, big, in time with the voice. Two words and a big topic
#      object are already on screen in frame 1. A 'You think ...' hook is struck through and stamped WRONG as the
#      twist starts; a question gets HERE'S WHY. This is the opening only (about 3 s), not subtitles.
#   2. FACT CHIPS: every percent, number and year the narrator says pops up as a card at that word (numbers count
#      up; a year carries who found it, from the script's own claims). Words and numbers come from the narration
#      and the claims only: nothing new is stated.
#   3. DEPTH: drifting light dots behind everything and a slow breathing camera.
# On only when the plan says look = v4 (plan.py: env ML_LOOK=v4 or the story's own "look"). Off = the look of 2026-12-14.
V4 = {'on': False, 'hook': [], 'form': 'scene', 'strike': 9e9, 'out': 9e9, 'chips': [], 'lay': None, 'hold': None, 'vtest': None}
SMALL = set('a an the of to in on at for and or but is are was were be it its this that with from by as your you'.split())


def tok_time(T, lid, i, n):
    ws = T.lwords[lid]
    return ws[int(round(i / max(1, n - 1) * (len(ws) - 1)))][1]


def v4_setup(cfg, T, scenes):
    V4.update(on=cfg.get('look') == 'v4', hook=[], chips=[], lay=None)
    if not V4['on']: return
    hk = cfg.get('hook') or {}
    ids = hk.get('ids') or [cfg['lines'][0]['id']]
    V4['form'] = hk.get('form', 'scene')
    for lid in ids:
        toks = T.text[lid].split()
        for i, w in enumerate(toks): V4['hook'].append((re.sub('[\u2010\u2011\u2012\u2013]', '-', w), tok_time(T, lid, i, len(toks))))
    V4['strike'] = T.lwords[ids[-1]][-1][2] - 0.05
    V4['out'] = (scenes[1][0] + 0.35) if len(scenes) > 1 else V4['strike'] + 1.2
    V4['vtest'] = None
    vt = cfg.get('vtest')
    if vt and vt.get('reveal') in T.lwords:   # 2026-12-21 VIEWER TEST: the hook and the test card stay until the reveal sentence ends
        rw = T.lwords[vt['reveal']]
        V4['vtest'] = {'key': vt['key'], 'rev': rw[0][1], 'end': rw[-1][2] + 0.45}
        V4['strike'] = 9e9; V4['out'] = V4['vtest']['end']
        print('VIEWER TEST', vt['key'], 'reveal at', round(rw[0][1], 2), 'card until', round(V4['out'], 2), flush=True)
    last = V4['out'] + 0.3
    for c in cfg.get('chips') or []:
        if c['line'] not in T.lwords: continue
        tc = tok_time(T, c['line'], c['tok'], c['n'])
        if tc < last or tc > T.end_voice - 1.2: continue
        V4['chips'].append(dict(c, t=tc)); last = tc + (2.1 if c['kind'] != 'year' else 1.4)
    V4['chips'] = V4['chips'][:7]
    for i, c in enumerate(V4['chips']):
        c['end'] = min(c['t'] + 3.4, V4['chips'][i + 1]['t'] - 0.3) if i + 1 < len(V4['chips']) else c['t'] + 3.4
    V4['hold'] = None
    hd = cfg.get('hold')
    if hd and hd.get('pay_line') in T.lwords:
        pay = T.lwords[hd['pay_line']][0][1]
        t0 = max(float(hd['t0']), V4['out'] + 0.5); t1 = min(float(hd['t1']), pay - 0.6)
        if t1 - t0 >= 2.5 and pay > t1 + 1.0:
            marks = sorted({s[0] for s in scenes[1:] if s[0] < pay - 0.3}) + [pay]   # one dot per scene up to the answer (the last dot)
            V4['hold'] = dict(hd, t0=t0, t1=t1, pay_t=pay, marks=marks[-8:])
            print('HOLD BEAT', round(t0, 2), '-', round(t1, 2), 'pay at', round(pay, 2), flush=True)
    print('V4 hook form', V4['form'], '| hook words', len(V4['hook']), '| chips', [(c['text'], round(c['t'], 1)) for c in V4['chips']], flush=True)


def _hook_layout(ctx):
    """Wrap the hook into at most 3 lines (4 for a long one) at the biggest size that fits; cached."""
    if V4['lay']: return V4['lay']
    words = [w for w, _ in V4['hook']]
    for fs in range(172, 80, -6):
        ctx.set_font_face(FONTFACE); ctx.set_font_size(fs)
        sp = fs * 0.26; lines, cur, cw = [], [], 0.0
        for i, w in enumerate(words):
            ew = ctx.text_extents(w)[4]
            if cur and cw + sp + ew > 960: lines.append((cur, cw)); cur, cw = [], 0.0
            cw = cw + (sp if cur else 0) + ew; cur.append((i, w, ew))
        lines.append((cur, cw))
        if len(lines) <= 3 or (fs <= 100 and len(lines) <= 4): break
    lh = fs * 1.1; top = 560 - lh * len(lines) / 2
    pos = {}
    for li, (cur, cw) in enumerate(lines):
        x = (W - cw) / 2; y = top + lh * (li + 0.78)
        for (i, w, ew) in cur: pos[i] = (x, y, ew); x += ew + sp
    strong = [i for i, w in enumerate(words) if w.lower().strip('.,!?') not in SMALL and i >= 2]
    key = set(sorted(strong, key=lambda i: -len(words[i]))[:2]) | ({len(words) - 1} if words else set())
    V4['lay'] = dict(fs=fs, pos=pos, key=key, top=top, bot=top + lh * len(lines), lines=[(min(pos[i][0] for i, _, _ in c), max(pos[i][0] + pos[i][2] for i, _, _ in c), top + lh * (li + 0.5)) for li, (c, _) in enumerate(lines)])
    return V4['lay']


def _rrect(ctx, x, y, w, h, r):
    ctx.new_path(); ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); ctx.arc(x + w - r, y + r, r, -0.5 * math.pi, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, 0.5 * math.pi); ctx.arc(x + r, y + h - r, r, 0.5 * math.pi, math.pi); ctx.close_path()


def _big_word(ctx, s, x, y, fs, col, a, scale=1.0, ew=0.0):
    ctx.save(); ctx.translate(x + ew / 2, y - fs * 0.33); ctx.scale(scale, scale); ctx.translate(-ew / 2, fs * 0.33)
    ctx.set_font_face(FONTFACE); ctx.set_font_size(fs); ctx.move_to(0, 0); ctx.text_path(s)
    rgba(ctx, INK, a); ctx.set_line_width(fs * 0.16); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke_preserve()
    rgba(ctx, col, a); ctx.fill(); ctx.restore()


def v4_hook(ctx, t):
    if not V4['hook'] or t > V4['out'] + 0.35: return
    L = _hook_layout(ctx); fs = L['fs']
    ko = ease_out(prog(t, V4['out'], 0.32))   # exit: the hook flies up into the title pill
    ctx.save(); ctx.translate(W / 2, 190 + (560 - 190) * (1 - ko)); s = 1 - 0.72 * ko; ctx.scale(s, s); ctx.translate(-W / 2, -560)
    a = 1 - ko
    ks = prog(t, V4['strike'], 0.5)
    if ks > 0 and V4['form'] == 'myth':   # a tiny shake as the belief is struck
        ctx.translate(math.sin(t * 90) * 10 * (1 - ks), math.cos(t * 77) * 6 * (1 - ks))
    _rrect(ctx, 40, L['top'] - 34, W - 80, L['bot'] - L['top'] + 68, 46); rgba(ctx, (0.03, 0.02, 0.08), 0.62 * a * prog(t, -0.3, 0.3)); ctx.fill()
    for i, (w, tw) in enumerate(V4['hook']):
        # 2026-12-20 second test: the WHOLE belief is on screen in frame 1 (the first test showed only "You think" for
        # 0.5 s; First Viewer, report only: "the text builds too slowly"). Each word still lights up yellow and pops
        # as the voice says it, so the eye follows the voice. Pop is 7% (22% made neighbour words touch, test 1419).
        x, y, ew = L['pos'][i]
        said = prog(t, tw - 0.07, 0.17)
        col = YEL if (i in L['key'] and said > 0) else WHITE
        if V4['form'] == 'myth' and ks > 0: col = tuple(c * (1 - 0.45 * ks) + 0.45 * ks * 0.55 for c in col)
        pop = 1 + 0.07 * math.sin(math.pi * said) if 0 < said < 1 else 1.0
        _big_word(ctx, w, x, y, fs, col, a * (0.82 + 0.18 * min(1, said * 3)), pop, ew)
    if V4['form'] == 'myth':
        for li, (x0, x1, ym) in enumerate(L['lines']):
            p = ease_out(prog(t, V4['strike'] + 0.07 * li, 0.2))
            if p > 0:
                stroke(ctx, [(x0 - 24, ym + 6), (x0 - 24 + (x1 - x0 + 48) * p, ym - 8)], INK, 26, a)
                stroke(ctx, [(x0 - 24, ym + 6), (x0 - 24 + (x1 - x0 + 48) * p, ym - 8)], RED, 14, a)
    stamp = {'myth': ('WRONG', RED), 'question': ("HERE'S WHY", CYAN)}.get(V4['form'])
    if stamp:
        k = prog(t, V4['strike'] + 0.16, 0.2)
        if k > 0:
            ctx.save(); ctx.translate(W - 300, L['bot'] + 40); ctx.rotate(-0.2); sc = 1 + 1.5 * (1 - ease_out(k)); ctx.scale(sc, sc)
            ctx.set_font_face(FONTFACE); ctx.set_font_size(104); ew = ctx.text_extents(stamp[0])[4]
            _rrect(ctx, -ew / 2 - 34, -92, ew + 68, 130, 22); rgba(ctx, (0.05, 0.02, 0.08), 0.92 * a); ctx.fill_preserve()
            rgba(ctx, stamp[1], a); ctx.set_line_width(10); ctx.stroke()
            ctx.move_to(-ew / 2, 0); rgba(ctx, stamp[1], a * min(1, k * 3)); ctx.show_text(stamp[0]); ctx.restore()
    ctx.restore()


# ---------------- VIEWER TEST opener (2026-12-21, A/B arm; systems/mindlore/stations/script/viewer_test.py) ----------------
# The Short opens with a test ON the viewer: a card under the hook shows a classic illusion from frame 1; when the second
# sentence (the reveal) starts, the card shows the answer (guides, labels). The hook and the card stay until the reveal
# sentence ends. Each drawing is the published figure, drawn to exact equal sizes so the reveal is true.
VT_CY = 1230


def _vt_label(ctx, s, y, col, a, fs=74):
    ctx.set_font_face(FONTFACE); ctx.set_font_size(fs); tw = ctx.text_extents(s)[4]
    while tw > 880 and fs > 40: fs -= 4; ctx.set_font_size(fs); tw = ctx.text_extents(s)[4]
    _rrect(ctx, W / 2 - tw / 2 - 36, y - fs * 0.95, tw + 72, fs * 1.45, 30); rgba(ctx, col, 0.96 * a); ctx.fill()
    ctx.move_to(W / 2 - tw / 2, y); rgba(ctx, (0.06, 0.045, 0.15), a); ctx.show_text(s)


def _vt_dash(ctx, x0, y0, x1, y1, col, a, p=1.0):
    ctx.save(); ctx.set_dash([18, 14]); ctx.set_line_width(7); rgba(ctx, col, a); ctx.move_to(x0, y0); ctx.line_to(x0 + (x1 - x0) * p, y0 + (y1 - y0) * p); ctx.stroke(); ctx.restore()


def _vt_line(ctx, x0, y0, x1, y1, col, w, a=1.0):
    ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_width(w); rgba(ctx, col, a); ctx.move_to(x0, y0); ctx.line_to(x1, y1); ctx.stroke()


def _vt_word(ctx, s, cx, y, fs, col, a=1.0):
    ctx.set_font_face(FONTFACE); ctx.set_font_size(fs); tw = ctx.text_extents(s)[4]
    ctx.move_to(cx - tw / 2, y); rgba(ctx, col, a); ctx.show_text(s)


def vt_draw(ctx, key, t, rev, a):
    """Draw effect `key` in the card (centre 540, VT_CY). rev = 0..1 progress of the reveal; a = alpha."""
    cx, cy = W / 2, VT_CY; r = ease_out(rev); bob = 6 * math.sin(t * 2.2)
    if key == 'muller_lyer':
        half = 250
        for y, out in ((cy - 120, True), (cy + 120, False)):
            _vt_line(ctx, cx - half, y, cx + half, y, WHITE, 14, a)
            for sx in (-1, 1):
                ex = cx + sx * half; d = (sx if out else -sx) * 70
                fa = a * (1 - 0.75 * r)   # the fins fade at the reveal: the two lines are plainly equal
                _vt_line(ctx, ex, y, ex + d, y - 70, CYAN if out else MAG, 12, fa); _vt_line(ctx, ex, y, ex + d, y + 70, CYAN if out else MAG, 12, fa)
        if rev > 0:
            for sx in (-1, 1): _vt_dash(ctx, cx + sx * half, cy - 230, cx + sx * half, cy + 230, YEL, a, r)
            _vt_label(ctx, 'SAME LENGTH', cy + 330, YEL, a * min(1, rev * 3))
    elif key == 'ponzo':
        _vt_line(ctx, cx - 330, cy + 260, cx - 90, cy - 290, PURP, 12, a * (1 - 0.7 * r)); _vt_line(ctx, cx + 330, cy + 260, cx + 90, cy - 290, PURP, 12, a * (1 - 0.7 * r))
        for k in range(5):
            yy = cy + 230 - k * 115; hw = 300 - k * 50
            _vt_line(ctx, cx - hw, yy, cx + hw, yy, PURP, 5, a * 0.5 * (1 - 0.8 * r))
        half = 115
        for y in (cy - 150, cy + 150): _vt_line(ctx, cx - half, y, cx + half, y, YEL, 26, a)
        if rev > 0:
            for sx in (-1, 1): _vt_dash(ctx, cx + sx * half, cy - 240, cx + sx * half, cy + 240, WHITE, a, r)
            _vt_label(ctx, 'SAME LENGTH', cy + 330, YEL, a * min(1, rev * 3))
    elif key == 'ebbinghaus':
        R = 62
        for x, big in ((cx - 225, True), (cx + 245, False)):
            n, rr, dist = (6, 70, 158) if big else (8, 24, 100)
            for i in range(n):
                an = i * math.tau / n + (0.12 * math.sin(t * 0.9) if rev <= 0 else 0)
                disc(ctx, x + dist * math.cos(an), cy + dist * math.sin(an), rr, CYAN if big else MAG, a * 0.9 * (1 - 0.85 * r))
            disc(ctx, x, cy, R, ORNG, a)
        if rev > 0:
            _vt_dash(ctx, cx - 225, cy - R, cx + 245, cy - R, YEL, a, r); _vt_dash(ctx, cx - 225, cy + R, cx + 245, cy + R, YEL, a, r)
            _vt_label(ctx, 'SAME SIZE', cy + 330, YEL, a * min(1, rev * 3))
    elif key == 'stroop':
        # three colour words, each in the wrong ink (first test build mltest-creative-20261221-2006 showed ONE word: too easy
        # to feel the pull; a short list is how Stroop's own cards worked). At the reveal each ink is named beside its word.
        blue = (0.25, 0.55, 1.0)
        for i, (wd, ink, name) in enumerate((('RED', blue, 'blue'), ('GREEN', RED, 'red'), ('BLUE', YEL, 'yellow'))):
            y = cy - 120 + i * 170
            _vt_word(ctx, wd, cx - 150 * r, y + bob * (1 - r) * math.sin(i + 1), 170, ink, a)
            if rev > 0: _vt_word(ctx, name, cx + 300, y - 20, 66, WHITE, a * min(1, prog(rev, 0.15 * i, 0.4) * 2))
        if rev > 0: _vt_label(ctx, 'YOU READ THE WORDS FIRST', cy + 365, YEL, a * min(1, rev * 3), 58)
    elif key == 'bouba_kiki':
        lx, rx = cx - 235, cx + 235
        pts = [(lx + (150 if i % 2 == 0 else 66) * math.cos(i * math.tau / 14 - 0.3), cy - 20 + (150 if i % 2 == 0 else 66) * math.sin(i * math.tau / 14 - 0.3)) for i in range(14)]
        fill_poly(ctx, pts, MAG, a)
        blob = [(rx + (122 + 20 * math.sin(3 * u + 0.6)) * math.cos(u), cy - 20 + (116 + 18 * math.sin(3 * u + 0.6)) * math.sin(u)) for u in np.linspace(0, math.tau, 80)]
        fill_poly(ctx, blob, CYAN, a)
        if rev > 0:
            _vt_word(ctx, 'KIKI', lx, cy + 250, 96, YEL, a * min(1, rev * 3)); _vt_word(ctx, 'BOUBA', rx, cy + 250, 96, YEL, a * min(1, prog(rev, 0.25, 0.4)))
        else:
            _vt_word(ctx, '?', lx, cy + 250, 96, WHITE, a * (0.6 + 0.4 * math.sin(t * 5) ** 2)); _vt_word(ctx, '?', rx, cy + 250, 96, WHITE, a * (0.6 + 0.4 * math.cos(t * 5) ** 2))
    elif key == 'kanizsa':
        Rt, rr = 190, 84; rot = r * math.pi   # at the reveal the three notched circles turn, and the triangle is gone
        _rrect(ctx, 90, cy - 300, W - 180, 560, 40); rgba(ctx, (0.93, 0.92, 0.97), a); ctx.fill()   # a light panel: the missing triangle then looks brighter than the paper around it
        for i in range(3):
            an = -math.pi / 2 + i * math.tau / 3; x = cx + Rt * math.cos(an); y = cy + 25 + Rt * math.sin(an)
            mouth = an + math.pi + rot   # the notch points at the centre until the reveal
            ctx.new_path(); ctx.move_to(x, y); ctx.arc(x, y, rr, mouth + math.pi / 6, mouth - math.pi / 6 + math.tau); ctx.close_path(); rgba(ctx, INK, a); ctx.fill()
        if rev > 0: _vt_label(ctx, 'NO TRIANGLE WAS DRAWN', cy + 330, YEL, a * min(1, rev * 3), 64)
    elif key == 'digit_span':
        digs = '7 2 9 4 1 8 3 6 5'.split()
        for i, dgt in enumerate(digs):
            x = cx - 380 + i * 95; hide = prog(rev, 0.0 + i * 0.02, 0.25)
            if hide < 1: _vt_word(ctx, dgt, x, cy + 40 + bob * math.sin(i), 130, YEL, a * (1 - hide))
            if hide > 0: _rrect(ctx, x - 36, cy - 60, 72, 110, 18); rgba(ctx, PURP, 0.9 * a * hide); ctx.fill()
        if rev > 0: _vt_label(ctx, 'HOW MANY DID YOU KEEP?', cy + 330, YEL, a * min(1, rev * 3), 62)
    elif key == 'jumbled':
        l1 = ('Yuo cna raed tihs', 'You can read this'); l2 = ('eevn wtih jmbueld ltteers', 'even with jumbled letters')
        k = 1 if rev > 0.45 else 0
        _vt_word(ctx, l1[k], cx, cy - 60, 92, WHITE if not k else GREEN, a); _vt_word(ctx, l2[k], cx, cy + 70, 62, WHITE if not k else GREEN, a)
        if rev > 0: _vt_label(ctx, 'YOU JUST DID', cy + 330, YEL, a * min(1, rev * 3))

    # ---- 2026-12-21 3:10 PM CT: 14 more effects (viewer_test.py). Every "same" pair is drawn from ONE size or ONE colour
    # value, so each reveal is true by construction.
    elif key == 'brightness':
        g = (0.5, 0.5, 0.52); sq = 150
        for x, bgc in ((cx - 225, (0.07, 0.07, 0.09)), (cx + 225, (0.93, 0.93, 0.95))):
            _rrect(ctx, x - 205, cy - 250, 410, 470, 26); rgba(ctx, bgc, a); ctx.fill()
            ctx.rectangle(x - sq / 2, cy - 15 - sq / 2, sq, sq); rgba(ctx, g, a); ctx.fill()
        if rev > 0:   # a bar of the very same gray joins the two squares: no step in shade anywhere along it
            ctx.rectangle(cx - 225, cy - 15 - sq / 2, 450 * r, sq); rgba(ctx, g, a); ctx.fill()
            _vt_label(ctx, 'SAME GRAY', cy + 330, YEL, a * min(1, rev * 3))
    elif key == 'vert_horiz':
        L = 440; by = cy + 200
        _vt_line(ctx, cx - L / 2, by, cx + L / 2, by, CYAN, 16, a); _vt_line(ctx, cx, by, cx, by - L, MAG, 16, a)
        if rev > 0:   # a copy of the tall line swings down onto the flat one and ends exactly on its ends
            an = -math.pi / 2 * (1 - r); px = cx - (L / 2) * r
            _vt_line(ctx, px, by - 30 * r, px + L * math.cos(an), by - 30 * r + L * math.sin(an), YEL, 10, a)
            _vt_label(ctx, 'SAME LENGTH', cy + 330, YEL, a * min(1, rev * 3))
    elif key == 'hermann':
        n, sz, gap = 5, 84, 22; side = n * sz + (n + 1) * gap; x0 = cx - side / 2; y0 = cy - 30 - side / 2
        ctx.rectangle(x0, y0, side, side); rgba(ctx, (0.97, 0.97, 0.98), a); ctx.fill()
        for i in range(n):
            for j in range(n):
                ctx.rectangle(x0 + gap + i * (sz + gap), y0 + gap + j * (sz + gap), sz, sz); rgba(ctx, (0.02, 0.02, 0.03), a); ctx.fill()
        if rev > 0: _vt_label(ctx, 'NO DOTS WERE DRAWN', cy + 345, YEL, a * min(1, rev * 3), 64)
    elif key == 'necker':
        s0, off = 270, 115; fx, fy = cx - s0 / 2 - off / 2, cy - 40 - s0 / 2 + off / 2; bx, by = fx + off, fy - off
        if rev > 0:   # the two readings take turns: each square is "the front" in turn
            k = 0.5 + 0.5 * math.sin(t * 3.2)
            ctx.rectangle(fx, fy, s0, s0); rgba(ctx, CYAN, 0.45 * a * k * min(1, rev * 3)); ctx.fill()
            ctx.rectangle(bx, by, s0, s0); rgba(ctx, MAG, 0.45 * a * (1 - k) * min(1, rev * 3)); ctx.fill()
        for (x, y) in ((fx, fy), (bx, by)):
            for (p, q) in (((x, y), (x + s0, y)), ((x + s0, y), (x + s0, y + s0)), ((x + s0, y + s0), (x, y + s0)), ((x, y + s0), (x, y))):
                _vt_line(ctx, p[0], p[1], q[0], q[1], WHITE, 9, a)
        for dx, dy in ((0, 0), (s0, 0), (s0, s0), (0, s0)): _vt_line(ctx, fx + dx, fy + dy, bx + dx, by + dy, WHITE, 9, a)
        if rev > 0: _vt_label(ctx, 'BOTH ANSWERS FIT', cy + 330, YEL, a * min(1, rev * 3))
    elif key == 'subitize':
        left = ((-60, -70), (55, -40), (-45, 60), (70, 75))
        right = ((-95, -120), (10, -135), (100, -95), (-110, -15), (-5, -25), (105, 5), (-80, 85), (20, 100), (110, 110))
        for dx, dy in left: disc(ctx, cx - 250 + dx, cy - 30 + dy, 34, CYAN, a)
        for dx, dy in right: disc(ctx, cx + 235 + dx, cy - 30 + dy, 34, YEL, a)
        _vt_line(ctx, cx - 10, cy - 220, cx - 10, cy + 160, PURP, 5, a * 0.6)
        if rev > 0:
            _vt_word(ctx, '4', cx - 250, cy + 265, 120, CYAN, a * min(1, rev * 4)); _vt_word(ctx, '9', cx + 235, cy + 265, 120, YEL, a * min(1, prog(rev, 0.45, 0.4)))
    elif key == 'mental_rotation':
        cells = ((0, 0), (0, 1), (0, 2), (1, 2), (1, 3)); u = 62   # one chiral shape, drawn twice: only the angle differs
        for x, col, ang in ((cx - 235, CYAN, 0.0), (cx + 235, MAG, math.radians(125) * (1 - r))):
            ctx.save(); ctx.translate(x, cy - 30); ctx.rotate(ang)
            for i, j in cells:
                _rrect(ctx, (i - 1) * u + 3, (j - 2) * u + 3, u - 6, u - 6, 10); rgba(ctx, col, a); ctx.fill()
            ctx.restore()
        if rev > 0: _vt_label(ctx, 'SAME SHAPE, TURNED', cy + 330, YEL, a * min(1, rev * 3), 66)
    elif key == 'cafe_wall':
        tw, th, rows, mort = 96, 74, 6, 7; pw = 768; x0 = cx - pw / 2; y0 = cy - 40 - (rows * th + (rows + 1) * mort) / 2
        ctx.save(); ctx.rectangle(x0, y0, pw, rows * th + (rows + 1) * mort); ctx.clip()
        ctx.rectangle(x0, y0, pw, rows * th + (rows + 1) * mort); rgba(ctx, (0.5, 0.5, 0.5), a); ctx.fill()   # the mortar: mid gray, between the tiles' black and white
        fade = 1 - 0.75 * r
        for j in range(rows):
            offx = (0, 24, 48, 24)[j % 4]; yy = y0 + mort + j * (th + mort)
            for i in range(-1, 10):
                ctx.rectangle(x0 + offx + i * tw, yy, tw, th); c = (0.03, 0.03, 0.04) if i % 2 == 0 else (0.97, 0.97, 0.98)
                c = tuple(0.5 + (v - 0.5) * fade for v in c); rgba(ctx, c, a); ctx.fill()
        ctx.restore()
        if rev > 0:
            for j in range(rows + 1):
                yy = y0 + mort / 2 + j * (th + mort); _vt_dash(ctx, x0, yy, x0 + pw, yy, YEL, a, r)
            _vt_label(ctx, 'EVERY LINE IS LEVEL', cy + 345, YEL, a * min(1, rev * 3), 64)
    elif key == 'flanker':
        for i in range(5):
            x = cx + (i - 2) * 178; d = -1 if i == 2 else 1; col = YEL if (i == 2 and rev > 0) else WHITE
            _vt_line(ctx, x - 58 * d, cy - 20, x + 58 * d, cy - 20, col, 16, a)
            _vt_line(ctx, x + 58 * d, cy - 20, x + 8 * d, cy - 72, col, 16, a); _vt_line(ctx, x + 58 * d, cy - 20, x + 8 * d, cy + 32, col, 16, a)
        if rev > 0: _vt_label(ctx, 'THE NEIGHBORS SLOWED YOU', cy + 330, YEL, a * min(1, rev * 3), 58)
    elif key == 'navon':
        for i in range(5):
            for j in range(7):
                if i in (0, 4) or j == 3: _vt_word(ctx, 'S', cx + (i - 2) * 112, cy - 300 + j * 76 + 58, 72, CYAN if rev > 0.4 else WHITE, a)
        if rev > 0: _vt_label(ctx, 'ONE H, MADE OF SMALL S', cy + 345, YEL, a * min(1, rev * 3), 60)
    elif key == 'popout':
        blue = (0.25, 0.55, 1.0); rr = __import__('random').Random(7); pts = []
        while len(pts) < 26:
            q = (cx + rr.uniform(-390, 390), cy - 30 + rr.uniform(-240, 230))
            if all((q[0] - o[0]) ** 2 + (q[1] - o[1]) ** 2 > 95 ** 2 for o in pts): pts.append(q)
        for k, (x, y) in enumerate(pts): disc(ctx, x, y, 30, RED if k == 17 else blue, a)
        if rev > 0:
            x, y = pts[17]; ctx.new_path(); ctx.arc(x, y, 30 + 26 * r, 0, math.tau); rgba(ctx, YEL, a); ctx.set_line_width(8); ctx.stroke()
            _vt_label(ctx, 'YOU SAW IT AT ONCE', cy + 345, YEL, a * min(1, rev * 3), 64)
    elif key == 'phi':
        lx, rx, yy = cx - 210, cx + 210, cy - 30
        if rev <= 0:
            ph = (t % 0.5) / 0.5
            if ph < 0.4: disc(ctx, lx, yy, 58, YEL, a)
            elif 0.5 <= ph < 0.9: disc(ctx, rx, yy, 58, YEL, a)
        else:   # both dots shown at once, each fixed in its ring: nothing travels between them
            for x in (lx, rx):
                disc(ctx, x, yy, 58, YEL, a); ctx.new_path(); ctx.arc(x, yy, 84, 0, math.tau); rgba(ctx, WHITE, a * min(1, rev * 3)); ctx.set_line_width(6); ctx.stroke()
            _vt_label(ctx, 'TWO DOTS. NOTHING MOVES', cy + 330, YEL, a * min(1, rev * 3), 60)
    elif key == 'dot_compare':
        blue = (0.25, 0.55, 1.0); rr = __import__('random').Random(11)
        for x, n, col in ((cx - 245, 16, YEL), (cx + 245, 11, blue)):
            pts = []
            while len(pts) < n:
                q = (x + rr.uniform(-175, 175), cy - 40 + rr.uniform(-215, 190))
                if all((q[0] - o[0]) ** 2 + (q[1] - o[1]) ** 2 > 74 ** 2 for o in pts): pts.append(q)
            for (px, py) in pts: disc(ctx, px, py, 27, col, a)
        _vt_line(ctx, cx, cy - 250, cx, cy + 170, PURP, 5, a * 0.6)
        if rev > 0:
            _vt_word(ctx, '16', cx - 245, cy + 275, 110, YEL, a * min(1, rev * 4)); _vt_word(ctx, '11', cx + 245, cy + 275, 110, blue, a * min(1, prog(rev, 0.3, 0.4)))
    elif key == 'size_congruity':
        _vt_word(ctx, '3', cx - 210, cy + 110, 400, CYAN, a); _vt_word(ctx, '8', cx + 250, cy + 30, 130, MAG, a)
        if rev > 0:
            ctx.new_path(); ctx.arc(cx + 250, cy - 15, 95, 0, math.tau * r); rgba(ctx, YEL, a); ctx.set_line_width(8); ctx.stroke()
            _vt_label(ctx, '8 IS THE BIGGER NUMBER', cy + 345, YEL, a * min(1, rev * 3), 60)
    elif key == 'moses':
        # three short lines at a readable size (first test build mltest-creative-20261221-2118-r239 had two lines at 52 px:
        # small on a phone, half the card empty)
        fs = 76; ctx.set_font_face(FONTFACE); ctx.set_font_size(fs); y0 = cy - 150
        _vt_word(ctx, 'How many animals', cx, y0, fs, WHITE, a)
        parts = ('of each kind did ', 'Moses'); ws = [ctx.text_extents(q)[4] for q in parts]; x = cx - sum(ws) / 2
        for q, w0 in zip(parts, ws):
            hot = q == 'Moses' and rev > 0
            ctx.set_font_size(fs); ctx.move_to(x, y0 + 105); rgba(ctx, RED if hot else WHITE, a); ctx.show_text(q)
            if hot:
                ctx.new_path(); _vt_line(ctx, x, y0 + 80, x + w0 * r, y0 + 80, RED, 9, a)
                _vt_word(ctx, 'Noah', x + w0 / 2, y0 + 330, 92, GREEN, a * min(1, prog(rev, 0.3, 0.4)))
            x += w0
        _vt_word(ctx, 'take on the ark?', cx, y0 + 210, fs, WHITE, a)
        if rev > 0: _vt_label(ctx, "IT WAS NOAH'S ARK", cy + 345, YEL, a * min(1, rev * 3))

def v4_vtest(ctx, t):
    vt = V4.get('vtest')
    if not vt or t > vt['end'] + 0.4: return
    a = min(1, prog(t, -0.2, 0.2) + 1) * (1 - prog(t, vt['end'], 0.35))
    ctx.rectangle(0, 0, W, H); rgba(ctx, (0.02, 0.012, 0.06), 0.86 * a); ctx.fill()   # the test is the only thing on screen
    _rrect(ctx, 50, VT_CY - 330, W - 100, 760, 54); rgba(ctx, (0.085, 0.065, 0.2), 0.98 * a); ctx.fill_preserve(); rgba(ctx, CYAN, 0.9 * a); ctx.set_line_width(7); ctx.stroke()
    rev = prog(t, vt['rev'], 0.55)
    if rev <= 0:   # a thin timer under the card: the test is quick
        k = prog(t, 0.0, max(0.5, vt['rev']))
        if k > 0.03: _rrect(ctx, 110, VT_CY + 392, (W - 220) * k, 14, 7); rgba(ctx, YEL, a); ctx.fill()
    vt_draw(ctx, vt['key'], t, rev, a)



def _fmt_count(c, k):
    v = c.get('value')
    if c['kind'] == 'year' or v is None: return c['text']
    cur = v * ease_out(k)
    num = ('%.1f' % cur) if (isinstance(v, float) and v != int(v)) else '{:,}'.format(int(round(cur)))
    return num + ('%' if c['kind'] == 'pct' else '')


def v4_chips(ctx, t):
    for n, c in enumerate(V4['chips']):
        if not (c['t'] - 0.3 <= t <= c['end'] + 0.3): continue
        col = (YEL, CYAN, GREEN, MAG)[n % 4]
        big = c['kind'] in ('pct', 'num'); hold = 1.35 if big else 0.0
        if big and t < c['t'] + hold + 0.25:   # BIG STAT: the number is the picture for a moment (ring fills, number counts up), then it docks as a chip
            kb = back(prog(t, c['t'] - 0.28, 0.3)); ko = prog(t, c['t'] + hold, 0.25); ab = min(1, prog(t, c['t'] - 0.28, 0.3) * 2.5) * (1 - ko)
            ctx.rectangle(0, 0, W, H); rgba(ctx, (0.01, 0.0, 0.04), 0.45 * ab); ctx.fill()
            cx, cy, R = W / 2, 690 - 300 * ease_out(ko), 215 * (0.5 + 0.5 * kb) * (1 - 0.6 * ko)
            disc(ctx, cx, cy, R + 26, (0.06, 0.045, 0.15), 0.96 * ab)
            kc = prog(t, c['t'] - 0.12, 0.6)
            stroke(ctx, circle_pts(cx, cy, R, 72), (0.25, 0.2, 0.45), 22, ab)
            frac = (min(100.0, float(c['value'])) / 100.0 if c['kind'] == 'pct' else 1.0) * ease_out(kc)
            if frac > 0.004: stroke(ctx, [(cx + R * math.sin(u * math.tau), cy - R * math.cos(u * math.tau)) for u in np.linspace(0, frac, max(3, int(90 * frac)))], col, 22, ab)
            val = _fmt_count(c, kc); fsz = 150 if len(val) <= 4 else 112
            ctx.set_font_face(FONTFACE); ctx.set_font_size(fsz * (1 - 0.6 * ko) * (0.5 + 0.5 * kb)); ew = ctx.text_extents(val)[4]
            ctx.move_to(cx - ew / 2, cy + fsz * 0.34 * (1 - 0.6 * ko)); rgba(ctx, col, ab); ctx.show_text(val)
            lab = c.get('label', '')
            if lab and ko < 0.5:
                ctx.set_font_size(64); lw = ctx.text_extents(lab)[4]
                _rrect(ctx, cx - lw / 2 - 34, cy + R + 56, lw + 68, 96, 30); rgba(ctx, (0.06, 0.045, 0.15), 0.94 * ab); ctx.fill()
                ctx.move_to(cx - lw / 2, cy + R + 124); rgba(ctx, WHITE, ab); ctx.show_text(lab)
        kin = prog(t, c['t'] + hold - 0.05 if big else c['t'] - 0.28, 0.3); kout = prog(t, c['end'], 0.25); a = min(1, kin * 2.5) * (1 - kout)
        if kin <= 0: continue
        val = _fmt_count(c, 1.0 if big else prog(t, c['t'] - 0.12, 0.55)); full = _fmt_count(c, 1.0); lab = c.get('label', '')
        vf = 118; ctx.set_font_face(FONTFACE); ctx.set_font_size(vf); vw = ctx.text_extents(full)[4]
        lf = 54
        while lab and lf > 34:
            ctx.set_font_size(lf)
            if vw + 36 + ctx.text_extents(lab)[4] <= 900: break
            lf -= 2
        ctx.set_font_size(lf); lw = ctx.text_extents(lab)[4] if lab else 0
        while lab and vw + 36 + lw > 900: lab = lab.rsplit(' ', 1)[0] if ' ' in lab else ''; lw = ctx.text_extents(lab)[4] if lab else 0
        cw = vw + (36 + lw if lab else 0) + 96; ch = 168
        ctx.save(); ctx.translate(W / 2, 338 - 70 * (1 - back(kin)) - 40 * kout); sc = 0.6 + 0.4 * back(kin); ctx.scale(sc, sc)
        ctx.rotate(0.012 * math.sin(t * 2.2 + n))
        _rrect(ctx, -cw / 2, -ch / 2, cw, ch, 40); rgba(ctx, (0.06, 0.045, 0.15), 0.94 * a); ctx.fill_preserve()
        rgba(ctx, col, a); ctx.set_line_width(8); ctx.stroke()
        ctx.set_font_size(vf); ctx.move_to(-cw / 2 + 48 + (vw - ctx.text_extents(val)[4]), 42); rgba(ctx, col, a); ctx.show_text(val)
        if lab:
            ctx.set_font_size(lf); ctx.move_to(-cw / 2 + 48 + vw + 36, 24); rgba(ctx, WHITE, a); ctx.show_text(lab)
        ctx.restore()


def v4_hold(ctx, t):
    """HOLD BEAT: a pill at the bottom from about 4 s to 9.5 s, 'Stay for the answer', with a bar that fills toward the
    moment the answer (the last line) starts; it pops back as THE ANSWER for 1.6 s when that line starts."""
    hd = V4.get('hold')
    if not hd: return
    ask = hd['t0'] - 0.3 <= t <= hd['t1'] + 0.3
    pay = hd['pay_t'] - 0.2 <= t <= hd['pay_t'] + 1.8
    if not (ask or pay): return
    ctx.set_font_face(FONTFACE)
    if ask:
        kin = back(prog(t, hd['t0'] - 0.3, 0.35)); kout = prog(t, hd['t1'], 0.3); a = min(1, prog(t, hd['t0'] - 0.3, 0.3) * 2.5) * (1 - kout)
        s = hd['ask']; ctx.set_font_size(64); tw = ctx.text_extents(s)[4]; pw, ph = tw + 120, 160
        ctx.save(); ctx.translate(W / 2, 1660 + 120 * (1 - kin) + 60 * kout)
        _rrect(ctx, -pw / 2, -ph / 2, pw, ph, 44); rgba(ctx, (0.06, 0.045, 0.15), 0.94 * a); ctx.fill_preserve()
        rgba(ctx, YEL, a); ctx.set_line_width(7); ctx.stroke()
        ctx.move_to(-tw / 2, -2); rgba(ctx, WHITE, a); ctx.show_text(s)
        # progress: one dot per scene, lit as its scene starts (it visibly moves in the 4 to 9.5 s window); the last dot,
        # the answer, is a ? (first test, mltest-creative-20261220-2203: one bar filling toward 29.8 s barely moved)
        mk = hd.get('marks') or [hd['pay_t']]; n = len(mk); gap = min(70, (pw - 120) / max(1, n - 1)); x0 = -gap * (n - 1) / 2
        for i, tm in enumerate(mk):
            x = x0 + gap * i; on = t >= tm - 0.05; last = i == n - 1
            if i: stroke(ctx, [(x - gap + 14, 44), (x - 14, 44)], YEL if on else (0.25, 0.2, 0.45), 5, a)
            if last:
                disc(ctx, x, 44, 17, (0.25, 0.2, 0.45), a); ctx.set_font_size(30); qw = ctx.text_extents('?')[4]
                ctx.move_to(x - qw / 2, 55); rgba(ctx, YEL, a * (0.6 + 0.4 * math.sin(t * 6) ** 2)); ctx.show_text('?')
            else:
                k = back(prog(t, tm - 0.05, 0.25)); disc(ctx, x, 44, 11 + 3 * k if on else 9, YEL if on else (0.25, 0.2, 0.45), a)
        ctx.restore()
    if pay:
        k = back(prog(t, hd['pay_t'] - 0.2, 0.3)); a = min(1, prog(t, hd['pay_t'] - 0.2, 0.2) * 3) * (1 - prog(t, hd['pay_t'] + 1.5, 0.3))
        s = hd['pay']; ctx.set_font_size(86); tw = ctx.text_extents(s)[4]; pw, ph = tw + 110, 150
        ctx.save(); ctx.translate(W / 2, 1660); sc = 0.6 + 0.4 * k; ctx.scale(sc, sc)
        _rrect(ctx, -pw / 2, -ph / 2, pw, ph, 44); rgba(ctx, YEL, 0.96 * a); ctx.fill()
        ctx.move_to(-tw / 2, 30); rgba(ctx, (0.06, 0.045, 0.15), a); ctx.show_text(s); ctx.restore()


def v4_layer(t):
    """The v4 overlay for time t (premultiplied BGRA), or None when nothing is on screen."""
    if not V4['on']: return None
    live = (t <= V4['out'] + 0.35 and V4['hook']) or any(c['t'] - 0.3 <= t <= c['end'] + 0.3 for c in V4['chips'])
    hd = V4.get('hold')
    if hd and ((hd['t0'] - 0.3 <= t <= hd['t1'] + 0.3) or (hd['pay_t'] - 0.2 <= t <= hd['pay_t'] + 1.8)): live = True
    if not live: return None
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); ctx = cairo.Context(surf)
    v4_vtest(ctx, t); v4_hook(ctx, t); v4_chips(ctx, t); v4_hold(ctx, t)
    return np.ndarray((H, W, 4), np.uint8, surf.get_data()).copy()


_DOTS = [((i * 197 + 61) % 1080, (i * 331) % 1920, 3 + (i * 7) % 7, 14 + (i * 13) % 30, i) for i in range(34)]


def v4_bg(bg, t):
    """Depth: soft light dots drift up behind everything (cheap: 34 small circles on a copy of the background)."""
    img = bg.copy(); pal = (GREEN, MAG, CYAN, YEL, PURP)
    for (x, y, r, sp, i) in _DOTS:
        yy = int((y - t * sp) % (H + 40)) - 20; xx = int(x + 22 * math.sin(t * 0.5 + i))
        c = pal[i % 5]; k = 0.16 + 0.1 * math.sin(t * 1.3 + i * 1.7)
        cv2.circle(img, (xx, yy), r, (int(c[2] * 255 * k), int(c[1] * 255 * k), int(c[0] * 255 * k)), -1, cv2.LINE_AA)
    return img


def build_story(T, order=None):
    """Returns scenes [(t0, t1, fn, transition)] with every event time from the narration."""
    S = []

    # Scene 1+2: the stage. Alone and shrinking, then the crowd arrives and Mo roars.
    def stage(ctx, t, cam):
        solo = T.slots.get('l02') == T.slots.get('l01')   # daily stories: only the hook is on the stage (3 to 4 s)
        tw = T.w('l01', 'whisper'); tc = T.w('l02', 'crowd'); tr = T.w('l02', 'roar'); ts = T.w('l02', 'suddenly')
        if solo: tc = tr = ts = 1e9
        crowd_in = [tc + 0.12 * i for i in range(6)]
        flick = 0.25 * (math.sin(t * 23) > 0.6) * (t < tc)
        O = OPEN if solo else dict(OPEN, set='stage', x=520, pose='nervous', face='nervous', light=YEL, zoom=0.0)
        if O['set'] == 'stage':
            spotlight(ctx, O['x'] + 20, 1.0, flick); stage_floor(ctx, t); audience(ctx, t)
        else:
            {'window': set_window, 'sunrise': set_sunrise, 'city': set_city, 'doorway': set_doorway}[O['set']](ctx, t, O['x'], O['light'])
            open_ground(ctx, t, O['light'], O['set'] != 'sunrise')
        tip = mic(ctx, O['x'] + 90, t, prog(t, 0.0, 0.9)) if O['set'] == 'stage' else None
        # crowd behind
        cols = [GREEN, CYAN, ORNG, MAG, YEL, PURP]
        xs = [150, 300, 780, 930, 450, 640]
        for i in range(6):
            pp = prog(t, crowd_in[i], 0.45)
            if pp > 0:
                splat(ctx, xs[i], 1300, 95, cols[i], pp, 10 + i, 0.25)
                buddy(ctx, xs[i], 1440, 1.05 if i < 4 else 0.85, cols[i], t, i, 'happy', 'up' if t > tr else 'wave', pp)
        nervous = t < ts
        roaring = tr <= t < tr + 1.6
        pose = 'nervous' if nervous else ('roar' if t >= tr - 0.15 else 'proud')
        face = 'nervous' if nervous else ('roar' if roaring else 'proud')
        if solo: pose, face, nervous = O['pose'], O['face'], O['face'] == 'nervous'
        shrink = 1.0 - 0.22 * smooth(prog(t, T.w('l01', 'shrinks'), 0.7)) * (1 - smooth(prog(t, ts, 0.5)))
        mo(ctx, O['x'], 1460, 1.25 * shrink + 0.18 * smooth(prog(t, ts, 0.5)), POSES[pose] if True else None, face, GREEN, t,
           talk=0.0, look=0.4 if nervous else 0.0, shake=0.6 if nervous else 0.0)
        if TOPIC['icon'] and V4['on'] and solo:   # look v4: the topic object is big and alive in frame 1, rays bursting behind it
            bxc = 770 if O['x'] <= 520 else 310; kb = back(prog(t, -0.12, 0.4)); byc = 1130
            for j in range(14):
                an = j * math.tau / 14 + t * 0.5; r0 = 262 + 16 * math.sin(t * 5 + j); r1 = r0 + 130 * ease_out(prog(t, -0.05, 0.5)) * (0.6 + 0.4 * math.sin(t * 3 + j * 2))
                stroke(ctx, [(bxc + math.cos(an) * r0, byc + math.sin(an) * r0), (bxc + math.cos(an) * r1, byc + math.sin(an) * r1)], O['light'], 8, 0.55)
            splat(ctx, bxc, byc, 300, MAG, 1.0, 77, 0.22)
            disc(ctx, bxc, byc, 235 * kb, (0.1, 0.08, 0.24), 0.96); stroke(ctx, circle_pts(bxc, byc, 235 * kb, 48), WHITE, 9, 0.95)
            draw_icon(ctx, TOPIC['icon'], bxc, byc, 1.0 * kb * (1 + 0.05 * math.sin(t * 6)), 1.0, t)
        elif TOPIC['icon']:   # daily stories: a thought bubble with the story's topic object pops up beside Mo
            pb = prog(t, T.start['l01'] + 0.15, 0.35)
            if pb > 0:
                k = back(pb)   # dark thought bubble with a white rim, so the neon icon reads clearly
                bxc = 790 if O['x'] <= 520 else 290; sgn = 1 if bxc > O['x'] else -1   # the bubble sits on Mo's open side
                disc(ctx, bxc, 820, 135 * k, (0.12, 0.1, 0.26), 0.95); stroke(ctx, circle_pts(bxc, 820, 135 * k, 40), WHITE, 7, pb)
                for j, (bx, by, br) in enumerate(((bxc - 110 * sgn, 965, 18), (bxc - 140 * sgn, 1015, 11))):
                    disc(ctx, bx, by, br * k, (0.12, 0.1, 0.26), 0.95); stroke(ctx, circle_pts(bx, by, br * k, 16), WHITE, 5, pb)
                tip2 = draw_icon(ctx, TOPIC['icon'], bxc, 820, 0.62 * k, prog(t, T.start['l01'] + 0.25, 0.8), t)
                if tip2 is not None and t < T.start['l01'] + 1.3: pen_tip(ctx, tip2, YEL)
        # tiny whisper bubble with three little dots
        pw = prog(t, tw - 0.2, 0.35) * (1 - prog(t, tc, 0.3)) * (0 if TOPIC['icon'] else 1)
        if pw > 0:
            bubble(ctx, 760, 780, 60, WHITE, pw)
            for k in range(3): disc(ctx, 735 + k * 25, 780, 6 * back(pw), INK)
        if t >= tr - 0.1:
            waves(ctx, 520, 760, t, 4, YEL, 1.4)
            waves(ctx, 520, 760, t + 0.7, 3, MAG, 1.1)
        if t < 0.9 and tip is not None: pen_tip(ctx, tip, YEL)
        cam['punch'] = [(tc, 0.06), (tr, 0.12)] if not solo else [(T.start['l01'] + 0.5, 0.06)]
        if V4['on'] and solo: cam['punch'] = [(-0.05, 0.2), (V4['strike'], 0.1)]; cam['shake'] = [(V4['strike'] + 0.16, 0.7)]
        if solo and O['zoom']: cam['punch'] = [(0.0, O['zoom'])] + cam['punch']   # some openings start close and settle back; cam['shake'] = [(tr, 0.9)] if not solo else []

    # Topic scene (daily stories): the story's object drawn big by the light pen, alive; Mo reaches for it, then the
    # twist lands (shock, then a grin) with a punch-in and rings.
    def topic(ctx, t, cam):
        t0 = T.vis['lt']; st = T.line_starts('lt'); tw2 = st[-1] if len(st) > 1 else T.w('lt', 'actually')
        pd = prog(t, t0, 1.0)
        if pd >= 1: splat(ctx, 560, 800, 330, MAG, prog(t, t0 + 1.0, 0.35), 91, 0.16)
        tip = draw_icon(ctx, TOPIC['icon'] or 'bulb', 560, 800, 1.75 + 0.15 * back(prog(t, tw2, 0.35)) * (1 - prog(t, tw2 + 0.6, 0.6)), pd, t)
        if t >= tw2:
            for i in range(3): waves(ctx, 560, 800, t + i * 0.3, 1, YEL, 1.3)
        reach = smooth(prog(t, t0 + 0.6, 0.6))
        face = 'calm' if t < tw2 - 0.1 else ('shock' if t < tw2 + 0.9 else 'happy')
        pose = 'reach' if t < tw2 - 0.1 else ('cheer' if t >= tw2 + 0.9 else 'roar')
        mo(ctx, 250 + 30 * reach, 1500, 1.05, POSES[pose], face, GREEN, t, look=0.7)
        if tip is not None and t < t0 + 1.2: pen_tip(ctx, tip, MAG)
        cam['punch'] = [(t0 + 1.0, 0.05), (tw2, 0.12)]; cam['shake'] = [(tw2, 0.5)]
        if tw2 - t0 > 3.2: cam['punch'].insert(1, ((t0 + tw2) / 2, 0.07))   # v3.2: a long topic line gets a middle beat

    # Scene 3: 1965, a sketch of Zajonc's idea: a clipboard + magnifier that bounces.
    def lab65(ctx, t, cam):
        t0 = T.vis['l03']; tz = T.w('l03', 'zajonc'); tw = T.w('l03', 'why')
        clip = [(300, 560), (780, 560), (780, 1180), (300, 1180), (300, 560)]
        tip = stroke(ctx, clip, YEL, 10, 1, prog(t, t0, 0.9))
        if prog(t, t0, 0.9) >= 1:
            splat(ctx, 540, 870, 330, YEL, prog(t, t0 + 0.9, 0.35), 21, 0.18)
            fill_poly(ctx, clip, (0.12, 0.1, 0.24), 0.9); stroke(ctx, clip, YEL, 10)
            fill_poly(ctx, [(450, 530), (630, 530), (630, 590), (450, 590)], (0.6, 0.6, 0.7))
            # a tiny chart of the idea: the same task, alone (short bar) vs watched (tall bar, with an eye)
            stroke(ctx, [(360, 1100), (720, 1100)], WHITE, 6, 0.9, prog(t, t0 + 0.95, 0.25))
            ga = ease_out(prog(t, t0 + 1.2, 0.5)); gw = ease_out(prog(t, tz - 0.1, 0.7))
            if ga > 0:
                fill_poly(ctx, [(395, 1100), (505, 1100), (505, 1100 - 190 * ga), (395, 1100 - 190 * ga)], CYAN, 0.85)
                mo_tiny = circle_pts(450, 1100 - 190 * ga - 40, 22, 20); stroke(ctx, mo_tiny, WHITE, 5)
            if gw > 0:
                fill_poly(ctx, [(575, 1100), (685, 1100), (685, 1100 - 400 * gw), (575, 1100 - 400 * gw)], GREEN, 0.9)
                eye_drawing(ctx, 630, 1100 - 400 * gw - 55, 42, t, 1.0, 1.3)
                if gw >= 1:
                    for k in range(3): stroke(ctx, [(700 + k * 14, 690 - k * 18), (720 + k * 14, 670 - k * 18)], YEL, 6)
        # big year stamp
        ps = prog(t, t0 + 0.05, 0.4); yr = T.year('l03')
        if ps > 0 and yr:
            ctx.save(); ctx.translate(820, 470); ctx.rotate(-0.18); k = back(ps); ctx.scale(k, k)
            text(ctx, yr, 0, 30, 118, MAG); ctx.restore()
        # magnifier swoops in on 'why'
        pm = prog(t, tw - 0.3, 0.45)
        if pm > 0:
            mx = 900 - 280 * ease_out(pm); my = 1250 - 330 * ease_out(pm) + math.sin(t * 4) * 10
            ring = circle_pts(mx, my, 110, 40)
            stroke(ctx, [(mx + 78, my + 78), (mx + 210, my + 210)], ORNG, 30); stroke(ctx, ring, ORNG, 14)
            disc(ctx, mx, my, 100, CYAN, 0.18)
        # Mo peeks in from the side, thinking, on 'Zajonc'
        pz = prog(t, tz - 0.2, 0.4)
        if pz > 0:
            mo(ctx, 180 - 80 * (1 - ease_out(pz)), 1560, 0.95, POSES['point'], 'happy', GREEN, t, look=0.8)
        if t < t0 + 2.2: pen_tip(ctx, tip, YEL)
        cam['punch'] = [(t0 + 0.05, 0.08), (tw, 0.07)]

    # Scene 4: watched -> faster. Mo runs on a track, eyes pop open around him, speed lines, a speed dial.
    def watched(ctx, t, cam):
        t0 = T.vis['l04']; tw = T.w('l04', 'watching'); tf = T.w('l04', 'faster'); tk = T.w('l04', 'know')
        stroke(ctx, [(40, 1480), (1040, 1480)], PURP, 9, 1, prog(t, t0, 0.5))
        for k in range(12):
            x = ((k * 110 - t * (220 + 900 * smooth(prog(t, tf, 0.6)))) % 1210) - 60
            stroke(ctx, [(x, 1520), (x + 50, 1520)], PURP, 6, 0.6)
        fast = smooth(prog(t, tf, 0.5))
        pose = 'run' if (t * (5 + 7 * fast)) % 2 < 1 else 'run2'
        mo(ctx, 400 + 40 * fast, 1480, 1.1, POSES[pose], 'happy' if t > tw else 'calm', GREEN, t)
        if fast > 0:
            for k in range(6):
                y = 1060 + k * 70; l = 120 + 80 * math.sin(k * 2 + t * 9)
                stroke(ctx, [(220 - l * fast, y), (220, y)], WHITE, 6, 0.7 * fast)
        eyes = [(200, 420, 0.0), (540, 330, 0.12), (880, 420, 0.24), (330, 650, 0.36), (760, 650, 0.48)]
        tip = None
        for i, (x, y, d) in enumerate(eyes):
            pe = prog(t, tw - 0.15 + d, 0.35)
            if pe > 0:
                if pe >= 1: splat(ctx, x, y, 95, CYAN, prog(t, tw - 0.15 + d + 0.35, 0.3), 30 + i, 0.16)
                tip = eye_drawing(ctx, x, y, 80, t, pe, i) or tip
        pd = prog(t, tf - 0.1, 0.5)
        if pd > 0:
            meter(ctx, 820, 1060, 140, 0.15 + 0.8 * smooth(prog(t, tf + 0.3, 1.0)), YEL, pd, RED)
        if tip is not None and t < tw + 0.9: pen_tip(ctx, tip, CYAN)
        cam['punch'] = [(tw, 0.07), (tf, 0.09), (tk, 0.05)]; cam['shake'] = [(tf + 0.3, 0.35)]

    # Scene 5: inside the head: the brain shifts into a higher gear.
    def gearup(ctx, t, cam):
        t0 = T.vis['l05']; tb = T.w('l05', 'brain'); tg = T.w('l05', 'gear'); th = T.w('l05', 'higher')
        tip, pts = brain(ctx, 540, 820, 1.55, prog(t, t0, 0.9))
        if prog(t, t0, 0.9) >= 1: splat(ctx, 540, 820, 380, MAG, prog(t, t0 + 0.9, 0.3), 41, 0.12)
        spd = 1.5 + 9 * smooth(prog(t, tg - 0.1, 0.5))
        pg = prog(t, tb, 0.5)
        if pg > 0:
            tip = gear(ctx, 470, 820, 120, t * spd, YEL, pg) or tip
            tip = gear(ctx, 655, 720, 78, -t * spd * 1.54 + 0.3, CYAN, prog(t, tb + 0.25, 0.45)) or tip
            gear(ctx, 650, 950, 62, -t * spd * 1.9, GREEN, prog(t, tb + 0.45, 0.4))
        # gear shifter
        ps = prog(t, th - 0.25, 0.4)
        if ps > 0:
            base = (540, 1330)
            stroke(ctx, [(380, 1330), (700, 1330)], PURP, 12, 1, ps)
            k = smooth(prog(t, tg - 0.05, 0.25)); kx = base[0] - 90 + 180 * k
            stroke(ctx, [(kx, 1330), (kx + 10, 1180)], (0.75, 0.75, 0.85), 14, 1, ps)
            disc(ctx, kx + 10, 1170, 34 * back(ps), RED)
            if t > tg:
                for i in range(3): waves(ctx, kx + 10, 1170, t + i * 0.3, 1, YEL, 0.6)
        if t < tb + 0.9: pen_tip(ctx, tip, MAG)
        cam['punch'] = [(tb, 0.06), (tg, 0.13)]; cam['shake'] = [(tg, 0.6)]

    # Scene 6+7: 2006, a brain scanner. Mo slides in, a lightning bolt threatens; first alone and trembling,
    # then a partner's hand reaches in and holds his.
    def scanner(ctx, t, cam):
        t0 = T.vis['l06']; ts = T.w('l06', 'scanned'); tst = T.w('l06', 'stress')
        tk = T.w('l07', 'shock'); ta = T.w('l07', 'alone'); th = T.w('l07', 'holding'); thd = T.w('l07', 'hand')
        ps = prog(t, t0, 0.4)
        yr = T.year('l06', 'l07')
        if ps > 0 and yr:
            ctx.save(); ctx.translate(830, 420); ctx.rotate(0.15); k = back(ps); ctx.scale(k, k); text(ctx, yr, 0, 30, 118, CYAN); ctx.restore()
        ring = circle_pts(540, 900, 300, 60)
        tip = stroke(ctx, ring, CYAN, 22, 1, prog(t, t0, 0.6))
        # a scan beam already sweeping inside the ring as the page lands
        a_ = t * 3.2
        stroke(ctx, [(540, 900), (540 + 285 * math.cos(a_), 900 + 285 * math.sin(a_))], CYAN, 6, 0.55 * prog(t, t0, 0.3))
        if prog(t, t0, 0.6) >= 1:
            splat(ctx, 540, 900, 360, CYAN, prog(t, t0 + 1.1, 0.3), 51, 0.12)
            disc(ctx, 540, 900, 300, (0.1, 0.09, 0.2), 0.95); stroke(ctx, ring, CYAN, 22)
            for j in range(6):   # beam with a fading trail
                aj = a_ - j * 0.09
                stroke(ctx, [(540, 900), (540 + 285 * math.cos(aj), 900 + 285 * math.sin(aj))], CYAN, 6, 0.6 * (1 - j / 6))
            for i in range(6):
                a = t * 2.4 + i
                disc(ctx, 540 + 260 * math.cos(a), 900 + 260 * math.sin(a), 9, WHITE, 0.8)
        # bed sliding in with Mo lying on it (drawn as a sideways Mo)
        slide = ease_out(prog(t, t0 + 0.15, 1.4))   # the bed is already sliding in as the page lands
        bx = 1400 - 860 * slide
        stroke(ctx, [(bx - 330, 1080), (bx + 330, 1080)], (0.7, 0.7, 0.8), 18, 1)
        ctx.save(); ctx.translate(bx + 255, 1006); ctx.rotate(-math.pi / 2)
        alone = tk - 0.2 <= t < thd
        held = t >= thd
        mood = 'worried' if alone else ('calm' if held else 'happy')
        lp = dict(POSES['lie'])
        scared = smooth(prog(t, tk - 0.2, 0.3)) * (1 - smooth(prog(t, thd, 0.5)))
        lp['ll'] -= 42 * scared; lp['lk'] += 84 * scared; lp['rl'] += 40 * scared; lp['rk'] -= 82 * scared   # both knees pulled up when scared
        lp['la'] -= 10 * scared
        if not alone: lp['rk'] -= 12 * max(0.0, math.sin(t * 5.0))                                               # relaxed foot tap
        mo(ctx, 0, 0, 1.22, lp, mood, GREEN, t, shake=0.55 if alone else 0.0, look=0.5 if alone else 0.0)
        ctx.restore()
        # brain scan glow above the ring: red when alone, cool when held
        if t > tst - 0.1:
            hot = smooth(prog(t, tk - 0.2, 0.4)) * (1 - smooth(prog(t, thd, 0.6)))
            col = (CYAN[0] + (RED[0] - CYAN[0]) * hot, CYAN[1] + (RED[1] - CYAN[1]) * hot, CYAN[2] + (RED[2] - CYAN[2]) * hot)
            tp, pts = brain(ctx, 540, 440, 0.55, prog(t, tst - 0.1, 0.5), col)
            tip = tp or tip
            if hot > 0.3:
                for i in range(3): waves(ctx, 540, 440, t + i * 0.25, 1, RED, 0.7)
        # the lightning bolt hovering over the scanner
        pb = prog(t, tk - 0.25, 0.35)
        if pb > 0:
            jit = math.sin(t * 40) * 6 if t < thd else 0
            bolt(ctx, 880 + jit, 600, 0.9 * back(pb) * (1 - 0.45 * smooth(prog(t, thd, 0.6))), YEL, 1.0, 1 - 0.5 * smooth(prog(t, thd, 0.6)))
        # alone: a small lonely circle around Mo's head; then a partner's hand reaches in
        ph = prog(t, th - 0.1, 0.55)
        if ph > 0:
            hand(ctx, 540 - 300 + 120 * ease_out(ph), 1180 - 60 * ease_out(ph), 0.9, -0.35, MAG)
        if t > thd:
            for k in range(3):
                r = (t - thd) * 260 + k * 70
                if r < 400: ctx.arc(330, 1120, r, 0, 2 * math.pi); rgba(ctx, MAG, clamp(1 - r / 400) * 0.7); ctx.set_line_width(6); ctx.stroke()
        if t < t0 + 1.3: pen_tip(ctx, tip, CYAN)
        cam['punch'] = [(t0, 0.06), (tk, 0.1), (thd, 0.12)]; cam['shake'] = [(tk, 0.5)]
        cam['hold'] = [(t0 + 0.3, tk - 0.5, 1.1, 540, 1000), (tk - 0.2, thd + 0.9, 1.18, 520, 650)]   # slow drift, then push in   # push in on Mo while he waits for the shock

    # Scene 8: the brain's alarm goes quieter: a siren on top of a brain, a big volume knob turned down.
    def alarm(ctx, t, cam):
        t0 = T.vis['l08']; ta = T.w('l08', 'alarm'); tq = T.w('l08', 'quieter'); thd = T.w('l08', 'hand')
        down = smooth(prog(t, tq - 0.15, 0.8))
        tip, pts = brain(ctx, 540, 1060, 1.25, prog(t, t0, 0.7), MAG)
        # siren
        pa = prog(t, t0 + 0.25, 0.4)
        if pa > 0:
            k = back(pa); s = (1 - 0.45 * down)
            ctx.save(); ctx.translate(540, 760); ctx.scale(k * s, k * s)
            col = (RED[0] * (1 - down) + CYAN[0] * down, RED[1] * (1 - down) + CYAN[1] * down, RED[2] * (1 - down) + CYAN[2] * down)
            dome = circle_pts(0, 0, 120, 30, math.pi, 120)[:16]
            fill_poly(ctx, dome + [(120, 0)], col, 0.9); stroke(ctx, dome, INK, 10)
            fill_poly(ctx, [(-150, 0), (150, 0), (150, 40), (-150, 40)], (0.5, 0.5, 0.62))
            on = (t * 6) % 1 < 0.5 and down < 0.8
            if on:
                for sx in (-1, 1):
                    fill_poly(ctx, [(0, -40), (sx * 520, -260), (sx * 520, 140)], col, 0.18 * (1 - down))
            ctx.restore()
            if down < 0.85:
                waves(ctx, 540, 720, t, 3, RED, 1.5 * (1 - down))
        # volume knob
        pk = prog(t, ta - 0.1, 0.4)
        if pk > 0:
            k = back(pk); ctx.save(); ctx.translate(820, 1500); ctx.scale(k, k)
            disc(ctx, 0, 0, 120, INK); disc(ctx, 0, 0, 108, (0.3, 0.28, 0.45)); disc(ctx, 0, 0, 80, PURP)
            a = math.radians(130 - 220 * down)
            stroke(ctx, [(0, 0), (70 * math.cos(-a), 70 * math.sin(-a))], WHITE, 12)
            for i in range(9):
                b = math.radians(130 - 220 * i / 8)
                disc(ctx, 140 * math.cos(-b), 140 * math.sin(-b), 9 if i / 8 <= 1 - down else 5, YEL if i / 8 <= 1 - down else (0.4, 0.4, 0.5))
            ctx.restore()
            # the holding hands, small, beside the knob
            hand(ctx, 400, 1500, 0.6, 0.12, MAG); hand(ctx, 440, 1530, 0.6, math.pi - 0.12, GREEN)
            hb = 1 + 0.15 * max(0, math.sin(t * 7))
            ctx.save(); ctx.translate(420, 1400); ctx.scale(hb, hb)
            fill_poly(ctx, [(0, 30), (-50, -10), (-50, -40), (-25, -55), (0, -35), (25, -55), (50, -40), (50, -10)], MAG, 0.9); ctx.restore()
        if t < t0 + 0.8: pen_tip(ctx, tip, MAG)
        cam['punch'] = [(ta, 0.08), (tq, 0.06)]

    # Scene 9: fear got smaller when it was shared: one huge storm cloud over Mo splits into 5 small ones.
    def storm(ctx, t, cam):
        t0 = T.vis['l09']; tsm = T.w('l09', 'smaller'); tsh = T.w('l09', 'shared')
        split = smooth(prog(t, tsh - 0.1, 0.6))
        xs = [140, 330, 540, 750, 940]; cols = [CYAN, ORNG, GREEN, MAG, YEL]
        for i, x in enumerate(xs):
            if i == 2:
                mo(ctx, x, 1560, 0.95, POSES['nervous' if split < 0.5 else 'cheer'], 'worried' if split < 0.5 else 'happy', GREEN, t, shake=0.8 * (1 - split))
            else:
                pb = prog(t, tsh - 0.1 + abs(i - 2) * 0.08, 0.4)
                if pb > 0:
                    splat(ctx, x, 1400, 80, cols[i], pb, 60 + i, 0.2); buddy(ctx, x, 1560, 0.85, cols[i], t, i, 'happy', 'up', pb)
        big = 1.0 - 0.15 * smooth(prog(t, tsm, 0.5))
        if split < 1:
            a = 1 - split
            # lightning strikes hit the ground beside Mo, with a sky flash and sparks
            for k, (ts_, sx) in enumerate(((t0 + 0.55, 330), (t0 + 1.05, 760), (t0 + 1.6, 420), (tsm + 0.15, 690))):
                q = t - ts_
                if 0 <= q < 0.45:
                    fade = 1 - q / 0.45
                    fill_poly(ctx, [(0, 0), (W, 0), (W, H), (0, H)], (0.75, 0.8, 1), 0.16 * fade * a)
                    zz = [(540 + (sx - 540) * 0.3, 700)] + [(540 + (sx - 540) * (0.3 + 0.7 * j / 5) + (25 if j % 2 else -25), 700 + j * 170) for j in range(1, 6)]
                    stroke(ctx, zz, WHITE, 14, fade * a); stroke(ctx, zz, YEL, 7, fade * a)
                    splat(ctx, zz[-1][0], 1560, 70, YEL, clamp(q / 0.2), 80 + k, 0.4 * fade * a)
            # heavy rain across the whole frame, splashing on the floor
            for k in range(26):
                x = (k * 83 + 37) % W; sp = 900 + (k % 5) * 90
                yy = 600 + ((t * sp + k * 151) % 960)
                stroke(ctx, [(x + 8, yy), (x, yy + 40)], CYAN, 4, 0.55 * a)
                if (t * sp + k * 151) % 960 > 900:
                    ctx.new_path(); ctx.arc(x, 1556, 16, math.pi, 2 * math.pi); rgba(ctx, CYAN, 0.6 * a); ctx.set_line_width(4); ctx.stroke()
            # wind streaks
            for k in range(4):
                wx = ((t * 900 + k * 320) % 1500) - 200; wy = 1150 + k * 80
                stroke(ctx, [(wx, wy), (wx + 120, wy - 10), (wx + 170, wy + 8)], WHITE, 4, 0.35 * a)
            cloud(ctx, 540, 560, 2.2 * big, PURP, a, prog(t, t0, 0.6))
            for k in range(5):
                x = 380 + k * 80; y0 = 700
                for j in range(3):
                    yy = y0 + ((t * 700 + j * 120 + k * 40) % 420)
                    stroke(ctx, [(x, yy), (x - 8, yy + 34)], CYAN, 5, 0.7 * a)
            if prog(t, t0 + 0.3, 0.3) > 0: bolt(ctx, 560, 820, 0.8 * big, YEL, 1.0, a)
        if split > 0.12:
            for i, x in enumerate(xs):
                cx = 540 + (x - 540) * split; cy = 560 + 460 * split
                cloud(ctx, cx, cy, 0.42, cols[i], split)
        cam['punch'] = [(t0, 0.05), (tsh, 0.12)]; cam['shake'] = [(t0 + 0.4, 0.3)]

    # Scene 10+11: back on the stage. Light threads connect the crowd to Mo; he steps to the mic and roars; the
    # crowd links arms. Ending melts back into frame 1 (alone, spotlight, nervous).
    def finale(ctx, t, cam):
        t0 = T.vis['l10']; tc = T.w('l10', 'courage'); ty = T.w('l10', 'yours'); tn = T.start['l11']
        tsp = T.w('l11', 'speak'); tb = T.w('l11', 'bring'); tp = T.w('l11', 'people'); tend = T.end_voice
        melt = smooth(prog(t, tend - 0.2, 1.4))   # crowd fades out, Mo becomes nervous again (loop to frame 1)
        spotlight(ctx, 540, 1.0)
        stage_floor(ctx, t)
        audience(ctx, t)
        mic(ctx, 610, t, 1.0)
        cols = [GREEN, CYAN, ORNG, MAG, YEL, PURP]; xs = [150, 300, 780, 930, 450, 640]
        for i in range(6):
            buddy(ctx, xs[i], 1440, 1.05 if i < 4 else 0.85, cols[i], t, i, 'happy', 'up' if t > tb else 'wave', 1 - melt)
        # threads of light from each friend to Mo's chest
        pth = prog(t, tc - 0.2, 0.7) * (1 - melt)
        if pth > 0:
            for i in range(6):
                y0 = 1320 if i < 4 else 1340
                c = ((xs[i] + 520) / 2, 900 - 60 * abs(i - 2.5))
                pts = [((1 - u) ** 2 * xs[i] + 2 * (1 - u) * u * c[0] + u * u * 520, (1 - u) ** 2 * (y0 - 40) + 2 * (1 - u) * u * c[1] + u * u * 1180) for u in np.linspace(0, 1, 24)]
                stroke(ctx, pts, cols[i], 6, 0.85 * (1 - melt), pth)
            hb = 1 + 0.12 * max(0, math.sin(t * 7))
            ctx.save(); ctx.translate(520, 1180); ctx.scale(hb * back(pth), hb * back(pth))
            heart = [(0, 30), (-50, -10), (-50, -40), (-25, -55), (0, -35), (25, -55), (50, -40), (50, -10)]
            fill_poly(ctx, heart, MAG, 0.95); ctx.restore()
        if melt > 0.5:
            pose, face = 'nervous', 'nervous'
        elif t >= tsp - 0.1:
            pose, face = ('roar', 'roar') if t >= tp - 0.1 else ('point', 'proud')
        else:
            pose, face = 'proud', 'happy'
        mo(ctx, 520, 1460, 1.25 + 0.18 * (1 - melt), POSES[pose], face, GREEN, t, look=-0.6 if t < tc else 0, shake=0.6 * melt)
        if tp - 0.1 <= t < tend:
            waves(ctx, 520, 760, t, 4, YEL, 1.4); waves(ctx, 520, 760, t + 0.7, 3, MAG, 1.1)
        if TOPIC['icon']:   # v3.2: the story's object returns above the crowd, so the long last line has a new beat
            ti = t0 + 0.45 * max(0.5, tend - t0)
            pi_ = prog(t, ti, 0.9) * (1 - melt)
            if pi_ > 0:
                if pi_ >= 1: splat(ctx, 540, 540, 210, YEL, prog(t, ti + 0.9, 0.35), 97, 0.14)
                tipf = draw_icon(ctx, TOPIC['icon'], 540, 540, 0.95, min(1.0, prog(t, ti, 0.9)), t)
                if tipf is not None and t < ti + 1.0: pen_tip(ctx, tipf, YEL)
        cam['punch'] = [(tc, 0.06), (tsp, 0.06), (tp, 0.14)]; cam['shake'] = [(tp, 1.0)]

    for fn, col in ((lab65, YEL), (watched, PURP), (gearup, MAG), (scanner, CYAN), (alarm, MAG), (storm, PURP)): fn.floor = col

    # ACT SCENES (2026-12-20): one scene per middle sentence, drawn from the objects that sentence names (plan.py acts_on).
    MOODS = (r'fear|sad|bad|worr|pain|shame|embarrass|guilt|lonel|hurt|cry|anger|dark|wrong|less|worse|never|nobody|stress', 'nervous', 'nervous'), \
            (r'more|best|happ|love|calm|better|gentl|soft|kind|smile|yes|win', 'cheer', 'happy')
    ACT_COLS = [YEL, CYAN, MAG, GREEN, ORNG, PURP]
    def make_act(a, n):
        slot = a['slot']; icons = a['icons'][:3]
        if KITS['on'] and not a.get('fraction'):
            k_ = kit_for(' '.join(T.text[l] for l in T.slots[slot]))
            if k_: a['kit'] = k_; KITS['used'].add(k_); print('MOTION KIT', k_, 'in scene', a['scene'], flush=True)
        place = a.get('place') or act_setting(' '.join(T.text[l] for l in T.slots[slot]))
        if place == 'room' and len(icons) > 1: icons = [ic for ic in icons if ic[0] != 'house'] or icons   # the room itself is drawn now
        fr = a.get('fraction')
        if fr: icons = icons[:2]
        # 2026-12-20 ICON HOLD LIMIT (owner rule, MindLore helper): no single object may sit unchanged on screen for more than
        # 2.5 s. Found on test mltest-creative-20261221-0047: one PEOPLE / STRANGER object held 4 s while the sentence ran on.
        # So a long sentence brings in the other objects it names (up to 6) on a beat of at most 2.4 s, and when it names no
        # more, the story's own object or a light bulb takes the next beat. Each new object replaces the oldest of 3 places.
        S_END = T.end(slot) + 0.4
        # 2026-12-20 (second pass, test mltest-creative-20261221-0054): the people object led 4 scenes in a row, and a fraction
        # scene (ALMOST NONE) held its one object 3.5 s. So a scene never leads with the object the scene before led with, and a
        # fraction scene's single place also takes a new object on the 2.4 s beat.
        if len(icons) > 1 and icons[0][0] == ICON_HOLD['lead']: icons = icons[1:] + icons[:1]
        if fr and len(icons) < 4:   # 2026-12-20 test -0131: a 12 s fraction scene with 2 objects held its eye 6.3 s; pad to 4 and rotate
            for fb in (pick_icon(' '.join(T.text[l] for l in T.slots[slot])), TOPIC['icon'], 'eye', 'bulb', 'star', 'heart'):
                if len(icons) >= 4: break
                if fb and fb not in [n_ for n_, _ in icons]: icons.append((fb, None))
        if not fr:
            have = [n_ for n_, _ in icons]
            more = [x for x in act_icons(' '.join(T.text[l] for l in T.slots[slot]), limit=6) if x[0] not in have]
            icons = icons + more
            for fb in (pick_icon(' '.join(T.text[l] for l in T.slots[slot])), TOPIC['icon'], 'bulb', 'star', 'eye', 'heart'):
                if len(icons) >= 6: break
                if fb and fb not in [n_ for n_, _ in icons]: icons.append((fb, None))
        shown = min(3, len(icons)) or 1
        if fr and len(icons) > 2: shown = 1; lay = [(640, 690, 1.2)]   # one place, objects take turns in it
        elif fr: lay = {1: [(640, 690, 1.2)], 2: [(400, 680, 1.0), (800, 740, 1.0)]}[len(icons)]
        else: lay = {1: [(600, 860, 1.7)], 2: [(330, 760, 1.2), (760, 920, 1.2)], 3: [(300, 700, 0.98), (780, 720, 0.98), (540, 1080, 0.98)]}[shown]
        # 2026-12-20 9 PM CT (series test mltest-creative-20261221-0237: ICON HOLD 3.40 s and 6.57 s): a long scene ran out of objects,
        # and the last one then sat still to the end. The object list now repeats (never the same object twice in a row) until
        # there is one for every 2.2 s of the scene, so a new object always arrives inside the 2.5 s limit.
        if icons and not (fr and len(icons) <= 2):
            need_ = int((S_END - T.vis[slot]) / 2.2) + 2
            base_ = list(icons); k_ = 0
            while len(icons) < need_ and len(base_) > 1 and k_ < 40:
                nxt = base_[k_ % len(base_)]; k_ += 1
                if nxt[0] != icons[-1][0]: icons.append((nxt[0], None))

        def beat_times(t0):
            """When each object arrives: on its word, never more than 2.4 s after the one before; only those that land in the scene."""
            out = []
            for i, (nm, w) in enumerate(icons):
                tw_ = T.w(slot, w) - 0.3 if w else 1e9
                ti = t0 + 0.35 if i == 0 else max(out[-1] + 0.5, min(tw_, out[-1] + 2.4))
                if i > 0 and ti > S_END - 0.6:
                    if S_END - out[-1] > 2.4: ti = out[-1] + (S_END - out[-1]) / 2   # still too long a stretch: split it (test -0059: 2.78 s)
                    else: break
                out.append(ti)
                if fr and len(out) >= len(icons): break
            return out
        # 2026-12-20 (series test -0153): the memory kit's picture sat still for about 6 s of a long sentence. A kit now plays
        # for KIT_RUN s; after that the sentence's objects take over on the usual 2.4 s beat, so nothing holds over 2.5 s.
        KIT_RUN = 3.4
        kit_off = T.vis[slot] + KIT_RUN if a.get('kit') and S_END - T.vis[slot] > KIT_RUN + 1.0 else None
        if True:   # ICON HOLD measure: the longest stretch with no new object arriving (a kit counts as moving while it plays)
            try:
                if a.get('kit') and not kit_off: raise StopIteration
                ts_ = ([kit_off] if kit_off else []) + beat_times(kit_off - 0.35 if kit_off else T.vis[slot]) + [S_END]   # 2026-12-20: the kit MOVES for its 3.4 s, so the hold is measured from when it stops (test -0247 reported 3.40 s = the kit's own run)
                if fr: ts_ = sorted(ts_ + [T.w(slot, fr[1].split()[0]) - 0.05])   # the share lighting up on its word is a new event (test -0123 measured 6.1 s without it)
                g_ = max(b_ - a_ for a_, b_ in zip(ts_, ts_[1:]))
                if g_ > ICON_HOLD['max'][0]: ICON_HOLD['max'] = (round(g_, 2), a['scene'])
            except Exception: pass
            ICON_HOLD['lead'] = icons[0][0] if icons else None
        def act(ctx, t, cam):
            t0 = T.vis[slot]; txt = ' '.join(T.text[l] for l in T.slots[slot]).lower()
            kit = a.get('kit') if KITS['on'] and not fr else None
            if kit and kit_off and t > kit_off + 0.3: kit = None
            if place and not kit:   # the place the sentence happens in, drawn faintly behind its objects (not behind a kit: it washed the mirror kit out, test mltest-creative-20261220-2231)
                ctx.push_group(); {'room': set_room, 'window': set_window, 'city': set_city, 'sunrise': set_sunrise,
                                   'doorway': set_doorway, 'stage': set_stage}[place](ctx, t, 150, ACT_COLS[n % len(ACT_COLS)])
                ctx.pop_group_to_source(); ctx.paint_with_alpha(0.5 * smooth(prog(t, t0 - 0.2, 0.5)))
            times = beat_times(kit_off - 0.35 if (kit_off and not kit) or (kit_off and t > kit_off) else t0)   # the first object is on screen from the first moment; the others on their words (beat <= 2.4 s)
            tip = None
            if kit and kit_off and t > kit_off:   # the kit fades out over 0.3 s as the objects come in
                ctx.push_group(); draw_kit(ctx, kit, t, t0); ctx.pop_group_to_source(); ctx.paint_with_alpha(max(0.0, 1 - (t - kit_off) / 0.3)); kit = None
            elif kit: draw_kit(ctx, kit, t, t0)
            vis_ = []   # (index, object, place) of the objects on screen now: object i sits in place i % 3 until object i+3 takes it
            for i in range(len(times) if not kit else 0):
                if t >= times[i] - 0.05 and not (i + shown < len(times) and t >= times[i + shown]): vis_.append(i)
            for i in vis_:
                (nm, w), (x, y, s) = icons[i], lay[i % shown]
                p = prog(t, times[i], 0.85)
                if p <= 0: continue
                if i > 0 and (i - 1) in vis_:   # a light thread links each new object to the one before it
                    x0, y0, s0 = lay[(i - 1) % shown]; q = prog(t, times[i] - 0.2, 0.4)
                    stroke(ctx, [(x0 + (x - x0) * 0.28, y0 + (y - y0) * 0.28), (x0 + (x - x0) * 0.72, y0 + (y - y0) * 0.72)], WHITE, 6, 0.55, q)
                k = back(min(1.0, p * 1.6)); col = ACT_COLS[(n + i) % len(ACT_COLS)]
                splat(ctx, x, y, 210 * s, col, min(1.0, p * 2), 31 + n * 7 + i, 0.2)
                disc(ctx, x, y, 175 * s * k, (0.1, 0.08, 0.24), 0.95); stroke(ctx, circle_pts(x, y, 175 * s * k, 44), WHITE, 7, min(1.0, p * 2))
                if nm == 'brain_ic':   # the full brain drawing reads better than the small icon
                    tp, _ = brain(ctx, x, y + 10 * s, 0.62 * s * k, min(1.0, p * 1.15))
                else: tp = draw_icon(ctx, nm, x, y, 0.95 * s * k, min(1.0, p * 1.15), t)
                if tp is not None and p < 1: tip = tp
                if prog(t, times[i] + 0.85, 0.2) > 0: waves(ctx, x, y - 175 * s, t + i, 1, col, 0.5)
            pose, face = 'point', 'happy'
            for rx, ps, fc in MOODS:
                if re.search(rx, txt): pose, face = ps, fc; break
            idea = re.search(r"\b((?:[a-z]+[ -]){0,2}(?:effect|bias|rule|law|paradox|illusion|fallacy|syndrome|principle))\b", txt)
            if idea and not fr:   # a named idea is the picture's caption, in big words, as it is said
                nm_ = idea.group(1).upper(); ti_ = T.w(slot, idea.group(1).split()[0]) - 0.1; pi_ = prog(t, ti_, 0.3)
                if pi_ > 0:
                    ctx.set_font_face(FONTFACE); fs_ = 92; ctx.set_font_size(fs_)
                    while ctx.text_extents(nm_)[4] > 700 and fs_ > 50: fs_ -= 4; ctx.set_font_size(fs_)
                    ctx.set_font_size(fs_ * back(pi_)); lw = ctx.text_extents(nm_)[4]; yl = lay[-1][1] + 175 * lay[-1][2] + 70
                    _rrect(ctx, 640 - lw / 2 - 36, yl, lw + 72, 128, 40); rgba(ctx, (0.06, 0.045, 0.15), 0.94); ctx.fill_preserve()
                    rgba(ctx, MAG, 1); ctx.set_line_width(7); ctx.stroke(); ctx.move_to(640 - lw / 2, yl + 64 + fs_ * 0.34); rgba(ctx, WHITE, 1); ctx.show_text(nm_)
            elif not fr and not kit:   # otherwise each object carries the word that called it
                for i in vis_:
                    (nm, w), (x, y, s) = icons[i], lay[i % shown]
                    pw_ = prog(t, times[i] + 0.5, 0.3)
                    if pw_ <= 0 or not w: continue
                    ctx.set_font_face(FONTFACE); ctx.set_font_size(58 * back(pw_)); wl = w.upper(); lw = ctx.text_extents(wl)[4]
                    yy = y + 175 * s + 30
                    _rrect(ctx, x - lw / 2 - 24, yy, lw + 48, 84, 28); rgba(ctx, (0.06, 0.045, 0.15), 0.92); ctx.fill()
                    ctx.move_to(x - lw / 2, yy + 62); rgba(ctx, ACT_COLS[(n + i) % len(ACT_COLS)], 1); ctx.show_text(wl)
            if fr:   # a share of people: 12 people, the stated share lights up (arms up) as the word is said
                f, word, lab = fr; tf = T.w(slot, word.split()[0]) - 0.15; k = int(round(12 * f)); pools = bool(re.search(r'spotlight|center|centre|own\b', txt))
                ps_ = prog(t, t0 + 0.2, 0.5)   # the crowd is there from the start; the share lights up on its word
                if ps_ > 0:
                    pl = prog(t, tf + 0.1, 0.25)
                    ctx.set_font_face(FONTFACE); fs_ = 96
                    ctx.set_font_size(fs_)
                    while ctx.text_extents(lab)[4] > 860 and fs_ > 50: fs_ -= 4; ctx.set_font_size(fs_)
                    if pl > 0 and not lab.endswith('%'):   # a percent is already the big number chip
                        ctx.set_font_size(fs_ * back(pl)); lw = ctx.text_extents(lab)[4]; cxl = 600
                        _rrect(ctx, cxl - lw / 2 - 36, 925, lw + 72, 128, 40); rgba(ctx, (0.06, 0.045, 0.15), 0.94 * min(1, pl * 2)); ctx.fill_preserve()
                        rgba(ctx, YEL, min(1, pl * 2)); ctx.set_line_width(7); ctx.stroke()
                        ctx.move_to(cxl - lw / 2, 989 + fs_ * 0.34); rgba(ctx, YEL, min(1, pl * 2)); ctx.show_text(lab)
                    for j in range(12):
                        row, colm = divmod(j, 6); x = 395 + colm * 104 + (52 if row else 0); feet = 1250 + row * 205
                        lit = j < k and t >= tf + 0.08 * j
                        if lit and pools:   # the sentence names a spotlight: every lit person stands in a pool of light of their own
                            stroke(ctx, _arc(x, feet + 4, 50, 0, 2 * math.pi, 20, 13), YEL, 6, 0.9); stroke(ctx, [(x - 30, feet - 230), (x - 48, feet)], YEL, 3, 0.4); stroke(ctx, [(x + 30, feet - 230), (x + 48, feet)], YEL, 3, 0.4)
                        if lit: buddy(ctx, x, feet, 0.58, ACT_COLS[j % len(ACT_COLS)], t, j, 'happy', 'wave' if pools else 'up', 1.0)
                        else:
                            g = (0.32, 0.3, 0.42); q = min(1.0, ps_ * 1.5)
                            stroke(ctx, circle_pts(x, feet - 150, 24, 18), g, 7, q); stroke(ctx, _arc(x, feet - 40, 48, math.pi, 2 * math.pi, 14), g, 8, q)
                            stroke(ctx, [(x - 48, feet - 40), (x + 48, feet - 40)], g, 6, q)
                    if k and tf <= t < tf + 0.9: cam.setdefault('punch', [])
                pose = 'point'
            if idea and not fr: pose = 'proud'   # arms in: the caption runs under the picture
            mx = 150 if len(icons) != 1 else 170
            if idea and not fr: mx = 125
            mo(ctx, mx if not fr else 135, 1500, 0.95 if not fr else 0.8, POSES[pose], face, GREEN, t, look=0.6)
            if re.search(r"\b(shirt|t-shirt|wearing|wore|hoodie|outfit)\b", txt):   # the shirt the sentence talks about is on Mo
                _s = 0.95 if not fr else 0.8; _x = mx if not fr else 135
                draw_icon(ctx, 'star', _x - 5, 1500 - 215 * _s, 0.17 * _s, smooth(prog(t, T.vis[slot] + 0.3, 0.6)), t)
            if tip is not None: pen_tip(ctx, tip, YEL)
            cam['punch'] = [(tm, 0.05) for tm in times]
        act.floor = ACT_COLS[n % len(ACT_COLS)]
        return act
    l = {k: v + 0.5 for k, v in T.vis.items()}   # drawings start 0.5 s before the cut, so a new page is never empty
    topic.floor = MAG
    fns = {'stage': stage, 'topic': topic, 'lab65': lab65, 'watched': watched, 'gearup': gearup, 'scanner': scanner, 'alarm': alarm,
           'storm': storm, 'finale': finale}
    for n, a in enumerate(ACTS):
        fns[a['scene']] = make_act(a, n); SCENE_SLOTS[a['scene']] = [a['slot']]
    order = [k for k in (order or DEFAULT_ORDER) if k in SCENE_SLOTS and all(x in T.slots for x in SCENE_SLOTS[k])]
    trs = ['flip', 'whip', 'dive']
    for i, k in enumerate(order):
        t0 = 0.0 if i == 0 else l[SCENE_SLOTS[k][0]]
        t1 = l[SCENE_SLOTS[order[i + 1]][0]] if i + 1 < len(order) else 999
        S.append((t0, t1, fns[k], None if i == 0 else trs[(i - 1) % 3]))
    return S


# ---------------- frame composition ----------------
FONTFACE = None


def background():
    y = np.linspace(0, 1, H)[:, None]
    top = np.array(BG0)[None, None, :]; bot = np.array(BG1)[None, None, :]
    img = top * (1 - y[..., None]) + bot * y[..., None]
    img = np.repeat(img, W, axis=1)
    yy, xx = np.mgrid[0:H, 0:W]
    vig = 1 - 0.55 * (((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.7)) ** 2)
    img *= np.clip(vig, 0.35, 1)[..., None]
    img = (img * 255).astype(np.uint8)
    for gy in range(60, H, 90):   # faint dot grid
        for gx in range(45, W, 90):
            cv2.circle(img, (gx, gy), 2, (60, 50, 90), -1, cv2.LINE_AA)
    return cv2.cvtColor(img, cv2.COLOR_RGB2BGR)


def floor(ctx, t, col=PURP):
    """Neon perspective floor that scrolls under every non-stage scene (fills the bottom, keeps things moving)."""
    hy = 1560
    stroke(ctx, [(0, hy), (W, hy)], col, 6, 0.9)
    for k in range(-8, 9):
        stroke(ctx, [(540 + k * 70, hy), (540 + k * 420, H + 40)], col, 3, 0.35)
    for k in range(7):
        q = ((k + (t * 0.9) % 1) / 7) ** 2
        y = hy + q * (H - hy + 60)
        stroke(ctx, [(0, y), (W, y)], col, 3, 0.15 + 0.4 * q)


def render_scene(fn, t, cam):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); ctx = cairo.Context(surf)
    if getattr(fn, 'floor', False): floor(ctx, t, fn.floor)
    PROP['on'] = fn.__name__ not in ('stage', 'topic', 'finale', 'scanner', 'act')   # scanner: Mo lies down, the badge would cover his face
    fn(ctx, t, cam)
    if TOPIC['icon'] and fn.__name__ in ('gearup', 'alarm'):   # v3.2: scenes without Mo still show the story's object
        bx, by = 870, 1290; k = 1 + 0.06 * math.sin(t * 4)
        disc(ctx, bx, by, 95 * k, (0.12, 0.1, 0.26), 0.92); stroke(ctx, circle_pts(bx, by, 95 * k, 36), WHITE, 6, 0.9)
        draw_icon(ctx, TOPIC['icon'], bx, by, 0.52 * k, 1.0, t)
    a = np.ndarray((H, W, 4), np.uint8, surf.get_data()).copy()
    return a   # BGRA premultiplied


def cam_transform(img, cam, t, glob):
    z = 1.0; dx = dy = 0.0
    for (t0, amt) in cam.get('punch', []):
        if t >= t0:
            k = t - t0; z += amt * math.exp(-k * 5.5) * min(1, k * 14)
    for (t0, amt) in cam.get('shake', []):
        if t >= t0:
            k = math.exp(-(t - t0) * 6) * amt
            dx += math.sin(t * 71) * 18 * k; dy += math.cos(t * 59) * 14 * k
    cx, cy = glob.get('cx', W / 2), glob.get('cy', H / 2)
    for (t0, t1, zz, hx, hy) in cam.get('hold', []):   # slow push-in toward a point, released smoothly
        k = smooth(prog(t, t0, 0.6)) * (1 - smooth(prog(t, t1, 0.5)))
        if k > 0: z *= 1 + (zz - 1) * k; cx += (hx - cx) * k; cy += (hy - cy) * k
    z *= glob.get('z', 1.0)
    M = np.float32([[z, 0, (1 - z) * cx + dx + glob.get('dx', 0)], [0, z, (1 - z) * cy + dy]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))


def over(bg, layer, glow=True):
    """Alpha-composite a premultiplied BGRA layer over a BGR image, with a soft neon glow."""
    out = bg
    if glow:
        small = cv2.resize(layer[..., :3], (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        g = cv2.resize(cv2.GaussianBlur(small, (0, 0), 7), (W, H), interpolation=cv2.INTER_LINEAR)
        out = cv2.add(bg, cv2.convertScaleAbs(g, alpha=0.8))
    a = layer[..., 3:4].astype(np.float32) / 255.0
    out = (out.astype(np.float32) * (1 - a) + layer[..., :3].astype(np.float32)).clip(0, 255).astype(np.uint8)
    return out


def chrome(title):
    """MINDLORE mark + short title pill, drawn once (premultiplied BGRA)."""
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); ctx = cairo.Context(surf)
    text(ctx, 'MINDLORE', 70, 105, 46, WHITE, 1, center=False)
    fs = 52
    ctx.set_font_face(FONTFACE); ctx.set_font_size(fs); e = ctx.text_extents(title)
    while e[2] + 80 > W - 100 and fs > 30:   # daily titles can be longer than the test's: shrink to fit
        fs -= 2; ctx.set_font_size(fs); e = ctx.text_extents(title)
    pw = e[2] + 80; x0 = (W - pw) / 2; y0 = 150
    ctx.new_path()
    r = 42
    ctx.arc(x0 + r, y0 + r, r, math.pi / 2, 3 * math.pi / 2); ctx.arc(x0 + pw - r, y0 + r, r, -math.pi / 2, math.pi / 2); ctx.close_path()
    rgba(ctx, (0.45, 0.3, 0.95)); ctx.fill_preserve(); rgba(ctx, MAG); ctx.set_line_width(5); ctx.stroke()
    text(ctx, title, W / 2, y0 + 42 + fs * 0.35, fs, WHITE)
    return np.ndarray((H, W, 4), np.uint8, surf.get_data()).copy()


# FRAME CHECK (2026-12-20, owner rule via the MindLore helper): no frame of a daily build may be near-empty. Measured on every 3rd
# frame at quarter size: the share of pixels that differ from the background by more than 28 of 255 (before the title chrome).
FRAME_MIN_SHARE = float(os.environ.get('ML_FRAME_MIN', '0.04'))
FRAME_CHECK = {'min': (1.0, 0.0), 'low': []}
ICON_HOLD = {'max': (0.0, ''), 'lead': None}   # longest stretch (s) with no new object in an object scene; the last scene's lead object


def main(voice_dir, out_mp4, cfg_path=None):
    global FONTFACE
    cfg = json.load(open(cfg_path or (BASE / 'lines.json')))
    FONTFACE = load_font(FONT)
    gaps = cfg.get('gaps') or [0.32, 0.5, 0.3, 0.45, 0.5, 0.25, 0.45, 0.45, 0.5, 0.35, 0.0]
    T = Timeline(voice_dir, cfg['lines'], gaps, cfg.get('slots'))
    tail = 2.3
    total = T.end_voice + tail
    TOPIC['icon'] = cfg.get('icon')
    ACTS[:] = cfg.get('acts') or []
    KITS.update(on=bool(cfg.get('kits')), used=set())   # D6 motion kits switch (plan.py)
    set_icon_skip((cfg.get('vtest') or {}).get('key'))
    global BG0, BG1
    if os.environ.get('ML_OPEN_VARY', '1') == '1':   # owner 2026-12-14: a different first picture in every video
        OPEN.update(choose_opening(cfg.get('title', ''))); BG0, BG1 = OPEN_PALETTES[OPEN['pal']]
        print('OPENING', json.dumps({k: OPEN[k] for k in ('set', 'x', 'pose', 'face', 'pal', 'zoom')}), flush=True)
    V4['on'] = cfg.get('look') == 'v4'
    scenes = build_story(T, cfg.get('order'))
    v4_setup(cfg, T, scenes)
    if V4['on'] and OPEN['x'] == 520: OPEN['x'] = 300   # v4: Mo stands to one side, the topic object fills the other
    LIPS['env'] = lip_env(voice_track(T, total), total)
    bg = background(); top = chrome(cfg['title'])
    n = int(total * FPS)
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', str(out_mp4) + '.video.mp4'], stdin=subprocess.PIPE)
    TR = 0.36
    events = []   # (time, kind) for sound
    for i, (t0, t1, fn, tr) in enumerate(scenes):
        if tr: events.append((t0, tr))
    stills = [float(x) for x in os.environ.get('ML_STILLS', '').split(',') if x]
    frames = [int(round(x * FPS)) for x in stills] if stills else range(n)
    for f in frames:
        t = f / FPS
        idx = max(i for i, s in enumerate(scenes) if s[0] <= t)
        t0, t1, fn, tr = scenes[idx]
        cam = {}; lay = render_scene(fn, t, cam)
        bgt = v4_bg(bg, t) if V4['on'] else bg
        glob = {'z': 1.014 + 0.012 * math.sin(t * 0.9), 'dx': 5 * math.sin(t * 0.6)} if V4['on'] else {}
        frame = over(bgt, cam_transform(lay, cam, t, glob))
        k = (t - t0) / TR
        if tr and k < 1 and idx > 0:
            pfn = scenes[idx - 1][2]; pcam = {}; play = render_scene(pfn, t, pcam)
            prev = over(bgt, cam_transform(play, pcam, t, glob))
            frame = transition(prev, frame, tr, smooth(k), bgt)
        # loop: the last 0.5 s blends toward frame 1
        if t > total - 0.5:
            cam0 = {}; f0 = over(v4_bg(bg, total) if V4['on'] else bg, cam_transform(render_scene(scenes[0][2], 0.0, cam0), cam0, 0.0, {'z': 1.014} if V4['on'] else {}))
            ov0 = v4_layer(0.0)
            if ov0 is not None: f0 = over(f0, ov0)
        ov = v4_layer(t)
        if ov is not None: frame = over(frame, ov)
        if t > total - 0.5:
            frame = cv2.addWeighted(frame, 1 - smooth((t - (total - 0.5)) / 0.5), f0, smooth((t - (total - 0.5)) / 0.5), 0)
        if f % 3 == 0 and t < total - 0.5:   # FRAME CHECK (2026-12-20): share of the picture that differs from the background
            sm_f = cv2.resize(frame, (W // 4, H // 4), interpolation=cv2.INTER_AREA).astype(np.int16)
            sm_b = cv2.resize(bgt, (W // 4, H // 4), interpolation=cv2.INTER_AREA).astype(np.int16)
            share = float(np.mean(np.max(np.abs(sm_f - sm_b), axis=2) > 28))
            if share < FRAME_CHECK['min'][0]: FRAME_CHECK['min'] = (share, round(t, 2))
            if share < FRAME_MIN_SHARE: FRAME_CHECK['low'].append(round(t, 2))
        frame = over(frame, top, glow=False)
        if stills:
            cv2.imwrite(f'{out_mp4}.still_{t:05.2f}.png', cv2.resize(frame, (W // 2, H // 2))); continue
        ff.stdin.write(frame.tobytes())
    ff.stdin.close(); ff.wait()
    if stills: print('stills done'); return
    audio = mix_audio(T, total, scenes, out_mp4)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(out_mp4) + '.video.mp4', '-i', audio, '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
                    '-shortest', str(out_mp4)], check=True)
    Path(str(out_mp4) + '.video.mp4').unlink()
    lo = FRAME_CHECK['low']
    print('FRAME CHECK min content %.1f%% at %ss | frames under %.0f%%: %d%s' % (100 * FRAME_CHECK['min'][0], FRAME_CHECK['min'][1], 100 * FRAME_MIN_SHARE, len(lo),
          (' at ' + ', '.join(str(x) for x in lo[:8])) if lo else ''), flush=True)
    if lo: print('FRAME CHECK FAIL: near-empty frames at', lo[:8], flush=True)
    print('ICON HOLD max %.2fs in %s%s' % (ICON_HOLD['max'][0], ICON_HOLD['max'][1], ' FAIL (over 2.5 s)' if ICON_HOLD['max'][0] > 2.5 else ''), flush=True)
    Path(str(out_mp4) + '.frame-check.json').write_text(json.dumps({'min_share': round(FRAME_CHECK['min'][0], 4), 'min_at': FRAME_CHECK['min'][1],
                                                                    'line': FRAME_MIN_SHARE, 'low_at': lo[:20], 'ok': not lo,
                                                                    'icon_hold_max_s': ICON_HOLD['max'][0], 'icon_hold_scene': ICON_HOLD['max'][1]}))
    print('MINDLORE CREATIVE', out_mp4, round(total, 2), 's')


def transition(a, b, kind, k, bg):
    if kind == 'flip':   # page flip: old squashes to the left edge, new unfolds from the right
        # 2026-12-20: the page underneath is the NEW page, dimmed, not the empty background. At the middle of a flip the
        # frame used to be the background plus one line (test mltest-creative-20261221-0047, about 15 s: near-empty).
        under = (b.astype(np.float32) * (0.35 + 0.65 * k)).astype(np.uint8)
        if k < 0.5:
            w = max(1, int(W * (1 - k * 2)))
            sq = cv2.resize(a, (w, H)); out = under.copy(); out[:, :w] = (sq * (1 - 0.5 * k)).astype(np.uint8); edge = w
        else:
            w = max(1, int(W * (k - 0.5) * 2))
            sq = cv2.resize(b, (w, H)); out = under.copy(); out[:, W - w:] = sq; edge = W - w
        # the turning page: a bright edge with a soft shadow, so the flip reads as a page even when edge-on
        x0 = max(0, edge - 70); sh = out[:, x0:edge].astype(np.float32)
        if sh.size: out[:, x0:edge] = (sh * np.linspace(1, 0.45, edge - x0)[None, :, None]).astype(np.uint8)
        cv2.line(out, (edge, 0), (edge, H), (255, 140, 230), 8, cv2.LINE_AA); cv2.line(out, (edge, 0), (edge, H), (255, 255, 255), 3, cv2.LINE_AA)
        return out
    if kind == 'dive':   # zoom hard into the old frame, white flash, the new frame settles from slightly big
        if k < 0.5:
            z = 1 + 1.6 * (k * 2) ** 2   # 2026-12-20: was 1 + 4k^2 (5x): diving into an empty corner left a near-empty frame
            M = np.float32([[z, 0, (1 - z) * W / 2], [0, z, (1 - z) * H * 0.45]])
            out = cv2.warpAffine(a, M, (W, H)); f = 0.3 * math.sin(math.pi * k)
            return cv2.convertScaleAbs(out, alpha=1 + 2 * f)   # 2026-12-20: a 30% white wash turned the dark page grey for a frame; brighten the drawing only
        z = 1 + 0.25 * (1 - (k - 0.5) * 2)
        M = np.float32([[z, 0, (1 - z) * W / 2], [0, z, (1 - z) * H / 2]])
        out = cv2.warpAffine(b, M, (W, H)); f = 0.3 * math.sin(math.pi * k)
        return cv2.convertScaleAbs(out, alpha=1 + 2 * f)   # same: no grey wash over the dark background
    if kind == 'whip':   # whip pan with motion blur
        off = int(W * k)
        out = np.zeros_like(a); out[:, :W - off] = a[:, off:]; out[:, W - off:] = b[:, :off]
        kb = int(60 * math.sin(math.pi * k)) * 2 + 1
        return cv2.blur(out, (kb, 1)) if kb > 2 else out
    return b


def load_font(path):
    """Load a TTF into a cairo font face via FreeType (cairocffi has no direct TTF loader)."""
    import cairocffi
    # Use the 'toy' API with a family name registered by fontconfig if available; fall back to a bold sans.
    fc = subprocess.run(['fc-list', ':family'], capture_output=True, text=True).stdout
    fam = 'Fredoka One' if 'Fredoka One' in fc else ('Poppins' if 'Poppins' in fc else 'DejaVu Sans')
    return cairocffi.ToyFontFace(fam, cairocffi.FONT_SLANT_NORMAL, cairocffi.FONT_WEIGHT_BOLD)


# ---------------- sound ----------------
SR = 48000


def tone(f0, f1, dur, vol, kind='sine', decay=6.0):
    n = int(SR * dur); tt = np.arange(n) / SR
    f = f0 + (f1 - f0) * tt / max(dur, 1e-6); ph = 2 * np.pi * np.cumsum(f) / SR
    w = np.sin(ph) if kind == 'sine' else np.sign(np.sin(ph)) * 0.6
    return (w * np.exp(-tt * decay) * vol).astype(np.float32)


def noise(dur, vol, lo=0.0, hi=1.0, decay=5.0, rise=0.0):
    n = int(SR * dur); tt = np.arange(n) / SR
    x = np.random.default_rng(int(dur * 1000)).standard_normal(n).astype(np.float32)
    k = max(1, int(1 / max(lo, 1e-3) / 30)); x = np.convolve(x, np.ones(k) / k, 'same') if lo > 0 else x
    env = (np.exp(-tt * decay) if not rise else np.sin(np.pi * np.clip(tt / dur, 0, 1)) ** 2)
    return (x * env * vol).astype(np.float32)


def voice_track(T, total):
    n = int(SR * (total + 0.5)); voice = np.zeros(n, np.float32)
    for wav, t0, dur in T.wavs:
        with wave.open(str(wav)) as w:
            sr = w.getframerate(); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        a = a[:int(dur * sr)]
        a = np.interp(np.arange(int(len(a) * SR / sr)) * sr / SR, np.arange(len(a)), a).astype(np.float32)
        i = int(t0 * SR); voice[i:i + len(a)] += a[:n - i]
    return voice


def lip_env(voice, total):
    """Per-frame mouth opening 0..1 from the voice: RMS per frame, normalised, fast open and slower close."""
    hop = SR // FPS; nf = int(total * FPS) + 2
    rms = np.array([np.sqrt(np.mean(voice[i * hop:(i + 1) * hop] ** 2)) if i * hop < len(voice) else 0 for i in range(nf)])
    ref = np.percentile(rms[rms > 1e-4], 90) if np.any(rms > 1e-4) else 1
    v = np.clip(rms / ref, 0, 1); out = np.zeros_like(v); cur = 0.0
    for i, x in enumerate(v):
        cur = x if x > cur else cur * 0.55 + x * 0.45; out[i] = cur
    return out


def mix_audio(T, total, scenes, out_mp4):
    n = int(SR * (total + 0.5)); mix = np.zeros(n, np.float32)

    def put(sig, t, g=1.0):
        i = int(t * SR); j = min(n, i + len(sig))
        if 0 <= i < n: mix[i:j] += sig[:j - i] * g

    voice = voice_track(T, total)
    # sound effects (well under the voice)
    pop = tone(500, 900, 0.12, 0.35, decay=28); whoosh = noise(0.45, 0.22, 0.004, rise=1)
    boom = tone(110, 45, 0.7, 0.5, decay=5); tick = tone(1800, 1800, 0.03, 0.15, decay=90)
    zap = np.concatenate([tone(900, 200, 0.18, 0.25, 'square', 14), tone(700, 150, 0.15, 0.2, 'square', 16)])
    alarm_s = np.concatenate([tone(880, 880, 0.18, 0.18, 'square', 2), tone(660, 660, 0.18, 0.18, 'square', 2)] * 3)
    ding = tone(1320, 1320, 0.6, 0.22, decay=5) + tone(1980, 1980, 0.6, 0.08, decay=6)
    for (t0, t1, fn, tr) in scenes:
        if tr: put(whoosh, t0 - 0.05)
    w = T.w; has = lambda *k: all(x in T.slots for x in k)   # only the scenes this story uses (daily stories)
    if has('lt'):
        put(pop, T.start['lt'] + 0.4); put(ding, T.line_starts('lt')[-1], 0.8); put(boom, T.line_starts('lt')[-1], 0.5)
    if has('l01', 'l02') and T.slots['l01'] != T.slots['l02']:
        for i in range(6): put(pop, w('l02', 'crowd') + 0.12 * i)
        put(boom, w('l02', 'roar')); put(noise(1.0, 0.12, 0.002, decay=2.5), w('l02', 'roar'))
    if has('l03'): put(pop, w('l03', 'in')); put(ding, w('l03', 'why'))
    if has('l04'):
        for i in range(5): put(pop, w('l04', 'watching') - 0.15 + 0.12 * i, 0.8)
        put(whoosh, w('l04', 'faster'), 1.2)
    if has('l05'):
        for k in range(14): put(tick, w('l05', 'brain') + k * 0.11)
        put(boom, w('l05', 'gear'), 0.7); put(tone(300, 1200, 0.25, 0.2, decay=8), w('l05', 'gear'))
    if has('l06', 'l07'):
        put(pop, w('l06', 'then')); put(noise(0.8, 0.1, 0.003, rise=1), w('l06', 'scanned'))
        put(zap, w('l07', 'shock')); put(ding, w('l07', 'hand'), 0.8)
    if has('l08'): put(alarm_s, w('l08', 'holding') + 0.1, 0.8); put(tone(700, 250, 0.6, 0.18, decay=4), w('l08', 'quieter'))
    if has('l09'):
        put(noise(1.2, 0.18, 0.003, decay=1.5), w('l09', 'fear')); put(boom, w('l09', 'fear') + 0.3, 0.6)
        for i in range(5): put(pop, w('l09', 'shared') + 0.08 * i)
    if has('l10', 'l11'):
        put(ding, w('l10', 'courage'), 0.7)
        put(boom, w('l11', 'people')); put(noise(1.4, 0.13, 0.002, decay=2), w('l11', 'people'))
    if V4['on']:   # look v4: an impact on frame 1, a hit on the stamp, a rising tick as each number counts up
        put(boom, 0.0, 0.7); put(whoosh, 0.0, 0.9)
        if V4['form'] in ('myth', 'question'): put(zap if V4['form'] == 'myth' else ding, V4['strike'] + 0.16, 0.9); put(boom, V4['strike'] + 0.16, 0.6)
        put(whoosh, V4['out'], 0.7)
        for c in V4['chips']:
            put(pop, c['t'] - 0.25, 0.9)
            if c['kind'] != 'year':
                for k in range(6): put(tone(900 + 160 * k, 900 + 160 * k, 0.035, 0.16, decay=80), c['t'] - 0.1 + k * 0.08)
            put(ding, c['t'] + 0.4, 0.45)
    # a soft pulsing synth bed (very low), ducked under the voice
    tt = np.arange(n) / SR
    bed = (0.035 * np.sin(2 * np.pi * 55 * tt) * (0.6 + 0.4 * np.sin(2 * np.pi * 2.0 * tt)) +
           0.02 * np.sin(2 * np.pi * 110 * tt + np.sin(2 * np.pi * 0.25 * tt))).astype(np.float32)
    env = np.abs(voice); k = int(SR * 0.08); env = np.convolve(env, np.ones(k) / k, 'same')
    duck = 1 - 0.6 * np.clip(env * 12, 0, 1)
    final = voice * 1.0 + (mix + bed) * duck
    final = final / max(1e-6, np.max(np.abs(final))) * 0.9
    raw = str(out_mp4) + '.mix.wav'
    with wave.open(raw, 'wb') as wv:
        wv.setnchannels(1); wv.setsampwidth(2); wv.setframerate(SR); wv.writeframes((final * 32767).astype(np.int16).tobytes())
    loud = str(out_mp4) + '.audio.wav'
    # 2026-12-20 look v4: -14 LUFS, measured in two passes. One-pass loudnorm=I=-16 gave -16.7 LUFS on test build
    # mltest-creative-20261220-1411 (and on ShelfMade one pass at -14 gave -15.4/-15.6). The other looks stay at -16.
    target = -14.0 if V4['on'] else -16.0
    if V4['on']:
        import json as _j
        m = subprocess.run(['ffmpeg', '-hide_banner', '-i', raw, '-af', 'loudnorm=I=%g:TP=-1.5:LRA=11:print_format=json' % target, '-f', 'null', '-'], capture_output=True, text=True).stderr
        try:
            ms = _j.loads(m[m.rindex('{'):m.rindex('}') + 1])
            af = ('loudnorm=I=%g:TP=-1.5:LRA=11:measured_I=%s:measured_TP=%s:measured_LRA=%s:measured_thresh=%s:offset=%s:linear=true'
                  % (target, ms['input_i'], ms['input_tp'], ms['input_lra'], ms['input_thresh'], ms['target_offset']))
        except Exception:
            af = 'loudnorm=I=%g:TP=-1.5:LRA=11' % target
    else:
        af = 'loudnorm=I=-16:TP=-1.5:LRA=11'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-af', af, '-ar', '48000', loud], check=True)
    Path(raw).unlink()
    return loud


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
