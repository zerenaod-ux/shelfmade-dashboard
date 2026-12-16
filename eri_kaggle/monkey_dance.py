"""Eri-Doodles (2026-12-15): a realistic monkey copies a dance clip (body, shoulders, neck, face) with Wan-Animate-2
(distilled, 10 steps, Apache-2.0), on Kaggle's FREE GPUs (2x T4). Inputs from the private dataset:
  /kaggle/input/eri-dance-in/ref.png (the monkey), driver.mp4 (the dance clip). Output: /kaggle/working/out/dance.mp4
The 14B model is loaded in 4-bit (bitsandbytes) and split across the two T4s; fp16 compute (T4 has no bf16)."""
import subprocess, os, time, sys, json, inspect, glob
os.environ['PYTORCH_CUDA_ALLOC_CONF'] = 'expandable_segments:True'  # 2026-12-15: less fragmentation (OOM fix)
t0 = time.time()
def log(*a):
    print(f'[{round(time.time() - t0)}s]', *a, flush=True)
    open('/kaggle/working/out/log.txt', 'a').write(' '.join(map(str, a)) + '\n')
os.makedirs('/kaggle/working/out', exist_ok=True)
os.environ['HF_HOME'] = '/tmp/hf'; os.environ['HF_HUB_ENABLE_HF_TRANSFER'] = '1'
subprocess.run('pip install -q -U "git+https://github.com/huggingface/diffusers@refs/pull/14412/head" transformers accelerate bitsandbytes hf_transfer '
               'sentencepiece protobuf imageio imageio-ffmpeg ftfy 2>&1 | tail -2', shell=True)
# 2026-12-15: the pipeline imports decord, which has no wheel for Kaggle's Python 3.13. A small stand-in reads the
# (already resized) driving clip with imageio-ffmpeg and offers the few decord calls the pipeline uses.
os.makedirs('/tmp/shim', exist_ok=True)
open('/tmp/shim/decord.py', 'w').write(r'''
import numpy as np
_BRIDGE = 'native'
class _NDArray(np.ndarray):
    def asnumpy(self): return np.asarray(self)
def _wrap(a):
    if _BRIDGE == 'torch':
        import torch; return torch.from_numpy(np.ascontiguousarray(a))
    return np.ascontiguousarray(a).view(_NDArray)
class _Ctx:
    def __init__(self, i=0): self.i = i
def cpu(i=0): return _Ctx(i)
def gpu(i=0): return _Ctx(i)
class _Bridge:
    @staticmethod
    def set_bridge(b):
        global _BRIDGE; _BRIDGE = b
bridge = _Bridge()
def set_bridge(b): _Bridge.set_bridge(b)
class VideoReader:
    def __init__(self, path, ctx=None, width=-1, height=-1, num_threads=0, **kw):
        import imageio_ffmpeg
        g = imageio_ffmpeg.read_frames(str(path)); meta = next(g)
        w, h = meta['size']; self._fps = float(meta.get('fps') or 16)
        fr = [np.frombuffer(b, np.uint8).reshape(h, w, 3) for b in g]
        if width > 0 and height > 0 and (width, height) != (w, h):
            from PIL import Image
            fr = [np.asarray(Image.fromarray(f).resize((width, height))) for f in fr]
        self._f = np.stack(fr)
    def __len__(self): return len(self._f)
    def __getitem__(self, i): return _wrap(self._f[i])
    def get_batch(self, idx): return _wrap(self._f[list(np.asarray(idx).reshape(-1).tolist())])
    def get_avg_fps(self): return self._fps
    def seek(self, i): pass
''')
sys.path.insert(0, '/tmp/shim')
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
from diffusers.utils import load_image, export_to_video
log('diffusers', diffusers.__version__)
Pipe = getattr(diffusers, 'WanAnimate2Pipeline', None)
if Pipe is None: log('NO WanAnimate2Pipeline in this diffusers; has:', [n for n in dir(diffusers) if 'Animate' in n]); sys.exit(1)
sig = inspect.signature(Pipe.__call__); log('call params', list(sig.parameters))
# 2026-12-15 fix: device_map='balanced' put modules on CPU and bitsandbytes refused. Now: transformer 4-bit on GPU 0,
# text encoder (umt5-xxl) in bf16 on the CPU (fp16 overflows on T5; it runs once per prompt), the rest fp16 on GPU 0.
mid = cfg.get('model', 'Wan-AI/Wan2.2-Animate-2-14B-Distilled-Diffusers')
from huggingface_hub import hf_hub_download
import transformers
idx = json.load(open(hf_hub_download(mid, 'model_index.json'))); log('model_index', {k: v for k, v in idx.items() if isinstance(v, list)})
from diffusers import BitsAndBytesConfig as DBnb
tcls = getattr(diffusers, idx['transformer'][1])
# 2026-12-15: the PR's transformer names its layers blocks.N.block.* but the published weights use blocks.N.*,
# so the layers stayed empty. Rename the keys shard by shard into /tmp/tr and load from there.
def mapkey(k, want):
    """published diffusers names -> the PR's original-Wan names (2026-12-15)."""
    import re
    b = re.sub(r'^blocks\.(\d+)\.', r'blocks.\1.block.', k)
    if b in want: return b
    subs = [('.to_q.', '.q.'), ('.to_k.', '.k.'), ('.to_v.', '.v.'), ('.to_out.0.', '.o.'), ('.add_k_proj.', '.k_img.'),
            ('.add_v_proj.', '.v_img.'), ('.norm_added_k.', '.norm_k_img.'), ('.norm_added_q.', '.norm_q_img.'),
            ('.ffn.net.0.proj.', '.ffn.0.'), ('.ffn.net.2.', '.ffn.2.'), ('.norm2.', '.norm3.'), ('attn1.', 'self_attn.'),
            ('attn2.', 'cross_attn.')]
    for base in (b, k):
        c = base
        for a, z in subs:
            if a in c:
                c = c.replace(a, z)
                if c in want: return c
        if c in want: return c
    return b
