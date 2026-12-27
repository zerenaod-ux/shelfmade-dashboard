"""THE SECOND MACHINE AS A FARM (2026-12-26): the build asks free public runners to draw the stills side by side.

Why a farm: one picture takes 26.8 minutes on one free runner (544 x 960, measured 2026-12-26 11:10 PM CT, doodles-cpu-probe
run 52056084292), a story has 21, and one runner alone would need 9.4 hours. On stills_cpu_shards runners (6) the same
story is about 2 hours 40 minutes: the master first (one runner, about 35 minutes with set-up), then the 20 others, four
or three to a runner (about 2 hours). NOT yet measured end to end when this was written; the first real run measures it.

How it works, the same shape as the Kaggle step (push, wait, fetch):
  1. start the workflow doodles-cpu-stills with the jobs file (already pushed to master), a release tag and the role
  2. the runners put every picture on that release as it is made, and DONE.txt when all of them have ended
  3. this file waits for DONE.txt, at most stills_cpu_budget_min (remake: stills_cpu_remake_budget_min); when the time
     is up it CANCELS the farm's run (nothing is left running for nobody) and takes the pictures that are there
  4. the pictures are copied into the out folder; the release stays, so the pictures can be looked at later
stills: every picture must be there, or the step fails. remake: any number is fine (the picture check uses what there is).

Called by stills_machine.py:  draw(jobs_file_content, out_dir, role, jobs_path) -> (ok, detail)"""
import json, os, re, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cpu_stills as C

WORKFLOW = 'doodles-cpu-stills.yml'
POLL_S = 60

# ---------------------------------------------------------------- pure parts (tested offline)


def tag_for(jobs_path, role, run_id):
    """The release the farm's pictures go on: one per drawing step of one build, never reused."""
    stem = re.sub(r'[^A-Za-z0-9]+', '-', re.sub(r'\.json$', '', str(jobs_path))).strip('-')
    return 'doodles-cpustills-%s-%s-%s' % (stem, 'remake' if role == 'remake' else 'stills', re.sub(r'[^0-9A-Za-z]', '', str(run_id)) or 'hand')


def done_count(text):
    """DONE.txt's first line -> (made, wanted), or None when it is not a DONE line."""
    m = re.match(r'DONE (\d+) of (\d+) pictures', (text or '').strip())
    return (int(m.group(1)), int(m.group(2))) if m else None


def farm_run_id(runs, tag):
    """The farm's own run among the workflow's latest runs (its run name ends with the tag), or None."""
    for r in (runs or {}).get('workflow_runs', []):
        if str(r.get('display_title') or r.get('name') or '').strip().endswith(tag): return r.get('id')
    return None


def detail_line(made, wanted, done_text, minutes, shards, timed_out):
    """One line for the card: how many pictures, how long, how they were made."""
    per = re.findall(r'([\d.]+) min a picture', done_text or '')
    how = sorted(set(re.findall(r'enlarged \(([a-z ]+)\)', done_text or '')))
    pct = re.findall(r'drawn at (\d+) percent size', done_text or '')
    d = '%d of %d pictures' % (made, wanted) if made < wanted else '%d pictures' % made
    if per: d += ', %.1f min a picture' % (sum(float(x) for x in per) / len(per))
    d += ', %d min in all on %d free runners' % (minutes, shards)
    if pct: d += ', drawn at %s percent size and enlarged (%s)' % (pct[0], ' and '.join(how) or 'lanczos')
    if timed_out: d += ', stopped at the time limit'
    return d


# ---------------------------------------------------------------- the farm


def gh(*args, timeout=300):
    """Run the GitHub command line; -> (exit code, output). Never raises."""
    try:
        r = subprocess.run(['gh'] + list(args), capture_output=True, text=True, timeout=timeout)
        return r.returncode, ((r.stdout or '') + (r.stderr or '')).strip()
    except Exception as e:
        return 99, 'gh %s did not answer: %s' % (' '.join(args[:2]), str(e)[:120])


