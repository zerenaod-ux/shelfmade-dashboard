"""ONE EXPERIMENT AT A TIME for How It Ticks (studio idea A4, started 2026-12-20). REPORT ONLY.

Current experiment: NEW FIRST LINE. Five unrendered scripts got a question or mistake first line on 2026-12-20
(fridge door, spinning top, roller blind, mechanical pencil, garage door; each script keeps its old line in
'opening_lab'). The others keep the plain first line. The metric is VIEWS at 3 and 7 days after publishing (YouTube
view count, daily snapshots in data/howitticks/views-history.json). Stayed-to-watch percent is the better metric but is
readable only in YouTube Studio by hand, so it is added by hand to the report when read.
A film counts only once it is 3+ days old. With fewer than 5 films in either group the verdict is 'not enough films'.

Usage: python systems/howitticks/stations/learn/experiment.py <content-engine ht3d-cpu-queue.json> [out.json]
(scripts/ht3d, data/howitticks/views-history.json and data/howitticks/yt-api-state.json are read from this repo)."""
import datetime, json, statistics, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
MIN_FILMS = 5


def views_at(hist, days):
    pub = datetime.datetime.fromisoformat(hist['published'].replace('Z', '+00:00'))
    due = pub + datetime.timedelta(days=days)
    best = None
    for at, n in hist.get('snaps', []):
        t = datetime.datetime.fromisoformat(at.replace('Z', '+00:00'))
        if t <= due + datetime.timedelta(hours=12): best = n          # last snapshot up to half a day after the mark
    return best


def report(queue, scripts_dir, vh, done, now=None):
    now = now or datetime.datetime.now(datetime.timezone.utc)
    tag_of = {f['topic']: f['tag'] for f in queue.get('films', []) if f.get('topic') and f.get('tag')}
    rows = []
    for p in sorted(Path(scripts_dir).glob('*.json')):
        s = json.loads(p.read_text()); topic = p.stem
        group = 'new_first_line' if (s.get('opening_lab') or {}).get('new_first_line') else 'plain'
        vid = (done.get(tag_of.get(topic, '')) or {}).get('video')
        h = vh.get(vid) if vid else None
        if not h: continue
        age = (now - datetime.datetime.fromisoformat(h['published'].replace('Z', '+00:00'))).days
        rows.append({'topic': topic, 'group': group, 'video': vid, 'age_days': age,
                     'views_3d': views_at(h, 3) if age >= 3 else None, 'views_7d': views_at(h, 7) if age >= 7 else None})
    out = {'experiment': 'new first line (question or mistake) vs plain first line', 'metric': 'YouTube views at 3 and 7 days',
           'rows': rows, 'report_only': True}
    for g in ('new_first_line', 'plain'):
        v = [r['views_3d'] for r in rows if r['group'] == g and r['views_3d'] is not None]
        out[g] = {'films_3d': len(v), 'median_views_3d': statistics.median(v) if v else None}
    a, b = out['new_first_line'], out['plain']
    out['verdict'] = ('not enough films (need %d with 3-day views in each group; have %d new, %d plain)' % (MIN_FILMS, a['films_3d'], b['films_3d'])
                      if min(a['films_3d'], b['films_3d']) < MIN_FILMS else
                      ('new first line ahead' if a['median_views_3d'] > b['median_views_3d'] else 'plain first line ahead or equal'))
    return out


def main(queue_path, out=None):
    rep = report(json.loads(Path(queue_path).read_text()), ROOT / 'scripts/ht3d',
                 json.loads((ROOT / 'data/howitticks/views-history.json').read_text()),
                 json.loads((ROOT / 'data/howitticks/yt-api-state.json').read_text()).get('done', {}))
    print('EXPERIMENT', json.dumps({k: rep[k] for k in ('experiment', 'metric', 'new_first_line', 'plain', 'verdict')}))
    if out: Path(out).write_text(json.dumps(rep, indent=1) + '\n')
    return rep


if __name__ == '__main__':
    main(*sys.argv[1:3])
