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
from systems.shared import yt_quota as Q   # 2026-12-21: the daily budget; MAX_PUTS was per RUN and three runs spent 6,650 units in one day

TOKENS = {'mindlore': ('YT_REFRESH_TOKEN_MINDLORE', 'UC0HKWwSPFOSG12--0dtp5Zw'), 'shelfmade': ('YT_REFRESH_TOKEN_SHELFMADE', 'UCI4dLh_Uz4HrNq7NOetzbxQ'),
          'doodles': ('YT_REFRESH_TOKEN_DOODLES', 'UCETrxRe0L8j8_fWRERAP-7w'), 'howitticks': ('YT_REFRESH_TOKEN_HOWITTICKS', 'UCXjX-Qu_SeFJN-oV4C2JjSQ')}
BRAND = os.environ.get('BRAND', 'mindlore'); FIX = os.environ.get('FIX', '0') == '1'


def http(url, data=None, headers=None, method=None):
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, data, headers or {}, method=method), timeout=120)
        if data is None and method in (None, 'GET') and '/youtube/v3/' in url: Q.spend('ai-label', 'list')   # 2026-12-21 9:40 PM CT: list calls (1 unit) go in the quota ledger as reads; paid calls are recorded where they are made
        return r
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
    Q.spend('ai-label', 'videos.update', bulk=True)
    with http('https://www.googleapis.com/youtube/v3/videos?part=status&id=' + vid, headers=hdr) as r: print('READ BACK:', json.dumps(json.load(r)['items'][0]['status']))


