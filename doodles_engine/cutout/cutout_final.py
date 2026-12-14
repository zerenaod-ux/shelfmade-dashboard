"""Doodles cut-out FINAL test (owner review 2026-12-14: 4/10 -> fix neck, eyes, mouth, arms, legs, backgrounds).
Uses rig.py (real-pixel face, hidden neck joint, limited head tilt). Staging rules that keep it clean:
- characters never slide: they move up and down, lean, crouch, jump; travel is shown by a moving background
  (chase) with the character held in the middle, framed chest-up so legs are never seen gliding;
- in the rooms both characters stay on their own spots, so the cleaned-up room never shows a patch;
- the floor and office plates are clean pictures (no one was removed from them).
usage: python cutout_final.py <assets dir> <voices dir> <out.mp4> [preview times]
"""
import math, subprocess, sys, wave
from pathlib import Path
import numpy as np, cv2
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rig
from cutout_test import read_wav, env_per_frame, sfx, ease, back, spring, clamp

W, H, FPS, SR = 1080, 1920, 30, 24000
LINES = {'l1': ('leo', 0.25), 'l2': ('leo', 7.75), 'l3': ('mia', 12.25), 'l4': ('leo', 19.9)}
SFX = [('tiptoe', 2.6), ('tiptoe', 3.4), ('tiptoe', 4.2), ('tiptoe', 5.2), ('tiptoe', 6.1), ('slide_up', 7.25), ('boom', 7.7),
       ('crickets', 9.7), ('trombone', 14.7), ('whoosh', 17.1), ('thud', 17.8), ('sparkle', 18.0), ('sting', 21.5),
       ('boing', 24.5), ('whoosh', 25.9), ('steps', 26.4), ('whoosh', 26.5), ('boing', 29.4), ('steps', 29.5),
       ('skid', 32.0), ('boing', 33.1), ('crickets', 35.0), ('tiptoe', 37.6), ('tiptoe', 38.4), ('pop', 40.05),
       ('boing', 40.1), ('yelp', 40.25), ('whoosh', 42.6)]
SHOTS = [0, 2.4, 5.0, 7.4, 9.6, 12.0, 14.6, 17.0, 17.8, 21.4, 24.4, 26.4, 29.4, 32.0, 34.6, 37.4, 40.0, 42.6, 45.6]
DUR = SHOTS[-1]
BLINKS = {'leo': [3.1, 8.9, 15.4, 23.0, 30.6, 33.8, 41.6], 'mia': [1.4, 5.8, 13.9, 26.0, 31.0, 36.2, 38.9]}


def blink(t, who, extra=()):
    v = 0.0
    for b in list(BLINKS[who]) + list(extra):
        if b <= t <= b + 0.2: v = max(v, math.sin(math.pi * (t - b) / 0.2))
    return 0.78 * v   # a quick blink never needs the last 22% (the eye corners stay clean)


