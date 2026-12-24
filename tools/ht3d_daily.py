"""How It Ticks 3D: start the next film render on free GitHub CPU by itself (owner 2026-12-16: "3 to 4 videos every day
automatically"). Before this, 3D films were started by hand, so only 1 a day reached the review app.

Each run (2 a day, ht3d-daily.yml): if no ht3d-film-cpu render is running or queued, pick the first topic in
content-engine data/scenes/ht3d-cpu-queue.json that is not delivered and has no finished "(CPU)" release here, check its
script and scene exist, and start ht3d-film-cpu for it. content-engine ht3d-cpu-deliver (every 30 min) then checks the
film and opens the review card. Never posts anything. Usage: python tools/ht3d_daily.py [--dry]"""
import json, os, subprocess, sys
from pathlib import Path

REPO = os.environ.get('GITHUB_REPOSITORY', 'zerenaod-ux/shelfmade-dashboard')
ROOT = Path(__file__).resolve().parents[1]
DAILY = 3   # owner 2026-12-16: up to 3 new 3D films a day


def gh(*a):
    return subprocess.run(['gh', *a], check=True, capture_output=True, text=True).stdout


def films_made(rels, since, counted):
    """How many FILMS of the posting queue were rendered since `since`: one per topic, however often it was rendered.
    2026-12-23 6:55 PM CT: three renders of pull_starter in one day (03:32, 10:27 and 17:29 UTC, two of them remakes for
    the owner's close-up rule) were counted as 3 films, so the day's count was full and no new film was started
    ("already 3 3D films in the last 24 h") while 12 scripts waited and the channel was booked only to Dec 28."""
    return len({(r['tag_name'].split('-')[1] if r['tag_name'].count('-') >= 2 else '') for r in rels
                if r['tag_name'].startswith('ht3d-') and not r['tag_name'].startswith('ht3d-cpucheck')
                and '(CPU)' in (r.get('name') or '') and (r.get('created_at') or '') >= since} & set(counted))


