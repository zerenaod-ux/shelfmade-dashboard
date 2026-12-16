"""BREAKOUT FOLLOW-UPS (owner 2026-12-16): when a Short beats 2x the channel's median views within its first day,
  (a) boost its theme in the learning file (story_learn.py merges data/breakouts-<brand>.json "boost"), and
  (b) queue 2 to 3 follow-up topics on the same angle in data/breakout-ideas-<brand>.json.
story_short.py takes a queued follow-up first, writes it in the winner's format (myth-busting hook, Why title with emoji,
about 30 to 40 s, real citations, fact check) and it goes through the normal review and posting path. The publisher posts
follow-ups first (publisher.creative_first). Reusable for mindlore, shelfmade and doodles (analytics/<brand>.json).
  python breakout.py <brand>                 detect new breakouts (from data/analytics/<brand>.json) and queue follow-ups
  python breakout.py <brand> --force <video id>   treat one video as a breakout now
  python breakout.py <brand> --pending       print how many follow-ups wait (0 if none)"""
import datetime, json, re, sys
from pathlib import Path
B = Path(__file__).resolve().parent
MULT, MAX_AGE_H, MIN_VIEWS, N_IDEAS, BOOST_DAYS = 2.0, 36, 200, 3, 14


def load(p, d):
    try: return json.loads(Path(p).read_text())
    except Exception: return d


def save(p, d): Path(p).parent.mkdir(parents=True, exist_ok=True); Path(p).write_text(json.dumps(d, indent=1, ensure_ascii=False) + '\n')


def secs(iso):
    m = re.match(r'PT(?:(\d+)M)?(?:(\d+)S)?$', str(iso or ''))
    return (int(m.group(1) or 0) * 60 + int(m.group(2) or 0)) if m else 0


def norm(t): return re.sub(r'[^a-z0-9 ]', '', str(t).lower()).strip()


_STOP = {'why', 'what', 'when', 'your', 'you', 'with', 'from', 'that', 'this', 'make', 'makes', 'feel', 'feels', 'just', 'into', 'than', 'they', 'have', 'does', 'still'}
def keys(t): return {w.rstrip('s') for w in re.findall(r'[a-z]{4,}', str(t).lower()) if w not in _STOP}
def too_close(t, used):
    """Same topic in other words: two or more key words shared with a title or theme we already used."""
    k = keys(t); return any(len(k & keys(u)) >= 2 for u in used)


def hist_file(brand): return B / ('data/mindlore/story-shorts.json' if brand == 'mindlore' else 'data/story-shorts-%s.json' % brand)


def used_topics(brand):
    """Every title and theme this brand already used (story history + YouTube titles), normalized."""
    out = set()
    for i in load(hist_file(brand), {'items': []}).get('items', []):
        out.add(norm(i.get('title'))); out.add(norm(i.get('theme')))
    for v in load(B / ('data/analytics/%s.json' % brand), {}).get('videos', []): out.add(norm(v.get('title')))
    for i in load(B / ('data/breakout-ideas-%s.json' % brand), []): out.add(norm(i.get('theme')))
    out.discard(''); return out


def theme_of(brand, title):
    t = norm(title)[:40]
    for f in (hist_file(brand), B / ('data/story-learn-log-%s.json' % brand)):
        for i in reversed(load(f, {'items': []}).get('items', [])):
            if t and norm(i.get('title', '')).startswith(t): return i.get('theme') or ''
    return ''


