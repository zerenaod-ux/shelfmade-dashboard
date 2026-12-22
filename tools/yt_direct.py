"""Shorts straight to YouTube, scheduled ahead, instead of through Buffer. Brand chosen by BRAND env.

2026-12-17, owner: "There should be two video per day."
MindLore was already configured for two YouTube slots (17:00 and 21:00 Chicago, chosen on 2026-12-12 for best
median views). It was getting one, because on 2026-12-16 publisher.py gained a GLOBAL cap,
DAILY_MAX = {'youtube': 1}, after Buffer refused a second post on a DIFFERENT channel. That cap silently took
MindLore's second slot every day since.
How It Ticks hit the same wall on 2026-12-15 and the fix was to stop sending YouTube through Buffer at all and
upload straight to the YouTube API, which has no such limit. This does the same for MindLore. Buffer keeps
Instagram and TikTok, which it handles fine.

The owner's idea, and the reason this schedules rather than posts: there are 24 approved MindLore Shorts that
have never been posted. Each is uploaded PRIVATE with a publishAt time, so YouTube releases it on its own at
17:00 and 21:00 and a week of runway sits visible in Studio. A booking can still be pulled or changed before it
goes out, which is why this books AHEAD days at a time rather than all 24 at once.

A Short needs no special endpoint: to YouTube it is a vertical video under three minutes.

  (default)   DRY RUN - prints exactly what it would book, uploads nothing
  LIVE=1      actually upload and schedule
State: data/mindlore/yt-api-state.json
"""
import datetime, json, os, re, shutil, subprocess, sys, tempfile, urllib.error, urllib.parse, urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

# 2026-12-17: generalised from the MindLore-only version so ShelfMade reuses it rather than a second copy.
# Slots are each brand's own, already chosen from its best median views (posting-slots*.json).
BRANDS = {
    'mindlore': {'channel': 'UC0HKWwSPFOSG12--0dtp5Zw', 'token': 'YT_REFRESH_TOKEN_MINDLORE',
                 'approved': 'publish/approved-mindlore.json', 'buffer_state': 'publish/state-mindlore.json',
                 'state': 'data/mindlore/yt-api-state.json', 'slots': ((17, 0), (21, 0)),
                 'tail': '\n\n#mindlore #psychology #mindset #Shorts'},
    'shelfmade': {'channel': 'UCI4dLh_Uz4HrNq7NOetzbxQ', 'token': 'YT_REFRESH_TOKEN_SHELFMADE',
                  'approved': 'publish/approved.json', 'buffer_state': 'publish/state.json',
                  'state': 'data/shelfmade/yt-api-state.json', 'slots': ((12, 0), (21, 0)),
                  'tail': '\n\n#shelfmade #books #reading #Shorts', 'lufs': -14.0},
    # 2026-12-18 owner: "yes" to two Doodles videos a day. Doodles was still on Buffer for YouTube and therefore
    # still stuck on ONE post a day by the global DAILY_MAX cap added 2026-12-16 - the cap that came from Buffer
    # refusing a second post on a DIFFERENT channel. MindLore and How It Ticks were moved off Buffer for exactly
    # this; Doodles was missed. The channel's own direct-upload credentials already exist and are already proven:
    # YT_REFRESH_TOKEN_DOODLES has been uploading Doodles FULL videos through yt_publish.py. Same channel, same
    # token, so nothing new had to be authorised.
    # Slots: 12:00 and 21:00 Chicago. 12:00 is where its one daily post already goes (18:00 UTC, 11 of the last 14
    # bookings). 21:00 is the second slot, matching the evening slot MindLore and ShelfMade both use. NOT claimed
    # to be optimal for this channel: no slot study has been run for Doodles, unlike MindLore's on 2026-12-12.
    'doodles':   {'channel': 'UCETrxRe0L8j8_fWRERAP-7w', 'token': 'YT_REFRESH_TOKEN_DOODLES',
                  'approved': 'publish/approved-doodles.json', 'buffer_state': 'publish/state-doodles.json',
                  'state': 'data/doodles/yt-api-state.json', 'slots': ((12, 0), (21, 0)),
                  'tail': '\n\n#animationdoodles #comedy #cartoon #Shorts'},
}
NEW_ONLY = ('mindlore', 'shelfmade')   # owner 2026-12-19: only the new creative look is posted on these two channels
BRAND = os.environ.get('BRAND', 'mindlore')
if BRAND not in BRANDS:
    raise SystemExit('unknown BRAND %r, expected one of %s' % (BRAND, sorted(BRANDS)))
C = BRANDS[BRAND]
CHANNEL = C['channel']
STATE = Path(C['state'])
APPROVED = Path(C['approved'])
BUFFER_STATE = Path(C['buffer_state'])
SLOTS = C['slots']
AHEAD = int(os.environ.get('AHEAD', '20'))   # bookings held open at once. 2026-12-21: 14 -> 20 (10 days at two a day; owner: the systems must keep posting a whole week without Claude). Upload cap 9 a day per channel still applies.
TZ = ZoneInfo('America/Chicago')
LIVE = os.environ.get('LIVE') == '1'
DESC_TAIL = C['tail']


def http(url, data=None, headers=None, method=None, timeout=300):
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, data, headers or {}, method=method), timeout=timeout)
        if data is None and method in (None, 'GET') and '/youtube/v3/' in url: _q('list')   # 2026-12-21 9:40 PM CT: list calls (1 unit) go in the quota ledger as reads; paid calls are recorded where they are made
        return r
    except urllib.error.HTTPError as e:
        _qf(url, method, data is not None)   # 2026-12-22: a call YouTube refuses is charged too (at least 1 unit); it goes in the ledger
        raise RuntimeError('HTTP %s %s' % (e.code, e.read(400).decode('utf-8', 'replace')))


def token():
    body = urllib.parse.urlencode({'client_id': os.environ['YT_CLIENT_ID'], 'client_secret': os.environ['YT_CLIENT_SECRET'],
                                   'refresh_token': os.environ[C['token']], 'grant_type': 'refresh_token'}).encode()
    with http('https://oauth2.googleapis.com/token', body, {'Content-Type': 'application/x-www-form-urlencoded'}) as r:
        access = json.load(r)['access_token']
    # never upload to the wrong channel: the same Google app serves every brand
    with http('https://www.googleapis.com/youtube/v3/channels?part=id&mine=true', headers={'Authorization': 'Bearer ' + access}) as r:
        got = [i['id'] for i in json.load(r).get('items', [])]
    if got != [CHANNEL]:
        raise SystemExit('key is not %s (got %s, expected %s)' % (BRAND, got, CHANNEL))
    return access


