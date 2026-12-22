"""GitHub side: uploads APPROVED MindLore full videos to YouTube (@mindloredaily), scheduled for 18:00 America/Chicago on the next free day.
Reads publish/approved-mlfull.json, remembers uploads in publish/state-mlfull.json (never uploads twice). One upload per run.
Secrets (env): YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN. DRY-RUN unless PUBLISH_LIVE=1."""
import json, os, re, subprocess, sys, tempfile, zipfile, datetime, urllib.request, urllib.parse, urllib.error
from pathlib import Path
from zoneinfo import ZoneInfo

B = Path(__file__).resolve().parent
REPO = os.environ.get('GITHUB_REPOSITORY', 'zerenaod-ux/shelfmade-dashboard')
KIND = os.environ.get('YT_KIND', 'mlfull')   # mlfull = MindLore, shfull = ShelfMade
CHANNEL = {'mlfull': 'UC0HKWwSPFOSG12--0dtp5Zw', 'shfull': 'UCI4dLh_Uz4HrNq7NOetzbxQ'}.get(KIND) or os.environ.get('YT_CHANNEL_ID', '')   # ddfull = AnimationDoodles: id comes from the repo variable YT_CHANNEL_DOODLES
LIVE = os.environ.get('PUBLISH_LIVE') == '1'
STATE = B / 'publish' / ('state-%s.json' % KIND)
TZ = ZoneInfo('America/Chicago')


def load(p, d):
    try:
        return json.loads(Path(p).read_text())
    except (OSError, ValueError):
        return d


def quota(job, method, n=1):
    """2026-12-21 quota ledger (systems/shared/yt_quota.py): record a paid call of a POSTING job. Never refuses, never raises."""
    try:
        from systems.shared import yt_quota; yt_quota.spend(job, method, n)
    except Exception as e:
        print('   quota ledger skipped:', str(e)[:100])


def http(url, data=None, headers=None, method=None):
    req = urllib.request.Request(url, data, headers or {}, method=method)
    try:
        r = urllib.request.urlopen(req, timeout=300)
        if data is None and method in (None, 'GET') and '/youtube/v3/' in url:   # 2026-12-21 9:40 PM CT: list calls (1 unit) go in the ledger as reads
            try:
                from systems.shared import yt_quota; yt_quota.seen('reads-' + Path(sys.argv[0] or 'job').stem, url, method, False, reads_only=True)
            except Exception: pass
        return r
    except urllib.error.HTTPError as e:
        try:   # 2026-12-22: a call YouTube refuses is charged too (at least 1 unit); it goes in the ledger, never stops the post
            from systems.shared import yt_quota; yt_quota.failed(Path(sys.argv[0] or 'job').stem.replace('_', '-'), url, method, data is not None)
        except Exception: pass
        raise RuntimeError('HTTP %s %s' % (e.code, e.read(300).decode('utf-8', 'replace')))


def token():
    body = urllib.parse.urlencode({'client_id': os.environ['YT_CLIENT_ID'], 'client_secret': os.environ['YT_CLIENT_SECRET'],
                                   'refresh_token': os.environ['YT_REFRESH_TOKEN'], 'grant_type': 'refresh_token'}).encode()
    with http('https://oauth2.googleapis.com/token', body, {'Content-Type': 'application/x-www-form-urlencoded'}) as r:
        return json.load(r)['access_token']


