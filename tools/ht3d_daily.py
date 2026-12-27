"""How It Ticks 3D: start the next film render on free GitHub CPU by itself (owner 2026-12-16: "3 to 4 videos every day
automatically"). Before this, 3D films were started by hand, so only 1 a day reached the review app.

Each run (2 a day, ht3d-daily.yml): if no ht3d-film-cpu render is running or queued, pick the first topic in
content-engine data/scenes/ht3d-cpu-queue.json that is not delivered and has no finished "(CPU)" release here, check its
script and scene exist, and start ht3d-film-cpu for it. content-engine ht3d-cpu-deliver (every 30 min) then checks the
film and opens the review card. Never posts anything. Usage: python tools/ht3d_daily.py [--dry]

NEVER LOSE THE DAY (2026-12-26). A film the gates refuse used to cost the day: the queue moved on only at the next run of
this job, up to 12 hours later (scissors refused 2026-12-24 01:01 UTC, roller blind refused 2026-12-24 19:46 UTC; mech
pencil refused 2026-12-26 16:33 UTC by the variety gate). Now the film run's own last job calls
    python tools/ht3d_daily.py --after-refusal <topic> --run <its run id> [--next a,b] [--reason "..."] [--stage look]
which writes the refused film and its reason into data/howitticks/refused.json and starts the NEXT film of the queue in
the same hour. Still at most one film chain at a time (GitHub free: 20 jobs for the whole account, a film uses 12), still
at most 3 films a day, and the refused film stays in the queue (it is passed over for 3 days, as before).
HT3D_SAME_HOUR=off gives the old behaviour: the refusal is recorded and nothing is started."""
import datetime, json, os, subprocess, sys
from pathlib import Path

REPO = os.environ.get('GITHUB_REPOSITORY', 'zerenaod-ux/shelfmade-dashboard')
ROOT = Path(__file__).resolve().parents[1]
DAILY = 3   # owner 2026-12-16: up to 3 new 3D films a day


def gh(*a):
    return subprocess.run(['gh', *a], check=True, capture_output=True, text=True).stdout


def films_made(rels, since, counted):
    """How many FILMS of the posting queue were rendered since `since`: one per topic, however often it was rendered.
    2026-12-23 6:52 PM CT: three renders of pull_starter in one day (03:32, 10:27 and 17:29 UTC, two of them remakes for
    the owner's close-up rule) were counted as 3 films, so the day's count was full and no new film was started
    ("already 3 3D films in the last 24 h") while 12 scripts waited and the channel was booked only to Dec 28."""
    return len({(r['tag_name'].split('-')[1] if r['tag_name'].count('-') >= 2 else '') for r in rels
                if r['tag_name'].startswith('ht3d-') and not r['tag_name'].startswith('ht3d-cpucheck')
                and '(CPU)' in (r.get('name') or '') and (r.get('created_at') or '') >= since} & set(counted))


VARIETY_STEP = 'Gate, a different ending and a different visual idea'   # the step's name in ht3d-film-cpu.yml (a test keeps the two equal)


def variety_only(jobs):
    """True when the only thing that failed in a film run was the variety gate. jobs: the run's jobs from GitHub. Pure."""
    bad = [(j.get('name'), s.get('name')) for j in jobs for s in (j.get('steps') or []) if s.get('conclusion') == 'failure']
    return bool(bad) and all(step == VARIETY_STEP for _, step in bad)


REFUSED = ROOT / 'data' / 'howitticks' / 'refused.json'
KEEP_REFUSED = 60


def after_refusal(refused, chain, pending, left):
    """The films to start after `refused` was refused. chain: what its run was going to start next anyway (the `next`
    input). pending: what the queue would give now, in order. left: films still allowed today. The run's own chain comes
    first and is never cut (a person may have started it by hand); queue films fill it up to `left`. Never the refused
    film, never a film twice. Pure, tested."""
    own = [t for t in chain if t and t != refused]
    out = []
    for t in own + list(pending):
        if t and t != refused and t not in out: out.append(t)
    return out[:max(len(dict.fromkeys(own)), max(0, left))]


def refusal_record(old, topic, run, stage, reason, started, now):
    """The refused list with this refusal added, newest first, at most KEEP_REFUSED long. One entry per run. Pure."""
    films = [f for f in (old or {}).get('films', []) if str(f.get('run')) != str(run)]
    entry = {'topic': topic, 'run': str(run), 'at': now, 'stage': stage or 'unknown', 'reason': (reason or '').strip()[:900] or 'no reason was passed on: read the run',
             'frames': 'release ht3d-cpucheck-%s-lookrefused-%s' % (topic, run) if stage == 'look' else '', 'started_instead': started or ''}
    return {'_read_me': 'How It Ticks films a gate refused, newest first, written by tools/ht3d_daily.py --after-refusal from the film run itself. '
                        'A refused film stays in the queue and is tried again after 3 days or after its scene is fixed.',
            'films': ([entry] + films)[:KEEP_REFUSED]}


