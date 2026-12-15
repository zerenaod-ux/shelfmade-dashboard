"""Doodles "storybook" style (owner 2026-12-15 06:50: the talking-mouth cut-outs look fake and ugly; start over with a new
story, simple, small and normal movement, clean sound, no waste).

Why this style: every mouth trick failed (moving chins, wrong mouth sizes, double mouths). So nobody talks on screen.
A warm narrator tells a short funny story and Leo and Mia ACT it with real expressions: every shot is a real still
in the Doodles look (free Kaggle FLUX.2 klein, stills only), never a pasted mouth.
Movement is small and always on, so nothing looks stuck:
  * the camera glides slowly in every shot (eased push, pan or pull, never a jump),
  * the characters breathe (a 0.5 % rise of the character layer from the waist, 3.6 s cycle; the layer only ever grows,
    so the original picture underneath is always covered and no edge doubles),
  * shots change with clean cuts on the narrator's words, like a film.
Sound: Kokoro narrator (free, af_heart), the soft plucked music that Geary Town uses, ducked under the voice. No
synth sound effects. Speech is levelled to -16 LUFS.

usage: python make.py STORY.json STILLS_DIR OUT.mp4 [--preview t1,t2]
STORY.json: {"voice": "af_heart", "speed": 0.95, "shots": [{"still": "cookie_close_0", "say": "One cookie.",
             "hold": 0.6, "cam": "push", "breathe": false}, ...]}"""
import json, math, subprocess, sys, tempfile, urllib.request
from pathlib import Path
import numpy as np, cv2

W, H, FPS, SR = 1080, 1920, 30, 24000
HERE = Path(__file__).resolve().parent
KOK = 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/'
LEAD = 0.25   # the first word starts almost at once (hook)


def ease(x): x = min(1., max(0., x)); return x * x * (3 - 2 * x)


def voices(story, tmp):
    import soundfile as sf
    from kokoro_onnx import Kokoro
    for n in ('kokoro-v1.0.int8.onnx', 'voices-v1.0.bin'):
        if not (tmp / n).is_file(): urllib.request.urlretrieve(KOK + n, tmp / n)
    k = Kokoro(str(tmp / 'kokoro-v1.0.int8.onnx'), str(tmp / 'voices-v1.0.bin'))
    out = []
    for s in story['shots']:
        if not s.get('say'): out.append(np.zeros(0, np.float32)); continue
        a, sr = k.create(s['say'], voice=s.get('voice', story['voice']), speed=s.get('speed', story['speed']), lang='en-us')
        a = np.asarray(a, np.float32)
        nz = np.nonzero(np.abs(a) > 0.01)[0]   # trim Kokoro's own silence so cuts land on the words
        a = a[max(0, nz[0] - 240): nz[-1] + 480] if len(nz) else a
        out.append(a)
    return out


def timing(story, clips):
    t, sh = 0., []
    for i, (s, c) in enumerate(zip(story['shots'], clips)):
        pre = LEAD if i == 0 else s.get('pre', 0.15)
        d = pre + len(c) / SR + s.get('hold', 0.5)
        sh.append({**s, 't0': t, 't1': t + d, 'vstart': t + pre})
        t += d
    return sh, t


def matte(img, cache):
    """Leo and Mia's mask (rembg isnet, CPU, free), cached next to the still."""
    if cache.is_file(): return cv2.imread(str(cache), cv2.IMREAD_GRAYSCALE)
    from rembg import remove, new_session
    m = remove(cv2.cvtColor(img, cv2.COLOR_BGR2RGB), session=new_session('isnet-general-use'), only_mask=True)
    m = np.asarray(m); cv2.imwrite(str(cache), m); return m


CAMS = {   # (zoom start, zoom end, centre x start, centre x end, centre y start, centre y end), centres as 0..1 of the picture
    'push': (1.04, 1.12, .5, .5, .5, .48), 'pull': (1.12, 1.04, .5, .5, .48, .5), 'still': (1.05, 1.07, .5, .5, .5, .5),
    'left': (1.10, 1.12, .56, .44, .48, .48), 'right': (1.10, 1.12, .44, .56, .48, .48),
    'pushleo': (1.06, 1.22, .45, .33, .45, .38), 'pushmia': (1.06, 1.22, .55, .67, .45, .40),
    'faces': (1.26, 1.32, .52, .50, .36, .34)}   # 'faces' keeps the counter and plate out of shot


def cam(kind, u, wobble):
    """Small, slow, eased camera: zoom about a moving centre, never past the picture edge, plus a few pixels of hand-held drift."""
    e = ease(u); z0, z1, x0, x1, y0, y1 = CAMS[kind]
    s = z0 + (z1 - z0) * e
    cx = (x0 + (x1 - x0) * e) * W + 2.5 * math.sin(wobble * 0.6); cy = (y0 + (y1 - y0) * e) * H + 2 * math.sin(wobble * 0.43)
    hx, hy = W / (2 * s), H / (2 * s)
    cx = min(max(cx, hx), W - hx); cy = min(max(cy, hy), H - hy)
    return s, cx, cy


