"""How It Ticks YouTube through the YouTube API (owner 2026-12-15: Buffer allows this YouTube channel only 1 post a day).
Uses the Google app keys (YT_CLIENT_ID, YT_CLIENT_SECRET) and the How It Ticks key YT_REFRESH_TOKEN_HOWITTICKS; every run
first checks the key belongs to How It Ticks (UCXjX-Qu_SeFJN-oV4C2JjSQ). State: data/howitticks/yt-api-state.json.
  HT_NOW='tag|title;...'      upload public right now
Videos come from content-engine data/scenes/videos.json (the same file the review app plays)."""
import json, os, sys, tempfile, urllib.error, urllib.parse, urllib.request
from pathlib import Path

CHANNEL = 'UCXjX-Qu_SeFJN-oV4C2JjSQ'
STATE = Path('data/howitticks/yt-api-state.json')
RAW = 'https://raw.githubusercontent.com/zerenaod-ux/content-engine/main/'
DESC = '\n\n#howitticks #explained #science #howthingswork #Shorts'


def http(url, data=None, headers=None, method=None, timeout=300):
    try: return urllib.request.urlopen(urllib.request.Request(url, data, headers or {}, method=method), timeout=timeout)
    except urllib.error.HTTPError as e: raise RuntimeError('HTTP %s %s' % (e.code, e.read(300).decode('utf-8', 'replace')))


def token():
    body = urllib.parse.urlencode({'client_id': os.environ['YT_CLIENT_ID'], 'client_secret': os.environ['YT_CLIENT_SECRET'],
                                   'refresh_token': os.environ['YT_REFRESH_TOKEN_HOWITTICKS'], 'grant_type': 'refresh_token'}).encode()
    with http('https://oauth2.googleapis.com/token', body) as r: a = json.load(r)['access_token']
    with http('https://www.googleapis.com/youtube/v3/channels?part=id&mine=true', headers={'Authorization': 'Bearer ' + a}) as r:
        if [i['id'] for i in json.load(r).get('items', [])] != [CHANNEL]: raise SystemExit('key is not How It Ticks')
    return a


def upload(access, url, title, publish_at=None):
    status = {'privacyStatus': 'private', 'publishAt': publish_at} if publish_at else {'privacyStatus': 'public'}
    meta = {'snippet': {'title': title[:100], 'description': title + DESC, 'categoryId': '27', 'defaultLanguage': 'en'},
            'status': {**status, 'selfDeclaredMadeForKids': False, 'containsSyntheticMedia': True}}
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'v.mp4'
        with http(url, headers={'User-Agent': 'ht-yt'}, timeout=600) as r, p.open('wb') as f: f.write(r.read())
        size = p.stat().st_size
        with http('https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status', json.dumps(meta).encode(),
                  {'Authorization': 'Bearer ' + access, 'Content-Type': 'application/json', 'X-Upload-Content-Type': 'video/mp4',
                   'X-Upload-Content-Length': str(size)}) as r: session = r.headers['Location']
        with p.open('rb') as f, http(session, f, {'Authorization': 'Bearer ' + access, 'Content-Type': 'video/mp4', 'Content-Length': str(size)}, 'PUT', 1800) as r:
            return json.load(r)


def main():
    state = json.loads(STATE.read_text()) if STATE.is_file() else {'done': {}}
    vids = {v['tag']: v for v in json.load(http(RAW + 'data/scenes/videos.json', headers={'User-Agent': 'ht-yt'}))}
    access = token()
    for pair in [x for x in os.environ.get('HT_NOW', '').split(';') if '|' in x]:
        tag, title = pair.split('|', 1)
        if tag in state['done']: print('already on YouTube:', tag); continue
        res = upload(access, vids[tag]['video'], title)
        state['done'][tag] = {'video': res.get('id'), 'public': 'now', 'by': 'youtube-api'}
        STATE.parent.mkdir(parents=True, exist_ok=True); STATE.write_text(json.dumps(state, indent=1) + '\n')
        print('UP NOW', tag, 'https://youtube.com/shorts/' + str(res.get('id')))


if __name__ == '__main__':
    main()
