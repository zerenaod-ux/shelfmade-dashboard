"""ONE CARD PER VIDEO for ShelfMade (studio road plan 2026-12-19, steps 0.6 and 0.7).

Phase "mirror": the cards are BUILT FROM the old records and change nothing in them. Nothing posts from here.
When ShelfMade posts from the new system, the stations write the card directly and this mirror is parked.

Old records read (repo root):
  publish/approved.json                approvals, one row per platform, id like "gh661-youtube"; "style: creative"
                                       marks the new look, no mark means the old look
  publish/state.json  "done"           posts handed to Buffer (YouTube, Instagram, TikTok)
  publish/state.json  "backup"         old-look posts taken back out of Buffer
  data/shelfmade/yt-api-state.json "done"     Shorts booked by the YouTube API
  data/shelfmade/yt-api-state.json "parked"   Shorts taken off the schedule (still on YouTube, private)
Usage: python systems/shelfmade/cards.py [repo_root] [out_dir]
"""
import json, sys, re, datetime
from pathlib import Path

UTC = datetime.timezone.utc
PLATFORMS = ('youtube', 'instagram', 'tiktok')


def jl(p, d):
    try: return json.loads(Path(p).read_text())
    except Exception: return d


def when(s):
    """A record time ('2026-12-27T18:00:00.000Z') as a UTC datetime, or None."""
    try: return datetime.datetime.fromisoformat(str(s).replace('Z', '+00:00')).astimezone(UTC)
    except Exception: return None


def plain_title(t):
    """Title without emoji, marks and case, so "God Is Dead" with two different emoji counts as one title."""
    return ' '.join(re.sub(r'[^a-z0-9 ]+', ' ', (t or '').lower().replace('\u2019', '').replace("'", '')).split())


def split_id(item):
    i = item.get('id', '')
    if '-' in i and i.rsplit('-', 1)[1] in PLATFORMS: return i.rsplit('-', 1)
    return i, item.get('platform', '')


def build(root, now=None):
    root = Path(root); now = now or datetime.datetime.now(UTC)
    approved = jl(root / 'publish/approved.json', {}).get('items', [])
    st = jl(root / 'publish/state.json', {}); buf = st.get('done', {}) or {}; backup = st.get('backup', {}) or {}
    api = jl(root / 'data/shelfmade/yt-api-state.json', {}); adone = api.get('done', {}) or {}
    parked = {k.split('@')[0]: v for k, v in (api.get('parked', {}) or {}).items()}
    cards = {}; future = []          # future: (platform, slot datetime, plain title, video id, item id)
    for it in approved:
        vid, plat = split_id(it)
        c = cards.setdefault(vid, {'id': vid, 'system': 'shelfmade', 'kind': 'short', 'title': it.get('title', ''),
                                   'style': 'creative' if it.get('style') == 'creative' else 'old',
                                   'file': it.get('url', ''), 'review': {'decision': 'approved'},
                                   'publish': {}, 'problems': []})
        if it.get('style') == 'creative': c['style'] = 'creative'
        p = {'approved': True, 'state': 'waiting'}
        b, a = buf.get(it['id']), adone.get(it['id'])
        if b and a:
            p['booked_by_both'] = True
            if max(when(b.get('due')) or now, when(a.get('due')) or now) > now:
                c['problems'].append('%s is booked by BOTH Buffer and the YouTube API' % it['id'])
        rec, by = (a, 'youtube-api') if a else (b, 'buffer') if b else (None, None)
        if rec and rec.get('skipped') and not rec.get('due'):   # 2026-12-20: a 'skipped' record keeps a video off Buffer (gh693, gh697, gh701); it is parked, not booked
            p.update({'state': 'parked', 'by': by, 'why': rec.get('skipped')}); rec = None
        if rec:
            due = when(rec.get('due'))
            p.update({'by': by, 'slot': rec.get('due'), 'remote': rec.get('video') or rec.get('remote'),
                      'state': 'public' if due and due <= now else 'booked'})
            if p['state'] == 'booked' and due: future.append((plat, due, plain_title(it.get('title')), vid, it['id']))
        elif it['id'] in parked:
            v = parked[it['id']]
            p.update({'state': 'parked', 'by': 'youtube-api', 'remote': v.get('video'), 'was_slot': v.get('was_due'),
                      'why': v.get('why')})
        elif it['id'] in backup:
            v = backup[it['id']]
            p.update({'state': 'parked', 'by': 'buffer', 'remote': v.get('remote'), 'was_slot': v.get('due'),
                      'why': 'taken back out of Buffer (backup list)'})
        if rec and (it['id'] in parked or it['id'] in backup):
            p['also_in'] = 'parked' if it['id'] in parked else 'backup'      # history, not a fault
        c['publish'][plat] = p
    # Problems that need two cards: one slot held twice, one title booked twice. Future bookings only.
    slots, titles = {}, {}
    for plat, due, title, vid, iid in future:
        slots.setdefault((plat, due), []).append(vid)
        if title: titles.setdefault((plat, title), []).append((due, vid))
    for (plat, due), vids in slots.items():
        if len(set(vids)) > 1:
            for v in set(vids):
                cards[v]['problems'].append('%s slot %s is held by %d videos: %s' % (
                    plat, due.strftime('%Y-%m-%dT%H:%MZ'), len(set(vids)), ', '.join(sorted(set(vids)))))
    for (plat, title), rows in titles.items():
        if len({v for _, v in rows}) > 1:
            for _, v in rows:
                cards[v]['problems'].append('title "%s" is booked %d times in the future on %s: %s' % (
                    title, len(rows), plat, ', '.join(sorted({x for _, x in rows}))))
    return cards


def main(root='.', out='cards'):
    cards = build(root); out = Path(out); out.mkdir(parents=True, exist_ok=True)
    for vid, c in cards.items():
        (out / (vid + '.json')).write_text(json.dumps(c, indent=1, ensure_ascii=False) + '\n')
    print('cards', len(cards), 'new style', sum(1 for c in cards.values() if c['style'] == 'creative'),
          'with problems', sum(1 for c in cards.values() if c['problems']))
    return cards


if __name__ == '__main__':
    main(*sys.argv[1:3])
