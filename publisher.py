"""GitHub publisher for ShelfMade Shorts. DRY-RUN unless PUBLISH_LIVE=1.
Reads publish/queue.json (approved posts exported by the Mac), looks at what Buffer already holds, and gives each free slot to the next post.
Same rules as the Mac studio: slots per platform (posting-slots.json), cap buffer_queue_limit scheduled posts per channel, never double-post
(publish/state.json remembers every post id handed to Buffer)."""
import json, os, re, sys, datetime, urllib.request, urllib.error
from pathlib import Path
from zoneinfo import ZoneInfo

B = Path(__file__).resolve().parent
BRAND = os.environ.get('PUBLISH_BRAND', 'shelfmade')
SUF = '' if BRAND == 'shelfmade' else '-' + BRAND
# 2026-12-16 channel study: Doodles is a comedy cartoon but was uploaded as Education (27). YouTube uses the category to
# understand a video; Doodles now goes up as Comedy (23). The other brands stay Education.
YT_CATEGORY = '23' if BRAND == 'doodles' else '27'   # mindlore -> posting-slots-mindlore.json, doodles -> posting-slots-doodles.json
CFG = json.loads((B / ('posting-slots%s.json' % SUF)).read_text())
CHANNELS = {
    'shelfmade': {'youtube': '6acef48c778b240e2f0201d8', 'instagram': '6acef38d778b240e2f01f97b', 'tiktok': '6acef41b778b240e2f01fe44'},
    'mindlore': {'youtube': '6ad2d9d4778b240e2f33343d', 'instagram': '6ad2d979778b240e2f3330c9', 'tiktok': '6ad2da89778b240e2f333abd'},
    'doodles': {'youtube': '6adecc262f1f5ed648d31a5c', 'instagram': '6adecbdb2f1f5ed648d318e9', 'tiktok': '6adecb442f1f5ed648d31611'},
}[BRAND]
LIVE = os.environ.get('PUBLISH_LIVE') == '1'
TOKEN = os.environ.get('BUFFER_TOKEN', '').strip()
STATE = B / 'publish' / ('state%s.json' % SUF)
MAX_CREATES = int(os.environ.get('PUBLISH_MAX', '12'))   # keeps the Buffer allowance safe per run



# 2026-12-20: variety guard for Buffer posts: the cover frame differs from this brand's recent social covers (was 1000 ms always)
_OFFSETS = {}
def _offset(url):
    if url not in _OFFSETS:
        try:
            import sys as _s; _s.path.insert(0, str(Path(__file__).resolve().parent))
            from systems.shared import variety_guard as _vg
            ms, d, note = _vg.social_offset(BRAND, url)
            print('   cover frame:', ms, 'ms,', note, 'distance', d, flush=True)
        except Exception as e:
            ms = 1000; print('   cover frame: kept 1000 ms:', str(e)[:120], flush=True)
        _OFFSETS[url] = ms
    return _OFFSETS[url]

