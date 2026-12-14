"""Each part makes ITS OWN sound (owner 2026-12-14: 'the same sound shows on different tools').
Input: motion.json from the scene's no-render pass (ht3d_common.record_motion: every moving part's position and rotation per
frame). Parts are grouped by name (gear0..gear17 -> gear) and each group gets a sound that fits what it is:
ratchet/pawl/lever -> sharp clacks, gear/wheel/rotor -> ticks and a whir, spring -> creak and boing, piston/oil/valve ->
hiss, water -> flow and bubbles, hook/loop -> rip, spark -> crackle, car/rope/step/chain -> low rumble, door -> thud,
needle/thread -> fast taps. Every sound follows that part's own speed, starts and stops. Free, numpy only.
Usage: python tools/ht3d_parts_foley.py motion.json voice.wav out.wav"""
import json, re, sys, wave
import numpy as np

SR = 24000
KINDS = [  # (sound, name words), first match wins
    ('silent', ('trunk', 'tree', 'crown', 'rock', 'post', 'dash', 'cloud', 'bird', 'mark', 'grass', 'road', 'house', 'level', 'pulse',
                'arrow', 'label', 'watch', 'fabric', 'sky', 'sun', 'leaf', 'bush', 'fence', 'lamp', 'sign',
                'pup', 'book', 'crumb', 'shroud', 'seat', 'slice', 'bread', 'mist')),   # 2026-12-14 batch 2: dog, books, toast   # scenery and helpers make no machine sound
    ('spark', ('spark',)),
    ('ratchet', ('ratchet', 'pawl', 'dog', 'tooth', 'teeth', 'latch', 'catch', 'lever', 'click', 'wedge', 'brake', 'jaw')),
    ('spring', ('spring', 'coil', 'mainspring')),
    ('hiss', ('piston', 'oil', 'valve', 'fluid', 'cylinder', 'damper', 'closer', 'gas')),
    ('water', ('water', 'splash', 'drop', 'stream', 'wave', 'flow', 'pipe', 'tap', 'faucet', 'bub')),
    ('rip', ('hook', 'loop', 'velcro', 'strip', 'fuzz', 'burr', 'tab')),
    ('stitch', ('needle', 'thread', 'bobbin', 'stitch', 'shuttle', 'presser')),
    ('gear', ('gear', 'wheel', 'rotor', 'flywheel', 'governor', 'spool', 'sheave', 'pulley', 'hub', 'cog', 'pinion', 'crank', 'axle', 'balance')),
    ('thud', ('door', 'gate', 'lid')),
    ('rumble', ('car', 'cab', 'train', 'step', 'stair', 'chain', 'belt', 'rope', 'cable', 'track', 'rail', 'coaster', 'bike', 'frame')),
]
LEVEL = {'ratchet': .9, 'gear': .7, 'spring': .6, 'hiss': .45, 'water': .5, 'rip': .55, 'spark': .5, 'rumble': .55, 'thud': .9, 'stitch': .7, 'tick': .6}


def kind(name):
    if name in ('G', 'P') or name.lower().startswith('arbor') or name.lower() == 'hook_pivot': return 'gear'   # car gears; the sewing hook spins
    if 'barrel' in name.lower(): return 'spring'   # a watch's mainspring barrel
    n = name.lower()
    for k, words in KINDS:
        if any(w in n for w in words): return k
    return 'tick'


def groups(parts):
    g = {}
    for name, rows in parts.items():
        g.setdefault(re.sub(r'[\d_.]+$', '', name) or name, []).append(np.array(rows, float))
    return g


def speed(arrs, fps):
    """Per-frame motion of a group: path length plus turned angle (1 rad counts like 5 cm), smoothed 0.15 s."""
    v = 0
    for a in arrs:
        d = np.diff(a, axis=0, prepend=a[:1])
        v = v + np.linalg.norm(d[:, :3], axis=1) + 0.05 * np.abs(np.unwrap(a[:, 3:], axis=0) - np.unwrap(np.vstack([a[:1, 3:], a[:-1, 3:]]), axis=0)).sum(1)
    k = max(1, int(.15 * fps)); return np.convolve(v, np.ones(k) / k, 'same') * fps


def burst(n, f, decay, rng, noise=.5):
    t = np.arange(n) / SR; return np.exp(-t / decay) * ((1 - noise) * np.sin(2 * np.pi * f * t) + noise * rng.standard_normal(n))


def add(out, i, s):
    j = min(len(s), len(out) - i)
    if j > 0 and i >= 0: out[i:i + j] += s[:j]


def lowpass(x, k): return np.convolve(x, np.ones(k) / k, 'same')


