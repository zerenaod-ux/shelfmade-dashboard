"""YOUTUBE RULES AUDIT (2026-12-21, systems/shared/youtube_rules.py; rules in studio-private YOUTUBE-RULES.md).

Reads every video on one channel that is still SCHEDULED or uploaded in the last 14 days and checks the two settings
YouTube makes the creator responsible for:
  - AI disclosure: status.containsSyntheticMedia must be true (all six channels use AI voices and AI/3D pictures)
  - made for kids: status.selfDeclaredMadeForKids must be true on Geary Town only, false everywhere else
plus the title/description rules of youtube_rules.check(). FIX=1 repairs the two settings in place (same privacy, same
publish time, nothing else changed) and reads each one back. Titles are only reported, never changed here.
Writes data/rules/audit-<brand>.json. Env: BRAND (mindlore|shelfmade|doodles|howitticks), FIX=0|1.
Geary Town (private repo geary-town) has its own copy of the gate; its uploads always set made-for-kids ON."""
import datetime, json, os, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from systems.shared import youtube_rules as R

TOKENS = {'mindlore': ('YT_REFRESH_TOKEN_MINDLORE', 'UC0HKWwSPFOSG12--0dtp5Zw'), 'shelfmade': ('YT_REFRESH_TOKEN_SHELFMADE', 'UCI4dLh_Uz4HrNq7NOetzbxQ'),
          'doodles': ('YT_REFRESH_TOKEN_DOODLES', 'UCETrxRe0L8j8_fWRERAP-7w'), 'howitticks': ('YT_REFRESH_TOKEN_HOWITTICKS', 'UCXjX-Qu_SeFJN-oV4C2JjSQ')}
BRAND = os.environ.get('BRAND', 'mindlore'); FIX = os.environ.get('FIX', '0') == '1'


def http(url, data=None, headers=None, method=None):
    try: return urllib.request.urlopen(urllib.request.Request(url, data, headers or {}, method=method), timeout=120)
    except urllib.error.HTTPError as e: raise RuntimeError('HTTP %s %s' % (e.code, e.read(300).decode('utf-8', 'replace')))


def token():
    tok, chan = TOKENS[BRAND]
    body = urllib.parse.urlencode({'client_id': os.environ['YT_CLIENT_ID'], 'client_secret': os.environ['YT_CLIENT_SECRET'],
                                   'refresh_token': os.environ[tok], 'grant_type': 'refresh_token'}).encode()
    with http('https://oauth2.googleapis.com/token', body, {'Content-Type': 'application/x-www-form-urlencoded'}) as r:
        access = json.load(r)['access_token']
    with http('https://www.googleapis.com/youtube/v3/channels?part=id,contentDetails&mine=true', headers={'Authorization': 'Bearer ' + access}) as r:
        items = json.load(r).get('items', [])
    if [i['id'] for i in items] != [chan]: raise SystemExit('key is not %s' % BRAND)
    return access, items[0]['contentDetails']['relatedPlaylists']['uploads']


def probe(access, vid):
    """One-off: does YouTube echo containsSyntheticMedia back? PUT it ON for one video (same privacy and time), read back."""
    hdr = {'Authorization': 'Bearer ' + access}
    with http('https://www.googleapis.com/youtube/v3/videos?part=status&id=' + vid, headers=hdr) as r: st = json.load(r)['items'][0]['status']
    new = {k: st[k] for k in ('privacyStatus', 'publishAt', 'license', 'embeddable', 'publicStatsViewable', 'selfDeclaredMadeForKids') if k in st}
    new['containsSyntheticMedia'] = True
    with http('https://www.googleapis.com/youtube/v3/videos?part=status', json.dumps({'id': vid, 'status': new}).encode(),
              dict(hdr, **{'Content-Type': 'application/json'}), method='PUT') as r: print('PUT answer:', json.dumps(json.load(r).get('status')))
    with http('https://www.googleapis.com/youtube/v3/videos?part=status&id=' + vid, headers=hdr) as r: print('READ BACK:', json.dumps(json.load(r)['items'][0]['status']))


