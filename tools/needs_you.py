"""NEEDS YOU: the one list of what only the owner can do (owner 2026-12-20: "one central place", the control room's
"needs you" list, idea E2). Built from live data every 30 minutes by needs-you.yml into docs/app/status/needs-you.json,
shown at the top of the Studio app's Home. Never hand-written.

An item is listed only when nothing else will act on it:
  - a review card that autopilot will not decide (style tests, Geary Town, Eri-Doodles, flagged checks, or a channel
    whose autopilot is off). Cards autopilot approves by itself after its hold are NOT listed (counted only).
  - what a system says waits for the owner (Eri-Doodles: a recording, a channel), from its public-safe status file.
Deadline: the time a flagged card is skipped if nobody looks, or the first day with an empty slot it would fill.
PUBLIC FILE: titles, system names and dates only. No emails, keys, links to private repos or personal details."""
import datetime, json, os, re, subprocess, sys, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CE_RAW = 'https://raw.githubusercontent.com/zerenaod-ux/content-engine/main/'
SM_RAW = 'https://raw.githubusercontent.com/zerenaod-ux/shelfmade-dashboard/'
UTC = datetime.timezone.utc


def get(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'needs-you'}), timeout=20) as r:
            return json.loads(r.read())
    except Exception:
        return None


def issues(repo, label):
    """Open cards with this label (REST, so it works where GraphQL is blocked). Returns (list, read_ok)."""
    r = subprocess.run(['gh', 'api', '--paginate', 'repos/%s/issues?state=open&per_page=100&labels=%s' % (repo, label)], capture_output=True, text=True)
    if r.returncode: return [], False
    try:
        raw = json.loads('[' + r.stdout.replace('][', '],[') + ']')
    except ValueError:
        return [], False
    out = [x for page in raw for x in page if 'pull_request' not in x]
    return [{'number': x['number'], 'title': x['title'], 'labels': x['labels'], 'createdAt': x['created_at']} for x in out], True


def ts(dt):
    return dt.astimezone(UTC).strftime('%Y-%m-%dT%H:%M:%SZ')


SYS_OF = [(r'^(STYLE TEST,\s*)?Review (ML|MINDLORE)\b', 'MindLore', 'mindlore'), (r'^(STYLE TEST,\s*)?Review (SM|SH|SHELFMADE)\b', 'ShelfMade', 'shelfmade'),
          (r'^(STYLE TEST,\s*)?Review (DD|DO|DOODLES)\b', 'Doodles', 'doodles'), (r'^How It Ticks\b', 'How It Ticks', 'howitticks'),
          (r'^Geary Town\b', 'Geary Town', None), (r'^Eri', 'Eri-Doodles', None)]


def system_of(title, names):
    if 'kids' in names: return 'Geary Town', None
    if 'eri' in names: return 'Eri-Doodles', None
    for rx, n, k in SYS_OF:
        if re.search(rx, title, re.I): return n, k
    return 'Other', None


def clean(title):
    t = re.sub(r'^(STYLE TEST,\s*)?Review (ML|SM|SH|DD|DO|DOODLES|MINDLORE|SHELFMADE)\s*:\s*', '', title, flags=re.I)
    t = re.sub(r'^(How It Ticks|Geary Town|Content Engine)\s*:\s*', '', t)
    return t.strip()[:90]


def first_gap(key, status_cache):
    """First day the system's own status says is short of posts (sys-<key>/status.json warnings or rule breaks)."""
    if not key: return None
    if key not in status_cache: status_cache[key] = get(SM_RAW + 'sys-%s/status.json' % key) or {}
    days = []
    for w in (status_cache[key].get('warnings') or []) + (status_cache[key].get('rule_breaks') or []):
        m = re.search(r'(20\d\d-\d\d-\d\d) has (\d+)', w)
        if m: days.append(m.group(1))
    return min(days) if days else None


def _trust_auto(key, title):
    """2026-12-20 TRUST LEVEL: would autopilot approve this channel's checks-ok card? Long videos are titled 'Review .. FULL'."""
    try:
        sys.path.insert(0, str(ROOT)); from systems.shared import trust
        return trust.auto_ok(key, 'mlfull' if re.search(r'\bFULL\b', title) else '')
    except Exception:
        return True


