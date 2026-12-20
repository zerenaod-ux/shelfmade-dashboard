"""ONE EXPERIMENT A WEEK (studio idea A4), first experiment: the STRONG OPEN, 2026-12-20.

The daily build makes short1 and short2. Since commit 418ec64 (2026-12-20 ~14:17 UTC) short1 has the strong open
(first picture finished, the claim in big words, the picture pops and pushes in) and short2 does not
(systems/shelfmade/rules.yml strong_open: short1). The First Viewer could not judge it (4,4 and 3,3), so real numbers decide.

Metric, named: YouTube "average percentage viewed" (avgPercent) and "engaged views / views" (engagedPct), per Short,
from data/analytics/shelfmade.json (analytics.yml, YouTube Analytics API, last 90 days). Views are shown but not used
to decide (the posting hour and day differ between arms).

How a Short is put in an arm: its booking in data/shelfmade/yt-api-state.json (ghNNN-youtube -> video id) and its review
issue #NNN, whose hidden DATA block holds the release tag (shorts-wb-<run>-short1 or -short2). Only builds from FIRST_RUN on
count. Report only: it changes nothing.

EXPERIMENT 2 (2026-12-20, same report): the HOLD BEAT (canvas_whiteboard._build_tease, a sticky note 'Stay for #N: <last
room>' at 4.5-10.5 s, paid off when the last room starts). Reason: the leaving-point map (idea A2, run 50673289568, 8 Shorts,
YouTube audienceWatchRatio normalised to the start) put 19 of 24 big drops at 4.7-11 s. Arm = the parity of the build's
GitHub run id (odd = hold beat on, rules.yml hold_beat: run_parity), so both Shorts of one build share it and the strong-open
split (short1/short2 inside a build) stays balanced across both arms. Only runs from HOLD_FIRST_RUN on count. A decision needs at least MIN_EACH posted Shorts per arm with 48 hours of data.
"""
import json, re, subprocess, sys, datetime
from pathlib import Path

B = Path(__file__).resolve().parents[4]
REPO = 'zerenaod-ux/shelfmade-dashboard'
FIRST_RUN = 50637041715   # first whiteboard build with the A/B code (2026-12-20 8:23 AM CT)
MIN_EACH = 5
NAME = 'strong_open_short1_vs_short2'
HOLD_FIRST_RUN = 50674006425   # 2026-12-20 2:10 PM CT: the first run after test build 50674006424; no earlier daily build carried the hold-beat switch


def issue_tag(num):
    r = subprocess.run(['gh', 'api', 'repos/%s/issues/%d' % (REPO, num), '--jq', '.body'], capture_output=True, text=True, timeout=60)
    m = re.search(r'<!--DATA (.*?) DATA-->', r.stdout or '', re.S)
    if not m: return None
    try: return json.loads(m.group(1)).get('tag')
    except Exception: return None


def arm_of(tag):
    m = re.match(r'shorts-wb-(\d+)-(short[12])$', str(tag or ''))
    if not m or int(m.group(1)) < FIRST_RUN: return None
    return 'strong (short1)' if m.group(2) == 'short1' else 'plain (short2)'


def hold_arm_of(tag):
    m = re.match(r'shorts-wb-(\d+)-short[12]$', str(tag or ''))
    if not m or int(m.group(1)) < HOLD_FIRST_RUN: return None
    return 'hold beat (odd run)' if int(m.group(1)) % 2 == 1 else 'no hold beat (even run)'


def collect(state, videos, tag_of=issue_tag, now=None):
    now = now or datetime.datetime.now(datetime.timezone.utc)
    rows = []
    for key, rec in sorted(state.get('done', {}).items()):
        m = re.match(r'gh(\d+)-youtube$', key)
        if not m or not rec.get('video'): continue
        tag = tag_of(int(m.group(1))); arm = arm_of(tag); hold = hold_arm_of(tag)
        if not arm and not hold: continue
        due = datetime.datetime.fromisoformat(str(rec.get('due', '2100-01-01T00:00:00Z')).replace('Z', '+00:00'))
        v = videos.get(rec['video'], {})
        rows.append({'post': key[:-8], 'video': rec['video'], 'arm': arm, 'hold': hold, 'posted': rec.get('due'), 'title': rec.get('title', ''),
                     'ripe': (now - due).total_seconds() >= 48 * 3600 and bool(v),
                     'views': v.get('views'), 'avgPercent': v.get('avgPercent'), 'engagedPct': v.get('engagedPct')})
    return rows


