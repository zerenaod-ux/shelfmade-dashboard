"""Geary Town on Modal GPUs (owner 2026-12-14): the kids channel has its OWN Modal account (workspace gearytownkids,
owner set spend limit $0 and a $30 usage limit). Workflow kids-film-gpu.yml passes MODAL_KIDS_TOKEN_ID/SECRET, so How It
Ticks and the other systems never touch this credit.
Same job split as motion_modal/ht3d_film.py: the episode's frames are cut into chunks that render at the same time on
separate L4 GPUs, every frame (no animation on twos), 1920x1080, then joined in order.
Usage: modal run kids_engine/modal_film.py --episode ep001 --timeline work/timeline.json --out work/film.mp4 [--samples 64] [--chunks 10]"""
import modal, pathlib

HERE = pathlib.Path(__file__).parent
ROOT = HERE.parent
image = (modal.Image.debian_slim(python_version='3.11')
         .apt_install('wget', 'xz-utils', 'ffmpeg', 'libxi6', 'libxrender1', 'libxkbcommon0', 'libgl1', 'libegl1', 'libsm6', 'libxext6', 'libxxf86vm1', 'libxfixes3')
         .run_commands('mkdir -p /opt/bl && cd /opt/bl && wget -q https://download.blender.org/release/Blender4.2/blender-4.2.3-linux-x64.tar.xz '
                       '&& tar xf blender-4.2.3-linux-x64.tar.xz && rm blender-4.2.3-linux-x64.tar.xz')
         # same folder layout as the repo, because geary_common finds ht3d_common and the font by relative path
         .add_local_dir(str(HERE / 'scenes'), '/opt/ge/kids_engine/scenes')
         .add_local_dir(str(ROOT / 'motion_modal' / 'scenes'), '/opt/ge/motion_modal/scenes')
         .add_local_dir(str(ROOT / 'tools' / 'fonts'), '/opt/ge/tools/fonts'))
app = modal.App('geary-film', image=image)
BL = '/opt/bl/blender-4.2.3-linux-x64/blender'


# 2026-12-15 cost check (Modal usage page): CPU cost was almost as much as the GPU ($9.09 CPU vs $10.74 L4), because Blender
# used every core. Cap the CPU at 4 cores, run Blender with 4 threads and denoise on the GPU.
@app.function(gpu='L4', timeout=3600, max_containers=10, cpu=(1.0, 4.0))
def chunk(args) -> tuple:
    import os, subprocess, time
    f0, f1, timeline, samples, episode, res = args
    pathlib.Path('/tmp/timeline.json').write_text(timeline); t = time.time()
    env = {**os.environ, 'TIMELINE': '/tmp/timeline.json', 'OUT': '/tmp/fr', 'F0': str(f0), 'F1': str(f1), 'SAMPLES': str(samples),
           'DEVICE': 'GPU', 'STEP': '1', 'RES': res}
    r = subprocess.run([BL, '-b', '-t', '4', '-P', f'/opt/ge/kids_engine/scenes/{episode}.py'], capture_output=True, text=True, env=env)
    log = '\n'.join(l for l in (r.stdout + r.stderr).splitlines() if 'DEVICE' in l or 'RENDER_SECONDS' in l or 'Error' in l or 'Traceback' in l)
    if r.returncode or not os.path.isdir('/tmp/fr') or not os.listdir('/tmp/fr'):
        raise RuntimeError(f'chunk {f0}-{f1} failed:\n' + (r.stdout + r.stderr)[-3000:])
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-framerate', '24', '-start_number', str(f0), '-i', '/tmp/fr/f_%05d.png',
                    '-c:v', 'libx264', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-crf', '15', '/tmp/part.mp4'], check=True)
    return f0, pathlib.Path('/tmp/part.mp4').read_bytes(), round(time.time() - t), log


@app.local_entrypoint()
def main(episode: str = 'ep001', timeline: str = 'timeline.json', out: str = 'film.mp4', samples: int = 64, chunks: int = 10,
         res: str = '1920x1080', frames: str = '', span: str = ''):
    if not (HERE / 'scenes' / f'{episode}.py').is_file(): raise SystemExit(f'no scene module for {episode}')
    import json, subprocess, tempfile
    tl = pathlib.Path(timeline).read_text(); n = int(json.loads(tl)['seconds'] * 24)
    if frames:   # look check: a few single frames, saved as PNGs next to out
        jobs = [(int(f), int(f), tl, samples, episode, res) for f in frames.split(',') if f.strip()]
    else:   # span "a-b": re-render only frames a..b (a fix of one part; spliced into the old film afterwards)
        a0, a1 = (int(x) for x in span.split('-')) if span else (1, n)
        step = -(-(a1 - a0 + 1) // chunks); jobs = [(a, min(a + step - 1, a1), tl, samples, episode, res) for a in range(a0, a1 + 1, step)]
    parts, gpu = {}, 0
    for f0, data, secs, log in chunk.map(jobs):
        parts[f0] = data; gpu += secs; print(f'chunk {f0}: {secs} s\n{log}', flush=True)
    d = pathlib.Path(tempfile.mkdtemp()); lst = []
    for f0 in sorted(parts):
        (d / f'{f0:05d}.mp4').write_bytes(parts[f0]); lst.append(f"file '{d / f'{f0:05d}.mp4'}'")
    if frames:
        for f0 in sorted(parts):
            subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(d / f'{f0:05d}.mp4'), '-frames:v', '1',
                            str(pathlib.Path(out).with_name(f'look_{f0:05d}.png'))], check=True)
    else:
        (d / 'list.txt').write_text('\n'.join(lst))
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', str(d / 'list.txt'), '-c', 'copy', out], check=True)
    # L4 on Modal: $0.000206/s (price checked 2026-12-14) per GPU second (owner's own credit; spend limit $0 stops it at the credit)
    print(f'GPU job seconds: {gpu}  frames: {len(jobs) if frames else n}  about ${gpu * 0.000206:.2f}  saved {out}')
