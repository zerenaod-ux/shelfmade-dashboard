"""TALK (owner 2026-12-12): Leo and Mia move AND talk in one model (InfiniteTalk on the owner's free Modal credit).
Replaces only the old still-picture + drawn-mouth render. The story, voices, picture, sounds and review/publish steps stay the same.
Usage: python talk_make.py <workdir>  (after kaggle_make.py: story.json, shot_00.png, line_SS_LL.wav). Writes short.mp4 or exits non-zero
so gh_doodles falls back to the old render. Every clip must pass the mouth match check (each voice moves its own face's mouth)."""
import json, os, subprocess, sys, time
from pathlib import Path
import numpy as np, soundfile as sf
HERE = Path(__file__).resolve().parent; ROOT = HERE.parent; sys.path.insert(0, str(HERE))
import render, fastlip
SR16 = 16000
# GUARDS (owner 2026-12-12 "make it stronger so this never happens again"): the first daily run burned a full hour of GPU and timed out.
DATA = HERE.parent / 'data' / 'doodles'
LEDGER = DATA / 'talk-spend.json'          # every Modal second we pay, by month
PRICE = {'L40S': 0.000553, 'L4': 0.000206, 'A100': 0.000608}   # $/GPU-second, modal.com/pricing 2026-12-12
MONTH_CAP = float(os.environ.get('DOODLES_TALK_MONTH_USD', '25'))   # leave room under the free $30
MAX_GPU_MIN = float(os.environ.get('DOODLES_TALK_MAX_GPU_MIN', '25'))   # one video may never use more than this
MAX_VIDEO_S = float(os.environ.get('DOODLES_TALK_MAX_SECONDS', '40'))
def ledger():
    try: return json.loads(LEDGER.read_text())
    except Exception: return {'months': {}, 'runs': []}
def month_spent(L): return float(L['months'].get(time.strftime('%Y-%m'), 0.0))
def gpu_rate(L):
    """GPU seconds per second of video from the last good runs; cautious 50 until one is measured."""
    r = [x['gpu_s'] / x['video_s'] for x in L['runs'][-5:] if x.get('ok') and x.get('video_s')]
    return max(r) if r else 50.0
def charge(L, gpu_s, video_s, ok, note=''):
    usd = gpu_s * PRICE.get(os.environ.get('DOODLES_GPU', 'L40S'), 0.000608) + 0.02   # + small CPU/memory share
    m = time.strftime('%Y-%m'); L['months'][m] = round(month_spent(L) + usd, 3)
    L['runs'] = (L['runs'] + [{'at': time.strftime('%Y-%m-%dT%H:%M'), 'gpu_s': int(gpu_s), 'video_s': round(video_s, 1), 'usd': round(usd, 3), 'ok': ok, 'note': note}])[-60:]
    LEDGER.write_text(json.dumps(L, indent=1)); log(f'TALK spend: ${usd:.2f} this video, ${L["months"][m]:.2f} this month')
STYLE = (' Lively full body cartoon acting with big readable gestures, natural talking mouths only for the one who speaks, '
         'both stay large and fully visible, the camera holds still. Pixar style 3D cartoon.')
def log(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)

def boxes(img_path):
    """[top, left, bottom, right] per person in picture pixels (InfiniteTalk indexes rows first). Leo = left face, Mia = right face."""
    import cv2
    rgb = cv2.cvtColor(cv2.imread(str(img_path)), cv2.COLOR_BGR2RGB); H, W = rgb.shape[:2]; faces = fastlip.detect(rgb); out = {}
    for key, who in (('person1', 'leo'), ('person2', 'mia')):
        f = fastlip.pick(faces, who, W)
        if not f: raise SystemExit(f'no {who} face in the picture')
        cx = f['x'] + f['w'] / 2
        out[key] = [max(0, int(f['y'] - .6 * f['h'])), max(0, int(cx - 1.6 * f['w'])), min(H, int(f['y'] + 4.0 * f['h'])), min(W, int(cx + 1.6 * f['w']))]
    # the two boxes must not swallow each other: split at the middle between the faces
    mid = (out['person1'][3] + out['person2'][1]) // 2
    if out['person1'][3] > out['person2'][1]: out['person1'][3] = mid; out['person2'][1] = mid
    return out

def tracks(timeline, total, work):
    n = int(total * SR16) + SR16; tr = {'leo': np.zeros(n, 'float32'), 'mia': np.zeros(n, 'float32')}
    for sh in timeline:
        for ln in sh['lines']:
            a = ln['audio'].astype('float32'); a = np.interp(np.linspace(0, len(a) - 1, int(len(a) * SR16 / render.SR)), np.arange(len(a)), a).astype('float32')
            i = int(ln['start'] * SR16); tr[ln['who']][i:i + len(a)] += a
    for k in tr: sf.write(work / f'talk_{k}.wav', tr[k][:int(total * SR16)], SR16)
    return work / 'talk_leo.wav', work / 'talk_mia.wav'

