"""LEAVING-POINT MAP for ShelfMade (studio idea A2, Learn station, built 2026-12-20 2:30 PM CT).

Where do viewers leave a ShelfMade Short? For every Short of the last 30 days with enough views, this reads YouTube's
retention curve (YouTube Analytics: audienceWatchRatio by elapsedVideoTimeRatio, 100 points) and finds:
  kept_3s   share of viewers still watching at 3 s (the opening; the strong-open test and the Opening Lab aim here)
  kept_end  share still watching at 95 % of the video
  drops     the 3 biggest falls in the curve after 3 s, in seconds, with how many viewers left there
and across all Shorts: the median kept_3s and kept_end, and where the falls cluster (opening / early / middle / end).
Metric: YouTube audienceWatchRatio, divided by its value at the start (1.0 = everyone who started; the raw ratio goes above
1.0 on Shorts because the loop replays the start). REPORT ONLY: it changes no rule.
Result: its OWN branch sys-shelfmade-leaving-map (leaving-map.json, leaving-map.txt). Not known yet (2026-12-20): whether
the curve is filled for Shorts this young; YouTube needs some views before it returns rows, so young Shorts are skipped.
Usage: python leaving_map.py OUT_JSON   (needs YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN_<BRAND>; LM_BRAND picks the brand, default shelfmade.
2026-12-20: shared with MindLore, see .github/workflows/sys-mindlore-leaving-map.yml)"""
import json, os, re, sys, statistics, datetime, urllib.request, urllib.parse

MIN_VIEWS = 30            # below this the curve is noise (one viewer moves it by several percent)


def at(curve, x):
    """Watch ratio at elapsed share x (0..1), from a list of (share, ratio) sorted by share."""
    if not curve: return None
    best = min(curve, key=lambda p: abs(p[0] - x))
    return best[1]


def analyse(curve, duration):
    """curve: [(elapsed share 0..1, audience watch ratio)], duration in seconds. Pure, tested."""
    curve = sorted((float(a), float(b)) for a, b in curve)
    if len(curve) < 5 or not duration: return None
    # 2026-12-20 first live run 50673040260: audienceWatchRatio goes above 1.0 on Shorts (the loop replays the start;
    # one Short read 300 % at 3 s). So every point is divided by the ratio at the very start: 1.0 = all who started.
    start = curve[0][1] or max(b for _, b in curve) or 1.0
    curve = [(a, b / start) for a, b in curve]
    x3 = min(1.0, 3.0 / duration)
    falls = []
    for (a0, r0), (a1, r1) in zip(curve, curve[1:]):
        if a1 * duration <= 3.0: continue                         # the opening is kept_3s, not a drop
        if r0 - r1 > 0: falls.append((round(a1 * duration, 1), round(r0 - r1, 3)))
    falls.sort(key=lambda f: -f[1])
    return {'kept_3s': round(at(curve, x3), 3), 'kept_end': round(at(curve, 0.95), 3),
            'drops': [{'second': s, 'left': d} for s, d in falls[:3]]}


def zone(sec, duration):
    f = sec / duration if duration else 0
    return 'opening' if sec <= 5 else 'early' if f < 0.35 else 'middle' if f < 0.75 else 'end'


def summary(rows):
    ok = [r for r in rows if r.get('map')]
    if not ok: return {'shorts': 0}
    z = {}
    for r in ok:
        for d in r['map']['drops']: z[zone(d['second'], r['duration'])] = z.get(zone(d['second'], r['duration']), 0) + 1
    return {'shorts': len(ok), 'median_kept_3s': round(statistics.median(r['map']['kept_3s'] for r in ok), 3),
            'median_kept_end': round(statistics.median(r['map']['kept_end'] for r in ok), 3), 'drops_by_zone': z}


def iso_seconds(d):
    m = re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', d or '')
    return sum(int(x or 0) * k for x, k in zip(m.groups(), (3600, 60, 1))) if m else 0


def main(out):
    d = urllib.parse.urlencode({'client_id': os.environ['YT_CLIENT_ID'], 'client_secret': os.environ['YT_CLIENT_SECRET'],
                                'refresh_token': os.environ['YT_REFRESH_TOKEN_' + os.environ.get('LM_BRAND', 'shelfmade').upper()], 'grant_type': 'refresh_token'}).encode()
    tok = json.load(urllib.request.urlopen(urllib.request.Request('https://oauth2.googleapis.com/token', d), timeout=60))['access_token']
    H = {'Authorization': 'Bearer ' + tok}; today = datetime.date.today()
    def get(url, p): return json.load(urllib.request.urlopen(urllib.request.Request(url + '?' + urllib.parse.urlencode(p), headers=H), timeout=60))
    A = 'https://youtubeanalytics.googleapis.com/v2/reports'; base = {'ids': 'channel==MINE', 'startDate': str(today - datetime.timedelta(days=30)), 'endDate': str(today)}
    vids = get(A, dict(base, metrics='views,averageViewPercentage', dimensions='video', sort='-views', maxResults=50)).get('rows', [])
    vids = [v for v in vids if v[1] >= MIN_VIEWS]
    info = {}
    for k in range(0, len(vids), 50):
        ids = ','.join(v[0] for v in vids[k:k + 50])
        if ids:
            for it in get('https://www.googleapis.com/youtube/v3/videos', {'part': 'snippet,contentDetails', 'id': ids}).get('items', []):
                info[it['id']] = (it['snippet']['title'], iso_seconds(it['contentDetails']['duration']))
    rows = []
    for vid, views, avp in vids:
        title, dur = info.get(vid, ('?', 0))
        if not dur or dur > 180: continue                          # Shorts only
        try:
            c = get(A, dict(base, metrics='audienceWatchRatio', dimensions='elapsedVideoTimeRatio', filters='video==' + vid)).get('rows', [])
        except Exception as e:
            c = []; print('no curve for', vid, str(e)[:80])
        rows.append({'video': vid, 'title': title, 'views': views, 'avg_view_pct': avp, 'duration': dur, 'map': analyse(c, dur)})
    rep = {'read_at': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'), 'metric': 'YouTube audienceWatchRatio',
           'min_views': MIN_VIEWS, 'summary': summary(rows), 'shorts': rows}
    open(out, 'w').write(json.dumps(rep, indent=1, ensure_ascii=False) + '\n')
    s = rep['summary']
    print(os.environ.get('LM_BRAND', 'shelfmade').upper() + ' LEAVING MAP | read', rep['read_at'], '| Shorts with a curve:', s.get('shorts', 0))
    if s.get('shorts'):
        print('  median still watching at 3 s: %d%% | at 95%% of the video: %d%%' % (s['median_kept_3s'] * 100, s['median_kept_end'] * 100))
        print('  where the biggest falls are:', ', '.join('%s %d' % kv for kv in sorted(s['drops_by_zone'].items(), key=lambda kv: -kv[1])))
    for r in rows:
        m = r['map']
        if m: print('  %s %d views | 3 s %d%% | end %d%% | falls at %s | %s' % (r['video'], r['views'], m['kept_3s'] * 100, m['kept_end'] * 100,
                                                                         ', '.join('%ss (-%d%%)' % (x['second'], x['left'] * 100) for x in m['drops']), r['title'][:50]))
        else: print('  %s %d views | no curve yet | %s' % (r['video'], r['views'], r['title'][:50]))
    return rep


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'leaving-map.json')
