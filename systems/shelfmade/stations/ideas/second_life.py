"""ShelfMade SECOND LIFE (studio idea B6, built 2026-12-20). Station: Ideas.

A book whose AUTHOR does well on this channel but whose own earlier Short got few views is built again, from a new
angle, as an extra Short (job "second", tag shorts-wb-<run>-second, so neither A/B experiment is touched).

Chosen from the channel's own numbers (data/analytics/shelfmade.json, metric YouTube VIEWS per video):
  - a Short (60 s or less... 75 s), posted at least `second_life_after_days` ago (default 30 = repeat_days, so the
    repeat guard, which looks back 30 days, never sees it as a repeat of something recent),
  - its views are BELOW the channel median (the radar's base), while its author's radar score is AT OR ABOVE it
    ("a good topic that got few views"),
  - no Short by that author in the last `second_life_after_days` days (posted or built), and never reborn before.
Best author score first, fewest views second. The rebuild must differ: its title is checked against the old title
with the shared variety guard (systems/shared/variety_guard.title_check) and the old video's thumbnail hash is put in
the cover history so the upload's cover pick keeps away from it.
  python second_life.py          -> prints the candidate list (report)
"""
import datetime, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(HERE), str(ROOT / 'systems' / 'shelfmade'), str(ROOT / 'systems' / 'shared')]
MAX_SHORT_S = 75


def _load(p, d):
    try: return json.loads(Path(p).read_text())
    except Exception: return d


def seconds(iso):
    m = re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$', str(iso or ''))
    if not m: return None
    h, mi, s = (int(x or 0) for x in m.groups()); return h * 3600 + mi * 60 + s


def author_of(title, books):
    """Stricter than demand_radar.match: full author name or book title first; a surname alone only when exactly one
    author has it ('Lao Tzu would hate how you live' must not become Sun Tzu)."""
    t = (title or '').lower()
    for b in books:
        au = (b.get('author') or '').lower(); bt = (b.get('title') or '').lower()
        if (au and au in t) or (bt and len(bt) > 5 and bt in t): return b.get('author'), b.get('title')
    hits = {}
    for b in books:
        au = b.get('author') or ''
        last = au.lower().split()[-1] if au else ''
        if last and re.search(r'\b%s\b' % re.escape(last), t): hits.setdefault(au, b.get('title'))
    surnames = {}
    for b in books:
        au = b.get('author') or ''
        if au: surnames.setdefault(au.lower().split()[-1], set()).add(au)
    for au, bt in hits.items():
        if len(surnames.get(au.lower().split()[-1], ())) == 1: return au, bt
    return None, None


def setting(name, default):
    try:
        import rules
        return type(default)(rules.load().get(name, default))
    except Exception:
        return default


def candidates(videos, books, history, scores, base, now=None, after_days=None):
    now = now or datetime.datetime.now(datetime.timezone.utc)
    after_days = after_days if after_days is not None else setting('second_life_after_days', 30)
    reborn = {str((h.get('second_life') or {}).get('of')) for h in history if h.get('second_life')}
    recent_authors = set()
    for v in videos:
        try: age = (now - datetime.datetime.fromisoformat(v['published'].replace('Z', '+00:00'))).days
        except Exception: continue
        au, _ = author_of(v.get('title'), books)
        if au and age < after_days: recent_authors.add(au.lower())
    for h in history:
        try: age = (now - datetime.datetime.fromisoformat(str(h.get('built_at', '')).replace('Z', '+00:00'))).days
        except Exception: continue
        if h.get('author') and age < after_days: recent_authors.add(h['author'].lower())
    out = []
    for v in videos:
        sec = seconds(v.get('duration'))
        if sec is None or sec > MAX_SHORT_S: continue
        try: age = (now - datetime.datetime.fromisoformat(v['published'].replace('Z', '+00:00'))).days
        except Exception: continue
        if age < after_days or str(v.get('id')) in reborn: continue
        au, bt = author_of(v.get('title'), books)
        if not au or au.lower() in recent_authors: continue
        sc = (scores.get(au) or {}).get('score')
        views = v.get('views') or 0
        if sc is None or sc < base or views >= base: continue
        out.append({'of': v.get('id'), 'old_title': v.get('title'), 'old_views': views, 'old_published': v.get('published', '')[:10],
                    'age_days': age, 'author': au, 'book': bt, 'author_score': round(sc, 1), 'channel_median': base})
    out.sort(key=lambda c: (-c['author_score'], c['old_views'], -c['age_days']))
    return out


def load_all():
    import demand_radar
    sc, base = demand_radar.load_scores()
    videos = (_load(ROOT / 'data' / 'analytics' / 'shelfmade.json', {}) or {}).get('videos', [])
    books = _load(ROOT / 'books.json', [])
    hist = _load(ROOT / 'data' / 'wb-history.json', [])
    return videos, books, hist, sc, base