def render(motion, n):
    fps = motion['fps']; out = np.zeros(n); rng = np.random.default_rng(7); report = []
    for gi, (gname, arrs) in enumerate(sorted(groups(motion['parts']).items())):
        sp = speed(arrs, fps); vmax = float(sp.max())
        if vmax < 1e-4: continue
        kd = kind(gname)
        if kd == 'silent': continue
        env_f = np.clip(sp / vmax, 0, 1); on = env_f > .08
        env = np.interp(np.arange(n) / SR, np.arange(len(env_f)) / fps, env_f)
        pitch = 1 + .12 * ((gi * 37) % 7 - 3) / 3   # each group a little different, even when two share a kind
        tr = np.cumsum(sp) / fps; trav = tr[-1] or 1
        part = np.zeros(n); evn = 0
        # ticks follow the part's own travel: about 10 per second at full speed, never more than 14
        step = trav / max(8, min(14 * len(sp) / fps * .5, 40 + 60 * (kd in ('ratchet', 'gear', 'stitch'))))
        nxt = step; last = -1
        for f in range(1, len(sp)):
            t = f / fps; i = int(t * SR)
            if on[f] and not on[f - 1]:   # start
                evn += 1
                if kd == 'spring': add(part, i, burst(int(.25 * SR), 180 * pitch, .09, rng, .1) * (1 + .3 * np.sin(np.arange(int(.25 * SR)) / SR * 2 * np.pi * 12)))
                elif kd in ('thud', 'rumble'): add(part, i, burst(int(.2 * SR), 70 * pitch, .06, rng, .3))
                else: add(part, i, burst(int(.08 * SR), 300 * pitch, .02, rng, .4) * .7)
            if on[f - 1] and not on[f]:   # stop
                evn += 1
                if kd in ('ratchet', 'thud'): add(part, i, burst(int(.12 * SR), (2600 if kd == 'ratchet' else 90) * pitch, .02 if kd == 'ratchet' else .07, rng, .5) * 1.3)
                elif kd == 'spring': add(part, i, burst(int(.3 * SR), 140 * pitch, .12, rng, .1))
            if on[f] and tr[f] >= nxt and t - last > 1 / 14:
                nxt = tr[f] + step; last = t; evn += 1; s = env_f[f]
                if kd == 'ratchet': add(part, i, burst(int(.03 * SR), 3200 * pitch, .004, rng, .7) * (.5 + .5 * s))
                elif kd == 'gear': add(part, i, burst(int(.035 * SR), 1500 * pitch, .006, rng, .45) * (.4 + .6 * s))
                elif kd == 'stitch': add(part, i, burst(int(.025 * SR), 2200 * pitch, .004, rng, .6) * (.5 + .5 * s))
                elif kd == 'spark': add(part, i, burst(int(.02 * SR), 5000, .002, rng, .95) * s)
                elif kd == 'tick': add(part, i, burst(int(.035 * SR), 1200 * pitch, .006, rng, .5) * (.4 + .6 * s))
        t = np.arange(n) / SR
        if kd == 'gear': part += env * .12 * np.sin(2 * np.pi * (110 * pitch + 60 * env) * t)                     # whir
        if kd == 'spring': part += env * .06 * lowpass(rng.standard_normal(n), 30) * (1 + np.sin(2 * np.pi * 7 * t))   # creak
        if kd == 'hiss': part += env * .35 * (rng.standard_normal(n) - lowpass(rng.standard_normal(n), 6))         # bright noise
        if kd == 'water':
            part += env * .3 * lowpass(rng.standard_normal(n), 40)
            for _ in range(int(float(env_f.mean()) * len(env_f) / fps * 6)):
                i = rng.integers(0, n); add(part, i, burst(int(.05 * SR), rng.uniform(300, 800), .015, rng, .05) * env[i] * .8)
        if kd == 'rip': part += env * .5 * rng.standard_normal(n) * (rng.random(n) < .25)
        if kd == 'rumble': part += env * (.25 * np.sin(2 * np.pi * 62 * pitch * t) + .2 * lowpass(rng.standard_normal(n), 120))
        pk = float(np.abs(part).max()) or 1
        out += part / pk * LEVEL[kd]; report.append(f'{gname}={kd}:{evn}')
    pk = float(np.abs(out).max()) or 1
    return out / pk, report


def read_wav(p):
    with wave.open(p) as w:
        sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        if w.getnchannels() > 1: x = x.reshape(-1, w.getnchannels()).mean(1)
    if sr != SR: x = np.interp(np.arange(int(len(x) * SR / sr)) / SR, np.arange(len(x)) / sr, x)
    return x


def main(motion_path, voice, out):
    v = read_wav(voice); m = json.load(open(motion_path))
    n = max(len(v), int(m['seconds'] * SR)); v = np.pad(v, (0, n - len(v)))
    fol, rep = render(m, n)
    env = np.convolve(np.abs(v), np.ones(int(.06 * SR)) / int(.06 * SR), 'same'); env /= env.max() + 1e-9
    mix = v + .34 * fol * (1 - .62 * np.clip(env * 2.2, 0, 1))   # same level and ducking as the old engine's foley
    mix /= max(1.0, float(np.abs(mix).max()) / .95)
    with wave.open(out, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())
    print('PART SOUNDS', ' '.join(rep))


if __name__ == '__main__':
    main(*sys.argv[1:4])
