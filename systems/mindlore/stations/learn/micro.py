"""MindLore sets its own share of MICRO Shorts (2026-12-28, first rule a channel sets from its own numbers; inventory row 13).

A micro Short is the 30 to 45 word, about 16 s kind (story_short.py exp 's12', test started 2026-12-10). Until today the share
was hard-coded at 3 in every 14 days and nobody read the result. Read on 2026-12-28 from data/analytics/mindlore.json
(collected 2026-12-27): 2 ripe micro Shorts, average percentage viewed 60.6 and 72.1 (median 66.3), against 14 ripe normal
about-30 s Shorts since 2026-12-09 at median 40.3. Two is under the win rule's 5, so today's verdict is NOT YET.

METRIC, named: YouTube "average percentage viewed" (avgPercent) per Short. WIN RULE (the studio's, as in adopt.py): at least
MIN_EACH ripe Shorts per arm (48 h of numbers) and a gap of GAP points or more.
  micro WINS  -> rules.yml micro_per_14_days goes up by STEP, never above HI
  micro LOSES -> down by STEP, never below LO (one stays, so the channel keeps measuring)
  else        -> NOT YET / NO CLEAR DIFFERENCE, nothing changes
One step per read, and no new step while the last one still waits for its check (systems/shared/loop.py, which puts the old
value back by itself when the whole channel's avgPercent fell 3 points or more after the step).

Usage: python systems/mindlore/stations/learn/micro.py [out.json]
"""
import datetime, json, re, statistics, sys
from pathlib import Path

B = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(B / 'systems/shared'))
import adopt, loop  # noqa: E402

MIN_EACH, GAP, STEP, LO, HI, SINCE, KEY = 5, 3.0, 2, 1, 7, '2026-12-09', 'micro_per_14_days'


def norm(t): return re.sub(r'[^a-z0-9 ]', '', str(t).lower()).strip()


def share(root=B):
    """How many micro Shorts in 14 days (story_short.py reads this). 3 when the rule is missing."""
    try:
        for l in (Path(root) / 'systems/mindlore/rules.yml').read_text().splitlines():
            m = re.match(r'^%s:\s*(\d+)' % KEY, l)
            if m: return max(0, min(HI, int(m.group(1))))
    except OSError: pass
    return 3


def arms(items, videos, now):
    by = {norm(v.get('title')): v for v in videos if v.get('title')}
    out = {'micro': [], 'normal': []}
    for it in items:
        if it.get('date', '') < SINCE or it.get('exp') == 's30': continue
        v = by.get(norm(it.get('title')))
        if not v or v.get('avgPercent') is None or not v.get('published') or v.get('privacy', 'public') != 'public': continue
        try: age = (now - loop._when(v['published'])).total_seconds() / 3600
        except Exception: continue
        if age >= loop.RIPE_H: out['micro' if it.get('exp') == 's12' else 'normal'].append(float(v['avgPercent']))
    return out


def verdict(a):
    n = {k: len(x) for k, x in a.items()}; m = {k: (round(statistics.median(x), 1) if x else None) for k, x in a.items()}
    if min(n.values()) < MIN_EACH: v = 'NOT YET: %d micro and %d normal ripe Shorts, %d needed on each side' % (n['micro'], n['normal'], MIN_EACH)
    elif m['micro'] - m['normal'] >= GAP: v = 'micro WINS'
    elif m['normal'] - m['micro'] >= GAP: v = 'micro LOSES'
    else: v = 'NO CLEAR DIFFERENCE'
    return {'experiment': 'mindlore_micro_share', 'metric': 'avgPercent median', 'n': n, 'median': m, 'verdict': v}


def run(root=B, now=None, out=None):
    root = Path(root); now = now or datetime.datetime.now(datetime.timezone.utc)
    items = loop._jl(root / 'data/mindlore/story-shorts.json', {}).get('items', [])
    vids = loop._jl(root / 'data/analytics/mindlore.json', {}).get('videos', [])
    rep = verdict(arms(items, vids, now)); cur = share(root); rep['share'] = cur
    judged = {(d.get('rule'), d.get('change_at')) for d in loop._lines(root / 'data/experiments/followups.jsonl')}
    waiting = any(c.get('lane') == 'mindlore' and c.get('rule') == KEY and (KEY, c.get('at')) not in judged
                  for c in loop._lines(root / 'data/experiments/adopted.jsonl'))
    new = cur
    if rep['verdict'] == 'micro WINS': new = min(HI, cur + STEP)
    elif rep['verdict'] == 'micro LOSES': new = max(LO, cur - STEP)
    if new != cur and waiting: rep['action'] = 'NO CHANGE: the last step still waits for its check'
    elif new != cur:
        why = '%s, avgPercent %s vs %s, n %d and %d' % (rep['verdict'], rep['median']['micro'], rep['median']['normal'], rep['n']['micro'], rep['n']['normal'])
        if adopt.set_rule(root / 'systems/mindlore/rules.yml', KEY, str(new), why) is not None:
            rec = {'at': now.strftime('%Y-%m-%dT%H:%MZ'), 'lane': 'mindlore', 'rule': KEY, 'new': str(new), 'parked': str(cur),
                   'verdict': why, 'arms': rep['n'], 'experiment': rep['experiment']}
            p = root / 'data/experiments/adopted.jsonl'; p.parent.mkdir(parents=True, exist_ok=True)
            with p.open('a') as f: f.write(json.dumps(rec) + '\n')
            rep['action'] = 'ADOPTED %s: %d -> %d' % (KEY, cur, new)
    rep.setdefault('action', 'NO CHANGE')
    print('MICRO SHARE mindlore: %s | micro %s (n %d) vs normal %s (n %d) avgPercent | share %d in 14 days | %s' % (
        rep['verdict'], rep['median']['micro'], rep['n']['micro'], rep['median']['normal'], rep['n']['normal'], share(root), rep['action']))
    if out: Path(out).write_text(json.dumps(rep, indent=1))
    return rep


if __name__ == '__main__':
    run(out=sys.argv[1] if len(sys.argv) > 1 else None)
