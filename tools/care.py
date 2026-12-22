"""CARE: the check-in that runs WITHOUT Claude (owner, 2026-12-21 12:28 PM CT: "even if something failed, the system can
handle it better ... manage problems by itself, without waiting"). It runs inside kick-clock.yml (every 20 minutes, a chain
that restarts itself), after kick.py. One pass:

  1. STUCK RUN    a run in progress far past its own normal length (the longest of its last 10 good runs x 1.5, at least
                  45 min) is cancelled; on a later pass its unfinished jobs are re-run once (same inputs). Seen 2026-12-21:
                  Doodles test run 50824083563 sat in its Picture check step for 2 hours.
                  SPLIT JOBS (2026-12-22 4:25 AM CT): a run whose work is split into parts ("render (9)") is cancelled
                  only when it is past that limit AND one job still running is itself past twice the longest such job
                  of the last 5 good runs. See slow_job() for the numbers.
  2. RERUN ONCE   the newest run of a workflow failed (started by a timer, a push or a bot, not by a person) and it is its
                  first attempt: re-run its failed jobs once.
  3. DOCTOR       the newest run failed again after that re-run: start doctor.yml at once (it no longer waits for its
                  3-hour timer). The doctor does the rest of the ladder (playbook, roll back, free-AI patch with tests,
                  verify, undo, card for the owner).
  2b. QUOTA WAIT  the failed log shows a used-up daily quota (quotaExceeded): no re-run, no doctor. It waits for the reset.
  2c. INSTALL     the failed log ends on a runner package install that failed or stalled (APT INSTALL FAILED, or the failed
                  step is the apt step itself): re-run once like any failure; if it fails the same way again, no doctor
                  and no card. It is the runner's network, not our code; the next timed run tries again.
  4. EMPTY SLOT   a lane's status shows fewer than 2 YouTube posts today or tomorrow: start that lane's booking job
                  (it refills gaps from approved stock), at most once every 3 hours per lane.
  5. LOG          one line per action in data/autopilot/care-log.jsonl (workflow names, run ids, what was done; nothing
                  private), and the pass summary in docs/app/status/care.json for the app.

Never touches the scanners (they are not in this repo). Kill switch: publish/care.json {"on": false}.
Needs GH_TOKEN with actions: write. Fails soft: one broken step never stops the others."""
import datetime, json, os, re, subprocess, sys
from pathlib import Path

REPO = os.environ.get('GH_REPO') or os.environ.get('GITHUB_REPOSITORY') or 'zerenaod-ux/shelfmade-dashboard'
ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / 'data/autopilot/care-state.json'
LOG = ROOT / 'data/autopilot/care-log.jsonl'
SUMMARY = ROOT / 'docs/app/status/care.json'
SWITCH = ROOT / 'publish/care.json'
# Workflows care leaves alone: itself, the clock, the doctor, one-off tests. The doctor's own SKIP list is added at run time.
SKIP = {'kick-clock', 'doctor', 'pages build and deployment', 'care', 'fire-drill'}
BOOKERS = {'doodles': 'yt-doodles-shorts.yml', 'shelfmade': 'yt-shelfmade-shorts.yml',
           'mindlore': 'yt-mindlore-shorts.yml', 'howitticks': 'ht-yt.yml'}
UTC = datetime.timezone.utc


DRY = os.environ.get('CARE_DRY') == '1'   # 1 = say what would be done, change nothing


def sh(*a, timeout=90):
    if DRY and a[:2] != ('gh', 'api'):
        return 0, 'dry run'
    try:
        r = subprocess.run(a, capture_output=True, text=True, timeout=timeout)
        return r.returncode, (r.stdout or '') + (r.stderr or '')
    except Exception as e:
        return 1, str(e)


def api(path):
    code, out = sh('gh', 'api', '-H', 'Accept: application/vnd.github+json', 'repos/%s/%s' % (REPO, path))
    try:
        return json.loads(out) if code == 0 and out.strip() else {}
    except ValueError:
        return {}


def t(s):
    return datetime.datetime.fromisoformat(str(s).replace('Z', '+00:00'))


def load_state():
    try:
        s = json.loads(STATE.read_text())
    except (OSError, ValueError):
        s = {}
    for k in ('cancelled', 'reran', 'doctored', 'booked', 'slow'):
        s.setdefault(k, {})
    return s


