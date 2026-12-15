"""Geary Town FULL episodes straight to YouTube (owner 2026-12-15: "full video goes direct with the YouTube API, Shorts
always through Buffer", the same rule as ShelfMade, MindLore and Doodles).

Uses the same Google API app as the other channels (secrets YT_CLIENT_ID, YT_CLIENT_SECRET) with the Geary Town
channel's own key YT_REFRESH_TOKEN_GEARY. The token must belong to channel UCj9nEDXYrXoy4jGYrs9PRNA, or nothing is uploaded.
Approved = a Geary Town review card Naod approved (content-engine review index folder "saved", videos.json channel
geary-town). The episode file is the same one the review card plays (GitHub Pages).
Every upload: made for kids (selfDeclaredMadeForKids), category Education (27), altered/synthetic content disclosed
(the voices are AI made), scheduled private -> public at the slot. Slots: Mon/Wed/Fri 07:30 America/Chicago, one full
episode a day at most; a day that already holds a Geary Town upload is skipped.
State: kids_engine/yt_state.json (never uploads twice). DRY-RUN unless PUBLISH_LIVE=1.
Shorts are posted only by content-engine publish/kids_publisher.py through Buffer."""
import datetime, json, os, sys, tempfile, urllib.error, urllib.parse, urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

B = Path(__file__).resolve().parent
STATE = B / 'yt_state.json'
CHANNEL = 'UCj9nEDXYrXoy4jGYrs9PRNA'
TZ = ZoneInfo('America/Chicago')
RAW = 'https://raw.githubusercontent.com/zerenaod-ux/content-engine/main/'
LIVE = os.environ.get('PUBLISH_LIVE') == '1'
SLOT_TIME = (7, 30)   # owner 2026-12-15 11:41 AM: a full episode EVERY OTHER DAY (ep001 Tue 15 -> ep002 Thu 17 -> ep003 Sat 19 ...)
GAP_DAYS = 2
SHORT_TIMES = ((11, 30), (15, 40))   # owner: two Shorts a day, about four hours apart, posted by the YouTube API (Buffer allows 1 a day)
FOOTER = ('\n\nGeary Town: gentle 3D stories for little learners ages 2 to 5. Learn colors, numbers, shapes, feelings and '
          'kindness with Geary and his vehicle friends.\n\nAnimation made with computer tools by Geary Town.\n\n#GearyTown #KidsLearning #Preschool')


def http(url, data=None, headers=None, method=None, timeout=300):
    req = urllib.request.Request(url, data, headers or {}, method=method)
    try:
        return urllib.request.urlopen(req, timeout=timeout)
    except urllib.error.HTTPError as e:
        raise RuntimeError('HTTP %s %s' % (e.code, e.read(400).decode('utf-8', 'replace')))


def getjson(url):
    with http(url, headers={'User-Agent': 'geary-yt'}) as r: return json.load(r)


def load(p, d):
    try: return json.loads(Path(p).read_text())
    except (OSError, ValueError): return d


def waiting(state, index, videos):
    vids = {v['tag']: v for v in videos if v.get('channel') == 'geary-town'}
    items = sorted((i for i in index.get('items', []) if i.get('folder') == 'saved' and i.get('tag') in vids), key=lambda i: i.get('reviewed_at', ''))
    return [vids[i['tag']] for i in items if i['tag'] not in state['done']]


