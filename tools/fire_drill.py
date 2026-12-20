"""FIRE DRILL (E3, 2026-12-20): once a week, break one thing in a SAFE COPY and prove the system notices it and knows the repair.

Owner, Dec 20: the systems must run by themselves. A guard nobody has seen fire is a guess. Each drill copies only the files it
needs into a temp folder, breaks them there, and runs the REAL checks and repair code of the live system on the copy. Nothing
live is read for writing, booked, started or posted: no GitHub call, no YouTube call. Report only (owner rule for a new job).

Drills
  missing_booking  Doodles: one future YouTube booking removed from a copy of data/doodles/yt-api-state.json.
                   Notice = systems/doodles/status.py turns red. Repair = tools/yt_direct.free_slots (gap fill) offers that slot.
  late_timer       kick.py fed a fake run list where ht-yt last ran 6 h ago (limit 4 h).
                   Notice and repair = kick_every() decides to start ht-yt (start() is captured, not run).
  short_video      a 20 s test video judged by the Doodles check station (rule 40 to 60 s). Notice = the length rule FAILS.
Usage: python tools/fire_drill.py [out.json]"""
import datetime, importlib, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def missing_booking(tmp):
    src = json.loads((ROOT / 'data/doodles/yt-api-state.json').read_text())
    now = datetime.datetime.now(datetime.timezone.utc); iso = now.strftime('%Y-%m-%dT%H:%M:%S')
    fut = sorted((v['due'], k) for k, v in src.get('done', {}).items() if (v.get('due') or '') > iso)
    if not fut: return {'ran': False, 'why': 'no future Doodles booking to remove'}
    due, tag = fut[0]
    root = Path(tmp) / 'root'
    for p in ('publish/approved-doodles.json', 'publish/state-doodles.json'):
        (root / p).parent.mkdir(parents=True, exist_ok=True)
        if (ROOT / p).is_file(): shutil.copy(ROOT / p, root / p)
    broken = json.loads(json.dumps(src)); broken['done'].pop(tag)
    (root / 'data/doodles').mkdir(parents=True, exist_ok=True)
    (root / 'data/doodles/yt-api-state.json').write_text(json.dumps(broken))
    sys.path.insert(0, str(ROOT / 'systems/doodles'))
    import cards as C, rules as R, status as S
    before = S.report(C.build(str(ROOT)), R.load()); after = S.report(C.build(str(root)), R.load())
    os.environ['BRAND'] = 'doodles'; sys.path.insert(0, str(ROOT / 'tools')); cwd = os.getcwd(); os.chdir(ROOT)
    try:
        yd = importlib.import_module('yt_direct'); free = yd.free_slots(broken, now, 3)
    finally: os.chdir(cwd)
    return {'ran': True, 'broke': 'removed booking %s at %s from a copy' % (tag, due),
            'noticed': (not after['ok']) and after['rule_breaks'] != before['rule_breaks'],
            'status_said': after['rule_breaks'][:2],
            'repair_offers_that_slot': due[:16] in [f[:16] for f in free], 'gap_fill_first_slots': free}


def late_timer(tmp):
    sys.path.insert(0, str(ROOT)); import kick
    six_h = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=6)).strftime('%Y-%m-%dT%H:%M:%SZ')
    started = []
    real_sh, real_start = kick.sh, kick.start
    class R: stdout = json.dumps([{'createdAt': six_h, 'status': 'completed'}])
    kick.sh = lambda *a: R(); kick.start = lambda wf, since, why: started.append((wf, why))
    try: kick.kick_every(datetime.datetime.now(datetime.timezone.utc))
    finally: kick.sh, kick.start = real_sh, real_start
    hit = [s for s in started if s[0] == 'ht-yt.yml']
    return {'ran': True, 'broke': 'every timed job made to look 6 h late (ht-yt limit 4 h)', 'noticed': bool(hit),
            'repair': hit[0][1] if hit else None, 'would_start': sorted({s[0] for s in started})}


def short_video(tmp):
    v = Path(tmp) / 'short.mp4'
    r = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'color=c=white:s=320x568:d=20', '-f', 'lavfi', '-i',
                        'sine=f=440:d=20', '-shortest', '-y', str(v)], capture_output=True, text=True)
    if r.returncode: return {'ran': False, 'why': 'ffmpeg: ' + r.stderr[-200:]}
    sys.path.insert(0, str(ROOT / 'systems/doodles/stations/check')); sys.path.insert(0, str(ROOT / 'systems/doodles'))
    import check, rules as R
    res = check.judge(check.seconds(v), 'Leo Finds the Lost Red Kite', True, R.load())
    length = [x for x in res if x[0].startswith('length')][0]
    return {'ran': True, 'broke': 'a 20 s video (rule 40 to 60 s)', 'noticed': not length[2], 'check_said': '%s: %s' % (length[0], length[1])}


def main(out=None):
    rep = {'at': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'), 'drills': {}}
    with tempfile.TemporaryDirectory() as tmp:
        for name, fn in (('missing_booking', missing_booking), ('late_timer', late_timer), ('short_video', short_video)):
            try: rep['drills'][name] = fn(tmp)
            except Exception as e: rep['drills'][name] = {'ran': False, 'why': '%s: %s' % (type(e).__name__, str(e)[:200])}
    rep['all_noticed'] = all(d.get('noticed') for d in rep['drills'].values())
    txt = json.dumps(rep, indent=1, ensure_ascii=False); print(txt)
    if out: Path(out).parent.mkdir(parents=True, exist_ok=True); Path(out).write_text(txt + '\n')
    return rep


if __name__ == '__main__':
    main(*sys.argv[1:2])
