"""ONE EXPERIMENT A WEEK (studio idea A4) for MindLore, experiment 1: the HOLD BEAT, 2026-12-20.

Why: the leaving-point map (sys-mindlore-leaving-map, run 50684899952, 39 Shorts, YouTube audienceWatchRatio) showed 95%
still watching at 3 s, 12% at the end, and the biggest falls at 4.5 to 9 s: viewers stay through the hook and leave right
after it. The hold beat (mindlore_creative/render.py v4_hold) shows "Stay for the answer" with a bar filling toward the
answer from about 4 s to 9.5 s and pops THE ANSWER when the last line starts.

Arms: systems/mindlore/rules.yml hold_beat: run_parity puts daily builds with an odd GitHub run id in the hold-beat arm and
even ones in the plain arm. Each built Short's arm is written to data/story-learn-log-mindlore.json ("hold": true/false,
"run"), joined to its YouTube booking (data/mindlore/yt-api-state.json) by title words.

Metric, named: YouTube "average percentage viewed" (avgPercent) per Short, from data/analytics/mindlore.json. A decision
needs MIN_EACH posted Shorts per arm with 48 hours of data; a difference under 3 points is "no clear difference".
Report only: it changes no rule.
"""
import json, re, sys, datetime
from pathlib import Path

B = Path(__file__).resolve().parents[4]
MIN_EACH = 5
NAME = 'mindlore_hold_beat_odd_vs_even_run'


def words(title):
    t = re.sub(r'[^\w\s]', ' ', str(title or '').lower())
    return tuple(w for w in t.split() if w)


def arms_by_title(log):
    out = {}
    for it in log.get('items', []):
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


# EXPERIMENT 2 (2026-12-21): VIEWER TEST opener, systems/mindlore/stations/script/viewer_test.py. Arms: a Short whose learn-log
# entry has "vtest": "<effect>" is the viewer-test arm; an entry with "vtest": "" (built after the arm existed) is plain.
# One test Short per daily run, the rest of the same run plain, so both arms share the run's hold-beat setting.
# Same metric and win rule as experiment 1: avgPercent, MIN_EACH ripe Shorts per arm, a gap of 3 points.
def vtest_arms_by_title(log):
    out = {}
    for it in log.get('items', []):
        if 'vtest' not in it or not str(it.get('run', '')).isdigit(): continue
        out[words(it.get('title'))] = 'viewer test' if it['vtest'] else 'plain'
    return out


def vtest_summary(rows):
    out = {}
    for arm in ('viewer test', 'plain'):
        rr = [r for r in rows if r['arm'] == arm and r['ripe']]
        vals = [r['avgPercent'] for r in rr if r['avgPercent'] is not None]
        out[arm] = {'ripe': len(rr), 'booked': sum(1 for r in rows if r['arm'] == arm), 'avgPercent': round(sum(vals) / len(vals), 1) if vals else None}
    a, b = out['viewer test'], out['plain']
    if min(a['ripe'], b['ripe']) < MIN_EACH:
        v = 'NOT YET: %d and %d ripe Shorts, need %d each (posted at least 48 h ago, with analytics)' % (a['ripe'], b['ripe'], MIN_EACH)
    else:
        d = (a['avgPercent'] or 0) - (b['avgPercent'] or 0)
        v = ('viewer test WINS by %.1f points of avgPercent' % d if d >= 3 else 'no viewer test WINS by %.1f points of avgPercent' % -d if d <= -3
             else 'NO CLEAR DIFFERENCE (%.1f points): keep the simpler one' % d)
    return {'experiment': 'mindlore_viewer_test_first_of_run_vs_rest', 'metric': 'avgPercent (YouTube average percentage viewed)', 'arms': out, 'verdict': v}


def main():
    state = json.loads((B / 'data/mindlore/yt-api-state.json').read_text())
    an = json.loads((B / 'data/analytics/mindlore.json').read_text())
    log = json.loads((B / 'data/story-learn-log-mindlore.json').read_text()) if (B / 'data/story-learn-log-mindlore.json').is_file() else {}
    rows = collect(state, {v['id']: v for v in an.get('videos', [])}, arms_by_title(log))
    s = summary(rows); s['analytics_collected'] = an.get('collected'); s['rows'] = rows
    vrows = collect(state, {v['id']: v for v in an.get('videos', [])}, vtest_arms_by_title(log))
    s['viewer_test'] = vtest_summary(vrows); s['viewer_test']['rows'] = vrows
    print('EXPERIMENT 2', json.dumps({k: v for k, v in s['viewer_test'].items() if k != 'rows'}, ensure_ascii=False))
    for r in rows: print('%-18s %-10s %-11s ripe=%-5s views=%-5s avg%%=%-5s %s' % (r['post'], r['arm'], r['video'], r['ripe'], r['views'], r['avgPercent'], r['title'][:40]))
    print('EXPERIMENT', json.dumps({k: v for k, v in s.items() if k != 'rows'}, ensure_ascii=False))
    if len(sys.argv) > 1: Path(sys.argv[1]).write_text(json.dumps(s, indent=1, ensure_ascii=False) + '\n')


if __name__ == '__main__':
    main()
