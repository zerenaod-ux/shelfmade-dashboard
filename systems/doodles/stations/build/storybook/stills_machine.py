"""WHICH MACHINE DRAWS THE STILLS (2026-12-26; studio plan Phase 1, "a second free machine for Doodles").

Kaggle's free graphics card first. When it cannot draw within the time limit, the SAME run has the same jobs drawn on
the second machine: free GitHub runners' own processors, side by side (cpu_farm.py starts the workflow
doodles-cpu-stills and waits for it), with the SAME picture model (FLUX.2 klein 4B, 4 steps, the same prompts, seeds
and reference pictures), run by stable-diffusion.cpp from quantized files (cpu_stills.py).

Why (measured 2026-12-26, all times UTC; evidence in the private notes): six builds waited 90 minutes in Kaggle's queue
and gave up, one waited 72 minutes and then drew everything in 25. The weekly allowance was NOT the cause (5.5 of 30
hours used). Three things were ours and are fixed here:
  1. giving up left the queued session alive on Kaggle. It drew the pictures later for nobody, used the weekly
     allowance, and held one of the account's two session places: three later builds were refused at once with
     "Maximum batch GPU session count of 2 reached". Now a wait that ends is CANCELLED on Kaggle before anything else.
  2. the wait limit was 90 minutes for a step that takes about 28 when Kaggle is free. Now 30 (rules.yml), then the
     second machine, in the same run.
  3. a session that started but hung had no limit at all. Now: 15 minutes plus 2 per picture.

  python stills_machine.py <jobs path under doodles_engine/cutout/> <out dir> <kernel slug> <legacy queue minutes>
  python stills_machine.py quota          print the Kaggle weekly GPU hours used (one number), or nothing if unknown
  python stills_machine.py summary <file> print the machine record as one line (for the card and the log)

Environment:
  DOODLES_STILLS_MACHINE  '' or 'auto' = Kaggle first, then the second machine (the live default)
                          'cpu'   = second machine only (the forced test)
                          'kaggle' = Kaggle only, with the new limits and the cancel
                          'old'   = the parked behaviour before 2026-12-26: kaggle_stills.sh, 90 minute wait, no cancel
  DOODLES_STILLS_ROLE     'stills' (default) or 'remake': a remake run may come back with only some pictures
  DOODLES_MACHINE_FILE    where the machine that drew is recorded (default work/STILLS_MACHINE.txt)
Exit code 0 = pictures are in <out dir>. Anything else = no machine could draw them (the log says BOTH MACHINES)."""
import json, os, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
CUTOUT = ROOT / 'doodles_engine' / 'cutout'
POLL_S = 45

# ---------------------------------------------------------------- pure parts (tested offline)


def rules():
    """The numbers live in systems/doodles/rules.yml; these defaults are the same numbers, used when a key is missing."""
    d = {'stills_kaggle_wait_min': 30, 'stills_second_machine': 'farm', 'stills_kaggle_reserve_hours': 1.0, 'stills_second_machine_review': 'owner',
         'stills_kaggle_remake_budget_min': 30}
    try:
        sys.path.insert(0, str(HERE.parents[2]))
        import rules as R
        d.update({k: v for k, v in R.load().items() if k in d})
    except Exception as e:
        print('rules.yml not read (%s); defaults used' % str(e)[:60])
    return d


def pictures(jobs):
    """How many pictures a jobs file asks for (each job times its seeds)."""
    return sum(max(1, int(j.get('seeds', 1))) for j in jobs)


def run_limit_min(n_pictures):
    """How long a Kaggle session may RUN before it counts as hung. Measured: 22 pictures in 25 to 28 minutes
    (2026-12-25, runs 51768242327 and 51809159069), about 5 minutes of loading and 1 minute a picture. Twice that."""
    return 15 + 2 * int(n_pictures)


def state(status_text):
    """The Kaggle status line as one word: queued, running, complete, failed or unknown.
    Only a real status line (... has status "KernelWorkerStatus.X") counts. An answer that is not one, for example
    "500 Server Error" when Kaggle's site hiccups, is 'unknown' and is waited on: read as 'failed' it would end the
    build while the session lives on (found in review, 2026-12-26 11:20 PM CT; the old script had the same fault)."""
    s = (status_text or '').lower()
    if 'status' not in s: return 'unknown'
    s = s.split('status', 1)[1]
    if 'complete' in s: return 'complete'
    if 'queued' in s: return 'queued'
    if 'running' in s: return 'running'
    if 'error' in s or 'cancel' in s or 'fail' in s: return 'failed'
    return 'unknown'


