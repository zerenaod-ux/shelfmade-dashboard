"""Doodles SPLIT engine, action shots (owner 2026-12-12, after the move+talk model was too slow 3 times).
Makes short moving clips of Leo and Mia from their own picture with Wan2.2-TI2V-5B (Apache-2.0) on the owner's free Modal credit.
No lip sync here: mouths stay closed and the voices play over the shot. Talking close-ups keep the old render with matched mouths.
Run: modal run motion_modal/action.py --image shot_00.png --jobs jobs.json --outdir dir"""
import json, os, time
import modal

app = modal.App('doodles-action')
vol = modal.Volume.from_name('doodles-action-weights', create_if_missing=True)
W = '/weights'; MID = 'Wan-AI/Wan2.2-TI2V-5B-Diffusers'
image = (modal.Image.debian_slim(python_version='3.11').apt_install('ffmpeg')
         .pip_install('torch==2.7.1', 'torchvision==0.22.1', index_url='https://download.pytorch.org/whl/cu126')
         .pip_install('diffusers>=0.35', 'transformers>=4.55', 'accelerate', 'ftfy', 'imageio', 'imageio-ffmpeg', 'huggingface_hub[hf_transfer]', 'safetensors', 'sentencepiece', 'pillow', 'numpy<2'))

@app.function(image=image, volumes={W: vol}, gpu=os.environ.get('DOODLES_ACTION_GPU', 'L40S'), memory=32768,
              timeout=int(os.environ.get('DOODLES_ACTION_TIMEOUT', '1200')))
def clips(img: bytes, jobs: list) -> dict:
    t0 = time.time(); import io, torch
    from PIL import Image
    from diffusers import WanImageToVideoPipeline, AutoencoderKLWan
    from diffusers.utils import export_to_video
    os.environ['HF_HUB_ENABLE_HF_TRANSFER'] = '1'
    if not os.path.isdir(f'{W}/ti2v'):
        from huggingface_hub import snapshot_download
        snapshot_download(MID, local_dir=f'{W}/ti2v'); vol.commit(); print(f'[{time.time() - t0:5.0f}s] weights downloaded', flush=True)
    vae = AutoencoderKLWan.from_pretrained(f'{W}/ti2v', subfolder='vae', torch_dtype=torch.float32)
    pipe = WanImageToVideoPipeline.from_pretrained(f'{W}/ti2v', vae=vae, torch_dtype=torch.bfloat16).to('cuda')
    print(f'[{time.time() - t0:5.0f}s] model loaded', flush=True)
    src = Image.open(io.BytesIO(img)).convert('RGB').resize((480, 832)); out = {}
    for j in jobs:
        t = time.time()
        fr = pipe(image=src, prompt=j['prompt'], negative_prompt=j['neg'], height=832, width=480, num_frames=j.get('frames', 81),
                  guidance_scale=5.0, num_inference_steps=j.get('steps', 30), generator=torch.Generator('cuda').manual_seed(int(j.get('seed', 7 + j['si'])))).frames[0]
        p = f'/tmp/a_{j["si"]:02d}.mp4'; export_to_video(fr, p, fps=24); out[j['si']] = open(p, 'rb').read()
        print(f'[{time.time() - t0:5.0f}s] shot {j["si"]} done in {time.time() - t:.0f}s', flush=True)
    return {'clips': out, 'seconds': round(time.time() - t0)}

@app.local_entrypoint()
def main(image: str, jobs: str, outdir: str):
    res = clips.remote(open(image, 'rb').read(), json.load(open(jobs)))
    os.makedirs(outdir, exist_ok=True)
    for si, b in res['clips'].items(): open(f'{outdir}/motion_{int(si):02d}.mp4', 'wb').write(b)
    print('GPU job seconds:', res['seconds'], 'clips:', len(res['clips']))
