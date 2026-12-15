"""Eri-Doodles test 2/3 (2026-12-15): the Yonas Maynas clip (SARYAM) as 2D puppets with lip sync and actions.
Audio: the clip's own voice (cleaned copy from test 1). Shots copy the clip's 21 cuts (data/eritrean-doodles/tests/ed1/
shots.json) and the action in each real shot. Private test only.

Usage: python3 doodles_engine/puppet/ed2.py <clip.mp4> <clean_audio.m4a> <out.mp4> [--frames a,b,c --png dir]
"""
import json, math, os, random, subprocess, sys, wave
import numpy as np, cv2
import cairocffi as cairo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import puppet as P
from puppet import keyed, ease, rgb, rrect, ellipse, fill_stroke

W, H, FPS = 1080, 1920, 30
END = 73.02; CARD = 2.6
CUTS = [0, 2.6, 10.8, 13.0, 15.367, 18.9, 20.333, 21.8, 26.0, 30.867, 33.8, 37.167, 40.5, 43.233, 50.5, 53.533, 58.0,
        60.267, 66.667, 69.167, 71.2, END]


# ------------------------------------------------------------------ audio: who speaks, how open the mouth is
# (start s, end s, speaker) checked against the real video frames: the intro is music; at the end the boy shouts and
# celebrates (his mouth is open in the clip) although the pitch reads low.
OVERRIDE = [(0.0, 2.97, None), (66.67, 71.67, 'goat')]
def analyse(clip):
    tmp = '/tmp/ed2_a16.wav'
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', clip, '-vn', '-ac', '1', '-ar', '16000', tmp], check=True)
    w = wave.open(tmp); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768; sr = 16000
    hop = sr // FPS; n = int(END * FPS) + 2
    rms = np.zeros(n); f0 = np.zeros(n); cen = np.zeros(n)
    win = np.hanning(640)
    for i in range(n):
        a = x[i * hop: i * hop + 640]
        if len(a) < 640: break
        rms[i] = np.sqrt(np.mean(a ** 2))
        spec = np.abs(np.fft.rfft(a * win)); fr = np.fft.rfftfreq(640, 1 / sr)
        band = (fr > 150) & (fr < 4000); cen[i] = (spec[band] * fr[band]).sum() / max(spec[band].sum(), 1e-9)
        s = a - a.mean()
        if rms[i] > .012:
            c = np.correlate(s, s, 'full')[639:]; lo, hi = sr // 450, sr // 75; k = lo + int(np.argmax(c[lo:hi]))
            if c[k] > .3 * c[0]: f0[i] = sr / k
    floor = .022
    ref = np.percentile(rms[rms > floor], 92) if (rms > floor).any() else .1
    o = np.clip((rms - floor) / max(ref - floor, 1e-6), 0, 1) ** .8
    sm = np.zeros(n)   # fast attack, softer release: no jitter
    for i in range(1, n):
        a = .65 if o[i] > sm[i - 1] else .35
        sm[i] = sm[i - 1] + a * (o[i] - sm[i - 1])
    sm[sm < .08] = 0
    # test 3: syllable closures. A short dip in loudness inside speech closes the mouth for a moment (b, m, p, t...)
    for i in range(2, n - 2):
        if sm[i] > 0 and rms[i] < .55 * max(rms[i - 2:i + 3].max(), 1e-6) and rms[i] <= rms[i - 1] and rms[i] <= rms[i + 1]:
            sm[i] *= .25
    # pitch over 0.4 s: boy is high (> ~285 Hz), the man low (< ~235 Hz); between: the shot decides
    who = []
    for i in range(n):
        v = f0[max(0, i - 6): i + 7]; v = v[v > 0]
        m = float(np.median(v)) if len(v) >= 3 else 0
        who.append('goat' if m > 285 else ('donkey' if 110 < m < 235 else None))
    # test 3: per-line speakers. Fill gaps inside speech, take the majority over half a second, then drop lines shorter
    # than 0.4 s (they join their neighbours). Checked against the real clip (who is on camera, whose lips move).
    lab = list(who)
    for i in range(n):
        if lab[i] is None and sm[i] > 0:
            for d in range(1, 12):
                for j in (i - d, i + d):
                    if 0 <= j < n and who[j]: lab[i] = who[j]; break
                if lab[i]: break
    maj = []
    for i in range(n):
        w = [x for x in lab[max(0, i - 7): i + 8] if x]
        maj.append(max(set(w), key=w.count) if w else None)
    segs = []
    for i, x in enumerate(maj):
        if segs and segs[-1][2] == x: segs[-1][1] = i + 1
        else: segs.append([i, i + 1, x])
    changed = True
    while changed:
        changed = False
        for k, (a, b, x) in enumerate(segs):
            if x is not None and b - a < 12 and len(segs) > 1:
                nb = segs[k - 1] if k > 0 else segs[k + 1]
                if nb[2] is not None:
                    segs[k][2] = nb[2]; changed = True
        merged = []
        for sg in segs:
            if merged and merged[-1][2] == sg[2]: merged[-1][1] = sg[1]
            else: merged.append(list(sg))
        segs = merged
    # lines checked by eye against the real clip (pitch gets a shout or the music wrong)
    for t0, t1, x in OVERRIDE:
        f0, f1 = int(t0 * FPS), int(t1 * FPS)
        cut = []
        for a, b, y in segs:
            if b <= f0 or a >= f1: cut.append([a, b, y]); continue
            if a < f0: cut.append([a, f0, y])
            if b > f1: cut.append([f1, b, y])
        cut.append([f0, f1, x]); segs = sorted(cut)
    who = [None] * n
    for a, b, x in segs:
        for i in range(a, b): who[i] = x
    shape = np.where(cen < 950, 1., np.where(cen > 2100, -1., 0.))
    sh = np.zeros(n)
    for i in range(1, n): sh[i] = sh[i - 1] + .3 * (shape[i] - sh[i - 1])
    return sm, who, sh, segs


