"""How It Ticks YouTube through the YouTube API (owner 2026-12-15: Buffer allows this YouTube channel only 1 post a day).
Uses the Google app keys (YT_CLIENT_ID, YT_CLIENT_SECRET) and the How It Ticks key YT_REFRESH_TOKEN_HOWITTICKS; every run
first checks the key belongs to How It Ticks (UCXjX-Qu_SeFJN-oV4C2JjSQ). State: data/howitticks/yt-api-state.json.
  HT_NOW='tag|title;...'      upload public right now
  (no HT_NOW)                 schedule: approved How It Ticks videos (same order and title rules as content-engine's
                              ce_publisher.py, read from a checkout in ./ce) get the next free slots, 12:30 and 16:30 Chicago,
                              2 a day, up to 6 booked ahead; each is uploaded private with its publish time.
Videos come from content-engine data/scenes/videos.json (the same file the review app plays)."""
import json, os, re, sys, tempfile, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

CHANNEL = 'UCXjX-Qu_SeFJN-oV4C2JjSQ'
STATE = Path('data/howitticks/yt-api-state.json')
RAW = 'https://raw.githubusercontent.com/zerenaod-ux/content-engine/main/'
DESC = '\n\n#howitticks #explained #science #howthingswork #Shorts'


def http(url, data=None, headers=None, method=None, timeout=300):
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, data, headers or {}, method=method), timeout=timeout)
        if data is None and method in (None, 'GET') and '/youtube/v3/' in url: _q('list')   # 2026-12-21 9:40 PM CT: list calls (1 unit) go in the quota ledger as reads; paid calls are recorded where they are made
        return r
    except urllib.error.HTTPError as e:
        _qf(url, method, data is not None)   # 2026-12-22: a call YouTube refuses is charged too (at least 1 unit); it goes in the ledger
        raise RuntimeError('HTTP %s %s' % (e.code, e.read(300).decode('utf-8', 'replace')))


def token():
    body = urllib.parse.urlencode({'client_id': os.environ['YT_CLIENT_ID'], 'client_secret': os.environ['YT_CLIENT_SECRET'],
                                   'refresh_token': os.environ['YT_REFRESH_TOKEN_HOWITTICKS'], 'grant_type': 'refresh_token'}).encode()
    with http('https://oauth2.googleapis.com/token', body) as r: a = json.load(r)['access_token']
    with http('https://www.googleapis.com/youtube/v3/channels?part=id&mine=true', headers={'Authorization': 'Bearer ' + a}) as r:
        if [i['id'] for i in json.load(r).get('items', [])] != [CHANNEL]: raise SystemExit('key is not How It Ticks')
    return a


def _q(method, n=1):
    """2026-12-21 QUOTA LEDGER (systems/shared/yt_quota.py): record a paid YouTube call. Posting is recorded, never refused."""
    try:
        import sys as _s; _r = str(Path(__file__).resolve().parents[1])
        if _r not in _s.path: _s.path.insert(0, _r)
        from systems.shared import yt_quota
        yt_quota.spend('howitticks', method, n)
    except Exception as _e:
        print('   quota ledger skipped:', str(_e)[:100])


def _qf(url, method, has_body):
    """2026-12-22 QUOTA LEDGER: record a call YouTube REFUSED (yt_quota.failed, 1 unit). Never raises, never stops a post."""
    try:
        import sys as _s; _r = str(Path(__file__).resolve().parents[1])
        if _r not in _s.path: _s.path.insert(0, _r)
        from systems.shared import yt_quota
        yt_quota.failed('howitticks', url, method, has_body)
    except Exception as _e:
        print('   quota ledger skipped:', str(_e)[:100])


