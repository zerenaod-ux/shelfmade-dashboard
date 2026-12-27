"""THE SECOND MACHINE (2026-12-26): draws the Doodles stills on this GitHub runner's own processor when Kaggle cannot.

Same picture model as Kaggle (FLUX.2 klein 4B, the distilled 4-step model), same prefix + prompt, same seed numbers, same
reference picture rules as doodles_engine/cutout/stills_kernel.py:
  no source        -> edit the approved reference frame (assets/ref_base.png): this is what keeps Leo and Mia on model
  src_out          -> edit a picture made earlier in THIS run (the scene's master)
  src (repo path)  -> edit that picture from the repo;  src (https) -> download it and edit it
What is different, and why it can never be pixel-identical: the model runs from quantized files (GGUF) in
stable-diffusion.cpp on a processor, not in half-float diffusers on a graphics card, so the same seed gives a different
picture of the same thing. Every picture still goes through the same picture check as Kaggle's.

Called by stills_machine.py:  draw(jobs_file_content, out_dir, role) -> (ok, detail)
By hand:  python cpu_stills.py <jobs path under doodles_engine/cutout/> <out dir> [stills|remake]

Free: the runner is a public repo's runner; the model files come from Hugging Face (no account, no key)."""
import hashlib, json, os, shutil, subprocess, sys, time, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
CUTOUT = ROOT / 'doodles_engine' / 'cutout'
REPO = os.environ.get('GITHUB_REPOSITORY') or 'zerenaod-ux/shelfmade-dashboard'

# stable-diffusion.cpp, pinned to the commit the measurement was made with (doodles-cpu-probe, 2026-12-26)
SDCPP = 'https://github.com/leejet/stable-diffusion.cpp'
SDCPP_PIN = '75c49f8551fd1c9fb2b7747a78311a138a7e29e6'
# (Hugging Face repo, file pattern, local name, smallest believable size in bytes)
MODELS = [
    ('leejet/FLUX.2-klein-4B-GGUF', r'Q8_0.*\.gguf$', 'klein.gguf', 3_000_000_000),
    ('unsloth/Qwen3-4B-GGUF', r'Qwen3-4B-Q4_K_M\.gguf$', 'qwen.gguf', 2_000_000_000),
    ('Comfy-Org/flux2-klein-4B', r'vae/.*\.safetensors$', 'vae.safetensors', 100_000_000),
]
STEPS = 4            # the distilled model's step count, the same as on Kaggle
MULTIPLE = 16        # picture sides the model accepts

# ---------------------------------------------------------------- pure parts (tested offline)


def settings():
    """Numbers from systems/doodles/rules.yml, with the same numbers as defaults."""
    d = {'stills_cpu_scale': 1.0, 'stills_cpu_budget_min': 200, 'stills_cpu_remake_budget_min': 60, 'stills_cpu_picture_timeout_min': 40}
    try:
        sys.path.insert(0, str(HERE.parents[2]))
        import rules as R
        d.update({k: v for k, v in R.load().items() if k in d})
    except Exception as e:
        print('rules.yml not read (%s); defaults used' % str(e)[:60])
    return d