def verdict(st, waited_s, running_s, wait_limit_s, run_limit_s):
    """What to do after one status reading. waited_s = seconds since the push without the session having STARTED
    (queued or unknown); running_s = seconds since it was first seen running.
    -> 'wait', 'done', 'failed', 'queue-timeout' or 'run-timeout'."""
    if st == 'complete': return 'done'
    if st == 'failed': return 'failed'
    if st == 'running':
        return 'run-timeout' if running_s > run_limit_s else 'wait'
    # queued, or a status that could not be read. Once the session HAS started, an unreadable status counts against the
    # run limit (found in review 2026-12-26: it counted against nothing, so a session whose status stopped answering
    # after it started would have been waited on until the job's own time limit).
    if running_s > run_limit_s: return 'run-timeout'
    return 'queue-timeout' if waited_s > wait_limit_s else 'wait'


def parse_quota(text):
    """`kaggle quota` table -> {'used': h, 'remaining': h, 'total': h} for the GPU row, or None when it is not there."""
    for line in (text or '').splitlines():
        m = re.match(r'\s*GPU[\s,]+([\d.]+)h[\s,]+([\d.]+)h[\s,]+([\d.]+)h', line)
        if m: return {'used': float(m.group(1)), 'remaining': float(m.group(2)), 'total': float(m.group(3))}
    return None


def allowance_ok(quota, n_pictures, reserve_h):
    """Is there enough weekly allowance left to draw n pictures and still keep the reserve? Unknown quota = yes (Kaggle
    itself refuses when there is none, and that refusal goes to the second machine too)."""
    if not quota: return True
    need_h = run_limit_min(n_pictures) / 2 / 60.0          # the measured normal time
    return quota['remaining'] - need_h >= float(reserve_h)


def push_refused(rc, text):
    """Did Kaggle refuse the push? (It prints 'Kernel push error: Maximum batch GPU session count of 2 reached.')"""
    return rc != 0 or 'push error' in (text or '').lower() or 'successfully pushed' not in (text or '').lower()


def slots_full(text):
    return 'session count' in (text or '').lower()


def metadata(slug):
    return {'id': slug, 'title': slug.split('/', 1)[-1], 'code_file': 'stills_kernel.py', 'language': 'python', 'kernel_type': 'script',
            'is_private': True, 'enable_gpu': True, 'enable_internet': True, 'dataset_sources': [], 'competition_sources': [],
            'kernel_sources': [], 'model_sources': []}


def kernel_source(text, jobs_path, budget_min=0):
    """The kernel file with its JOBS line pointed at this run's jobs file (what the sed in kaggle_stills.sh did).
    budget_min > 0 (remake runs) also sets the kernel's BUDGET_MIN: it then draws in rounds (one try for every failed
    line first) and stops drawing when the minutes are used, ending cleanly with the pictures it has."""
    new, n = re.subn(r"(?m)^JOBS = 'stills_jobs\.json'", "JOBS = '%s'" % jobs_path, text)
    if n != 1: raise SystemExit('stills_kernel.py has no JOBS line to point at %s' % jobs_path)
    if int(budget_min) > 0:
        new, n = re.subn(r"(?m)^BUDGET_MIN = 0\b", "BUDGET_MIN = %d" % int(budget_min), new)
        if n != 1: raise SystemExit('stills_kernel.py has no BUDGET_MIN line')
    return new


def limits(role, n_pictures, remake_budget_min):
    """-> (kernel time budget in minutes, minutes a session may run before it counts as hung).
    stills: no budget (every picture is needed); 15 + 2 a picture.
    remake: the budget from rules.yml (30: about 5 minutes of loading and 1 a picture, measured 2026-12-25, so 25
            pictures: one try for every line of a story even when all 20 fail), and 15 minutes more before it counts
            as hung. Run 52019587735's remake had about 100 pictures, drew for 72 minutes and never ended."""
    if role == 'remake' and int(remake_budget_min) > 0:
        return int(remake_budget_min), min(run_limit_min(n_pictures), int(remake_budget_min) + 15)
    return 0, run_limit_min(n_pictures)


def choose(machine, second):
    """The machines to try, in order. machine = DOODLES_STILLS_MACHINE; second = rules.yml stills_second_machine."""
    m = (machine or 'auto').strip().lower()
    if m == 'old': return ['old']
    if m == 'cpu': return ['cpu']
    if m == 'kaggle': return ['kaggle']
    if m != 'auto': raise SystemExit('DOODLES_STILLS_MACHINE must be auto, cpu, kaggle or old, not %r' % machine)
    return ['kaggle'] + (['cpu'] if str(second).strip().lower() in ('farm', 'cpu') else [])


def safe(jobs_path, slug):
    return not re.search(r'[^A-Za-z0-9_./-]', jobs_path + slug) and '..' not in jobs_path


def summary(record_text):
    """The machine record (one line per drawing step) as one line for the card and the log."""
    lines = [l.strip() for l in (record_text or '').splitlines() if l.strip()]
    return '; '.join(lines) if lines else 'not recorded'