# LOUDNESS AT THE DOOR (2026-12-20). Owner 2026-12-19: "can you make the speaker Bella for her sound to be a little
# louder ... it's too low", and then: why only the new ones, why not those already scheduled. The build was moved to
# -14 LUFS on 2026-12-19 (canvas_whiteboard.py), but a video BUILT before that keeps its old sound for ever, and the
# approved list holds such videos. So the level is now checked where every Short enters YouTube: a brand with 'lufs'
# in BRANDS gets each file measured (metric: integrated loudness in LUFS, ffmpeg ebur128) and, when it is more than
# 0.7 below the target, raised by ONE gain with a limiter. The picture is copied untouched. LAST_LUFS holds
# (before, after) of the newest upload for the record.
LUFS_TARGET = C.get('lufs')
LAST_LUFS = (None, None)


def lufs(path):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(path), '-vn', '-af', 'ebur128', '-f', 'null', '-'],
                       capture_output=True, text=True)
    m = re.findall(r'I:\s+(-?\d+(?:\.\d+)?) LUFS', r.stderr)
    return float(m[-1]) if m else None


def louder(path):
    """Returns (path to upload, LUFS before, LUFS after). Never blocks an upload: on any problem the file goes up as it is."""
    if LUFS_TARGET is None or not shutil.which('ffmpeg'):
        return path, None, None
    try:
        before = lufs(path)
        if before is None or before >= LUFS_TARGET - 0.7:
            return path, before, before
        out = Path(path).with_name('louder.mp4')
        subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', str(path), '-c:v', 'copy',
                        '-af', 'volume=%.2fdB,alimiter=limit=0.84:level=false' % (LUFS_TARGET - before + 0.4),   # +0.4: the limiter takes about 0.6 back (first six uploads 2026-12-20 landed at -14.5 to -14.7)
                        '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', str(out)], check=True)
        after = lufs(out)
        if after is None or after < before:
            return path, before, before
        return out, before, after
    except Exception as e:
        print('   loudness step skipped:', str(e)[:120]); return path, None, None


