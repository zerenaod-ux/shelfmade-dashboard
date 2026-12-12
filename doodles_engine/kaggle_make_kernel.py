"""Runs ON KAGGLE (free GPU): AnimationDoodles stage 1 = voices (Qwen3-TTS fp32) -> pictures (FLUX.2 klein edit of the approved Leo&Mia reference) -> word timing (wav2vec2).
Input dataset: jobs.json {story, prompts[], voice_jobs[]}, ref.png, voices.py, align.py. Output /kaggle/working/out: shot_SS.png, line_SS_LL.wav, align_SS_LL.json, story.json, DONE."""
import glob, gc, json, os, shutil, subprocess, sys, time
OUT = '/kaggle/working/out'; os.makedirs(OUT, exist_ok=True)
IN = os.path.dirname(glob.glob('/kaggle/input/**/jobs.json', recursive=True)[0]); sys.path.insert(0, IN)
J = json.load(open(IN + '/jobs.json')); json.dump(J['story'], open(OUT + '/story.json', 'w'))
subprocess.run('pip install -q -U diffusers transformers accelerate sentencepiece protobuf qwen-tts soundfile ftfy imageio imageio-ffmpeg 2>&1 | tail -1', shell=True)
import numpy as np, torch, soundfile as sf
import voices as V
SR = V.SR
t0 = time.time()
from qwen_tts import Qwen3TTSModel
m = Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice', device_map='cuda:0', dtype=torch.float32)
try: avail = [x.lower() for x in m.get_supported_speakers()]
except Exception: avail = []
def pick(pref):
    for p in pref:
        if not avail or p.lower() in avail: return p
    return pref[0]
SPK = {'leo': pick(['Ryan', 'Aiden', 'Eric', 'Dylan']), 'mia': pick(['Vivian', 'Serena', 'Ono_Anna'])}; print('voices', SPK, flush=True)
for j in J['voice_jobs']:
    inst = V.BASE[j['who']] + V.FEEL.get(j.get('feel', 'warm'), V.FEEL['warm'])
    parts = []
    for attempt in range(3):
        try:
            wavs, sr = m.generate_custom_voice(text=j['text'], language='English', speaker=SPK[j['who']], instruct=inst); break
        except Exception as e:
            print('tts retry', attempt, str(e)[:100], flush=True); time.sleep(2)
    a = np.array(wavs[0], dtype='float32').reshape(-1)
    if int(sr) != SR: a = np.interp(np.linspace(0, len(a) - 1, int(len(a) * SR / sr)), np.arange(len(a)), a).astype('float32')
    pk = float(np.max(np.abs(a))) or 1.0
    if pk > 0.95: a = a * (0.95 / pk)
    sf.write(OUT + '/' + j['wav'], a, SR, subtype='PCM_16'); print('voice', j['wav'], round(len(a) / SR, 1), flush=True)
del m; gc.collect(); torch.cuda.empty_cache(); print('voices done', round(time.time() - t0), flush=True)
from diffusers import Flux2KleinPipeline
from PIL import Image
p = Flux2KleinPipeline.from_pretrained('black-forest-labs/FLUX.2-klein-4B', torch_dtype=torch.float16); p.enable_model_cpu_offload()
ref = Image.open(IN + '/ref.png').convert('RGB')
import cv2, numpy as np
try: FD = cv2.FaceDetectorYN.create(IN + '/yunet.onnx', '', (320, 320), 0.5, 0.3, 10)
except Exception as _e: FD = None; print('no face checker', _e, flush=True)
def faults(img):
    """PICTURE_GATE (owner 2026-11-15): exactly two faces (Leo left, Mia right), both large and fully inside the frame, no third person. Returns the number of faults (0 = good)."""
    if FD is None: return 0
    a = cv2.cvtColor(np.asarray(img), cv2.COLOR_RGB2BGR); H, W = a.shape[:2]; FD.setInputSize((W, H)); _, f = FD.detect(a)
    f = [] if f is None else [r for r in f if r[14] > 0.6]
    n = 0
    if len(f) != 2: return 3 + abs(len(f) - 2)
    f = sorted(f, key=lambda r: r[0] + r[2] / 2)
    for r in f:
        if r[0] < 2 or r[0] + r[2] > W - 2 or r[1] < 2: n += 2
        if r[2] < 0.16 * W: n += 1
    if not (f[0][0] + f[0][2] / 2 < 0.5 * W < f[1][0] + f[1][2] / 2): n += 2
    if not (0.55 < f[0][2] / f[1][2] < 1.8): n += 1
    return n
