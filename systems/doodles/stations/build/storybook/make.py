"""OWN LANE COPY (2026-12-20, road plan Phase 1 step A, step 2): copied from doodles_engine/storybook; that folder
stays as the parked original until this copy is proven on a real build and ENGINE in ../build.py points here.
Doodles "storybook" style (owner 2026-12-15 06:50: the talking-mouth cut-outs look fake and ugly; start over with a new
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
PUNCH PACE (2026-12-16, owner: "always post, improve instead of stopping"; YouTube study run 49782433214: viewers watched
26% of each Doodles Short and only 35% were real views, so the slow start and long held shots lost them). With
story "pace": "punch" (the daily default since then):
  * shot 1 is a FLASH-FORWARD: the payoff picture with a short tease line ("How did this happen?" style) in the first
    1 to 2 seconds, then the story from the start;
  * every shot is cut into beats of at most 1.4 s, and each beat has its own framing found from the real faces in the
    still (OpenCV face finder, haar_face_alt2.xml): Leo close, Mia close, both faces, or wide; the camera keeps moving
    inside every beat, so no picture is held still for long;
  * faces are big: single-face beats frame one face at about 40 % of the screen width;
  * the narrator keeps the same voice with tighter pauses (speed 1.0, 0.3 s after a line, a 0.3 s beat before the twist and the punchline) and the last shot ends on the same picture and framing as
    the first frame, so the Short loops.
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
    punch = story.get('pace') == 'punch'
    for i, (s, c) in enumerate(zip(story['shots'], clips)):
        pre = (0.08 if punch else LEAD) if i == 0 else s.get('pre', 0.06 if punch else 0.15)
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


BEAT = 1.4   # punch pace: longest time one framing stays on screen


def faces(img):
    """Leo (left) and Mia (right) face boxes as (cx, cy, w) in pixels, from OpenCV's free face finder. None if not found."""
    p = HERE / 'haar_face_alt2.xml'   # bundled copy (Intel open source license inside), so any OpenCV build works
    # 2026-12-16: some OpenCV builds ship without the face finder. Never stop the daily video for that:
    # fall back to plain framing (owner rule: always keep posting).
    if not hasattr(cv2, 'CascadeClassifier'): return None, None
    c = cv2.CascadeClassifier(str(p))
    if c.empty(): return None, None
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    fs = [(x + w / 2, y + h / 2, w) for x, y, w, h in c.detectMultiScale(g, 1.1, 4, minSize=(W // 12, W // 12))
          if w >= 0.12 * W and y + h / 2 < 0.55 * H]
    left = max([f for f in fs if f[0] < W / 2], key=lambda f: f[2], default=None)
    right = max([f for f in fs if f[0] >= W / 2], key=lambda f: f[2], default=None)
    return left, right


def framing(kind, fl, fr):
    """(zoom, cx, cy) for a framing: 'leo', 'mia', 'both' or 'wide', aimed at the real faces."""
    fl = fl or (0.36 * W, 0.27 * H, 0.22 * W); fr = fr or (0.68 * W, 0.34 * H, 0.21 * W)
    if kind in ('leo', 'mia'):
        f, o = (fl, fr) if kind == 'leo' else (fr, fl)
        z = min(1.85, max(1.2, 0.42 * W / f[2])); hw = W / (2 * z); cx = f[0]
        if kind == 'leo': edge = o[0] - o[2] / 2; cx = min(cx, max(f[0] - 0.10 * W, edge - hw - 0.01 * W))   # never half a face at the edge
        else: edge = o[0] + o[2] / 2; cx = max(cx, min(f[0] + 0.10 * W, edge + hw + 0.01 * W))
        return z, cx, f[1] + 0.12 * H / z
    if kind == 'both':
        span = abs(fr[0] - fl[0]) + (fl[2] + fr[2]) / 2
        z = min(1.7, max(1.1, 0.86 * W / span))
        return z, (fl[0] + fr[0]) / 2, (fl[1] + fr[1]) / 2 + 0.16 * H / z
    # FULL (2026-12-22): a close-up of an object has no faces, so aiming at faces zoomed past the object (spider Short
    # 20261222-f9cf: the spider and the ladybug were cut off at the edge). 'full' keeps the whole picture in view. A shot may
    # also name its own spot: "frame": [zoom, x, y] with x and y as 0..1 of the picture, for a small prop at the edge.
    if kind == 'full': return 1.05, W / 2, H / 2
    if isinstance(kind, (list, tuple)): return float(kind[0]), kind[1] * W, kind[2] * H
    return 1.06, W / 2, (fl[1] + fr[1]) / 2 + 0.30 * H / 1.06


def punch_frame(img, z, cx, cy):
    hx, hy = W / (2 * z), H / (2 * z)
    cx = min(max(cx, hx), W - hx); cy = min(max(cy, hy), H - hy)
    M = np.float32([[z, 0, W / 2 - z * cx], [0, z, H / 2 - z * cy]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)


HINT = {'pushleo': ['leo', 'both', 'leo'], 'pushmia': ['mia', 'both', 'mia'], 'faces': ['both', 'leo', 'mia'],
        'push': ['both', 'leo', 'mia'], 'pull': ['wide', 'both', 'mia'], 'still': ['both', 'mia', 'leo'],
        'left': ['leo', 'both', 'mia'], 'right': ['mia', 'both', 'leo']}


def beats(shots, face_of):
    """Cut every shot into beats of at most BEAT seconds, each with its own framing and a small push or pull."""
    out, prev = [], None
    for i, s in enumerate(shots):
        d = s['t1'] - s['t0']; n = max(1, math.ceil(d / BEAT - 1e-6))
        order = HINT.get(s.get('cam', 'push'), HINT['push'])
        if s.get('frame') == 'full': order = ['full']                    # nobody in the picture: never cut to a face
        elif isinstance(s.get('frame'), list): order = [s['frame']] if not isinstance(s['frame'][0], (list, str)) else list(s['frame'])
        elif s.get('frame'): order = [s['frame']] + [o for o in order if o != s['frame']]
        if order[0] == prev and n == 1 and len(order) > 1 and s['still'] == shots[i - 1]['still']: order = order[1:] + order[:1]
        fl, fr = face_of[s['still']]
        for k in range(n):
            kind = order[k % len(order)]
            z, cx, cy = framing(kind, fl, fr)
            a, b = s['t0'] + d * k / n, s['t0'] + d * (k + 1) / n
            out.append({'t0': a, 't1': b, 'still': s['still'], 'kind': kind, 'z': z, 'cx': cx, 'cy': cy,
                        'dir': 1 if (len(out) % 2 == 0) else -1})
            prev = kind
    # loop: the first beat and the last beat show the same picture and framing; the last one pulls back to where the first starts
    if len(out) > 1 and out[0]['still'] == out[-1]['still']:
        out[-1].update({k: out[0][k] for k in ('kind', 'z', 'cx', 'cy')}); out[0]['dir'] = 1; out[-1]['dir'] = -1
    return out


def beat_frame(img, b, t):
    u = ease((t - b['t0']) / max(1e-6, b['t1'] - b['t0']))
    snap = 1 - min(1, (t - b['t0']) / 0.22)   # a quick little punch-in at each cut
    z = b['z'] * ((0.97 + 0.07 * u) if b['dir'] > 0 else (1.04 - 0.07 * u)) * (1 - 0.025 * snap * snap)
    return punch_frame(img, z, b['cx'] + 6 * math.sin(t * 0.7), b['cy'] + 4 * math.sin(t * 0.5))


def load_still(d, name):
    img = cv2.imread(str(Path(d) / f'{name}.png'))
    img = cv2.resize(img, (round(img.shape[1] * H / img.shape[0]), H), interpolation=cv2.INTER_AREA)
    x = (img.shape[1] - W) // 2
    return img[:, x:x + W].copy()


def music_bed(seconds, voice_env):
    sys.path.insert(0, str(HERE.parents[4]))   # own lane copy: repo root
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
    if story.get('pace') == 'punch':
        face_of = {}
        master = cache.get('master_0', next(iter(cache.values())))[0]
        mf = faces(master)
        for k, v in cache.items():
            fl, fr = faces(v[0]); face_of[k] = (fl or mf[0], fr or mf[1])
        bs = beats(shots, face_of)
        hb = None   # HOLD BEAT (2026-12-20): systems/doodles/stations/build/hold.py; switch in systems/doodles/rules.yml
        try:
            sys.path.insert(0, str(HERE.parent))   # own lane copy: hold.py sits next to this folder
            import hold as _hold
            if _hold.on(): hb = _hold.Beat(shots, W, H); print('HOLD BEAT on', hb.info(), flush=True)
            else: print('HOLD BEAT off', flush=True)
        except Exception as e:
            print('HOLD BEAT skipped:', str(e)[:200], flush=True); hb = None
        def render(t):
            b = next((x for x in bs if x['t0'] <= t < x['t1']), bs[-1]); f = beat_frame(cache[b['still']][0], b, t)
            if not hb: return f
            try: return hb.draw(f, t)
            except Exception as e:   # the hold beat may never break a build: drop it for this frame and say so once
                if not getattr(render, 'warned', False): print('HOLD BEAT draw failed, frame left plain:', str(e)[:160], flush=True); render.warned = True
                return f
        if preview:
            for t in times: cv2.imwrite(f"{out}.p{t:05.2f}.jpg", render(t))
            print('previews', len(times)); return
        ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                               '-i', str(tmpd / 'mix.wav'), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p',
                               '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart', '-shortest', out], stdin=subprocess.PIPE)
        for t in times: ff.stdin.write(render(t).tobytes())
        ff.stdin.close(); ff.wait()
        print(f'OK {out} {total:.1f} s, {len(shots)} shots, {len(bs)} beats (punch pace)')
        Path(out).with_suffix('.shots.json').write_text(json.dumps({'shots': shots, 'beats': bs, 'hold': hb.info() if hb else {'hold_beat': False}}, indent=1, default=float))
        return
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