def _cap():
    """systems/shared/upload_cap.py: the channel's uploads today (YouTube allows about 10 a day)."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from systems.shared import upload_cap
    return upload_cap


LAST_COVER = [None]


class VoiceRefused(Exception):
    pass


def _q(method, n=1):
    """2026-12-21 QUOTA LEDGER (systems/shared/yt_quota.py): record a paid YouTube call. Posting is recorded, never refused."""
    try:
        import sys as _s; _r = str(Path(__file__).resolve().parents[1])
        if _r not in _s.path: _s.path.insert(0, _r)
        from systems.shared import yt_quota
        yt_quota.spend('shorts-' + BRAND, method, n)
    except Exception as _e:
        print('   quota ledger skipped:', str(_e)[:100])


def _qf(url, method, has_body):
    """2026-12-22 QUOTA LEDGER: record a call YouTube REFUSED (yt_quota.failed, 1 unit). Never raises, never stops a post."""
    try:
        import sys as _s; _r = str(Path(__file__).resolve().parents[1])
        if _r not in _s.path: _s.path.insert(0, _r)
        from systems.shared import yt_quota
        yt_quota.failed('shorts-' + BRAND, url, method, has_body)
    except Exception as _e:
        print('   quota ledger skipped:', str(_e)[:100])


def upload(access, url, title, description, publish_at):
    _cap().check(BRAND)   # 2026-12-20: raises CapReached at the daily cap; main() then ends green, the rest waits for tomorrow
    meta = {'snippet': {'title': title[:100], 'description': description[:4900], 'categoryId': '27', 'defaultLanguage': 'en'},
            'status': {'privacyStatus': 'private', 'publishAt': publish_at,
                       'selfDeclaredMadeForKids': False, 'containsSyntheticMedia': True}}
    # 2026-12-21 YOUTUBE RULES GATE (systems/shared/youtube_rules.py; rules with sources in studio-private YOUTUBE-RULES.md):
    # refused before any download or upload; main() holds the video with the reason and the next run fills the slot.
    from systems.shared import youtube_rules
    # FIX FIRST, BLOCK LAST (owner 12:42 PM CT): metadata and settings are repaired here and re-checked; only content that
    # cannot be fixed raises RulesRefused, and the caller holds it for a remake and books the next approved video.
    _t, _d, _tags, _st, _ch, _bad = youtube_rules.review(BRAND, meta['snippet']['title'], meta['snippet']['description'], status=meta['status'])
    if _ch: print('   RULES FIXED: ' + '; '.join(_ch))
    if _bad: raise youtube_rules.RulesRefused('needs a remake: ' + '; '.join(_bad))
    meta['snippet']['title'], meta['snippet']['description'], meta['status'] = _t[:100], _d, _st
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'v.mp4'
        with http(url, headers={'User-Agent': 'ml-yt'}, timeout=600) as r, p.open('wb') as f:
            f.write(r.read())
        if BRAND == 'shelfmade':   # 2026-12-20 ANDREW ONLY (systems/shared/voice_gate.py): a Bella file is never booked
            from systems.shared import voice_gate
            _vw = voice_gate.check_file(p)
            if _vw: raise VoiceRefused(_vw)
        global LAST_LUFS
        p, _b, _a = louder(p); LAST_LUFS = (_b, _a)
        if _b is not None: print('   sound: %.1f LUFS as built, %.1f LUFS uploaded (target %.0f)' % (_b, _a, LUFS_TARGET))
        size = p.stat().st_size
        try:
            with http('https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status',
                      json.dumps(meta).encode(),
                      {'Authorization': 'Bearer ' + access, 'Content-Type': 'application/json',
                       'X-Upload-Content-Type': 'video/mp4', 'X-Upload-Content-Length': str(size)}) as r:
                session = r.headers['Location']
        except RuntimeError as e:
            uc = _cap()
            if uc.is_cap_error(e): uc.full(BRAND); raise uc.CapReached('%s: YouTube says the daily upload limit is reached' % BRAND)
            raise
        with p.open('rb') as f, http(session, f, {'Authorization': 'Bearer ' + access, 'Content-Type': 'video/mp4',
                                                  'Content-Length': str(size)}, 'PUT', 1800) as r:
            res = json.load(r)
        if res.get('id'): _cap().count(BRAND); _q('videos.insert')
        # 2026-12-20 VARIETY GUARD (systems/shared/variety_guard.py, owner: covers must never look alike): set a cover
        # picked to differ from this channel's last covers. Never stops posting.
        if res.get('id'):
            try:
                sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
                from systems.shared import variety_guard
                LAST_COVER[0] = variety_guard.set_cover(BRAND, access, res['id'], p, http)
            except Exception as e:
                print('   variety guard skipped:', str(e)[:120])
        return res


def waiting():
    """Approved MindLore YouTube items never posted by Buffer and not already booked here, oldest first."""
    ap = json.loads(APPROVED.read_text())['items']
    buffered = {k.split('/')[0] for k in (json.loads(BUFFER_STATE.read_text()).get('done') or {})}
    _st = json.loads(STATE.read_text()) if STATE.is_file() else {}
    booked = set(_st.get('done', {})) | set(_st.get('parked', {}))   # 2026-12-19: parked videos are never booked again
    out = []
    for i in ap:
        tag = i.get('id') or i.get('tag')
        if not tag or i.get('platform') != 'youtube' or not i.get('url'):
            continue
        if tag in buffered or tag in booked:
            continue
        out.append(i)
    # 2026-12-19 BUG FIX. Owner's rule of 2026-12-14 (7:26 PM CT): videos in the new CREATIVE look post FIRST, before
    # any older-style video still waiting. That rule lives in publisher.py (creative_first) and this direct path,
    # built 2026-12-17/18, never carried it over. It booked the backlog oldest-first, so twelve OLD-STYLE MindLore
    # Shorts (gh567-gh616, made Dec 11-14) were scheduled ahead of every creative one, and two went public before
    # the owner spotted an old-style video on the channel on 2026-12-19. Same ordering as the publisher now:
    # creative first, the rest keep their order (stable sort).
    ct = set()
    if BRAND == 'mindlore':
        try:
            ct = set(json.loads(Path('data/mindlore/creative-titles.json').read_text()))
        except Exception:
            ct = set()
    new = lambda i: i.get('style') == 'creative' or str(i.get('title', '')).strip() in ct
    out.sort(key=lambda i: not new(i))
    # 2026-12-19 7:31 PM CT, owner by voice, about ShelfMade (he had said the same for MindLore that morning): "Park them
    # somewhere that they cannot be scheduled and posted automatically ... we'll just focus on the new style since the
    # new style is only working." Until now old-style videos were only sorted BEHIND the new ones, so they were booked
    # as soon as the new ones ran out (ShelfMade had 13 old-style bookings to Dec 25 and 5 new-style waiting). Now a
    # brand in NEW_ONLY never books an old-style video here. Nothing is deleted: they stay approved in the record and
    # are listed in every run. To bring old-style back for a brand, take it out of NEW_ONLY.
    if BRAND in NEW_ONLY:
        old = [i for i in out if not new(i)]
        if old: print('NEW STYLE ONLY (%s): %d old-style approved videos are kept off the schedule: %s' % (BRAND, len(old), ', '.join(str(i.get('id')) for i in old)[:400]))
        out = [i for i in out if new(i)]
    return out


def repeat_history(state):
    """(when, title, id) of everything this channel posted or booked: direct bookings and Buffer-held YouTube posts."""
    out = [(v['due'], v.get('title') or '', k) for k, v in (state.get('done') or {}).items() if v.get('due') and v.get('title')]
    try:
        titles = {str(i.get('id')): i.get('title') for i in json.loads(APPROVED.read_text())['items']}
        held = (json.loads(BUFFER_STATE.read_text()).get('done') or {}) if BUFFER_STATE.is_file() else {}
        for k, v in held.items():
            ti = titles.get(k) or titles.get(k.split('-')[0] + '-youtube')
            if 'youtube' in k and isinstance(v, dict) and v.get('due') and ti:
                out.append((v['due'], ti, k))
    except Exception as e:
        print('repeat history: Buffer part skipped:', str(e)[:120])
    return out


def repeat_check(brand, title, slot, hist):
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        from systems.shared.repeat_guard import check
        return check(brand, title, slot, hist)
    except Exception as e:   # the guard must never stop posting
        print('repeat guard skipped:', str(e)[:120]); return None


def variety_title(title, slot, hist, now):
    """2026-12-20 VARIETY GUARD, titles: hold a title that opens like, or repeats the topic of, one of the channel's last
    titles before this slot. If the slot is within 24 h, book it anyway (posting never stops) and say so."""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        from systems.shared import variety_guard
        before = [t for at, t, _ in sorted(hist, key=lambda x: str(x[0])) if str(at) < slot]
        why = variety_guard.title_check(BRAND, title, before)
        if not why: return None
        due = datetime.datetime.fromisoformat(slot.replace('Z', '+00:00'))
        if due - now < datetime.timedelta(hours=24):
            print('  VARIETY (title) %s: %s - booked anyway, the slot is within 24 h and posting never stops' % (title[:50], why))
            return None
        return 'variety: ' + why
    except Exception as e:
        print('variety guard skipped:', str(e)[:120]); return None


def free_slots(state, now, want):
    taken = {v.get('due') for v in state.get('done', {}).values() if v.get('due')}
    # 2026-12-18: times Buffer already holds for this channel's YouTube are taken too (two Shorts were booked for the same minute)
    held = (json.loads(BUFFER_STATE.read_text()).get('done') or {}) if BUFFER_STATE.is_file() else {}
    taken |= {v['due'] for k, v in held.items() if 'youtube' in k and isinstance(v, dict) and v.get('due')}
    out = []
    for off in range(0, 40):
        d = (now.astimezone(TZ) + datetime.timedelta(days=off)).date()
        for h, m in SLOTS:
            t = datetime.datetime(d.year, d.month, d.day, h, m, tzinfo=TZ)
            z = t.astimezone(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.000Z')
            if t > now + datetime.timedelta(minutes=30) and z not in taken:
                out.append(z)
            if len(out) >= want:
                return out
    return out


def verify(access, state):
    """Ask YouTube what it actually holds, rather than trusting our own state file.

    2026-12-17: the upload call returns a video id, which proves the upload landed but NOT that the publishAt
    time stuck. This reads each booking back from YouTube and prints its real privacyStatus and publishAt.
    """
    ids = [v['video'] for v in state.get('done', {}).values() if v.get('video')]
    if not ids:
        print('nothing booked to verify'); return
    ok = bad = 0
    for i in range(0, len(ids), 50):
        chunk = ','.join(ids[i:i + 50])
        with http('https://www.googleapis.com/youtube/v3/videos?part=status,snippet&id=' + chunk,
                  headers={'Authorization': 'Bearer ' + access}) as r:
            items = json.load(r).get('items', [])
        for it in items:
            st = it['status']; pub = st.get('publishAt')
            when = (datetime.datetime.fromisoformat(pub.replace('Z', '+00:00')).astimezone(TZ).strftime('%a %d %b %H:%M')
                    if pub else '-')
            good = st.get('privacyStatus') == 'private' and pub
            if st.get('privacyStatus') == 'public' and not pub:   # 2026-12-20: an already posted Short was printed as BAD
                print('  POSTED  %-13s  %-9s  %s' % ('-', 'public', it['snippet']['title'][:48])); continue
            ok, bad = ok + bool(good), bad + (not good)
            print('  %s  %-18s  %-9s  %s' % ('OK ' if good else 'BAD', when, st.get('privacyStatus'),
                                             it['snippet']['title'][:48]))
    print('VERIFIED %d scheduled, %d not as expected' % (ok, bad))


HOLD = os.environ.get('PARK_HOLD', '2030-01-01T00:00:00Z')   # holding date for parked videos; see park()


def park(access, state, tags):
    """PARK: take scheduled videos OFF the schedule without deleting anything. Owner, 2026-12-19, by voice, about the
    old-style MindLore Shorts that the direct path had booked ahead of the creative ones: "park them, the old one,
    away, somewhere ... remove them from the schedule."

    For each tag: the video stays on YouTube as PRIVATE with its publish time moved to the HOLD date, and its record moves from
    state['done'] to state['parked'] with the slot it used to hold. Parked videos are never booked again by this
    tool, and publisher.py's direct_youtube() also skips them so Buffer cannot post them either.
    To bring one back: move its record from 'parked' back out (delete it there) and it becomes bookable again, or
    set a publish time on it in YouTube Studio. Every write is read back from YouTube before it is recorded."""
    done = state.setdefault('done', {}); parked = state.setdefault('parked', {})
    now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    for tag in tags:
        if tag not in done and tag + '-youtube' in done: tag = tag + '-youtube'   # 2026-12-20: park=gh697 was skipped ('not booked'); the key is gh697-youtube
        rec = done.get(tag)
        if not rec or not rec.get('video'):
            print('  SKIP %s: not a booked video here' % tag); continue
        if (rec.get('due') or '') <= now:
            print('  SKIP %s: already public (%s) - parking only removes FUTURE slots' % (tag, rec.get('due'))); continue
        vid = rec['video']; hdr = {'Authorization': 'Bearer ' + access}
        with http('https://www.googleapis.com/youtube/v3/videos?part=status&id=' + vid, headers=hdr) as r:
            items = json.load(r).get('items', [])
        if not items:
            print('  SKIP %s: YouTube does not return video %s' % (tag, vid)); continue
        old = items[0]['status']
        # 2026-12-19, FIRST ATTEMPT FAILED AND THE READ-BACK CAUGHT IT: sending status with no publishAt does NOT
        # clear a schedule. All ten videos came back still private with their original publish times, so nothing was
        # recorded as parked. Google's videos.update reference (checked the same morning) documents how to SET
        # publishAt and nothing about clearing it; the only other route, flipping to unlisted and back, would mark
        # the video as published, and publishAt "can only be set if ... the video has never been published" - a
        # one-way door. So parking uses the documented call: move the publish time to a far-away HOLDING DATE.
        # The video stays private and out of every near slot. It is NOT literally unscheduled: it carries that
        # holding date until someone clears it in YouTube Studio (Visibility -> Private) or reschedules it.
        new = {'privacyStatus': 'private', 'publishAt': HOLD}
        for k in ('license', 'embeddable', 'publicStatsViewable'):
            if k in old: new[k] = old[k]
        if 'selfDeclaredMadeForKids' in old: new['selfDeclaredMadeForKids'] = old['selfDeclaredMadeForKids']
        body = json.dumps({'id': vid, 'status': new}).encode()
        with http('https://www.googleapis.com/youtube/v3/videos?part=status', body,
                  dict(hdr, **{'Content-Type': 'application/json'}), method='PUT') as r:
            json.load(r)
        _q('videos.update')
        # 2026-12-19: the second run set the holding date correctly on all ten, but an IMMEDIATE read-back returned
        # publishAt None and every one was marked FAILED. A separate verify run a minute later showed all ten at the
        # holding date. YouTube's read after a write lags by a few seconds, so read back patiently before judging.
        import time as _t
        for _try in range(6):
            _t.sleep(4)
            with http('https://www.googleapis.com/youtube/v3/videos?part=status&id=' + vid, headers=hdr) as r:
                back = json.load(r)['items'][0]['status']
            if (back.get('publishAt') or '')[:10] == HOLD[:10]:
                break
        if back.get('privacyStatus') != 'private' or (back.get('publishAt') or '')[:10] != HOLD[:10]:
            print('  FAILED %s: YouTube still shows %s / %s' % (tag, back.get('privacyStatus'), back.get('publishAt'))); continue
        parked[tag] = dict(rec, was_due=rec.get('due'), parked_at=now, holding_publishAt=HOLD, why=os.environ.get('PARK_WHY', '').strip() or 'owner 2026-12-19: old style, off the schedule')   # 2026-12-20: PARK_WHY (workflow input why) for any other reason; gh693 was parked as a duplicate and got this old-style text
        parked[tag].pop('due', None); done.pop(tag, None)
        STATE.write_text(json.dumps(state, indent=1) + '\n')
        print('  PARKED %s  %s  (was %s)  %s' % (tag, vid, rec.get('due', '')[:16], (rec.get('title') or '')[:44]))
    print('PARK DONE: %d parked in total, %d still booked' % (len(parked), len(done)))


def _hold(access, vid):
    """Move one video to the holding date (private, off every near slot) and read it back. True when YouTube shows it."""
    import time as _t
    hdr = {'Authorization': 'Bearer ' + access}
    with http('https://www.googleapis.com/youtube/v3/videos?part=status&id=' + vid, headers=hdr) as r:
        items = json.load(r).get('items', [])
    if not items: return False
    old = items[0]['status']; new = {'privacyStatus': 'private', 'publishAt': HOLD}
    for k in ('license', 'embeddable', 'publicStatsViewable', 'selfDeclaredMadeForKids'):
        if k in old: new[k] = old[k]
    with http('https://www.googleapis.com/youtube/v3/videos?part=status', json.dumps({'id': vid, 'status': new}).encode(),
              dict(hdr, **{'Content-Type': 'application/json'}), method='PUT') as r:
        json.load(r)
    _q('videos.update')
    for _try in range(6):
        _t.sleep(4)
        with http('https://www.googleapis.com/youtube/v3/videos?part=status&id=' + vid, headers=hdr) as r:
            back = json.load(r)['items'][0]['status']
        if back.get('privacyStatus') == 'private' and (back.get('publishAt') or '')[:10] == HOLD[:10]:
            return True
    return False


def swap_louder(access, state, tags):
    """SWAP (2026-12-20): replace Shorts that are already SCHEDULED with the same video at the right sound level.
    YouTube cannot change the sound of an uploaded video, so for each booking still in the future: the same file is
    raised to the target (louder()), uploaded with the SAME title, text and publish time, and only when YouTube
    returns the new video is the old one moved to the holding date (parked, private, NOT deleted). The record keeps
    both: done[tag] is the new video with its measured levels, parked['tag@oldVideo'] is the old one.
    A booking whose file is already loud enough is left alone. A booking due within 20 minutes is left alone.
    tags = ['all'] or post ids. Safe to run twice: a swapped booking carries 'lufs_after' and is skipped."""
    done = state.setdefault('done', {}); parked = state.setdefault('parked', {})
    ap = {i.get('id'): i for i in json.loads(APPROVED.read_text())['items'] if i.get('platform') == 'youtube'}
    now = datetime.datetime.now(datetime.timezone.utc)
    edge = (now + datetime.timedelta(minutes=20)).strftime('%Y-%m-%dT%H:%M:%S')
    stamp = now.strftime('%Y-%m-%dT%H:%M:%SZ')
    pick = [t for t, v in sorted(done.items(), key=lambda x: x[1].get('due') or '')
            if (v.get('due') or '') > edge and v.get('video') and (tags == ['all'] or t in tags)]
    n = 0
    for tag in pick:
        rec = done[tag]; item = ap.get(tag)
        if rec.get('lufs_after') is not None:
            print('  KEEP %s: already at %.1f LUFS' % (tag, rec['lufs_after'])); continue
        if not item or not item.get('url'):
            print('  SKIP %s: no file on the approved list' % tag); continue
        with tempfile.TemporaryDirectory() as tmp:               # measure first: do not spend an upload on a loud file
            f = Path(tmp) / 'm.mp4'
            with http(item['url'], headers={'User-Agent': 'ml-yt'}, timeout=600) as r, f.open('wb') as o: o.write(r.read())
            was = lufs(f)
        if was is None:
            print('  SKIP %s: could not measure the sound' % tag); continue
        if was >= LUFS_TARGET - 0.7:
            rec['lufs_before'] = rec['lufs_after'] = was; STATE.write_text(json.dumps(state, indent=1) + '\n')
            print('  KEEP %s: %.1f LUFS, loud enough' % (tag, was)); continue
        desc = item.get('text') or item['title']
        if DESC_TAIL.split()[0].lower() not in desc.lower(): desc += DESC_TAIL
        res = upload(access, item['url'], item['title'], desc, rec['due'])
        if not res.get('id'):
            print('  FAILED %s: no new video returned, the old one stays' % tag); continue
        oldvid = rec['video']
        done[tag] = {'video': res['id'], 'due': rec['due'], 'title': rec.get('title') or item['title'], 'by': 'youtube-api',
                     'lufs_before': LAST_LUFS[0], 'lufs_after': LAST_LUFS[1], 'replaces': oldvid, 'swapped_at': stamp}
        parked['%s@%s' % (tag, oldvid)] = dict(rec, was_due=rec.get('due'), parked_at=stamp, holding_publishAt=HOLD,
                                               why='2026-12-20: replaced by the louder upload %s (owner: Bella too low)' % res['id'],
                                               hold_confirmed=False)
        parked['%s@%s' % (tag, oldvid)].pop('due', None)
        STATE.write_text(json.dumps(state, indent=1) + '\n')    # remember at once: two videos now hold one slot
        ok = _hold(access, oldvid)
        parked['%s@%s' % (tag, oldvid)]['hold_confirmed'] = ok
        STATE.write_text(json.dumps(state, indent=1) + '\n')
        n += 1
        print('  %s %s  new %s (%.1f -> %.1f LUFS)  old %s %s' % ('SWAPPED' if ok else 'SWAPPED BUT OLD ONE STILL ON ITS SLOT', tag, res['id'],
              LAST_LUFS[0] or 0, LAST_LUFS[1] or 0, oldvid, 'parked' if ok else 'NOT parked'))
    # an old video whose move to the holding date was not confirmed is tried again on every run
    for k, v in parked.items():
        if v.get('hold_confirmed') is False and v.get('video'):
            v['hold_confirmed'] = _hold(access, v['video']); STATE.write_text(json.dumps(state, indent=1) + '\n')
            print('  retry park %s: %s' % (k, 'parked' if v['hold_confirmed'] else 'STILL NOT parked'))
    print('SWAP DONE: %d replaced' % n)


def remake(access, state, pairs):
    """REMAKE (2026-12-22, owner voice 1:33 PM CT: the booked slot keeps the best version of the video).
    pairs = [(post id, release tag)]: the release holds a REBUILT final.mp4 of the SAME story (doodles-sb-fix puts it there
    as a loose file). For each booking still more than 20 minutes away: the rebuilt file goes up with the SAME title and
    text into the SAME publish time; only when YouTube returns the new video is the old one moved to the holding date
    (parked, private, NOT deleted). Safe to run twice (from_release = that release means done).
    Not done here: the Instagram and TikTok copies (Buffer) keep the file they were booked with."""
    import subprocess
    done = state.setdefault('done', {}); parked = state.setdefault('parked', {})
    ap = {i.get('id'): i for i in json.loads(APPROVED.read_text())['items'] if i.get('platform') == 'youtube'}
    now = datetime.datetime.now(datetime.timezone.utc); stamp = now.strftime('%Y-%m-%dT%H:%M:%SZ')
    edge = (now + datetime.timedelta(minutes=20)).strftime('%Y-%m-%dT%H:%M:%S'); n = 0
    for tag, rel in pairs:
        rec = done.get(tag); item = ap.get(tag)
        if not rec or (rec.get('due') or '') <= edge: print('  SKIP %s: not booked ahead here' % tag); continue
        if rec.get('from_release') == rel: print('  KEEP %s: already the rebuild from %s (%s)' % (tag, rel, rec.get('video'))); continue
        if not item: print('  SKIP %s: not on the approved list' % tag); continue
        with tempfile.TemporaryDirectory() as tmp:
            r = subprocess.run(['gh', 'release', 'download', rel, '-D', tmp, '-p', 'final.mp4'], capture_output=True, text=True)
            f = Path(tmp) / 'final.mp4'
            if r.returncode or not f.is_file(): print('  SKIP %s: release %s not readable %s' % (tag, rel, r.stderr[-200:])); continue
            title = rec.get('title') or item['title']; desc = item.get('text') or title
            if DESC_TAIL.split()[0].lower() not in desc.lower(): desc += DESC_TAIL
            res = upload(access, f.resolve().as_uri(), title, desc, rec['due'])
        if not res.get('id'): print('  FAILED %s: no new video returned, the old one stays' % tag); continue
        oldvid = rec['video']
        done[tag] = {'video': res['id'], 'due': rec['due'], 'title': title, 'by': 'youtube-api', 'from_release': rel,
                     'lufs_before': LAST_LUFS[0], 'lufs_after': LAST_LUFS[1], 'replaces': oldvid, 'swapped_at': stamp}
        key = '%s@%s' % (tag, oldvid)
        parked[key] = dict(rec, was_due=rec.get('due'), parked_at=stamp, holding_publishAt=HOLD, hold_confirmed=False,
                           why='%s: replaced by the rebuilt upload %s from release %s (pictures remade to match their lines)' % (stamp[:10], res['id'], rel))
        parked[key].pop('due', None); STATE.write_text(json.dumps(state, indent=1) + '\n')
        ok = _hold(access, oldvid); parked[key]['hold_confirmed'] = ok; STATE.write_text(json.dumps(state, indent=1) + '\n')
        n += 1
        print('  %s %s  new %s %r  old %s %s' % ('REMADE' if ok else 'REMADE BUT OLD ONE STILL ON ITS SLOT', tag, res['id'], title,
              oldvid, 'parked' if ok else 'NOT parked'))
    print('REMAKE DONE: %d replaced' % n)


def _pairs(v):
    return [tuple(y.strip() for y in x.split('=', 1)) for x in v.split(',') if '=' in x]


def revoice(access, state, pairs):
    """REVOICE (2026-12-20, owner 1:51 PM CT: ShelfMade back to the Andrew voice, "even the ones scheduled").
    pairs = [(post id, release tag)]: the release holds a NEW build of the same book idea in the Andrew voice (a booked
    Short cannot be re-voiced in place: its script was not saved). For each booking still more than 20 minutes away:
    the new final.mp4 goes up with its own title and text into the SAME publish time; only when YouTube returns the new
    video is the old one moved to the holding date (parked, private, NOT deleted). Safe to run twice (voice 'andrew' = done)."""
    import subprocess, zipfile
    done = state.setdefault('done', {}); parked = state.setdefault('parked', {})
    now = datetime.datetime.now(datetime.timezone.utc); stamp = now.strftime('%Y-%m-%dT%H:%M:%SZ')
    edge = (now + datetime.timedelta(minutes=20)).strftime('%Y-%m-%dT%H:%M:%S'); n = 0
    for tag, rel in pairs:
        rec = done.get(tag)
        if not rec or (rec.get('due') or '') <= edge: print('  SKIP %s: not booked ahead here' % tag); continue
        if rec.get('voice') == 'andrew': print('  KEEP %s: already Andrew (%s)' % (tag, rec.get('video'))); continue
        with tempfile.TemporaryDirectory() as tmp:
            r = subprocess.run(['gh', 'release', 'download', rel, '-D', tmp, '-p', '*.zip'], capture_output=True, text=True)
            zs = list(Path(tmp).glob('*.zip'))
            if r.returncode or not zs: print('  SKIP %s: release %s not readable %s' % (tag, rel, r.stderr[-200:])); continue
            with zipfile.ZipFile(zs[0]) as z: z.extractall(tmp)
            post = (Path(tmp) / 'POST_THIS.txt').read_text().strip().split('\n\n', 1)
            title, desc = post[0].strip(), (post[1].strip() if len(post) > 1 else post[0].strip())
            if DESC_TAIL.split()[0].lower() not in desc.lower(): desc += DESC_TAIL
            res = upload(access, (Path(tmp) / 'final.mp4').resolve().as_uri(), title, desc, rec['due'])
        if not res.get('id'): print('  FAILED %s: no new video returned, the old one stays' % tag); continue
        oldvid = rec['video']
        done[tag] = {'video': res['id'], 'due': rec['due'], 'title': title, 'by': 'youtube-api', 'voice': 'andrew', 'from_release': rel,
                     'lufs_before': LAST_LUFS[0], 'lufs_after': LAST_LUFS[1], 'replaces': oldvid, 'swapped_at': stamp}
        key = '%s@%s' % (tag, oldvid)
        parked[key] = dict(rec, was_due=rec.get('due'), parked_at=stamp, holding_publishAt=HOLD, hold_confirmed=False,
                           why='2026-12-20: replaced by the Andrew-voice upload %s (owner: Bella not interesting, back to Andrew)' % res['id'])
        parked[key].pop('due', None); STATE.write_text(json.dumps(state, indent=1) + '\n')
        ok = _hold(access, oldvid); parked[key]['hold_confirmed'] = ok; STATE.write_text(json.dumps(state, indent=1) + '\n')
        n += 1
        print('  %s %s  new %s %r (%.1f LUFS)  old %s %s' % ('REVOICED' if ok else 'REVOICED BUT OLD ONE STILL ON ITS SLOT', tag, res['id'], title,
              LAST_LUFS[1] or 0, oldvid, 'parked' if ok else 'NOT parked'))
    print('REVOICE DONE: %d replaced' % n)


def _social_retitle(tag, new):
    """2026-12-20 10:50 PM CT: a retitle also fixes the Instagram and TikTok side (approved entries and posts already in
    Buffer), so a corrected title can never stay broken on the other platforms (gh723 did). A failure here is reported,
    never fatal: YouTube is already right."""
    try:
        _root = str(Path(__file__).resolve().parent.parent)
        if _root not in sys.path: sys.path.insert(0, _root)   # run as tools/yt_direct.py, the repo root is not on the path (first run 50731695246)
        from systems.shared.buffer_retitle import retitle_social
        retitle_social(BRAND, tag, new)
    except Exception as e:
        print('BUFFER RETITLE %s failed: %s' % (tag, str(e)[:200]))


def retitle(access, state, pairs):
    """RETITLE (2026-12-20): correct the title of a booked video on YouTube. RETITLE='gh695=Bennett: Habit Shapes Character'.
    First use: gh695 was booked as "Bennet: ..." (the author is Arnold Bennett). Reads the video, writes the new title and
    the same description with the old title replaced, keeps category and schedule, then reads it back from YouTube."""
    for pair in pairs:
        tag, _, new = pair.partition('='); tag, new = tag.strip(), new.strip()
        # 2026-12-20 10:30 PM CT: RETITLE is split on '|', so a Doodles title cannot carry its ' | Leo & Mia' series name in the
        # input (first use dropped it on gh723 and gh707). The series name is added here for Doodles when missing.
        if BRAND == 'doodles' and new and not new.endswith('| Leo & Mia'): new = new + ' | Leo & Mia'
        key = tag if tag in state.get('done', {}) else tag + '-youtube'
        rec = state.get('done', {}).get(key)
        if not rec or not new: print('RETITLE skipped, not booked here:', tag); continue
        vid = rec['video']
        with http('https://www.googleapis.com/youtube/v3/videos?part=snippet&id=' + vid, headers={'Authorization': 'Bearer ' + access}) as r:
            items = json.load(r).get('items', [])
        if not items: print('RETITLE skipped, YouTube does not show', vid); continue
        sn = items[0]['snippet']; old = sn['title']
        if old == new[:100]:
            print('RETITLE %s %s  YouTube already shows %r' % (tag, vid, old))
            if rec.get('title') != old: rec.setdefault('title_before', rec.get('title')); rec['title'] = old; STATE.write_text(json.dumps(state, indent=1) + '\n')
            _social_retitle(tag, new[:100])
            continue
        body = {'id': vid, 'snippet': {'title': new[:100], 'description': sn.get('description', '').replace(old, new), 'categoryId': sn.get('categoryId', '27'),
                                       'defaultLanguage': sn.get('defaultLanguage', 'en')}}
        if sn.get('tags'): body['snippet']['tags'] = sn['tags']
        with http('https://www.googleapis.com/youtube/v3/videos?part=snippet', json.dumps(body).encode(),
                  {'Authorization': 'Bearer ' + access, 'Content-Type': 'application/json'}, 'PUT') as r:
            json.load(r)
        _q('videos.update')
        import time
        for _try in range(6):   # the first run read the OLD title back right after a successful write (run of 2026-12-20): YouTube answers late
            time.sleep(10)
            with http('https://www.googleapis.com/youtube/v3/videos?part=snippet,status&id=' + vid, headers={'Authorization': 'Bearer ' + access}) as r:
                it = json.load(r)['items'][0]
            if it['snippet']['title'] == new[:100]: break
        ok = it['snippet']['title'] == new[:100]
        print('RETITLE %s %s  was %r  YouTube now shows %r  %s %s' % (tag, vid, old, it['snippet']['title'], it['status'].get('privacyStatus'), it['status'].get('publishAt')))
        if ok:
            rec['title_before'] = old; rec['title'] = it['snippet']['title']
            STATE.write_text(json.dumps(state, indent=1) + '\n')
            _social_retitle(tag, new[:100])
        else:
            raise SystemExit('RETITLE not confirmed for ' + tag)


def covers(access, state, which):
    """COVERS (2026-12-20, owner: covers must never look alike, Shorts too): give videos already booked here a cover picked
    by the variety guard, oldest slot first. which = 'all' (every future booking without one) or comma-separated post ids.
    Reads each cover back from YouTube and says whether YouTube shows the picture that was set (pHash distance)."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from systems.shared import variety_guard as vg
    urls = {(i.get('id') or i.get('tag')): i.get('url') for i in json.loads(APPROVED.read_text())['items']}
    if which.strip() == 'check':   # read back only: does YouTube now show the cover that was set?
        for tag, rec in sorted(state.get('done', {}).items(), key=lambda kv: kv[1].get('due', '')):
            c = rec.get('cover')
            if not c or not rec.get('video'): continue
            try:
                with http('https://www.googleapis.com/youtube/v3/videos?part=snippet&id=' + rec['video'], headers={'Authorization': 'Bearer ' + access}) as r:
                    th = json.load(r)['items'][0]['snippet']['thumbnails']
                shown = (th.get('shortsAspectRatio') or th.get('maxres') or th.get('high') or th.get('medium'))['url']
                with http(shown, timeout=60) as r: d = vg.ham(vg.phash(r.read()), int(c['hash'], 16))
                c['youtube_shows_distance'] = d
                print('  CHECK %s %s %s  YouTube shows the set cover: %s (distance %d) %s' % (tag, rec['video'], rec.get('due', '')[:16], 'YES' if d <= 8 else 'NO', d, shown))
                if d > 8 and os.environ.get('COVER_WHERE') == '1':   # which frame of the video does YouTube show instead?
                    from PIL import Image
                    with http(shown, timeout=60) as r: sh = vg.phash(r.read())
                    with tempfile.TemporaryDirectory() as tmp:
                        p = Path(tmp) / 'v.mp4'
                        with http(urls.get(tag), headers={'User-Agent': 'ml-yt'}, timeout=600) as r, p.open('wb') as f: f.write(r.read())
                        fr = vg._frames(p, 21)
                    dur = fr[-1][0] / 0.92 if fr else 1
                    best = min(((vg.ham(vg.phash_img(im), sh), tt) for tt, im in fr), default=(64, 0))
                    print('     YouTube shows the frame nearest %.1f s (%.0f%% of the video), distance %d' % (best[1], 100 * best[1] / dur, best[0]))
            except Exception as e:
                print('  CHECK %s failed: %s' % (tag, str(e)[:100]))
        STATE.write_text(json.dumps(state, indent=1) + '\n'); return
    urls = {(i.get('id') or i.get('tag')): i.get('url') for i in json.loads(APPROVED.read_text())['items']}
    now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M')
    done = state.get('done', {}); want = [x.strip() for x in which.split(',')] if which.strip() != 'all' else None
    todo = sorted([(r.get('due', ''), k) for k, r in done.items() if r.get('video') and (want is None and not r.get('cover') and r.get('due', '') > now or want and k in want)])
    n = 0
    for due, tag in todo:
        rec = done[tag]; url = urls.get(tag) or urls.get(tag.rsplit('-', 1)[0])
        if not url: print('  COVER skipped %s: no source file in the approved list' % tag); continue
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'v.mp4'
            with http(url, headers={'User-Agent': 'ml-yt'}, timeout=600) as r, p.open('wb') as f: f.write(r.read())
            got = vg.set_cover(BRAND, access, rec['video'], p, http)
        if not got: continue
        rec['cover'] = got; n += 1
        try:
            with http('https://www.googleapis.com/youtube/v3/videos?part=snippet&id=' + rec['video'], headers={'Authorization': 'Bearer ' + access}) as r:
                th = json.load(r)['items'][0]['snippet']['thumbnails']
            shown = (th.get('shortsAspectRatio') or th.get('maxres') or th.get('high') or th.get('medium'))['url']
            with http(shown, timeout=60) as r: d = vg.ham(vg.phash(r.read()), int(got['hash'], 16))
            rec['cover']['youtube_shows_distance'] = d
            print('  COVER %s %s %s  YouTube now shows it: %s (distance %d)' % (tag, rec['video'], due[:16], 'YES' if d <= 8 else 'NO', d))
        except Exception as e:
            print('  COVER %s set; read-back failed: %s' % (tag, str(e)[:100]))
        STATE.write_text(json.dumps(state, indent=1) + '\n')
    print('COVERS DONE: %d set' % n)