def _cap():
    """systems/shared/upload_cap.py: How It Ticks uploads today (YouTube allows about 10 a day; hit at 20:08 UTC Dec 20)."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from systems.shared import upload_cap
    return upload_cap


def newer_file(tag, url):
    """2026-12-22: a film rendered again keeps its tag, but the review list still holds the old file (garage door, differential: the new
    look was never picked up). openings.json may name the newer file: {"file": "<release tag>/<name>.mp4"} in this repo's releases."""
    try:
        import json as _j; f = (_j.loads(Path('data/howitticks/openings.json').read_text()).get(tag) or {}).get('file')
        if f: print('   NEWER FILE for', tag, f); return 'https://github.com/zerenaod-ux/shelfmade-dashboard/releases/download/' + f
    except Exception as e: print('   newer file not read:', str(e)[:100])
    return url


def fix_openings(access, state, vids):
    """2026-12-22 OPENING RULE, by itself: a booked Short with a planned opening that still has the old one is replaced on the next run
    with room under the daily upload cap (pull starter was fifth of five on Dec 22, cap 9). The old copy is parked in the same run."""
    import datetime
    try: plans = json.loads(Path('data/howitticks/openings.json').read_text())
    except (OSError, ValueError): return
    edge = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=6)).strftime('%Y-%m-%dT%H:%M:%S')
    todo = [(t, vids[t]['video']) for t in plans if t in vids and state['done'].get(t, {}).get('opening') != 'fixed' and (state['done'].get(t, {}).get('due') or '') > edge]
    if not todo: return
    os.environ['HT_REPLACE_WHY'] = 'opening'
    try: replace(access, state, todo)
    finally:
        os.environ.pop('HT_REPLACE_WHY', None)
        if state.get('to_park'): park_pending(access, state)


def upload(access, url, title, publish_at=None, description=None, tag=None):
    old_url, url = url, (newer_file(tag, url) if tag else url)
    _cap().check('howitticks')   # 2026-12-20: CapReached at the daily cap; main() ends green, the rest waits for tomorrow
    status = {'privacyStatus': 'private', 'publishAt': publish_at} if publish_at else {'privacyStatus': 'public'}
    meta = {'snippet': {'title': title[:100], 'description': description or (title + DESC), 'categoryId': '27', 'defaultLanguage': 'en'},
            'status': {**status, 'selfDeclaredMadeForKids': False, 'containsSyntheticMedia': True}}
    # 2026-12-21 YOUTUBE RULES GATE (systems/shared/youtube_rules.py, studio-private YOUTUBE-RULES.md): refused before upload
    from systems.shared import youtube_rules
    # FIX FIRST, BLOCK LAST (owner 12:42 PM CT): metadata and settings are repaired here and re-checked; only content that
    # cannot be fixed raises RulesRefused, and the caller holds it for a remake and books the next approved video.
    _t, _d, _tags, _st, _ch, _bad = youtube_rules.review('howitticks', meta['snippet']['title'], meta['snippet']['description'], status=meta['status'])
    if _ch: print('   RULES FIXED: ' + '; '.join(_ch))
    if _bad: raise youtube_rules.RulesRefused('needs a remake: ' + '; '.join(_bad))
    meta['snippet']['title'], meta['snippet']['description'], meta['status'] = _t[:100], _d, _st
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'v.mp4'
        # 2026-12-20: the cuckoo clock (approved, run 50673877246) failed here: its jsDelivr URL pins a gh-pages commit that
        # jsDelivr answered "HTTP 404 Failed to fetch the requested commit", although the file is on gh-pages. So a jsDelivr
        # URL that fails falls back to the same file on GitHub Pages, then on raw gh-pages.
        tries = [url]
        if 'cdn.jsdelivr.net/gh/zerenaod-ux/content-engine' in (url or '') and '/videos/' in url:
            name = url.split('/videos/', 1)[1]
            tries += ['https://zerenaod-ux.github.io/content-engine/videos/' + name,
                      'https://raw.githubusercontent.com/zerenaod-ux/content-engine/gh-pages/videos/' + name]
        if old_url != url: tries.append(old_url)      # the newer render could not be read: post the file we had, never stop
        for k, u in enumerate(tries):
            try:
                with http(u, headers={'User-Agent': 'ht-yt'}, timeout=600) as r, p.open('wb') as f: f.write(r.read())
                if k: print('VIDEO from fallback', u, flush=True)
                break
            except (RuntimeError, OSError) as e:
                if k == len(tries) - 1: raise
                print('VIDEO fetch failed, trying the next address:', str(e)[:120], flush=True)
        # 2026-12-22 OPENING RULE (tools/ht3d_opening.py, owner's yes 5:21 PM CT): the machine is big and clear in frame 1. Shorts only.
        if description is None:
            try:
                sys.path.insert(0, str(Path(__file__).resolve().parent)); import ht3d_opening
                p = Path(ht3d_opening.ready(p, tag))
            except Exception as e: print('   opening rule skipped:', str(e)[:120])
        size = p.stat().st_size
        try:
            with http('https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status', json.dumps(meta).encode(),
                      {'Authorization': 'Bearer ' + access, 'Content-Type': 'application/json', 'X-Upload-Content-Type': 'video/mp4',
                       'X-Upload-Content-Length': str(size)}) as r: session = r.headers['Location']
        except RuntimeError as e:
            uc = _cap()
            if uc.is_cap_error(e): uc.full('howitticks'); raise uc.CapReached('howitticks: YouTube says the daily upload limit is reached')
            raise
        with p.open('rb') as f, http(session, f, {'Authorization': 'Bearer ' + access, 'Content-Type': 'video/mp4', 'Content-Length': str(size)}, 'PUT', 1800) as r:
            res = json.load(r)
        if res.get('id'): _cap().count('howitticks'); _q('videos.insert')
        # 2026-12-20 VARIETY GUARD (systems/shared/variety_guard.py): a cover picked to differ from this channel's last covers.
        if res.get('id'):
            try:
                import sys as _s; _s.path.insert(0, str(Path(__file__).resolve().parents[1]))
                from systems.shared import variety_guard
                variety_guard.set_cover('howitticks', access, res['id'], p, http)
            except Exception as e:
                print('variety guard skipped:', str(e)[:120])
        return res


