"""Autonomous topic picker for whiteboard videos: invents a fresh, creative topic in ANY category, never repeating (history file).
Usage: python wb_auto.py  -> prints one topic line (also records it). Free AI via llm.json_call."""
import json, random, sys
from pathlib import Path

HIST = Path(__file__).parent / 'data' / 'wb-history.json'
CATS = ['money habits', 'how everyday things work', 'science and nature', 'history turning points', 'health and sleep habits', 'psychology of choices',
        'animals and how they live', 'space and the planet', 'food and where it comes from', 'tiny stories with a big lesson', 'work and career skills',
        'technology made simple', 'buildings, cities and transport', 'language and learning', 'myths people believe', 'big ideas from classic books explained simply']


def history():
    try: return json.loads(HIST.read_text())
    except Exception: return []


def pick_cat(h):
    """Explore every category, but favour ones whose videos did better (wb_learn weights); never the same category twice in a row."""
    try:
        import wb_learn; wt = wb_learn.weights()
    except Exception:
        wt = {}
    last = h[-1]['cat'] if h else None
    pool = [c for c in CATS if c != last]
    return random.choices(pool, weights=[wt.get(c, 1.0) for c in pool])[0]


BOOK_FAVORITES = ('schopenhauer', 'sun tzu', 'seneca', 'marcus aurelius', 'epictetus', 'machiavelli', 'nietzsche', 'aurelius', 'bennett', 'allen', 'franklin', 'thoreau', 'emerson')


PICKED_BY = ''   # 2026-12-20: how the last book was picked (radar / random / favorites), saved on the history entry so status can prove the radar acts in live builds


def pick_book(h, books=None):
    """Book mode (WB_BOOKS=1, vidIQ 2026-12-09): a classic public-domain book not used in the last 30 videos.
    Philosophy, stoicism and strategy authors come first because those were the channel's winners (Schopenhauer 415 views, Sun Tzu 138)."""
    if books is None:
        try: books = json.loads((Path(__file__).parent / 'books.json').read_text())
        except Exception: books = []
    used = {x.get('book') for x in h[-30:]}
    pool = [b for b in books if b['title'] not in used] or books
    # 2026-12-20 AUTHOR MIX: the 30-book rule let one author fill a week (James Allen: gh680, gh687 booked Dec 22, plus two
    # more Allen books built Dec 20, three of them about 'thoughts'). Now an author used in the last 8 videos (4 days at two
    # a day) is skipped while any other author is left.
    recent = [str(x.get('author') or (x.get('topic', '').split('" by ', 1)[1].split(',', 1)[0] if '" by ' in x.get('topic', '') else '')).lower() for x in h[-8:]]
    fresh = [b for b in pool if b.get('author', '').lower() not in recent]
    pool = fresh or pool
    # 2026-12-21 2:12 PM CT SIBLING SHORTS: short1 and short2 of one run pick at the same moment and cannot see each other.
    # Test run 50886913798 built TWO Shorts on Machiavelli's The Prince, both on fear and love. The authors are split:
    # short1 picks from every other author (sorted by name), short2 from the rest, so one run never repeats an author.
    _job = __import__('os').environ.get('JOB', '')
    if _job in ('short1', 'short2'):
        _auth = sorted({b.get('author', '') for b in pool})
        if len(_auth) > 1:
            _mine = set(_auth[(0 if _job == 'short1' else 1)::2])
            pool = [b for b in pool if b.get('author', '') in _mine] or pool
    # 2026-12-20 DEMAND RADAR (idea A6): 70% of picks are weighted by the channel's own YouTube VIEWS per author
    # (systems/shelfmade/stations/ideas/demand_radar.py), square-rooted so one 416-view Schopenhauer Short does not take
    # every slot; 30% stay a plain random pick so new authors keep being tried. BOOK_FAVORITES (2026-12-09) is only the
    # fallback when the analytics file cannot be read: measured 2026-12-20, Sun Tzu, Allen, Franklin and Emerson sat at
    # a median of 4 views per Short, below the channel median of 10.
    if random.random() < 0.7:
        try:
            import sys as _s; _s.path.insert(0, str(Path(__file__).parent / 'systems' / 'shelfmade' / 'stations' / 'ideas'))
            import demand_radar
            sc, _base = demand_radar.load_scores()
            w = [max(0.5, sc.get(b.get('author', ''), {}).get('score') or _base) ** 0.5 for b in pool]
            b = random.choices(pool, weights=w)[0]
            print('DEMAND RADAR pick: %s (score %s, metric YouTube views)' % (b.get('author'), sc.get(b.get('author', ''), {}).get('score')), flush=True)
            global PICKED_BY; PICKED_BY = 'radar'
            return b
        except Exception as e:
            print('DEMAND RADAR skipped:', str(e)[:120], flush=True)
            fav = [b for b in pool if any(k in b.get('author', '').lower() for k in BOOK_FAVORITES)]
            if fav:
                globals()['PICKED_BY'] = 'favorites'; return random.choice(fav)
    globals()['PICKED_BY'] = 'random'
    return random.choice(pool)


