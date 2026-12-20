"""SERIES WITH A HOOK (studio idea B2, 2026-12-20 ~4:40 PM CT): three Shorts on ONE book, each a different well-known idea
from it, ending with a spoken line that points to the next part, and gathered in one playlist.

Why: one ShelfMade Short ends and the viewer has nothing to come back for. A run of three gives a reason to follow
("Part 2 is next"), and a playlist keeps the three together. The book comes from the demand radar (the channel's own
YouTube VIEWS per author), so a series is spent on an author viewers already want.

Switch: systems/shelfmade/rules.yml  series: off | on   (or WB_SERIES=1 in a test build). Off by default.
Pace: at most one part per build day (only the first Short of a build, short1), and a new series at most once every
SERIES_GAP_DAYS days. A part is never "tomorrow" by promise: booking fills the nearest free slot, so the spoken line says
"Part N is next on ShelfMade", which is true whatever the slot.

State lives on the build's history entry in data/wb-history.json (committed by the whiteboard workflow):
  'series': {'id': '<book>|<author>', 'part': 1..3, 'of': 3}   and after the build  'series_claim': '<final title>'."""
import datetime, json, re

PARTS = 3
SERIES_GAP_DAYS = 7
MARK = ' (Part %d/%d)'


def _when(e):
    try: return datetime.datetime.fromisoformat(str(e.get('built_at', '')).replace('Z', '+00:00'))
    except ValueError: return None


def active(h):
    """The open series (fewer than PARTS parts built), as (id, book, author, parts list) or None."""
    last = next((e for e in reversed(h) if isinstance(e, dict) and e.get('series')), None)
    if not last: return None
    sid = last['series']['id']
    parts = [e for e in h if isinstance(e, dict) and (e.get('series') or {}).get('id') == sid]
    if len(parts) >= PARTS: return None
    return sid, last.get('book'), last.get('author'), parts


def may_start(h, now=None):
    now = now or datetime.datetime.now(datetime.timezone.utc)
    for e in reversed(h):
        if isinstance(e, dict) and (e.get('series') or {}).get('part') == 1:
            w = _when(e)
            return not w or (now - w).days >= SERIES_GAP_DAYS
    return True


def built_today(h, sid, now=None):
    now = now or datetime.datetime.now(datetime.timezone.utc)
    for e in h:
        if isinstance(e, dict) and (e.get('series') or {}).get('id') == sid:
            w = _when(e)
            if w and (now - w).total_seconds() < 20 * 3600: return True
    return False


def topic(book, author, part, claims):
    done = ('; '.join('"%s"' % re.sub(r'\s*\(Part \d+/\d+\)\s*', ' ', c).strip() for c in claims if c)) or 'none yet'
    return ('SERIES PART %d of %d: idea number %d of three DIFFERENT best-known ideas that are truly in the classic book "%s" by %s, '
            'and what it means for your life today. Not these ideas, already covered in earlier parts: %s'
            % (part, PARTS, part, book, author, done))


def next_entry(h, pick_book, now=None):
    """The history entry for this build's series part, or None when no part is due. pick_book(h) -> book dict (demand radar)."""
    now = now or datetime.datetime.now(datetime.timezone.utc)
    a = active(h)
    if a:
        sid, book, author, parts = a
        if built_today(h, sid, now): return None
        part = len(parts) + 1; claims = [p.get('series_claim') for p in parts]
    else:
        if not may_start(h, now): return None
        b = pick_book(h); book, author = b['title'], b.get('author', '')
        sid, part, claims = '%s|%s' % (book, author), 1, []
    return {'topic': topic(book, author, part, claims), 'cat': 'classic books', 'book': book, 'author': author,
            'picked_by': 'series', 'series': {'id': sid, 'part': part, 'of': PARTS},
            'built_at': now.strftime('%Y-%m-%dT%H:%MZ')}


def part_of(topic_text):
    m = re.match(r'SERIES PART (\d+) of (\d+):', str(topic_text or ''))
    return (int(m.group(1)), int(m.group(2))) if m else None


def finish(script):
    """Title mark and the spoken end line pointing to the next part. Returns the script."""
    p = part_of(script.get('topic'))
    if not p: return script
    k, n = p
    t = re.sub(r'\s*\(Part \d+/\d+\)', '', str(script.get('title', ''))).strip()
    emo = re.findall(r'[\U0001F300-\U0001FAFF\u2600-\u27BF]\uFE0F?$', t)
    base = t[:-len(emo[0])].rstrip() if emo else t
    script['title'] = base + MARK % (k, n) + ((' ' + emo[0]) if emo else '')
    end = ('Part %d is next on ShelfMade: a second idea from this book.' % (k + 1)) if k == 1 else \
          ('Part %d is next on ShelfMade: the last idea from this book.' % (k + 1)) if k < n else \
          'That was part three. The whole series is in the playlist.'
    panels = script.get('panels') or []
    if panels:
        panels[-1].setdefault('sentences', []).append({'say': end, 'item': None})
    script['series'] = {'part': k, 'of': n, 'end_line': end}
    return script


def same_series(t1, t2):
    """True when both titles are parts of one series (same author prefix, both marked). Used by the repeat guard."""
    m1, m2 = re.search(r'\(Part \d+/\d+\)', t1 or ''), re.search(r'\(Part \d+/\d+\)', t2 or '')
    a1, a2 = str(t1 or '').split(':', 1)[0].strip().lower(), str(t2 or '').split(':', 1)[0].strip().lower()
    return bool(m1 and m2 and a1 and a1 == a2)
