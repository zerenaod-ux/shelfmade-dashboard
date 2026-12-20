"""POSTING HOURS (studio idea C3, 2026-12-20): which hour of the day this channel's own viewers reward, from real numbers.

Reads data/analytics/shelfmade.json (YouTube views per video, collected daily), groups videos at least MIN_AGE days old by
the Chicago hour they were published, and compares the median views per hour with the hours the posting slots use now
(posting-slots.json). REPORT ONLY: it never moves a slot. A slot is named "weaker" only when another hour has at least
MIN_N videos and a median at least 1.5 x the slot hour's. First read, 2026-12-20 (views, all ShelfMade videos older than 3 days):
noon CT median 21 (39 videos), 9 PM CT 18 (42), 7 PM CT 24 (17), 6 PM CT 3 (50). So the current slots (12:00, 21:00) already
sit on two of the best hours; nothing to move. Mixed old and new look in these numbers, so read it again as new-look data grows.
  python systems/shelfmade/stations/learn/posting_hours.py [out.json]"""
import collections, datetime, json, statistics, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
MIN_AGE, MIN_N, FACTOR = 3, 8, 1.5


def hours(videos, now=None, offset=-6):
    now = now or datetime.datetime.now(datetime.timezone.utc)
    by = collections.defaultdict(list)
    for v in videos:
        try: p = datetime.datetime.fromisoformat(str(v['published']).replace('Z', '+00:00'))
        except Exception: continue
        if (now - p).days < MIN_AGE: continue
        by[(p + datetime.timedelta(hours=offset)).hour].append(v.get('views') or 0)
    return {h: {'n': len(x), 'median': statistics.median(x)} for h, x in sorted(by.items())}


def verdict(table, slots):
    out = []
    for s in slots:
        h = int(str(s).split(':')[0]); cur = table.get(h, {'n': 0, 'median': 0})
        better = [(k, v) for k, v in table.items() if v['n'] >= MIN_N and k != h and v['median'] >= FACTOR * max(cur['median'], 1)]
        out.append({'slot': s, 'slot_median': cur['median'], 'slot_n': cur['n'],
                    'stronger_hours': [{'hour': k, 'median': v['median'], 'n': v['n']} for k, v in sorted(better, key=lambda x: -x[1]['median'])],
                    'say': 'keep' if not better else 'weaker than %d:00 (median %s vs %s views)' % (better[0][0], better[0][1]['median'], cur['median'])})
    return out


def main(out=None):
    a = json.loads((ROOT / 'data' / 'analytics' / 'shelfmade.json').read_text())
    try: slots = json.loads((ROOT / 'posting-slots.json').read_text()).get('shelfmade', {}).get('youtube') or ['12:00', '21:00']
    except Exception: slots = ['12:00', '21:00']
    t = hours(a.get('videos', []))
    r = {'read_at': a.get('collected'), 'metric': 'median YouTube views per video by Chicago publish hour', 'hours': t, 'slots': verdict(t, slots)}
    s = json.dumps(r, indent=1)
    if out: Path(out).write_text(s)
    print('POSTING HOURS', json.dumps(r['slots']))
    return r


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else None)
