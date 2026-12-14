"""How It Ticks 3D (owner 2026-12-14): render a topic's 3D film on Modal GPUs (owner's free credit, spend limit $0).
A topic = scripts/ht3d/<topic>.json (narration) + motion_modal/scenes/<topic>.py (Blender scene, motion and cameras).
The film is split into chunks of frames that render at the same time on separate L4 GPUs, then joined.
Usage: modal run motion_modal/ht3d_film.py --scene seatbelt --timeline timeline.json --out film.mp4 [--samples 40] [--chunks 8]"""
import modal, pathlib

image = (modal.Image.debian_slim(python_version='3.11')
         .apt_install('wget', 'xz-utils', 'ffmpeg', 'libxi6', 'libxrender1', 'libxkbcommon0', 'libgl1', 'libegl1', 'libsm6', 'libxext6', 'libxxf86vm1', 'libxfixes3')
         .run_commands('mkdir -p /opt/bl && cd /opt/bl && wget -q https://download.blender.org/release/Blender4.2/blender-4.2.3-linux-x64.tar.xz '
                       '&& tar xf blender-4.2.3-linux-x64.tar.xz && rm blender-4.2.3-linux-x64.tar.xz')
         .add_local_dir(str(pathlib.Path(__file__).parent / 'scenes'), '/opt/scenes'))
app = modal.App('ht3d-film', image=image)


@app.function(gpu='L4', timeout=3600, max_containers=8)
def chunk(args) -> tuple:
    import os, subprocess, time
    f0, f1, timeline, samples, scene = args
    pathlib.Path('/tmp/timeline.json').write_text(timeline); t = time.time()
    env = {**os.environ, 'TIMELINE': '/tmp/timeline.json', 'OUT': '/tmp/fr', 'F0': str(f0), 'F1': str(f1), 'SAMPLES': str(samples), 'DEVICE': 'GPU'}
    r = subprocess.run(['/opt/bl/blender-4.2.3-linux-x64/blender', '-b', '-P', f'/opt/scenes/{scene}.py'], capture_output=True, text=True, env=env)
    log = '\n'.join(l for l in (r.stdout + r.stderr).splitlines() if 'DEVICE' in l or 'RENDER_SECONDS' in l or 'Error' in l or 'Traceback' in l)
    if r.returncode or not os.path.isdir('/tmp/fr'):
        raise RuntimeError(f'chunk {f0}-{f1} failed:\n' + (r.stdout + r.stderr)[-3000:])
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-framerate', '24', '-start_number', str(f0), '-i', '/tmp/fr/f_%05d.png',
                    '-c:v', 'libx264', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-crf', '16', '/tmp/part.mp4'], check=True)
    return f0, pathlib.Path('/tmp/part.mp4').read_bytes(), round(time.time() - t), log


@app.function(timeout=900, cpu=2)
def motion(args) -> bytes:
    """No pictures, CPU only: how every part moves, so each part gets its own sound (owner 2026-12-14)."""
    import os, subprocess
    timeline, scene = args
    pathlib.Path('/tmp/timeline.json').write_text(timeline)
    env = {**os.environ, 'TIMELINE': '/tmp/timeline.json', 'OUT': '/tmp/mo', 'MOTION_ONLY': '1', 'DEVICE': 'CPU'}
    r = subprocess.run(['/opt/bl/blender-4.2.3-linux-x64/blender', '-b', '-P', f'/opt/scenes/{scene}.py'], capture_output=True, text=True, env=env)
    p = pathlib.Path('/tmp/mo/motion.json')
    if not p.is_file(): raise RuntimeError('motion pass failed:\n' + (r.stdout + r.stderr)[-2000:])
    return p.read_bytes()


@app.local_entrypoint()
def main(scene: str = 'seatbelt', timeline: str = 'timeline.json', out: str = 'film.mp4', samples: int = 40, chunks: int = 8):
    if not (pathlib.Path(__file__).parent / 'scenes' / f'{scene}.py').is_file(): raise SystemExit(f'no scene module for {scene}')
    import json, subprocess, tempfile
    tl = pathlib.Path(timeline).read_text(); n = int(json.loads(tl)['seconds'] * 24)
    step = -(-n // chunks); jobs = [(a, min(a + step - 1, n), tl, samples, scene) for a in range(1, n + 1, step)]
    parts, gpu = {}, 0
    mo = motion.spawn((tl, scene))   # runs beside the GPU chunks
    for f0, data, secs, log in chunk.map(jobs):
        parts[f0] = data; gpu += secs; print(f'chunk {f0}: {secs} s\n{log}', flush=True)
    d = pathlib.Path(tempfile.mkdtemp()); lst = []
    for f0 in sorted(parts):
        (d / f'{f0:05d}.mp4').write_bytes(parts[f0]); lst.append(f"file '{d / f'{f0:05d}.mp4'}'")
    (d / 'list.txt').write_text('\n'.join(lst))
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', str(d / 'list.txt'), '-c', 'copy', out], check=True)
    try:
        pathlib.Path(out).with_name('motion.json').write_bytes(mo.get()); print('motion.json saved (each part gets its own sound)')
    except Exception as e: print('motion pass failed; the sound falls back to picture motion:', str(e)[:300])
    print(f'GPU job seconds: {gpu}  frames: {n}  saved {out}')
