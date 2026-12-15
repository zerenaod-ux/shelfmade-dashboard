"""Upload one Short to a channel's YouTube now, public (2026-12-15: Buffer's 1-a-day YouTube limit blocked the Doodles
storybook Short). Env: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN, YT_CHANNEL_ID, URL, TITLE, DESC."""
import json, os, tempfile, urllib.error, urllib.parse, urllib.request
from pathlib import Path


def http(url, data=None, headers=None, method=None, timeout=300):
    try: return urllib.request.urlopen(urllib.request.Request(url, data, headers or {}, method=method), timeout=timeout)
    except urllib.error.HTTPError as e: raise RuntimeError('HTTP %s %s' % (e.code, e.read(300).decode('utf-8', 'replace')))


body = urllib.parse.urlencode({'client_id': os.environ['YT_CLIENT_ID'], 'client_secret': os.environ['YT_CLIENT_SECRET'],
                               'refresh_token': os.environ['YT_REFRESH_TOKEN'], 'grant_type': 'refresh_token'}).encode()
with http('https://oauth2.googleapis.com/token', body) as r: a = json.load(r)['access_token']
with http('https://www.googleapis.com/youtube/v3/channels?part=id,snippet&mine=true', headers={'Authorization': 'Bearer ' + a}) as r:
    ch = json.load(r).get('items', [])
print('key channel:', [(c['id'], c['snippet']['title']) for c in ch])
want = os.environ.get('YT_CHANNEL_ID', '')
if want and [c['id'] for c in ch] != [want]: raise SystemExit('key is not the expected channel')
meta = {'snippet': {'title': os.environ['TITLE'][:100], 'description': os.environ['DESC'], 'categoryId': '23'},
        'status': {'privacyStatus': 'public', 'selfDeclaredMadeForKids': False, 'containsSyntheticMedia': True}}
with tempfile.TemporaryDirectory() as tmp:
    p = Path(tmp) / 'v.mp4'
    with http(os.environ['URL'], headers={'User-Agent': 'yt-short'}, timeout=600) as r, p.open('wb') as f: f.write(r.read())
    size = p.stat().st_size
    with http('https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status', json.dumps(meta).encode(),
              {'Authorization': 'Bearer ' + a, 'Content-Type': 'application/json', 'X-Upload-Content-Type': 'video/mp4',
               'X-Upload-Content-Length': str(size)}) as r: session = r.headers['Location']
    with p.open('rb') as f, http(session, f, {'Authorization': 'Bearer ' + a, 'Content-Type': 'video/mp4', 'Content-Length': str(size)}, 'PUT', 1800) as r:
        v = json.load(r)
print('UPLOADED https://youtube.com/shorts/' + v['id'], v.get('status', {}).get('privacyStatus'))
