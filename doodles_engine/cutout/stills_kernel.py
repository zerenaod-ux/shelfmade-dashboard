"""Kaggle FREE GPU kernel (stills only, owner 2026-12-14 19:24: Kaggle is fine for still pictures, not for AI video).
Makes the extra drawings the cut-out rig needs, in the exact Doodles look: FLUX.2 klein 4B edits the approved
cut-out frame (ref_base.png, Leo in the mustard hoodie, Mia in the teal sweater).
  variants  : the same frame with ONE change (frown, shout, grin, an arm raised...) -> aligned later onto the rig
  plates    : empty places in the same world (kitchen, hallway, sofa, park...) for new scenes
Output: /kaggle/working/out/*.png and DONE. Downloads its inputs from the public repo (internet on)."""
import subprocess, json, os, time, gc
subprocess.run('pip install -q -U diffusers transformers accelerate sentencepiece protobuf 2>&1 | tail -1', shell=True)
import torch, urllib.request
from PIL import Image
OUT = '/kaggle/working/out'; os.makedirs(OUT, exist_ok=True)
RAW = 'https://raw.githubusercontent.com/zerenaod-ux/shelfmade-dashboard/master/doodles_engine/cutout/'
urllib.request.urlretrieve(RAW + 'assets/ref_base.png', '/kaggle/working/ref_base.png')
JOBS = 'stills_jobs.json'   # the workflow can point this at another jobs file
urllib.request.urlretrieve(RAW + JOBS, '/kaggle/working/jobs.json')
# 2026-12-26: a time budget for REMAKE runs (0 = none, as before; stills_machine.py sets it). Run 52019587735's remake
# (39 jobs, about 100 pictures) drew for 72 minutes and was still drawing when the build job hit its time limit, so a
# finished set of stills gave no video. With a budget the pictures are drawn in ROUNDS (the first picture of every job,
# then the second of every job ...), drawing stops when the budget is used, and the run ends cleanly with what it has.
BUDGET_MIN = 0


def draw_order(jobs, rounds):
    """[(job, seed index)]: as written (each job's pictures together), or in rounds so every job gets one try first."""
    n = lambda j: max(1, int(j.get('seeds', 1)))
    if not rounds: return [(j, s) for j in jobs for s in range(n(j))]
    return [(j, s) for s in range(max([n(j) for j in jobs] or [0])) for j in jobs if s < n(j)]


J = json.load(open('/kaggle/working/jobs.json'))
from diffusers import Flux2KleinPipeline
t0 = time.time()
p = Flux2KleinPipeline.from_pretrained('black-forest-labs/FLUX.2-klein-4B', torch_dtype=torch.float16)
p.enable_model_cpu_offload()
print('model loaded', round(time.time() - t0), flush=True)
ref = Image.open('/kaggle/working/ref_base.png').convert('RGB')
for jb, s in draw_order(J['jobs'], BUDGET_MIN > 0):
    out = f"{OUT}/{jb['name']}_{s}.png"
    if os.path.exists(out): continue
    if BUDGET_MIN > 0 and time.time() - t0 > BUDGET_MIN * 60:
        print('time budget of', BUDGET_MIN, 'min used; stopping with the pictures made so far', flush=True); break
    t = time.time()
    src = ref
    if jb.get('src_out'):   # 2026-12-15 storybook: edit a picture made earlier in THIS run (the scene's master)
        sp = f"{OUT}/{jb['src_out']}.png"
        if not os.path.exists(sp): print('skip', jb['name'], 'no', jb['src_out'], flush=True); continue
        src = Image.open(sp).convert('RGB')
    elif jb.get('src'):   # edit another approved still (e.g. a pose) instead of the reference frame
        # 2026-12-22: a full https address is downloaded as it is (the storybook remake draws a failed picture from
        # an earlier picture that passed, kept on a release, see picture_check.py jobs()); a repo path as before.
        full = str(jb['src']).startswith('https://')
        sp = '/kaggle/working/' + (('src%08x_' % (abs(hash(jb['src'])) % (16 ** 8))) if full else '') + os.path.basename(jb['src'])
        try:
            if not os.path.exists(sp): urllib.request.urlretrieve(jb['src'] if full else RAW + jb['src'], sp)
        except Exception as e:
            if not full: raise
            print('skip', jb['name'], 'source not reachable:', str(e)[:80], flush=True); continue
        src = Image.open(sp).convert('RGB')
    img = p(image=[src], prompt=J['prefix'][jb['kind']] + jb['prompt'], width=int(jb['w']), height=int(jb['h']),
            num_inference_steps=4, guidance_scale=1.0, generator=torch.Generator('cpu').manual_seed(int(jb.get('seed', 11)) + 101 * s)).images[0]
    img.save(out); print('made', out, round(time.time() - t), 's', flush=True)
open(OUT + '/DONE', 'w').write('ok')
print('all done', round(time.time() - t0), flush=True)