def set_thumbnail(access, video_id, url):
    """Custom thumbnail (needs a verified channel); failure is only printed, the video stays up.
    2026-12-20 VARIETY GUARD: the designed thumbnail is used only if it differs enough from the channel's last covers;
    otherwise the frame the guard already picked at upload stays."""
    try:
        with http(url, headers={'User-Agent': 'ht-yt'}, timeout=120) as r: img = r.read()
        try:
            import sys as _s; _s.path.insert(0, str(Path(__file__).resolve().parents[1]))
            from systems.shared import variety_guard as vg
            cfg = vg.settings('howitticks'); h = vg.phash(img)
            rec = [x for x in vg.recent_hashes('howitticks', cfg)[:-1]]   # the last one is this video's own picked frame
            d = vg.distance(h, rec)
            if vg.on(cfg) and d < cfg['cover_min_distance']:
                print('designed thumbnail too close to a recent cover (distance %d, needs %d): keeping the picked frame' % (d, cfg['cover_min_distance']))
                return
            vg.record('howitticks', video_id, cover_hash=h)
        except Exception as e:
            print('variety check of the designed thumbnail skipped:', str(e)[:120])
        with http('https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId=' + video_id, img,
                  {'Authorization': 'Bearer ' + access, 'Content-Type': 'image/jpeg'}, 'POST') as r: json.load(r)
        _q('thumbnails.set'); print('thumbnail set', video_id)
    except Exception as e:
        print('thumbnail not set:', str(e)[:200])


LONG_SLOT = (10, 0); LONG_AHEAD = 2   # owner 2026-12-16: full videos (5 to 6 approved 3D Shorts) as normal YouTube videos