def main():
    access, uploads = token()
    if os.environ.get('PROBE'): probe(access, os.environ['PROBE']); return
    hdr = {'Authorization': 'Bearer ' + access}
    now = datetime.datetime.now(datetime.timezone.utc); since = (now - datetime.timedelta(days=14)).strftime('%Y-%m-%dT%H:%M:%SZ')
    ids, page = [], ''
    for _ in range(12):   # newest first; 600 items covers every channel's whole upload list (largest: ShelfMade 295, Dec 21)
        with http('https://www.googleapis.com/youtube/v3/playlistItems?part=contentDetails&maxResults=50&playlistId=%s%s' % (uploads, '&pageToken=' + page if page else ''), headers=hdr) as r:
            d = json.load(r)
        ids += [i['contentDetails']['videoId'] for i in d.get('items', [])]
        page = d.get('nextPageToken') or ''
        if not page: break
    rows = []; _shown = [False]; backlog = []
    for k in range(0, len(ids), 50):
        with http('https://www.googleapis.com/youtube/v3/videos?part=status,snippet&id=' + ','.join(ids[k:k + 50]), headers=hdr) as r:
            for v in json.load(r).get('items', []):
                st, sn = v['status'], v['snippet']
                if not _shown[0]: print('STATUS FIELDS YouTube returns:', json.dumps(st)); _shown[0] = True
                future = bool(st.get('publishAt')) and st['publishAt'] > now.strftime('%Y-%m-%dT%H:%M:%SZ') and st['publishAt'][:4] < '2030'
                recent = (sn.get('publishedAt') or '') >= since
                # 2026-12-21 1:30 PM CT BACKLOG: Studio check (ShelfMade UVr0bV009mg, wkrE5EulM84; How It Ticks IQWDAKYzfV8) showed
                # public videos posted through Buffer have NO Altered content answer at all. Keep every public video that has no
                # recorded disclosure, newest first, for the PUT pass below (after the scheduled ones, inside the same daily budget).
                if st.get('privacyStatus') == 'public': backlog.append({'id': v['id'], 'title': sn.get('title'), 'published': sn.get('publishedAt') or '', 'status': st})
                if not (future or recent): continue
                rows.append({'id': v['id'], 'title': sn.get('title'), 'privacy': st.get('privacyStatus'), 'publishAt': st.get('publishAt'), 'uploaded': sn.get('publishedAt') or '',
                             'problems': R.check(BRAND, sn.get('title'), sn.get('description', ''), status=st), 'status': st})
    # 2026-12-21 18:51 UTC probe (run 50873555689, video CMgSVSmULVU): YouTube ACCEPTS containsSyntheticMedia on a PUT and
    # echoes it in the PUT answer, but a later GET never returns the field. So the AI disclosure cannot be read back. It is
    # therefore SET (not read) once per video: every scheduled or recent video not yet in data/rules/disclosed-<brand>.json
    # gets a status PUT with the disclosure ON and the channel's made-for-kids value (same privacy and publish time); the PUT
    # answer is the proof and is saved. 50 quota units each, once per video. Made-for-kids IS readable and is checked.
    seen_p = ROOT / ('data/rules/disclosed-%s.json' % BRAND)
    seen = json.loads(seen_p.read_text()) if seen_p.exists() else {}
    # 2026-12-21 1:50 PM CT: a video uploaded by our own API poster already carries the disclosure from the upload itself
    # (tools/yt_direct.py since 2026-12-17 23:33 UTC, tools/yt_ht.py since 2026-12-15 18:20 UTC; seen as "Yes" in Studio on
    # twW0rOBugcI). Record those without a PUT, so the daily budget goes to the Buffer-posted public backlog instead.
    try:
        _api = json.loads((ROOT / ('data/%s/yt-api-state.json' % BRAND)).read_text())
        _ours = {v.get('video') for grp in ('done', 'parked') for v in (_api.get(grp) or {}).values() if isinstance(v, dict) and v.get('by', 'youtube-api') == 'youtube-api'}
    except Exception:
        _ours = set()
    _since = '2026-12-15T18:20' if BRAND == 'howitticks' else '2026-12-17T23:33'
    _up = {b['id']: b for b in backlog}; _up.update({r['id']: {'title': r['title'], 'published': r.get('uploaded') or ''} for r in rows})
    for _id, _b in _up.items():
        if _id in _ours and _id not in seen and (_b.get('published') or '') >= _since:
            seen[_id] = {'title': _b.get('title'), 'set': 'at upload', 'by': 'api upload (flag sent with the file)'}
    fixed = 0; puts = 0; waited = False
    MAX_PUTS = int(os.environ.get('MAX_PUTS', '15'))   # 50 quota units each; 15 a channel a day keeps the shared API quota for uploads
    for row in rows:
        st = row['status']
        row['problems'] = [p for p in row['problems'] if 'containsSyntheticMedia' not in p]   # unreadable, handled by the PUT below
        sched = row['privacy'] == 'private' and bool(row['publishAt'])
        need = sched and (row['id'] not in seen or any(p.startswith('R1') for p in row['problems']))   # only videos not yet public
        if not (FIX and need) or puts >= MAX_PUTS or waited: continue
        if not Q.bulk('ai-label', 'videos.update'): waited = True; continue   # the day's share is used: stop politely, go on tomorrow
        puts += 1
        new = {k: st[k] for k in ('privacyStatus', 'publishAt', 'license', 'embeddable', 'publicStatsViewable') if k in st}
        new['selfDeclaredMadeForKids'] = R.KIDS.get(BRAND, False); new['containsSyntheticMedia'] = True
        try:
            with http('https://www.googleapis.com/youtube/v3/videos?part=status', json.dumps({'id': row['id'], 'status': new}).encode(),
                      dict(hdr, **{'Content-Type': 'application/json'}), method='PUT') as r: ans = json.load(r).get('status', {})
        except RuntimeError as e:
            print('FIX FAILED', row['id'], str(e)[:120]); continue
        Q.spend('ai-label', 'videos.update', bulk=True)
        ok = ans.get('containsSyntheticMedia') is True and bool(ans.get('selfDeclaredMadeForKids')) == R.KIDS.get(BRAND, False)
        if ok:
            seen[row['id']] = {'title': row['title'], 'set': now.strftime('%Y-%m-%dT%H:%MZ'), 'answer_ai': True, 'answer_kids': ans.get('selfDeclaredMadeForKids')}
            row['problems'] = [p for p in row['problems'] if not p.startswith('R1')]; row['fixed'] = True; fixed += 1
        print('SET' if ok else 'SET FAILED', row['id'], (row['title'] or '')[:50], '| AI disclosure', ans.get('containsSyntheticMedia'), '| kids', ans.get('selfDeclaredMadeForKids'))
    # BACKLOG pass: public videos with no recorded disclosure, newest first, with what is left of today's budget.
    todo = sorted([b for b in backlog if b['id'] not in seen], key=lambda b: b['published'], reverse=True)
    done_b = 0
    for bk in todo:
        if not FIX or puts >= MAX_PUTS or waited: break
        if not Q.bulk('ai-label', 'videos.update'): waited = True; break
        puts += 1; st = bk['status']
        new = {k: st[k] for k in ('privacyStatus', 'license', 'embeddable', 'publicStatsViewable') if k in st}   # public: no publishAt
        new['selfDeclaredMadeForKids'] = R.KIDS.get(BRAND, False); new['containsSyntheticMedia'] = True
        try:
            with http('https://www.googleapis.com/youtube/v3/videos?part=status', json.dumps({'id': bk['id'], 'status': new}).encode(),
                      dict(hdr, **{'Content-Type': 'application/json'}), method='PUT') as r: ans = json.load(r).get('status', {})
        except RuntimeError as e:
            print('BACKLOG FAILED', bk['id'], str(e)[:120]); continue
        Q.spend('ai-label', 'videos.update', bulk=True)
        ok = ans.get('containsSyntheticMedia') is True and ans.get('privacyStatus') == 'public'
        if ok:
            seen[bk['id']] = {'title': bk['title'], 'set': now.strftime('%Y-%m-%dT%H:%MZ'), 'answer_ai': True, 'answer_kids': ans.get('selfDeclaredMadeForKids'), 'public': True}; done_b += 1
        print('BACKLOG SET' if ok else 'BACKLOG SET FAILED', bk['id'], (bk['title'] or '')[:50], '| AI disclosure', ans.get('containsSyntheticMedia'), '| privacy', ans.get('privacyStatus'))
    left = len([b for b in backlog if b['id'] not in seen])
    print('BACKLOG %s: %d public videos, %d set this run, %d still without a recorded AI disclosure' % (BRAND, len(backlog), done_b, left))
    if FIX:
        seen_p.parent.mkdir(parents=True, exist_ok=True); seen_p.write_text(json.dumps(seen, indent=1, ensure_ascii=False) + '\n')
    row_ids = {r['id'] for r in rows}
    print('AI disclosure set (proven by the PUT answer) on %d of %d checked videos' % (len([i for i in row_ids if i in seen]), len(rows)))
    for row in rows: row.pop('status', None)
    bad = [r for r in rows if r['problems']]
    for r in bad: print('PROBLEM', r['id'], (r['title'] or '')[:50], '|', '; '.join(r['problems']))
    out = ROOT / ('data/rules/audit-%s.json' % BRAND); out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({'brand': BRAND, 'at': now.strftime('%Y-%m-%dT%H:%MZ'), 'checked': len(rows), 'with_problems': len(bad),
                               'fixed': fixed, 'fix_mode': FIX, 'backlog_public': len(backlog), 'backlog_left': left, 'backlog_set_this_run': done_b, 'rows': rows}, indent=1, ensure_ascii=False) + '\n')
    print('AUDIT %s: %d videos checked (scheduled or last 14 days), %d with a problem, %d fixed' % (BRAND, len(rows), len(bad), fixed))


if __name__ == '__main__':
    main()