def main():
    access, uploads = token()
    if os.environ.get('PROBE'): probe(access, os.environ['PROBE']); return
    hdr = {'Authorization': 'Bearer ' + access}
    now = datetime.datetime.now(datetime.timezone.utc); since = (now - datetime.timedelta(days=14)).strftime('%Y-%m-%dT%H:%M:%SZ')
    ids, page = [], ''
    for _ in range(10):   # newest first; 500 items is far more than two weeks
        with http('https://www.googleapis.com/youtube/v3/playlistItems?part=contentDetails&maxResults=50&playlistId=%s%s' % (uploads, '&pageToken=' + page if page else ''), headers=hdr) as r:
            d = json.load(r)
        ids += [i['contentDetails']['videoId'] for i in d.get('items', [])]
        page = d.get('nextPageToken') or ''
        if not page: break
    rows = []; _shown = [False]
    for k in range(0, len(ids), 50):
        with http('https://www.googleapis.com/youtube/v3/videos?part=status,snippet&id=' + ','.join(ids[k:k + 50]), headers=hdr) as r:
            for v in json.load(r).get('items', []):
                st, sn = v['status'], v['snippet']
                if not _shown[0]: print('STATUS FIELDS YouTube returns:', json.dumps(st)); _shown[0] = True
                future = bool(st.get('publishAt')) and st['publishAt'] > now.strftime('%Y-%m-%dT%H:%M:%SZ') and st['publishAt'][:4] < '2030'
                recent = (sn.get('publishedAt') or '') >= since
                if not (future or recent): continue
                rows.append({'id': v['id'], 'title': sn.get('title'), 'privacy': st.get('privacyStatus'), 'publishAt': st.get('publishAt'),
                             'problems': R.check(BRAND, sn.get('title'), sn.get('description', ''), status=st), 'status': st})
    fixed = 0
    for row in rows:
        st = row['status']; bad = [p for p in row['problems'] if p.startswith('R1')]
        if not (FIX and bad): continue
        new = {k: st[k] for k in ('privacyStatus', 'publishAt', 'license', 'embeddable', 'publicStatsViewable') if k in st}
        new['selfDeclaredMadeForKids'] = R.KIDS.get(BRAND, False); new['containsSyntheticMedia'] = True
        with http('https://www.googleapis.com/youtube/v3/videos?part=status', json.dumps({'id': row['id'], 'status': new}).encode(),
                  dict(hdr, **{'Content-Type': 'application/json'}), method='PUT') as r: json.load(r)
        with http('https://www.googleapis.com/youtube/v3/videos?part=status&id=' + row['id'], headers=hdr) as r:
            back = json.load(r)['items'][0]['status']
        row['fixed'] = R.check(BRAND, row['title'], status=back) == [p for p in row['problems'] if not p.startswith('R1')]
        fixed += bool(row['fixed']); print('FIXED' if row['fixed'] else 'FIX FAILED', row['id'], row['title'][:50], back.get('containsSyntheticMedia'), back.get('selfDeclaredMadeForKids'))
    for row in rows: row.pop('status', None)
    bad = [r for r in rows if r['problems']]
    for r in bad: print('PROBLEM', r['id'], (r['title'] or '')[:50], '|', '; '.join(r['problems']))
    out = ROOT / ('data/rules/audit-%s.json' % BRAND); out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({'brand': BRAND, 'at': now.strftime('%Y-%m-%dT%H:%MZ'), 'checked': len(rows), 'with_problems': len(bad),
                               'fixed': fixed, 'fix_mode': FIX, 'rows': rows}, indent=1, ensure_ascii=False) + '\n')
    print('AUDIT %s: %d videos checked (scheduled or last 14 days), %d with a problem, %d fixed' % (BRAND, len(rows), len(bad), fixed))


if __name__ == '__main__':
    main()