def main(dry=False):
    runs = json.loads(gh('api', f'repos/{REPO}/actions/workflows/ht3d-film-cpu.yml/runs?per_page=10'))['workflow_runs']
    busy = [r['id'] for r in runs if r['status'] in ('queued', 'in_progress', 'waiting', 'requested', 'pending')]
    if busy:
        print('a 3D render is already running:', busy); return 0
    q = json.loads(gh('api', '-H', 'Accept: application/vnd.github.raw',
                      'repos/zerenaod-ux/content-engine/contents/data/scenes/ht3d-cpu-queue.json?ref=main'))
    rels = json.loads(gh('api', f'repos/{REPO}/releases?per_page=100'))
    done = {r['tag_name'].split('-')[1] if r['tag_name'].count('-') >= 2 else '' for r in rels
            if r['tag_name'].startswith('ht3d-') and not r['tag_name'].startswith('ht3d-cpucheck') and '(CPU)' in (r.get('name') or '')}
    pending = []
    for f in q['films']:
        t = f['topic']
        if f.get('delivered') or f.get('skip') or (f.get('problem') and not f.get('rerender')):   # 2026-12-19: a problem no longer blocks an entry that asks for a new render; the release test below stops a second render
            continue
        # 2026-12-19: "rerender": "<ISO time>" in the queue entry asks for a NEW render of a film whose earlier render was
        # refused (too short, a missing part). Before this, a refused film kept its `problem` forever and any old
        # release of the topic blocked a new render, so cuckoo clock, fridge door and spinning top were stuck.
        # Only releases made AFTER that time count as "already rendered".
        since = f.get('rerender') or ''
        if any(r['tag_name'].startswith(f'ht3d-{t}-') and '(CPU)' in (r.get('name') or '') and (r.get('created_at') or '') > since for r in rels):
            continue
        if not (ROOT / 'scripts' / 'ht3d' / f'{t}.json').is_file() or not (ROOT / 'motion_modal' / 'scenes' / f'{t}.py').is_file():
            print('skip, script or scene missing:', t); continue
        pending.append((t, f.get('title')))
    # owner 2026-12-16: up to 3 new 3D films a day. Count films started in the last 24 h (CPU releases and runs) and only
    # start what is left of today's 3.
    import datetime
    since = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=24)).strftime('%Y-%m-%dT%H:%M:%S')
    # 2026-12-19: only films of the posting queue count toward the 3 a day. That evening four hand-started renders of the
    # tape measure showcase (a review-only style test) had used up the day's count, so the nightly run would have
    # started nothing ("already 3 3D films in the last 24 h"), although no film for posting had been rendered.
    counted = {f['topic'] for f in q['films'] if not f.get('style_test')}
    made = films_made(rels, since, counted)
    left = max(0, DAILY - made)
    # 2026-12-22: a film whose last full render run FAILED (a gate refused it: variety, brightness, colour, camera, people)
    # is passed over for 3 days, so the queue moves on to the next film instead of trying the same one twice a day
    # forever. The run's title names its topic (run-name in ht3d-film-cpu.yml). It is printed, and it stays in the queue.
    try:
        import datetime as _dt
        cut = (_dt.datetime.now(_dt.timezone.utc) - _dt.timedelta(days=3)).strftime('%Y-%m-%dT%H:%M:%S')
        last = {}
        for r in sorted(json.loads(gh('api', f'repos/{REPO}/actions/workflows/ht3d-film-cpu.yml/runs?per_page=60&branch=master'))['workflow_runs'], key=lambda r: r['created_at']):
            t = (r.get('display_title') or '').replace('ht3d-film-cpu', '').strip()
            if t and '(look check)' not in t and r.get('status') == 'completed' and r['created_at'] >= cut: last[t] = r.get('conclusion')
        failed = {t for t, c in last.items() if c == 'failure'}
        for t, _ in pending:
            if t in failed: print('passed over (its last render run failed, look at that run):', t)
        pending = [(t, x) for t, x in pending if t not in failed]
    except Exception as e:
        print('failed-run check not run:', str(e)[:100])
    # 2026-12-22 (owner: endings and pictures must always differ). The render job refuses a film that breaks
    # tools/ht3d_variety.py. So that one such script can never hold the whole queue, the films are tried in queue order
    # and a film that would be refused is passed over here, with the reason printed; it is still in the queue.
    try:
        sys.path.insert(0, str(ROOT / 'tools')); import ht3d_variety as V
        led, keep = V.load_ledger(), []
        for t, title in pending:
            bad = V.problems(t, V.load_script(t), led)
            if bad: print('passed over (variety rules):', t, '|', bad[0]); continue
            keep.append((t, title)); led = [r for r in led if r.get('topic') != t] + [V.facts(t, V.load_script(t))]
        pending = keep
    except Exception as e:
        print('variety pre-check not run:', str(e)[:100])
    if not left:
        print('already %d 3D films in the last 24 h (limit %d a day)' % (made, DAILY)); return 0
    if pending:
        first, rest = pending[0][0], [t for t, _ in pending[1:left]]   # a chain of up to the films left today, one after another
        print('next 3D films:', first, rest)
        if not dry:
            gh('api', '-X', 'POST', f'repos/{REPO}/actions/workflows/ht3d-film-cpu.yml/dispatches', '-f', 'ref=master',
               '-f', f'inputs[topic]={first}', '-f', 'inputs[samples]=40', '-f', 'inputs[chunks]=12', '-f', f"inputs[next]={','.join(rest)}")
        return 0
    print('nothing left in the 3D queue: new scenes are needed (scripts/ht3d/<topic>.json + motion_modal/scenes/<topic>.py)')
    return 0


if __name__ == '__main__':
    sys.exit(main('--dry' in sys.argv))
