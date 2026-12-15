"""Doodles cut-out v3 (owner review 2026-12-14 17:27 CT: "mouths open too small, they slide, too fast, make the
action follow the words").
What is new against cutout_final.py:
- REAL mouths: every mouth shape is a real frame of Leo or Mia talking (rig.load_mouths, mouthlib.npz). The
  opening follows the voice: closed between words, normal on normal lines, wide on shouts (values above 1).
- Walking: Leo walks into the hallway chest-up (legs out of frame), with a real step rhythm: the body rises on
  each passing step and drops on each contact, shoulders sway, the head counters, and a footstep on each contact.
  Nobody glides: in the living room both stay on their spots.
- Human timing: about 1.8 steps a second, pauses before answers, holds after lines, slow head turns.
- The action follows the words beat by beat (smoke when the kitchen is "smoking", an alarm light and beeps on
  "the alarm", a slow breath on "I'm calm", nods on "Cereal tomorrow").
usage: python cutout_v3.py <assets dir> <voices dir> <out.mp4> [preview times]
assets: leo_full.png, mia_full.png, office.png, bg_living.png, mouthlib.npz. voices: v1.wav .. v7.wav
"""
import math, subprocess, sys, wave
from pathlib import Path
import numpy as np, cv2
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rig
from cutout_test import read_wav, sfx, ease, back, spring, clamp

W, H, FPS, SR = 1080, 1920, 30, 24000
# line: (who, start, mouth gain). Gain 1 = the widest real mouth on the loudest syllable; above 1 = shout.
LINES = {'v1': ('leo', 2.9, 0.85), 'v2': ('mia', 6.9, 0.8), 'v3': ('leo', 12.9, 0.6), 'v4': ('mia', 17.1, 1.35),
         'v5': ('leo', 21.6, 0.75), 'v6': ('mia', 30.5, 0.8), 'v7': ('leo', 33.7, 0.7)}
SHOTS = [0, 2.6, 6.4, 11.4, 16.4, 20.6, 27.0, 30.2, 33.2, 37.2, 41.4]
DUR = SHOTS[-1]
WALK = (0.2, 2.45)          # Leo walks in (s)
STEP = 0.56                 # seconds per step (about 1.8 steps a second)
ALARM = (16.4, 26.2)
BLINKS = {'leo': [1.2, 5.6, 9.0, 12.2, 16.9, 24.4, 28.1, 31.9, 36.4, 39.7], 'mia': [1.9, 6.6, 10.9, 14.0, 19.9, 23.0, 27.6, 32.6, 35.2, 39.1]}


def blink(t, who, extra=()):
    v = 0.0
    for b in list(BLINKS[who]) + list(extra):
        if b <= t <= b + 0.22: v = max(v, math.sin(math.pi * (t - b) / 0.22))
    return 0.78 * v


def mouth_track(a, gain):
    """Per-frame mouth opening from the voice: closed between words, follows each syllable, louder = wider."""
    n = int(len(a) / SR * FPS) + 1
    rms = np.array([math.sqrt(float((a[int(i * SR / FPS):int((i + 1) * SR / FPS)] ** 2).mean() or 0)) for i in range(n)])
    pk = np.percentile(rms[rms > 0], 97) if (rms > 0).any() else 1.0
    gate = 0.12 * pk
    o = np.clip((rms - gate) / (pk - gate + 1e-6), 0, 1.15) ** 0.8 * gain
    # attack immediately, release over ~2 frames (the mouth closes between words, not stuck open)
    out = np.zeros_like(o); cur = 0.0
    for i, v in enumerate(o):
        cur = v if v > cur else cur * 0.45 + v * 0.55
        out[i] = cur if cur > 0.04 else 0.0
    return out


_NOISE = None


def _noise():
    """Turbulent smoke texture: several octaves of smooth noise (low resolution, tiled vertically)."""
    global _NOISE
    if _NOISE is None:
        rng = np.random.default_rng(7); acc = np.zeros((960, 270), np.float32)
        for k, amp in ((6, 1.0), (12, 0.55), (24, 0.3), (48, 0.15)):
            g = rng.random((k * 4, k)).astype(np.float32)
            acc += amp * cv2.resize(g, (270, 960), interpolation=cv2.INTER_CUBIC)
        acc = (acc - acc.min()) / (acc.max() - acc.min())
        _NOISE = np.vstack([acc, acc[::-1]])
    return _NOISE