def main(dry=False, refused='', own_run='', chain=(), reason='', stage='', again='', samples='40', chunks='12'):
    runs = json.loads(gh('api', f'repos/{REPO}/actions/workflows/ht3d-film-cpu.yml/runs?per_page=10'))['workflow_runs']
    # 2026-12-26: a look check (a frames check or look_only: two small jobs, no film) no longer counts as a render that is running.
    # Before, a look check in progress at 2:23 made this job start nothing for 12 hours.
    busy = [r['id'] for r in runs if r['status'] in ('queued', 'in_progress', 'waiting', 'requested', 'pending') and str(r['id']) != str(own_run)
            and '(look check)' not in (r.get('display_title') or '')]
    if refused:
        # written first, so the refusal is on record whatever happens next
        started = {'v': ''}
        def record():
            if dry: print('would record refused:', refused, '|', stage, '|', reason[:200], '| started instead:', started['v']); return
            old = json.loads(REFUSED.read_text()) if REFUSED.is_file() else {}
            REFUSED.parent.mkdir(parents=True, exist_ok=True)
            REFUSED.write_text(json.dumps(refusal_record(old, refused, own_run, stage, reason, started['v'],
                                                         datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')), indent=1) + '\n')
            print('REFUSED recorded:', refused, '| stage', stage, '|', reason[:200], '| started instead:', started['v'] or 'nothing')
        if os.environ.get('HT3D_SAME_HOUR', '').lower() == 'off':
            print('HT3D_SAME_HOUR=off: nothing is started after a refusal'); record(); return 0
        if busy:
            print('another 3D render is already running, it carries the day:', busy); started['v'] = 'nothing (run %s was already rendering)' % busy[0]; record(); return 0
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
        if t == refused: continue                                    # 2026-12-26: the film that was refused a minute ago (its run has not finished, so the failed-run check below cannot see it yet)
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
        last, last_id = {}, {}
        for r in sorted(json.loads(gh('api', f'repos/{REPO}/actions/workflows/ht3d-film-cpu.yml/runs?per_page=60&branch=master'))['workflow_runs'], key=lambda r: r['created_at']):
            t = (r.get('display_title') or '').replace('ht3d-film-cpu', '').strip()
            if t and '(look check)' not in t and r.get('status') == 'completed' and r['created_at'] >= cut: last[t] = r.get('conclusion'); last_id[t] = r.get('id')
        failed = {t for t, c in last.items() if c == 'failure'}
        # 2026-12-26: a film stopped ONLY by the variety gate is not passed over for 3 days. That gate depends on the films
        # made before it, not on the film, and the pre-check below asks it again every time. Mech pencil was refused on
        # Dec 26 16:33 UTC (run 51975990929) because the film before it had the same ending type; once the doorbell is in
        # the ledger it passes, but this 3-day rule would have kept it out until Dec 29.
        for t in sorted(failed & {x for x, _ in pending}):
            try:
                if variety_only(json.loads(gh('api', f'repos/{REPO}/actions/runs/{last_id[t]}/jobs?per_page=30')).get('jobs', [])):
                    failed.discard(t); print('not passed over (its last run was stopped only by the variety gate, which is asked again now):', t)
            except Exception as e:
                print('could not read why the last run of %s failed:' % t, str(e)[:80])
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
    if refused:
        # 2026-12-26: the film was refused; start what comes next NOW, in this hour
        plan = after_refusal(refused, list(chain), [t for t, _ in pending], left)
        if not plan:
            why = 'already %d films in the last 24 h (limit %d a day)' % (made, DAILY) if not left else 'nothing else is ready in the queue'
            print('nothing started after the refusal of %s: %s' % (refused, why)); started['v'] = 'nothing (%s)' % why; record(); return 0
        first, rest = plan[0], plan[1:]
        print('refused: %s. Starting in the same hour: %s, then %s' % (refused, first, rest or 'nothing'))
        if not dry:
            gh('api', '-X', 'POST', f'repos/{REPO}/actions/workflows/ht3d-film-cpu.yml/dispatches', '-f', 'ref=master',
               '-f', f'inputs[topic]={first}', '-f', f'inputs[samples]={samples}', '-f', f'inputs[chunks]={chunks}', '-f', f"inputs[next]={','.join(rest)}",
               '-f', f'inputs[again]={again}')
        started['v'] = first; record(); return 0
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


def _arg(name, default=''):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv and sys.argv.index(name) + 1 < len(sys.argv) else default


if __name__ == '__main__':
    sys.exit(main('--dry' in sys.argv, refused=_arg('--after-refusal'), own_run=_arg('--run'), chain=[t for t in _arg('--next').split(',') if t],
                  reason=_arg('--reason'), stage=_arg('--stage'), again=_arg('--again'), samples=_arg('--samples', '40') or '40', chunks=_arg('--chunks', '12') or '12'))
