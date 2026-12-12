"""Runs ON KAGGLE (free GPU). Doodles motion test (owner 2026-12-12: same Leo and Mia, but they must MOVE).
Turns the approved picture of Leo and Mia into short moving clips with a free open image-to-video model, so the look stays theirs.
Tries Wan2.2 TI2V 5B first (Apache-2.0), then LTX-Video 2B (open weights). Output: /kaggle/working/out/clip_N.mp4, model.txt, DONE."""
import glob, os, subprocess, sys, time, traceback
OUT='/kaggle/working/out'; os.makedirs(OUT,exist_ok=True)
IN=os.path.dirname(glob.glob('/kaggle/input/**/ref.png',recursive=True)[0])
subprocess.run('pip install -q -U diffusers transformers accelerate sentencepiece ftfy imageio imageio-ffmpeg 2>&1 | tail -1',shell=True)
import torch
from PIL import Image
from diffusers.utils import export_to_video
print('gpu',torch.cuda.get_device_name(0),flush=True)
ref=Image.open(IN+'/ref.png').convert('RGB')
NEG='static, still image, frozen, blurry, distorted face, extra fingers, extra limbs, deformed, morphing, text, watermark, talking, open mouth'
SHOTS=[
 'Pixar style 3D animation. The boy in the yellow hoodie jumps up from his chair in surprise and throws both arms in the air, waving the oven mitts, while the girl in the green sweater laughs and claps. Lively full body movement, the camera holds still.',
 'Pixar style 3D animation. The girl in the green sweater walks forward, leans over the desk and taps the boy on the head, the boy ducks and shakes his head, both move their bodies and arms with big cartoon acting. The camera holds still.',
]
def wan():
    from diffusers import WanImageToVideoPipeline, AutoencoderKLWan
    mid='Wan-AI/Wan2.2-TI2V-5B-Diffusers'
    vae=AutoencoderKLWan.from_pretrained(mid,subfolder='vae',torch_dtype=torch.float32)
    p=WanImageToVideoPipeline.from_pretrained(mid,vae=vae,torch_dtype=torch.float16); p.enable_model_cpu_offload()
    W,H=480,864; img=ref.resize((W,H))
    for i,pr in enumerate(SHOTS):
        t=time.time()
        f=p(image=img,prompt=pr,negative_prompt=NEG,height=H,width=W,num_frames=97,guidance_scale=5.0,num_inference_steps=30,generator=torch.Generator('cpu').manual_seed(7+i)).frames[0]
        export_to_video(f,f'{OUT}/clip_{i}.mp4',fps=24); print('clip',i,round(time.time()-t),'s',flush=True)
    return 'wan2.2-ti2v-5b'
def ltx():
    from diffusers import LTXImageToVideoPipeline
    p=LTXImageToVideoPipeline.from_pretrained('Lightricks/LTX-Video',torch_dtype=torch.float16); p.enable_model_cpu_offload()
    W,H=512,896; img=ref.resize((W,H))
    for i,pr in enumerate(SHOTS):
        t=time.time()
        f=p(image=img,prompt=pr,negative_prompt=NEG,width=W,height=H,num_frames=121,num_inference_steps=40,generator=torch.Generator('cpu').manual_seed(7+i)).frames[0]
        export_to_video(f,f'{OUT}/clip_{i}.mp4',fps=24); print('clip',i,round(time.time()-t),'s',flush=True)
    return 'ltx-video-2b'
used=None
for fn in (wan,ltx):
    try: used=fn(); break
    except Exception: traceback.print_exc(); torch.cuda.empty_cache()
open(OUT+'/model.txt','w').write(str(used)); open(OUT+'/DONE','w').write('ok' if used else 'fail'); print('ALL DONE',used,flush=True)