def smoke(canvas, t, amount):
    """Grey smoke drifting in from the kitchen (right edge), rising and curling."""
    if amount <= 0.01: return
    nz = _noise(); off = int(t * 26) % (nz.shape[0] - 480)
    tex = nz[off:off + 480]
    tex = np.roll(tex, int(t * 9) % 270, axis=1)
    yy, xx = np.mgrid[0:480, 0:270].astype(np.float32)
    plume = np.clip((xx - 70) / 160, 0, 1) ** 1.1 * np.clip(1 - (yy - 120) / 330, 0, 1)
    dens = np.clip((tex - 0.30) * 3.2, 0, 1) * plume
    dens = cv2.resize(cv2.GaussianBlur(dens, (0, 0), 2), (W, H), interpolation=cv2.INTER_CUBIC)[:, :, None]
    a = np.clip(dens * 0.9 * amount, 0, 0.88)
    canvas[:] = canvas * (1 - a) + np.array([70, 70, 76], np.float32) * a


def main(A, VO, OUT, preview=None):
    P = {}
    for n in ('leo', 'mia'):
        P[n] = rig.load(n, cv2.imread(str(A / f'{n}_full.png'), cv2.IMREAD_UNCHANGED))
        rig.load_mouths(P[n], A / 'mouthlib.npz')
    plates = {k: cv2.imread(str(A / f'{k}.png')) for k in ('bg_living', 'office')}
    voices = {k: read_wav(VO / f'{k}.wav') for k in LINES}
    mouth = {}
    for k, (who, at, gain) in LINES.items():
        tr = mouth_track(voices[k], gain); f0 = int(round(at * FPS))
        for i, v in enumerate(tr): mouth[(who, f0 + i)] = max(mouth.get((who, f0 + i), 0), float(v))
    order = [int(round(x * FPS)) for x in preview] if preview else range(int(DUR * FPS))
    enc = None if preview else subprocess.Popen(
        ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
         '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', str(OUT.with_suffix('.video.mp4'))], stdin=subprocess.PIPE)
    yy, xx = np.mgrid[0:H, 0:W]
    VG = np.clip(1 - 0.22 * (((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.75)) ** 2), 0.7, 1).astype(np.float32)[:, :, None]
    RED = np.clip(1 - np.hypot(xx - 1080, yy - 300) / 900.0, 0, 1).astype(np.float32)[:, :, None]
    steps = []
    t = WALK[0]
    while t < WALK[1] - 0.05: steps.append(t + STEP / 2); t += STEP
    for fi in order:
        t = fi / FPS
        k = max(i for i, s in enumerate(SHOTS[:-1]) if t >= s); u = t - SHOTS[k]; L = SHOTS[k + 1] - SHOTS[k]
        leo = {'mouth': mouth.get(('leo', fi), 0), 'blink': blink(t, 'leo')}
        mia = {'mouth': mouth.get(('mia', fi), 0), 'blink': blink(t, 'mia')}
        plate, cam, cast, fx = 'bg_living', (560, 960, 1.0), None, []
        alarm_on = ALARM[0] <= t < ALARM[1]
        smoke_amt = 0.0
        if k in (2, 3, 4, 5): smoke_amt = clamp((t - 6.9) / 1.5)
        if k == 6: smoke_amt = 1 - ease(u / L)
        if k == 0 or k == 1:     # hallway: Leo walks in, stops, proud line
            plate = 'office'; cast = [('leo', leo)]
            if t < WALK[1]:
                w = (t - WALK[0]) / (WALK[1] - WALK[0]); w = clamp(w)
                x = 640 * (1 - w) ** 1.15 if t >= WALK[0] else 640.0
                ph = ((t - WALK[0]) % STEP) / STEP if t >= WALK[0] else 0
                bob = math.sin(math.pi * ph)                  # 0 at each contact, 1 at the passing position
                side = 1 if int((t - WALK[0]) / STEP) % 2 == 0 else -1
                leo.update(x=x, y=-11 * bob + 4 * (1 - bob), rot=1.3 * side * math.sin(math.pi * ph), bend=2.5,
                           head=-1.2 * side * math.sin(math.pi * ph), look=-0.5)
            else:
                s = t - WALK[1]
                leo.update(x=0, y=6 * spring(s, 2.2, 6), bend=2.5 * (1 - ease(s / 0.5)), look=-0.5 + 0.5 * ease(s / 0.6))
            if k == 1:            # "I made breakfast for Mia." proud: chest up, small nod at the end
                pr = ease((t - 3.3) / 0.6)
                leo.update(sy=1 + 0.012 * pr, brow=0.35 * pr, head=leo.get('head', 0) + 2.0 * ease((t - 5.4) / 0.4) * (1 - ease((t - 5.9) / 0.4)))
            cam = (420 + 0.35 * leo.get('x', 0), 780, 1.45 if k == 0 else 1.45 + 0.12 * ease(u / L))
        elif k == 2:              # Mia: "Leo." (looks at him) "Why is the kitchen smoking?" (looks right, points)
            look_kitchen = ease((t - 9.1) / 0.45)   # on "kitchen"
            mia.update(look=-1.0 * (1 - look_kitchen) + 1.0 * look_kitchen, sh=-3.5 * ease((t - 9.3) / 0.5), brow=0.3 * look_kitchen,
                       head=-1.5 * (1 - look_kitchen) + 1.5 * look_kitchen)
            leo.update(look=1.0, brow=0.2)
            cam = (760, 760, 1.65)
        elif k == 3:              # Leo slowly looks to the kitchen... pause... "That's... the toast."
            turn = ease((u - 0.3) / 1.0)
            guilty = ease((t - 14.6) / 0.6)   # on "the toast"
            leo.update(look=1.0 * turn, blink=max(leo['blink'], blink(t, 'leo', [12.3])), sy=1 - 0.015 * guilty, bend=-2.5 * guilty,
                       head=2.0 * guilty, brow=0.15)
            mia.update(look=-1.0)
            cam = (380, 720, 1.75)
        elif k == 4:              # the alarm starts; Mia: "LEO! The alarm!"; Leo jumps
            sh = ease((t - 16.6) / 0.25)
            mia.update(wide=sh, brow=sh, look=-1.0 * (1 - ease((t - 18.45) / 0.3)) + 1.0 * ease((t - 18.45) / 0.3), head=-2 * sh, sh=-3.5 * ease((t - 18.5) / 0.3))
            j = back(clamp((t - 17.62) / 0.22)) * (1 - ease((t - 18.1) / 0.5))   # Leo jumps on "LEO!"
            leo.update(y=-26 * j, sy=1 + 0.03 * j, wide=max(j, 0.6 * ease((t - 17.65) / 0.3)), brow=max(j, 0.5 * ease((t - 16.6) / 0.4)), look=1.0, head=2 * spring(t - 17.62, 3, 5))
            cam = (580, 900, 1.12)
        elif k == 5:              # Leo breathes in, out: "Okay. Okay. I'm calm."
            br = math.sin(math.pi * clamp((t - 20.7) / 1.3)) if t < 22.0 else 0.0   # a slow breath in and out before he speaks
            nod = 2.5 * (math.exp(-((t - 22.7) / 0.18) ** 2) + math.exp(-((t - 23.8) / 0.18) ** 2))   # a nod on each "Okay"
            calm = ease((t - 24.2) / 0.8)   # eyes close on "I'm calm"
            leo.update(sy=1 + 0.02 * br, blink=max(leo['blink'], 0.78 * (br > 0.2) * min(1, br * 2), 0.78 * ease((t - 24.2) / 0.3) * (1 - ease((t - 25.7) / 0.3))),
                       head=nod - 1.5 * calm, look=0.0, wide=0.4 * (1 - calm))
            mia.update(look=-1.0, wide=0.3 * (1 - calm), brow=0.3)
            cam = (400, 700, 1.7)
        elif k == 6:              # silence: the alarm stopped, the smoke clears, Mia slowly turns to Leo
            mia.update(look=-1.0 * ease(u / 1.6), head=-2 * ease(u / 1.6), brow=0.25)
            leo.update(look=0.4, blink=max(leo['blink'], blink(t, 'leo', [28.9])), sy=1 - 0.01 * ease(u / 1.0))
            cam = (560, 900, 1.08 + 0.04 * ease(u / L))
        elif k == 7:              # Mia: "Cereal tomorrow?" (eyebrow up, small tilt)
            mia.update(look=-1.0, brow=0.6 * ease((t - 31.3) / 0.4), head=-2.5 * ease((t - 31.2) / 0.6))   # brow up on the question
            leo.update(look=1.0)
            cam = (780, 740, 1.8)
        elif k == 8:              # Leo: "Cereal tomorrow." (defeated smile, slow nod)
            nod = 3.0 * math.exp(-((t - 35.0) / 0.35) ** 2)
            leo.update(look=1.0, head=nod, sy=1 - 0.012 * ease((t - 33.4) / 0.6), blink=max(leo['blink'], 0.35 * ease((t - 34.0) / 0.5)))
            mia.update(look=-1.0)
            cam = (380, 720, 1.75)
        else:                      # both nod together, the camera pulls back; Leo walks back to the hallway start (loop)
            nod = 2.5 * math.exp(-((u - 0.9) / 0.3) ** 2)
            leo.update(head=nod, look=1.0 * (1 - ease((u - 2.0) / 0.6)))
            mia.update(head=-nod, look=-1.0 * (1 - ease((u - 2.2) / 0.6)), brow=0.2)
            cam = (560, 900 + 60 * ease(u / L), 1.15 - 0.15 * ease(u / L))

        if cast is None: cast = [('mia', mia), ('leo', leo)]
        for who, st, ph in (('leo', leo, 0.0), ('mia', mia, 1.7)):   # breathing and a slow head sway, never frozen
            st['sy'] = st.get('sy', 1) + 0.005 * math.sin(2 * math.pi * 0.28 * t + ph)
            st['head'] = st.get('head', 0) + 0.6 * math.sin(2 * math.pi * 0.17 * t + ph)
        # ---- world ----
        canvas = plates[plate].astype(np.float32).copy()
        if plate == 'bg_living': smoke(canvas, t, smoke_amt)   # behind the characters only (never over a face)
        for name, st in cast:
            rig.draw(canvas, P[name], st, None)
        if alarm_on:
            pulse = 0.5 + 0.5 * math.sin(2 * math.pi * 2.0 * (t - ALARM[0]))
            canvas[:] = canvas * (1 - 0.32 * pulse * RED) + np.array([40, 40, 255], np.float32) * (0.32 * pulse * RED)
        # ---- camera (slow drift, never static) ----
        cx, cy, z = cam
        cx += 6 * math.sin(t * 0.4); cy += 5 * math.cos(t * 0.33)
        cx = clamp(cx, W / 2 / z, W - W / 2 / z); cy = clamp(cy, H / 2 / z, H - H / 2 / z)
        M = np.float32([[z, 0, W / 2 - cx * z], [0, z, H / 2 - cy * z]])
        frame = cv2.warpAffine(np.clip(canvas, 0, 255).astype(np.uint8), M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        frame = (frame.astype(np.float32) * VG)
        for kind, v in fx:
            if kind == 'fade' and v > 0:
                office = cv2.warpAffine(plates['office'], np.float32([[1.45, 0, W / 2 - (420 + 0.35 * 640) * 1.45], [0, 1.45, H / 2 - 780 * 1.45]]), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
                frame = frame * (1 - v) + office.astype(np.float32) * VG * v
        frame = np.clip(frame, 0, 255).astype(np.uint8)
        if preview:
            cv2.imwrite(str(OUT.parent / f'pv_{t:05.2f}.png'), frame); continue
        enc.stdin.write(frame.tobytes())
        if fi % 300 == 0: print('frame', fi, flush=True)
    if preview: return
    enc.stdin.close(); enc.wait()
    n = int(DUR * SR); voice = np.zeros(n, np.float32); fxa = np.zeros(n, np.float32)
    for k, (who, at, gain) in LINES.items():
        a = voices[k].copy(); fr = a[:len(a) // 480 * 480].reshape(-1, 480); rr = np.sqrt((fr ** 2).mean(1))
        tgt = 0.16 if gain > 1 else 0.12
        a *= tgt / (float(np.sqrt((rr[rr > rr.max() * 0.2] ** 2).mean())) + 1e-6)
        i = int(at * SR); voice[i:i + len(a)] += a[:max(0, n - i)]
    def add(s, at, vol):
        s = s.astype(np.float32); s = s / (np.abs(s).max() + 1e-6) * vol; i = int(at * SR); fxa[i:i + len(s)] += s[:max(0, n - i)]
    for st in steps: add(sfx('steps')[:int(0.12 * SR)], st, 0.25)
    tb = np.arange(int(0.18 * SR)) / SR
    beep = np.sign(np.sin(2 * np.pi * 3100 * tb)) * np.minimum(1, np.minimum(tb, 0.18 - tb) / 0.01)
    t = ALARM[0]
    while t < ALARM[1] - 0.1: add(beep, t, 0.16); t += 0.5
    add(sfx('crickets'), 27.3, 0.18); add(sfx('sting'), 15.55, 0.25); add(sfx('trombone'), 36.1, 0.22)
    for nm, arr in (('voice', voice), ('fx', fxa)):
        with wave.open(str(OUT.with_suffix('')) + f'.{nm}.wav', 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(arr, -1, 1) * 32767).astype(np.int16).tobytes())
    print('done')


if __name__ == '__main__':
    pv = [float(x) for x in sys.argv[4].split(',')] if len(sys.argv) > 4 else None
    main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), pv)
