"""How It Ticks DEMAND RADAR (idea A6, built 2026-12-20). Station: Ideas.

Which unrendered machine film should render next? Until today the 3D queue (content-engine data/scenes/ht3d-cpu-queue.json)
rendered in the order the films were written (Dec 16 batch). This orders the films that have NOT been rendered yet by
what the channel's own viewers watched.

Metric: YouTube VIEWS per Short, latest snapshot in data/howitticks/views-history.json (collected by ht-learn). Only
Shorts of the 3D era (published 2026-12-09 or later, same look as the films in the queue) and at least 3 days old count;
compilations ("Everyday Machines") never count. Each posted Short and each queued film gets a CATEGORY from title
keywords (car and road, desk and office, doors and locks, tools, toys and fun, kitchen and home, outdoor). Score = the
category's median views pulled toward the era median with K=2 pseudo-Shorts, so one big Short does not decide. A
category with no posted Short scores the era median (it is still tried).

Trend files: the repo's trend/viral/gap folders (data/radar, data/trends, data/viral, data/gaps) hold no How It Ticks
or machine data (checked 2026-12-20), so no trend bonus is used. Honest limits: few Shorts per category (1 to 7), and
views also depend on the posting hour and the title, not only the topic.
Run: python systems/howitticks/stations/ideas/demand_radar.py [queue.json] [--write]"""
import datetime, json, statistics, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
K = 2.0
ERA_START = '2026-12-09'
MIN_AGE_DAYS = 3
CATS = [   # first match wins; order matters (a "car window" is car, not home)
    ('car and road', ('car', 'wiper', 'brake', 'seatbelt', 'parking', 'gate', 'rotor', 'carrier', 'differential', 'garage', 'wheels', 'bike', 'mower')),
    ('desk and office', ('pen', 'pencil', 'stapler', 'office', 'desk', 'lamp', 'phone')),
    ('doors and locks', ('deadbolt', 'lock', 'doorbell', 'door', 'padlock', 'latch')),
    ('tools', ('wrench', 'ratchet', 'bearing', 'scissors', 'knife', 'tape', 'cord', 'saw', 'drill')),
    ('toys and fun', ('gumball', 'top', 'wind-up', 'toy', 'leash', 'yo-yo', 'cuckoo')),
    ('kitchen and home', ('kitchen', 'toast', 'kettle', 'fridge', 'timer', 'toilet', 'egg', 'cooker', 'thermos', 'coffee', 'bottle', 'blind', 'clothespin', 'spray', 'vacuum')),
    ('outdoor', ('wheelbarrow', 'bridge', 'crane', 'water tower', 'elevator', 'escalator')),
]


def category(title):
    t = ' %s ' % (title or '').lower()
    for name, words in CATS:
        if any((' %s' % w) in t or ('%s ' % w) in t for w in words): return name
    return 'other'


def posted(views_history, today=None):
    today = today or datetime.date.today(); rows = []
    for vid, v in views_history.items():
        pub = (v.get('published') or '')[:10]; title = (v.get('titles') or [{}])[-1].get('t', '')
        snaps = v.get('snaps') or []
        if not pub or not snaps or pub < ERA_START or 'Everyday Machines' in title: continue
        if (today - datetime.date.fromisoformat(pub)).days < MIN_AGE_DAYS: continue
        rows.append({'video': vid, 'title': title, 'published': pub, 'views': int(snaps[-1][1]), 'category': category(title)})
    return rows


def scores(rows):
    era = statistics.median([r['views'] for r in rows]) if rows else 0
    by = {}
    for r in rows: by.setdefault(r['category'], []).append(r['views'])
    out = {c: {'n': len(v), 'median': statistics.median(v), 'score': round((statistics.median(v) * len(v) + era * K) / (len(v) + K))} for c, v in by.items()}
    return era, out


def rank_queue(queue, rows):
    era, cs = scores(rows)
    films = queue['films']; todo = [f for f in films if not f.get('delivered') and not f.get('style_test') and not f.get('rerender')]
    for f in todo:
        c = category(f.get('title', '') + ' ' + f.get('topic', '').replace('_', ' '))
        s = cs.get(c, {}).get('score', round(era))
        f['radar'] = {'category': c, 'score': s, 'metric': 'views (median of 3D-era Shorts in the category, shrunk to era median %d)' % era,
                      'date': datetime.date.today().isoformat()}
    order = sorted(range(len(todo)), key=lambda i: (-todo[i]['radar']['score'], i))   # ties keep the old order
    first = [f for f in films if f not in todo]
    queue['films'] = first + [todo[i] for i in order]
    return era, cs, [todo[i] for i in order]


if __name__ == '__main__':
    vh = json.loads((ROOT / 'data/howitticks/views-history.json').read_text())
    qpath = Path(sys.argv[1]) if len(sys.argv) > 1 and not sys.argv[1].startswith('--') else None
    rows = posted(vh); era, cs = scores(rows)
    print('RADAR era median views %d over %d Shorts' % (era, len(rows)))
    for c, v in sorted(cs.items(), key=lambda kv: -kv[1]['score']): print('  %-16s n=%d median %d score %d' % (c, v['n'], v['median'], v['score']))
    report = {'date': datetime.date.today().isoformat(), 'metric': 'YouTube views, latest snapshot', 'era_median': era, 'categories': cs, 'shorts': rows}
    (ROOT / 'data/howitticks/demand-radar.json').write_text(json.dumps(report, indent=1, ensure_ascii=False))
    if qpath:
        q = json.loads(qpath.read_text()); _, _, ranked = rank_queue(q, rows)
        for f in ranked: print('  queue %-14s %-16s %d' % (f['topic'], f['radar']['category'], f['radar']['score']))
        if '--write' in sys.argv: qpath.write_text(json.dumps(q, indent=1, ensure_ascii=False) + '\n')
