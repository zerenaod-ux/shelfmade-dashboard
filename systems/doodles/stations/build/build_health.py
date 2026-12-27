"""DOODLES BUILD HEALTH (2026-12-26): one line for status.txt when the newest finished build FAILED, so the daily check
sees it without anyone opening a run. studio-private tools/status_now.py turns every status line that holds the word
BROKEN into a flag.

Why: on 2026-12-26 ten builds failed or were cut off in one day and the Doodles status page said "DOODLES OK" all day
(it only counts booked posts). A build that fails on both stills machines must be visible with no person looking.

  python build_health.py last-failed < runs.json           -> the run id of the newest finished build if it failed, else nothing
  python build_health.py line runs.json [jobs.json]        -> the status line, or nothing when the newest finished build passed
runs.json = GitHub's list of doodles-storybook runs; jobs.json = the jobs of that failed run (for the step's name).
Cancelled and skipped runs are passed over (a cancel is a person's or the queue's act, not a failed build)."""
import json, sys

STILLS = 'Stills ('


def finished(runs):
    """Finished builds, newest first, without cancelled or skipped ones."""
    r = [x for x in (runs or {}).get('workflow_runs', []) if x.get('status') == 'completed' and x.get('conclusion') in ('success', 'failure', 'timed_out')]
    return sorted(r, key=lambda x: str(x.get('created_at', '')), reverse=True)


def streak(runs):
    """-> (number of failed builds in a row up to now, the newest of them or None)."""
    f = finished(runs); n = 0
    for x in f:
        if x['conclusion'] == 'success': break
        n += 1
    return n, (f[0] if n else None)


def failed_step(jobs):
    """Name of the first failed step of the failed job, or '' when it cannot be told."""
    for j in (jobs or {}).get('jobs', []):
        if j.get('conclusion') in ('failure', 'timed_out', 'cancelled'):
            for s in j.get('steps') or []:
                if s.get('conclusion') in ('failure', 'timed_out', 'cancelled'): return str(s.get('name', ''))
            return 'job ' + str(j.get('name', ''))
    return ''


def line(runs, jobs=None):
    n, last = streak(runs)
    if not n: return ''
    step = failed_step(jobs)
    what = ''
    if step.startswith(STILLS): what = ' = NO MACHINE COULD DRAW THE PICTURES (Kaggle and the second machine; the step log has one line "DOODLES STILLS FAILED ON ...")'
    elif last.get('conclusion') == 'timed_out': what = ' = the build ran into its time limit'
    return '  BUILD BROKEN: the last %d Doodles build%s failed; newest run %s (%s UTC)%s%s' % (
        n, '' if n == 1 else 's in a row', last.get('id'), str(last.get('created_at', ''))[5:16].replace('T', ' '),
        (' failed at step "%s"' % step) if step else '', what)


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['last-failed']:
        n, last = streak(json.load(sys.stdin))
        if n: print(last.get('id'))
    elif a[:1] == ['line'] and len(a) >= 2:
        jobs = None
        if len(a) > 2:
            try: jobs = json.load(open(a[2]))
            except Exception: jobs = None
        out = line(json.load(open(a[1])), jobs)
        if out: print(out)
    else:
        raise SystemExit(__doc__)