def frame(img, char, mask, kind, u, t, breathe):
    out = img
    if breathe and mask is not None:
        b = 1 + 0.005 * (0.5 - 0.5 * math.cos(2 * math.pi * t / 3.6))   # >= 1: always covers the original
        M = np.float32([[b, 0, W / 2 * (1 - b)], [0, b, H * 0.92 * (1 - b)]])   # grows up and out from the waist line
        c = cv2.warpAffine(char, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        m = cv2.warpAffine(mask, M, (W, H), flags=cv2.INTER_LINEAR)
        a = cv2.merge([m, m, m]); out = (img.astype(np.uint16) * (255 - a) + c.astype(np.uint16) * a) // 255
        out = out.astype(np.uint8)
    s, cx, cy = cam(kind, u, t)
    M = np.float32([[s, 0, W / 2 - s * cx], [0, s, H / 2 - s * cy]])
    return cv2.warpAffine(out, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)


def load_still(d, name):
    img = cv2.imread(str(Path(d) / f'{name}.png'))
    img = cv2.resize(img, (round(img.shape[1] * H / img.shape[0]), H), interpolation=cv2.INTER_AREA)
    x = (img.shape[1] - W) // 2
    return img[:, x:x + W].copy()


def music_bed(seconds, voice_env):
    sys.path.insert(0, str(HERE.parent.parent))
    from kids_engine.sound import music
    m = music(seconds + 1, SR)[:int(seconds * SR)]
    m = np.pad(m, (0, int(seconds * SR) - len(m)))
    duck = np.interp(np.arange(len(m)), np.arange(len(voice_env)) * 240, voice_env) if len(voice_env) else 0
    return m * (0.30 - 0.18 * duck)


def main(story_p, stills, out, preview=None):
    story = json.loads(Path(story_p).read_text()); tmp = Path(tempfile.gettempdir()) / 'kok'; tmp.mkdir(exist_ok=True)
    clips = voices(story, tmp)
    shots, total = timing(story, clips)
    n = int(total * SR); voice = np.zeros(n + SR, np.float32)
    for s, c in zip(shots, clips):
        i = int(s['vstart'] * SR); voice[i:i + len(c)] += c / (np.abs(c).max() or 1) * .7
    voice = voice[:n]
    env = np.sqrt(np.convolve(voice ** 2, np.ones(2400) / 2400, 'same'))[::240]
    env = np.clip(env / (env.max() or 1) * 3, 0, 1)
    mix = voice + music_bed(total, env)
    tmpd = Path(tempfile.mkdtemp())
    import soundfile as sf
    sf.write(tmpd / 'mix.wav', mix, SR)
    cache = {}
    for s in shots:
        if s['still'] in cache: continue
        img = load_still(stills, s['still'])
        mk = matte(img, Path(stills) / f"{s['still']}.mask.png") if s.get('breathe', False) else None
        if mk is not None:
            mk = cv2.GaussianBlur(mk, (0, 0), 1.0)
        cache[s['still']] = (img, img, mk)
    times = preview or [i / FPS for i in range(int(total * FPS))]
    if preview:
        for t in times:
            s = next(x for x in shots if x['t0'] <= t < x['t1']); img, ch, mk = cache[s['still']]
            cv2.imwrite(f"{out}.p{t:05.2f}.jpg", frame(img, ch, mk, s.get('cam', 'push'), (t - s['t0']) / (s['t1'] - s['t0']), t, s.get('breathe', False)))
        print('previews', len(times)); return
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-i', str(tmpd / 'mix.wav'), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p',
                           '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart', '-shortest', out], stdin=subprocess.PIPE)
    for t in times:
        s = next(x for x in shots if x['t0'] <= t < x['t1']); img, ch, mk = cache[s['still']]
        ff.stdin.write(frame(img, ch, mk, s.get('cam', 'push'), (t - s['t0']) / (s['t1'] - s['t0']), t, s.get('breathe', False)).tobytes())
    ff.stdin.close(); ff.wait()
    print(f'OK {out} {total:.1f} s, {len(shots)} shots')
    (Path(out).with_suffix('.shots.json')).write_text(json.dumps([{k: v for k, v in s.items()} for s in shots], indent=1))


if __name__ == '__main__':
    a = sys.argv[1:]; pv = None
    if '--preview' in a: i = a.index('--preview'); pv = [float(x) for x in a[i + 1].split(',')]; a = a[:i] + a[i + 2:]
    main(a[0], a[1], a[2], pv)
