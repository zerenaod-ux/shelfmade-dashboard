"""ANDREW-ONLY VOICE GATE (owner 2026-12-20: ShelfMade and How It Ticks back to Andrew; "Bella is very not interesting").

How It Ticks has its own gate in content-engine publish/ht3d_voice_gate.py (pitch read inside its timeline's voice windows).
This one is for whole videos with no timeline (ShelfMade whiteboard Shorts): the median pitch of the voiced frames of the
whole sound track. Music and sound effects sit well under the voice, so the median is the narrator's.

Measured 2026-12-20: Andrew (edge en-US-AndrewMultilingualNeural / AndrewNeural, ShelfMade energy chain) 119 to 135 Hz
(gh718 Lao Tzu 134.5 Hz, ShelfMade test build 120 Hz); Bella (Kokoro af_bella) 190 to 205 Hz. Line: above 160 Hz = not
Andrew. When the pitch cannot be measured (too few voiced frames) the gate says nothing: it never blocks on a doubt.

check_file(path) -> None when fine, else a one-line problem.   check_url(url) downloads first (cached per run).
"""
import subprocess, tempfile, urllib.request
from pathlib import Path

ANDREW_MAX_HZ = 160
_CACHE = {}


def median_pitch(path, max_seconds=60):
    import numpy as np
    r = subprocess.run(['ffmpeg', '-v', 'error', '-t', str(max_seconds), '-i', str(path), '-vn', '-ac', '1', '-ar', '16000',
                        '-f', 's16le', '-'], capture_output=True, check=True)
    x = np.frombuffer(r.stdout, np.int16).astype(np.float32) / 32768.0
    sr, fr, ps = 16000, 640, []
    for i in range(0, len(x) - fr, fr):
        s = x[i:i + fr]
        if np.sqrt((s ** 2).mean()) < 0.02: continue
        s = s - s.mean(); c = np.correlate(s, s, 'full')[fr - 1:]
        lo, hi = sr // 400, sr // 70; k = lo + int(np.argmax(c[lo:hi]))
        if c[0] > 0 and c[k] > 0.3 * c[0]: ps.append(sr / k)
    return float(np.median(ps)) if len(ps) >= 30 else None


def check_file(path):
    try:
        hz = median_pitch(path)
    except Exception as e:
        print('VOICE GATE: pitch not measured:', str(e)[:120], flush=True); return None
    print('VOICE GATE: median voice pitch %s Hz' % (round(hz) if hz else 'n/a'), flush=True)
    if hz and hz > ANDREW_MAX_HZ:
        return 'voice is not Andrew (median pitch %d Hz; Andrew measures about 119 to 135 Hz, Bella about 190 to 205)' % hz
    return None


def check_url(url):
    if url in _CACHE: return _CACHE[url]
    try:
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / 'v.mp4'
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'voice-gate'}), timeout=300) as r:
                p.write_bytes(r.read())
            res = check_file(p)
    except Exception as e:
        print('VOICE GATE: could not fetch %s: %s' % (url[-60:], str(e)[:100]), flush=True); res = None
    _CACHE[url] = res
    return res