def log(acts, kind, wf, run_id, what):
    rec = {'at': datetime.datetime.now(UTC).strftime('%Y-%m-%dT%H:%MZ'), 'kind': kind, 'workflow': wf, 'run': run_id, 'what': what}
    acts.append(rec)
    print('CARE', kind.upper(), wf, run_id or '', '-', what, flush=True)


def by_human(r):
    """A run a PERSON started by hand is usually a test with its own inputs: care leaves it alone (the doctor does the same)."""
    if r.get('event') != 'workflow_dispatch':
        return False
    actor = ((r.get('triggering_actor') or {}).get('login') or '')
    return not actor.endswith('[bot]')


# 2026-12-21 8:53 PM CT: a run that failed because a DAILY QUOTA is used up cannot be fixed by a re-run or by the doctor: the
# quota comes back by itself (YouTube: midnight Pacific). Seen on playlists run 50915721310: care re-ran it, it failed again,
# the doctor found no fix and opened card 744 for the owner, who could do nothing either. Now care reads the failed log first
# and, for a quota failure, logs "waits for the reset" and starts neither.
QUOTA_MARKS = ('quotaExceeded', 'dailyLimitExceeded', 'exceeded your quota', 'QUOTA WAIT')


def quota_failure(text):
    return any(m in (text or '') for m in QUOTA_MARKS)


# 2026-12-22 3:16 AM CT: a runner's apt install stalled twice that night (HT render part 7, run 50961154453; ht-yt run
# 51013192036). Nothing in our code can fix a runner that cannot reach its package mirror, so the doctor must not patch
# code or open a card for it. Every install step now prints APT INSTALL FAILED when all its tries fail
# (tests/test_workflow_installs.py keeps the pattern). An install failure is recognised two ways:
#   - the log's last APT INSTALL FAILED is directly followed by the step's exit error, or
#   - every failed step of the run is the apt step itself (its name holds "apt-get": the older render steps print no words).
# "apt try 1 failed or stalled" alone is NOT enough: a job can pass its install on try 2 and fail later for a real reason.
INSTALL_MARK = 'APT INSTALL FAILED'


def install_failure(text, step_names=()):
    names = [n for n in (step_names or ()) if n]
    if names and all('apt-get' in n for n in names):
        return True
    text = text or ''
    i = text.rfind(INSTALL_MARK)
    return i >= 0 and '##[error]Process completed with exit code' in text[i:i + 600]


def failed_steps(rid):
    """Names of the failed steps of one run's failed jobs ([] when it cannot be read)."""
    out = []
    for j in api('actions/runs/%s/jobs' % rid).get('jobs', []):
        if j.get('conclusion') in ('failure', 'timed_out'):
            out += [st.get('name', '') for st in j.get('steps', []) if st.get('conclusion') in ('failure', 'timed_out')]
    return out


def failed_log(rid):
    """Log text of the failed jobs of one run ('' when it cannot be read)."""
    out = []
    for j in api('actions/runs/%s/jobs' % rid).get('jobs', []):
        if j.get('conclusion') in ('failure', 'timed_out'):
            code, txt = sh('gh', 'api', 'repos/%s/actions/jobs/%s/logs' % (REPO, j['id']), timeout=60)
            if code == 0:
                out.append(txt[-200000:])
    return '\n'.join(out)


def doctor_skip():
    try:
        src = (ROOT / 'doctor.py').read_text()
        m = re.search(r"SKIP = \{(.*?)\}", src, re.S)
        return set(re.findall(r"'([^']+)'", m.group(1))) if m else set()
    except OSError:
        return set()


def normal_minutes(wf_id):
    """Longest of the last 10 successful runs, in minutes (None when there is no history)."""
    runs = api('actions/workflows/%s/runs?status=success&per_page=10' % wf_id).get('workflow_runs', [])
    d = [(t(r['updated_at']) - t(r['run_started_at'] or r['created_at'])).total_seconds() / 60 for r in runs if r.get('updated_at')]
    return max(d) if d else None


# 2026-12-22 4:25 AM CT: SPLIT JOBS. The whole-run rule alone could cancel a slow but healthy HT 3D render, and the re-run
# then repeated every part. Measured on ht3d-film-cpu: the last 10 good runs took 34 to 210 min, so the whole-run limit is
# 316 min. Run 50961154453 (Dec 22) was healthy and reached 282 min: its 11 good parts took 83 to 267 min (part 9: 267).
# A film whose slowest part needs 35 min more would have been cancelled at 316 min and all 12 parts rendered again (about
# 30 machine hours). Parts of the last 5 good runs took 51 to 169 min (60 parts), so one part is stuck past 338 min.
# The extra check only ever SAVES a run from the cancel; it never cancels a run the whole-run rule would have kept.
SPLIT_FACTOR, MIN_JOB_STUCK, NO_JOB_HISTORY = 2.0, 45, 360


