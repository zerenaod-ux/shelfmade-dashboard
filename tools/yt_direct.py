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
import datetime, json, os, sys, tempfile, urllib.error, urllib.parse, urllib.request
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
                  'tail': '\n\n#shelfmade #books #reading #Shorts'},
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
AHEAD = int(os.environ.get('AHEAD', '14'))   # bookings held open at once: a week at two a day
TZ = ZoneInfo('America/Chicago')
LIVE = os.environ.get('LIVE') == '1'
DESC_TAIL = C['tail']


def http(url, data=None, headers=None, method=None, timeout=300):
    try:
        return urllib.request.urlopen(urllib.request.Request(url, data, headers or {}, method=method), timeout=timeout)
    except urllib.error.HTTPError as e:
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


def upload(access, url, title, description, publish_at):
    meta = {'snippet': {'title': title[:100], 'description': description[:4900], 'categoryId': '27', 'defaultLanguage': 'en'},
            'status': {'privacyStatus': 'private', 'publishAt': publish_at,
                       'selfDeclaredMadeForKids': False, 'containsSyntheticMedia': True}}
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'v.mp4'
        with http(url, headers={'User-Agent': 'ml-yt'}, timeout=600) as r, p.open('wb') as f:
            f.write(r.read())
        size = p.stat().st_size
        with http('https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status',
                  json.dumps(meta).encode(),
                  {'Authorization': 'Bearer ' + access, 'Content-Type': 'application/json',
                   'X-Upload-Content-Type': 'video/mp4', 'X-Upload-Content-Length': str(size)}) as r:
            session = r.headers['Location']
        with p.open('rb') as f, http(session, f, {'Authorization': 'Bearer ' + access, 'Content-Type': 'video/mp4',
                                                  'Content-Length': str(size)}, 'PUT', 1800) as r:
            return json.load(r)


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
        parked[tag] = dict(rec, was_due=rec.get('due'), parked_at=now, holding_publishAt=HOLD, why='owner 2026-12-19: old style, off the schedule')
        parked[tag].pop('due', None); done.pop(tag, None)
        STATE.write_text(json.dumps(state, indent=1) + '\n')
        print('  PARKED %s  %s  (was %s)  %s' % (tag, vid, rec.get('due', '')[:16], (rec.get('title') or '')[:44]))
    print('PARK DONE: %d parked in total, %d still booked' % (len(parked), len(done)))


def main():
    state = json.loads(STATE.read_text()) if STATE.is_file() else {'done': {}}
    if os.environ.get('PARK', '').strip():
        park(token(), state, [t.strip() for t in os.environ['PARK'].split(',') if t.strip()]); return
    if os.environ.get('VERIFY') == '1':
        verify(token(), state); return
    now = datetime.datetime.now(datetime.timezone.utc)
    booked_ahead = sum(1 for v in state.get('done', {}).values()
                       if (v.get('due') or '') > now.strftime('%Y-%m-%dT%H:%M:%S'))
    todo = waiting()
    room = max(0, AHEAD - booked_ahead)
    print('%s: waiting %d | already booked ahead %d | room for %d' % (BRAND, len(todo), booked_ahead, room))
    if not todo or not room:
        print('nothing to do'); return
    slots = free_slots(state, now, room)
    access = token() if LIVE else None
    for item, due in zip(todo[:room], slots):
        tag = item['id']; title = item['title']
        desc = (item.get('text') or title)
        if DESC_TAIL.split()[0].lower() not in desc.lower():
            desc = desc + DESC_TAIL
        local = datetime.datetime.fromisoformat(due.replace('Z', '+00:00')).astimezone(TZ).strftime('%a %d %b %H:%M')
        print('%s  %s  %s' % (local, tag, title[:60]))
        if not LIVE:
            continue
        res = upload(access, item['url'], title, desc, due)
        state.setdefault('done', {})[tag] = {'video': res.get('id'), 'due': due, 'title': title, 'by': 'youtube-api'}
        STATE.parent.mkdir(parents=True, exist_ok=True)
        STATE.write_text(json.dumps(state, indent=1) + '\n')
        print('   SCHEDULED https://youtu.be/%s' % res.get('id'))
    print('LIVE: booked %d' % min(room, len(todo), len(slots)) if LIVE else 'DRY RUN - nothing uploaded')


if __name__ == '__main__':
    main()