def remap_transformer():
    import re, glob as G
    from huggingface_hub import snapshot_download
    from safetensors import safe_open
    from safetensors.torch import save_file
    from accelerate import init_empty_weights
    src = snapshot_download(mid, allow_patterns=['transformer/*']) + '/transformer'
    cfgd = json.load(open(src + '/config.json'))
    with init_empty_weights():
        m = tcls.from_config(cfgd)
    want = set(m.state_dict().keys()); del m
    os.makedirs('/tmp/tr', exist_ok=True)
    import shutil; shutil.copy(src + '/config.json', '/tmp/tr/config.json')
    idxf = G.glob(src + '/*.index.json'); wmap = {}; got = set(); unk = []
    for f in sorted(G.glob(src + '/*.safetensors')):
        out = {}
        with safe_open(f, 'pt') as h:
            for k in h.keys():
                nk = k if k in want else mapkey(k, want)
                if nk not in want: unk.append(k); nk = k
                out[nk] = h.get_tensor(k); got.add(nk); wmap[nk] = os.path.basename(f)
        save_file(out, '/tmp/tr/' + os.path.basename(f), metadata={'format': 'pt'}); del out
        try: os.remove(os.path.realpath(f))
        except Exception: pass
        log('remapped', os.path.basename(f))
    if idxf: json.dump({'metadata': {}, 'weight_map': wmap}, open('/tmp/tr/' + os.path.basename(idxf[0]), 'w'))
    miss = sorted(want - got)
    log('remap: unknown ckpt keys', len(unk), unk[:8], 'still missing', len(miss), miss[:8])
    if miss: sys.exit(1)
    return '/tmp/tr'
TRDIR = remap_transformer()
# 2026-12-15 OOM fix: all on GPU 0 left 0.5 GB for activations. Split the 4-bit transformer over BOTH T4s
# (GPU only, no CPU entry, so bitsandbytes accepts it); accelerate moves activations between the cards.
# 'balanced' put top-level parts on GPU 1 and the model's own torch.concat mixed cards. Now: every top-level part on
# GPU 0, only the later transformer blocks on GPU 1 (each block's hook moves its inputs there and back).
NG = torch.cuda.device_count()
tmap = {'': 0}
if NG > 1:
    from accelerate import init_empty_weights
    with init_empty_weights():
        _m = tcls.from_config(json.load(open(TRDIR + '/config.json')))
    top = [n for n, _ in _m.named_children()]
    nb = len(_m.blocks); cut = int(cfg.get('gpu0_blocks', round(nb * 0.4))); del _m
    tmap = {n: 0 for n in top if n != 'blocks'}
    tmap.update({f'blocks.{i}': (0 if i < cut else 1) for i in range(nb)})
    log('blocks', nb, 'on gpu0', cut)
tr = tcls.from_pretrained(TRDIR, torch_dtype=torch.float16, device_map=tmap,
                          quantization_config=DBnb(load_in_4bit=True, bnb_4bit_quant_type='nf4', bnb_4bit_compute_dtype=torch.float16))
# safety net: the PR model's top-level cat/concat/stack get all tensors on the first tensor's card
import diffusers.models.transformers.transformer_wan_animate_2 as _wm
class _T:
    def __getattr__(self, n): return getattr(torch, n)
    @staticmethod
    def _fix(ts):
        ts = list(ts); d = next((t.device for t in ts if torch.is_tensor(t)), None)
        return [t.to(d) if torch.is_tensor(t) and d is not None else t for t in ts]
    def cat(self, ts, *a, **k): return torch.cat(self._fix(ts), *a, **k)
    def concat(self, ts, *a, **k): return torch.cat(self._fix(ts), *a, **k)
    def stack(self, ts, *a, **k): return torch.stack(self._fix(ts), *a, **k)
