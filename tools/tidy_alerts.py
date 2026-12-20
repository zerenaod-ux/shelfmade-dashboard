"""TIDY ALERTS (2026-12-20): closes the robot's own alert and report cards once they no longer mean anything, so an open card
always means something is open. On 2026-12-20 there were 50 open cards in this repo and only a handful needed anyone.

Why they piled up: doctor.py closes its card only when the healthy run is among the newest 100 runs of the repo. At about 470
runs a day (measured 2026-12-20) that is roughly 5 hours, so a job that recovered later kept its card for ever. Reports never closed.

Closes only cards written by github-actions[bot], and only these kinds:
  Doctor: <job>            the job's newest finished run passed, and it started after the card's last failure
                           or the job has not run for 14 days (the closing note says so; it does not claim it is healthy)
  Weekly/Monthly report    every one except the newest of its kind
Never touches: review cards, ALERT cards (selfcheck.py closes those), replies, title proposals, or any card a person wrote.
Closing is not deleting: each card stays readable and can be reopened.
  python tools/tidy_alerts.py [--dry]"""
import datetime, json, os, re, subprocess, sys

REPO = os.environ.get('GITHUB_REPOSITORY', 'zerenaod-ux/shelfmade-dashboard')
IDLE_DAYS = 14
BOT = 'github-actions[bot]'


def api(path, *extra):
    r = subprocess.run(['gh', 'api', *extra, 'repos/%s/%s' % (REPO, path)], capture_output=True, text=True, timeout=90)
    if r.returncode: raise RuntimeError('%s: %s' % (path, r.stderr.strip()[:200]))
    return json.loads(r.stdout or '{}')


def when(s): return datetime.datetime.fromisoformat(s.replace('Z', '+00:00'))


def old_reports(cards):
    """All report cards except the newest weekly and the newest monthly. Returns [(card, reason)]."""
    out = []
    for kind in ('Weekly report', 'Monthly report'):
        mine = sorted((c for c in cards if re.match(kind + r' \d{4}-\d{2}', c['title'])), key=lambda c: c['number'], reverse=True)
        out += [(c, 'A newer report is open: #%d.' % mine[0]['number']) for c in mine[1:]]
    return out


def doctor_reason(card, runs, now):
    """Why a Doctor card can close, or None. runs: that job's finished runs, newest first."""
    if runs and runs[0]['conclusion'] == 'success' and when(runs[0]['created_at']) > when(card['created_at']):
        return 'Healthy again: the newest finished run passed (%s UTC).' % runs[0]['created_at'][:16].replace('T', ' ')
    last = max([when(r['created_at']) for r in runs] + [when(card['created_at'])])
    if (now - last).days >= IDLE_DAYS:
        return 'This job has not run for %d days, so there is nothing to fix now. Not a claim that it works.' % (now - last).days
    return None


def is_ours(c): return 'pull_request' not in c and (c.get('user') or {}).get('login') == BOT


def main(dry):
    now = datetime.datetime.now(datetime.timezone.utc); cards = []
    for page in range(1, 6):
        got = api('issues?state=open&per_page=100&page=%d' % page); cards += got
        if len(got) < 100: break
    ours = [c for c in cards if is_ours(c)]
    todo = old_reports(ours)
    jobs = {w[k]: w['id'] for w in api('actions/workflows?per_page=100')['workflows'] + api('actions/workflows?per_page=100&page=2')['workflows'] for k in ('name', 'path')}
    for c in ours:
        if not c['title'].startswith('Doctor: '): continue
        wid = jobs.get(c['title'][8:].strip())
        # an unknown name is a job whose file is gone: it has no runs, so only the idle rule can close it
        runs = api('actions/workflows/%s/runs?status=completed&per_page=20' % wid)['workflow_runs'] if wid else []
        runs = [r for r in runs if r['conclusion'] not in ('skipped', 'cancelled')]
        why = doctor_reason(c, runs, now)
        if why: todo.append((c, why))
    for c, why in todo:
        print('%s #%d %s | %s' % ('WOULD CLOSE' if dry else 'CLOSE', c['number'], c['title'], why))
        if dry: continue
        api('issues/%d/comments' % c['number'], '-f', 'body=' + why + ' Closed by tidy_alerts.')
        api('issues/%d' % c['number'], '-X', 'PATCH', '-f', 'state=closed')
    print('%d open cards, %d closed' % (len(cards), 0 if dry else len(todo)))


if __name__ == '__main__': main('--dry' in sys.argv)