def used_second(record_text):
    return 'second machine' in (record_text or '')


def owner_must_look(record_text, review_rule):
    """A video with pictures from the second machine is not auto-approved while rules.yml says
    stills_second_machine_review: owner (the machine is new; its pictures are looked at before it is trusted)."""
    return used_second(record_text) and str(review_rule or 'owner').strip().lower() != 'auto'


# ---------------------------------------------------------------- Kaggle (first machine)


def kaggle(*args, timeout=180, _run=subprocess.run):
    """Run the Kaggle command line; -> (exit code, last non-empty lines joined). Never raises."""
    try:
        r = _run([os.environ.get('KAGGLE_BIN', 'kaggle')] + list(args), capture_output=True, text=True, timeout=timeout, input='yes\n' * 5)
        return r.returncode, ((r.stdout or '') + (r.stderr or '')).strip()
    except Exception as e:
        return 99, 'kaggle %s did not answer: %s' % (' '.join(args[:2]), str(e)[:120])


def cancel(slug, why, _kaggle=kaggle):
    """End the session on Kaggle so it stops waiting, stops using the allowance and frees its place. The command line has
    no 'cancel'; deleting the notebook ends all its sessions and the next push creates it again (how kaggle-free-slots has
    done it since 2026-12-12)."""
    rc, out = _kaggle('kernels', 'delete', slug, '-y')
    if rc != 0: rc, out = _kaggle('kernels', 'delete', slug)
    print('KAGGLE CANCEL (%s): %s' % (why, 'session ended' if rc == 0 else 'NOT confirmed: ' + out[-160:]), flush=True)
    return rc == 0


