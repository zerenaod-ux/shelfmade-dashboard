"""ONE CARD PER VIDEO for Animation Doodles (studio road plan 2026-12-19, step 0.6).

Phase "mirror": the cards are BUILT FROM the old records and change nothing in them. They show what one record per
video looks like and let status.py and the rule checks work from a single place. When Doodles posts from the new
system, the stations write the card directly and this mirror is parked.

Old records read (repo root): publish/approved-doodles.json (approvals, one row per platform),
publish/state-doodles.json (Buffer bookings), data/doodles/yt-api-state.json (YouTube API bookings).
Usage: python systems/doodles/cards.py [repo_root] [out_dir]
"""
import json, sys, datetime
from pathlib import Path


def jl(p, d):
    try: return json.loads(Path(p).read_text())
    except Exception: return d


def build(root, now=None):
    root = Path(root); now = now or datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S')
    approved = jl(root / 'publish/approved-doodles.json', {}).get('items', [])
    buf = jl(root / 'publish/state-doodles.json', {}).get('done', {})
    api = jl(root / 'data/doodles/yt-api-state.json', {})
    cards = {}
    for it in approved:
        vid, plat = it['id'].split('-dd-') if '-dd-' in it['id'] else (it['id'], it.get('platform', ''))
        c = cards.setdefault(vid, {'id': vid, 'system': 'doodles', 'kind': 'short', 'title': it.get('title', ''),
                                   'style': it.get('style', ''), 'file': it.get('url', ''), 'review': {'decision': 'approved'},
                                   'publish': {}, 'problems': []})
        p = {'approved': True, 'state': 'waiting'}
        b, a = buf.get(it['id']), api.get('done', {}).get(it['id'])
        if b and a:
            c['problems'].append('%s is booked by BOTH Buffer and the YouTube API' % it['id'])
        rec, by = (a, 'youtube-api') if a else (b, 'buffer') if b else (None, None)
        if rec:
            due = (rec.get('due') or '')[:19]
            p.update({'by': by, 'slot': rec.get('due'), 'remote': rec.get('video') or rec.get('remote'),
                      'state': 'public' if due and due <= now else 'booked'})
        for k, v in api.get('parked', {}).items():
            # 2026-12-23 4:14 AM CT: a parked record 'tag@oldVideo' is the OLD upload of a replaced booking (REMAKE, REPLACE,
            # SWAP). The post is parked only when nothing is booked for it now. Before, any parked record marked the
            # post parked, so the replaced spider Short (gh749, Dec 24 9 PM CT, live on YouTube) was counted as missing
            # and the status job sent a false "Doodles rule broken" phone alert at 09:54 UTC Dec 23.
            if k.split('@')[0] == it['id'] and not (a and a.get('video') and a.get('video') != k.split('@')[-1]):
                p['state'] = 'parked'; p['why'] = v.get('why')
        # 2026-12-27 (phase 1): a video the repeat guard holds (same topic as a recent one; tools/yt_direct.py writes
        # held_repeat) is NOT on its way to a slot. It was counted as 'waiting', so the stock keeper thought the empty
        # Dec 28 9 PM CT slot was covered by gh725 ("Why He Checked His Pocket Again", held: same topic as gh724, 4.4 days
        # apart) and asked for one build fewer. Now it is state 'held'; it turns to 'waiting' by itself when the guard lets go.
        if p['state'] == 'waiting' and it['id'] in (api.get('held_repeat') or {}):
            p['state'] = 'held'; p['why'] = (api['held_repeat'][it['id']] or {}).get('why')
        c['publish'][plat] = p
    # LEARN (road plan 1b point 3, 2026-12-20): the YouTube numbers go ON the card, so Ideas and Script can read results
    # from one place. Metric, named: avgPercent = YouTube "average percentage viewed", views, engagedPct; read from
    # data/analytics/doodles.json (analytics.yml, YouTube Analytics API). Read-only; nothing changes because of them yet.
    stats = {v.get('id'): v for v in jl(root / 'data/analytics/doodles.json', {}).get('videos', [])}
    by_title = {}
    for v in stats.values(): by_title.setdefault(' '.join(str(v.get('title', '')).split()).lower(), v)
    for c in cards.values():
        y = c['publish'].get('youtube') or {}
        v = stats.get(y.get('remote')) or by_title.get(' '.join(str(c.get('title', '')).split()).lower())   # Buffer posts: no YouTube id on record
        if v: c['results'] = {k: v.get(k) for k in ('views', 'avgPercent', 'avgSeconds', 'engagedPct', 'likes', 'comments')}
    return cards


def main(root='.', out='cards'):
    cards = build(root); out = Path(out); out.mkdir(parents=True, exist_ok=True)
    for vid, c in cards.items():
        (out / (vid + '.json')).write_text(json.dumps(c, indent=1, ensure_ascii=False) + '\n')
    print('cards', len(cards), 'with problems', sum(1 for c in cards.values() if c['problems']))
    return cards


if __name__ == '__main__':
    main(*sys.argv[1:3])