def main(out):
    now = datetime.datetime.now(UTC)
    sm_ap = json.loads((ROOT / 'publish/autopilot.json').read_text()) if (ROOT / 'publish/autopilot.json').exists() else {}
    ce_ap = get(CE_RAW + 'publish/ce-autopilot.json') or {}
    items, auto, cache, errors = [], {}, {}, []
    for repo, label, ap, yes, no in (('zerenaod-ux/shelfmade-dashboard', 'review', sm_ap, 'approve', 'skip'),
                                     ('zerenaod-ux/content-engine', 'scene-review', ce_ap, 'ce-approve', 'ce-skip')):
        lst, ok = issues(repo, label)
        if not ok: errors.append(repo.split('/')[1])
        for i in lst:
            names = [l['name'] for l in i['labels']]
            if yes in names or no in names: continue
            name, key = system_of(i['title'], names)
            created = datetime.datetime.fromisoformat(i['createdAt'].replace('Z', '+00:00'))
            style = 'style-test' in names or i['title'].upper().startswith('STYLE TEST')
            owner_only = style or 'kids' in names or 'eri' in names or not ap.get('on')
            if repo.endswith('shelfmade-dashboard') and key and not _trust_auto(key, i['title']): owner_only = True   # trust level
            flagged = 'checks-ok' not in names
            if not owner_only and not flagged:
                auto[name] = auto.get(name, 0) + 1   # autopilot approves it after its hold: nothing for the owner
                continue
            it = {'system': name, 'what': 'Watch and decide: approve or skip', 'title': clean(i['title']), 'card': i['number'],
                  'repo': repo.split('/')[1], 'since': ts(created)}
            if style: it['what'] = 'Style test: approve to make this the new look, or skip to keep the current one'
            elif flagged and not owner_only:
                it['what'] = 'A check flagged this video: watch it, then approve or skip'
                it['by'] = ts(created + datetime.timedelta(hours=float(ap.get('skip_after_hours', 72))))
                it['by_why'] = 'skipped by itself after that'
            gap = None if style else first_gap(key, cache)
            if gap and 'by' not in it:
                it['fills'] = gap
            items.append(it)
    eri = get(CE_RAW + 'data/status/owner-Eri-Doodles.json')
    if eri:
        for w in eri.get('waits_for_the_owner') or []:
            ep, _, what = str(w).partition(':')
            items.append({'system': 'Eri-Doodles', 'what': what.strip().capitalize() or str(w), 'title': ep.strip(), 'since': eri.get('at')})
        if str(eri.get('channel')) in ('none_yet', 'None', ''):
            if not any('channel' in x['what'].lower() for x in items if x['system'] == 'Eri-Doodles'):
                items.append({'system': 'Eri-Doodles', 'what': 'Create the Eri-Doodles YouTube channel and sign in once', 'title': 'Channel', 'since': eri.get('at')})
    else:
        errors.append('Eri-Doodles status')
    try:   # 2026-12-20 variety guard: covers YouTube refused for a channel (systems/shared/variety_guard._owner_action)
        names = {'doodles': 'Doodles', 'shelfmade': 'ShelfMade', 'mindlore': 'MindLore', 'howitticks': 'How It Ticks', 'geary': 'Geary Town'}
        for b, a in json.loads((ROOT / 'data/variety/owner-actions.json').read_text()).items():
            if a.get('deferred') or a.get('resolved'): continue   # 2026-12-20: owner parked it until he says he did it
            items.append({'system': names.get(b, b), 'what': a['what'], 'title': 'Video covers', 'since': a.get('since')})
    except (OSError, ValueError): pass
    try:   # 2026-12-21 care ladder, last rung: a failure the doctor could not fix (re-run, playbook, roll back, free-AI patch) reaches the owner here
        r = subprocess.run(['gh', 'api', 'repos/zerenaod-ux/shelfmade-dashboard/issues?state=open&per_page=100'], capture_output=True, text=True)
        for i in json.loads(r.stdout or '[]'):
            if 'pull_request' in i or not str(i.get('title', '')).startswith('Doctor:'): continue
            body = str(i.get('body') or '')
            if 'No safe automatic fix' not in body and 'did not fix' not in body: continue
            items.append({'system': 'Platform', 'what': 'A job keeps failing and the automatic repair could not fix it: ' + clean(i['title'])[8:],
                          'title': 'Repair', 'card': i['number'], 'repo': 'shelfmade-dashboard', 'since': i.get('created_at')})
    except Exception: errors.append('doctor cards')
    try:   # 2026-12-21 one-time owner setup steps the care job needs (data/autopilot/owner-setup.json)
        for a in json.loads((ROOT / 'data/autopilot/owner-setup.json').read_text()):
            if not a.get('done'): items.append({'system': 'Platform', 'what': a['what'], 'title': a.get('title', 'Setup'), 'since': a.get('since')})
    except (OSError, ValueError): pass
    items.sort(key=lambda x: (x.get('by') or x.get('fills') or '9999', x.get('since') or ''))
    res = {'at': ts(now), 'items': items, 'auto_waiting': auto, 'could_not_read': errors}
    try:   # keep the file (and git) quiet when nothing changed: 'at' moves only on a change or every 6 hours, so the app can tell a dead job
        old = json.loads(Path(out).read_text())
        same = {k: old.get(k) for k in ('items', 'auto_waiting', 'could_not_read')} == {k: res[k] for k in ('items', 'auto_waiting', 'could_not_read')}
        if same and now - datetime.datetime.fromisoformat(old['at'].replace('Z', '+00:00')) < datetime.timedelta(hours=6): res['at'] = old['at']
    except Exception:
        pass
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(res, indent=1, ensure_ascii=False) + '\n')
    print(json.dumps(res, indent=1, ensure_ascii=False))
    bad = re.search(r'@gmail\.com|/Users/|sk-|ghp_|github_pat_|AKIA|AIza', json.dumps(res))
    if bad: sys.exit('refused: private-looking text in the public file')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'docs/app/status/needs-you.json')