if NG > 1: _wm.torch = _T()
# 2026-12-15: the PR's attention asserts flash-attn 2, which does not run on T4 (Turing). Use PyTorch SDPA instead
# (memory-efficient kernel on T4, fp16). Same [batch, length, heads, dim] layout as the Wan original.
import torch.nn.functional as _F
def _sdpa(q, k, v, q_lens=None, k_lens=None, dropout_p=0., softmax_scale=None, q_scale=None, causal=False,
          window_size=(-1, -1), deterministic=False, dtype=None, version=None, **_):
    od = q.dtype; dev = q.device
    if q_scale is not None: q = q * q_scale
    q, k, v = (x.to(dev, torch.float16).transpose(1, 2) for x in (q, k, v))
    mask = None
    if k_lens is not None:
        kl = torch.as_tensor(k_lens, device=dev).reshape(-1)
        if int(kl.min()) < k.shape[2]:
            mask = (torch.arange(k.shape[2], device=dev)[None, :] < kl[:, None])[:, None, None, :]
    # memory-efficient kernel only (never the math kernel that builds the full attention matrix), queries in chunks
    from torch.nn.attention import sdpa_kernel, SDPBackend
    outs = []
    with torch.autocast('cuda', enabled=False), sdpa_kernel([SDPBackend.EFFICIENT_ATTENTION]):  # model autocasts to bf16; T4 needs fp16
        for i in range(0, q.shape[2], 8192):
            outs.append(_F.scaled_dot_product_attention(q[:, :, i:i + 8192], k, v, attn_mask=mask, is_causal=causal, scale=softmax_scale))
    o = torch.cat(outs, 2) if len(outs) > 1 else outs[0]
    return o.transpose(1, 2).contiguous().to(od)
for _n in ('flash_attention', 'attention'):
    if hasattr(_wm, _n): setattr(_wm, _n, _sdpa); log('attention ->', _n, 'uses SDPA')
log('transformer split', getattr(tr, 'hf_device_map', {}) and sorted(set(tr.hf_device_map.values())),
    {i: round(torch.cuda.memory_allocated(i) / 1e9, 1) for i in range(NG)})
tecls = getattr(transformers, idx['text_encoder'][1])
te = tecls.from_pretrained(mid, subfolder='text_encoder', torch_dtype=torch.bfloat16, low_cpu_mem_usage=True)
log('text encoder on cpu (bf16)')
pipe = Pipe.from_pretrained(mid, transformer=tr, text_encoder=te, torch_dtype=torch.float16)
for name, m in pipe.components.items():
    if isinstance(m, torch.nn.Module) and name not in ('transformer', 'text_encoder'):
        m.to('cuda:0'); log('to gpu0', name)
type(pipe)._execution_device = property(lambda self: torch.device('cuda:0'))
def _cpu_text(fn):
    def w(*a, **k):
        if 'device' in k: k['device'] = torch.device('cpu')
        if 'dtype' in k: k['dtype'] = torch.bfloat16
        o = fn(*a, **k)
        conv = lambda x: x.to('cuda:0', torch.float16) if torch.is_tensor(x) and x.is_floating_point() else (x.to('cuda:0') if torch.is_tensor(x) else x)
        return tuple(conv(x) for x in o) if isinstance(o, tuple) else conv(o)
    return w
for nm in ('_get_t5_prompt_embeds', '_get_umt5_prompt_embeds', '_get_prompt_embeds'):
    if hasattr(pipe, nm):
        log('text path', nm, str(inspect.signature(getattr(pipe, nm))))
        setattr(pipe, nm, _cpu_text(getattr(pipe, nm)))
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
if 'clip_len' in P and cfg.get('clip_len'): kw['clip_len'] = int(cfg['clip_len'])  # frames per pass (4n+1); smaller = less memory
log('clip_len default', P['clip_len'].default if 'clip_len' in P else None, 'first_num default', P['first_num'].default if 'first_num' in P else None)
if 'num_frames' in P:
    n = int(SECONDS * FPS); kw['num_frames'] = n - (n - 1) % 4
kw = {k: v for k, v in kw.items() if k in P}
log('calling with', {k: (v if isinstance(v, (int, float, str)) else type(v).__name__) for k, v in kw.items()})
t = time.time()
try:
    out = pipe(**kw, generator=torch.Generator('cuda:0').manual_seed(int(cfg.get('seed', 5))))
except Exception as e:
    import traceback; log('FAILED', repr(e)); log(traceback.format_exc()[-3000:])
    if isinstance(e, torch.OutOfMemoryError): raise  # 2026-12-15: no doomed retry after OOM
    if isinstance(kw.get(vid_key), str):
        log('retry with frames list'); kw[vid_key] = load_video('/tmp/drv.mp4')
        out = pipe(**kw, generator=torch.Generator('cuda:0').manual_seed(int(cfg.get('seed', 5))))
    else: raise
frames = out.frames[0] if out is not None and getattr(out, 'frames', None) is not None else None
if frames is None or len(frames) == 0: log('NO FRAMES RETURNED'); sys.exit(1)  # 2026-12-15: fail loudly
log('generated', len(frames), 'frames in', round(time.time() - t), 's',
    'peak GB', {i: round(torch.cuda.max_memory_allocated(i) / 1e9, 1) for i in range(torch.cuda.device_count())})
export_to_video(frames, '/kaggle/working/out/dance.mp4', fps=FPS)
if not os.path.exists('/kaggle/working/out/dance.mp4'): log('dance.mp4 missing'); sys.exit(1)
log('done')
