"""ShelfMade DEMAND RADAR (idea A6, built 2026-12-20). Station: Ideas.

Which author should the next book Short be about? Until today wb_auto.py favoured a fixed list (BOOK_FAVORITES, set
2026-12-09 from Schopenhauer 415 views and Sun Tzu 138). Measured 2026-12-20 from data/analytics/shelfmade.json
(YouTube VIEWS per Short, Shorts at least 3 days old, matched to books.json by author surname or book title, 72 of 273):
several of those favourites are now near the bottom by median views (Sun Tzu 4 over 5 Shorts, James Allen 4 over 3,
Franklin 4 over 2, Emerson 4 over 1), while Plato (29.5 over 4), William James (30.5 over 2) and Conwell (25 over 5) did
better. So the choice now follows the channel's own numbers.

Score per author = median VIEWS, pulled toward the channel median when there are few Shorts (k=2 pseudo-Shorts), plus a
small bonus when the trend files (data/radar, data/trends, data/viral for shelfmade) name the author. An author never
tried scores the channel median, so new authors still get picked (exploration). Report only of the numbers; the picker
uses the weights. Metric is VIEWS, not retention: watch-percent is shown for reference but not scored, because a Short
with 3 views can show 100 percent.
"""
import datetime, json, re, statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
K = 2.0            # pseudo-Shorts at the channel median: one 400-view Short does not outrank everything
MIN_AGE_DAYS = 3   # a Short younger than this has not had its test audience yet
TREND_BONUS = 0.15


def _load(p, d):
    try: return json.loads(Path(p).read_text())
    except Exception: return d


def match(title, books):
    """Which author a video title is about. 2026-12-20: a bare surname matched the wrong author when two share it
    ("Lao Tzu would hate how you live." was tagged Sun Tzu, both end in Tzu). Now: full author name or book title first,
    over all books; a surname alone only when exactly one author on the shelf has it."""
    t = (title or '').lower()
    for b in books:
        au = b.get('author', '')
        if (au and re.search(r'\b%s\b' % re.escape(au.lower()), t)) or (b.get('title') and b['title'].lower() in t):
            return au
    owners = {}
    for b in books:
        au = b.get('author', '')
        if au: owners.setdefault(au.lower().split()[-1], set()).add(au)
    for last, aus in owners.items():
        if len(aus) == 1 and re.search(r'\b%s\b' % re.escape(last), t):
            return next(iter(aus))
    return None


def trend_text(root=ROOT):
    out = []
    for f in ('data/radar/shelfmade.json', 'data/trends/shelfmade.json', 'data/viral/shelfmade.json'):
        out.append(json.dumps(_load(root / f, {}), ensure_ascii=False).lower())
    return ' '.join(out)


def scores(videos, books, now=None, trends=''):
    now = now or datetime.datetime.now(datetime.timezone.utc)
    per, allv = {}, []
    for v in videos:
        try: age = (now - datetime.datetime.fromisoformat(v['published'].replace('Z', '+00:00'))).days
        except Exception: continue
        if age < MIN_AGE_DAYS: continue
        au = match(v.get('title'), books)
        if not au: continue
        per.setdefault(au, []).append(v); allv.append(v.get('views') or 0)
    base = statistics.median(allv) if allv else 1.0
    out = {}
    for b in books:
        au = b.get('author', '')
        if not au or au in out: continue
        vs = per.get(au, [])
        n = len(vs)
        med = statistics.median([x.get('views') or 0 for x in vs]) if vs else base
        s = (med * n + base * K) / (n + K)
        last = au.lower().split()[-1]
        hit = bool(trends) and bool(re.search(r'\b%s\b' % re.escape(last), trends))
        if hit: s *= 1 + TREND_BONUS
        out[au] = {'score': round(s, 2), 'shorts': n, 'median_views': med if vs else None,
                   'avg_percent': round(statistics.mean([x.get('avgPercent') or 0 for x in vs]), 1) if vs else None,
                   'in_trends': hit, 'proof': [('%s: %s views' % (x.get('title', '')[:40], x.get('views'))) for x in sorted(vs, key=lambda x: -(x.get('views') or 0))[:3]]}
    return out, base


def load_scores(root=ROOT, now=None):
    a = _load(root / 'data' / 'analytics' / 'shelfmade.json', {})
    return scores(a.get('videos', []), _load(root / 'books.json', []), now, trend_text(root))


if __name__ == '__main__':
    s, base = load_scores()
    print('DEMAND RADAR shelfmade | metric: YouTube views | channel median %.1f | %s' % (base, datetime.date.today()))
    for au, r in sorted(s.items(), key=lambda x: -x[1]['score'])[:15]:
        print('  %-40s score %6.1f  shorts %d  median %s  trend %s' % (au[:40], r['score'], r['shorts'], r['median_views'], r['in_trends']))