def main(A, VO, OUT, preview=None):
    P = {n: rig.load(n, cv2.imread(str(A / f'{n}_full.png'), cv2.IMREAD_UNCHANGED)) for n in ('leo', 'mia')}
    plates = {k: cv2.imread(str(A / f'{k}.png')) for k in ('bg_living', 'bg_kitchen', 'floor', 'office')}
    off = cv2.resize(plates['office'], (36, 64), interpolation=cv2.INTER_AREA)
    plates['chase'] = cv2.resize(cv2.resize(off, (36, H)), (W * 2, H), interpolation=cv2.INTER_CUBIC)   # clean office, smeared
    voices = {k: read_wav(VO / f'{k}.wav') for k in LINES}
    mouth = {}
    for k, (who, at) in LINES.items():
        e = env_per_frame(voices[k]); f0 = int(at * FPS)
        for i, v in enumerate(e): mouth[(who, f0 + i)] = max(mouth.get((who, f0 + i), 0), float(v) * 0.9)
    order = [int(x * FPS) for x in preview] if preview else range(int(DUR * FPS))
    enc = None if preview else subprocess.Popen(
        ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
         '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', str(OUT.with_suffix('.video.mp4'))], stdin=subprocess.PIPE)
    shakes = [(7.75, 20), (17.8, 28), (33.1, 12), (40.1, 16)]
    kitchen = rig.aff(1.08, 1.08, 0, 540, 1920)
    floorW = np.array([[0.85, 0, -869], [0, 0.85, -723], [0, 0, 1]], np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    VG = np.clip(1 - 0.22 * (((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.75)) ** 2), 0.7, 1).astype(np.float32)[:, :, None]
    for fi in order:
        t = fi / FPS
        k = max(i for i, s in enumerate(SHOTS[:-1]) if t >= s); u = t - SHOTS[k]; L = SHOTS[k + 1] - SHOTS[k]
        leo = {'mouth': mouth.get(('leo', fi), 0), 'blink': blink(t, 'leo')}
        mia = {'mouth': mouth.get(('mia', fi), 0), 'blink': blink(t, 'mia')}
        br = 0.006 * math.sin(2 * math.pi * 0.35 * t)
        plate, cam, cast, world, fx = 'bg_living', (540, 960, 1.0), None, None, []
        if k == 0:     # hook: Leo leans into the camera and whispers
            leo.update(sy=1 + br, rot=-3 * ease(u / 1.2), head=-2, look=0.6, brow=0.35)
            cam = (380, 640, 1.9 + 0.2 * ease(u / L))
        elif k == 1:   # tiptoe in place, leaning toward Mia
            step = abs(math.sin(math.pi * u / 0.8))
            leo.update(y=-16 * step, sy=1 + 0.02 * step, bend=6, head=-2 * step, look=1.0)
            mia.update(look=-0.5, head=1.5 * math.sin(u))
            cam = (560, 900, 1.12)
        elif k == 2:   # crouch, sneaky
            sq = ease(u / 0.6); step = abs(math.sin(math.pi * u / 0.55))
            leo.update(y=-10 * step, sy=1 - 0.08 * sq, sx=1 + 0.04 * sq, bend=8 * sq, head=-3, look=1.0, blink=max(leo['blink'], 0.3))
            mia.update(look=-0.5)
            cam = (470, 980, 1.45)
        elif k == 3:   # BOO!
            j = back(u / 0.35); dn = ease((u - 1.2) / 0.6)
            leo.update(y=-80 * j * (1 - dn), sy=1 + 0.06 * j * (1 - dn) - 0.04 * spring(u - 1.8), sx=1 - 0.03 * j * (1 - dn), rot=-5 * j,
                       head=3 * spring(u, 2.5, 3), wide=1, brow=1)
            mia.update(look=-0.3)
            cam = (560, 960, 1.0 + 0.04 * ease(u / 0.3)); fx.append(('flash', clamp(1 - u / 0.25)))
        elif k == 4:   # Mia: not a flinch
            mia.update(blink=max(mia['blink'], blink(t, 'mia', [SHOTS[4] + 1.0])), head=-2 * ease(u / L), look=-0.5)
            cam = (790, 700, 2.0)
        elif k == 5:   # "I saw you in the window."
            mia.update(head=2 * ease(u / 1.0), brow=0.25 * ease(u / 1.0), look=-0.6, sh=-4 * ease(u / 1.0))
            cam = (790, 700, 2.0 - 0.1 * ease(u / L))
        elif k == 6:   # Leo deflates
            d = ease(u / 1.8)
            leo.update(sy=1 - 0.08 * d, sx=1 + 0.03 * d, bend=5 * d, head=3 * d, look=-0.5, blink=max(leo['blink'], 0.35 * d))
            cam = (380, 760, 1.7)
        elif k == 7:   # starts to fall backwards -> hard cut on the thud
            f = clamp(u / 0.75) ** 2
            leo.update(rot=-22 * f, wide=1, brow=1, head=-3 * f, look=0.4)
            cam = (380, 820, 1.55); fx.append(('blur', f * 0.6))
        elif k == 8:   # floor, top-down: stars, "Best of three?"
            plate = 'floor'; world = floorW
            leo.update(rot=90, wide=0.2 if t < 19.8 else 0.0, look=math.sin(u * 4) * 0.7)
            cast = [('leo', leo)]; cam = (560, 980, 1.0 + 0.08 * ease(u / L)); fx.append(('stars', u))
        elif k == 9:   # Mia leans over him from the top
            plate = 'floor'; world = floorW; lean = ease(u / 1.4)
            leo.update(rot=90, wide=1, brow=1)
            mia.update(rot=180, x=874, y=-1900 + 300 * lean, head=-3 * lean, brow=0.5, look=0.3, blink=max(mia['blink'], 0.3 * lean))
            cast = [('leo', leo), ('mia', mia)]; cam = (560, 860, 1.0 + 0.15 * lean)
        elif k == 10:  # pops up, panics, bolts (cut on the move)
            up = back(u / 0.3); go = ease((u - 1.4) / 0.5)
            leo.update(y=-50 * up * (1 - ease((u - 0.5) / 0.4)), sy=1 + 0.05 * spring(u, 3, 5), rot=18 * go, wide=1, brow=1, head=-3 * go)
            mia.update(blink=max(mia['blink'], 0.3))
            cam = (560, 900, 1.12); fx.append(('blur', go * 0.9))
        elif k == 11:  # chase: Leo held in the middle, the world flies past
            plate = 'chase'; run = math.sin(u * 2 * math.pi * 3.2)
            leo.update(x=60, y=-22 * abs(run), rot=5, bend=7 + 1.5 * run, head=-2 * run, wide=1, brow=1, look=-1.0, mouth=0.55 + 0.25 * abs(run))
            cast = [('leo', leo)]; cam = (540, 880, 1.35); fx.append(('lines', t))
        elif k == 12:  # Mia strolls after him, calm
            plate = 'chase'; step = math.sin(u * 2 * math.pi * 1.4)
            mia.update(x=-260, y=-10 * abs(step), bend=2 * step, head=1.5 * step, look=1.0, brow=0.2, sh=-5 * step)
            cast = [('mia', mia)]; cam = (540, 900, 1.35); fx.append(('lines', t * 0.45))
        elif k == 13:  # kitchen: Leo stops, catches his breath... Mia is already there (double take)
            plate = 'bg_kitchen'; world = kitchen
            pant = 0.015 * abs(math.sin(u * 7)); dt = back(clamp((u - 1.1) / 0.25)) * (1 - ease((u - 1.8) / 0.5))
            leo.update(sy=1 + pant, rot=6 * (1 - ease(u / 0.6)), y=-45 * dt, wide=dt, brow=dt, head=3 * dt, look=1.0 if u > 1.0 else -0.3,
                       blink=max(leo['blink'], 0.4 * (1 - clamp(u / 0.8))))
            mia.update(look=-1.0, brow=0.2, head=-1)
            cam = (540, 960, 1.05)
        elif k == 14:  # Leo freezes and "blends in"; Mia slowly turns to him
            plate = 'bg_kitchen'; world = kitchen
            leo.update(look=math.copysign(1, math.sin(u * 4)), blink=max(leo['blink'], 0.0), sy=1.0, head=0)
            mia.update(look=-1.0, head=-3 * ease(u / 1.5), blink=max(mia['blink'], blink(t, 'mia', [SHOTS[14] + 1.9])), brow=0.3 * ease(u / 1.5))
            cam = (540, 900, 1.15 + 0.15 * ease(u / L))
        elif k == 15:  # office: Leo leans in from the right edge, sweating
            plate = 'office'; peek = ease(u / 0.9)
            leo.update(x=850, rot=-9 * peek, bend=-8 * peek, head=-3 * peek, wide=0.6, look=-1.0)
            cast = [('leo', leo)]; cam = (540, 960, 1.0); fx.append(('sweat', u))
        elif k == 16:  # Mia rises right next to him; Leo jumps
            plate = 'office'; pop = back(clamp(u / 0.3)); j = back(clamp((u - 0.05) / 0.25)); dn = ease((u - 1.2) / 0.6)
            leo.update(x=850, rot=-9, bend=-8, y=-120 * j * (1 - dn), sy=1 + 0.06 * j * (1 - dn), wide=1, brow=1, mouth=0.9 * j * (1 - dn), head=3 * spring(u, 3, 4))
            mia.update(x=-500, y=900 - 900 * pop, look=1.0, brow=0.4, head=-2, sh=-6 * pop)
            cast = [('mia', mia), ('leo', leo)]; cam = (540, 960, 1.0)
        else:          # back to the start (loop): push in to the hook framing
            p = ease(u / L)
            leo.update(sy=1 + br, look=0.6 * p, brow=0.35 * p)
            cam = (560 - 180 * p, 900 - 260 * p, 1.12 + 0.78 * p)
        if cast is None: cast = [('mia', mia), ('leo', leo)]
        for who, st, ph in (('leo', leo, 0.0), ('mia', mia, 1.7)):
            st['sy'] = st.get('sy', 1) + 0.005 * math.sin(2 * math.pi * 0.3 * t + ph)
            st['head'] = st.get('head', 0) + 0.7 * math.sin(2 * math.pi * 0.21 * t + ph)
        # ---- world ----
        base = plates[plate]
        if plate == 'chase':
            o = int((t * 2600) % W); canvas = base[:, o:o + W].astype(np.float32)
        else:
            canvas = base.astype(np.float32).copy()
        for kind, v in fx:
            if kind == 'lines':
                r2 = np.random.default_rng(int(v * 30))
                for _ in range(16):
                    y = int(r2.uniform(80, H - 80)); x = int(r2.uniform(-200, W)); ln = int(r2.uniform(250, 700))
                    cv2.line(canvas, (x, y), (x + ln, y), (255, 255, 255), int(r2.uniform(3, 9)), cv2.LINE_AA)
        for name, st in cast:
            rig.draw(canvas, P[name], st, world if world is not None else (kitchen if plate == 'bg_kitchen' else None))
        for kind, v in fx:
            if kind == 'stars':
                for i in range(5):
                    a = v * 4 + i * 2 * math.pi / 5; cx, cy = 600 + 170 * math.cos(a), 860 + 55 * math.sin(a)
                    pts = [(cx + (34 if j % 2 == 0 else 14) * math.cos(j * math.pi / 5 - math.pi / 2), cy + (34 if j % 2 == 0 else 14) * math.sin(j * math.pi / 5 - math.pi / 2)) for j in range(10)]
                    cv2.fillPoly(canvas, [np.array(pts, np.int32)], (80, 215, 255), cv2.LINE_AA)
                    cv2.polylines(canvas, [np.array(pts, np.int32)], True, (40, 120, 200), 3, cv2.LINE_AA)
            if kind == 'sweat':
                for i in range(2):
                    ph = (v * 1.3 + i * 0.5) % 1; cx, cy = 600 + 34 * i, int(600 + 150 * ph)
                    cv2.ellipse(canvas, (cx, cy), (10, 16), 0, 0, 360, (250, 225, 190), -1, cv2.LINE_AA)
                    cv2.ellipse(canvas, (cx - 3, cy - 5), (3, 5), 0, 0, 360, (255, 255, 255), -1, cv2.LINE_AA)
        # ---- camera ----
        cx, cy, z = cam; sx = sy = 0.0
        for at, amp in shakes:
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
        frame = (frame.astype(np.float32) * VG).astype(np.uint8)
        if preview:
            cv2.imwrite(str(OUT.parent / f'pv_{t:05.2f}.png'), frame); continue
        enc.stdin.write(frame.tobytes())
        if fi % 300 == 0: print('frame', fi, flush=True)
    if preview: return
    enc.stdin.close(); enc.wait()
    n = int(DUR * SR); voice = np.zeros(n, np.float32); fxa = np.zeros(n, np.float32)
    for k, (who, at) in LINES.items():
        a = voices[k].copy(); fr = a[:len(a) // 480 * 480].reshape(-1, 480); rr = np.sqrt((fr ** 2).mean(1))
        a *= 0.12 / (float(np.sqrt((rr[rr > rr.max() * 0.2] ** 2).mean())) + 1e-6)
        i = int(at * SR); voice[i:i + len(a)] += a[:max(0, n - i)]
    for name, at in SFX:
        s = sfx(name).astype(np.float32); s = s / (np.abs(s).max() + 1e-6) * 0.5; i = int(at * SR); fxa[i:i + len(s)] += s[:max(0, n - i)]
    for nm, arr in (('voice', voice), ('fx', fxa)):
        with wave.open(str(OUT.with_suffix('')) + f'.{nm}.wav', 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(arr, -1, 1) * 32767).astype(np.int16).tobytes())
    print('done')


if __name__ == '__main__':
    pv = [float(x) for x in sys.argv[4].split(',')] if len(sys.argv) > 4 else None
    main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), pv)