def prompt(st):
    acts = [str(sh.get('scene', '')).strip().rstrip('.') for sh in st['shots'] if sh.get('scene')]
    return ('The boy Leo in the yellow hoodie and the girl Mia in the green sweater. ' + '. Then '.join(acts) + '.' + STYLE)[:1800]

def make(work, img, leo, mia, bb, out, L=None, total=0.0):
    t = time.time()
    cmd = ['modal', 'run', str(ROOT / 'motion_modal/app.py'), '--image', str(img), '--leo', str(leo), '--mia', str(mia),
           '--prompt', prompt(json.loads((work / 'story.json').read_text())), '--bbox', json.dumps(bb), '--out', str(out), '--skip-download']
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=3 * 3600); txt = r.stdout + r.stderr; log('\n'.join([x for x in txt.splitlines() if x.startswith('[') and 's]' in x[:10]][-40:])); log(txt[-800:])
    import re as _re
    m = _re.search(r'GPU job seconds: (\d+)', txt); gpu_s = int(m.group(1)) if m else int(min(time.time() - t, float(os.environ.get('DOODLES_TALK_TIMEOUT', '1500'))))
    ok = r.returncode == 0 and out.is_file()
    if L is not None: charge(L, gpu_s, total, ok, '' if ok else 'failed or timed out')
    return ok

def check(clip, leo, mia):
    r = subprocess.run([sys.executable, str(ROOT / 'motion_modal/check_sync.py'), str(clip), str(leo), str(mia)], capture_output=True, text=True)
    log('mouth check:', r.stdout.strip()[-400:]); return r.returncode == 0

def main(work):
    work = Path(work); t0 = time.time()
    st, timeline, total, env, wav_path = render.build(work)   # same timing, voice track and real sounds as the old render
    L = ledger(); est_s = gpu_rate(L) * total; est_usd = est_s * PRICE.get(os.environ.get('DOODLES_GPU', 'L40S'), 0.000608)
    log(f'TALK plan: {total:.1f} s video, about {est_s / 60:.0f} GPU min (${est_usd:.2f}); month so far ${month_spent(L):.2f} of ${MONTH_CAP:.0f}')
    if total > MAX_VIDEO_S: raise SystemExit(f'video {total:.0f} s is longer than {MAX_VIDEO_S:.0f} s')
    measured = any(x.get('ok') for x in L['runs'])
    if measured and est_s / 60 > MAX_GPU_MIN: raise SystemExit(f'would take about {est_s / 60:.0f} GPU min, over the {MAX_GPU_MIN:.0f} min limit')
    if month_spent(L) + est_usd > MONTH_CAP: raise SystemExit('the free monthly credit would run out; old render this time')
    os.environ['DOODLES_TALK_TIMEOUT'] = str(int(min(MAX_GPU_MIN * 60, est_s * 1.6 + 300) if measured else MAX_GPU_MIN * 60))   # Modal stops the job here, so a slow run can never burn an hour
    leo, mia = tracks(timeline, total, work); img = work / 'shot_00.png'; bb = boxes(img); log('boxes', bb)
    clip = work / 'talk.mp4'
    if not make(work, img, leo, mia, bb, clip, L, total): raise SystemExit('Modal clip failed')
    if not check(clip, leo, mia):
        if check(clip, mia, leo):   # voices landed on the wrong faces: swap the boxes and make it once more
            log('mouths swapped: making it again with the boxes swapped'); clip.unlink()
            if not (make(work, img, leo, mia, {'person1': bb['person2'], 'person2': bb['person1']}, clip, L, total) and check(clip, leo, mia)): raise SystemExit('mouth match failed twice')
        else: raise SystemExit('mouth match check failed')
    silent = work / 'silent.mp4'; W, H, FPS = render.W, render.H, render.FPS
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(clip), '-an', '-vf',
                    f'scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},fps={FPS},tpad=stop_mode=clone:stop_duration=3',
                    '-t', f'{total:.3f}', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', str(silent)], check=True)
    render.mix(work, silent, wav_path, total, st.get('mood', 'warm'))
    (work / 'talk-report.json').write_text(json.dumps({'engine': 'infinitetalk-modal', 'boxes': bb, 'seconds': round(time.time() - t0), 'video_seconds': round(total, 2)}, indent=1))
    log('TALK short ready', round(total, 1), 's video in', round(time.time() - t0), 's')

if __name__ == '__main__': main(sys.argv[1])
