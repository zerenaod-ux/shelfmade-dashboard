"""UPLOAD CAP (2026-12-20 3:15 PM CT): one counter of YouTube uploads per channel per day, read by every upload path.

Why: YouTube lets a channel upload only about 10 videos a day ("uploadLimitExceeded"). On 2026-12-20 the How It Ticks voice
swaps hit it at 20:08 and 20:16 UTC and the job failed red half way, so the next steps never ran and the failure looked like a
fault. Each upload path counted nothing and found out only from the error.

How: before an upload, check() raises CapReached when the channel is at the cap today; after an upload, count() adds one. When
YouTube still answers uploadLimitExceeded (uploads from other places, or a lower cap), full() marks the channel full for today so
nothing tries again. A job that catches CapReached ends GREEN with "cap reached, the rest waits for tomorrow"; the next run
continues, nearest slots first (each upload path already works through its slots in date order).

The day is YouTube's quota day: midnight Pacific. One file per channel: data/uploads/<brand>.json, committed by its booking job.
CAP is set a little under 10 so a hand upload in Studio still fits."""
import datetime, json
from pathlib import Path
from zoneinfo import ZoneInfo

CAP = 9
DIR = Path('data/uploads')


class CapReached(Exception):
    pass


def _day():
    return datetime.datetime.now(ZoneInfo('America/Los_Angeles')).strftime('%Y-%m-%d')


def _read(brand):
    p = DIR / ('%s.json' % brand)
    try: d = json.loads(p.read_text())
    except Exception: d = {}
    if d.get('day') != _day(): d = {'day': _day(), 'n': 0, 'full': False}
    return p, d


def _write(p, d):
    p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(d, indent=1) + '\n')


def left(brand):
    _, d = _read(brand)
    return 0 if d.get('full') else max(0, CAP - d.get('n', 0))


def check(brand):
    _, d = _read(brand)
    if d.get('full') or d.get('n', 0) >= CAP:
        raise CapReached('%s: %d uploads today (cap %d%s); the rest waits for the next quota day (midnight Pacific)'
                         % (brand, d.get('n', 0), CAP, ', YouTube said full' if d.get('full') else ''))


def count(brand):
    p, d = _read(brand); d['n'] = d.get('n', 0) + 1; _write(p, d); return d['n']


def full(brand):
    p, d = _read(brand); d['full'] = True; _write(p, d)


def is_cap_error(e):
    return 'uploadLimitExceeded' in str(e)