def pick():
    if str(setting('second_life', 'on')).lower() in ('off', '0', 'false', 'no'): return None
    videos, books, hist, sc, base = load_all()
    c = candidates(videos, books, hist, sc, base)
    return c[0] if c else None


def topic(c):
    """Keeps the '"<book>" by <author>,' shape the writer parses (wb_writer.fix_author_spelling), then asks for a new angle."""
    return ('The best-known, boldest idea that is truly in the classic book "%s" by %s, and what it means for your life today. '
            'SECOND LIFE: an earlier ShelfMade Short on this book, titled "%s", got only %d views. Take a DIFFERENT idea from the '
            'book and a different claim; do not reuse that title or its words.' % (c['book'], c['author'], c['old_title'], c['old_views']))


def title_differs(new_title, old_title):
    """None when the new title is different enough from the old one (shared variety guard rules for ShelfMade), else why."""
    import variety_guard
    return variety_guard.title_check('shelfmade', new_title, [old_title])


def remember_old_cover(old_id, http_get=None):
    """Put the old video's YouTube thumbnail hash in ShelfMade's cover history so the upload picks a frame far from it.
    Returns the hash (int) or None. Fails soft."""
    try:
        import variety_guard, urllib.request
        get = http_get or (lambda u: urllib.request.urlopen(u, timeout=20).read())
        for q in ('maxresdefault', 'hqdefault'):
            try: data = get('https://i.ytimg.com/vi/%s/%s.jpg' % (old_id, q)); break
            except Exception: data = None
        if not data: return None
        h = variety_guard.phash(data)
        variety_guard.record('shelfmade', 'second-life-old:%s' % old_id, cover_hash=h)
        return h
    except Exception as e:
        print('second life: old cover not recorded:', str(e)[:120], flush=True); return None


def cover_check(video, old_hash):
    """pHash distance from each of 12 frames of the new video to the old thumbnail (0 = same picture, ~32 = unrelated)."""
    import variety_guard
    cfg = variety_guard.settings('shelfmade')
    ds = [(round(t, 1), variety_guard.ham(variety_guard.phash_img(im), old_hash)) for t, im in variety_guard._frames(video, 12)]
    return {'min': min(d for _, d in ds), 'max': max(d for _, d in ds), 'line': cfg['cover_min_distance'], 'frames': ds}


if __name__ == '__main__' and len(sys.argv) > 2 and sys.argv[1] == '--record':
    # workflow job "second": put the old thumbnail in the cover history (committed), and measure the new video against it
    s = _load(sys.argv[2], {}); c = s.get('second_life') or {}
    if not c.get('of'): print('second life: no second_life block in', sys.argv[2]); sys.exit(0)
    h = remember_old_cover(c['of'])
    print('SECOND LIFE old cover %s recorded: %s' % (c['of'], h is not None))
    if h is not None and len(sys.argv) > 3:
        r = cover_check(sys.argv[3], h)
        print('SECOND LIFE COVER DISTANCE to the old thumbnail (pHash, line %d): min %d, max %d' % (r['line'], r['min'], r['max']))
        print('  frames', r['frames'])
    sys.exit(0)


if __name__ == '__main__':
    videos, books, hist, sc, base = load_all()
    cs = candidates(videos, books, hist, sc, base)
    print('SECOND LIFE candidates (metric YouTube views; channel median %s):' % base)
    for c in cs[:15]: print(' ', json.dumps(c, ensure_ascii=False))
    print('total', len(cs))


def ensure_new_title(script, old_title, ask, tries=3):
    """The rebuilt Short must not look like the old one by title. ask(system, prompt) -> dict (llm.json_call).
    Returns (script, note). Keeps the writer's title when it already differs; otherwise asks for new ones."""
    why = title_differs(script.get('title', ''), old_title)
    if not why: return script, 'title differs from the old one'
    for _ in range(tries):
        try:
            d = ask('You write YouTube Shorts titles. Return ONLY JSON.',
                    'Book Short about: %s\nOld title on this channel (must NOT be reused, no shared opening words, different claim): "%s"\n'
                    'Current title: "%s" (too close: %s).\nReturn {"titles":["Surname: a different claim truly from this book, 3-9 words, ONE emoji", ...]} with 3 options.'
                    % (script.get('topic', '')[:300], old_title, script.get('title', ''), why))
            for t in d.get('titles', []):
                t = str(t).strip()[:90]
                if ':' in t and not title_differs(t, old_title):
                    return dict(script, title=t), 'retitled (was too close: %s)' % why
        except Exception as e:
            print('second life retitle try failed:', str(e)[:100], flush=True)
    return script, 'kept, still close: %s' % why
