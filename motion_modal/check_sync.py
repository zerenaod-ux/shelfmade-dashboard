"""MOUTH_MATCH check (owner 2026-12-12: each character's words must always come out of that character's mouth).
For each face (Leo = left, Mia = right) it measures how much the mouth area changes frame to frame, and compares that with
each voice track's loudness. Passes only if Leo's mouth follows Leo's track more than Mia's, and Mia's follows Mia's.
Usage: python check_sync.py clip.mp4 leo.wav mia.wav  -> prints JSON, exit 1 on a swap or no reliable faces."""
import json, sys
from pathlib import Path
import cv2, numpy as np, soundfile as sf
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'doodles_engine')); import fastlip

def track_env(path, fps, n):
    a, sr = sf.read(path, dtype='float32')
    if a.ndim > 1: a = a.mean(1)
    hop = sr / fps
    return np.array([np.sqrt(np.mean(a[int(i * hop):int((i + 1) * hop)] ** 2)) if int(i * hop) < len(a) else 0.0 for i in range(n)])

def main(clip, leo_wav, mia_wav):
    cap = cv2.VideoCapture(clip); fps = cap.get(cv2.CAP_PROP_FPS) or 25; frames = []
    while True:
        ok, f = cap.read()
        if not ok: break
        frames.append(cv2.cvtColor(f, cv2.COLOR_BGR2RGB))
    n = len(frames); W = frames[0].shape[1]
    motion = {'leo': np.zeros(n), 'mia': np.zeros(n)}; found = {'leo': 0, 'mia': 0}; prev = {}
    for i, fr in enumerate(frames):
        faces = fastlip.detect(fr)
        for who in ('leo', 'mia'):
            f = fastlip.pick(faces, who, W)
            if not f: prev.pop(who, None); continue
            g = fastlip.mouth_geom(f); r = int(max(6, g['mw'] * .8))
            x0, y0 = int(g['cx'] - r), int(g['cy'] - r * .6); crop = fr[max(0, y0):y0 + int(r * 1.5), max(0, x0):x0 + 2 * r]
            if crop.size == 0: continue
            crop = cv2.resize(cv2.cvtColor(crop, cv2.COLOR_RGB2GRAY), (48, 36)).astype('float32')
            if who in prev: motion[who][i] = float(np.abs(crop - prev[who]).mean())
            prev[who] = crop; found[who] += 1
    env = {'leo': track_env(leo_wav, fps, n), 'mia': track_env(mia_wav, fps, n)}
    sm = lambda x: np.convolve(x, np.ones(5) / 5, 'same')
    c = {f'{face}_vs_{voice}': float(np.corrcoef(sm(motion[face]), sm(env[voice]))[0, 1]) for face in motion for voice in env}
    ok = found['leo'] > .5 * n and found['mia'] > .5 * n and c['leo_vs_leo'] > c['leo_vs_mia'] and c['mia_vs_mia'] > c['mia_vs_leo']
    res = {'pass': bool(ok), 'frames': n, 'faces_found': found, 'corr': {k: round(v, 3) for k, v in c.items()}}
    print(json.dumps(res)); return res

if __name__ == '__main__':
    sys.exit(0 if main(*sys.argv[1:4])['pass'] else 1)
