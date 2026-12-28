"""THE LEARNING LOOP, second half: DID THE CHANGE HELP? (2026-12-28; studio-private FUTURE-PLAN.md 1.1, SELF-RUNNING-STUDIO.md 4.7)

Until today a channel could switch a rule from its own numbers (systems/shared/adopt.py, live since 2026-12-21, nothing adopted
yet on 2026-12-28) but nobody checked afterwards whether the switch helped. This module is that check, for every lane.

How it works, in order:
  1. Every self-made rule change is a line in data/experiments/adopted.jsonl (adopt.py writes it; micro.py too).
  2. follow_up(lane) looks at each change that is not yet judged. When it is at least WAIT_DAYS old AND at least MIN_AFTER
     Shorts published after it are ripe (48 h of numbers), it compares
        BEFORE = median avgPercent of the last 14 ripe Shorts published before the change
        AFTER  = median avgPercent of the ripe Shorts published after it
     METRIC, named: YouTube "average percentage viewed" (avgPercent) per Short, data/analytics/<lane>.json.
  3. AFTER lower than BEFORE by GAP points or more  -> REVERTED: the old value is put back in rules.yml by itself.
     Otherwise -> KEPT. Both are written to data/experiments/followups.jsonl with the numbers and the date, and the one
     sentence goes to data/experiments/learned-<lane>.md (what the channel learned, newest first).
  4. Not enough numbers yet -> WAITING, nothing changes.
Nothing is deleted: the losing value stays written in the rules.yml comment (parked) and in both logs.

Usage: python systems/shared/loop.py <lane>     (the lane's experiment workflow runs it after adopt.py)
Off switch: env LEARNING_LOOP=off (reports, changes nothing).
"""
import datetime, json, os, statistics, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import adopt  # noqa: E402

WAIT_DAYS, MIN_AFTER, GAP, RIPE_H, BEFORE_N = 7, 5, 3.0, 48, 14


def _jl(p, d):
    try: return json.loads(Path(p).read_text())
    except Exception: return d


def _lines(p):
    try: return [json.loads(l) for l in Path(p).read_text().splitlines() if l.strip()]
    except Exception: return []


def _when(s):
    d = datetime.datetime.fromisoformat(str(s).replace('Z', '+00:00'))
    return d if d.tzinfo else d.replace(tzinfo=datetime.timezone.utc)


def ripe_shorts(videos, now):
    """[(published, avgPercent)] of public Shorts with 48 h of numbers, oldest first."""
    out = []
    for v in videos:
        if v.get('avgPercent') is None or not v.get('published') or v.get('privacy', 'public') != 'public': continue
        try: p = _when(v['published'])
        except Exception: continue
        if (now - p).total_seconds() / 3600 >= RIPE_H: out.append((p, float(v['avgPercent'])))
    return sorted(out)


def judge(change_at, shorts, now):
    """-> (state, before, after, n_after). state: WAITING, KEPT or REVERT."""
    before = [a for p, a in shorts if p < change_at][-BEFORE_N:]
    after = [a for p, a in shorts if p >= change_at]
    if (now - change_at).days < WAIT_DAYS or len(after) < MIN_AFTER or len(before) < MIN_AFTER:
        return 'WAITING', (round(statistics.median(before), 1) if before else None), (round(statistics.median(after), 1) if after else None), len(after)
    b, a = statistics.median(before), statistics.median(after)
    return ('REVERT' if a <= b - GAP else 'KEPT'), round(b, 1), round(a, 1), len(after)


def follow_up(lane, root=None, now=None):
    root = Path(root or ROOT); now = now or datetime.datetime.now(datetime.timezone.utc)
    log, done_p = root / 'data/experiments/adopted.jsonl', root / 'data/experiments/followups.jsonl'
    judged = {(d.get('lane'), d.get('rule'), d.get('change_at')) for d in _lines(done_p)}
    shorts = ripe_shorts(_jl(root / ('data/analytics/%s.json' % lane), {}).get('videos', []), now)
    out = []
    for c in _lines(log):
        if c.get('lane') != lane or (lane, c.get('rule'), c.get('at')) in judged: continue
        state, b, a, n = judge(_when(c['at']), shorts, now)
        line = '%s %s %s: %s -> %s on %s | avgPercent before %s, after %s (n %d)' % (state, lane, c['rule'], c.get('parked'), c.get('new'), c['at'][:10], b, a, n)
        if state == 'WAITING' or os.environ.get('LEARNING_LOOP') == 'off':
            print(line); out.append({'state': 'WAITING', 'rule': c['rule']}); continue
        if state == 'REVERT':
            adopt.set_rule(root / 'systems' / lane / 'rules.yml', c['rule'], str(c.get('parked')),
                           'PUT BACK by the learning loop: avgPercent fell %s to %s after the change of %s' % (b, a, c['at'][:10]))
        rec = {'at': now.strftime('%Y-%m-%dT%H:%MZ'), 'lane': lane, 'rule': c['rule'], 'change_at': c['at'],
               'state': 'REVERTED' if state == 'REVERT' else 'KEPT', 'metric': 'avgPercent median', 'before': b, 'after': a, 'n_after': n,
               'tried': c.get('new'), 'old': c.get('parked')}
        done_p.parent.mkdir(parents=True, exist_ok=True)
        with done_p.open('a') as f: f.write(json.dumps(rec) + '\n')
        note = root / ('data/experiments/learned-%s.md' % lane)
        how = ('did NOT help, the old value %s is back' % c.get('parked')) if state == 'REVERT' else 'kept'
        sent = '- %s: %s set to %s on %s: %s. Average percentage viewed (median) %s before, %s after, %d Shorts.' % (
            now.date().isoformat(), c['rule'], c.get('new'), c['at'][:10], how, b, a, n)
        note.write_text(sent + '\n' + (note.read_text() if note.exists() else ''))
        print(line.replace('REVERT ', 'REVERTED ', 1)); out.append(rec)
    if not out: print('LEARNING LOOP %s: no self-made change is waiting for its check' % lane)
    return out


if __name__ == '__main__':
    follow_up(sys.argv[1])
