"""How It Ticks SOUND IDENTITY (idea D3, built 2026-12-20 by the How It Ticks helper).

Adds three things under the film's sound track (voice + part sounds), all made here with code, so nothing is copyrighted:
  1. a three-note signature: a short bright "tick-ting-ting" chime (A5, C#6, E6, a bell-like tone) at the start and at the end;
  2. a soft whoosh on every cut (each beat start in timeline.json after the first);
  3. one quiet music bed per mood (script field "mood": curious | bright | calm; default curious), a slow pad of two chords.
The bed ducks under the voice (sidechain compression), so the voice stays clear on top.
The level of the whole track is set afterwards by ht3d_mux.louder() to -14 LUFS, unchanged.

Switch: HT3D_IDENTITY=off turns it off. It never blocks a film: any error returns the track unchanged.
Usage: python tools/ht3d_identity.py track.wav timeline.json out.wav [mood]"""
import json, os, subprocess, sys, tempfile, wave
from pathlib import Path
import numpy as np

SR = 24000
SIG_DB, WHOOSH_DB, BED_DB = -16.0, -24.0, -26.0   # levels under the track's own loudness, set by the test of 2026-12-20


def _db(x):
    return 10 ** (x / 20)


def bell(f, dur, sr=SR):
    t = np.arange(int(dur * sr)) / sr
    env = np.exp(-t * 6.0) * np.minimum(1, t / 0.004)
    tone = np.sin(2 * np.pi * f * t) + 0.45 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 10) + 0.2 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t * 18)
    return tone * env


def signature(sr=SR, gap=0.15):
    """Three notes, gap seconds apart, ringing out: about 0.9 s in all (0.15 s apart at the end, 0.06 s at the start so the
    chime is over in a blink and never covers the hook, where viewers leave most: leaving map 2026-12-20)."""
    out = np.zeros(int((0.65 + 2 * gap) * sr))
    for i, f in enumerate((880.0, 1108.7, 1318.5)):
        b = bell(f, 0.6, sr); s = int(i * gap * sr)
        out[s:s + len(b)] += b[:len(out) - s]
    return out / (np.abs(out).max() + 1e-9)


def whoosh(sr=SR, dur=0.35, seed=7):
    rng = np.random.default_rng(seed); n = int(dur * sr); x = rng.standard_normal(n)
    # a rising band of noise: simple one-pole low-pass whose cutoff sweeps up, shaped by a soft rise and fall
    t = np.arange(n) / n; cut = 0.02 + 0.25 * t; y = np.zeros(n); acc = 0.0
    for i in range(n):
        acc += cut[i] * (x[i] - acc); y[i] = acc
    y -= np.convolve(y, np.ones(40) / 40, mode='same')   # remove the low rumble
    env = np.sin(np.pi * t) ** 2
    y = y * env
    return y / (np.abs(y).max() + 1e-9)


CHORDS = {'curious': ((220.0, 261.6, 329.6), (196.0, 246.9, 293.7)),   # A minor -> G
          'bright': ((261.6, 329.6, 392.0), (293.7, 349.2, 440.0)),    # C -> D minor
          'calm': ((174.6, 220.0, 261.6), (196.0, 246.9, 293.7))}      # F -> G


def bed(seconds, mood='curious', sr=SR):
    ch = CHORDS.get(mood, CHORDS['curious']); n = int(seconds * sr); t = np.arange(n) / sr
    out = np.zeros(n); bar = 4.0
    for k in range(int(seconds // bar) + 1):
        a, b = int(k * bar * sr), min(n, int((k + 1) * bar * sr))
        if a >= n: break
        tt = t[a:b] - k * bar
        for f in ch[k % 2]:
            out[a:b] += np.sin(2 * np.pi * f * tt) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.25 * tt))
        out[a:b] *= np.minimum(1, np.minimum(tt / 0.8, (bar - tt) / 0.8))   # soft change between chords
    out *= np.minimum(1, np.minimum(t / 1.5, (seconds - t) / 1.5).clip(0))
    return out / (np.abs(out).max() + 1e-9)


def _read(p):
    with wave.open(p) as w:
        sr, ch = w.getframerate(), w.getnchannels(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    if ch > 1: x = x.reshape(-1, ch).mean(1)
    return x, sr


def _write(p, x, sr):
    with wave.open(p, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())


def add(track, timeline, out, mood='curious'):
    if os.environ.get('HT3D_IDENTITY', 'on') == 'off': return track
    try:
        x, sr = _read(track); n = len(x); secs = n / sr
        rms = float(np.sqrt(np.mean(x[x != 0] ** 2))) if np.any(x) else 0.1
        fx = np.zeros(n)
        sig0 = signature(sr, 0.06) * rms * 2.8 * _db(SIG_DB - 6 + 16)      # start: quick and quieter, under the first word
        fx[:min(n, len(sig0))] += sig0[:n]
        sig = signature(sr) * rms * 2.8 * _db(SIG_DB + 16)
        s = max(0, n - len(sig) - int(0.15 * sr)); fx[s:s + len(sig)] += sig[:n - s]   # end
        tl = json.loads(Path(timeline).read_text()); wh = whoosh(sr) * rms * 2.8 * _db(WHOOSH_DB + 16)
        cuts = [b['start'] for b in tl.get('beats', [])[1:]]
        for c in cuts:
            a = int(max(0, c - 0.2) * sr); fx[a:a + len(wh)] += wh[:max(0, n - a)]
        d = Path(tempfile.mkdtemp()); fxp, bedp = str(d / 'fx.wav'), str(d / 'bed.wav')
        _write(fxp, fx, sr); _write(bedp, bed(secs, mood, sr) * rms * 2.8 * _db(BED_DB + 16), sr)
        # the bed ducks under the voice; signature and whooshes sit on top of both
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', track, '-i', bedp, '-i', fxp, '-filter_complex',
                        '[1:a][0:a]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=300[duck];'
                        '[0:a][duck][2:a]amix=inputs=3:normalize=0:duration=first[m]', '-map', '[m]', '-ar', str(sr), '-ac', '1', out], check=True)
        print('IDENTITY signature start+end, %d whooshes, bed %s' % (len(cuts), mood))
        return out
    except Exception as e:
        print('identity not added:', str(e)[:120]); return track


if __name__ == '__main__':
    add(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else 'curious')
