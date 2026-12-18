"""Morning check (owner 2026-12-16): every day about 6 AM CT, each repo checks its own last 24 h of workflow runs,
re-runs failed production runs ONCE, counts the posts scheduled for today, and writes a small status file.
shelfmade-dashboard then joins all of them into docs/app/status/morning.json for the Studio app's "Morning check" card.

Same file in shelfmade-dashboard, content-engine, geary-town and Eri-Doodles (tools/morning_check.py).
  python tools/morning_check.py own <out.json> [state globs...]   check this repo (GITHUB_REPOSITORY), write its status
  python tools/morning_check.py push <status.json>               private repos: put the status into content-engine
                                                                  data/status/ with CE_DELIVERY_TOKEN (contents only)
  python tools/morning_check.py join <out.json>                  shelfmade-dashboard: join all repo statuses
Never re-runs: anything that posts or publishes (a re-run could post twice), style tests, paid GPU renders (Modal),
tests and probes, manual runs (those were started on purpose), or a run that was already re-run.
Public-safe (PRIVACY-RULES.md): only workflow names, counts and times. No emails, names, keys or scanner codes."""
import base64, datetime, glob, json, os, re, subprocess, sys, urllib.request
from zoneinfo import ZoneInfo

CT = ZoneInfo('America/Chicago')
REPOS = {'shelfmade-dashboard': 'ShelfMade, MindLore, Doodles', 'content-engine': 'How It Ticks, review app',
         'geary-town': 'Geary Town', 'Eri-Doodles': 'Eri-Doodles'}
NEVER_RERUN = re.compile(r'publish|publisher|post|yt-|-yt|retitle|title|buffer|first-comment|reply|comment|style|modal|gpu|'
                         r'film|ht3d|splice|kaggle|test|probe|proof|purge|cleanup|delete|cancel|recut|release|deliver|kick',
                         re.I)


