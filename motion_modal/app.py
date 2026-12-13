"""Doodles: InfiniteTalk on Modal (owner 2026-12-12). Leo and Mia move AND talk in one model, mouths matched to each voice.
Free Modal credit (owner's account; secrets MODAL_TOKEN_ID / MODAL_TOKEN_SECRET). Weights live in a Modal Volume, downloaded once on a cheap CPU box.
Model: MeiGen InfiniteTalk multi-person (Apache-2.0) on Wan2.1 I2V 14B 480P, fp8 weights with the 4-step speed LoRA already merged.
Run: modal run motion_modal/app.py --image ref.png --leo leo.wav --mia mia.wav --prompt "..." --out result.mp4"""
import json, os, subprocess, time
import modal

app = modal.App('doodles-infinitetalk')
vol = modal.Volume.from_name('infinitetalk-weights', create_if_missing=True)
W = '/weights'
FA = 'https://github.com/Dao-AILab/flash-attention/releases/download/v2.7.4.post1/flash_attn-2.7.4.post1+cu12torch2.4cxx11abiFALSE-cp311-cp311-linux_x86_64.whl'
# CUDA devel base: the fp8 weights use optimum-quanto Marlin kernels, which compile once with nvcc (cached in the volume).
image = (modal.Image.from_registry('nvidia/cuda:12.1.1-devel-ubuntu22.04', add_python='3.11')
         .apt_install('git', 'ffmpeg', 'libgl1', 'libglib2.0-0', 'build-essential')
         .env({'CUDA_HOME': '/usr/local/cuda', 'TORCH_EXTENSIONS_DIR': '/weights/torch_ext', 'TORCH_CUDA_ARCH_LIST': '8.9'})
         .run_commands('git clone --depth 1 https://github.com/MeiGen-AI/InfiniteTalk.git /it', "sed -i 's/^from inspect import ArgSpec/# py3.11 removed ArgSpec (unused here)/' /it/wan/multitalk.py")
         .pip_install('opencv-python>=4.9.0.80', 'diffusers==0.33.1', 'transformers==4.49.0', 'tokenizers>=0.20.3', 'accelerate==1.1.1', 'tqdm', 'imageio', 'easydict',
                      'ftfy', 'imageio-ffmpeg', 'scikit-image', 'loguru', 'numpy>=1.23.5,<2', 'pyloudnorm', 'optimum-quanto==0.2.6', 'scenedetect', 'moviepy==1.0.3',
                      'decord', 'librosa', 'soundfile', 'huggingface_hub[hf_transfer]', 'safetensors', 'einops', 'sentencepiece', 'dashscope')
         .pip_install('xfuser==0.4.1', 'diffusers==0.33.1', 'misaki[en]', 'psutil', 'ninja')
         # torch last, so nothing installed later swaps its CUDA libraries (nccl mismatch broke the first GPU run)
         .pip_install('torch==2.4.1', 'torchvision==0.19.1', 'torchaudio==2.4.1', 'xformers==0.0.28', 'nvidia-nccl-cu12==2.20.5', index_url='https://download.pytorch.org/whl/cu121', extra_options='--force-reinstall --no-cache-dir')
         .pip_install(FA)
         .run_commands('python -c "import torch,xformers,flash_attn;print(torch.__version__,torch.cuda.is_available())"'))

FILES = [('Wan-AI/Wan2.1-I2V-14B-480P', ['config.json', 'Wan2.1_VAE.pth', 'models_clip_open-clip-xlm-roberta-large-vit-huge-14.pth', 'google/umt5-xxl/*', 'xlm-roberta-large/*'], 'Wan2.1-I2V-14B-480P'),
         ('TencentGameMate/chinese-wav2vec2-base', ['*.json', '*.bin', '*.txt'], 'chinese-wav2vec2-base'),
         ('MeiGen-AI/InfiniteTalk', ['quant_models/infinitetalk_multi_fp8_lora.*', 'quant_models/t5_fp8.safetensors', 'quant_models/t5_map_fp8.json'], 'InfiniteTalk')]


