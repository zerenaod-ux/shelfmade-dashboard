"""Eri-Doodles (2026-12-16): a realistic monkey copies a dance clip with Wan2.1 VACE 1.3B (Apache-2.0, diffusers),
on Kaggle's FREE T4 GPU. Replaces monkey_dance.py (Wan-Animate 14B ran out of memory on the 15 GB T4, 14 failed runs).
How: OpenPose (body + hands + face) is read from the dance clip, then VACE draws the monkey from ref.png following
that pose, 81 frames (about 5 s at 16 fps) per segment; segments are joined with ffmpeg and the clip's own music is
added back. Inputs (private dataset): ref.png, driver.mp4, cfg.json. Outputs in /kaggle/working/out:
dance.mp4 (monkey with music), compare.mp4 (clip | monkey, for review), log.txt. Fails loudly if no video is made."""
import os, sys, json, glob, time, subprocess
os.environ['PYTORCH_CUDA_ALLOC_CONF'] = 'expandable_segments:True'
os.environ['HF_HOME'] = '/tmp/hf'
OUT = '/kaggle/working/out'; os.makedirs(OUT, exist_ok=True)
t0 = time.time()
def log(*a):
    s = ' '.join(map(str, a)); print(f'[{round(time.time() - t0)}s]', s, flush=True)
    open(OUT + '/log.txt', 'a').write(s + '\n')
def die(msg):
    log('FAILED:', msg); sys.exit(1)

subprocess.run('pip install -q -U diffusers transformers accelerate controlnet_aux imageio imageio-ffmpeg ftfy '
               'sentencepiece 2>&1 | tail -2', shell=True)
import numpy as np, torch
from PIL import Image
log('gpus', torch.cuda.device_count(), [torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())])
refs = sorted(glob.glob('/kaggle/input/**/ref.png', recursive=True))
if not refs: die('no ref.png in the dataset')
IN = os.path.dirname(refs[0]); log('input', IN, os.listdir(IN))
cfg = json.load(open(IN + '/cfg.json')) if os.path.exists(IN + '/cfg.json') else {}
H, W, FPS = int(cfg.get('h', 832)), int(cfg.get('w', 480)), int(cfg.get('fps', 16))
SECONDS = float(cfg.get('seconds', 10)); START = float(cfg.get('start', 0))
STEPS, GUIDE, SEED = int(cfg.get('steps', 30)), float(cfg.get('guidance', 5.0)), int(cfg.get('seed', 5))
SEG = 81   # VACE 1.3B is trained on 81-frame clips
drv = IN + '/driver.mp4'
if not os.path.exists(drv): die('no driver.mp4 in the dataset')

# 1) the dance clip: crop/scale to 480x832 portrait, 16 fps, cut the chosen seconds; keep its music separately
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(START), '-i', drv, '-t', str(SECONDS), '-vf',
                f'scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS}', '-an', '/tmp/drv.mp4'], check=True)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(START), '-i', drv, '-t', str(SECONDS), '-vn', '-ac', '2',
                '-ar', '44100', '/tmp/music.wav'], check=False)
import imageio_ffmpeg
g = imageio_ffmpeg.read_frames('/tmp/drv.mp4'); meta = next(g)
frames = [Image.fromarray(np.frombuffer(b, np.uint8).reshape(H, W, 3).copy()) for b in g]
log('driver frames', len(frames))
if len(frames) < 17: die('dance clip too short')

# 2) pose from the clip (body, hands and face, so shoulders, neck and eyes are followed)
from controlnet_aux import OpenposeDetector
det = OpenposeDetector.from_pretrained('lllyasviel/Annotators')
poses = []
for i, f in enumerate(frames):
    p = det(f, hand_and_face=True, detect_resolution=512, image_resolution=max(W, H))
    poses.append(p.resize((W, H)))
    if i % 40 == 0: log('pose', i)
del det; torch.cuda.empty_cache()
import imageio
imageio.mimwrite('/tmp/pose.mp4', [np.asarray(p) for p in poses], fps=FPS, quality=7)