def pick(llm=None):
    import os
    if os.environ.get('WB_BOOKS', '0') == '1' and os.environ.get('WB_SERIES_JOB', '0') == '1':
        # 2026-12-20 SERIES (idea B2): job "series" builds the next part of a three-part run on one book
        # (systems/shelfmade/stations/ideas/series.py). Nothing due today: a sentinel line, the job skips its release.
        import sys as _s; _s.path.insert(0, str(Path(__file__).parent / 'systems' / 'shelfmade' / 'stations' / 'ideas'))
        import series
        h = history(); e = series.next_entry(h, pick_book)
        if not e:
            print('NO_SERIES_PART_DUE'); return 'NO_SERIES_PART_DUE'
        print('SERIES pick:', json.dumps(e['series'], ensure_ascii=False), e['book'], 'by', e['author'], flush=True)
        HIST.parent.mkdir(exist_ok=True); h.append(e); HIST.write_text(json.dumps(h[-300:], indent=1))
        return e['topic']
    if os.environ.get('WB_BOOKS', '0') == '1' and os.environ.get('WB_SECOND_LIFE', '0') == '1':
        # 2026-12-20 SECOND LIFE (studio idea B6): job "second" rebuilds a book whose author does well here but whose own
        # Short got few views (systems/shelfmade/stations/ideas/second_life.py, metric YouTube views). None left: a normal pick.
        try:
            import sys as _s; _s.path.insert(0, str(Path(__file__).parent / 'systems' / 'shelfmade' / 'stations' / 'ideas'))
            import second_life
            c = second_life.pick()
            if c:
                h = history(); t = second_life.topic(c)
                print('SECOND LIFE pick:', json.dumps(c, ensure_ascii=False), flush=True)
                HIST.parent.mkdir(exist_ok=True); h.append({'topic': t, 'cat': 'classic books', 'book': c['book'], 'author': c['author'], 'picked_by': 'second_life',
                          'second_life': c, 'built_at': __import__('datetime').datetime.now(__import__('datetime').timezone.utc).strftime('%Y-%m-%dT%H:%MZ')})
                HIST.write_text(json.dumps(h[-300:], indent=1)); return t
            print('SECOND LIFE: no candidate left, normal pick', flush=True)
        except Exception as e:
            print('SECOND LIFE skipped:', str(e)[:160], flush=True)
    if os.environ.get('WB_BOOKS', '0') == '1':
        h = history(); b = pick_book(h)
        # test 2026-12-10: "boldest line" invited invented quotes (a bootstraps line put on Booker T. Washington). Ask for a real, well-known idea instead.
        t = 'The best-known, boldest idea that is truly in the classic book "%s" by %s, and what it means for your life today' % (b['title'], b['author'])
        HIST.parent.mkdir(exist_ok=True); h.append({'topic': t, 'cat': 'classic books', 'book': b['title'], 'author': b.get('author', ''), 'picked_by': PICKED_BY,
                  'built_at': __import__('datetime').datetime.now(__import__('datetime').timezone.utc).strftime('%Y-%m-%dT%H:%MZ')}); HIST.write_text(json.dumps(h[-300:], indent=1))
        return t
    if llm is None:
        import llm as _l; llm = _l
    h = history(); cat = pick_cat(h); extra = ''
    part2 = None
    if h and random.random() < 0.25 and not h[-1].get('part2'):   # every 4th video or so: a follow-up series episode
        part2 = h[-1]
        cat = part2['cat']
    try:
        import learned, winners
        extra = (learned.trending('shelfmade') or '')[:900] + (winners.follow_up('shelfmade') or '')[:500]
    except Exception:
        pass
    follow = ('IMPORTANT: these must be PART 2 follow-ups of the earlier video "%s": same audience question, a NEW angle, and each topic must start with "Part 2: ". ' % part2['topic']) if part2 else ''
    p = (follow + 'Invent 6 fresh whiteboard-explainer video topics in the category "%s". Each must be a concrete, curious, true idea a general viewer wants to learn in 6-8 minutes, '
         'drawable with simple pictures, no politics, no medical or investment advice. Do NOT repeat or resemble these already made: %s. '
         '%s Return {"topics":["plain-words topic",...]}.' % (cat, '; '.join(x['topic'] for x in h[-60:]) or 'none', extra))
    d = llm.json_call('You are a creative director for explainer videos. Return ONLY JSON.', p, temperature=1.0, max_tokens=800)
    low = [x['topic'].lower() for x in h]
    for t in d.get('topics', []):
        t = str(t).strip()[:140]
        if t and t.lower() not in low:
            HIST.parent.mkdir(exist_ok=True); h.append({'topic': t, 'cat': cat, **({'part2': True, 'parent': part2['topic']} if part2 else {})}); HIST.write_text(json.dumps(h[-300:], indent=1)); return t
    raise ValueError('no fresh topic')


if __name__ == '__main__':
    print(pick())
