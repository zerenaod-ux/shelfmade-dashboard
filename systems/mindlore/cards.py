"""ONE CARD PER VIDEO for MindLore (studio road plan 2026-12-19, steps 0.6 and 0.7).

Phase "mirror": the cards are BUILT FROM the old records and change nothing in them. Nothing posts from here.
They show what one record per video looks like and let status.py check the rules from a single place.

Old records read (repo root):
  publish/approved-mindlore.json      approvals, one row per platform, ids like gh684-ml-youtube
  publish/state-mindlore.json         Buffer: "done" (posts handed to Buffer) and "backup" (old style posts taken back out)
  data/mindlore/yt-api-state.json     YouTube API: "done" (booked by upload) and "parked" (taken off the schedule)
  data/mindlore/creative-titles.json  titles built in the creative look
Style: a video is "creative" when an item has style "creative" or its title is in creative-titles.json, the same
test as tools/yt_direct.py waiting(). Everything else is "old".
State per platform: waiting, booked, public, parked. "public" means the booked time has passed in the RECORD.
It is not a read back from YouTube or Buffer.
Problems are about FUTURE bookings only (they can still be fixed). The same fault in the past goes to "history".
Usage: python systems/mindlore/cards.py [repo_root] [out_dir]
"""
import json, sys, datetime
from pathlib import Path
try:
    from zoneinfo import ZoneInfo
    CT = ZoneInfo('America/Chicago')
except Exception:
    CT = datetime.timezone(datetime.timedelta(hours=-6))
MARK = '-ml-'


def jl(p, d):
    try: return json.loads(Path(p).read_text())
    except Exception: return d


def chicago(due):
    try: return datetime.datetime.fromisoformat(due.replace('Z', '+00:00')).astimezone(CT).strftime('%Y-%m-%d %H:%M')
    except Exception: return ''


def build(root, now=None):
    root = Path(root); now = now or datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S')
    approved = jl(root / 'publish/approved-mindlore.json', {}).get('items', [])
    st = jl(root / 'publish/state-mindlore.json', {})
    buf = {k.split('/')[0]: v for k, v in (st.get('done') or {}).items() if isinstance(v, dict)}
    backup = st.get('backup') or {}
    api = jl(root / 'data/mindlore/yt-api-state.json', {}); adone = api.get('done') or {}
    parked = {k.split('@')[0]: v for k, v in (api.get('parked') or {}).items()}
    ct = jl(root / 'data/mindlore/creative-titles.json', [])
    ct = set(ct) if isinstance(ct, list) else set()
    new = lambda i: i.get('style') == 'creative' or str(i.get('title', '')).strip() in ct
    cards = {}; slots = {}; titles = {}; past = {}
    for it in approved:
        iid = it.get('id') or it.get('tag')
        if not iid: continue
        vid, plat = iid.split(MARK, 1) if MARK in iid else (iid, it.get('platform', ''))
        c = cards.setdefault(vid, {'id': vid, 'system': 'mindlore', 'kind': 'short', 'title': it.get('title', ''),
                                   'style': 'old', 'file': it.get('url', ''), 'review': {'decision': 'approved'},
                                   'publish': {}, 'problems': [], 'history': []})
        if new(it): c['style'] = 'creative'
        p = {'approved': True, 'state': 'waiting'}
        b, a = buf.get(iid), adone.get(iid)
        if b and a:
            later = max((b.get('due') or '')[:19], (a.get('due') or '')[:19])
            c['problems' if later > now else 'history'].append('%s is booked by BOTH Buffer and the YouTube API' % iid)
        rec, by = (a, 'youtube-api') if a else (b, 'buffer') if b else (None, None)
        if rec:
            due = (rec.get('due') or '')[:19]
            p.update({'by': by, 'slot': rec.get('due'), 'slot_chicago': chicago(rec.get('due') or ''),
                      'remote': rec.get('video') or rec.get('remote'), 'state': 'public' if due and due <= now else 'booked'})
            if p['state'] == 'booked':
                slots.setdefault((plat, due), []).append(vid)
                titles.setdefault((plat, str(it.get('title', '')).strip().lower()), []).append(vid)
            elif plat == 'youtube' and due:
                past.setdefault(due, []).append(vid)
        elif iid in backup:
            p['backup'] = True          # old style post taken back out of Buffer (publisher.py backup_old); kept, not deleted
        if iid in parked:
            v = parked[iid]
            p.update({'state': 'parked', 'by': v.get('by') or 'youtube-api', 'remote': v.get('video'),
                      'was_slot': v.get('was_due'), 'why': v.get('why')})
            p.pop('slot', None); p.pop('slot_chicago', None)
        c['publish'][plat] = p
    for (plat, due), vids in sorted(slots.items()):
        if len(set(vids)) > 1:
            for v in set(vids):
                cards[v]['problems'].append('%s slot %s Chicago holds %d videos: %s' % (plat, chicago(due + '+00:00'), len(set(vids)), ', '.join(sorted(set(vids)))))
    for due, vids in sorted(past.items()):
        if len(set(vids)) > 1:
            for v in set(vids):
                cards[v]['history'].append('youtube slot %s Chicago held %d videos in the record: %s' % (chicago(due + '+00:00'), len(set(vids)), ', '.join(sorted(set(vids)))))
    for (plat, title), vids in sorted(titles.items()):
        if title and len(set(vids)) > 1:
            for v in set(vids):
                cards[v]['problems'].append('the same title is booked %d times in the future on %s: %s' % (len(set(vids)), plat, ', '.join(sorted(set(vids)))))
    return cards


def main(root='.', out='cards'):
    cards = build(root); out = Path(out); out.mkdir(parents=True, exist_ok=True)
    for vid, c in cards.items():
        (out / (vid + '.json')).write_text(json.dumps(c, indent=1, ensure_ascii=False) + '\n')
    print('cards', len(cards), 'creative', sum(1 for c in cards.values() if c['style'] == 'creative'),
          'with problems', sum(1 for c in cards.values() if c['problems']))
    return cards


if __name__ == '__main__':
    main(*sys.argv[1:3])