# 3) VACE 1.3B. T4 has no bf16: the text encoder runs once in bf16 on the CPU, the transformer in fp16 on the GPU,
#    the VAE in fp32 (Wan's VAE is unstable in fp16).
from diffusers import AutoencoderKLWan, WanVACEPipeline
from diffusers.utils import export_to_video
MID = cfg.get('model', 'Wan-AI/Wan2.1-VACE-1.3B-diffusers')
vae = AutoencoderKLWan.from_pretrained(MID, subfolder='vae', torch_dtype=torch.float32)
pipe = WanVACEPipeline.from_pretrained(MID, vae=vae, torch_dtype=torch.float16)
pipe.text_encoder.to(dtype=torch.bfloat16, device='cpu')
prompt = cfg.get('prompt', 'A photorealistic vervet monkey with grey-olive fur, a black face and white brows, wearing a white '
         'Eritrean cotton shawl with a green, yellow and red woven border, dancing the Eritrean shoulder dance: shoulders '
         'bouncing in rhythm, neck sliding side to side, head tilting, bright eyes looking around playfully. Warm beige '
         'studio background, soft light, natural fur detail, smooth motion, 4k photo.')
neg = cfg.get('negative', 'cartoon, drawing, human, person, extra limbs, deformed hands, blurry, low quality, text, watermark, '
      'static, frozen, distorted face')
with torch.no_grad():
    pe, ne = pipe.encode_prompt(prompt=prompt, negative_prompt=neg, do_classifier_free_guidance=True,
                                device='cpu', dtype=torch.bfloat16)
pe, ne = pe.to(torch.float16), ne.to(torch.float16)
pipe.text_encoder = None; import gc; gc.collect()
pipe.to('cuda')
# 2026-12-16 fix: run 49769439591 died with "mat1 is on cpu" in time_proj: the pipeline still picked the CPU as its
# device after the text encoder ran there. Pin the execution device to the GPU.
type(pipe)._execution_device = property(lambda self: torch.device('cuda'))
log('pipeline device', pipe._execution_device, 'transformer', next(pipe.transformer.parameters()).device)
log('vram after load GB', round(torch.cuda.memory_allocated() / 1e9, 2))
ref = Image.open(refs[0]).convert('RGB')
# reference picture fitted into the portrait frame on its own background colour
rw, rh = ref.size; s = min(W / rw, H / rh); ref_fit = ref.resize((int(rw * s), int(rh * s)))
canvas = Image.new('RGB', (W, H), ref.getpixel((5, 5))); canvas.paste(ref_fit, ((W - ref_fit.width) // 2, (H - ref_fit.height) // 2))
canvas.save(OUT + '/ref_used.png')

white = Image.new('L', (W, H), 255)
out, n = [], len(poses)
for a in range(0, n, SEG - 1):
    seg = poses[a:a + SEG]
    if len(seg) < 17: break
    k = (len(seg) - 1) // 4 * 4 + 1     # VACE wants 4k+1 frames
    seg = seg[:k]
    log('segment from frame', a, 'frames', k)
    res = pipe(video=seg, mask=[white] * k, reference_images=[canvas], prompt_embeds=pe.to('cuda'), negative_prompt_embeds=ne.to('cuda'),
               height=H, width=W, num_frames=k, num_inference_steps=STEPS, guidance_scale=GUIDE,
               generator=torch.Generator('cuda').manual_seed(SEED), output_type='pil').frames[0]
    out += res if not out else res[1:]   # segments share one frame
    torch.cuda.empty_cache()
    log('segment done, total frames', len(out))
if not out: die('VACE produced no frames')
export_to_video(out, '/tmp/monkey.mp4', fps=FPS)
if not os.path.exists('/tmp/monkey.mp4') or os.path.getsize('/tmp/monkey.mp4') < 10000: die('no monkey video written')

# 4) music back on, plus a side-by-side compare for review
mus = os.path.exists('/tmp/music.wav') and os.path.getsize('/tmp/music.wav') > 10000
cmd = ['ffmpeg', '-v', 'error', '-y', '-i', '/tmp/monkey.mp4'] + (['-i', '/tmp/music.wav'] if mus else []) + \
      ['-vf', f'scale=720:1248:flags=lanczos', '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart'] + \
      (['-c:a', 'aac', '-b:a', '192k', '-shortest'] if mus else []) + [OUT + '/dance.mp4']
subprocess.run(cmd, check=True)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', '/tmp/drv.mp4', '-i', '/tmp/monkey.mp4', '-i', '/tmp/pose.mp4', '-filter_complex',
                '[0:v][2:v][1:v]hstack=inputs=3[v]', '-map', '[v]', '-c:v', 'libx264', '-crf', '23', '-pix_fmt', 'yuv420p',
                '-shortest', OUT + '/compare.mp4'], check=False)
if not os.path.exists(OUT + '/dance.mp4'): die('dance.mp4 missing')
log('done', os.path.getsize(OUT + '/dance.mp4'), 'bytes,', len(out), 'frames')
