"""TITLE LAB for ShelfMade (studio idea D4, built 2026-12-20). Station: Script.

The writer gives each Short ONE title ("Surname: claim, 3-9 words, one emoji") and it was used unseen. The lab writes
several titles that keep the SAME claim and author (the spoken hook states that claim, so a title may only change its
words), drops any that break the variety guard (systems/shared/variety_guard.title_check against the channel's recent
titles), and scores the rest against the channel's OWN numbers: the judge is shown this channel's 8 most viewed and 8
least viewed Shorts with their YouTube VIEWS (data/analytics/shelfmade.json, Shorts at least 3 days old) and the
candidates in random order with no sign of which one the writer made (blind: the How It Ticks opening judge gave its own
line 8 and the same line 3 when shown as the current one, 2026-12-20).
The writer's title is always a candidate, so the lab can only keep or improve it; any failure keeps the writer's title.

What is NOT known yet: whether a higher score brings more views. The picked title, its score and the writer's title are
saved on the build's history entry (data/wb-history.json -> title_lab) so later views can decide. Metric: YouTube views
at 7 days per Short, lab-picked vs writer-kept.
"""
import datetime, json, random, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
EMOJI = re.compile(r'[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F]')


FLOOR = 7.0      # 2026-12-21: a picked title must reach this, or the lab rewrites (see run)
REWRITES = 2


def _load(p, d):
    try: return json.loads(Path(p).read_text())
    except Exception: return d


def _sec(iso):
    m = re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$', str(iso or ''))
    return None if not m else sum(int(x or 0) * k for x, k in zip(m.groups(), (3600, 60, 1)))


def winners(videos=None, now=None, n=8):
    """(top, bottom): lists of (title, views) among this channel's Shorts at least 3 days old. Metric: YouTube views."""
    now = now or datetime.datetime.now(datetime.timezone.utc)
    vids = videos if videos is not None else (_load(ROOT / 'data' / 'analytics' / 'shelfmade.json', {}) or {}).get('videos', [])
    rows = []
    for v in vids:
        s = _sec(v.get('duration'))
        try: age = (now - datetime.datetime.fromisoformat(v['published'].replace('Z', '+00:00'))).days
        except Exception: continue
        if s is None or s > 75 or age < 3 or not v.get('title'): continue
        rows.append((v['title'], v.get('views') or 0))
    rows.sort(key=lambda r: -r[1])
    return rows[:n], rows[-n:][::-1]


def surname(title):
    head = str(title).split(':')[0] if ':' in str(title) else ''
    w = re.findall(r"[A-Za-z']+", head)
    return w[-1].lower() if 0 < len(w) <= 4 else ''


def well_formed(t, writer):
    t = str(t).strip()
    if ':' not in t or len(t) > 90: return False
    if surname(t) != surname(writer): return False   # same author, named first
    n = len(re.findall(r"[A-Za-z0-9']+", EMOJI.sub('', t.split(':', 1)[1])))
    return 3 <= n <= 9


def recent_titles(brand='shelfmade', n=20):
    h = _load(ROOT / 'data' / 'variety' / ('%s.json' % brand), {}) or {}
    return [x.get('title') for x in h.get('titles', [])][-n:]


def ask_candidates(script, n, ask, push=''):
    hook = ''
    try: hook = script['panels'][0]['sentences'][0]['say']
    except Exception: pass
    d = ask('You write YouTube Shorts titles for a classic-book channel. Return ONLY JSON.',
            push + 'Current title: "%s"\nThe video opens by saying: "%s"\nWrite %d NEW titles that keep the SAME author first ("Surname: ...") and the '
            'SAME claim, in different words: 3-9 words after the colon, plain words, no quotes, ONE emoji at the end. Vary the shape '
            '(a bold claim, a surprising contrast, a warning, a promise). Return {"titles":["..."]}.' % (script.get('title', ''), hook, n))
    return [str(t).strip() for t in (d.get('titles') or []) if str(t).strip()]