def base_name(job_name):
    """'render (9)' -> ('render', True); 'upload' -> ('upload', False)."""
    m = re.match(r'^(.*\S)\s*\([^()]*\)$', job_name or '')
    return (m.group(1), True) if m else (job_name or '', False)


def job_minutes(j, now=None):
    if not j.get('started_at'): return None
    end = j.get('completed_at') if j.get('status') == 'completed' else None
    if j.get('status') == 'completed' and not end: return None
    return ((t(end) if end else now) - t(j['started_at'])).total_seconds() / 60


def slow_job(jobs, history, now):
    """Pure, tested. jobs: the run's jobs now. history: {base job name: [minutes of that job, every part, last 5 good runs]}.
    Returns (is_split_run, why). why is None while no running job is past its own limit: the run is slow, not stuck."""
    split = any(base_name(j.get('name'))[1] for j in jobs)
    if not split: return False, None
    for j in jobs:
        if j.get('status') != 'in_progress': continue
        m = job_minutes(j, now)
        if m is None or m <= MIN_JOB_STUCK: continue
        past = history.get(base_name(j.get('name'))[0]) or []
        limit = max(MIN_JOB_STUCK, SPLIT_FACTOR * max(past)) if past else NO_JOB_HISTORY
        if m > limit:
            return True, 'job "%s" running %d min, its limit is %d' % (j.get('name'), m, limit)
    return True, None


def job_history(wf_id):
    out = {}
    for r in api('actions/workflows/%s/runs?status=success&per_page=5' % wf_id).get('workflow_runs', []):
        for j in api('actions/runs/%s/jobs?per_page=100' % r['id']).get('jobs', []):
            m = job_minutes(j)
            if m is not None and j.get('conclusion') == 'success': out.setdefault(base_name(j.get('name'))[0], []).append(m)
    return out


def stuck_and_failed(s, acts, now, skip):
    runs = api('actions/runs?per_page=100').get('workflow_runs', [])
    newest = {}
    for r in runs:
        if r['name'] in skip:
            continue
        newest.setdefault(r['name'], r)
        # 1) STUCK: in progress far past its normal length
        if r['status'] == 'in_progress':
            age = (now - t(r.get('run_started_at') or r['created_at'])).total_seconds() / 60
            if age < 45 or str(r['id']) in s['cancelled']:
                continue
            norm = normal_minutes(r['workflow_id'])
            limit = max(45, (norm or 0) * 1.5) if norm else 360
            if by_human(r): limit = max(limit * 2, 180)   # a hand-started test gets twice the room (it may be a long proof run)
            if age > limit:
                jobs = api('actions/runs/%s/jobs?per_page=100' % r['id']).get('jobs', [])
                split, why = slow_job(jobs, job_history(r['workflow_id']) if any(base_name(j.get('name'))[1] for j in jobs) else {}, now)
                if split and not why:
                    if str(r['id']) not in s.setdefault('slow', {}):
                        s['slow'][str(r['id'])] = {'wf': r['name'], 'at': now.isoformat()}
                        log(acts, 'slow-not-stuck', r['name'], r['id'], 'running %d min, past the whole-run limit of %d, but no part is past its own limit: left alone' % (age, limit))
                    continue
                code, out = sh('gh', 'run', 'cancel', str(r['id']), '-R', REPO)
                s['cancelled'][str(r['id'])] = {'wf': r['name'], 'at': now.isoformat(), 'age': round(age), 'limit': round(limit), 'rerun': False}
                log(acts, 'stuck', r['name'], r['id'], 'running %d min, normal is at most %d: cancelled, re-run next pass (%s)' % (age, limit, 'ok' if code == 0 else out.strip()[:80]))
    # 1b) re-run the runs cancelled for being stuck, once they show as cancelled
    for rid, c in s['cancelled'].items():
        if c.get('rerun'):
            continue
        r = api('actions/runs/%s' % rid)
        if r.get('status') == 'completed':
            # 2026-12-22: only the jobs that did not finish (--failed re-runs failed and cancelled jobs and what waits on
            # them); a plain re-run repeated every finished part of a split job.
            code, out = sh('gh', 'run', 'rerun', rid, '--failed', '-R', REPO)
            c['rerun'] = True
            log(acts, 'rerun-stuck', c['wf'], rid, 're-run after the stuck cancel (%s)' % ('ok' if code == 0 else out.strip()[:80]))
    # 2) and 3) failed newest runs
    for name, r in newest.items():
        if r['status'] != 'completed' or r.get('conclusion') not in ('failure', 'timed_out') or by_human(r):
            continue
        if (now - t(r['updated_at'])).total_seconds() > 6 * 3600:
            continue
        rid = str(r['id'])
        if rid not in s['reran'] and rid not in s['doctored'] and quota_failure(failed_log(rid)):
            s['reran'][rid] = now.isoformat(); s['doctored'][rid] = now.isoformat()
            log(acts, 'quota-wait', name, r['id'], 'failed on a used-up daily quota: no re-run and no doctor, it waits for the reset')
            continue
        if r.get('run_attempt', 1) == 1 and rid not in s['reran']:
            code, out = sh('gh', 'run', 'rerun', rid, '--failed', '-R', REPO)
            s['reran'][rid] = now.isoformat()
            log(acts, 'rerun', name, r['id'], 'failed: re-ran its failed jobs once (%s)' % ('ok' if code == 0 else out.strip()[:80]))
        elif rid not in s['doctored'] and install_failure(failed_log(rid), failed_steps(rid)):
            s['doctored'][rid] = now.isoformat()
            log(acts, 'install-wait', name, r['id'], 'failed again on a runner package install (not our code): no doctor and no card, the next timed run tries again')
        elif rid not in s['doctored']:
            code, out = sh('gh', 'workflow', 'run', 'doctor.yml', '-R', REPO)
            s['doctored'][rid] = now.isoformat()
            log(acts, 'doctor', name, r['id'], 'failed again after the re-run: doctor started (%s)' % ('ok' if code == 0 else out.strip()[:80]))


