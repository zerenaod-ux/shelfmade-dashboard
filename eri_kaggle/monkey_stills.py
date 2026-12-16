"""Eri-Doodles (2026-12-15): realistic friendly monkey reference pictures for a dance test, on Kaggle's FREE GPU.
FLUX.2 klein 4B text-to-image. Output: /kaggle/working/out/*.png"""
import subprocess, os, time
subprocess.run('pip install -q -U diffusers transformers accelerate sentencepiece protobuf 2>&1 | tail -1', shell=True)
import torch
from PIL import Image
from diffusers import Flux2KleinPipeline
OUT = '/kaggle/working/out'; os.makedirs(OUT, exist_ok=True)
p = Flux2KleinPipeline.from_pretrained('black-forest-labs/FLUX.2-klein-4B', torch_dtype=torch.float16)
p.enable_model_cpu_offload()
BASE = ('Photorealistic full-body photo of a cute young vervet monkey standing upright on two legs like a person, '
        'friendly happy face, big bright eyes, soft grey-olive fur, dark face, white brow, '
        'wearing a knee-length white Eritrean cotton tunic (kemis) with short sleeves and loose white trousers, '
        'a colorful woven tilet border (green, yellow, red pattern) at the tunic hem and neckline, '
        'and a light white gabi shawl over one shoulder, fully covered body, arms free at the sides, whole body from head to feet visible, centered, '
        'standing on the floor, plain light warm-beige studio background, soft even lighting, sharp focus, '
        'kid-friendly, not scary. ')
JOBS = [('monkey_a', BASE + 'Front view, looking at the camera, gentle smile.', 7),
        ('monkey_b', BASE + 'Front view, looking at the camera, playful grin, slight head tilt.', 21),
        ('monkey_c', BASE + 'Front view, smiling.', 33),
        ('monkey_d', BASE + 'Front view, arms slightly raised in a happy dance pose.', 47)]
for name, prompt, seed in JOBS:
    t = time.time()
    try:
        img = p(prompt=prompt, width=576, height=1024, num_inference_steps=4, guidance_scale=1.0,
                generator=torch.Generator('cpu').manual_seed(seed)).images[0]
    except Exception as e:
        print('t2i failed, retry with a blank canvas as the edit source:', e, flush=True)
        blank = Image.new('RGB', (576, 1024), (236, 226, 208))
        img = p(image=[blank], prompt=prompt, width=576, height=1024, num_inference_steps=4, guidance_scale=1.0,
                generator=torch.Generator('cpu').manual_seed(seed)).images[0]
    img.save(f'{OUT}/{name}.png'); print('made', name, round(time.time() - t), 's', flush=True)
open(OUT + '/DONE', 'w').write('ok')
