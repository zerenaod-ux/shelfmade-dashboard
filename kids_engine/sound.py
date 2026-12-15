"""Geary Town sound (2026-12-15): gentle music and friendly sound effects, all made by code (free, no licence needed).

- Music: a soft plucked ukulele-like loop (C, G, A minor, F) with a light bell on top, about 100 beats a minute.
  It stays quiet under the voice and dips further while someone talks. A beat with "music": "up" (the party) lifts it.
- Effects come from the timeline: each beat lists [name, seconds after the beat starts] (episode JSON "sfx").
  Names: chime, boop, honk, sparkle, whoosh, boing, zoom, pop, fanfare, confetti.
- Part foley: Geary's little wheels whir while he rolls (beats named go*, back, b5), Bea's soft engine hums while she drives in.

mix(timeline, voice, sr) -> float32 stereo array (n, 2) for the whole episode."""
import math

import numpy as np

SR = 48000
NOTE = {'C4': 261.63, 'D4': 293.66, 'E4': 329.63, 'F4': 349.23, 'G4': 392.0, 'A4': 440.0, 'B4': 493.88,
        'C5': 523.25, 'D5': 587.33, 'E5': 659.25, 'G5': 783.99, 'A5': 880.0, 'C6': 1046.5}


def env(n, a=.005, d=.4, sr=SR):
    t = np.arange(n) / sr
    return np.minimum(1, t / a) * np.exp(-t / d)


def pluck(f, dur, sr=SR, d=.35):
    t = np.arange(int(dur * sr)) / sr
    w = np.sin(2 * np.pi * f * t) + .35 * np.sin(4 * np.pi * f * t) + .12 * np.sin(6 * np.pi * f * t)
    return (w * env(len(t), d=d, sr=sr)).astype(np.float32)


def bell(f, dur=1.2, sr=SR):
    t = np.arange(int(dur * sr)) / sr
    w = np.sin(2 * np.pi * f * t) + .4 * np.sin(2 * np.pi * f * 2.76 * t) + .2 * np.sin(2 * np.pi * f * 5.4 * t)
    return (w * env(len(t), d=.45, sr=sr)).astype(np.float32)


