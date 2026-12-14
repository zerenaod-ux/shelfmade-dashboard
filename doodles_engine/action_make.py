"""SPLIT engine (owner 2026-12-12): action shots move, talking shots keep matched mouths.
After Kaggle makes the voices and the picture, this asks Modal (owner's free credit) for short moving clips of the ACTION shots only,
made from the story picture with Wan2.2-TI2V-5B, mouths closed. The normal renderer then plays those clips for those shots and keeps
the old lip-synced close-ups for the rest. Any failure just leaves the old render. Spend is recorded in the same ledger as TALK.
Usage: python action_make.py <workdir>"""
import json, os, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parent; sys.path.insert(0, str(HERE))
import talk_make as T
NEG = ('different clothes, clothes change colour, different hoodie, different sweater, fast motion, jerky, sped up, exaggerated, talking, open mouth, teeth, lip movement, static, frozen, blurry, deformed face, face changes, different person, extra fingers, '
       'extra limbs, morphing, new room, scene change, text, watermark')
def log(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)

def faces_ok(path, n=8):
    import cv2, fastlip
    cap = cv2.VideoCapture(str(path)); tot = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 1; good = 0
    for k in range(n):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(k * (tot - 1) / max(1, n - 1))); ok, f = cap.read()
        if not ok: continue
        rgb = cv2.cvtColor(f, cv2.COLOR_BGR2RGB); faces = fastlip.detect(rgb); W = rgb.shape[1]
        good += bool(fastlip.pick(faces, 'leo', W)) and bool(fastlip.pick(faces, 'mia', W))
    return good >= n - 2

def sharpness(rgb):
    """Face detail (Laplacian variance on a 128 px face crop) for Leo and Mia."""
    import cv2, fastlip
    faces = fastlip.detect(rgb); W = rgb.shape[1]; out = {}
    for who in ('leo', 'mia'):
        f = fastlip.pick(faces, who, W)
        if not f: out[who] = None; continue
        x, y, w, h = int(f['x']), int(f['y']), int(f['w']), int(f['h'])
        g = rgb[max(0, y):y + h, max(0, x):x + w]
        out[who] = None if g.size == 0 else float(cv2.Laplacian(cv2.resize(cv2.cvtColor(g, cv2.COLOR_RGB2GRAY), (128, 128)), cv2.CV_64F).var())
    return out

SHARP_MIN = 0.2   # measured 2026-12-13: blurred faces 0.04-0.16 of the story picture's detail; a good moving clip stays above 0.3

def torsos(rgb):
    """Median colour (Lab a,b) of each character's top, found below their face."""
    import cv2, numpy as np, fastlip
    faces = fastlip.detect(rgb); W = rgb.shape[1]; out = {}
    for who in ('leo', 'mia'):
        f = fastlip.pick(faces, who, W)
        if not f: out[who] = None; continue
        x, y, w, h = int(f['x']), int(f['y']), int(f['w']), int(f['h']); y0 = y + int(1.7 * h)
        patch = rgb[max(0, y0):y0 + int(1.3 * h), max(0, x):x + w]
        out[who] = None if patch.size == 0 else np.median(cv2.cvtColor(patch, cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(float), 0)
    return out

CLOTHES_MAX = 18.0   # measured 2026-12-13: a gray hoodie turning yellow = 28; normal moving frames 0-11

def same_characters(path, still, n=8):
    """CHARACTER_CHECK (owner 2026-12-13): clothes must keep their colours through the clip, compared with the story picture."""
    import cv2, numpy as np
    img = cv2.cvtColor(cv2.imread(str(still)), cv2.COLOR_BGR2RGB); ref = torsos(img); ref_sharp = sharpness(img)
    cap = cv2.VideoCapture(str(path)); tot = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 1; worst = 0.0; blur = 1.0
    for k in range(n):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(k * (tot - 1) / max(1, n - 1))); ok, f = cap.read()
        if not ok: continue
        rgb = cv2.cvtColor(f, cv2.COLOR_BGR2RGB); o = torsos(rgb); sh = sharpness(rgb)
        for who in o:
            if o[who] is not None and ref.get(who) is not None: worst = max(worst, float(np.linalg.norm(o[who][1:] - ref[who][1:])))
            if sh.get(who) is not None and ref_sharp.get(who): blur = min(blur, sh[who] / ref_sharp[who])   # BLUR_CHECK (owner 2026-12-13: blurred Leo)
    return worst <= CLOTHES_MAX and blur >= SHARP_MIN, (round(worst, 1), round(blur, 2))

def pick(st):
    """Action shots. 2026-12-13 owner: every shot moves (at most 6), each with its own action, so Leo and Mia do more than stand face to face."""
    return [i for i, _ in enumerate(st.get('shots', []))][:int(os.environ.get('DOODLES_ACTION_SHOTS', '6'))]