def next_slot(taken_days, now):
    t = now.astimezone(TZ) + datetime.timedelta(minutes=30)
    for off in range(0, 21):
        d = (t + datetime.timedelta(days=off)).date()
        if taken_days and d < max(taken_days) + datetime.timedelta(days=GAP_DAYS): continue
        if d in taken_days: continue
        s = datetime.datetime(d.year, d.month, d.day, *SLOT_TIME, tzinfo=TZ)
        if s >= t: return d, s.astimezone(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.000Z')
    raise RuntimeError('no free slot in 3 weeks')


def token():
    body = urllib.parse.urlencode({'client_id': os.environ['YT_CLIENT_ID'], 'client_secret': os.environ['YT_CLIENT_SECRET'],
                                   'refresh_token': os.environ['YT_REFRESH_TOKEN_GEARY'], 'grant_type': 'refresh_token'}).encode()
    with http('https://oauth2.googleapis.com/token', body, {'Content-Type': 'application/x-www-form-urlencoded'}) as r:
        return json.load(r)['access_token']


def check_channel(access):
    with http('https://www.googleapis.com/youtube/v3/channels?part=id&mine=true', headers={'Authorization': 'Bearer ' + access}) as r:
        ids = [i['id'] for i in json.load(r).get('items', [])]
    if ids != [CHANNEL]: raise RuntimeError('YT_REFRESH_TOKEN_GEARY is not for the Geary Town channel: %s' % ids)


def upload(access, path, title, desc, publish_at):
    size = Path(path).stat().st_size
    status = {'privacyStatus': 'private', 'publishAt': publish_at} if publish_at else {'privacyStatus': 'public'}   # None = public now
    meta = {'snippet': {'title': title, 'description': desc, 'categoryId': '27', 'defaultLanguage': 'en', 'defaultAudioLanguage': 'en'},
            'status': {**status, 'selfDeclaredMadeForKids': True, 'containsSyntheticMedia': True}}
    with http('https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status', json.dumps(meta).encode(),
              {'Authorization': 'Bearer ' + access, 'Content-Type': 'application/json', 'X-Upload-Content-Type': 'video/mp4',
               'X-Upload-Content-Length': str(size)}) as r:
        session = r.headers['Location']
    with Path(path).open('rb') as f:
        with http(session, f, {'Authorization': 'Bearer ' + access, 'Content-Type': 'video/mp4', 'Content-Length': str(size)}, 'PUT', 1800) as r:
            return json.load(r)


def short_slots(taken, start_day, now):
    """Free Short times (UTC strings) from the episode's day on: 11:30 and 15:40 Chicago, two a day, never before now."""
    out = []
    for off in range(0, 30):
        d = start_day + datetime.timedelta(days=off)
        for h, m in SHORT_TIMES:
            s = datetime.datetime(d.year, d.month, d.day, h, m, tzinfo=TZ)
            z = s.astimezone(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.000Z')
            if s > now + datetime.timedelta(minutes=30) and z not in taken: out.append(z)
    return out


def schedule_shorts(access, item, state, day, now):
    """Upload the episode's one-minute parts (videos.json "shorts") private, each going public at the next free Short time."""
    urls = item.get('shorts') or []; sh = state.setdefault('shorts', {})
    taken = {v.get('due') for v in sh.values()}
    # an episode's parts start right after the episode (its own day at 11:30 is before nothing: the episode goes out at 7:30)
    free = short_slots(taken, day, now)
    for k, u in enumerate(urls, 1):
        key = f"{item['tag']}/short-part{k}"
        if key in sh or not free: continue
        due = free.pop(0); title = f"{item.get('title', 'Geary Town')} (Part {k} of {len(urls)}) #Shorts"[:100]
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 's.mp4'
            with http(u, headers={'User-Agent': 'geary-yt'}, timeout=600) as r, p.open('wb') as f: f.write(r.read())
            res = upload(access, p, title, item.get('title', '') + f' (Part {k} of {len(urls)})' + FOOTER + ' #Shorts', due)
        sh[key] = {'video': res.get('id'), 'due': due, 'by': 'youtube-api'}
        STATE.write_text(json.dumps(state, indent=1) + '\n'); print('SHORT', key, 'goes public', due)


def main(now=None):
    now = now or datetime.datetime.now(datetime.timezone.utc)
    if os.environ.get('YT_CHECK') == '1':   # key check only: token works and belongs to Geary Town; uploads nothing
        if not os.environ.get('YT_REFRESH_TOKEN_GEARY'): print('CHECK: no YT_REFRESH_TOKEN_GEARY secret'); return 1
        access = token(); check_channel(access); print('CHECK OK: the key works and belongs to Geary Town', CHANNEL)
        ids = os.environ.get('YT_STATUS_IDS', '')
        if ids:
            with http('https://www.googleapis.com/youtube/v3/videos?part=status&id=' + ids, headers={'Authorization': 'Bearer ' + access}) as r:
                for it in json.load(r).get('items', []): print('STATUS', it['id'], it['status'].get('privacyStatus'), it['status'].get('publishAt'))
        return 0
    state = load(STATE, {'done': {}})
    if os.environ.get('YT_RESCHEDULE'):   # "id=2026-12-15T21:40:00Z,id=..." -> private, goes public at that time; "id=public" -> public now
        access = token(); check_channel(access)
        for pair in os.environ['YT_RESCHEDULE'].split(','):
            vid, when = pair.split('=', 1)
            with http('https://www.googleapis.com/youtube/v3/videos?part=status&id=' + vid, headers={'Authorization': 'Bearer ' + access}) as r:
                st = json.load(r)['items'][0]['status']
            st = {k: st[k] for k in ('privacyStatus', 'selfDeclaredMadeForKids', 'containsSyntheticMedia', 'license', 'embeddable', 'publicStatsViewable') if k in st}
            st.update({'privacyStatus': 'public'} if when == 'public' else {'privacyStatus': 'private', 'publishAt': when})
            try:
                with http('https://www.googleapis.com/youtube/v3/videos?part=status', json.dumps({'id': vid, 'status': st}).encode(),
                          {'Authorization': 'Bearer ' + access, 'Content-Type': 'application/json'}, 'PUT') as r:
                    print('RESCHEDULED', vid, json.load(r)['status'])
            except RuntimeError as e: print('RESCHEDULE FAILED', vid, str(e)[:300])
        return 0
    if os.environ.get('YT_SHORTS_NOW'):   # owner 2026-12-15: post an episode's Shorts (its one-minute parts) public right now
        tag = os.environ['YT_SHORTS_NOW']; v = next(x for x in getjson(RAW + 'data/scenes/videos.json') if x.get('tag') == tag)
        access = token(); check_channel(access); urls = v.get('shorts') or []
        for k, u in enumerate(urls, 1):
            key = f'{tag}/short-part{k}'
            if key in state.setdefault('shorts', {}): print('already up', key); continue
            title = f"{v['title']} (Part {k} of {len(urls)}) #Shorts"[:100]
            with tempfile.TemporaryDirectory() as tmp:
                p = Path(tmp) / 's.mp4'
                with http(u, headers={'User-Agent': 'geary-yt'}, timeout=600) as r, p.open('wb') as f: f.write(r.read())
                res = upload(access, p, title, v['title'] + f' (Part {k} of {len(urls)})' + FOOTER + ' #Shorts', None)
            state['shorts'][key] = {'video': res.get('id'), 'at': now.isoformat(timespec='seconds'), 'by': 'youtube-api'}
            STATE.write_text(json.dumps(state, indent=1) + '\n'); print('SHORT UP', key, 'https://youtube.com/shorts/' + str(res.get('id')))
        return 0
    todo = waiting(state, getjson(RAW + 'data/scenes/review/index.json'), getjson(RAW + 'data/scenes/videos.json'))
    taken = {datetime.date.fromisoformat(v['day']) for v in state['done'].values() if v.get('day')}
    print('%s: approved Geary Town episodes waiting: %d' % ('LIVE' if LIVE else 'DRY-RUN', len(todo)))
    if not todo: return 0
    item = todo[0]; day, when = next_slot(taken, now)
    title = (item.get('title') or 'Geary Town').strip()[:85] + ' | Geary Town'
    print('next:', item['tag'], title, '->', when)
    if not LIVE: return 0
    if not os.environ.get('YT_REFRESH_TOKEN_GEARY'): print('No YT_REFRESH_TOKEN_GEARY secret yet: nothing uploaded'); return 1
    access = token(); check_channel(access)
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'ep.mp4'
        with http(item['video'], headers={'User-Agent': 'geary-yt'}, timeout=900) as r, p.open('wb') as f: f.write(r.read())
        res = upload(access, p, title, title + FOOTER, when)
    state['done'][item['tag']] = {'video': res.get('id'), 'at': when, 'day': day.isoformat(), 'by': 'youtube-api'}
    STATE.write_text(json.dumps(state, indent=1) + '\n')
    schedule_shorts(access, item, state, day, now)
    STATE.write_text(json.dumps(state, indent=1) + '\n')
    print('uploaded', res.get('id'), 'scheduled', when)
    return 0


if __name__ == '__main__':
    sys.exit(main())
