"""HOOKS COMPARISON (How It Ticks, 2026-12-20). On 2026-12-20 the first line of 6 unrendered scripts was rewritten
(script field `hook_rewrite`, old line kept) because the leaving-point map showed viewers leaving in the hook (gate arm
12%, power window 10%). This reads, for every posted 3D Short at least 48 hours old, YouTube's averageViewPercentage
(metric: average percent of the Short watched) and compares Shorts with a rewritten hook against those without.
Verdict only when at least MIN_RIPE rewritten Shorts are ripe; until then it says how many are waiting. Report only.
  python systems/howitticks/stations/learn/hooks_compare.py films.json out.json   (films.json as the leave map's)"""
import datetime, json, statistics, sys, urllib.parse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from leave_map import http_json, token

MIN_RIPE = 3
RIPE_HOURS = 48


def avg_view_pct(access, video, start='2026-12-01'):
    p = {'ids': 'channel==MINE', 'startDate': start, 'endDate': str(datetime.date.today()), 'metrics': 'averageViewPercentage,views',
         'filters': 'video==' + video}
    r = http_json('https://youtubeanalytics.googleapis.com/v2/reports?' + urllib.parse.urlencode(p), headers={'Authorization': 'Bearer ' + access})
    rows = r.get('rows') or []
    return (rows[0][0], rows[0][1]) if rows else (None, 0)


def verdict(rows):
    new = [r['pct'] for r in rows if r['rewritten'] and r['pct'] is not None and r['ripe']]
    old = [r['pct'] for r in rows if not r['rewritten'] and r['pct'] is not None and r['ripe']]
    out = {'ripe_rewritten': len(new), 'ripe_old': len(old), 'needed': MIN_RIPE}
    if len(new) < MIN_RIPE or len(old) < MIN_RIPE:
        out['verdict'] = 'not yet: %d of %d rewritten-hook Shorts are 48 h old' % (len(new), MIN_RIPE); return out
    a, b = statistics.median(new), statistics.median(old)
    out.update(median_rewritten=round(a, 1), median_old=round(b, 1), diff=round(a - b, 1),
               verdict=('rewritten hooks hold better' if a - b >= 3 else 'rewritten hooks hold worse' if b - a >= 3 else 'no clear difference (under 3 points)'))
    return out


def main(films_json, out):
    films = json.loads(Path(films_json).read_text()); access = token()[0]; rows = []
    now = datetime.datetime.now(datetime.timezone.utc)
    state = json.loads(Path('data/howitticks/yt-api-state.json').read_text()).get('done', {})
    for f in films:
        s = json.loads(Path(f['script']).read_text()); v = state.get(f['tag'], {})
        when = v.get('due') or v.get('publish_at') or v.get('at') or ''
        try: ripe = (now - datetime.datetime.fromisoformat(when.replace('Z', '+00:00'))).total_seconds() > RIPE_HOURS * 3600
        except Exception: ripe = False
        pct, views = avg_view_pct(access, f['video'])
        rows.append({'tag': f['tag'], 'video': f['video'], 'rewritten': bool(s.get('hook_rewrite')), 'ripe': ripe, 'pct': pct, 'views': views})
    res = {'read_at': now.strftime('%Y-%m-%dT%H:%MZ'), 'metric': 'averageViewPercentage', 'films': rows, **verdict(rows)}
    Path(out).parent.mkdir(parents=True, exist_ok=True); Path(out).write_text(json.dumps(res, indent=1))
    print('HOOKS', json.dumps({k: v for k, v in res.items() if k != 'films'}))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
