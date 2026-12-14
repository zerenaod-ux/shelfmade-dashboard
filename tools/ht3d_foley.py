"""Machine sounds for the 3D films (owner 2026-12-14: the 3D videos lost the clack/tick/grr the old engine had).
The old engine reads each part's motion from its machine module. A Blender film has no such module, so the motion is
measured from the rendered picture itself: three regions of the frame (top, middle, bottom of the centre) each give a
motion channel; content-engine's foley code (tools/ce_foley.py) turns their travel into ticks, clunks at starts, clacks at
stops and a soft hum while parts move. Usage: python tools/ht3d_foley.py film.mp4 voice.wav out.wav"""
import subprocess, sys, wave
import numpy as np
sys.path.insert(0, __import__('os').path.dirname(__file__))
import ce_foley as F

W, H = 90, 160


def motion_channels(film, fps=24):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', film, '-vf', f'scale={W}:{H},format=gray', '-f', 'rawvideo', '-'], capture_output=True, check=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, H, W).astype(np.float32)
    d = np.abs(np.diff(fr, axis=0))
    cx = slice(W // 5, W - W // 5)
    regions = [d[:, H // 6:H // 2, cx], d[:, H // 3:2 * H // 3, cx], d[:, H // 2:5 * H // 6, cx]]
    chans = []
    for r in regions:
        m = r.mean(axis=(1, 2))
        m = np.clip(m - np.percentile(m, 35), 0, None)        # slow camera drift is background, not a moving part
        cuts = m > np.percentile(m, 99.5) * 0.9               # a hard cut is one huge frame, not motion
        m[cuts] = 0
        m = np.convolve(m, np.ones(6) / 6, 'same')             # 0.25 s smoothing: one sound per real move, not per frame
        chans.append(np.concatenate([[0], np.cumsum(m)]))
    return chans, len(fr) / fps


class Shim:
    """Looks like a content-engine machine module: state(t) returns each channel's travel so far."""
    def __init__(self, chans, fps=24): self.c, self.fps = chans, fps
    def state(self, t, tl):
        x = t * self.fps   # linear between frames: steps would read as a start/stop on every frame
        return {f'part{k}': float(np.interp(x, np.arange(len(c)), c)) for k, c in enumerate(self.c)}


def read_wav(p):
    with wave.open(p) as w:
        sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        if w.getnchannels() > 1: x = x.reshape(-1, w.getnchannels()).mean(1)
    return x, sr


def main(film, voice, out):
    chans, dur = motion_channels(film)
    v, sr = read_wav(voice)
    if sr != F.SR:
        v = np.interp(np.arange(int(len(v) * F.SR / sr)) / F.SR, np.arange(len(v)) / sr, v); sr = F.SR
    fol = F.render(Shim(chans), {'duration': max(dur, len(v) / sr)}, seed=film)
    mixed = F.mix(v, fol, sr)
    mixed = mixed / max(1.0, float(np.abs(mixed).max()) / 0.95)
    with wave.open(out, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((mixed * 32767).astype(np.int16).tobytes())
    ev = F.events(Shim(chans), {'duration': dur})
    print(f'FOLEY {len(ev)} sounds ({sum(1 for e in ev if e[1] == "tick")} ticks) over {dur:.1f} s')


if __name__ == '__main__':
    main(*sys.argv[1:4])
