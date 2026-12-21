"""How It Ticks per-video stats for a format review (added 2026-12-21 for the 10-day test read-out).
Prints one JSON line per channel video: views, average view duration (s), average percent viewed, likes,
subscribers gained (YouTube Analytics, since 2026-11-01) and the video length (Data API). Read only: changes nothing."""
import json, os, re, sys, datetime, urllib.parse
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'systems', 'howitticks', 'stations', 'learn'))
from leave_map import http_json, token


def secs(iso):
    m = re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', iso or '')
    return sum(int(x or 0) * k for x, k in zip(m.groups(), (3600, 60, 1))) if m else None


def main():
    access, _ = token(); hdr = {'Authorization': 'Bearer ' + access}
    ids = list(json.load(open('data/howitticks/views-history.json')))
    meta = {}
    for i in range(0, len(ids), 50):
        r = http_json('https://www.googleapis.com/youtube/v3/videos?part=contentDetails,snippet,statistics&id=' + ','.join(ids[i:i + 50]), headers=hdr)
        for it in r.get('items', []):
            meta[it['id']] = {'title': it['snippet']['title'], 'published': it['snippet']['publishedAt'], 'seconds': secs(it['contentDetails']['duration']),
                              'views_now': int(it['statistics'].get('viewCount', 0)), 'likes_now': int(it['statistics'].get('likeCount', 0))}
    p = {'ids': 'channel==MINE', 'startDate': '2026-11-01', 'endDate': str(datetime.date.today()), 'dimensions': 'video',
         'metrics': 'views,averageViewDuration,averageViewPercentage,likes,subscribersGained', 'filters': 'video==' + ','.join(ids), 'maxResults': 200}
    r = http_json('https://youtubeanalytics.googleapis.com/v2/reports?' + urllib.parse.urlencode(p), headers=hdr)
    cols = [h['name'] for h in r.get('columnHeaders', [])]
    for row in r.get('rows', []):
        d = dict(zip(cols, row)); meta.setdefault(d['video'], {}).update(d)
    for vid, m in sorted(meta.items(), key=lambda x: x[1].get('published', '')):
        print('HTSTAT ' + json.dumps(dict(m, id=vid), ensure_ascii=False))


if __name__ == '__main__':
    main()
