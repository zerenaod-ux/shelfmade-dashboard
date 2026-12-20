"""ROOM TITLES (2026-12-20, 4:05 PM CT): a room title that says nothing never reaches a video.

Why: the Lao Tzu second-life Short (card #718, run 50680838653) had a last room called "The Room", and the hold beat
("Stay for #3: The Room") and its payoff pop show that name on screen. The writer is asked for room names like "The Kitchen",
but a free model sometimes returns a generic one, and wb_writer falls back to "Next idea" when the title is empty.

generic(title): True when every word is a filler word (the, room, door, next, idea, final, secret, ...).
fix(script): each generic room title is rewritten from the room's own sentences: the strongest content word that no other
room title uses, as "The <Word>" (or "The <Word> <Word>" when two short words fit). Records what changed in script['room_titles'].
No model is called, so it works when every free model answers 429."""
import re

FILLER = set('''the a an room rooms door doors place space next inside chamber hall hallway step steps level levels deeper idea ideas
part parts area zone section final last first secret hidden another new chapter stage stop point one two three four five
this that our your my its here there way end start beginning middle core truth lesson key main big small open closed'''.split())
STOP = set('''the a an and or but so to of in on at for from by with into over under about as is are was were be been being it its
this that these those you your we our they their he his she her i me my not no yes do does did can could would should will
just only even still also very more most less much many any some all every each than then when where why how what who which
said says say tells told believed believe thought think knew know wrote write because while though if like become becomes'''.split())


def words(t):
    return re.findall(r"[A-Za-z][A-Za-z'-]+", str(t or ''))


def generic(title):
    w = [x.lower() for x in words(title)]
    return not w or all(x in FILLER for x in w)


def _candidates(panel, avoid):
    seen, out = set(), []
    for s in panel.get('sentences') or []:
        it = s.get('item') if isinstance(s.get('item'), dict) else {}
        for src in (it.get('label'), it.get('text'), it.get('anchor'), s.get('say')):
            for w in words(src):
                lw = w.lower().strip("'")
                if len(lw) < 4 or lw in STOP or lw in FILLER or lw in avoid or lw in seen: continue
                seen.add(lw); out.append(w.strip("'"))
    return out


# 2026-12-20 4:30 PM CT: "Room N" was the last fallback and is as empty as "The Room". When a room has no usable word, the
# title comes from the book's idea (the Short's claim after the author, the book title, the other rooms' words); only if all
# of those are used up, from a fixed list of concrete objects that fit a whiteboard drawing.
OBJECTS = ['The Lantern', 'The Compass', 'The Mirror', 'The Anchor', 'The Bridge', 'The Clock', 'The Seed', 'The Ladder',
           'The Map', 'The Candle', 'The Window', 'The River']


def _idea_words(script, avoid):
    src = []
    title = str(script.get('title', ''))
    src.append(title.split(':', 1)[1] if ':' in title else title)
    for k in ('claim', 'idea', 'book', 'hook'):
        if script.get(k): src.append(str(script[k]))
    for p in script.get('panels') or []:
        for s in p.get('sentences') or []: src.append(s.get('say'))
    seen, out = set(), []
    for x in src:
        for w in words(x):
            lw = w.lower().strip("'")
            if len(lw) < 4 or lw in STOP or lw in FILLER or lw in avoid or lw in seen: continue
            seen.add(lw); out.append(w.strip("'"))
    return out


def fix(script):
    panels = script.get('panels') or []
    author = set(x.lower() for x in words(str(script.get('title', '')).split(':')[0]))
    used = set()
    for p in panels:
        if not generic(p.get('title')): used.update(x.lower() for x in words(p.get('title')))
    changed = []
    for i, p in enumerate(panels):
        old = p.get('title')
        if not generic(old): continue
        c = _candidates(p, used | author) or _idea_words(script, used | author)
        if c: new = 'The ' + c[0][:1].upper() + c[0][1:]
        else: new = next(x for x in OBJECTS if x.lower().split()[-1] not in used)   # never "Room N" (2026-12-20)
        new = new[:28]
        p['title'] = new; used.update(x.lower() for x in words(new))
        changed.append({'room': i + 1, 'was': old, 'now': new})
    if changed: script['room_titles'] = changed
    return script