def empty_slots(s, acts, now):
    today = now.astimezone(datetime.timezone(datetime.timedelta(hours=-6))).date()
    days = {today.isoformat(), (today + datetime.timedelta(days=1)).isoformat()}
    for lane, wf in BOOKERS.items():
        code, out = sh('gh', 'api', '-H', 'Accept: application/vnd.github.raw', 'repos/%s/contents/status.txt?ref=sys-%s' % (REPO, lane))
        if code != 0:
            continue
        short = [(d, int(n)) for d, n in re.findall(r'(\d{4}-\d{2}-\d{2}): (\d+) of 2 YouTube', out) if d in days and int(n) < 2]
        if not short:
            continue
        last = s['booked'].get(lane)
        if last and (now - t(last)).total_seconds() < 3 * 3600:
            continue
        code, o2 = sh('gh', 'workflow', 'run', wf, '-R', REPO)
        s['booked'][lane] = now.isoformat()
        log(acts, 'refill', wf, None, '%s: %s; booking job started (%s)' % (lane, ', '.join('%s has %d of 2' % x for x in short), 'ok' if code == 0 else o2.strip()[:80]))


def trim(s, now):
    for k in ('cancelled', 'reran', 'doctored', 'slow'):
        s[k] = {a: b for a, b in s[k].items() if (now - t(b['at'] if isinstance(b, dict) else b)).total_seconds() < 3 * 86400}


def main():
    now = datetime.datetime.now(UTC)
    try:
        if json.loads(SWITCH.read_text()).get('on') is False:
            print('care is switched off (publish/care.json)'); return
    except (OSError, ValueError):
        pass
    s = load_state(); acts = []
    skip = SKIP | doctor_skip()
    for step in (lambda: stuck_and_failed(s, acts, now, skip), lambda: empty_slots(s, acts, now)):
        try:
            step()
        except Exception as e:
            print('care step skipped:', str(e)[:200], flush=True)
    trim(s, now)
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(s, indent=1) + '\n')
    old = LOG.read_text().splitlines() if LOG.exists() else []
    LOG.write_text('\n'.join((old + [json.dumps(a, ensure_ascii=False) for a in acts])[-500:]) + '\n')
    SUMMARY.parent.mkdir(parents=True, exist_ok=True)
    SUMMARY.write_text(json.dumps({'at': now.strftime('%Y-%m-%dT%H:%MZ'), 'actions': acts,
                                   'plain': ('%d things handled' % len(acts)) if acts else 'all quiet'}, indent=1, ensure_ascii=False) + '\n')
    print('CARE PASS', now.strftime('%H:%MZ'), len(acts), 'actions', flush=True)


if __name__ == '__main__':
    main()
