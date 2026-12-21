"""WEEKLY TESTS ADOPT THE WINNER BY THEMSELVES (owner: "good idea", 2026-12-21 12:46 PM CT; studio-private PLATFORM.md).

Each lane's weekly test (systems/<lane>/stations/learn/experiment.py) prints a verdict. Until 2026-12-21 a person had to switch
the default. Now, after each read, this module checks the verdict against the lane's WIN RULE and, when it is met, sets the
lane's rules.yml switch itself, logs the date and numbers, and keeps the loser written down (parked) so it can be picked back up.

WIN RULE (same for the three lanes, already in their experiment code): at least 5 ripe Shorts per arm (posted 48 h or more
before the analytics were read) and a gap of 3 or more points of YouTube average percentage viewed (avgPercent).
Below that the verdict is NOT YET or NO CLEAR DIFFERENCE and nothing changes.
How It Ticks is NOT automatic: its test reads views, not stayed-to-watch, and it changes scripts, not a switch (see its handbook).

Usage (the experiment workflows run it right after the read):
  python systems/shared/adopt.py <lane> out/experiment.json      -> prints ADOPTED ... or NO CHANGE ..., edits rules.yml, logs
"""
import datetime, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOG = ROOT / 'data/experiments/adopted.jsonl'

# lane -> list of (where the verdict is in experiment.json, rules key, {verdict start: new value})
TABLE = {
    'shelfmade': [(('verdict',), 'strong_open', {'strong open WINS': 'on', 'plain WINS': 'off'}),
                  (('hold_beat', 'verdict'), 'hold_beat', {'hold beat WINS': 'on', 'no hold beat WINS': 'off'})],
    'mindlore': [(('verdict',), 'hold_beat', {'hold beat WINS': 'on', 'plain WINS': 'off'}),
                 # 2026-12-21 viewer-test opener: a win keeps one test Short per run (first_of_run), a loss switches it off
                 (('viewer_test', 'verdict'), 'viewer_test', {'viewer test WINS': 'first_of_run', 'no viewer test WINS': 'off'})],
    'doodles': [(('verdict',), 'hold_beat', {'hold beat WINS': 'on', 'plain WINS': 'off'})],
}


def dig(d, path):
    for k in path:
        d = d.get(k) if isinstance(d, dict) else None
    return d


def set_rule(rules_path, key, value, why):
    """Change 'key: old  # comment' to 'key: value  # ADOPTED <date>: why (was old). <comment>'. Returns old value or None."""
    lines = rules_path.read_text().splitlines(); old = None
    for i, l in enumerate(lines):
        m = re.match(r'^(%s:\s*)([^#\s][^#]*?)(\s*)(#.*)?$' % re.escape(key), l)
        if m:
            old = m.group(2).strip()
            if old == value: return None
            note = '# ADOPTED %s by the weekly test: %s (was %s, parked).' % (datetime.date.today().isoformat(), why, old)
            rest = (' ' + m.group(4)[1:].strip()) if m.group(4) else ''
            lines[i] = '%s%s  %s%s' % (m.group(1), value, note, rest)
            break
    if old is None: return None
    rules_path.write_text('\n'.join(lines) + '\n')
    return old


def adopt(lane, report_path):
    rep = json.loads(Path(report_path).read_text()); changes = []
    for path, key, wins in TABLE.get(lane, []):
        v = str(dig(rep, path) or '')
        new = next((val for start, val in wins.items() if v.startswith(start)), None)
        if not new:
            print('NO CHANGE %s %s: %s' % (lane, key, v[:120])); continue
        old = set_rule(ROOT / 'systems' / lane / 'rules.yml', key, new, v[:90])
        if old is None:
            print('NO CHANGE %s %s: already %s' % (lane, key, new)); continue
        rec = {'at': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'), 'lane': lane, 'rule': key,
               'new': new, 'parked': old, 'verdict': v, 'arms': dig(rep, path[:-1] + ('arms',)) if len(path) > 1 else rep.get('arms'),
               'experiment': rep.get('experiment')}
        LOG.parent.mkdir(parents=True, exist_ok=True)
        with LOG.open('a') as f: f.write(json.dumps(rec, ensure_ascii=False) + '\n')
        changes.append(rec); print('ADOPTED %s %s: %s -> %s (%s)' % (lane, key, old, new, v[:90]))
    return changes


if __name__ == '__main__':
    adopt(sys.argv[1], sys.argv[2])
