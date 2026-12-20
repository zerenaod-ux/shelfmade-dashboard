"""REPEAT WATCH (2026-12-20): one look over every channel for videos that say the same thing twice, BEFORE the second one goes out.

Why: on 2026-12-20 two ShelfMade repeats were found by hand after they were approved and booked (gh697, gh701), and YouTube's
July 2026 wording of its "inauthentic content" rule names repetitive, template-like videos. Each system has its own builder
check, but nothing looked across what is already BOOKED. This does, from the cards every system writes (branches sys-*).

Report only. It never parks, cancels, posts or edits a video. It compares TITLES, so it cannot see two different titles that
tell the same story, and a pair it names is something to look at, not a proven repeat.
  python tools/repeat_watch.py <folder with <system>/cards/*.json> <out.json>"""
import datetime, glob, json, os, re, sys

LOOKBACK_DAYS = 30          # a topic may come back after a month
LIKE = 0.3                  # shared topic words / all topic words. Set on 2026-12-20's real cards: 0.6 found none, 0.3 found the true pairs
AUTHOR_DAYS, AUTHOR_MAX = 7, 2   # ShelfMade: more than this many Shorts by one author in this many days is a crowd
SAME = {'scent': 'smell', 'odor': 'smell', 'tune': 'song', 'music': 'song', 'melody': 'song', 'fatigu': 'tired', 'slump': 'tired',
        'exhaust': 'tired', 'sleepy': 'tired', 'lunch': 'afternoon', 'memori': 'memory', 'childhood': 'memory', 'anger': 'angry'}
STOP = set('how why what when the a an to of and in on for your you is it its at my our with by from up out over into get gets '
           'be are was were do does can cannot cant makes make made feel feels that this than leo mia one so without'.split())
NAMES = {'shelfmade': 'ShelfMade', 'mindlore': 'MindLore', 'doodles': 'Doodles', 'howitticks': 'How It Ticks'}


def words(title):
    """Topic words of a title: no emoji, no "| Leo & Mia", no author prefix, light stemming (thoughts, thought)."""
    t = re.sub(r'\|.*$', '', title or '')
    t = re.sub(r"^[A-Z][\w.' -]{1,30}:\s*", '', t)
    out = set()
    for w in re.findall(r"[a-z]+", t.lower().replace("'", '').replace('’', '')):
        if len(w) < 3 or w in STOP: continue
        for suf in ('ing', 'es', 'ed', 's'):
            if w.endswith(suf) and len(w) - len(suf) >= 4:
                w = w[:-len(suf)]; break
        w = w.rstrip('e')
        out.add(SAME.get(w, w))
    return out


def author(title):
    m = re.match(r"([A-Z][\w.' -]{1,30}):\s", title or '')
    return m.group(1) if m else None


def youtube(card):
    """(state, when) of the YouTube post: state is 'booked' or 'public', or None when it is not going out."""
    y = (card.get('publish') or {}).get('youtube') or {}
    state = y.get('state') or ('public' if y.get('public') else 'booked' if y.get('booked') else None)
    if y.get('parked') is True or state not in ('booked', 'public'): return None, None
    try: return state, datetime.datetime.fromisoformat(str(y.get('slot')).replace('Z', '+00:00'))
    except ValueError: return None, None


def like(a, b):
    """0 to 1. Two shared topic words are needed, so one common word never makes a pair."""
    both = a & b
    return len(both) / len(a | b) if len(both) >= 2 else 0.0


def live_rows(cards, now):
    rows = []
    for c in cards:
        state, at = youtube(c)
        if at is None or c.get('kind') not in (None, 'short') or not c.get('title'): continue
        if state == 'booked' and at < now: state = 'public'
        rows.append((at, state, c, words(c['title'])))
    return sorted(rows, key=lambda r: r[0])


def crowds(cards, now):
    """Authors with more than AUTHOR_MAX Shorts inside AUTHOR_DAYS, when at least one of them is still booked."""
    by = {}
    for at, state, c, _ in live_rows(cards, now):
        a = author(c['title'])
        if a: by.setdefault(a, []).append((at, state, c))
    out = []
    for a, v in by.items():
        best = []
        for at, _, _ in v:
            win = [x for x in v if 0 <= (x[0] - at).total_seconds() < AUTHOR_DAYS * 86400]
            if len(win) > max(AUTHOR_MAX, len(best)) and any(x[1] == 'booked' for x in win): best = win
        if best: out.append({'author': a, 'count': len(best), 'from': best[0][0].strftime('%Y-%m-%d'), 'to': best[-1][0].strftime('%Y-%m-%d'),
                             'titles': [x[2]['title'] for x in best]})
    return out


def find(cards, now):
    """Pairs on one channel where the later video is still booked and the earlier is at most LOOKBACK_DAYS before it."""
    rows = live_rows(cards, now)
    out = []
    for i, (at, state, c, w) in enumerate(rows):
        if state != 'booked': continue
        best = None
        for at0, _, c0, w0 in rows[:i]:
            if (at - at0).days > LOOKBACK_DAYS or c0['id'] == c['id']: continue
            s = like(w, w0)
            if s >= LIKE and (best is None or s > best[0]): best = (s, at0, c0)
        if best:
            out.append({'id': c['id'], 'title': c['title'], 'goes_out': at.strftime('%Y-%m-%dT%H:%MZ'), 'like': round(best[0], 2),
                        'earlier_id': best[2]['id'], 'earlier_title': best[2]['title'], 'earlier_at': best[1].strftime('%Y-%m-%dT%H:%MZ')})
    return out


def main(folder, out, now=None):
    now = now or datetime.datetime.now(datetime.timezone.utc)
    res = {'at': now.strftime('%Y-%m-%dT%H:%MZ'), 'note': 'Report only. Title comparison; a pair is something to look at.', 'systems': []}
    for k, name in NAMES.items():
        files = glob.glob(os.path.join(folder, k, 'cards', '*.json')); cards = []
        for f in files:
            try: cards.append(json.load(open(f)))
            except (OSError, ValueError): print('unreadable card:', os.path.basename(f))
        # no cards means it was not checked, which must never read as "no repeats"
        res['systems'].append({'system': k, 'name': name, 'checked': len(cards), 'repeats': find(cards, now) if cards else None,
                               'crowds': crowds(cards, now) if cards else None})
    json.dump(res, open(out, 'w'), indent=1, ensure_ascii=False)
    for s in res['systems']:
        print('%s: %s' % (s['name'], 'NOT CHECKED, no cards' if s['repeats'] is None else '%d cards, %d possible repeats' % (s['checked'], len(s['repeats']))))
        for r in s['repeats'] or []: print('   %s %s  ~  %s %s  (%.2f)' % (r['goes_out'][:10], r['title'], r['earlier_at'][:10], r['earlier_title'], r['like']))
        for c in s['crowds'] or []: print('   %s: %d Shorts from %s to %s: %s' % (c['author'], c['count'], c['from'], c['to'], '; '.join(c['titles'])))
    return res


if __name__ == '__main__': main(*sys.argv[1:3])