def _arms(rows, field, names):
    out = {}
    for arm in names:
        rr = [r for r in rows if r.get(field) == arm and r['ripe']]
        def mean(k):
            xs = [float(r[k]) for r in rr if r.get(k) is not None]
            return round(sum(xs) / len(xs), 1) if xs else None
        out[arm] = {'ripe': len(rr), 'booked': sum(1 for r in rows if r.get(field) == arm), 'avgPercent': mean('avgPercent'), 'engagedPct': mean('engagedPct')}
    return out


def hold_summary(rows):
    names = ('hold beat (odd run)', 'no hold beat (even run)')
    out = _arms(rows, 'hold', names); a, b = out[names[0]], out[names[1]]
    if min(a['ripe'], b['ripe']) < MIN_EACH:
        v = 'NOT YET: %d and %d ripe Shorts, need %d each' % (a['ripe'], b['ripe'], MIN_EACH)
    else:
        d = (a['avgPercent'] or 0) - (b['avgPercent'] or 0)
        v = ('hold beat WINS by %.1f points of avgPercent' % d if d >= 3 else 'no hold beat WINS by %.1f points' % -d if d <= -3 else
             'NO CLEAR DIFFERENCE (%.1f points): keep the simpler one (no hold beat)' % d)
    return {'experiment': 'hold_beat_odd_vs_even_run', 'metric': 'avgPercent (YouTube average percentage viewed)', 'arms': out, 'verdict': v}


def summary(rows):
    out = {}
    for arm in ('strong (short1)', 'plain (short2)'):
        rr = [r for r in rows if r['arm'] == arm and r['ripe']]
        def mean(k):
            xs = [float(r[k]) for r in rr if r.get(k) is not None]
            return round(sum(xs) / len(xs), 1) if xs else None
        out[arm] = {'ripe': len(rr), 'booked': sum(1 for r in rows if r['arm'] == arm), 'avgPercent': mean('avgPercent'), 'engagedPct': mean('engagedPct')}
    a, b = out['strong (short1)'], out['plain (short2)']
    if min(a['ripe'], b['ripe']) < MIN_EACH:
        verdict = 'NOT YET: %d and %d ripe Shorts, need %d each (posted at least 48 h ago, with analytics)' % (a['ripe'], b['ripe'], MIN_EACH)
    else:
        d = (a['avgPercent'] or 0) - (b['avgPercent'] or 0)
        verdict = ('strong open WINS by %.1f points of avgPercent' % d if d >= 3 else
                   'plain WINS by %.1f points of avgPercent' % -d if d <= -3 else 'NO CLEAR DIFFERENCE (%.1f points): keep the simpler one' % d)
    return {'experiment': NAME, 'metric': 'avgPercent (YouTube average percentage viewed); engagedPct shown', 'arms': out, 'verdict': verdict}


def main():
    state = json.loads((B / 'data/shelfmade/yt-api-state.json').read_text())
    an = json.loads((B / 'data/analytics/shelfmade.json').read_text())
    videos = {v['id']: v for v in an.get('videos', [])}
    rows = collect(state, videos)
    s = summary([r for r in rows if r['arm']]); s['hold_beat'] = hold_summary(rows); s['analytics_collected'] = an.get('collected'); s['rows'] = rows
    for r in rows: print('%-6s %-16s %-11s ripe=%-5s views=%-5s avg%%=%-5s eng%%=%-5s %s' % (r['post'], r['arm'], r['video'], r['ripe'], r['views'], r['avgPercent'], r['engagedPct'], r['title'][:40]))
    print('EXPERIMENT', json.dumps({k: v for k, v in s.items() if k != 'rows'}, ensure_ascii=False))
    if len(sys.argv) > 1: Path(sys.argv[1]).write_text(json.dumps(s, indent=1, ensure_ascii=False) + '\n')


if __name__ == '__main__':
    main()
