"""SPLIT engine (owner 2026-12-12): action shots move, talking shots keep matched mouths.
After Kaggle makes the voices and the picture, this asks Modal (owner's free credit) for short moving clips of the ACTION shots only,
made from the story picture with Wan2.2-TI2V-5B, mouths closed. The normal renderer then plays those clips for those shots and keeps
the old lip-synced close-ups for the rest. Any failure just leaves the old render. Spend is recorded in the same ledger as TALK.
Usage: python action_make.py <workdir>"""
import json, os, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parent; sys.path.insert(0, str(HERE))
import talk_make as T
NEG = ('fast motion, jerky, sped up, exaggerated, talking, open mouth, teeth, lip movement, static, frozen, blurry, deformed face, face changes, different person, extra fingers, '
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

def pick(st):
    """Every other shot is an action shot, starting with the hook; at most 3 per video."""
    return [i for i, _ in enumerate(st['shots']) if i % 2 == 0][:int(os.environ.get('DOODLES_ACTION_SHOTS', '3'))]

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
             'prompt': ('Pixar style 3D cartoon animation of the boy Leo in the yellow hoodie and the girl Mia in the green sweater, in this same place. '
                        + str(st['shots'][i].get('scene', '')).strip().rstrip('.') +
                        '. Natural, calm, human-like movement at normal real-life speed, like real people, smooth and gentle, no fast or jerky motion; '
                        'both stay large and fully visible with faces toward the camera, mouths closed (nobody talks in this moment), the camera holds still.')} for i in shots]
    (work / 'action-jobs.json').write_text(json.dumps(jobs))
    os.environ['DOODLES_ACTION_TIMEOUT'] = str(int(min(T.MAX_GPU_MIN * 60, est_s * 2 + 300)))
    t = time.time()
    r = subprocess.run(['modal', 'run', str(ROOT / 'motion_modal/action.py'), '--image', str(work / 'shot_00.png'), '--jobs', str(work / 'action-jobs.json'),
                        '--outdir', str(work)], capture_output=True, text=True, timeout=2 * 3600)
    txt = r.stdout + r.stderr; log('\n'.join(x for x in txt.splitlines() if x.lstrip().startswith('[') or 'GPU job' in x or 'Error' in x)[-3000:])
    import re
    m = re.search(r'GPU job seconds: (\d+)', txt); gpu_s = int(m.group(1)) if m else int(min(time.time() - t, float(os.environ['DOODLES_ACTION_TIMEOUT'])))
    for p in sorted(work.glob('motion_*.mp4')):   # FACE_CHECK: both faces must be found in most frames, or that shot stays still
        if not faces_ok(p): log('dropped', p.name, '(faces not steady)'); p.unlink()
    made = sorted(p.name for p in work.glob('motion_*.mp4'))
    T.charge(L, gpu_s, 0.0, bool(made), f'action clips {made}')
    if not made: raise SystemExit('no action clips: ' + txt[-600:])
    log('ACTION clips ready:', made)

if __name__ == '__main__': main(sys.argv[1])