def music(seconds, sr=SR, bpm=100):
    out = np.zeros(int(seconds * sr) + sr, np.float32); beat = 60 / bpm
    chords = [('C4', 'E4', 'G4'), ('G4', 'B4', 'D5'), ('A4', 'C5', 'E5'), ('F4', 'A4', 'C5')]
    melody = ['E5', 'G5', 'E5', 'D5', 'D5', 'G5', 'D5', 'C5', 'C5', 'E5', 'A5', 'G5', 'A4', 'C5', 'D5', 'C5']
    i = 0; t = 0.
    while t < seconds:
        ch = chords[(i // 8) % 4]
        for j, nm in enumerate(ch if i % 2 == 0 else ch[::-1]):
            s0 = int((t + j * beat / 6) * sr); p = pluck(NOTE[nm] / 2, beat * 1.6, sr) * .22
            out[s0:s0 + len(p)] += p[:len(out) - s0]
        if i % 4 == 0:
            s0 = int(t * sr); b = bell(NOTE[melody[(i // 4) % len(melody)]], 1.4, sr) * .07
            out[s0:s0 + len(b)] += b[:len(out) - s0]
        t += beat; i += 1
    return out[:int(seconds * sr)]


def tone(f0, f1, dur, sr=SR, d=.2, shape='sine'):
    t = np.arange(int(dur * sr)) / sr; f = f0 * (f1 / f0) ** (t / dur); ph = 2 * np.pi * np.cumsum(f) / sr
    w = np.sin(ph) if shape == 'sine' else np.sign(np.sin(ph)) * .4 + np.sin(ph) * .6
    return (w * env(len(t), .004, d, sr)).astype(np.float32)


def noise(dur, sr=SR, smooth=40, seed=1):
    x = np.random.default_rng(seed).standard_normal(int(dur * sr)).astype(np.float32)
    return np.convolve(x, np.ones(smooth) / smooth, 'same').astype(np.float32)


def seq(parts, sr=SR):
    n = max(int(t * sr) + len(c) for t, c in parts); out = np.zeros(n, np.float32)
    for t, c in parts: out[int(t * sr):int(t * sr) + len(c)] += c
    return out


def honk(sr=SR):   # Bea's friendly beep beep
    b = lambda: (tone(440, 440, .16, sr, .5, 'square') + tone(554, 554, .16, sr, .5, 'square')) * .3
    return seq([(0, b()), (.24, b())], sr)


def place(buf, clip, t, gain=1.):
    s0 = int(max(t, 0) * SR)
    if s0 >= len(buf): return
    c = clip[:len(buf) - s0] * gain
    buf[s0:s0 + len(c)] += c


def _splash(n):
    k = int(.8 * SR); a = noise(.8, smooth=6)[:k] * np.exp(-np.arange(k) / (.25 * SR)) * .7
    b = seq([(.05 + .11 * j, bell([n['G5'], n['C6'], n['E5'], n['A5'], n['C6']][j], .25) * .12) for j in range(5)])
    out = np.zeros(k, np.float32); out[:len(a)] += a; m = min(k, len(b)); out[:m] += b[:m]; return out * .5


def clips():
    n = NOTE; wh = noise(.9) * np.sin(np.pi * np.arange(int(.9 * SR)) / int(.9 * SR)) ** 2 * 1.6
    return {
        'chime': seq([(0, bell(n['E5'], .9) * .3), (.12, bell(n['C6'], 1.0) * .25)]),
        'boop': tone(520, 380, .22, d=.08) * .5,
        'honk': honk(),
        'sparkle': seq([(j * .07, bell(n[k], .8) * .18) for j, k in enumerate(('C6', 'G5', 'E5', 'C6'))]),
        'whoosh': wh * .5,
        'boing': (tone(180, 420, .35, d=.25) * (1 + .5 * np.sin(2 * np.pi * 14 * np.arange(int(.35 * SR)) / SR))) * .35,
        'zoom': (tone(300, 900, .45, d=.3) * .25 + noise(.45, smooth=20) * .15),
        'pop': tone(700, 200, .09, d=.03) * .6,
        'fanfare': seq([(0, pluck(n['C5'], .3) * .4), (.15, pluck(n['E5'], .3) * .4), (.3, pluck(n['G5'], .3) * .4),
                        (.45, bell(n['C6'], 1.2) * .35), (.45, pluck(n['C5'], .8) * .3)]),
        'splash': _splash(n),   # 2026-12-15 car wash
        'confetti': seq([(0, bell(n['C6'], 1.0) * .25)] + [(.05 + .09 * k, tone(900 - 40 * k, 300, .08, d=.03) * .3) for k in range(10)]),
    }


NAMES = ('chime', 'boop', 'honk', 'sparkle', 'whoosh', 'boing', 'zoom', 'pop', 'fanfare', 'confetti', 'splash')


def events(tl):
    """(time, clip name, gain) from the timeline's per-beat sfx lists."""
    ev = []
    for b in tl['beats']:
        for name, off in b.get('sfx', []):
            if name not in NAMES: raise ValueError('unknown sound effect %r in beat %s' % (name, b['action']))
            ev.append((b['start'] + float(off), name, 1.))
    return ev


def rolling(tl, n, sr=SR):
    """Part foley: Geary's wheel whir while he rolls, Bea's engine while she drives in."""
    out = np.zeros(n, np.float32); t = np.arange(n) / sr
    whir = (np.sin(2 * np.pi * 210 * t) * .5 + np.sin(2 * np.pi * 420 * t) * .25) * (1 + .4 * np.sin(2 * np.pi * 11 * t))
    hum = (np.sin(2 * np.pi * 70 * t) + .5 * np.sin(2 * np.pi * 140 * t)) * (1 + .3 * np.sin(2 * np.pi * 9 * t))
    for b in tl['beats']:
        a = b['action']
        if a.startswith('go') or a in ('back', 'b5'): src, g = whir, .05
        elif a == 'bea_arrive': src, g = hum, .08
        else: continue
        i0, i1 = int(b['start'] * sr), min(n, int(b['end'] * sr)); m = i1 - i0
        if m <= 0: continue
        e = np.minimum(1, np.minimum(np.arange(m), m - np.arange(m)) / (.3 * sr))
        out[i0:i1] += src[i0:i1] * e * g
    return out


def resample(x, sr_in, sr_out=SR):
    if sr_in == sr_out: return x.astype(np.float32)
    n = int(len(x) * sr_out / sr_in)
    return np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype(np.float32)


def mix(tl, voice, sr_voice):
    v = resample(voice, sr_voice); n = max(len(v), int(tl['seconds'] * SR))
    v = np.pad(v, (0, n - len(v)))
    m = music(n / SR)[:n]; m = np.pad(m, (0, n - len(m)))
    lvl = np.abs(v); k = int(.25 * SR); lvl = np.convolve(lvl, np.ones(k) / k, 'same'); lvl /= max(lvl.max(), 1e-6)
    m *= (1 - .6 * np.clip(lvl * 4, 0, 1))   # duck under the voice
    up = np.ones(n, np.float32)
    for b in tl['beats']:
        if b.get('music') == 'up':
            i0, i1 = int(b['start'] * SR), min(n, int(b['end'] * SR)); r = np.linspace(1, 2.6, min(SR, i1 - i0))
            up[i0:i1] = 2.6; up[i0:i0 + len(r)] = r
    fx = np.zeros(n, np.float32); C = clips()
    for t, name, g in events(tl): place(fx, C[name], t, g)
    fx += rolling(tl, n)
    out = v * 1.0 + m * .12 * up + fx * .55
    peak = np.abs(out).max()
    if peak > .98: out = out * (.98 / peak)
    return np.stack([out, out], 1).astype(np.float32)
