"""ONE EXPERIMENT A WEEK (studio idea A4) for Doodles, experiment 1: the HOLD BEAT, 2026-12-20.

Why: the leaving-point map (sys-doodles-leaving-map, run 50688266567, 5 Shorts, YouTube audienceWatchRatio / start value)
showed 97% still watching at 3 s, 5% at 95% of the video, and all 15 big falls at 5.3 to 9.2 s. The hold beat
(stations/build/hold.py) shows "Wait for it..." with one dot per shot to come from 4.8 to 9.6 s and pops
"THERE IT IS!" when the punchline shot starts.

Arms: systems/doodles/rules.yml hold_beat: run_parity puts builds with an odd GitHub run id in the hold-beat arm and even
ones in the plain arm. Each story's arm is written to data/doodles/storybook-history.json by daily.py write ("hold",
"run"), joined to its YouTube booking (data/doodles/yt-api-state.json) by title words (the " | Leo & Mia" tail ignored).

Metric, named: YouTube "average percentage viewed" (avgPercent) per Short, from data/analytics/doodles.json. A decision
needs MIN_EACH posted Shorts per arm with 48 hours of data; a difference under 3 points is "no clear difference".
Report only: it changes no rule.
"""

import json, re, sys, datetime
from pathlib import Path

B = Path(__file__).resolve().parents[4]
MIN_EACH = 5
NAME = 'doodles_hold_beat_odd_vs_even_run'


def words(title):
    t = re.sub(r'\|.*$', '', str(title or ''))                     # drop " | Leo & Mia"
    t = re.sub(r'[^\w\s]', ' ', t.lower())
    return tuple(w for w in t.split() if w)


def arms_by_title(log):
    out = {}
    for it in log.get('days', []):
        if 'hold' not in it or not str(it.get('run', '')).isdigit(): continue   # only builds made after the switch existed
        out[words(it.get('title'))] = 'hold beat' if it['hold'] else 'plain'
    return out


def collect(state, videos, arms, now=None):
    now = now or datetime.datetime.now(datetime.timezone.utc)
    rows = []
    for key, rec in sorted(state.get('done', {}).items()):
        if not rec.get('video'): continue
        arm = arms.get(words(rec.get('title')))
        if not arm: continue
        due = datetime.datetime.fromisoformat(str(rec.get('due', '2100-01-01T00:00:00Z')).replace('Z', '+00:00'))
        v = videos.get(rec['video'], {})
        rows.append({'post': key, 'video': rec['video'], 'arm': arm, 'posted': rec.get('due'), 'title': rec.get('title', ''),
                     'ripe': (now - due).total_seconds() >= 48 * 3600 and v.get('avgPercent') is not None,
                     'views': v.get('views'), 'avgPercent': v.get('avgPercent')})
    return rows


def summary(rows):
    out = {}
    for arm in ('hold beat', 'plain'):
        rr = [r for r in rows if r['arm'] == arm and r['ripe']]
        vals = [r['avgPercent'] for r in rr if r['avgPercent'] is not None]
        out[arm] = {'ripe': len(rr), 'booked': sum(1 for r in rows if r['arm'] == arm), 'avgPercent': round(sum(vals) / len(vals), 1) if vals else None}
    a, b = out['hold beat'], out['plain']
    if min(a['ripe'], b['ripe']) < MIN_EACH:
        v = 'NOT YET: %d and %d ripe Shorts, need %d each (posted at least 48 h ago, with analytics)' % (a['ripe'], b['ripe'], MIN_EACH)
    else:
        d = (a['avgPercent'] or 0) - (b['avgPercent'] or 0)
        v = ('hold beat WINS by %.1f points of avgPercent' % d if d >= 3 else 'plain WINS by %.1f points of avgPercent' % -d if d <= -3
             else 'NO CLEAR DIFFERENCE (%.1f points): keep the simpler one' % d)
    return {'experiment': NAME, 'metric': 'avgPercent (YouTube average percentage viewed)', 'arms': out, 'verdict': v}


def main():
    state = json.loads((B / 'data/doodles/yt-api-state.json').read_text())
    an = json.loads((B / 'data/analytics/doodles.json').read_text())
    lp = B / 'data/doodles/storybook-history.json'
    log = json.loads(lp.read_text()) if lp.is_file() else {}
    rows = collect(state, {v['id']: v for v in an.get('videos', [])}, arms_by_title(log))
    s = summary(rows); s['analytics_collected'] = an.get('collected'); s['rows'] = rows
    for r in rows: print('%-18s %-10s %-11s ripe=%-5s views=%-5s avg%%=%-5s %s' % (r['post'], r['arm'], r['video'], r['ripe'], r['views'], r['avgPercent'], r['title'][:40]))
    print('EXPERIMENT', json.dumps({k: v for k, v in s.items() if k != 'rows'}, ensure_ascii=False))
    if len(sys.argv) > 1: Path(sys.argv[1]).write_text(json.dumps(s, indent=1, ensure_ascii=False) + '\n')


if __name__ == '__main__':
    main()
