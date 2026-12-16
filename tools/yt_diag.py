"""Read-only YouTube diagnosis (2026-12-16, Doodles YouTube study): why do Doodles Shorts get 0 to 7 YouTube views while the same
videos get 100+ on Instagram? Prints channel and per-video status flags (made for kids, synthetic media, category, language,
restrictions) and YouTube Analytics (traffic source, % viewed, engaged views, shares) for Doodles, with MindLore as a comparison.
Uploads and changes nothing. Prints to the log only (the public repo gets no file)."""
import datetime, json, os, urllib.error, urllib.parse, urllib.request

CID, SEC = os.environ.get('YT_CLIENT_ID', ''), os.environ.get('YT_CLIENT_SECRET', '')
today = datetime.date.today()


def get(url, tok):
    with urllib.request.urlopen(urllib.request.Request(url, headers={'Authorization': 'Bearer ' + tok}), timeout=60) as r:
        return json.load(r)


def access(rt):
    d = urllib.parse.urlencode({'client_id': CID, 'client_secret': SEC, 'refresh_token': rt, 'grant_type': 'refresh_token'}).encode()
    return json.load(urllib.request.urlopen(urllib.request.Request('https://oauth2.googleapis.com/token', d), timeout=60))['access_token']


def report(tok, metrics, dims='', start=28, extra=None):
    q = {'ids': 'channel==MINE', 'startDate': str(today - datetime.timedelta(days=start)), 'endDate': str(today), 'metrics': metrics}
    if dims: q['dimensions'] = dims
    q.update(extra or {})
    try:
        r = get('https://youtubeanalytics.googleapis.com/v2/reports?' + urllib.parse.urlencode(q), tok)
        return [h['name'] for h in r.get('columnHeaders', [])], r.get('rows', [])
    except urllib.error.HTTPError as e:
        return ['error'], [[e.code, e.read()[:200].decode('utf8', 'replace')]]


def run(brand):
    rt = os.environ.get('YT_REFRESH_TOKEN_' + brand.upper(), '')
    if not rt: print(brand, 'no key'); return
    tok = access(rt)
    ch = get('https://www.googleapis.com/youtube/v3/channels?part=status,snippet,statistics,contentDetails,brandingSettings&mine=true', tok)['items'][0]
    print('\n=====', brand, '| subs', ch['statistics'].get('subscriberCount'), '| videos', ch['statistics'].get('videoCount'),
          '| channel status', json.dumps(ch.get('status')), '| country', ch['snippet'].get('country'), '| lang', ch['snippet'].get('defaultLanguage'))
    print('channel madeForKids', (ch.get('brandingSettings') or {}).get('channel', {}).get('madeForKids'))
    up = ch['contentDetails']['relatedPlaylists']['uploads']
    ids = [i['contentDetails']['videoId'] for i in get('https://www.googleapis.com/youtube/v3/playlistItems?part=contentDetails&maxResults=12&playlistId=' + up, tok).get('items', [])]
    vs = get('https://www.googleapis.com/youtube/v3/videos?part=snippet,status,contentDetails,statistics,topicDetails&id=' + ','.join(ids), tok).get('items', [])
    print('-- latest uploads: flags')
    for v in vs:
        s, sn, cd = v['status'], v['snippet'], v['contentDetails']
        print(v['id'], sn['publishedAt'][:16], cd['duration'], 'views', v['statistics'].get('viewCount'),
              '| cat', sn.get('categoryId'), '| lang', sn.get('defaultAudioLanguage'), sn.get('defaultLanguage'),
              '| kids', s.get('madeForKids'), s.get('selfDeclaredMadeForKids'), '| synthetic', s.get('containsSyntheticMedia'),
              '| license', s.get('license'), '| embed', s.get('embeddable'), '| region', json.dumps(cd.get('regionRestriction')),
              '| rating', json.dumps(cd.get('contentRating')), '| tags', len(sn.get('tags') or []), '|', sn['title'][:40])
    print('-- traffic sources, last 28 days')
    h, rows = report(tok, 'views,averageViewPercentage', 'insightTrafficSourceType', extra={'sort': '-views'})
    print(h); [print(r) for r in rows]
    print('-- shorts feed: viewed vs swiped (creatorContentType)')
    h, rows = report(tok, 'views,engagedViews,averageViewPercentage', 'creatorContentType')
    print(h); [print(r) for r in rows]
    print('-- per video, last 28 days')
    h, rows = report(tok, 'views,engagedViews,averageViewPercentage,averageViewDuration,shares,likes,subscribersGained', 'video', extra={'sort': '-views', 'maxResults': 25})
    print(h); [print(r) for r in rows]
    print('-- countries, last 28 days')
    h, rows = report(tok, 'views', 'country', extra={'sort': '-views', 'maxResults': 8})
    print(h); [print(r) for r in rows]


for b in ('doodles', 'mindlore'):
    try: run(b)
    except Exception as e: print(b, 'failed', str(e)[:200])