def api(doc, variables=None):
    req = urllib.request.Request('https://api.buffer.com', json.dumps({'query': doc, 'variables': variables or {}}).encode(),
                                 {'Authorization': 'Bearer ' + TOKEN, 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        return json.load(e)


def load(p, d):
    try:
        return json.loads(Path(p).read_text())
    except (OSError, ValueError):
        return d


DAILY_MAX = {'youtube': 1}   # 2026-12-16: Buffer now allows only 1 YouTube post per channel per day (its own error said so)


def _days(iso):
    """The UTC day and the local day of a slot. Buffer's day may be either, so a slot must fit both."""
    t = datetime.datetime.strptime(iso[:19], '%Y-%m-%dT%H:%M:%S').replace(tzinfo=datetime.timezone.utc)
    return ('u' + t.date().isoformat(), 'l' + t.astimezone(ZoneInfo(CFG.get('timezone', 'America/Chicago'))).date().isoformat())


def day_full(platform, slot, taken, full=()):
    """True when the slot's day already holds the most posts Buffer allows (or Buffer said that day is full)."""
    cap = DAILY_MAX.get(platform)
    if not cap:
        return False
    days = _days(slot)
    if any(d in full for d in days):
        return True
    return any(sum(1 for x in taken if d in _days(x)) >= cap for d in days)


def free_slots(platform, taken, now, full=()):
    tz = ZoneInfo(CFG.get('timezone', 'America/Chicago'))
    earliest = now.astimezone(tz) + datetime.timedelta(minutes=int(CFG.get('min_lead_minutes', 10)))
    out = []
    for off in range(0, 15):
        day = (now.astimezone(tz) + datetime.timedelta(days=off)).date()
        for t in CFG['slots'].get(platform, []):
            h, m = [int(x) for x in t.split(':')]
            s = datetime.datetime(day.year, day.month, day.day, h, m, tzinfo=tz)
            if s >= earliest:
                out.append(s.astimezone(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.000Z'))
    return [s for s in sorted(out) if s not in taken and not day_full(platform, s, taken, full)]


def fair_daily_plan(plan, room):
    """Choose the soonest due posts across networks before applying the daily cap.

    Sorting by due time prevents the dictionary/network iteration order from
    consuming the whole daily allowance on YouTube before TikTok gets a slot.
    """
    ordered = sorted(plan, key=lambda row: (row[2], row[0]))
    return ordered[:max(0, int(room))]


def creative_first(waiting):
    """Owner 2026-12-14 (7:26 PM CT): videos made in the new creative look post FIRST, before any older-style video still
    waiting; the rest keep their order (stable sort). A video is creative when its approved item says style=creative
    (STYLE.txt in the build zip, carried by review_publish/review_decide) or, for MindLore, when gh_story_short.py listed
    its title in data/mindlore/creative-titles.json. Posts already in Buffer are never moved or cancelled."""
    ct = set(load(B / 'data' / 'mindlore' / 'creative-titles.json', [])) if BRAND == 'mindlore' else set()
    # 2026-12-16 breakout follow-ups (breakout.py) post first of all, while the winner's topic is hot
    hf = B / ('data/mindlore/story-shorts.json' if BRAND == 'mindlore' else 'data/story-shorts-%s.json' % BRAND)
    bt = {str(i.get('title', '')).strip() for i in load(hf, {'items': []}).get('items', []) if i.get('breakout')}
    return sorted(waiting, key=lambda i: (str(i.get('title', '')).strip() not in bt, not (i.get('style') == 'creative' or str(i.get('title', '')).strip() in ct)))


def is_creative(i, ct):
    return i.get('style') == 'creative' or str(i.get('title', '')).strip() in ct


def style_filter(waiting, cfg, ct, brand='', plat=''):
    """Which approved videos may go to Buffer. Old style only when no new-style video waits (backup, owner 2026-12-15).
    2026-12-20 NEW STYLE ONLY, the Buffer side. Owner 2026-12-19 7:31 PM CT about ShelfMade: "Park them somewhere that they
    cannot be scheduled and posted automatically ... we'll just focus on the new style". That day only the direct YouTube
    path (tools/yt_direct.py NEW_ONLY) was closed; this path still fell back to the old look the moment no new-style video
    was waiting, on YouTube, Instagram and TikTok alike. With "new_style_only": true in the brand's posting config an
    old-style video is never handed to Buffer on any platform. Nothing is deleted: the videos stay approved in the record.
    Bring the old look back: set "new_style_only" to false. Tested in systems/shelfmade/tests/test_publisher_style_filter.py."""
    new = [i for i in waiting if is_creative(i, ct)]
    if new and cfg.get('old_style_backup', True): waiting = new
    if cfg.get('new_style_only', False):
        oldn = len(waiting) - len(new)
        if oldn: print('NEW STYLE ONLY (%s %s): %d old-style approved videos stay parked, not booked' % (brand, plat, oldn))
        waiting = new
    return waiting


def backup_old(state, q, now, ct):
    """Owner 2026-12-15 11:51 AM: old-style videos are a BACKUP. Booked old-style posts that are not due in the next
    90 minutes come back out of Buffer (deletePost) and return to the waiting line; they post only when no new-style
    video is waiting for that platform. Nothing is deleted from the archive."""
    if not (LIVE and TOKEN): return 0
    by_id = {i['id']: i for i in q['items']}; n = 0
    soon = (now + datetime.timedelta(minutes=90)).strftime('%Y-%m-%dT%H:%M:%S')
    for plat in CHANNELS:   # only as many old posts as there are new-style videos waiting for this platform (no churn)
        new_wait = sum(1 for i in q['items'] if i['platform'] == plat and i['id'] not in state['done'] and is_creative(i, ct))
        olds = sorted([(v.get('due', ''), k) for k, v in state['done'].items() if by_id.get(k, {}).get('platform') == plat
                       and not is_creative(by_id[k], ct) and v.get('remote') and v.get('due', '')[:19] > soon])
        for due, k in olds[:new_wait]:
            v = state['done'][k]
            r = api('mutation($i:DeletePostInput!){deletePost(input:$i){__typename ... on MutationError{message}}}', {'i': {'id': v['remote']}})
            tn = ((r.get('data') or {}).get('deletePost') or {}).get('__typename')
            if tn and tn != 'MutationError' or 'not found' in json.dumps(r).lower():
                state.setdefault('backup', {})[k] = state['done'].pop(k); n += 1; print('  back to backup:', k, due)
            else: print('  could not take back', k, json.dumps(r)[:200])
    if n: STATE.write_text(json.dumps(state, indent=1))
    return n


def take_back_repeats(state, prefixes, why):
    """2026-12-20 REPEAT GUARD: posts Buffer holds for these videos (all platforms, not due in the next 90 minutes) come
    back out of Buffer (deletePost, the same call backup_old uses) and are kept in state['parked_repeat'] with the reason.
    Nothing is deleted from the archive. They are never booked again while listed there; remove the record to bring one back."""
    if not (LIVE and TOKEN) or not prefixes: return 0
    soon = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=90)).strftime('%Y-%m-%dT%H:%M:%S'); n = 0
    for k in [k for k in list(state['done']) if k.split('-')[0] in prefixes]:
        v = state['done'][k]
        if not (isinstance(v, dict) and v.get('remote') and v.get('due', '')[:19] > soon):
            print('  repeat take-back skipped (posted, due within 90 min, or not in Buffer):', k, v.get('due') if isinstance(v, dict) else v); continue
        r = api('mutation($i:DeletePostInput!){deletePost(input:$i){__typename ... on MutationError{message}}}', {'i': {'id': v['remote']}})
        tn = ((r.get('data') or {}).get('deletePost') or {}).get('__typename')
        if tn and tn != 'MutationError' or 'not found' in json.dumps(r).lower():
            state.setdefault('parked_repeat', {})[k] = dict(state['done'].pop(k), was_due=v.get('due'), why=why,
                                                           parked_at=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'))
            n += 1; print('  REPEAT taken out of Buffer:', k, v.get('due'), '-', why)
        else: print('  could not take back', k, json.dumps(r)[:200])
    if n: STATE.write_text(json.dumps(state, indent=1))
    return n


def repeat_history(state, q):
    """(when, title, id) of YouTube posts this channel has had or holds: Buffer records plus direct bookings."""
    by_id = {i['id']: i for i in q['items']}
    out = [(v['due'], by_id[k].get('title') or '', k) for k, v in state['done'].items()
           if isinstance(v, dict) and v.get('due') and k in by_id and by_id[k].get('platform') == 'youtube']
    _st = load(B / 'data' / BRAND / 'yt-api-state.json', {})
    out += [(v['due'], v.get('title') or '', k) for k, v in (_st.get('done') or {}).items() if isinstance(v, dict) and v.get('due') and v.get('title')]
    return out


def repeat_check(title, slot, hist):
    try:
        from systems.shared.repeat_guard import check
        return check(BRAND, title, slot, hist)
    except Exception as e:   # the guard must never stop posting
        print('repeat guard skipped:', str(e)[:120]); return None


def direct_youtube():
    """Shorts tools/yt_direct.py already booked straight on YouTube: ({post id}, [due times]). 2026-12-18: both posters read
    the same approved list, so without this Buffer would post the same Short to YouTube a second time."""
    _st = load(B / 'data' / BRAND / 'yt-api-state.json', {})
    done = _st.get('done') or {}
    # 2026-12-19: PARKED videos (tools/yt_direct.py park(), owner took them off the schedule) are no longer in 'done'.
    # Without this line Buffer would see them as never posted and put them on YouTube itself.
    return set(done) | set(_st.get('parked') or {}), [v['due'] for v in done.values() if isinstance(v, dict) and v.get('due')]


def main():
    q = load(B / 'publish' / 'queue.json', {'items': []}) if BRAND == 'shelfmade' else {'items': []}
    q['items'] = list(q.get('items', [])) + list(load(B / 'publish' / ('approved%s.json' % SUF), {'items': []}).get('items', []))
    _k = set(); _u = []
    for _i in q['items']:   # never schedule the same post twice (same platform, title and text)
        _t = (_i.get('platform'), _i.get('title'), _i.get('text'))
        if _t in _k and not _i.get('due_at'): continue   # a re-post (due_at) repeats a failed post on purpose
        _k.add(_t); _u.append(_i)
    _direct, _direct_due = direct_youtube()
    q['items'] = [i for i in _u if i['id'] not in _direct]
    state = load(STATE, {'done': {}})
    try:
        import guard
        if guard.killed(BRAND):
            print('KILL SWITCH is ON for %s: no new posts.' % BRAND); return
        _room = guard.room_today(BRAND, state.get('done'))
    except Exception as _e:
        print('guard skipped:', str(_e)[:80]); _room = 999
    if LIVE and BRAND == 'shelfmade' and load(B / 'publish' / 'queue.json', {}).get('owner') != 'github':
        print('LIVE but the queue was exported while the Mac still sent posts: waiting for a fresh export (prevents double posts).')
        return
    now = datetime.datetime.now(datetime.timezone.utc)
    held = {p: [] for p in CHANNELS}
    if TOKEN:
        orgs = ((api('{account{organizations{id}}}').get('data') or {}).get('account') or {}).get('organizations') or []
        org = orgs[0]['id'] if orgs else ''
        res = api('query($i:PostsInput!){posts(first:100,input:$i){edges{node{channelService dueAt status}}}}',
                  {'i': {'organizationId': org, 'filter': {'channelIds': list(CHANNELS.values()), 'status': ['scheduled', 'sending']}}})
        if res.get('errors') and not res.get('data'):
            print('Buffer read failed:', json.dumps(res)[:300]); sys.exit(1)
        for e in ((res.get('data') or {}).get('posts') or {}).get('edges', []):
            n = e['node']
            if n['channelService'] in held and n.get('dueAt'):
                held[n['channelService']].append(n['dueAt'][:19] + '.000Z')
    else:
        print('No BUFFER_TOKEN: planning without Buffer data (slot list may differ).')
    _ct = set(load(B / 'data' / 'mindlore' / 'creative-titles.json', [])) if BRAND == 'mindlore' else set()
    if CFG.get('old_style_backup', True):
        try:
            if backup_old(state, q, now, _ct):   # re-read what Buffer holds after taking posts back
                held = {p: [] for p in CHANNELS}
                res = api('query($i:PostsInput!){posts(first:100,input:$i){edges{node{channelService dueAt status}}}}',
                          {'i': {'organizationId': org, 'filter': {'channelIds': list(CHANNELS.values()), 'status': ['scheduled', 'sending']}}})
                for e in ((res.get('data') or {}).get('posts') or {}).get('edges', []):
                    nd = e['node']
                    if nd['channelService'] in held and nd.get('dueAt'): held[nd['channelService']].append(nd['dueAt'][:19] + '.000Z')
        except Exception as _e: print('backup step skipped:', str(_e)[:150])
    # IG_FIRST (2026-12-16, Doodles YouTube study, read-only yt-diag run 49782433214): the Shorts feed is 82% of Doodles' YouTube views,
    # but viewers watch only 26% on average (MindLore 37%) and since Dec 4 no Doodles Short got past 9 views: each weak upload shrinks
    # YouTube's next test audience. The same Shorts get 100+ views on Instagram. So a Doodles Short goes to YouTube only after its
    # Instagram post has run 20 hours and reached at least the median of the last 10 Doodles Instagram posts. Weaker ones stay
    # Instagram/TikTok only. Unmeasured ones wait. Turn off with "ig_first_youtube": false in the doodles posting config.
    if BRAND == 'doodles' and CFG.get('ig_first_youtube', False):   # OFF (owner 2026-12-16 5:13 AM: "always post, don't stop things; improve instead")
        try:
            _soc = load(B / 'data' / 'analytics' / 'social-doodles.json', {}).get('posts', [])
            _ig = sorted([p for p in _soc if p.get('platform') == 'instagram' and p.get('status') == 'sent' and p.get('sent')], key=lambda p: p['sent'])
            _bar = sorted(p.get('views') or 0 for p in _ig[-10:])[len(_ig[-10:]) // 2] if _ig else 0
            _key = lambda t: re.sub(r'\s+', ' ', str(t or ''))[:60]
            _held, _skip = 0, 0
            for _i in [i for i in q['items'] if i['platform'] == 'youtube' and i['id'] not in state['done']]:
                _m = [p for p in _ig if _key(p.get('text')) == _key(_i.get('text'))]
                _age = (now - datetime.datetime.strptime(_m[-1]['sent'][:19], '%Y-%m-%dT%H:%M:%S').replace(tzinfo=datetime.timezone.utc)).total_seconds() / 3600 if _m else 0
                if not _m or _age < 20:
                    _i['_hold'] = True; _held += 1
                elif (_m[-1].get('views') or 0) < _bar:
                    state['done'][_i['id']] = {'skipped': 'ig_first: Instagram %s views < bar %s' % (_m[-1].get('views'), _bar), 'at': now.isoformat(timespec='seconds')}; _skip += 1
            q['items'] = [i for i in q['items'] if not i.pop('_hold', False)]
            print('IG_FIRST: YouTube bar %s Instagram views; %d waiting for Instagram, %d kept off YouTube' % (_bar, _held, _skip))
        except Exception as _e:
            print('IG_FIRST skipped:', str(_e)[:150])
    # 2026-12-20 REPEAT GUARD: TAKE_BACK=gh629,gh683 (workflow input) takes those videos back out of Buffer as repeats.
    if os.environ.get('TAKE_BACK', '').strip():
        take_back_repeats(state, {x.strip().split('-')[0] for x in os.environ['TAKE_BACK'].split(',') if x.strip()},
                          os.environ.get('TAKE_BACK_WHY', '').strip() or 'repeat of an earlier video (repeat guard)')
    _parked_rep = {k.split('-')[0] for k in state.get('parked_repeat') or {}}
    if _parked_rep: q['items'] = [i for i in q['items'] if i['id'].split('-')[0] not in _parked_rep]
    _hist = repeat_history(state, q)
    cap = int(CFG.get('buffer_queue_limit', 9))
    plan, creates = [], 0
    taken_all, full_days = {}, {}
    for plat in CHANNELS:
        waiting = creative_first([i for i in q['items'] if i['platform'] == plat and i['id'] not in state['done']])
        # 2026-12-19: Doodles YouTube belongs to tools/yt_direct.py (two slots a day, 12:00 and 21:00 Chicago). Checked
        # live that day: Buffer (1 YouTube post a day) had taken EVERY approved Doodles video for the next free day
        # (Dec 19, 20, 21 at 12:00), so the direct path always found "waiting 0" and the channel stayed at one a day.
        # Videos Buffer already holds stay with Buffer. Switch back with "youtube_direct_only": false in the config.
        if plat == 'youtube' and CFG.get('youtube_direct_only', BRAND == 'doodles'):
            print('YouTube for %s is booked by tools/yt_direct.py, not Buffer: %d left for it' % (BRAND, len(waiting))); waiting = []
        waiting = style_filter(waiting, CFG, _ct, BRAND, plat)   # new style first; old style only as backup, never with new_style_only
        taken = taken_all[plat] = set(held[plat]) | (set(_direct_due) if plat == 'youtube' else set())   # a day booked directly is full
        room = max(0, cap - len(held[plat]))
        for item in waiting[:room]:
            slots = free_slots(plat, taken, now)
            if not slots:
                break
            due = slots[0]
            # 2026-12-15: a re-post of a failed post may name its own time ('due_at', UTC, at least 10 min ahead)
            _d = item.get('due_at')
            if _d and _d not in taken and _d > (now + datetime.timedelta(minutes=10)).strftime('%Y-%m-%dT%H:%M:%S.000Z'): due = _d
            if plat == 'youtube':
                _why = repeat_check(item.get('title') or '', due, _hist)
                if _why: print('  HOLD (repeat) %s %s: %s' % (item['id'], (item.get('title') or '')[:50], _why)); continue
                _hist.append((due, item.get('title') or '', item['id']))
            taken.add(due)
            plan.append((plat, item, due))
    if len(plan) > _room:
        print('DAILY CAP: only %d of %d planned posts allowed today for %s' % (_room, len(plan), BRAND))
    _re = [x for x in plan if x[1].get('due_at') == x[2]]   # re-posts of a failed post replace it, so they do not use today's cap
    plan = fair_daily_plan([x for x in plan if x not in _re], _room) + _re
    selected = {p: sum(1 for network, _, _ in plan if network == p) for p in CHANNELS}
    print('Selected by network:', selected)
    print('%s: Buffer holds %s | queue %d | would schedule %d' % (
        'LIVE' if LIVE else 'DRY-RUN', {k: len(v) for k, v in held.items()}, len(q['items']), len(plan)))
    failures = []
    for plat, item, due in plan:
        print('  ', plat, due, (item['title'] or '')[:50])
        if not LIVE or creates >= MAX_CREATES:
            continue
        if BRAND == 'shelfmade':   # 2026-12-20 ANDREW ONLY (systems/shared/voice_gate.py): never book a Bella file on any platform
            try:
                from systems.shared import voice_gate as _vgate
                _vw = _vgate.check_url(item['url'])
            except Exception as _e: _vw = None; print('   voice gate skipped:', str(_e)[:80])
            if _vw: print('   HOLD (voice) %s: %s' % (item['id'], _vw)); continue
        meta = {'youtube': {'title': item['title'], 'privacy': 'public', 'madeForKids': False, 'notifySubscribers': True, 'categoryId': YT_CATEGORY},
                'instagram': {'type': 'reel', 'shouldShareToFeed': True}, 'tiktok': {'title': item['title']}}[plat]
        inp = {'channelId': CHANNELS[plat], 'text': item['text'], 'schedulingType': 'automatic', 'mode': 'customScheduled', 'needsApproval': False,
               'saveToDraft': False, 'assets': [{'video': {'url': item['url'], 'metadata': {'thumbnailOffset': _offset(item['url'])}}}], 'metadata': {plat: meta}, 'dueAt': due}
        r = api('mutation($input:CreatePostInput!){createPost(input:$input){... on PostActionSuccess{post{id status dueAt}} ... on MutationError{message}}}', {'input': inp})
        cp = ((r.get('data') or {}).get('createPost') or {})
        creates += 1
        # 2026-12-13: Buffer said "maximum number of posts YouTube allows in a day". That day is full: move the post to the
        # next free day instead of failing the whole run (it failed 6 runs in a row before this).
        tries = 0
        while not cp.get('post') and 'maximum number of posts' in json.dumps(r) and tries < 8 and creates < MAX_CREATES:
            tries += 1
            full_days.setdefault(plat, set()).update(_days(due))
            nxt = free_slots(plat, taken_all[plat], now, full_days[plat])
            if not nxt:
                break
            print('    day full in Buffer, moving to', nxt[0])
            due = inp['dueAt'] = nxt[0]
            taken_all[plat].add(due)
            r = api('mutation($input:CreatePostInput!){createPost(input:$input){... on PostActionSuccess{post{id status dueAt}} ... on MutationError{message}}}', {'input': inp})
            cp = ((r.get('data') or {}).get('createPost') or {})
            creates += 1
        if cp.get('post'):
            state['done'][item['id']] = {'remote': cp['post']['id'], 'due': due, 'at': now.isoformat(timespec='seconds')}
            print('    sent', cp['post']['id'])
            STATE.write_text(json.dumps(state, indent=1))   # remember at once: a crash must never cause a double post
        else:
            message = json.dumps(r)[:300]
            failures.append((plat, item.get('title', ''), message))
            print('    NOT sent:', message)
            if 'limit' in message.lower() or 'allowance' in message.lower():
                break
    if LIVE:
        STATE.write_text(json.dumps(state, indent=1))
    soft = [f for f in failures if 'maximum number of posts' in f[2]]
    if failures and len(soft) == len(failures):   # 2026-12-16: only full days; the next run books them, no red failure
        print('Buffer days full for %d post(s); they wait for the next run (not a failure)' % len(soft)); failures = []
    if failures:
        print('PUBLISHER HANDOFF FAILED: %d post(s) were rejected by Buffer' % len(failures))
        sys.exit(1)


if __name__ == '__main__':
    main()