def draw_size(w, h, scale):
    """The size the picture is drawn at: w x h times scale, each side rounded to the model's multiple, never larger
    than asked. scale 1.0 = the same 1088 x 1920 Kaggle draws."""
    f = max(0.25, min(1.0, float(scale)))
    r = lambda v: max(MULTIPLE, int(round(int(v) * f / MULTIPLE)) * MULTIPLE)
    return min(r(w), int(w) // MULTIPLE * MULTIPLE or MULTIPLE), min(r(h), int(h) // MULTIPLE * MULTIPLE or MULTIPLE)


def seed_of(job, s):
    """The same seed numbers the Kaggle kernel uses: job seed (default 11) + 101 for each further picture."""
    return int(job.get('seed', 11)) + 101 * int(s)


def plan(jobs, role):
    """The order pictures are drawn in: [(job, seed index)].
    stills: as written (the master first, each job's pictures together), like the Kaggle kernel.
    remake: the FIRST picture of every job, then the second of every job, and so on, so that when the time budget ends
            every failed line has had the same number of tries (Kaggle draws all of them; a processor may not have time)."""
    if role != 'remake':
        return [(j, s) for j in jobs for s in range(max(1, int(j.get('seeds', 1))))]
    top = max([max(1, int(j.get('seeds', 1))) for j in jobs] or [0])
    return [(j, s) for s in range(top) for j in jobs if s < max(1, int(j.get('seeds', 1)))]


def source_of(job, out_dir):
    """Which picture this job edits: ('ref', path) | ('made', path) | ('repo', path) | ('url', address)."""
    if job.get('src_out'): return 'made', str(Path(out_dir) / ('%s.png' % job['src_out']))
    if job.get('src'):
        s = str(job['src'])
        if s.startswith('https://'): return 'url', s
        return 'repo', str(CUTOUT / s)
    return 'ref', str(CUTOUT / 'assets' / 'ref_base.png')


def command(sd, models, ref, prompt, w, h, seed, out, threads):
    """The exact stable-diffusion.cpp command for one picture (reference-image edit, 4 steps, guidance 1.0 as on Kaggle)."""
    m = Path(models)
    return [str(sd), '--diffusion-model', str(m / 'klein.gguf'), '--vae', str(m / 'vae.safetensors'), '--llm', str(m / 'qwen.gguf'),
            '-r', str(ref), '-p', prompt, '--cfg-scale', '1.0', '--sampling-method', 'euler', '--steps', str(STEPS),
            '-W', str(int(w)), '-H', str(int(h)), '-s', str(int(seed)), '-t', str(int(threads)), '--diffusion-fa', '-o', str(out)]


def fits(elapsed_s, per_picture_s, budget_s):
    """May another picture be started? Not when the last one's time would run past the budget."""
    return elapsed_s + per_picture_s <= budget_s


def verdict(role, wanted, made, master_ok):
    """(ok, detail) for the whole drawing step.
    stills: every picture must be there. A video with holes is not delivered from here (the build fails with a clear line).
    remake: any number is fine, the picture check uses what there is; none at all is a failure the fix step tolerates."""
    if role != 'remake':
        if not master_ok: return False, 'the master picture was not drawn'
        if made < wanted: return False, 'only %d of %d pictures were drawn' % (made, wanted)
        return True, '%d pictures' % made
    return (made > 0), '%d of %d pictures' % (made, wanted)


def engine_tag(cpu_flags):
    """Release tag of the built program for this kind of processor (a build made on one kind may not start on another)."""
    return 'doodles-cpu-engine-%s-%s' % (SDCPP_PIN[:10], hashlib.sha1(' '.join(sorted(cpu_flags.split())).encode()).hexdigest()[:8])


# ---------------------------------------------------------------- the machine


def sh(cmd, timeout=None, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, **kw)


def cpu_flags():
    try: return next(l.split(':', 1)[1] for l in Path('/proc/cpuinfo').read_text().splitlines() if l.startswith('flags'))
    except Exception: return 'unknown'


def engine(home):
    """The stable-diffusion.cpp program: from our own release if this kind of processor has built it before (seconds),
    else built from the pinned source (about a quarter of an hour) and put on that release for the next time."""
    sd = home / 'sd-cli'
    works = lambda: sd.is_file() and sh([str(sd), '--help'], timeout=60).returncode == 0
    if works(): return sd
    tag = engine_tag(cpu_flags()); t = time.time()
    if shutil.which('gh') and os.environ.get('GH_TOKEN'):
        sh(['gh', 'release', 'download', tag, '-R', REPO, '-p', 'sd-cli', '-D', str(home), '--clobber'], timeout=300)
        if sd.is_file(): sd.chmod(0o755)
        if works(): print('CPU ENGINE: from release %s (%d s)' % (tag, time.time() - t), flush=True); return sd
    src = home / 'sdcpp'; shutil.rmtree(src, ignore_errors=True)
    steps = [['git', 'clone', '-q', SDCPP, str(src)], ['git', '-C', str(src), 'checkout', '-q', SDCPP_PIN],
             ['git', '-C', str(src), 'submodule', 'update', '-q', '--init', '--recursive'],
             ['cmake', '-S', str(src), '-B', str(src / 'build'), '-DCMAKE_BUILD_TYPE=Release'],
             ['cmake', '--build', str(src / 'build'), '--config', 'Release', '-j', str(os.cpu_count() or 4), '--target', 'sd-cli']]
    for c in steps:
        r = sh(c, timeout=3000)
        if r.returncode != 0: raise RuntimeError('engine build failed at %s: %s' % (' '.join(c[:3]), (r.stderr or r.stdout)[-300:]))
    shutil.copy(src / 'build' / 'bin' / 'sd-cli', sd); sd.chmod(0o755)
    if not works(): raise RuntimeError('the built engine does not start')
    print('CPU ENGINE: built from source at %s (%d s)' % (SDCPP_PIN[:10], time.time() - t), flush=True)
    if shutil.which('gh') and os.environ.get('GH_TOKEN'):       # keep it for the next run on this kind of processor
        r = sh(['gh', 'release', 'create', tag, str(sd), '-R', REPO, '--prerelease', '--title', 'Doodles second machine: picture program %s' % SDCPP_PIN[:10],
                '--notes', 'stable-diffusion.cpp built from source at the pinned commit, for one kind of runner processor. Not a video.'], timeout=300)
        if r.returncode != 0: sh(['gh', 'release', 'upload', tag, str(sd), '-R', REPO, '--clobber'], timeout=300)
    return sd


def model_files(home):
    """Download the three model files (about 7 GB, a few minutes). A file that is already there and big enough is kept."""
    import re
    m = home / 'models'; m.mkdir(parents=True, exist_ok=True)
    for repo, pat, name, least in MODELS:
        f = m / name
        if f.is_file() and f.stat().st_size >= least: continue
        t = time.time()
        with urllib.request.urlopen('https://huggingface.co/api/models/%s/tree/main?recursive=1' % repo, timeout=60) as r:
            files = [x['path'] for x in json.loads(r.read()) if x.get('type') == 'file']
        hit = [p for p in files if re.search(pat, p)]
        if not hit: raise RuntimeError('no file like %s in %s' % (pat, repo))
        r = sh(['curl', '-sSL', '--fail', '--retry', '4', '--retry-delay', '5', '-o', str(f), 'https://huggingface.co/%s/resolve/main/%s' % (repo, hit[0])], timeout=1800)
        if r.returncode != 0 or not f.is_file() or f.stat().st_size < least:
            raise RuntimeError('model file %s from %s did not arrive whole: %s' % (hit[0], repo, (r.stderr or '')[-200:]))
        print('CPU MODEL: %s %s %.2f GB in %d s' % (repo, hit[0], f.stat().st_size / 1e9, time.time() - t), flush=True)
    return m


def fetch(url, home):
    f = home / 'src' / (hashlib.sha1(url.encode()).hexdigest()[:10] + '_' + os.path.basename(url)); f.parent.mkdir(parents=True, exist_ok=True)
    if not f.is_file(): urllib.request.urlretrieve(url, f)
    return str(f)


def draw(J, out, role='stills', _engine=engine, _models=model_files, _run=None, _now=time.time, _settings=None):
    """Draw the jobs of one jobs file into out. -> (ok, detail). Never raises: a failure is a reason, in words."""
    from PIL import Image
    S = _settings or settings()
    home = Path(os.environ.get('DOODLES_CPU_HOME') or (Path.home() / '.cache' / 'doodles-cpu')); home.mkdir(parents=True, exist_ok=True)
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    t0 = _now()
    try:
        sd = _engine(home); models = _models(home)
    except Exception as e:
        return False, 'the picture program could not be set up: %s' % str(e)[:300]
    budget_s = 60 * float(S['stills_cpu_remake_budget_min' if role == 'remake' else 'stills_cpu_budget_min'])
    per_max_s = 60 * float(S['stills_cpu_picture_timeout_min'])
    order = plan(J['jobs'], role); wanted = len(order); made = 0; times = []; t_draw = _now()
    threads = os.cpu_count() or 4
    print('SECOND MACHINE: %d pictures to draw (%s), scale %.2f, %d threads, budget %d min (set-up took %d s)' % (
        wanted, role, float(S['stills_cpu_scale']), threads, budget_s // 60, t_draw - t0), flush=True)
    run = _run or (lambda cmd, timeout: sh(cmd, timeout=timeout))
    for job, s in order:
        name = '%s_%d' % (job['name'], s); target = out / (name + '.png')
        if target.is_file(): made += 1; continue
        est = (sum(times) / len(times)) if times else 0
        if not fits(_now() - t_draw, est, budget_s):
            print('SECOND MACHINE: time budget of %d min reached after %d of %d pictures' % (budget_s // 60, made, wanted), flush=True); break
        kind, src = source_of(job, out)
        try:
            if kind == 'url': src = fetch(src, home)
            if not Path(src).is_file():
                print('skip', name, 'no', os.path.basename(src), flush=True); continue
            w, h = int(job['w']), int(job['h']); dw, dh = draw_size(w, h, S['stills_cpu_scale'])
            ref = home / 'ref_in.png'
            Image.open(src).convert('RGB').resize((dw, dh), Image.LANCZOS).save(ref)
            tmp = home / 'drawn.png'; tmp.unlink(missing_ok=True)
            t = _now()
            r = run(command(sd, models, ref, J['prefix'][job['kind']] + job['prompt'], dw, dh, seed_of(job, s), tmp, threads), per_max_s)
            if r.returncode != 0 or not tmp.is_file():
                print('FAILED', name, 'exit', r.returncode, ((r.stderr or '') + (r.stdout or ''))[-300:].replace('\n', ' | '), flush=True); continue
            im = Image.open(tmp).convert('RGB')
            if im.size != (w, h): im = im.resize((w, h), Image.LANCZOS)
            im.save(target); made += 1; times.append(_now() - t)
            print('made', name, '%d s' % times[-1], '(drawn at %dx%d)' % (dw, dh), flush=True)
        except subprocess.TimeoutExpired:
            print('FAILED', name, 'took longer than %d min' % (per_max_s // 60), flush=True)
        except Exception as e:
            print('FAILED', name, str(e)[:200], flush=True)
    ok, detail = verdict(role, wanted, made, (out / 'master_0.png').is_file() or role == 'remake')
    if times: detail += ', %.1f min a picture, %d min in all' % (sum(times) / len(times) / 60, (_now() - t0) // 60)
    print('SECOND MACHINE %s: %s' % ('DREW' if ok else 'COULD NOT DRAW', detail), flush=True)
    return ok, detail


if __name__ == '__main__':
    if len(sys.argv) < 3: raise SystemExit(__doc__)
    ok, why = draw(json.loads((CUTOUT / sys.argv[1]).read_text()), sys.argv[2], (sys.argv[3:] or ['stills'])[0])
    sys.exit(0 if ok else 1)
