"""ONE CARD PER VIDEO for Demo Lane (made by tools/channel_factory.py on 2026-12-20 11:31 PM CT from the Doodles lane template).

Records read (repo root): publish/approved-demo.json (approvals, one row per platform, id "<video>-<platform>"),
publish/state-demo.json (Buffer bookings), data/demo/yt-api-state.json (YouTube API bookings),
data/analytics/demo.json (YouTube numbers, read-only).
Usage: python systems/demo/cards.py [repo_root] [out_dir]
"""
import json, sys, datetime
from pathlib import Path


def jl(p, d):
    try: return json.loads(Path(p).read_text())
    except Exception: return d


def build(root, now=None):
    root = Path(root); now = now or datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S')
    approved = jl(root / 'publish/approved-demo.json', {}).get('items', [])
    buf = jl(root / 'publish/state-demo.json', {}).get('done', {})
    api = jl(root / 'data/demo/yt-api-state.json', {})
    cards = {}
    for it in approved:
        plat = it.get('platform', '')
        vid = it['id'][:-len('-' + plat)] if plat and it['id'].endswith('-' + plat) else it['id']
        c = cards.setdefault(vid, {'id': vid, 'system': 'demo', 'kind': 'short', 'title': it.get('title', ''),
                                   'file': it.get('url', ''), 'review': {'decision': 'approved'}, 'publish': {}, 'problems': []})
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
            if k.split('@')[0] == it['id']: p['state'] = 'parked'; p['why'] = v.get('why')
        c['publish'][plat] = p
    stats = {v.get('id'): v for v in jl(root / 'data/analytics/demo.json', {}).get('videos', [])}
    for c in cards.values():
        v = stats.get((c['publish'].get('youtube') or {}).get('remote'))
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