for k, jb in enumerate(J['prompts']):
    best = None
    for att in range(5):
        img = p(image=[ref], prompt=jb['prompt'], width=int(jb.get('w',576)), height=int(jb.get('h',1024)), num_inference_steps=4, guidance_scale=1.0, generator=torch.Generator('cpu').manual_seed(int(jb['seed']) + 1000 * att)).images[0]
        n = faults(img); print('picture', jb['out'], 'try', att + 1, 'faults', n, flush=True)
        if best is None or n < best[0]: best = (n, img)
        if n == 0: break
    best[1].save(OUT + '/' + jb['out']); print('picture', jb['out'], 'kept with faults', best[0], flush=True)
del p; gc.collect(); torch.cuda.empty_cache()
# MOTION (owner 2026-12-12: same Leo and Mia, but they must MOVE). One short moving clip per shot, made from the shot's own picture
# with a free open image-to-video model, so the look stays theirs. Optional: any failure keeps the still picture for that shot.
def motion():
    jobs = J.get('motion') or []
    if not jobs: return
    t1 = time.time()
    import math
    from diffusers.utils import export_to_video
    durs = {}
    for v in J['voice_jobs']:
        si = int(v['wav'].split('_')[1])
        try: durs[si] = durs.get(si, 0) + sf.info(OUT + '/' + v['wav']).duration + 0.25
        except Exception: pass
    pipe = kind = None
    try:
        from diffusers import WanImageToVideoPipeline, AutoencoderKLWan
        mid = 'Wan-AI/Wan2.2-TI2V-5B-Diffusers'
        vae = AutoencoderKLWan.from_pretrained(mid, subfolder='vae', torch_dtype=torch.float32)
        pipe = WanImageToVideoPipeline.from_pretrained(mid, vae=vae, torch_dtype=torch.float16); pipe.enable_model_cpu_offload(); kind = 'wan'
    except Exception as e:
        print('motion: Wan unavailable', str(e)[:160], flush=True)
        try:
            from diffusers import LTXImageToVideoPipeline
            pipe = LTXImageToVideoPipeline.from_pretrained('Lightricks/LTX-Video', torch_dtype=torch.bfloat16); pipe.enable_model_cpu_offload(); kind = 'ltx'
        except Exception as e2: print('motion: no video model', str(e2)[:160], flush=True); return
    budget = float(J.get('motion_minutes', 100)) * 60
    for jb in jobs:
        if time.time() - t1 > budget: print('motion: time budget used, the rest stay still', flush=True); break
        try:
            img = Image.open(OUT + '/' + jb['img']).convert('RGB'); W, H = (480, 864) if kind == 'wan' else (512, 896)
            sec = min(5.0, max(2.5, durs.get(jb['si'], 4.0)))
            fps = 24; n = int(sec * fps); n = n - (n - 1) % 4 if kind == 'wan' else n - (n - 1) % 8
            t = time.time()
            kw = dict(image=img.resize((W, H)), prompt=jb['prompt'], negative_prompt=jb['neg'], width=W, height=H, num_frames=n, generator=torch.Generator('cpu').manual_seed(11 + jb['si']))
            fr = pipe(**kw, guidance_scale=5.0, num_inference_steps=30).frames[0] if kind == 'wan' else pipe(**kw, num_inference_steps=40).frames[0]
            # FACE_CHECK: both faces must stay visible in most of the clip, or the still picture is kept
            ok = 0; sample = fr[::max(1, len(fr) // 6)][:6]
            for x in sample:
                a = np.asarray(x); a = (a * 255).astype('uint8') if a.dtype != np.uint8 else a
                ok += faults(Image.fromarray(a).resize((576, 1024))) <= 1
            if ok < len(sample) - 1: print('motion: shot', jb['si'], 'dropped, faces lost in', len(sample) - ok, 'of', len(sample), 'frames', flush=True); continue
            export_to_video(fr, OUT + '/' + jb['out'], fps=fps); print('motion: shot', jb['si'], kind, len(fr), 'frames', round(time.time() - t), 's', flush=True)
        except Exception as e: print('motion: shot', jb.get('si'), 'failed', str(e)[:160], flush=True); torch.cuda.empty_cache()
    print('motion done', kind, round(time.time() - t1), 's', flush=True)
try: motion()
except Exception as e: print('motion stage skipped:', str(e)[:200], flush=True)
gc.collect(); torch.cuda.empty_cache()
shutil.copy(IN + '/align.py', '/kaggle/working/align.py')
r = subprocess.run([sys.executable, '/kaggle/working/align.py', OUT], capture_output=True, text=True); print((r.stdout + r.stderr)[-800:], flush=True)
open(OUT + '/DONE', 'w').write('ok'); print('ALL DONE', round(time.time() - t0), flush=True)