def assets(tag, _gh=gh):
    rc, o = _gh('api', 'repos/%s/releases/tags/%s' % (C.REPO, tag), '--jq', '.assets[].name')
    return o.split() if rc == 0 else []


def cancel(tag, why, _gh=gh):
    """Stop the farm's run so no runner goes on drawing for nobody."""
    rc, o = _gh('api', 'repos/%s/actions/workflows/%s/runs?per_page=30' % (C.REPO, WORKFLOW))
    try: rid = farm_run_id(json.loads(o), tag) if rc == 0 else None
    except ValueError: rid = None
    if rid: rc, o = _gh('api', '-X', 'POST', 'repos/%s/actions/runs/%s/cancel' % (C.REPO, rid))
    print('FARM CANCEL (%s): %s' % (why, ('run %s asked to stop' % rid) if rid and rc == 0 else 'NOT confirmed: ' + str(o)[-160:]), flush=True)
    return bool(rid) and rc == 0


def draw(J, out, role='stills', jobs_path='', _gh=gh, _sleep=time.sleep, _now=time.time, _settings=None):
    """-> (ok, detail). Never raises: a failure is a reason, in words."""
    S = _settings or C.settings()
    shards = int(S.get('stills_cpu_shards', 6))
    budget_s = 60 * float(S['stills_cpu_remake_budget_min' if role == 'remake' else 'stills_cpu_budget_min'])
    want = C.wanted_names(J['jobs'])
    tag = tag_for(jobs_path, role, os.environ.get('GITHUB_RUN_ID') or int(_now()))
    t0 = _now()
    rc, o = _gh('api', '-X', 'POST', 'repos/%s/actions/workflows/%s/dispatches' % (C.REPO, WORKFLOW),
                '-f', 'ref=master', '-f', 'inputs[jobs]=%s' % jobs_path, '-f', 'inputs[tag]=%s' % tag, '-f', 'inputs[role]=%s' % role)
    if rc != 0: return False, 'the farm could not be started: %s' % o[-200:]
    print('FARM STARTED: workflow %s, pictures go on release %s, %d pictures, at most %d min' % (WORKFLOW, tag, len(want), budget_s // 60), flush=True)
    timed_out = False; seen = -1
    while True:
        _sleep(POLL_S)
        names = assets(tag, _gh)
        n = len([x for x in names if x in set(want)])
        if n != seen: print('%s farm: %d of %d pictures' % (time.strftime('%H:%M:%S', time.gmtime(_now())), n, len(want)), flush=True); seen = n
        if 'DONE.txt' in names: break
        if _now() - t0 > budget_s:
            timed_out = True; cancel(tag, 'time limit of %d min' % (budget_s // 60), _gh); break
    tmp = Path(tempfile.mkdtemp())
    rc, o = _gh('release', 'download', tag, '-R', C.REPO, '-p', '*.png', '-p', 'DONE.txt', '-D', str(tmp), '--clobber', timeout=1200)
    done = (tmp / 'DONE.txt').read_text() if (tmp / 'DONE.txt').is_file() else ''
    if done: print(done.strip(), flush=True)
    Path(out).mkdir(parents=True, exist_ok=True); made = 0
    import shutil
    for nme in want:
        if (tmp / nme).is_file() and (tmp / nme).stat().st_size > 0: shutil.copy(tmp / nme, Path(out) / nme); made += 1
    ok, _ = C.verdict(role, len(want), made, (Path(out) / 'master_0.png').is_file() or role == 'remake')
    detail = detail_line(made, len(want), done, (_now() - t0) // 60, shards, timed_out)
    if not ok and role != 'remake' and not (Path(out) / 'master_0.png').is_file(): detail = 'the master picture was not drawn; ' + detail
    print('SECOND MACHINE (farm) %s: %s | pictures kept on release %s' % ('DREW' if ok else 'COULD NOT DRAW', detail, tag), flush=True)
    return ok, detail