def schedule_long(access, state, now):
    """Approved full videos (review tag ce-long-*) go to YouTube as normal (not Short) videos at 10:00 Chicago, at most one
    a day, with the chapter list as the description and the custom thumbnail."""
    import datetime
    from zoneinfo import ZoneInfo
    tz = ZoneInfo('America/Chicago')
    idx = json.loads(Path('ce/data/scenes/review/index.json').read_text())
    vids = {v['tag']: v for v in json.loads(Path('ce/data/scenes/videos.json').read_text())}
    todo = [i for i in idx.get('items', []) if i.get('folder') == 'saved' and str(i.get('tag', '')).startswith('ce-long-')
            and i['tag'] not in state['done'] and vids.get(i['tag'], {}).get('video')]
    days = {v.get('due', '')[:10] for k, v in state['done'].items() if k.startswith('ce-long-')}
    ahead = sum(1 for k, v in state['done'].items() if k.startswith('ce-long-') and v.get('due', '') > now.strftime('%Y-%m-%dT%H:%M:%S'))
    print('full videos waiting', len(todo), '| booked ahead', ahead)
    for item in todo[:max(0, LONG_AHEAD - ahead)]:
        v = vids[item['tag']]; due = None
        for off in range(0, 20):
            d = (now.astimezone(tz) + datetime.timedelta(days=off)).date()
            t = datetime.datetime(d.year, d.month, d.day, *LONG_SLOT, tzinfo=tz)
            z = t.astimezone(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.000Z')
            if t > now + datetime.timedelta(minutes=30) and z[:10] not in days: due = z; break
        if not due: break
        title = (v.get('title') or item.get('title') or '').strip()
        # 2026-12-21 12:30 AM CT: two owner rules the full-video path did not check (found on ce-long-20261220-1405, approved
        # in Bella with the same title as the full video posted Dec 20). HOLD, never upload, when either fails:
        #   ALWAYS ANDREW (owner 2026-12-20 6:23 PM CT): the file must be marked voice 'andrew' in videos.json.
        #   VARIETY (owner 2026-12-20, strict): the title's first 3 words must differ from every full video already booked.
        if v.get('voice') != 'andrew':
            print('HOLD FULL %s: voice is %s, not Andrew; remake it (ce-compilation replaces=%s)' % (item['tag'], v.get('voice') or 'unmarked', item['tag'])); continue
        _op = lambda t: ' '.join(re.findall(r"[a-z0-9']+", re.sub(r'[^\x00-\x7f]+', '', t).lower())[:3])
        _clash = [r.get('title') for k, r in state['done'].items() if k.startswith('ce-long-') and r.get('title') and _op(r['title']) == _op(title)]
        if _clash:
            print('HOLD FULL %s: title "%s" repeats the opening of "%s" (variety rule)' % (item['tag'], title, _clash[0])); continue
        desc = (v.get('description') or title) + '\n\n#howitticks #explained #science #howthingswork'
        try:
            res = upload(access, v['video'], title, due, desc)
        except Exception as e:
            if type(e).__name__ != 'RulesRefused': raise
            print('HOLD FULL %s (YouTube rules): %s' % (item['tag'], e)); continue
        if v.get('thumbnail') and res.get('id'): set_thumbnail(access, res['id'], v['thumbnail'])
        state['done'][item['tag']] = {'video': res.get('id'), 'due': due, 'title': title, 'by': 'youtube-api', 'kind': 'full', 'voice': 'andrew'}   # held above unless Andrew
        days.add(due[:10]); STATE.parent.mkdir(parents=True, exist_ok=True); STATE.write_text(json.dumps(state, indent=1) + '\n')
        print('SCHEDULED FULL', item['tag'], due, title)


SLOTS = ((12, 30), (16, 30)); AHEAD = 20   # 2026-12-17: was 6 (3 days). 94 approved videos were queued behind a 3-day runway; 14 gives a week. 2026-12-21: 20 (10 days), for a week without Claude; how far it reaches is set by approved Andrew films, not this number.


def schedule(access, state, now):
    import datetime
    from zoneinfo import ZoneInfo
    sys.path.insert(0, os.path.abspath('ce')); os.chdir('ce')
    import ce_publisher as P
    os.chdir('..')
    tz = ZoneInfo('America/Chicago')
    idx = json.loads(Path('ce/data/scenes/review/index.json').read_text()); kids = P.kids_tags()
    held = P.no_post_tags() if hasattr(P, 'no_post_tags') else set()   # owner 2026-12-15: STYLE TEST videos are never posted
    approved = [i for i in idx.get('items', []) if i.get('folder') == 'saved' and not P.is_kids(i, kids) and i.get('tag') not in held]
    if hasattr(P, 'only_3d_filter'): approved = P.only_3d_filter(approved)   # owner 2026-12-16: only new 3D videos for now
    ce_state = json.loads(Path('ce/publish/state.json').read_text())
    merged = {'done': {**ce_state.get('done', {}), **{t + '/youtube': v for t, v in state['done'].items()}}}
    waiting = [i for i in P.newest_waiting(approved, merged, 'youtube') if 'youtube' in P.platforms_for(i)]
    taken = {v.get('due') for k, v in state['done'].items() if v.get('due') and not k.startswith('ce-long-')}   # full videos have their own slot
    ahead = sum(1 for d in taken if d and d > now.strftime('%Y-%m-%dT%H:%M:%S'))
    free = []
    for off in range(0, 20):
        d = (now.astimezone(tz) + datetime.timedelta(days=off)).date()
        for h, m in SLOTS:
            t = datetime.datetime(d.year, d.month, d.day, h, m, tzinfo=tz)
            z = t.astimezone(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.000Z')
            if t > now + datetime.timedelta(minutes=30) and z not in taken: free.append(z)
    vids = {v['tag']: v for v in json.loads(Path('ce/data/scenes/videos.json').read_text())}
    print('waiting', len(waiting), '| booked ahead', ahead)
    # 2026-12-22: garage door and differential were approved but held on EVERY run by their titles (9 words; same first 3 words as a booked
    # one) and nobody was told. A corrected title in openings.json is used for the booking.
    try: _titles = {t: p.get('title') for t, p in json.loads(Path('data/howitticks/openings.json').read_text()).items()}
    except (OSError, ValueError): _titles = {}
    for item in waiting[:max(0, AHEAD - ahead)]:
        title = _titles.get(item['tag']) or item.get('title') or ''
        if not P.title_ok(title) and P.title_ok(P.repair_title(title)): title = P.repair_title(title)
        if not P.title_ok(title): print('SKIPPED title rule:', title); continue
        if not free: break
        # 2026-12-20 VARIETY GUARD (titles): hold a title that opens like, or repeats the topic of, one of the last 10;
        # if the slot is within 24 h it books anyway, because posting never stops.
        try:
            from systems.shared import variety_guard as _vg
            _recent = [v.get('title') or '' for v in sorted(state['done'].values(), key=lambda v: v.get('due') or '') if (v.get('due') or '') < free[0]]
            _why = _vg.title_check('howitticks', title, _recent)
            if _why and datetime.datetime.fromisoformat(free[0].replace('Z', '+00:00')) - now > datetime.timedelta(hours=24):
                print('HOLD (variety) %s: %s' % (item['tag'], _why)); continue
            if _why: print('VARIETY (title) %s: %s - booked anyway, the slot is within 24 h' % (item['tag'], _why))
        except Exception as e:
            print('variety title check skipped:', str(e)[:100])
        # ALWAYS ANDREW (owner 2026-12-20 6:23 PM CT), Shorts too (added 2026-12-21 5:30 AM CT: only full videos were
        # checked here). A Short whose videos.json voice is not 'andrew' is held for a re-voice; the booking records its voice.
        _voice = vids.get(item['tag'], {}).get('voice')
        if _voice != 'andrew':
            print('HOLD SHORT %s: voice is %s, not Andrew; re-voice it (ht3d-revoice) first' % (item['tag'], _voice or 'unmarked')); continue
        due = free.pop(0); url = P.video_url(item['tag']) or vids.get(item['tag'], {}).get('video')
        try:
            res = upload(access, url, title, due, tag=item['tag'])
        except Exception as e:
            if type(e).__name__ != 'RulesRefused': raise
            free.insert(0, due); print('HOLD SHORT %s (YouTube rules): %s' % (item['tag'], e)); continue
        state['done'][item['tag']] = {'video': res.get('id'), 'due': due, 'title': title, 'by': 'youtube-api', 'voice': _voice, 'opening': 'fixed'}   # upload() applied the opening rule
        STATE.parent.mkdir(parents=True, exist_ok=True); STATE.write_text(json.dumps(state, indent=1) + '\n')
        print('SCHEDULED', item['tag'], due, title)


HOLD = '2030-01-01T00:00:00Z'   # holding publish date for a parked video; YouTube's API cannot clear a publish time


def swap(access, state, tag, new_url):
    """SWAP a scheduled video for a rebuilt one WITHOUT DELETING ANYTHING. Owner 2026-12-19, about click_pen: the
    scheduled film (U-OCzwpSUGA, 2026-12-20 18:30 UTC) opened on 3.5 s of empty desk; the rebuilt film
    (release ht3d-click_pen-50414391687) shows the pen by 1 s. Owner's standing rule: never delete, park.

    Order is deliberate. The NEW film is uploaded first, private, into the same slot with the same title. Only when
    YouTube has returned its id is the OLD video moved to the holding date (2030-01-01, private) and read back. If
    the upload fails the old booking is untouched and the slot is not lost. If the old one cannot be parked this
    stops with an error, because two videos would then publish in one slot."""
    import time
    rec = state['done'].get(tag)
    if not rec or not rec.get('video') or not rec.get('due'):
        raise SystemExit('swap: %s is not a scheduled video here' % tag)
    hdr = {'Authorization': 'Bearer ' + access}
    # 2026-12-19, found the hard way: the How It Ticks key may UPLOAD only. The first swap uploaded the new film, then
    # got HTTP 403 "insufficient authentication scopes" parking the old one, leaving TWO videos in one slot until the
    # old one was set to Private by hand in YouTube Studio. So check the key BEFORE uploading anything.
    with http('https://oauth2.googleapis.com/tokeninfo?access_token=' + access) as r: scopes = json.load(r).get('scope', '').split()
    if not {'https://www.googleapis.com/auth/youtube', 'https://www.googleapis.com/auth/youtube.force-ssl'} & set(scopes):
        raise SystemExit('swap: this key can upload but cannot change a video, so the old one could not be parked. Nothing was '
                         'uploaded. Park the old video in YouTube Studio (Private), then upload with HT_NOW or re-run.')
    res = upload(access, new_url, rec['title'], rec['due'])
    new_id = res.get('id')
    if not new_id: raise SystemExit('swap: upload returned no id; the old booking is untouched')
    print('SWAP uploaded new', new_id, 'for', rec['due'])
    old = rec['video']
    body = json.dumps({'id': old, 'status': {'privacyStatus': 'private', 'publishAt': HOLD, 'selfDeclaredMadeForKids': False,
                                             'containsSyntheticMedia': True}}).encode()
    with http('https://www.googleapis.com/youtube/v3/videos?part=status', body, dict(hdr, **{'Content-Type': 'application/json'}), method='PUT') as r: json.load(r)
    _q('videos.update')
    back = {}
    for _ in range(8):   # YouTube's read after a write lags a few seconds (seen on MindLore the same morning)
        time.sleep(4)
        with http('https://www.googleapis.com/youtube/v3/videos?part=status&id=' + old, headers=hdr) as r: back = json.load(r)['items'][0]['status']
        if (back.get('publishAt') or '')[:10] == HOLD[:10]: break
    if back.get('privacyStatus') != 'private' or (back.get('publishAt') or '')[:10] != HOLD[:10]:
        state['done'][tag] = dict(rec, video=new_id, swapped_from=old); STATE.write_text(json.dumps(state, indent=1) + '\n')
        raise SystemExit('swap: NEW video %s is scheduled but OLD video %s is STILL scheduled (%s). Park it by hand in Studio now.' % (new_id, old, back.get('publishAt')))
    state.setdefault('parked', {})[tag + '@' + old] = dict(rec, was_due=rec['due'], holding_publishAt=HOLD, why='replaced by ' + new_id + ' (rebuilt film)')
    state['parked'][tag + '@' + old].pop('due', None)
    state['done'][tag] = dict(rec, video=new_id, swapped_from=old)
    STATE.write_text(json.dumps(state, indent=1) + '\n')
    print('SWAP DONE', tag, 'new', new_id, 'at', rec['due'], '| old', old, 'parked at', HOLD)


def replace(access, state, pairs):
    """REPLACE scheduled videos with re-voiced files, for a key that can upload but cannot change a video
    (the How It Ticks key, found 2026-12-19). Owner 2026-12-19: the permanent Bella voice goes on the films that are
    already scheduled ("they should need to change ... do them all").

    For each 'tag|url': the new file is uploaded private into the SAME slot with the SAME title, and the state points
    the tag at the new video. The OLD video cannot be parked by this key, so its id is written to state['to_park'].
    Until someone sets it to Private in YouTube Studio, TWO videos hold that slot. Park them straight after this run
    and move each entry from 'to_park' to 'parked'. Nothing is deleted."""
    import datetime
    now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S')
    for tag, url in pairs:
        rec = state['done'].get(tag)
        if not rec or not rec.get('video') or (rec.get('due') or '') <= now:
            print('REPLACE skipped, not a future booking:', tag); continue
        # 2026-12-20 (owner 2026-12-19: "make Bella a little louder", also on the scheduled ones): the first Bella
        # files measured -18.7 to -19.2 LUFS, the louder ones -14.5. A booking already on the louder file is skipped;
        # one on the quiet Bella file may be replaced once more.
        # 2026-12-20 1:52 PM CT owner: How It Ticks back to the Andrew voice. A booking already on Andrew is skipped;
        # a Bella booking (quiet or loud) is replaced once more. HT_REPLACE_VOICE names the voice of the new files.
        nv = os.environ.get('HT_REPLACE_VOICE', 'andrew')
        # 2026-12-22: 'opening' = the same film goes up again with its planned opening (data/howitticks/openings.json), once
        why = os.environ.get('HT_REPLACE_WHY', '')
        if why == 'opening':
            if rec.get('opening') == 'fixed': print('REPLACE skipped, opening already fixed:', tag); continue
        elif rec.get('voice') == nv or (nv == 'bella' and rec.get('sound') == 'loud'):
            print('REPLACE skipped, already on the', nv, 'file:', tag); continue
        res = upload(access, url, rec['title'], rec['due'], tag=tag); new_id = res.get('id')
        if not new_id: print('REPLACE FAILED, no id returned, old booking untouched:', tag); continue
        old = rec['video']
        if not state.get('to_park'): state['to_park'] = {}   # 2026-12-20: a hand edit left an empty list here; list[old] = ... would crash AFTER the upload
        state['to_park'][old] = {'tag': tag, 'title': rec['title'], 'was_due': rec['due'], 'why': 'replaced by ' + new_id + ' (%s voice, -14 LUFS file)' % nv}
        state['done'][tag] = dict(rec, video=new_id, swapped_from=old, voice=nv, sound='loud', **({'opening': 'fixed'} if why == 'opening' else {}))
        if why == 'opening': state['to_park'][old]['why'] = 'replaced by ' + new_id + ' (same film, clear opening)'
        STATE.write_text(json.dumps(state, indent=1) + '\n')
        print('REPLACED', tag, 'new', new_id, 'at', rec['due'], '| old', old, 'must be parked in Studio')



def park_pending(access, state):
    """PARK every old copy waiting in state['to_park'] (added 2026-12-21 2:55 AM CT). The How It Ticks key gained the
    force-ssl scope on Dec 20, so the old copies no longer need Studio clicks. Each one is set Private (and, if it was
    still scheduled, given the holding date so it can never go live), read back, then moved to state['parked'].
    Nothing is deleted. A copy that does not read back as private stays in to_park and the run goes red."""
    hdr = {'Authorization': 'Bearer ' + access}
    failed = []
    for old, rec in list((state.get('to_park') or {}).items()):
        with http('https://www.googleapis.com/youtube/v3/videos?part=status&id=' + old, headers=hdr) as r: items = json.load(r).get('items') or []
        if not items:
            print('PARK skip', old, '(not found on the channel; kept in to_park)'); failed.append(old); continue
        st = items[0]['status']
        new = {'privacyStatus': 'private', 'selfDeclaredMadeForKids': False, 'containsSyntheticMedia': True}
        if st.get('privacyStatus') == 'private' and st.get('publishAt'): new['publishAt'] = HOLD   # still scheduled: move it far out
        body = json.dumps({'id': old, 'status': new}).encode()
        with http('https://www.googleapis.com/youtube/v3/videos?part=status', body, dict(hdr, **{'Content-Type': 'application/json'}), method='PUT') as r: json.load(r)
        _q('videos.update')
        back = {}
        for _ in range(8):
            time.sleep(4)
            with http('https://www.googleapis.com/youtube/v3/videos?part=status&id=' + old, headers=hdr) as r: back = json.load(r)['items'][0]['status']
            if back.get('privacyStatus') == 'private' and (not back.get('publishAt') or back['publishAt'][:10] == HOLD[:10]): break
        ok = back.get('privacyStatus') == 'private' and (not back.get('publishAt') or back['publishAt'][:10] == HOLD[:10])
        if not ok:
            print('PARK FAILED', old, rec.get('title'), back); failed.append(old); continue
        state.setdefault('parked', {})[rec['tag'] + '@' + old] = dict(rec, holding_publishAt=back.get('publishAt'), parked_by='api')
        del state['to_park'][old]
        STATE.write_text(json.dumps(state, indent=1) + '\n')
        print('PARKED', old, rec.get('tag'), '| was', st.get('privacyStatus'), st.get('publishAt'), '| now private', back.get('publishAt'))
    if failed: raise SystemExit('park: %d old copies NOT parked: %s. Park them in Studio.' % (len(failed), ', '.join(failed)))


def main():
    import datetime
    state = json.loads(STATE.read_text()) if STATE.is_file() else {'done': {}}
    vids = {v['tag']: v for v in json.load(http(RAW + 'data/scenes/videos.json', headers={'User-Agent': 'ht-yt'}))}
    access = token()
    if os.environ.get('HT_PARK') == 'pending':
        park_pending(access, state); return
    if '|' in os.environ.get('HT_REPLACE', ''):
        replace(access, state, [tuple(y.strip() for y in x.split('|', 1)) for x in os.environ['HT_REPLACE'].split(';') if '|' in x]); return
    if '|' in os.environ.get('HT_SWAP', ''):
        tag, url = os.environ['HT_SWAP'].split('|', 1); swap(access, state, tag.strip(), url.strip()); return
    for pair in [x for x in os.environ.get('HT_NOW', '').split(';') if '|' in x]:
        tag, title = pair.split('|', 1)
        if tag in state['done']: print('already on YouTube:', tag); continue
        res = upload(access, vids[tag]['video'], title, tag=tag)
        state['done'][tag] = {'video': res.get('id'), 'public': 'now', 'by': 'youtube-api'}
        STATE.parent.mkdir(parents=True, exist_ok=True); STATE.write_text(json.dumps(state, indent=1) + '\n')
        print('UP NOW', tag, 'https://youtube.com/shorts/' + str(res.get('id')))
    if not os.environ.get('HT_NOW') and Path('ce/ce_publisher.py').is_file():
        fix_openings(access, state, vids)
        schedule(access, state, datetime.datetime.now(datetime.timezone.utc))
        schedule_long(access, state, datetime.datetime.now(datetime.timezone.utc))


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        if type(e).__name__ != 'CapReached': raise
        print('CAP REACHED:', e)   # 2026-12-20: not a fault; saved state keeps what was uploaded, the next run continues