def kaggle_draw(jobs_path, out, slug, n, wait_min, reserve_h, _kaggle=kaggle, _sleep=time.sleep, _now=time.time, role='stills', remake_budget_min=0):
    """-> (True, '') when the pictures are in out, else (False, reason). Always leaves no session behind on Kaggle."""
    rc, q = _kaggle('quota')
    quota = parse_quota(q) if rc == 0 else None
    print('KAGGLE ALLOWANCE: %s' % ('%.1f h used, %.1f h left of %.0f this week' % (quota['used'], quota['remaining'], quota['total']) if quota else 'could not be read'), flush=True)
    if not allowance_ok(quota, n, reserve_h):
        return False, 'weekly GPU allowance too low (%.1f h left, %.1f h kept in reserve)' % (quota['remaining'], reserve_h)
    k = Path(tempfile.mkdtemp())
    budget_min, run_min = limits(role, n, remake_budget_min)
    (k / 'stills_kernel.py').write_text(kernel_source((CUTOUT / 'stills_kernel.py').read_text(), jobs_path, budget_min))
    (k / 'kernel-metadata.json').write_text(json.dumps(metadata(slug)))
    rc, out_text = _kaggle('kernels', 'push', '-p', str(k))
    if push_refused(rc, out_text) and slots_full(out_text):
        # both session places are held (by sessions an earlier run left behind): free ours and try ONCE more
        print('KAGGLE PUSH refused: %s' % out_text[-160:], flush=True)
        cancel(slug, 'freeing a held place', _kaggle); _sleep(20)
        rc, out_text = _kaggle('kernels', 'push', '-p', str(k))
    if push_refused(rc, out_text):
        return False, 'Kaggle refused the push: %s' % out_text[-200:]
    print(out_text.splitlines()[-1] if out_text else 'pushed', flush=True)
    wait_limit_s, run_limit_s = wait_min * 60, run_min * 60
    print('KAGGLE LIMITS: %d min to get a graphics card, then %d min to draw %d pictures%s' % (wait_min, run_limit_s // 60, n, (' (the remake stops drawing after %d min and keeps what it has)' % budget_min) if budget_min else ''), flush=True)
    t0 = _now(); started = None; last = ''
    while True:
        _sleep(POLL_S)
        rc, s = _kaggle('kernels', 'status', slug)
        st = state(s.splitlines()[-1] if s else '')
        now = _now()
        if st == 'running' and started is None:
            started = now; print('KAGGLE STARTED after %d min in the queue' % ((now - t0) // 60), flush=True)
        if st != last: print('%s kaggle: %s' % (time.strftime('%H:%M:%S', time.gmtime(now)), st), flush=True); last = st
        v = verdict(st, now - t0 if started is None else 0, now - started if started is not None else 0, wait_limit_s, run_limit_s)
        if v == 'wait': continue
        if v == 'done': break
        if v == 'failed':
            tmp = Path(tempfile.mkdtemp()); _kaggle('kernels', 'output', slug, '-p', str(tmp), timeout=600)
            for lg in tmp.glob('*.log'): print(lg.read_text(errors='ignore')[-2500:])
            return False, 'the Kaggle session ended in an error'
        cancel(slug, v, _kaggle)
        return False, ('no graphics card after %d minutes in the queue' % wait_min) if v == 'queue-timeout' else ('the session ran over %d minutes' % (run_limit_s // 60))
    tmp = Path(tempfile.mkdtemp())
    rc, o = _kaggle('kernels', 'output', slug, '-p', str(tmp), timeout=1200)
    src = tmp / 'out' if (tmp / 'out').is_dir() else tmp
    pngs = sorted(src.glob('*.png'))
    if not pngs:
        for lg in src.glob('*.log'): print(lg.read_text(errors='ignore')[-1500:])
        return False, 'Kaggle finished but gave no pictures: %s' % o[-160:]
    Path(out).mkdir(parents=True, exist_ok=True)
    for p in pngs: shutil.copy(p, Path(out) / p.name)
    print('KAGGLE DREW %d pictures in %d min (queue %d min)' % (len(pngs), (_now() - t0) // 60, ((started or t0) - t0) // 60), flush=True)
    return True, ''


# ---------------------------------------------------------------- the chooser


def record(machine, role, detail=''):
    """One line per drawing step, so the card and the log say which machine drew (compare results later)."""
    f = Path(os.environ.get('DOODLES_MACHINE_FILE') or 'work/STILLS_MACHINE.txt')
    try:
        f.parent.mkdir(parents=True, exist_ok=True)
        with f.open('a') as h: h.write('%s: %s%s\n' % (role, machine, (' (' + detail + ')') if detail else ''))
    except OSError as e:
        print('machine record not written:', e)
    print('STILLS MACHINE: %s drew the %s%s' % (machine, role, (' | ' + detail) if detail else ''), flush=True)


def main(argv, _kaggle_draw=kaggle_draw, _cpu_draw=None, _old=None):
    if argv[:1] == ['quota']:
        rc, q = kaggle('quota'); quota = parse_quota(q) if rc == 0 else None
        if quota: print('%.2f' % quota['used'])
        return 0
    if argv[:1] == ['summary']:
        f = Path(argv[1]) if len(argv) > 1 else Path('work/STILLS_MACHINE.txt')
        print(summary(f.read_text() if f.is_file() else '')); return 0
    if len(argv) != 4: raise SystemExit(__doc__)
    jobs_path, out, slug, legacy_qmin = argv
    if not safe(jobs_path, slug): raise SystemExit('bad jobs path or slug')
    r = rules(); role = os.environ.get('DOODLES_STILLS_ROLE') or 'stills'
    order = choose(os.environ.get('DOODLES_STILLS_MACHINE'), r['stills_second_machine'])
    if order == ['old']:                                   # parked, not deleted: exactly what ran before 2026-12-26
        run = _old or (lambda: subprocess.run(['bash', str(HERE / 'kaggle_stills.sh'), jobs_path, out, slug, legacy_qmin], cwd=ROOT).returncode)
        rc = run()
        if rc == 0: record('kaggle', role, 'old path')
        return rc
    J = json.loads((CUTOUT / jobs_path).read_text()); n = pictures(J['jobs'])
    why = []
    for m in order:
        if m == 'kaggle':
            ok, reason = _kaggle_draw(jobs_path, out, slug, n, int(r['stills_kaggle_wait_min']), float(r['stills_kaggle_reserve_hours']),
                                      role=role, remake_budget_min=int(r['stills_kaggle_remake_budget_min']))
            if ok: record('kaggle', role); return 0
            why.append('Kaggle: ' + reason)
            print('KAGGLE COULD NOT DRAW: %s%s' % (reason, ' -> the second machine draws them in this run' if 'cpu' in order else ''), flush=True)
        else:
            if _cpu_draw is None:
                # rules.yml stills_second_machine: farm = free runners side by side (cpu_farm.py, the live way);
                # cpu = this one runner alone (cpu_stills.py; parked: 21 pictures at 26.8 minutes each do not fit a job)
                sys.path.insert(0, str(HERE))
                if str(r['stills_second_machine']).strip().lower() == 'cpu':
                    import cpu_stills; _cpu_draw = cpu_stills.draw
                else:
                    import cpu_farm; _cpu_draw = lambda J, out, role: cpu_farm.draw(J, out, role, jobs_path)
            ok, reason = _cpu_draw(J, out, role)
            if ok: record('second machine (runner CPU)', role, reason); return 0
            why.append('second machine: ' + reason)
    both = len(order) > 1
    print('::error::DOODLES STILLS FAILED ON %s: %s' % ('BOTH MACHINES' if both else order[0].upper(), ' | '.join(why)), flush=True)
    return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