def taken_days(access):
    """Days (Chicago) that already hold a scheduled or just-published full upload on the channel."""
    h = {'Authorization': 'Bearer ' + access}
    with http('https://www.googleapis.com/youtube/v3/channels?part=id&mine=true', headers=h) as r:
        ids = [i['id'] for i in json.load(r).get('items', [])]
    if ids != [CHANNEL]:
        raise RuntimeError('Token is not for the expected %s channel: %s' % (KIND, ids))
    pl = 'UU' + CHANNEL[2:]
    with http('https://www.googleapis.com/youtube/v3/playlistItems?part=contentDetails&maxResults=50&playlistId=' + pl, headers=h) as r:
        vids = [i['contentDetails']['videoId'] for i in json.load(r).get('items', [])]
    if KIND == 'mlfull':
        reserved = load(B / 'publish' / 'mindlore-private-schedule.json', {}).get('videos', [])
        vids = list(dict.fromkeys(vids + [r['id'] for r in reserved if r.get('state') in ('scheduled_verified', 'already_scheduled')]))
    days = set()
    for offset in range(0,len(vids),50):
        with http('https://www.googleapis.com/youtube/v3/videos?part=status,snippet,contentDetails&id=' + ','.join(vids[offset:offset+50]), headers=h) as r:
            for v in json.load(r).get('items', []):
                pa = v.get('status', {}).get('publishAt')
                if not pa and v.get('status', {}).get('privacyStatus') == 'public':   # a full video already live holds its day too (2026-11-11: two fulls went out on one day)
                    duration = v['contentDetails'].get('duration'); m = re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', duration) if duration else None; h_, m_, s_ = (0,0,0) if not m else [int(x or 0) for x in m.groups()]
                    if h_ * 3600 + m_ * 60 + s_ >= 120:
                        pa = v['snippet']['publishedAt']
                if pa:
                    days.add(datetime.datetime.fromisoformat(pa.replace('Z', '+00:00')).astimezone(TZ).date())
    return days


def next_slot(taken):
    from full_release_slots import next_release
    return next_release(taken,KIND)


def upload(access, path, title, desc, publish_at):
    size = Path(path).stat().st_size
    meta = {'snippet': {'title': title, 'description': desc, 'categoryId': '27'},
            'status': {'privacyStatus': 'private', 'publishAt': publish_at, 'selfDeclaredMadeForKids': False}}
    with http('https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status', json.dumps(meta).encode(),
              {'Authorization': 'Bearer ' + access, 'Content-Type': 'application/json', 'X-Upload-Content-Type': 'video/mp4',
               'X-Upload-Content-Length': str(size)}) as r:
        session = r.headers['Location']
    with Path(path).open('rb') as f:
        with http(session, f, {'Authorization': 'Bearer ' + access, 'Content-Type': 'video/mp4', 'Content-Length': str(size)}, 'PUT') as r:
            _res = json.load(r)
    try:   # 2026-12-21 quota ledger (systems/shared/yt_quota.py): posting is recorded, never refused
        from systems.shared import yt_quota; yt_quota.spend('full-videos', 'videos.insert')
    except Exception: pass
    return _res