# ------------------------------------------------------------------ sets
def kitchen(ctx):
    ctx.set_source_rgb(*rgb('#D7D3CB')); ctx.rectangle(-600, -400, 2300, 2100); ctx.fill()
    ctx.set_line_width(4); ctx.set_source_rgb(*rgb('#BEB8AE'))
    for r in range(-6, 25):
        y = 120 + r * 72
        if y > 1560: break
        ctx.move_to(-600, y); ctx.line_to(1700, y); ctx.stroke()
        off = 0 if r % 2 else 95
        for c in range(-4, 12):
            ctx.move_to(off + c * 190, y); ctx.line_to(off + c * 190, y + 72); ctx.stroke()
    ctx.set_source_rgb(*rgb('#5C5048')); ctx.rectangle(-600, -400, 2300, 500); ctx.fill()        # ceiling
    rrect(ctx, -600, 60, 2300, 26, 10); fill_stroke(ctx, '#8E8378', 4)                           # pipe
    grad = cairo.LinearGradient(0, 1560, 0, 2000); grad.add_color_stop_rgb(0, *rgb('#8C8074')); grad.add_color_stop_rgb(1, *rgb('#5E554D'))
    ctx.set_source(grad); ctx.rectangle(-600, 1560, 2300, 600); ctx.fill()
    ctx.set_source_rgb(*rgb('#6F655B')); ctx.set_line_width(6); ctx.move_to(-600, 1560); ctx.line_to(1700, 1560); ctx.stroke()
    # shelf with yellow jerry cans
    rrect(ctx, -40, 760, 330, 22, 6); fill_stroke(ctx, '#8A6A48', 4)
    for x in (-10, 120):
        rrect(ctx, x, 620, 110, 140, 16); fill_stroke(ctx, '#E5C03A', 5)
        rrect(ctx, x + 35, 595, 40, 30, 8); fill_stroke(ctx, '#D7A92A', 4)
    # blue barrels
    for x, y in ((10, 1250), (170, 1300)):
        rrect(ctx, x, y, 150, 290, 26); fill_stroke(ctx, '#2F6DB5', 5)
        ctx.set_source_rgb(*rgb('#245A97')); ctx.set_line_width(6)
        for k in (60, 150, 230): ctx.move_to(x + 8, y + k); ctx.line_to(x + 142, y + k); ctx.stroke()
    # water cooler
    rrect(ctx, 880, 1120, 170, 440, 18); fill_stroke(ctx, '#E9E9E7', 5)
    rrect(ctx, 905, 1180, 120, 120, 10); fill_stroke(ctx, '#CFCFCB', 4)
    ellipse(ctx, 965, 1015, 80, 105); fill_stroke(ctx, '#8DBBE0', 5)
    ellipse(ctx, 940, 990, 18, 50); ctx.set_source_rgba(1, 1, 1, .5); ctx.fill()
    # steel pot
    rrect(ctx, 640, 1440, 190, 130, 20); fill_stroke(ctx, '#B6B9BC', 5)
    ellipse(ctx, 735, 1440, 100, 22); fill_stroke(ctx, '#C9CCCE', 4)