def api(path, method='GET', data=None, token=None):
    """GitHub REST call through gh (uses GH_TOKEN) or plain https with a given token."""
    if token is None:
        args = ['gh', 'api', '-X', method, path] + (['--input', '-'] if data is not None else [])
        r = subprocess.run(args, input=json.dumps(data) if data is not None else None, capture_output=True, text=True)
        if r.returncode: raise RuntimeError(r.stderr.strip()[:200])
        return json.loads(r.stdout or 'null')
    req = urllib.request.Request('https://api.github.com/' + path, method=method,
                                 data=json.dumps(data).encode() if data is not None else None,
                                 headers={'Authorization': 'Bearer ' + token, 'Accept': 'application/vnd.github+json',
                                          'User-Agent': 'morning-check'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read() or b'null')


def posts_today(globs):
    """Posts due today (Chicago day) in publish state files: Buffer bookings ('due') and full videos ('at')."""
    today, n = datetime.datetime.now(CT).date(), 0
    for g in globs:
        for f in glob.glob(g):
            try: js = json.load(open(f)); done = {**js.get('done', {}), **js.get('shorts', {})}
            except Exception: continue
            for v in done.values():
                t = isinstance(v, dict) and (v.get('due') or v.get('at'))
                if not t: continue
                try: d = datetime.datetime.fromisoformat(t.replace('Z', '+00:00')).astimezone(CT).date()
                except ValueError: continue
                if d == today and (v.get('due') or v.get('video')): n += 1
    return n


def booked_ahead(globs):
    """Private repos only (the app cannot read their state files): the upcoming post times, nothing else."""
    now, out = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M'), []
    for g in globs:
        for f in glob.glob(g):
            try: js = json.load(open(f)); done = {**js.get('done', {}), **js.get('shorts', {})}
            except Exception: continue
            out += [t for v in done.values() if isinstance(v, dict) for t in [v.get('due') or v.get('at')] if t and t > now]
    return sorted(out)


def own(out, globs):
    repo = os.environ['GITHUB_REPOSITORY']; name = repo.split('/')[1]
    now = datetime.datetime.now(datetime.timezone.utc); since = now - datetime.timedelta(hours=24)
    runs = []
    for page in range(1, 6):   # busy repos run hundreds of jobs a day: read up to 500 runs
        got = api(f'repos/{repo}/actions/runs?per_page=100&page={page}&created=>{since.strftime("%Y-%m-%dT%H:%M:%SZ")}')['workflow_runs']
        runs += got
        if len(got) < 100: break
    latest = {}
    for r in runs:   # newest first: keep the latest run of each workflow
        latest.setdefault(r['name'], r)
    failed, stuck, rerun = [], [], []
    for wf, r in sorted(latest.items()):
        age_h = (now - datetime.datetime.fromisoformat(r['created_at'].replace('Z', '+00:00'))).total_seconds() / 3600
        if r['status'] in ('queued', 'waiting', 'pending') and age_h > 2:
            stuck.append(wf); continue
        if r['conclusion'] not in ('failure', 'timed_out', 'startup_failure'): continue
        item = {'workflow': wf, 'when': r['created_at'][:16].replace('T', ' ') + ' UTC'}
        if NEVER_RERUN.search(wf): item['note'] = 'not restarted (posts, tests or paid renders are never re-run)'
        elif r['event'] != 'schedule': item['note'] = 'not restarted (it was a manual run)'
        elif r.get('run_attempt', 1) > 1: item['note'] = 'not restarted (already re-run once)'
        else:
            try:
                api(f"repos/{repo}/actions/runs/{r['id']}/rerun-failed-jobs", 'POST', {}); item['note'] = 'restarted'; rerun.append(wf)
            except Exception as e:
                item['note'] = 'restart refused: ' + str(e)[:80]
        failed.append(item)
    st = {'repo': name, 'label': REPOS.get(name, name), 'at': now.strftime('%Y-%m-%dT%H:%M:%SZ'), 'runs': len(runs),
          'workflows': len(latest), 'failed': failed, 'stuck': stuck, 'restarted': rerun, 'posts_today': posts_today(globs),
          'ok': not failed and not stuck}
    if name in ('geary-town', 'Eri-Doodles'): st['booked'] = booked_ahead(globs)   # 2026-12-18: posting plan in the app
    json.dump(st, open(out, 'w'), indent=1); print(json.dumps(st, indent=1))


def push(path):
    """Private repo: write its status into content-engine data/status/morning-<repo>.json (CE_DELIVERY_TOKEN)."""
    tok = os.environ['CE_DELIVERY_TOKEN']; st = json.load(open(path))
    dest = f"repos/zerenaod-ux/content-engine/contents/data/status/morning-{st['repo']}.json"
    body = {'message': f"morning check: {st['repo']}", 'branch': 'main',
            'content': base64.b64encode((json.dumps(st, indent=1) + '\n').encode()).decode()}
    try: body['sha'] = api(dest + '?ref=main', token=tok)['sha']
    except Exception: pass
    api(dest, 'PUT', body, token=tok); print('pushed', dest)


def join(out):
    """shelfmade-dashboard: its own status (written first to /tmp/morning-own.json) + the others from content-engine."""
    parts = [json.load(open('/tmp/morning-own.json'))]
    for name in ('content-engine', 'geary-town', 'Eri-Doodles'):
        url = f'https://raw.githubusercontent.com/zerenaod-ux/content-engine/main/data/status/morning-{name}.json'
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'morning-check'}), timeout=20) as r:
                st = json.loads(r.read())
            age = (datetime.datetime.now(datetime.timezone.utc) - datetime.datetime.fromisoformat(st['at'].replace('Z', '+00:00'))).total_seconds() / 3600
            if age > 6: st = {**st, 'ok': False, 'stale': True}
        except Exception:
            st = {'repo': name, 'label': REPOS[name], 'ok': False, 'missing': True}
        parts.append(st)
    now = datetime.datetime.now(CT)
    res = {'at': now.strftime('%Y-%m-%d %H:%M CT'), 'day': now.strftime('%Y-%m-%d'), 'ok': all(p.get('ok') for p in parts),
           'restarted': sum(len(p.get('restarted', [])) for p in parts), 'posts_today': sum(p.get('posts_today', 0) for p in parts),
           'systems': parts}
    os.makedirs(os.path.dirname(out), exist_ok=True)
    json.dump(res, open(out, 'w'), indent=1); print(json.dumps(res, indent=1))


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'own': own(sys.argv[2], sys.argv[3:])
    elif cmd == 'push': push(sys.argv[2])
    elif cmd == 'join': join(sys.argv[2])
