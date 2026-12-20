"""OPENING LAB FAIR TEST reader (Doodles, 2026-12-20). REPORT ONLY: changes nothing.

Since 2026-12-20 the Opening Lab (stations/script/opening_lab.py) puts each video in an arm by a hash of its story id:
  'lab'    = the lab's picked opening line is used,
  'writer' = the writer's own line is used even though the lab picked another,
  'same'   = the lab picked the writer's line, nothing to compare (left out).
The judge's score is NOT evidence (on How It Ticks the same line scored 8 as the lab's own and 3 as the current line).

Metric, named: YouTube "average percentage viewed" (avgPercent) per Short, from data/analytics/doodles.json
(analytics.yml, YouTube Analytics API). Views are shown but not used to decide (hour and day differ).
Join: data/doodles/yt-api-state.json done[ghNNN-dd-youtube].video -> review issue #NNN hidden DATA tag
(doodles-sb-<id>) -> that release's story.json -> opening_lab.arm. A verdict needs MIN_EACH Shorts per arm with 48 h of data.
Usage: python systems/doodles/stations/learn/opening_ab.py   (needs gh)"""
import json, re, subprocess, datetime, statistics
from pathlib import Path

B = Path(__file__).resolve().parents[4]
REPO = 'zerenaod-ux/shelfmade-dashboard'
MIN_EACH = 5


def gh(*a):
    return subprocess.run(('gh',) + a, capture_output=True, text=True, timeout=90).stdout


def tag_of_issue(num):
    m = re.search(r'<!--DATA (.*?) DATA-->', gh('api', 'repos/%s/issues/%d' % (REPO, num), '--jq', '.body') or '', re.S)
    try: return json.loads(m.group(1)).get('tag') if m else None
    except Exception: return None


def arm_of_tag(tag):
    try:
        s = json.loads(gh('release', 'download', tag, '-R', REPO, '-p', 'story.json', '-O', '-') or '{}')
    except Exception: return None
    lab = s.get('opening_lab') or {}
    return lab.get('arm')


def collect(done, videos, tag_of=tag_of_issue, arm_of=arm_of_tag, now=None):
    now = now or datetime.datetime.now(datetime.timezone.utc)
    by_id = {v['id']: v for v in videos}
    rows = []
    for key, rec in done.items():
        m = re.match(r'gh(\d+)-dd-youtube$', key)
        if not m or rec.get('video') not in by_id: continue
        v = by_id[rec['video']]
        pub = datetime.datetime.fromisoformat(v['published'].replace('Z', '+00:00'))
        if (now - pub).total_seconds() < 48 * 3600: continue
        arm = arm_of(tag_of(int(m.group(1))) or '')
        if arm in ('lab', 'writer'): rows.append({'arm': arm, 'video': v['id'], 'avgPercent': v.get('avgPercent'), 'views': v.get('views'), 'title': v.get('title')})
    return rows


def verdict(rows):
    out = {}
    for arm in ('lab', 'writer'):
        xs = [r['avgPercent'] for r in rows if r['arm'] == arm and r.get('avgPercent') is not None]
        out[arm] = {'n': len(xs), 'avgPercent_mean': round(statistics.mean(xs), 1) if xs else None}
    ok = all(out[a]['n'] >= MIN_EACH for a in out)
    out['decision'] = ('lab line wins' if out['lab']['avgPercent_mean'] > out['writer']['avgPercent_mean'] else 'writer line wins or ties') if ok else \
        'not yet: need %d per arm with 48 h of data (lab %d, writer %d)' % (MIN_EACH, out['lab']['n'], out['writer']['n'])
    return out


if __name__ == '__main__':
    done = json.loads((B / 'data/doodles/yt-api-state.json').read_text()).get('done', {})
    vids = json.loads((B / 'data/analytics/doodles.json').read_text()).get('videos', [])
    rows = collect(done, vids)
    for r in rows: print(r['arm'], '|', r['avgPercent'], '% avg viewed |', r['views'], 'views |', r['title'])
    print('OPENING A/B', json.dumps(verdict(rows)))