def stairs(ctx):
    ctx.set_source_rgb(*rgb('#D9CDB2')); ctx.rectangle(-600, -400, 2300, 2400); ctx.fill()
    ctx.set_source_rgb(*rgb('#F2ECDD')); ctx.rectangle(-600, -400, 2300, 520); ctx.fill()     # ceiling
    ellipse(ctx, 560, 180, 38, 38); ctx.set_source_rgb(1, .96, .8); ctx.fill()                # bulb
    glow = cairo.RadialGradient(560, 180, 10, 560, 180, 420); glow.add_color_stop_rgba(0, 1, .95, .75, .55); glow.add_color_stop_rgba(1, 1, .95, .75, 0)
    ctx.set_source(glow); ctx.paint()
    # door frame left
    rrect(ctx, -60, 150, 150, 1800, 6); fill_stroke(ctx, '#EFE6CF', 5)
    # stairs: from the bottom (wide, near) to the top landing (narrow, far)
    N = 10
    for i in range(N, -1, -1):
        u0, u1 = i / N, (i + 1) / N
        y0 = 1650 - u0 * 980; y1 = 1650 - u1 * 980
        w0 = 760 - u0 * 430; w1 = 760 - u1 * 430
        ctx.move_to(540 - w0 / 2, y0); ctx.line_to(540 + w0 / 2, y0); ctx.line_to(540 + w1 / 2, y1 + 22); ctx.line_to(540 - w1 / 2, y1 + 22); ctx.close_path()
        fill_stroke(ctx, '#A99D8B', 4)
        ctx.move_to(540 - w1 / 2, y1 + 22); ctx.line_to(540 + w1 / 2, y1 + 22); ctx.line_to(540 + w1 / 2, y1); ctx.line_to(540 - w1 / 2, y1); ctx.close_path()
        fill_stroke(ctx, '#C3B8A6', 4)
    rrect(ctx, 760, 1450, 320, 220, 60); fill_stroke(ctx, '#EDEDEA', 5)                         # sacks
    ctx.set_source_rgb(*rgb('#6A8FC0')); ctx.set_line_width(10); ctx.move_to(780, 1520); ctx.line_to(1060, 1520); ctx.stroke()
    ctx.set_source_rgb(*rgb('#B9AC92')); ctx.rectangle(-600, 1650, 2300, 600); ctx.fill()


def stair_pos(u):   # u 0 top .. 1 bottom
    return 545 - 10 * u, 680 + 970 * u, .42 + .58 * u


# ------------------------------------------------------------------ shots
def walk(t, speed=2.2, amp=26):
    ph = t * speed * 2 * math.pi
    return dict(fl=(amp * math.sin(ph), 12 + 12 * max(0, -math.sin(ph))), bl=(-amp * math.sin(ph), 12 + 12 * max(0, math.sin(ph))),
                fa=(-18 * math.sin(ph) + 8, 14), bounce=10 * abs(math.sin(ph)))


