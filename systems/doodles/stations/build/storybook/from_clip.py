"""OWN LANE COPY (2026-12-20, road plan Phase 1 step A, step 2): copied from doodles_engine/storybook; that folder
stays as the parked original until this copy is proven on a real build and ENGINE in ../build.py points here.
Eritrean Doodles clip test (2026-12-15): rebuild a real comedy clip as a storybook film. The original voice track is
kept whole (light denoise, -16 LUFS, stereo); each shot of the clip becomes one cartoon still (free Kaggle FLUX.2 klein
edit of that shot's key frame, so the pose and expression match), cut at the clip's own cut times, with the storybook
camera moves. usage: python from_clip.py SHOTS.json STILLS_DIR VOICE.wav OUT.mp4 [--preview t1,t2]
SHOTS.json: {"shots": [{"still": "s01_0", "t0": 0, "t1": 2.6, "cam": "push"}, ...], "end_card": "Voice: ..."}"""
import json, subprocess, sys
from pathlib import Path
import cv2, numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from make import W, H, FPS, frame, load_still


def end_card(img, text, a):
    out = img.copy(); ov = out.copy()
    cv2.rectangle(ov, (0, H - 260), (W, H - 120), (20, 20, 20), -1)
    out = cv2.addWeighted(ov, 0.55 * a, out, 1 - 0.55 * a, 0)
    sz = cv2.getTextSize(text, cv2.FONT_HERSHEY_DUPLEX, 1.25, 2)[0]
    col = tuple(int(255 * a) for _ in range(3))
    cv2.putText(out, text, ((W - sz[0]) // 2, H - 175), cv2.FONT_HERSHEY_DUPLEX, 1.25, col, 2, cv2.LINE_AA)
    return out


def main(shots_p, stills, voice, out, preview=None):
    J = json.loads(Path(shots_p).read_text()); shots = J['shots']; total = shots[-1]['t1']
    cache = {s['still']: load_still(stills, s['still']) for s in shots}
    def at(t):
        s = next((x for x in shots if x['t0'] <= t < x['t1']), shots[-1])
        f = frame(cache[s['still']], None, None, s.get('cam', 'push'), (t - s['t0']) / (s['t1'] - s['t0']), t, False)
        if J.get('end_card') and t > total - J.get('card_sec', 3.0):
            f = end_card(f, J['end_card'], min(1., (t - (total - J.get('card_sec', 3.0))) / 0.4))
        return f
    if preview:
        for t in preview: cv2.imwrite(f'{out}.p{t:05.2f}.jpg', at(t))
        return
    p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-i', voice, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p',
                          '-c:a', 'aac', '-b:a', '192k', '-ac', '2', '-ar', '48000', '-movflags', '+faststart', '-t', f'{total:.3f}', out], stdin=subprocess.PIPE)
    for i in range(int(total * FPS)): p.stdin.write(at(i / FPS).tobytes())
    p.stdin.close(); p.wait()


if __name__ == '__main__':
    a = sys.argv[1:]; pv = None
    if '--preview' in a: i = a.index('--preview'); pv = [float(x) for x in a[i + 1].split(',')]; a = a[:i]
    main(*a, preview=pv)