def main():
    items = load(B / 'publish' / ('approved-%s.json' % KIND), {'items': []})['items']
    state = load(STATE, {'done': {}})
    todo = [i for i in items if i['id'] not in state['done']]
    try:
        import guard
        if guard.killed(KIND):
            print('KILL SWITCH is ON for %s: no new uploads.' % KIND); return
        if guard.room_today(KIND, state.get('done')) <= 0:
            print('DAILY CAP reached for %s: no new uploads today.' % KIND); return
    except Exception as _e:
        print('guard skipped:', str(_e)[:80])
    # duplicate guard: the same title is never uploaded twice (a script built again must not go live again)
    _norm = lambda t: ' '.join(str(t or '').lower().split())
    _have = {_norm(i['title']) for i in items if i['id'] in state['done']}
    _keep = []
    for i in todo:
        if _norm(i['title']) in _have:
            state['done'][i['id']] = {'video': None, 'at': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'skipped': 'duplicate title: %s' % i['title']}
            print('SKIPPED duplicate:', i['title'])
        else:
            _have.add(_norm(i['title'])); _keep.append(i)
    if len(_keep) != len(todo):
        STATE.write_text(json.dumps(state, indent=1))
    todo = _keep
    print('%s: approved full videos waiting: %d' % ('LIVE' if LIVE else 'DRY-RUN', len(todo)))
    if not todo or not os.environ.get('YT_REFRESH_TOKEN'):
        if todo:
            print('No YT_REFRESH_TOKEN secret.')
        return
    access = token()
    taken = taken_days(access) | {datetime.date.fromisoformat(v['day']) for v in state['done'].values() if v.get('day')}
    item = todo[0]
    day, when = next_slot(taken)
    _now_id = os.environ.get('YT_PUBLISH_NOW_ID', '')   # owner 2026-11-23: this one long video goes out today (about 15 min from now)
    if _now_id and any(i['id'] == _now_id for i in todo):
        item = [i for i in todo if i['id'] == _now_id][0]
        _t = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=15)
        day, when = _t.astimezone(TZ).date(), _t.strftime('%Y-%m-%dT%H:%M:%S.000Z')
    print('next:', item['title'], '->', when)
    if not LIVE:
        return
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(['gh', 'release', 'download', item['tag'], '--repo', REPO, '--pattern', item['zip'], '--dir', tmp], check=True, timeout=900)
        z = Path(tmp) / item['zip']
        with zipfile.ZipFile(z) as f:
            names = [n for n in f.namelist() if not n.startswith('/') and '..' not in Path(n).parts]
            f.extractall(tmp, members=names)
        vid = (sorted(Path(tmp).glob('*_LONGFORM.mp4')) or sorted(Path(tmp).glob('final.mp4')))[0]
        _title = item['title']
        try:   # TITLE_RULE (owner 2026-11-15): full videos too - How/Why + one emoji, rewritten just before upload (also covers videos approved earlier)
            import title_rule; _title = title_rule.enforce(_title, item.get('description', ''), {'mlfull': 'mindlore', 'shfull': 'shelfmade', 'ddfull': 'doodles'}.get(KIND, ''))
        except Exception as _e: print('title rule skipped:', str(_e)[:80])
        res = upload(access, vid, _title, item['description'], when)
        state['done'][item['id']] = {'video': res.get('id'), 'at': when, 'day': day.isoformat()}
        STATE.write_text(json.dumps(state, indent=1))     # remember at once: never upload twice
        print('uploaded', res.get('id'), 'scheduled', when)
        thumb = next(iter(sorted(Path(tmp).glob('*.jpg')) + sorted(Path(tmp).glob('thumbnail.png'))), None)
        # 2026-12-20 VARIETY GUARD (systems/shared/variety_guard.py, owner: long videos all looked like one video): the
        # designed thumbnail is used only if it differs enough from this channel's last covers; otherwise (or when there is
        # none) a frame of the video picked to differ most is set as the cover.
        _brand = {'mlfull': 'mindlore', 'shfull': 'shelfmade', 'ddfull': 'doodles'}.get(KIND, KIND)
        try:
            import sys as _s; _s.path.insert(0, str(Path(__file__).resolve().parent))
            from systems.shared import variety_guard as _vg
            _cfg = _vg.settings(_brand)
            if _vg.on(_cfg):
                _d = _vg.distance(_vg.phash(thumb.read_bytes()), _vg.recent_hashes(_brand, _cfg)) if thumb else -1
                if _d < _cfg['cover_min_distance']:
                    print('designed thumbnail %s (distance %d, needs %d): using a picked frame' % ('missing' if _d < 0 else 'too close', _d, _cfg['cover_min_distance']))
                    _vg.set_cover(_brand, access, res['id'], vid, http); thumb = None
                else:
                    _vg.record(_brand, res['id'], cover_hash=_vg.phash(thumb.read_bytes()))
        except Exception as _e:
            print('variety guard skipped:', str(_e)[:120])
        if thumb and thumb.stat().st_size <= 2 * 1024 * 1024:
            try:
                http('https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId=%s&uploadType=media' % res['id'], thumb.read_bytes(),
                     {'Authorization': 'Bearer ' + access, 'Content-Type': 'image/png' if thumb.suffix == '.png' else 'image/jpeg'}).close()
                try:
                    from systems.shared import yt_quota; yt_quota.spend('full-videos', 'thumbnails.set')
                except Exception: pass
                print('thumbnail set')
            except Exception as e:
                print('thumbnail skipped:', str(e)[:120])


if __name__ == '__main__':
    main()