def ideas_for(brand, v, theme):
    """2 to 3 fresh follow-up topics on the winner's angle. Free writer (ml_autoscripts._call); a short safe list if it fails."""
    used = used_topics(brand)
    chan = {'mindlore': 'MindLore, a psychology channel (everyday feelings explained with real research)',
            'shelfmade': 'ShelfMade, a channel about classic books vs today (themes are "Book title by Author")',
            'doodles': 'Animation Doodles, short funny cartoon stories with Leo and Mia'}.get(brand, brand)
    prompt = ('Our %s Short "%s" (theme: %s) got %d views in its first day, about %.1fx our usual. Suggest %d NEW follow-up topics on the SAME angle '
              '(same kind of everyday feeling or moment, so the same viewers want the next one), each a clearly different subject that a viewer can '
              'picture at once, backed by real published research. Never repeat or reword these used titles: %s. '
              'Return JSON: {"themes": ["why ...", ...]} with short lowercase themes like "why you replay one sad song on repeat".'
              % (chan, v['title'], theme or 'n/a', v['views'], v.get('x', 2.0), N_IDEAS, sorted(used)[:80]))
    got = []
    try:
        sys.path.insert(0, str(B)); import ml_autoscripts as M
        d = M._call(prompt)
        got = [str(t).strip() for t in (d.get('themes') if isinstance(d, dict) else []) or []]
    except Exception as e:
        print('breakout: writer failed:', str(e)[:120], flush=True)
    if len(got) < 2 and 'sad song' in norm(v['title']):   # owner's examples (2026-12-16) plus fresh ones; too_close() drops repeats
        got += ['why a song gets stuck in your head after a breakup', 'why happy songs can make you cry', 'why you replay one sad song on repeat',
                'why a song from your teens still hits hardest', 'why a minor key sounds sad to you', 'why music from a breakup still stings years later']
    out = []
    for t in got:
        if t and norm(t) not in used and not too_close(t, used | {norm(x) for x in out}): out.append(t)
        elif t: print('breakout: dropped (already covered):', t, flush=True)
    return out[:N_IDEAS]


def act(brand, v, why):
    st_f = B / ('data/breakouts-%s.json' % brand); st = load(st_f, {'done': {}, 'boost': {}})
    if v['id'] in st['done']: print('breakout: already handled', v['id']); return 0
    theme = theme_of(brand, v['title'])
    until = (datetime.date.today() + datetime.timedelta(days=BOOST_DAYS)).isoformat()
    if theme: st['boost'][theme] = {'w': 1.0, 'until': until, 'from': v['title']}
    ideas = ideas_for(brand, v, theme)
    q_f = B / ('data/breakout-ideas-%s.json' % brand); q = load(q_f, [])
    for t in ideas: q.append({'theme': t, 'source_title': v['title'], 'source_views': v['views'], 'added': datetime.date.today().isoformat()})
    save(q_f, q)
    st['done'][v['id']] = {'title': v['title'], 'views': v['views'], 'why': why, 'theme': theme, 'ideas': ideas, 'at': datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')}
    save(st_f, st)
    print('breakout: %s "%s" %s -> boost theme "%s", follow-ups: %s' % (brand, v['title'], why, theme, ideas), flush=True)
    return len(ideas)


def detect(brand, force=None):
    vids = [v for v in load(B / ('data/analytics/%s.json' % brand), {}).get('videos', [])
            if v.get('privacy', 'public') == 'public' and 0 < secs(v.get('duration')) <= 180]
    now = datetime.datetime.now(datetime.timezone.utc)
    def age_h(v):
        try: return (now - datetime.datetime.fromisoformat(str(v['published']).replace('Z', '+00:00'))).total_seconds() / 3600
        except Exception: return 1e9
    mature = sorted([v for v in vids if age_h(v) >= 48], key=lambda v: v['published'])[-30:]
    med = sorted(int(v.get('views', 0)) for v in mature)[len(mature) // 2] if mature else 0
    print('breakout: %s median of last %d mature Shorts = %d views' % (brand, len(mature), med), flush=True)
    n = 0
    for v in vids:
        x = (int(v.get('views', 0)) / med) if med else 0
        v = dict(v, x=round(x, 1))
        if force and v['id'] == force:
            n += act(brand, v, 'forced: %d views at %.0f h, %.1fx median %d' % (v['views'], age_h(v), x, med)); continue
        if not force and age_h(v) <= MAX_AGE_H and int(v.get('views', 0)) >= max(MIN_VIEWS, MULT * med):
            n += act(brand, v, '%d views at %.0f h, %.1fx median %d' % (v['views'], age_h(v), x, med))
    return n


if __name__ == '__main__':
    a = sys.argv[1:]; brand = a[0] if a else 'mindlore'
    if '--pending' in a: print(len(load(B / ('data/breakout-ideas-%s.json' % brand), []))); sys.exit(0)
    detect(brand, a[a.index('--force') + 1] if '--force' in a else None)