def shot(i, t):
    """t: seconds into shot i. Returns set name, camera (cx, cy, zoom), list of (kind, pose), default speaker."""
    D = dict(x=400, y=1600, s=.85, face=1); G = dict(x=720, y=1600, s=.85, face=-1)
    if i == 0:   # empty kitchen, establishing
        z = 1.0 + .08 * ease(t / 2.6); return 'kitchen', (620, 1000, z), [], None
    if i == 1:   # the boy walks down the stairs with a bottle
        u = ease(min(1, t / 6.6)); x, y, s = stair_pos(u)
        g = dict(G, x=x, y=y, s=s, face=1, hold_b='bottle', ba=(8, 8), look=(.1, .3))
        if u < 1: g.update(walk(t, 1.6, 22)); g['bounce'] *= s
        else: g.update(fa=(25, 30))
        return 'stairs', (540, 1150 - 120 * u, 1.05 + .1 * u), [('goat', g)], 'goat'
    if i == 2:   # the man drinks from a bottle
        k = keyed([(0, dict(fa=(20, 30))), (.6, dict(fa=(150, 40), tilt=-12)), (1.5, dict(fa=(150, 40), tilt=-16)), (2.1, dict(fa=(40, 50), tilt=0))], t)
        d = dict(D, **k, hold_f='bottle', look=(.6, -.2)); return 'kitchen', (430, 900, 1.7), [('donkey', d)], 'donkey'
    if i == 3:   # the man bends over
        k = keyed([(0, dict(lean=0, fa=(10, 10))), (.9, dict(lean=34, fa=(-15, 10), ba=(10, 20), look=(.5, .6)))], t)
        return 'kitchen', (440, 1050, 1.45), [('donkey', dict(D, **k))], 'donkey'
    if i == 4:   # the boy looks at his bottle
        k = keyed([(0, dict(tilt=0)), (1.2, dict(tilt=8)), (2.6, dict(tilt=-4))], t)
        g = dict(G, **k, fa=(12, -112), ba=(-12, 108), hold_f='bottle', look=(.6, .7)); return 'kitchen', (700, 1150, 2.3), [('goat', g)], 'goat'
    if i == 5:   # the man bends, hand on his hip, looks at the boy
        d = dict(D, lean=22, ba=(-35, 95), fa=(-10, 12), look=(.8, .1), brow=.4); return 'kitchen', (450, 950, 1.6), [('donkey', d)], 'donkey'
    if i == 6:   # boy with the bottle
        g = dict(G, fa=(12, -112), ba=(-12, 108), hold_f='bottle', look=(.4, .7), tilt=6); return 'kitchen', (700, 1150, 2.3), [('goat', g)], 'goat'
    if i == 7:   # wide: the man bends at the cooler, the boy waits with the bottle
        k = keyed([(0, dict(lean=28, fa=(-8, 8))), (2.6, dict(lean=28, fa=(-8, 8))), (3.4, dict(lean=0, fa=(10, 10)))], t)
        return 'kitchen', (560, 1150, 1.08), [('donkey', dict(D, x=330, **k, look=(.8, .3), turn=.5)), ('goat', dict(G, x=850, hold_f='bottle', fa=(40, 30), look=(.9, 0), turn=.7))], 'donkey'
    if i == 8:   # the man sits on the barrel, the boy hands him the bottle
        hand_t = 1.6
        g = keyed([(0, dict(fa=(25, 20))), (hand_t, dict(fa=(85, 5)))], t)
        d = keyed([(0, dict(fa=(10, 20))), (hand_t, dict(fa=(70, 10))), (hand_t + 1.2, dict(fa=(110, 70)))], t)
        gh = 'bottle' if t < hand_t + .15 else None; dh = 'bottle' if t >= hand_t + .15 else None
        return 'kitchen', (520, 1150, 1.12), [('donkey', dict(D, x=300, y=1580, sit=1, **d, hold_f=dh, look=(.8, .1), turn=.6)),
                                             ('goat', dict(G, x=720, **g, hold_f=gh, look=(.9, -.2), turn=.7))], 'donkey'
    if i == 9:   # boy surprised
        k = keyed([(0, dict(wide=1.0, brow=0)), (.4, dict(wide=1.25, brow=1.0))], t)
        return 'kitchen', (700, 1120, 2.5), [('goat', dict(G, **k, look=(.45, -.1), turn=.3))], 'goat'
    if i == 10:  # the man points at the boy, bottle in the other hand
        k = keyed([(0, dict(fa=(20, 20))), (.5, dict(fa=(88, 5))), (2.4, dict(fa=(88, 5))), (3.2, dict(fa=(70, 30)))], t)
        return 'kitchen', (470, 900, 1.75), [('donkey', dict(D, **k, ba=(20, 60), hold_b='bottle', brow=-.6, look=(.8, 0)))], 'donkey'
    if i == 11:  # boy explains
        tl = 4 * math.sin(t * 3.1)
        return 'kitchen', (700, 1130, 2.4), [('goat', dict(G, tilt=tl, fa=(8 + 6 * math.sin(t * 2.3), 30 + 18 * math.sin(t * 3.1)), look=(.5, 0), turn=.35))], 'goat'
    if i == 12:  # boy "ooh"
        return 'kitchen', (700, 1110, 2.6), [('goat', dict(G, wide=1.2, brow=.8, look=(.45, -.2), turn=.3))], 'goat'
    if i == 13:  # the man doubts it: one brow up, slow head tilt
        k = keyed([(0, dict(tilt=0, brow2=0, squint=0)), (1.2, dict(tilt=-6, brow2=1.0, brow=-.5, squint=.5)), (5.5, dict(tilt=5, brow2=1.0, brow=-.5, squint=.6)), (7.2, dict(tilt=0))], t)
        z = 2.2 + .25 * ease(t / 7.2)
        return 'kitchen', (440, 830, z), [('donkey', dict(D, **k, look=(.8, 0)))], 'donkey'
    if i == 14:  # the man looks down, hand into the apron pocket
        k = keyed([(0, dict(tilt=0, fa=(10, 10))), (1.0, dict(tilt=14, fa=(-5, 80), look=(.3, .9)))], t)
        return 'kitchen', (430, 950, 1.75), [('donkey', dict(D, **k))], 'donkey'
    if i == 15:  # he gives the boy money
        give = 2.0
        d = keyed([(0, dict(fa=(-5, 80))), (1.0, dict(fa=(60, 10))), (give, dict(fa=(70, 5))), (give + 1.0, dict(fa=(10, 10)))], t)
        g = keyed([(0, dict(fa=(15, 20))), (give - .4, dict(fa=(80, 10))), (give + 1.0, dict(fa=(60, 70)))], t)
        dm = 'money' if .9 < t < give + .1 else None; gm = 'money' if t >= give + .1 else None
        return 'kitchen', (560, 1150, 1.15), [('donkey', dict(D, x=400, **d, hold_f=dm, look=(.8, .2), turn=.6)), ('goat', dict(G, x=720, **g, hold_f=gm, look=(.9, -.15), wide=1.15, turn=.8))], 'donkey'
    if i == 16:  # the boy looks at the money
        return 'kitchen', (600, 1050, 1.45), [('donkey', dict(D, x=420, look=(.8, .4), brow=.3, turn=.6)), ('goat', dict(G, x=720, fa=(12, -110), ba=(-12, 106), hold_f='money', look=(.5, .6), turn=.5))], 'donkey'
    if i == 17:  # boy counts the money, nodding
        nod = 4 * math.sin(t * 5)
        k = dict(fa=(12 + 6 * math.sin(t * 6), -110), ba=(-12 + 5 * math.sin(t * 6), 106))
        return 'kitchen', (700, 1150, 2.2), [('goat', dict(G, **k, tilt=nod, hold_f='money', look=(.3, .8), brow=.3))], 'goat'
    if i == 18:  # boy jumps for joy
        hop = 90 * abs(math.sin(t * 4.2))
        g = dict(G, fa=(145, 18), ba=(-145, -18), hold_f='money', bounce=hop, wide=1.15, brow=.8, fl=(20 * math.sin(t * 8.4), 30), bl=(-20 * math.sin(t * 8.4), 30))
        return 'kitchen', (680, 1100, 1.6), [('goat', g)], 'goat'
    if i == 19:  # boy dances at the bottom of the stairs
        x, y, s = stair_pos(1.0)
        g = dict(G, x=x, y=y, s=s * .95, face=1, fa=(150 + 20 * math.sin(t * 7), 20), ba=(-150 + 20 * math.sin(t * 7), -20), hold_f='money',
                 lean=8 * math.sin(t * 7), tilt=-6 * math.sin(t * 7), bounce=30 * abs(math.sin(t * 7)), wide=1.1, brow=.6,
                 fl=(15 * math.sin(t * 7), 20), bl=(-15 * math.sin(t * 7), 20))
        return 'stairs', (540, 1200, 1.2), [('goat', g)], 'goat'
    if i == 20:  # boy runs up the stairs, the man watches
        u = 1 - ease(min(1, t / 1.7)); x, y, s = stair_pos(u)
        g = dict(G, x=x, y=y, s=s, face=1, hold_f='money', fa=(150, 10), ba=(-30, 20)); g.update(walk(t, 3.2, 30)); g['fa'] = (150, 10)
        d = dict(D, x=120, y=1900, s=1.0, face=1, look=(.6, -.6), tilt=-8)
        return 'stairs', (540, 1150, 1.1), [('goat', g), ('donkey', d)], 'goat'
    return 'kitchen', (540, 960, 1), [], None