def ask_scores(cands, top, bottom, ask, rnd=random):
    order = list(range(len(cands))); rnd.shuffle(order)
    lines = '\n'.join('%d. %s' % (k + 1, cands[i]) for k, i in enumerate(order))
    d = ask('You judge YouTube Shorts titles against one channel\'s real results. Return ONLY JSON.',
            'This channel\'s MOST viewed Shorts (YouTube views):\n%s\n\nIts LEAST viewed Shorts:\n%s\n\nScore each title below 0 to 10: how likely is a '
            'stranger scrolling this channel to click, judged by what worked HERE. Titles:\n%s\nReturn {"scores":[number per title, in the order given]}.'
            % ('\n'.join('- %s (%d views)' % r for r in top), '\n'.join('- %s (%d views)' % r for r in bottom), lines))
    sc = d.get('scores') or []
    out = [None] * len(cands)
    for k, i in enumerate(order):
        try: out[i] = float(sc[k])
        except Exception: pass
    return out


def run(script, ask, n=6, recent=None, videos=None, rnd=random):
    import variety_guard
    writer = str(script.get('title', ''))
    rec = {'writer': writer, 'picked': writer, 'by': 'writer kept', 'candidates': []}
    recent = recent_titles() if recent is None else recent
    try: cands = ask_candidates(script, n, ask)
    except Exception as e: rec['error'] = str(e)[:120]; cands = []
    pool = [writer]
    for c in cands:
        if c in pool or not well_formed(c, writer): continue
        why = variety_guard.title_check('shelfmade', c, recent)
        if why: rec['candidates'].append({'title': c, 'dropped': why}); continue
        pool.append(c)
    if len(pool) == 1: return rec
    top, bottom = winners(videos)
    try: scores = ask_scores(pool, top, bottom, ask, rnd)
    except Exception as e: rec['error'] = str(e)[:120]; return rec
    # FLOOR (2026-12-21 8:50 AM CT): the Dec 21 daily build posted "Hawkins: Follow this blueprint for certain results"
    # at 4.0 of 10, because it beat a 3.0 writer title and nothing asked for better. Below FLOOR: ask again, shown the
    # channel's most viewed titles and the low score, up to REWRITES rounds; every round's titles are scored together.
    rounds = 0
    while rounds < REWRITES and max([x for x in scores if x is not None] or [0]) < FLOOR:
        rounds += 1
        bi = max(range(len(pool)), key=lambda i: scores[i] if scores[i] is not None else -1)
        push = ('The best title so far scored only %s of 10 against this channel: "%s". These titles got the MOST views here: %s. '
                'Write titles closer to what worked here: a bold, concrete claim about the reader\'s life, not a book summary. '
                % (scores[bi], pool[bi], '; '.join(r[0] for r in top[:5])))
        try: more = ask_candidates(script, n, ask, push)
        except Exception as e: rec.setdefault('notes', []).append('rewrite round %d failed: %s' % (rounds, str(e)[:80])); break
        added = 0
        for c in more:
            if c in pool or not well_formed(c, writer): continue
            why = variety_guard.title_check('shelfmade', c, recent)
            if why: rec['candidates'].append({'title': c, 'dropped': why}); continue
            pool.append(c); added += 1
        if not added: break
        try: scores = ask_scores(pool, top, bottom, ask, rnd)
        except Exception as e: rec.setdefault('notes', []).append('rescore failed: %s' % str(e)[:80]); break
    rec['candidates'] = [c for c in rec['candidates'] if 'dropped' in c]
    for t, s in zip(pool, scores): rec['candidates'].append({'title': t, 'score': s, 'writer': t == writer})
    rec['writer_score'] = scores[0]
    best = max(range(len(pool)), key=lambda i: (scores[i] if scores[i] is not None else -1, i == 0))
    if scores[best] is not None and (scores[0] is None or scores[best] > scores[0]):
        rec.update(picked=pool[best], picked_score=scores[best], by='lab')
    rec['floor'] = {'floor': FLOOR, 'rewrite_rounds': rounds, 'met': (scores[best] or 0) >= FLOOR}
    return rec


def apply(script, ask, n=6, recent=None):
    try:
        rec = run(script, ask, n, recent)
    except Exception as e:
        rec = {'writer': script.get('title'), 'picked': script.get('title'), 'by': 'writer kept', 'error': str(e)[:120]}
    return dict(script, title=rec['picked'], title_lab=rec)


def remember(hist, script, rec):
    for e in reversed(hist or []):
        if isinstance(e, dict) and e.get('topic') == script.get('topic') and not e.get('title_lab'):
            e['title_lab'] = {'picked': rec.get('picked'), 'writer': rec.get('writer'), 'by': rec.get('by'),
                              'picked_score': rec.get('picked_score'), 'writer_score': rec.get('writer_score')}
            return True
    return False
