"""Doodles DEMAND RADAR (Ideas station, built 2026-12-20 ~10 PM CT). Owner asked for Doodles story picks by demand.

Which kind of situation should the next Leo and Mia story be in? Until today the storybook picked its PLACE and KIND at
random (only avoiding repeats). Now the place pick is weighted by the channel's own numbers.

Metric: YouTube VIEWS per video from data/analytics/doodles.json (written daily by analytics.yml), public videos at least
3 days old. Each title and each storybook place is put in one situation FAMILY by keywords (food, school, sports, travel,
home, shopping, holiday, nature, fun, social). Score per family = median views, pulled toward the channel median with K=2
pseudo-videos so one lucky video does not dominate; a family never tried scores the channel median, so new situations still
get picked (exploration). Retention is reported, not scored (a 3-view video can show 100 percent).
Report: data/doodles/demand-radar.json. Picker: weighted_pick(), used by the storybook's place choice.
"""
import datetime, json, random, re, statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
K = 2.0
MIN_AGE_DAYS = 3
FAMILIES = {
    'food': ['pancake', 'cook', 'kitchen', 'cafe', 'bakery', 'pizza', 'snack', 'popcorn', 'cake', 'food', 'restaurant', 'eat', 'lunch', 'dinner', 'breakfast', 'coffee', 'recipe', 'cookie'],
    'school': ['school', 'class', 'library', 'exam', 'test', 'homework', 'teacher', 'study', 'easel', 'art class'],
    'sports': ['bowling', 'gym', 'ball', 'rink', 'skate', 'run', 'race', 'game', 'soccer', 'basketball', 'tennis', 'golf', 'swim'],
    'travel': ['train', 'airport', 'suitcase', 'trip', 'hotel', 'bus', 'road', 'pack', 'travel', 'campsite', 'tent', 'beach'],
    'home': ['sofa', 'living room', 'home', 'bed', 'laundr', 'clean', 'room', 'garden', 'yard', 'door', 'chore'],
    'shopping': ['supermarket', 'store', 'shop', 'sale', 'buy', 'mall', 'aisle', 'price'],
    'holiday': ['snow', 'snowman', 'christmas', 'gift', 'present', 'holiday', 'lights', 'winter', 'santa', 'new year'],
    'nature': ['park', 'sunset', 'rooftop', 'rain', 'beach', 'garden', 'hike', 'lake', 'forest'],
    'fun': ['movie', 'theater', 'selfie', 'party', 'music', 'concert', 'museum', 'magic', 'prank', 'trick'],
    'social': ['friend', 'rude', 'panic', 'embarrass', 'awkward', 'comment', 'compliment', 'secret', 'apolog', 'feel'],
}


def family(text):
    t = (text or '').lower()
    best, hits = 'social', 0
    for fam, words in FAMILIES.items():
        n = sum(1 for w in words if w in t)
        if n > hits: best, hits = fam, n
    return best if hits else 'other'


def _load(p, d):
    try: return json.loads(Path(p).read_text())
    except Exception: return d


def build(analytics=None, now=None):
    a = analytics if analytics is not None else _load(ROOT / 'data/analytics/doodles.json', {})
    now = now or datetime.datetime.now(datetime.timezone.utc)
    per, allv = {}, []
    for v in a.get('videos', []):
        if v.get('privacy') not in (None, 'public'): continue
        try: age = (now - datetime.datetime.fromisoformat(v['published'].replace('Z', '+00:00'))).days
        except Exception: continue
        if age < MIN_AGE_DAYS: continue
        views = int(v.get('views') or 0); allv.append(views)
        title = re.sub(r'\|.*$', '', v.get('title') or '')
        per.setdefault(family(title), []).append((views, v.get('avgPercent')))
    med = statistics.median(allv) if allv else 0
    fams = {}
    for f, rows in per.items():
        vs = [r[0] for r in rows]; m = statistics.median(vs)
        fams[f] = {'videos': len(vs), 'median_views': m, 'score': round((m * len(vs) + K * med) / (len(vs) + K), 1),
                   'median_watch_percent': round(statistics.median([r[1] for r in rows if r[1] is not None]), 1) if any(r[1] is not None for r in rows) else None}
    return {'at': now.strftime('%Y-%m-%dT%H:%MZ'), 'metric': 'YouTube views per video (data/analytics/doodles.json), public, at least %d days old' % MIN_AGE_DAYS,
            'videos': len(allv), 'channel_median_views': med, 'families': dict(sorted(fams.items(), key=lambda kv: -kv[1]['score']))}


def weight(text, radar):
    fams = radar.get('families', {}); f = family(text)
    s = fams.get(f, {}).get('score', radar.get('channel_median_views') or 1)
    return max(0.5, float(s or 0.5))


def weighted_pick(pool, used, rnd, radar=None):
    """Like the storybook's pick(): avoid what was used, else anything; but weight by the family's demand score."""
    left = [p for p in pool if p not in used] or list(pool)
    radar = radar if radar is not None else _load(ROOT / 'data/doodles/demand-radar.json', {})
    if not radar.get('families'): return rnd.choice(left)
    return rnd.choices(left, weights=[weight(p, radar) for p in left], k=1)[0]


def viewer_topic():
    """First viewer-suggested topic from data/doodles/comment_ideas.json (written by comment_ideas.py from real comments), or None."""
    L = _load(ROOT / 'data/doodles/comment_ideas.json', [])
    for t in L if isinstance(L, list) else []:
        t = t.get('topic') if isinstance(t, dict) else t
        if isinstance(t, str) and 3 <= len(t.split()) <= 12: return t
    return None


if __name__ == '__main__':
    import sys
    r = build(); out = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / 'data/doodles/demand-radar.json')
    out.write_text(json.dumps(r, indent=1, ensure_ascii=False))
    print('DOODLES DEMAND RADAR', r['videos'], 'videos, channel median', r['channel_median_views'], 'views')
    for f, v in r['families'].items(): print('  %-9s score %6.1f  median %5s  over %d' % (f, v['score'], v['median_views'], v['videos']))
