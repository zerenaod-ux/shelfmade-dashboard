"""Doodles Kaggle steps on Modal (2026-12-14). Kaggle's free GPU queue stayed 'queued' for 90 minutes on both runs today, so no
video was made. When Kaggle has no GPU, the SAME Kaggle script runs here on one L4 from the owner's free credit:
stage 1 (kaggle_make_kernel.py: voices, picture, word timing, about $0.05 to $0.10) or lip-sync (ls_kernel.py, LatentSync).
Run: modal run motion_modal/kaggle_on_modal.py --kernel kaggle_make_kernel.py --indir <in> --outdir <dl>"""
import io, os, pathlib, tarfile
import modal

app = modal.App('doodles-kaggle-on-modal')
cache = modal.Volume.from_name('doodles-stage1-cache', create_if_missing=True)
image = (modal.Image.debian_slim(python_version='3.11').apt_install('ffmpeg', 'libgl1', 'libglib2.0-0', 'git', 'build-essential')
         .pip_install('torch==2.7.1', 'torchaudio==2.7.1', index_url='https://download.pytorch.org/whl/cu126')
         .pip_install('numpy<2', 'opencv-python-headless', 'pillow', 'soundfile', 'scipy', 'huggingface_hub[hf_transfer]', 'librosa',
                      'diffusers', 'transformers', 'accelerate', 'sentencepiece', 'protobuf', 'qwen-tts', 'ftfy', 'imageio', 'imageio-ffmpeg',
                      'torch==2.7.1', 'torchaudio==2.7.1', extra_index_url='https://download.pytorch.org/whl/cu126')
         # 2026-12-14: the first Modal run died in 69 s (Kaggle has these preinstalled). Pin torch so the kernel's own
         # 'pip install -U' can't swap in a CUDA build this machine can't run.
         .run_commands('printf "torch==2.7.1\\ntorchaudio==2.7.1\\nnumpy<2\\n" > /opt/constraints.txt')
         .env({'PIP_CONSTRAINT': '/opt/constraints.txt'})
         .add_local_dir(str(pathlib.Path(__file__).resolve().parents[1] / 'doodles_engine'), '/opt/doodles'))


@app.function(image=image, gpu='L4', volumes={'/cache': cache}, timeout=2400, memory=32768)
def run(inputs: bytes, kernel: str) -> tuple:
    import subprocess, time
    t0 = time.time()
    os.makedirs('/kaggle/input/doodles', exist_ok=True); os.makedirs('/kaggle/working', exist_ok=True); os.makedirs('/kaggle/temp', exist_ok=True)
    tarfile.open(fileobj=io.BytesIO(inputs)).extractall('/kaggle/input/doodles')
    env = {**os.environ, 'HF_HOME': '/cache/hf', 'HF_HUB_ENABLE_HF_TRANSFER': '1'}
    r = subprocess.run(['python', '/opt/doodles/' + kernel], capture_output=True, text=True, env=env, cwd='/kaggle/working')
    cache.commit()
    os.makedirs('/kaggle/working/out', exist_ok=True)
    (pathlib.Path('/kaggle/working/out') / 'modal.log').write_text((r.stdout + r.stderr)[-20000:])
    print('KERNEL LOG TAIL:\n' + (r.stdout + r.stderr)[-3000:], flush=True)
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode='w:gz') as t: t.add('/kaggle/working/out', arcname='out')
    return buf.getvalue(), round(time.time() - t0), r.returncode


@app.local_entrypoint()
def main(indir: str, outdir: str, kernel: str = 'kaggle_make_kernel.py'):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode='w:gz') as t:
        for f in pathlib.Path(indir).iterdir():
            if f.name != 'dataset-metadata.json': t.add(str(f), arcname=f.name)
    data, secs, code = run.remote(buf.getvalue(), kernel)
    pathlib.Path(outdir).mkdir(parents=True, exist_ok=True)
    tarfile.open(fileobj=io.BytesIO(data)).extractall(outdir)
    print(f'GPU job seconds: {secs}  exit {code}', flush=True)