def main(work):
    work = Path(work); st = json.loads((work / 'story.json').read_text()); L = T.ledger()
    # Each action shot adds a silent beat of up to 3 s before its lines; only as many as still fit the 40 s limit.
    import render, dialogue_quality as Q
    _st, _tl, total = render.dialogue_timeline(work)
    room = int(max(0.0, Q.MAX_SECONDS - 0.5 - total) // render.ACTION_BEAT_MAX)
    shots = pick(st)[:room]
    if not shots: raise SystemExit(f'no room for action beats ({total:.1f} s of dialogue)')
    est_s = 120 + 75 * len(shots); est_usd = est_s * T.PRICE['L40S']
    log(f'ACTION plan: shots {shots}, about {est_s / 60:.0f} GPU min (${est_usd:.2f}); month so far ${T.month_spent(L):.2f} of ${T.MONTH_CAP:.0f}')
    if T.month_spent(L) + est_usd > T.MONTH_CAP: raise SystemExit('the free monthly credit would run out; old render only')
    jobs = [{'si': i, 'neg': NEG, 'frames': 81, 'steps': 30,
             'prompt': ('Pixar style 3D cartoon animation of the same boy (left) and girl (right) exactly as in the picture: the same faces, hair, clothes and colours, in this same place. '
                        + str(st['shots'][i].get('scene', '')).strip().rstrip('.') +
                        '. They act it out with their whole bodies (hands, arms, steps, props), natural human movement at normal real-life speed, smooth, no fast or jerky motion; '
                        'both stay large and fully visible with faces toward the camera, mouths closed (nobody talks in this moment), the camera holds still.')} for i in shots]
    (work / 'action-jobs.json').write_text(json.dumps(jobs))
    os.environ['DOODLES_ACTION_TIMEOUT'] = str(int(min(T.MAX_GPU_MIN * 60, est_s * 2 + 300)))
    t = time.time()
    r = subprocess.run(['modal', 'run', str(ROOT / 'motion_modal/action.py'), '--image', str(work / 'shot_00.png'), '--jobs', str(work / 'action-jobs.json'),
                        '--outdir', str(work)], capture_output=True, text=True, timeout=2 * 3600)
    txt = r.stdout + r.stderr; log('\n'.join(x for x in txt.splitlines() if x.lstrip().startswith('[') or 'GPU job' in x or 'Error' in x)[-3000:])
    import re
    m = re.search(r'GPU job seconds: (\d+)', txt); gpu_s = int(m.group(1)) if m else int(min(time.time() - t, float(os.environ['DOODLES_ACTION_TIMEOUT'])))
    def check():
        for p in sorted(work.glob('motion_*.mp4')):   # FACE_CHECK and CHARACTER_CHECK, or that shot stays still
            if not faces_ok(p): log('dropped', p.name, '(faces not steady)'); p.unlink(); continue
            ok, d = same_characters(p, work / 'shot_00.png')
            if not ok: log('dropped', p.name, f'(clothes changed or face blurred: colour change, sharpness {d})'); p.unlink()
    check()
    # FIRST_SHOT (owner 2026-12-13): the video must move in its first second. If shot 1's clip was dropped, make it once more.
    # 2026-12-14: run 49208819421 lost its opening shot twice to blur (sharpness 0.06). Big whole-body moves blur the faces,
    # so the remakes (up to 2) ask for a smaller, slower move with the upper body, and a new seed each time.
    calm = (' For this opening moment keep the movement small and slow: upper body and hands only, feet stay planted, '
            'faces stay sharp and still in focus. Keep both characters exactly the same.')
    for k in range(2):
        if not (0 in shots and not (work / 'motion_00.mp4').is_file()): break
        (work / 'action-jobs.json').write_text(json.dumps([dict(jobs[0], prompt=jobs[0]['prompt'] + calm, seed=1000 + 17 * (k + 1))]))
        r2 = subprocess.run(['modal', 'run', str(ROOT / 'motion_modal/action.py'), '--image', str(work / 'shot_00.png'), '--jobs', str(work / 'action-jobs.json'),
                             '--outdir', str(work)], capture_output=True, text=True, timeout=3600)
        m2 = re.search(r'GPU job seconds: (\d+)', r2.stdout + r2.stderr); gpu_s += int(m2.group(1)) if m2 else 120
        check(); log(f'first shot remake {k + 1}:', 'ok' if (work / 'motion_00.mp4').is_file() else 'failed')
    if 0 in shots and not (work / 'motion_00.mp4').is_file():
        T.charge(L, gpu_s, 0.0, False, 'first shot would not move'); raise SystemExit('FIRST_SHOT: the opening shot would not move; held')
    # 2026-12-14 (run 49365439754): 5 of 6 action clips were dropped (clothes colour or blur), so the Short came out 31 s and
    # mostly face to face. Remake every dropped action shot ONCE, in one GPU call, with the same action done slower and
    # closer (the calm version saved the opening shot) and a new seed.
    gone = [j for j in jobs if j['si'] != 0 and not (work / f"motion_{j['si']:02d}.mp4").is_file()]
    if gone and os.environ.get('DOODLES_ACTION_REMAKE', '1') == '1' and T.month_spent(L) + 0.06 * len(gone) < T.MONTH_CAP:
        slow = (' Do the same action but slower and smaller, so faces stay sharp and in focus and the clothes keep exactly the same '
                'colours as in the picture.')
        (work / 'action-jobs.json').write_text(json.dumps([dict(j, prompt=j['prompt'] + slow, seed=2000 + 31 * j['si']) for j in gone]))
        r3 = subprocess.run(['modal', 'run', str(ROOT / 'motion_modal/action.py'), '--image', str(work / 'shot_00.png'), '--jobs', str(work / 'action-jobs.json'),
                             '--outdir', str(work)], capture_output=True, text=True, timeout=3600)
        m3 = re.search(r'GPU job seconds: (\d+)', r3.stdout + r3.stderr); gpu_s += int(m3.group(1)) if m3 else 80 * len(gone)
        check(); log('action remakes:', [j['si'] for j in gone], '->', sorted(p.name for p in work.glob('motion_*.mp4')))
    made = sorted(p.name for p in work.glob('motion_*.mp4'))
    T.charge(L, gpu_s, 0.0, bool(made), f'action clips {made}')
    if not made: raise SystemExit('no action clips: ' + txt[-600:])
    log('ACTION clips ready:', made)

if __name__ == '__main__': main(sys.argv[1])