# ------------------------------------------------------------------ render
def two_shot(chars):
    """Both characters in the kitchen, facing each other; the one the shot was about keeps its pose."""
    have = {k: dict(p) for k, p in chars}
    d = have.get('donkey', dict(look=(.8, .1)))
    g = have.get('goat', dict(look=(.9, 0)))
    d.update(x=330, y=1600, s=.85, face=1, turn=.55, look=(.85, d.get('look', (.8, 0))[1]))
    g.update(x=830, y=1600, s=.85, face=-1, turn=.65, look=(.9, g.get('look', (.9, 0))[1]))
    d['bounce'] = 0; g['bounce'] = 0
    return 'kitchen', (560, 1120, 1.18), [('donkey', d), ('goat', g)]


def plan_two_shots(A):
    """Frames where a line's speaker is not in the shot (kitchen shots only, overlap of 0.6 s or more)."""
    mouth, who, shp, segs = A
    n = len(mouth); two = [False] * n
    for a, b, spk in segs:
        if spk is None: continue
        for k in range(len(CUTS) - 1):
            f0, f1 = max(a, int(CUTS[k] * FPS)), min(b, int(CUTS[k + 1] * FPS))
            if f1 - f0 < 18: continue
            setname, _, chars, _ = shot(k, (f0 + f1) / 2 / FPS - CUTS[k])
            names = [c[0] for c in chars]
            if setname == 'kitchen' and names and spk not in names and float(np.mean(mouth[f0:f1] > 0)) > .3:
                for f in range(f0, f1): two[f] = True
    return two


