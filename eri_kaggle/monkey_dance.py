"""Eri-Doodles (2026-12-15): a realistic monkey copies a dance clip (body, shoulders, neck, face) with Wan-Animate-2
(distilled, 10 steps, Apache-2.0), on Kaggle's FREE GPUs (2x T4). Inputs from the private dataset:
  /kaggle/input/eri-dance-in/ref.png (the monkey), driver.mp4 (the dance clip). Output: /kaggle/working/out/dance.mp4
The 14B model is loaded in 4-bit (bitsandbytes) and split across the two T4s; fp16 compute (T4 has no bf16)."""
import subprocess, os, time, sys, json, inspect, glob
t0 = time.time()
def log(*a):
    print(f'[{round(time.time() - t0)}s]', *a, flush=True)
    open('/kaggle/working/out/log.txt', 'a').write(' '.join(map(str, a)) + '\n')
os.makedirs('/kaggle/working/out', exist_ok=True)
os.environ['HF_HOME'] = '/tmp/hf'; os.environ['HF_HUB_ENABLE_HF_TRANSFER'] = '1'
subprocess.run('pip install -q -U "git+https://github.com/huggingface/diffusers@refs/pull/14412/head" transformers accelerate bitsandbytes hf_transfer '
               'sentencepiece protobuf imageio imageio-ffmpeg ftfy 2>&1 | tail -2', shell=True)
import torch
log('gpus', torch.cuda.device_count(), [torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())])
IN = os.path.dirname(sorted(glob.glob('/kaggle/input/**/ref.png', recursive=True))[0]); log('input', IN, os.listdir(IN))
ref, drv = os.path.join(IN, 'ref.png'), os.path.join(IN, 'driver.mp4')
cfg = json.load(open(os.path.join(IN, 'cfg.json'))) if os.path.exists(os.path.join(IN, 'cfg.json')) else {}
H, W = int(cfg.get('h', 832)), int(cfg.get('w', 480)); SECONDS = float(cfg.get('seconds', 15)); FPS = int(cfg.get('fps', 16))
# driver: crop/scale to the output shape, resample to FPS, trim to SECONDS
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', drv, '-t', str(SECONDS), '-vf',
                f'scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS}', '-an', '/tmp/drv.mp4'], check=True)
import diffusers
from diffusers import PipelineQuantizationConfig
from diffusers.utils import load_image, export_to_video
log('diffusers', diffusers.__version__)
Pipe = getattr(diffusers, 'WanAnimate2Pipeline', None)
if Pipe is None: log('NO WanAnimate2Pipeline in this diffusers; has:', [n for n in dir(diffusers) if 'Animate' in n]); sys.exit(1)
sig = inspect.signature(Pipe.__call__); log('call params', list(sig.parameters))
q = PipelineQuantizationConfig(quant_backend='bitsandbytes_4bit',
                               quant_kwargs={'load_in_4bit': True, 'bnb_4bit_quant_type': 'nf4', 'bnb_4bit_compute_dtype': torch.float16},
                               components_to_quantize=['transformer', 'text_encoder'])
mid = cfg.get('model', 'Wan-AI/Wan2.2-Animate-2-14B-Distilled-Diffusers')
pipe = Pipe.from_pretrained(mid, torch_dtype=torch.float16, quantization_config=q, device_map='balanced')
log('loaded', mid, {i: round(torch.cuda.memory_allocated(i) / 1e9, 1) for i in range(torch.cuda.device_count())})
try: pipe.vae.enable_tiling()
except Exception as e: log('no vae tiling', e)
prompt = cfg.get('prompt', '一只可爱的写实长尾黑颚猴，灰橄榄色毛发，黑色脸庞，白色眉毛，明亮的大眼睛，肩上披着白色厄立特里亚棉质披肩，披肩边缘有绿黄红色编织花边。背景是浅暖米色的干净摄影棚。')
kw = dict(image=load_image(ref).convert('RGB').resize((W, H)), prompt=prompt, height=H, width=W,
          num_inference_steps=int(cfg.get('steps', 10)), guidance_scale=1.0)
P = sig.parameters
vid_key = next((k for k in ('driving_video', 'video', 'refer_video', 'reference_video') if k in P), None)
if vid_key is None: log('no video argument found'); sys.exit(1)
from diffusers.utils import load_video
kw[vid_key] = '/tmp/drv.mp4' if cfg.get('video_as_path', True) else load_video('/tmp/drv.mp4')
if 'flow_solver' in P: kw['flow_solver'] = 'euler'
if 'num_frames' in P:
    n = int(SECONDS * FPS); kw['num_frames'] = n - (n - 1) % 4
kw = {k: v for k, v in kw.items() if k in P}
log('calling with', {k: (v if isinstance(v, (int, float, str)) else type(v).__name__) for k, v in kw.items()})
t = time.time()
try:
    out = pipe(**kw, generator=torch.Generator('cpu').manual_seed(int(cfg.get('seed', 5))))
except Exception as e:
    import traceback; log('FAILED', repr(e)); log(traceback.format_exc()[-3000:])
    if isinstance(kw.get(vid_key), str):
        log('retry with frames list'); kw[vid_key] = load_video('/tmp/drv.mp4')
        out = pipe(**kw, generator=torch.Generator('cpu').manual_seed(int(cfg.get('seed', 5))))
    else: raise
frames = out.frames[0]; log('generated', len(frames), 'frames in', round(time.time() - t), 's')
export_to_video(frames, '/kaggle/working/out/dance.mp4', fps=FPS)
log('done')
