"""RENDER BANK (E5, 2026-12-20): one view of the heavy jobs across the owner's repos, and a turn-taking gate.

Why: GitHub Free allows 20 jobs at once for the WHOLE account. A How It Ticks film takes 12 jobs for about 3 h 14 min
(measured 2026-12-19), a Geary episode render takes its own, and the daily builds of five other systems queue behind them.
Nothing looked across repos, so two heavy renders could start together and starve everything else for hours.

  python tools/render_bank.py plan [out.json]      read-only: what runs now, job slots in use, heavy jobs waiting, what runs next
  python tools/render_bank.py gate <name> [max_min] wait for a turn: no other heavy render running, and in the daytime
                                                   more than 8 slots taken by others (a 12-job render would not fit).
                                                   After max_min (default 90) it goes ahead anyway: posting never stops.
Reads only. Needs GH_TOKEN. A repo the token cannot read is skipped and named in the output (a workflow token of a
public repo cannot see the private geary-town, so a How It Ticks render cannot see a Geary render; Geary's own gate
CAN see How It Ticks and yields to it)."""
import json, subprocess, sys, time, datetime

OWNER = 'zerenaod-ux'
REPOS = ['shelfmade-dashboard', 'content-engine', 'geary-town', 'Eri-Doodles']
ACCOUNT_SLOTS = 20
HEAVY = {'ht3d-film-cpu.yml': 'How It Ticks 3D render', 'kids-film-cpu.yml': 'Geary Town episode render',
'kids-compilation.yml': 'Geary compilation',
         'ce-compilation.yml': 'How It Ticks full video'}
PRIORITY = {'ht3d-film-cpu.yml': 1, 'kids-film-cpu.yml': 2, 'ce-compilation.yml': 4, 'kids-compilation.yml': 5}


def gh(*a):
    r = subprocess.run(('gh',) + a, capture_output=True, text=True, timeout=60)
    return r.returncode, r.stdout


def active_runs():
    runs, skipped = [], []
    for repo in REPOS:
        got = []
        for status in ('in_progress', 'queued'):
            rc, out = gh('api', f'repos/{OWNER}/{repo}/actions/runs?status={status}&per_page=50')
            if rc != 0: skipped.append(repo); got = None; break
            got += json.loads(out or '{}').get('workflow_runs', [])
        if got is None: continue
        for r in got:
            wf = (r.get('path') or '').split('/')[-1]
            rc, out = gh('api', f'repos/{OWNER}/{repo}/actions/runs/{r["id"]}/jobs?per_page=100')
            jobs = json.loads(out or '{}').get('jobs', []) if rc == 0 else []
            runs.append({'repo': repo, 'workflow': wf, 'id': r['id'], 'status': r['status'], 'started': r.get('run_started_at') or r.get('created_at'),
                         'jobs_running': sum(1 for j in jobs if j['status'] == 'in_progress'),
                         'jobs_waiting': sum(1 for j in jobs if j['status'] in ('queued', 'waiting', 'pending')),
                         'heavy': wf in HEAVY})
    return runs, sorted(set(skipped))


def chicago_hour():
    now = datetime.datetime.now(datetime.timezone.utc)
    off = -5 if 3 <= now.month <= 10 else -6           # close enough for the night-hours rule
    return (now + datetime.timedelta(hours=off)).hour


def plan(out=None):
    runs, skipped = active_runs()
    used = sum(r['jobs_running'] for r in runs)
    waiting = [r for r in runs if r['jobs_waiting']]
    heavy_now = [r for r in runs if r['heavy'] and r['jobs_running']]
    nxt = sorted([r for r in runs if r['heavy'] and not r['jobs_running']], key=lambda r: PRIORITY.get(r['workflow'], 9))
    night = not (7 <= chicago_hour() < 23)
    rep = {'at': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'), 'slots_used': used, 'slots': ACCOUNT_SLOTS,
           'night_hours': night, 'heavy_running': [f"{r['repo']}/{HEAVY[r['workflow']]} ({r['jobs_running']} jobs)" for r in heavy_now],
           'heavy_next': [f"{r['repo']}/{HEAVY[r['workflow']]}" for r in nxt],
           'jobs_waiting_for_a_slot': sum(r['jobs_waiting'] for r in waiting), 'repos_not_readable': skipped,
           'runs': runs}
    print(f"RENDER BANK {rep['at']}: {used}/{ACCOUNT_SLOTS} job slots in use, {rep['jobs_waiting_for_a_slot']} jobs waiting for a slot, "
          f"{'night' if night else 'day'} hours")
    print('  heavy now:  ' + ('; '.join(rep['heavy_running']) or 'none'))
    print('  heavy next: ' + ('; '.join(rep['heavy_next']) or 'none'))
    if skipped: print('  not readable with this token: ' + ', '.join(skipped))
    if out: json.dump(rep, open(out, 'w'), indent=1)
    return rep


def gate(name, max_min=90):
    me = None
    try: me = int(subprocess.run(['bash', '-c', 'echo $GITHUB_RUN_ID'], capture_output=True, text=True).stdout.strip() or 0)
    except ValueError: pass
    end = time.time() + max_min * 60
    while True:
        runs, skipped = active_runs()
        others = [r for r in runs if r['id'] != me]
        heavy = [r for r in others if r['heavy'] and r['jobs_running']]
        used = sum(r['jobs_running'] for r in others)
        day = 7 <= chicago_hour() < 23
        why = []
        if heavy: why.append('another heavy render is running: ' + ', '.join(f"{r['repo']}/{r['workflow']}" for r in heavy))
        if used > ACCOUNT_SLOTS - 12: why.append(f'{used} job slots in use by others: a 12-job render would not fit and would queue every daily build behind it')
        if not why:
            print(f'BANK: {name} may start now ({used} slots in use by others, {"day" if day else "night"}).'); return 0
        if time.time() > end:
            print(f'BANK: {name} waited {max_min} min; going ahead anyway so posting never stops. Reason it waited: ' + '; '.join(why)); return 0
        print('BANK: waiting 3 min: ' + '; '.join(why), flush=True); time.sleep(180)


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'plan': plan(sys.argv[2] if len(sys.argv) > 2 else None)
    elif len(sys.argv) > 2 and sys.argv[1] == 'gate':
        # 2026-12-20 6:40 PM CT: any error in the bank lets the render go (posting never stops); it never fails the job
        try: sys.exit(gate(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 90))
        except SystemExit: raise
        except Exception as e: print('BANK: error, render goes ahead:', str(e)[:200]); sys.exit(0)
    else: print(__doc__)