TWO = []


def blink_at(t, seed):
    r = random.Random(seed); s = .8
    while s < END + 5:
        if s <= t < s + .17: return math.sin(math.pi * (t - s) / .17)
        s += r.uniform(2.4, 4.6)
    return 0.


def frame(fi, A):
    t = fi / FPS
    mouth, who, shp, segs = A
    i = max(k for k in range(len(CUTS) - 1) if CUTS[k] <= t) if t < END else None
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); ctx = cairo.Context(surf)
    ctx.set_antialias(cairo.ANTIALIAS_GOOD)
    if i is None:   # end card
        ctx.set_source_rgb(*rgb('#2B2A33')); ctx.paint()
        ctx.select_font_face('Sans', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        for txt, sz, y in (('Voice: Yonas Maynas', 62, 900), ('@yonas.maynas', 52, 1000), ('Eri-Doodles test', 44, 1120)):
            ctx.set_font_size(sz); e = ctx.text_extents(txt); ctx.move_to(540 - e[2] / 2 - e[0], y)
            ctx.set_source_rgb(.96, .94, .9); ctx.show_text(txt)
        return surf
    lt = t - CUTS[i]
    setname, (cx, cy, z), chars, default = shot(i, lt)
    fi_ = min(fi, len(mouth) - 1)
    speaker = who[fi_] or default
    if TWO[fi_]:   # test 3: the speaker is off screen in this shot, so show both (the shot's action stays)
        setname, (cx, cy, z), chars = two_shot(chars)
    ctx.save(); ctx.translate(540, 960); ctx.scale(z, z); ctx.translate(-cx, -cy)
    (kitchen if setname == 'kitchen' else stairs)(ctx)
    ctx.restore()
    if z >= 1.6:   # close shots: soft background so the faces read
        surf.flush(); buf = np.ndarray((H, W, 4), np.uint8, buffer=surf.get_data())
        small = cv2.resize(buf, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        small = cv2.GaussianBlur(small, (0, 0), 1.2 + (z - 1.6) * 1.5)
        buf[:] = cv2.resize(small, (W, H), interpolation=cv2.INTER_LINEAR); surf.mark_dirty()
    ctx.save(); ctx.translate(540, 960); ctx.scale(z, z); ctx.translate(-cx, -cy)
    for kind, pose in chars:
        if pose.get('sit'):
            x, y, sc = pose['x'], pose['y'], pose.get('s', 1)
            rrect(ctx, x - 120 * sc, y - 250 * sc, 240 * sc, 250 * sc, 24 * sc); fill_stroke(ctx, '#2F6DB5', 5)
    order = sorted(chars, key=lambda c: c[1].get('y', 1600))
    for kind, pose in order:
        p = dict(P.DEFAULTS); p.update(pose)
        p['blink'] = max(p['blink'], blink_at(t, 1 if kind == 'donkey' else 2))
        if kind == speaker:
            m = float(mouth[fi_]); p['mouth'] = m; p['mshape'] = float(shp[fi_]) if 'mshape' not in pose else pose['mshape']
            p['talk'] = 2.2 * math.sin(t * 6.5) * min(1, m * 1.6)
        (P.donkey if kind == 'donkey' else P.goat)(ctx, p)
    ctx.restore()
    return surf


def main():
    clip, audio, out = sys.argv[1:4]
    A = analyse(clip)
    TWO[:] = plan_two_shots(A)
    if '--lines' in sys.argv:
        for a, b, x in A[3]: print(f'{a / FPS:6.2f}-{b / FPS:6.2f} {x}')
        print('two-shot seconds:', round(sum(TWO) / FPS, 1)); return
    total = int(round((END + CARD) * FPS))
    if '--frames' in sys.argv:
        d = sys.argv[sys.argv.index('--png') + 1]; os.makedirs(d, exist_ok=True)
        for f in [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]:
            frame(f, A).write_to_png(f'{d}/f{f:05d}.png')
        return
    ff = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-i', audio, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p',
                          '-af', 'apad', '-c:a', 'aac', '-b:a', '192k', '-ac', '2', '-ar', '48000', '-movflags', '+faststart', '-shortest', out], stdin=subprocess.PIPE)
    for f in range(total):
        s = frame(f, A); s.flush(); ff.stdin.write(bytes(s.get_data()))
        if f % 300 == 0: print('frame', f, '/', total, flush=True)
    ff.stdin.close(); ff.wait()


if __name__ == '__main__':
    main()