def main():
    state = json.loads(STATE.read_text()) if STATE.is_file() else {'done': {}}
    if os.environ.get('COVERS', '').strip():
        covers(token(), state, os.environ['COVERS']); return
    if os.environ.get('RETITLE', '').strip():
        retitle(token(), state, [x for x in os.environ['RETITLE'].split('|') if x.strip()]); return
    if os.environ.get('REMAKE', '').strip():
        remake(token(), state, _pairs(os.environ['REMAKE'])); return
    if os.environ.get('REVOICE', '').strip():
        revoice(token(), state, [tuple(y.strip() for y in x.split('=', 1)) for x in os.environ['REVOICE'].split(',') if '=' in x]); return
    if os.environ.get('SWAP', '').strip():
        if LUFS_TARGET is None: raise SystemExit('no sound target for brand %s' % BRAND)
        swap_louder(token(), state, [t.strip() for t in os.environ['SWAP'].split(',') if t.strip()]); return
    if os.environ.get('PARK', '').strip():
        park(token(), state, [t.strip() for t in os.environ['PARK'].split(',') if t.strip()]); return
    if os.environ.get('VERIFY') == '1':
        verify(token(), state); return
    now = datetime.datetime.now(datetime.timezone.utc)
    booked_ahead = sum(1 for v in state.get('done', {}).values()
                       if (v.get('due') or '') > now.strftime('%Y-%m-%dT%H:%M:%S'))
    todo = waiting()
    room = max(0, AHEAD - booked_ahead)
    # GAP_FILL 2026-12-20: a slot emptied INSIDE the booked window (a repeat parked, a Buffer post taken back) was never refilled,
    # because room only counts how many are booked, not where. MindLore Dec 21 9 PM CT sat empty with 4 approved videos
    # waiting ("room for 0", run 50672991496). Empty slots up to the last booked time are always room.
    last = max([v.get('due') or '' for v in state.get('done', {}).values()] or [''])
    if last:
        gaps = [z for z in free_slots(state, now, 200) if z <= last]
        room = max(room, len(gaps))
    print('%s: waiting %d | already booked ahead %d | room for %d' % (BRAND, len(todo), booked_ahead, room))
    if not todo or not room:
        print('nothing to do'); return
    slots = free_slots(state, now, room)
    access = token() if LIVE else None
    # 2026-12-20 REPEAT GUARD (systems/shared/repeat_guard.py): a video that repeats one already posted or booked on this
    # channel (same topic within repeat_days, or too many by one author in a week) is not booked now; the slot goes to
    # the next waiting video. Nothing is deleted; the held video is checked again on every run. Reasons in state['held_repeat'].
    hist = repeat_history(state)
    picked = []
    for item in todo:
        if len(picked) >= min(room, len(slots)): break
        why = repeat_check(BRAND, item.get('title') or '', slots[len(picked)], hist)
        if not why:
            why = variety_title(item.get('title') or '', slots[len(picked)], hist, now)
        if why:
            state.setdefault('held_repeat', {})[item['id']] = {'title': item.get('title'), 'why': why, 'checked': now.strftime('%Y-%m-%dT%H:%MZ')}
            print('  HOLD (repeat) %s %s: %s' % (item['id'], (item.get('title') or '')[:50], why)); continue
        state.get('held_repeat', {}).pop(item['id'], None)
        picked.append(item); hist.append((slots[len(picked) - 1], item.get('title') or '', item['id']))
    if LIVE and state.get('held_repeat') is not None: STATE.write_text(json.dumps(state, indent=1) + '\n')
    for item, due in zip(picked, slots):
        tag = item['id']; title = item['title']
        desc = (item.get('text') or title)
        if DESC_TAIL.split()[0].lower() not in desc.lower():
            desc = desc + DESC_TAIL
        local = datetime.datetime.fromisoformat(due.replace('Z', '+00:00')).astimezone(TZ).strftime('%a %d %b %H:%M')
        print('%s  %s  %s' % (local, tag, title[:60]))
        if not LIVE:
            continue
        try:
            res = upload(access, item['url'], title, desc, due)
        except Exception as e:
            if type(e).__name__ not in ('VoiceRefused', 'RulesRefused'): raise
            # 2026-12-20 voice gate, 2026-12-21 YouTube rules gate: kept off the schedule (not deleted); the slot is filled by the next run
            _k = 'held_rules' if type(e).__name__ == 'RulesRefused' else 'held_voice'
            state.setdefault(_k, {})[tag] = {'title': title, 'why': str(e), 'checked': now.strftime('%Y-%m-%dT%H:%MZ')}
            STATE.write_text(json.dumps(state, indent=1) + '\n'); print('   HOLD (%s) %s: %s' % ('rules' if _k == 'held_rules' else 'voice', tag, e)); continue
        except VoiceRefused as e:   # unreachable since 2026-12-21 (handled above); kept so the old record shape stays documented
            state.setdefault('held_voice', {})[tag] = {'title': title, 'why': str(e), 'checked': now.strftime('%Y-%m-%dT%H:%MZ')}
            STATE.write_text(json.dumps(state, indent=1) + '\n'); print('   HOLD (voice) %s: %s' % (tag, e)); continue
        state.setdefault('done', {})[tag] = {'video': res.get('id'), 'due': due, 'title': title, 'by': 'youtube-api'}
        if LAST_COVER[0]: state['done'][tag]['cover'] = LAST_COVER[0]; LAST_COVER[0] = None
        if LAST_LUFS[0] is not None: state['done'][tag].update(lufs_before=LAST_LUFS[0], lufs_after=LAST_LUFS[1])
        STATE.parent.mkdir(parents=True, exist_ok=True)
        STATE.write_text(json.dumps(state, indent=1) + '\n')
        print('   SCHEDULED https://youtu.be/%s' % res.get('id'))
    print('LIVE: booked %d' % len(picked) if LIVE else 'DRY RUN - nothing uploaded')


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        if type(e).__name__ != 'CapReached': raise
        # 2026-12-20: the daily upload cap is not a fault. Everything uploaded so far is saved in the state file after each upload;
        # the next run continues with the nearest slots first.
        print('CAP REACHED:', e)