@app.function(image=image, volumes={W: vol}, timeout=3600, cpu=4, memory=8192)
def download():
    os.environ['HF_HUB_ENABLE_HF_TRANSFER'] = '1'
    from huggingface_hub import snapshot_download, hf_hub_download
    t = time.time()
    for repo, pats, d in FILES:
        snapshot_download(repo, allow_patterns=pats, local_dir=f'{W}/{d}'); print('have', repo, round(time.time() - t), 's', flush=True)
    hf_hub_download('TencentGameMate/chinese-wav2vec2-base', 'model.safetensors', revision='refs/pr/1', local_dir=f'{W}/chinese-wav2vec2-base')
    vol.commit(); print('weights ready', round(time.time() - t), 's', flush=True)


@app.function(image=image, volumes={W: vol}, gpu=os.environ.get('DOODLES_GPU', 'L4'), memory=49152, timeout=int(os.environ.get('DOODLES_TALK_TIMEOUT', '1500')))   # hard stop: a slow run can never burn an hour again
def talk(img: bytes, leo: bytes, mia: bytes, prompt: str, bbox: dict, steps: int = 4) -> dict:
    # bbox per person is [top, left, bottom, right] in picture pixels (InfiniteTalk indexes rows first).
    # 2026-12-12: given as [left, top, right, bottom] the masks landed on the wrong person and the voices swapped.
    t0 = time.time(); os.chdir('/it'); os.makedirs('/job', exist_ok=True)
    open('/job/ref.png', 'wb').write(img); open('/job/leo.wav', 'wb').write(leo); open('/job/mia.wav', 'wb').write(mia)
    json.dump({'prompt': prompt, 'cond_video': '/job/ref.png', 'audio_type': 'para', 'cond_audio': {'person1': '/job/leo.wav', 'person2': '/job/mia.wav'}, 'bbox': bbox}, open('/job/in.json', 'w'))
    cmd = ['python', 'generate_infinitetalk.py', '--ckpt_dir', f'{W}/Wan2.1-I2V-14B-480P', '--wav2vec_dir', f'{W}/chinese-wav2vec2-base',
           '--infinitetalk_dir', f'{W}/InfiniteTalk/multi/infinitetalk.safetensors', '--quant', 'fp8',
           '--quant_dir', f'{W}/InfiniteTalk/quant_models/infinitetalk_multi_fp8_lora.safetensors',
           '--input_json', '/job/in.json', '--size', 'infinitetalk-480', '--sample_steps', str(steps), '--sample_text_guide_scale', '1.0',
           '--sample_audio_guide_scale', '2.0', '--offload_model', 'False', '--sample_shift', '2', '--mode', 'streaming', '--motion_frame', '9', '--save_file', '/job/out']
    # print progress live (with seconds since start) so even a timed-out job shows where the time went
    t1 = time.time(); p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1); lines = []
    for ln in p.stdout:
        lines.append(ln)
        if 'INFO' in ln or '%|' in ln or 'Error' in ln: print(f'[{time.time() - t0:6.0f}s] {ln.rstrip()[:200]}', flush=True)
    p.wait(); r = subprocess.CompletedProcess(cmd, p.returncode, ''.join(lines), '')
    full = r.stdout
    keep = [ln for ln in full.splitlines() if ('INFO' in ln or 'it]' in ln or 'Error' in ln or 'Traceback' in ln) and 'ffmpeg' not in ln.lower()]
    print('generate took', round(time.time() - t1), 's', flush=True)
    vol.commit()   # keep the compiled kernels for the next run
    log = '\n'.join(keep[-120:]) + '\n---tail---\n' + full[-2500:]
    mp4 = '/job/out.mp4'
    return {'ok': os.path.exists(mp4), 'seconds': round(time.time() - t0), 'log': log, 'video': open(mp4, 'rb').read() if os.path.exists(mp4) else b''}


@app.local_entrypoint()
def main(image: str, leo: str, mia: str, prompt: str, out: str, bbox: str = '{}', skip_download: bool = False):
    if not skip_download: download.remote()
    res = talk.remote(open(image, 'rb').read(), open(leo, 'rb').read(), open(mia, 'rb').read(), prompt, json.loads(bbox))
    print(res['log']); print('GPU job seconds:', res['seconds'])
    if res['ok']: open(out, 'wb').write(res['video']); print('saved', out)
    else: raise SystemExit('no video')
