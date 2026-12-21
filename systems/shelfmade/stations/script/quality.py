"""WRITER QUALITY (2026-12-20, ~7:00 PM CT): three checks on every ShelfMade Short script before it is voiced.

Why (measured on 2026-12-20's self-reviews):
  - the series test Marcus Aurelius Part 1 (run 50701089076 retest) scored 9/10 because its opening line had a grammar slip
    ("every little bad news"); nothing checked grammar at all;
  - the rebuilt Lao Tzu Short (gh718, 8SgPN-5bJUY) scored 9/10 because room 3 was "The Secret Garden", a metaphor that says
    nothing about what the room teaches, and because of filler lines that add no fact ("Think about that.").

1. ROOM TITLES THAT TEACH: a room title must share a content word (light stem) with what the room says. A title that does not
   (a loose metaphor) is rewritten from the room's own strongest word, the way room_titles.py does for generic titles.
2. FILLER LINES: a line with fewer than two content words, no number and no drawing on it ("Think about that.", "Let that
   sink in.") is cut, never the first line (the hook) or a room's last line, and a room always keeps at least two lines.
3. GRAMMAR: every spoken line is proofread by a free model through systems/shared/ai.py (one AI path), asked to fix grammar
   ONLY. A fix is accepted when it keeps every number and changes at most 30% of the words; otherwise the line stays as
   written. When no model answers, the log says "GRAMMAR RAN ON LOCAL RULES ONLY" and a few local rules still apply
   ("every" + a plural or uncountable noun, "a" before a vowel sound, doubled words).
check(script, ask=None) -> script with script['quality'] = what changed. Never raises (keep posting)."""
import re

STOP = set('''the a an and or but so to of in on at for from by with into over under about as is are was were be been being it its
this that these those you your we our they their he his she her i me my not no yes do does did can could would should will
just only even still also very more most less much many any some all every each than then when where why how what who which
said says say tells told believed believe thought think knew know wrote write because while though if like become becomes
here there now right let lets let's thing things way really okay well yeah wow sink stop see look imagine picture'''.split())
FILLER_ROOM = set('''the a an room door place space next inside final last first secret hidden another new chapter stage
step level part idea lesson key truth way'''.split())
FILLER_PHRASES = ("isn't it wild", "isn't it crazy", "isn't it amazing", 'think about that', 'let that sink in', "here's the thing", 'wild, right', 'crazy, right', 'but wait',
                  "and that's not all", 'pretty amazing', 'mind blown', 'sounds simple', 'right?')
UNCOUNTABLE = set('news advice information furniture luggage knowledge evidence progress homework research money'.split())


def words(t):
    return re.findall(r"[A-Za-z][A-Za-z'-]+", str(t or ''))


def stem(w):
    w = re.sub(r"'s$", '', w.lower().strip("'"))
    for suf in ('ing', 'ness', 'ment', 'ers', 'er', 'ed', 'es', 's', 'ly'):
        if len(w) > len(suf) + 3 and w.endswith(suf): return w[:-len(suf)]
    return w


def content(t):
    return [w for w in words(t) if w.lower() not in STOP and len(w) > 2]


# 1. room titles that teach -----------------------------------------------------------------------------------------
def _room_words(p):
    out = []
    for s in p.get('sentences') or []:
        it = s.get('item') if isinstance(s.get('item'), dict) else {}
        for src in (s.get('say'), it.get('label'), it.get('text'), it.get('anchor')): out += content(src)
    return out


VERBS = set('''choose chose chosen comes came come belongs belong wrote write makes made make takes took take gives gave give keeps
kept keep feel feels felt tells told turn turns turned shows showed show means meant mean leads led lead lets wants wanted need needs
needed starts started stop stops stopped get gets got goes went find finds found learn learns learned teach teaches taught live lives'''.split())


def _best_noun(p, avoid):
    """The word the room is about: a drawing's label first (it names the concept), else the most repeated content word
    that is not a common verb, longest on a tie."""
    for s in p.get('sentences') or []:
        it = s.get('item') if isinstance(s.get('item'), dict) else {}
        lab = content(it.get('label'))
        if lab and len(lab) <= 2 and len(' '.join(lab)) <= 20 and not any(w.lower() in avoid or w.lower() in VERBS for w in lab):
            return ' '.join(lab)   # a drawing's whole label ("Wooden Ship"), never its first word alone ("The Wooden", run 50703206766)
    count = {}
    for w in _room_words(p):
        lw = w.lower()
        if lw in avoid or lw in VERBS or len(lw) < 4 or lw.endswith('ing') or lw.endswith('ed'): continue
        k = stem(lw); count.setdefault(k, [0, w]); count[k][0] += 1
    if not count: return None
    return max(count.values(), key=lambda v: (v[0], len(v[1])))[1]


def fix_room_titles(script, changed, ask=None):
    panels = script.get('panels') or []
    author = set(w.lower() for w in words(str(script.get('title', '')).split(':')[0]))
    titles = [p.get('title') or '' for p in panels]
    used = set(w.lower() for t in titles for w in words(t))
    for i, p in enumerate(panels):
        t = p.get('title') or ''
        tw = [stem(w) for w in words(t) if w.lower() not in FILLER_ROOM]
        body = set(stem(w) for w in _room_words(p))
        if tw and any(x in body for x in tw) and t.lower() not in [x.lower() for x in titles[:i]]: continue   # names something the room says, and no earlier room has it (50716248513 had 'The Free Speech' twice)
        new = None
        if ask:   # 2026-12-20 ~7:25 PM CT: the label rule gave 'The Pencil' for a room about letting go (run 50705381664)
            try:
                got = ask('You name rooms in a short whiteboard video.',
                          'These lines make one room. Give it a 2 to 3 word name that says WHAT THE ROOM TEACHES, as "The <Noun>" '
                          'or "The <Adjective> <Noun>", using a word that appears in the lines. Answer JSON {"title": "..."}.\nLINES:\n' +
                          '\n'.join(s.get('say', '') for s in p.get('sentences') or []))
                cand = str((got or {}).get('title') or '').strip().strip('"')[:28]
                cw = [stem(w) for w in words(cand) if w.lower() not in FILLER_ROOM]
                # 2026-12-21 1:45 PM CT (round 2c, run 50873386038): rooms 1 and 3 were both named 'The Inner Calm' and room 4
                # 'The Inner Peace' ('cand.lower() not in used' compared a whole title with single words, so it never refused).
                others = {stem(w.lower()) for k2, p2 in enumerate(panels) if k2 != i for w in words(p2.get('title') or '') if w.lower() not in FILLER_ROOM}
                if cand and 2 <= len(words(cand)) <= 4 and cw and all(c in body for c in cw[-1:]) and not (set(cw) & others):
                    new = cand if cand.lower().startswith('the ') else 'The ' + cand
            except Exception:
                new = None
        if not new:
            best = _best_noun(p, author | used)
            if not best: continue
            new = ('The ' + best[:1].upper() + best[1:])[:28]
        p['title'] = new; used.update(w.lower() for w in words(new))
        changed.append({'check': 'room title', 'room': i + 1, 'was': t, 'now': new})


# 2. filler lines -----------------------------------------------------------------------------------------------------
def filler(say):
    s = str(say or '').strip().lower()
    if any(ch.isdigit() for ch in s): return False
    if any(s.rstrip('.!?') == f.rstrip('.!??') or s == f for f in FILLER_PHRASES): return True
    if re.match(r"isn't it (wild|crazy|amazing|funny|strange)\b", s): return True   # round 2d: "Isn't it wild how your perception shapes reality daily?" (run 50881530470)
    return len(content(say)) < 2


def cut_filler(script, changed):
    for i, p in enumerate(script.get('panels') or []):
        ss = p.get('sentences') or []
        keep, cuts = [], 0
        for j, s in enumerate(ss):
            first_line = (i == 0 and j == 0)
            last_in_room = (j == len(ss) - 1)
            _stock = bool(re.match(r"isn't it (wild|crazy|amazing|funny|strange)\b", str(s.get('say') or '').strip().lower()))
            if (not first_line and not last_in_room and (not s.get('item') or (_stock and len(ss) - cuts > 3)) and filler(s.get('say'))
                    and len(ss) - cuts > 2):
                cuts += 1; changed.append({'check': 'filler', 'room': i + 1, 'cut': s.get('say')}); continue
            keep.append(s)
        p['sentences'] = keep


# 3. grammar ----------------------------------------------------------------------------------------------------------
def local_grammar(say):
    s = str(say or '')
    s2 = re.sub(r'\b(\w+) \1\b', r'\1', s, flags=re.I)                                    # doubled word
    s2 = re.sub(r'\b([Ee]very) ((?:[a-z]+ ){0,2})(%s)\b' % '|'.join(UNCOUNTABLE),
                lambda m: m.group(1) + ' piece of ' + m.group(2) + m.group(3), s2)
    s2 = re.sub(r'\b([Aa]) ([aeioAEIO]\w+)', lambda m: m.group(0) if m.group(2).lower().startswith(('one', 'once', 'eu')) else m.group(1) + 'n ' + m.group(2), s2)  # a apple -> an apple (u left alone: a useful, a unit)
    return s2


def _accept(old, new):
    if not new or not isinstance(new, str): return False
    if re.findall(r'\d+', old) != re.findall(r'\d+', new): return False
    a, b = [w.lower() for w in words(old)], [w.lower() for w in words(new)]
    if not a: return False
    diff = len(set(a) ^ set(b))
    return diff <= max(2, int(0.3 * len(a)))


def grammar(script, ask, changed, log):
    lines = [(i, j, s) for i, p in enumerate(script.get('panels') or []) for j, s in enumerate(p.get('sentences') or [])]
    fixed_by_model = False
    if ask and lines:
        try:
            got = ask('You are a careful English proofreader for short spoken video lines.',
                      'Fix grammar ONLY in each line (agreement, articles, countable/uncountable nouns, tense). Keep the '
                      'wording, meaning, numbers and length. If a line is correct, return it unchanged. Answer JSON '
                      '{"lines": [ ...same count, same order... ]}.\nLINES:\n' +
                      '\n'.join('%d. %s' % (k + 1, s.get('say', '')) for k, (_, _, s) in enumerate(lines)))
            out = got.get('lines') if isinstance(got, dict) else None
            if isinstance(out, list) and len(out) == len(lines):
                fixed_by_model = True
                for (i, j, s), new in zip(lines, out):
                    new = re.sub(r'^\s*\d+[.)]\s*', '', str(new or '')).strip()
                    old = s.get('say', '')
                    if new and new != old and _accept(old, new):
                        s['say'] = new; changed.append({'check': 'grammar', 'room': i + 1, 'was': old, 'now': new, 'by': 'model'})
        except Exception as e:
            log.append('grammar model: ' + str(e)[:120])
    if not fixed_by_model:
        log.append('GRAMMAR RAN ON LOCAL RULES ONLY')
    if ask and ':' in str(script.get('title', '')):   # 2026-12-20: the title too ('Events Don't Hurt You Your Reactions Do', run 50705381664)
        try:
            head, tail = str(script['title']).split(':', 1)
            emo = re.findall(r'[^\w\s\'\-,.!?()/:]+\s*$', tail); core = tail[:len(tail) - len(emo[0])] if emo else tail
            got = ask('You are a careful English proofreader for video titles.',
                      'Fix punctuation and grammar ONLY in this Title Case title (add a missing comma or apostrophe). Keep every word. '
                      'Answer JSON {"title": "..."}.\nTITLE: ' + core.strip())
            new = str((got or {}).get('title') or '').strip()
            if new and re.search(r',\s+(and|or)\b', new) and not re.search(r',\s+(and|or)\b', core): new = ''   # "Labor Six Hours, and Gain Freedom" (50707676149)
            if new and new != core.strip() and _accept(core, new):
                old = script['title']; script['title'] = head + ': ' + new + ((' ' + emo[0].strip()) if emo else '')
                changed.append({'check': 'grammar', 'room': 0, 'was': old, 'now': script['title'], 'by': 'model'})
        except Exception as e:
            log.append('title grammar: ' + str(e)[:120])
    for i, j, s in lines:   # local rules always run too (cheap, and catch what a model let through)
        old = s.get('say', ''); new = local_grammar(old)
        if new != old: s['say'] = new; changed.append({'check': 'grammar', 'room': i + 1, 'was': old, 'now': new, 'by': 'local'})


# 4. drawing matches its label (2026-12-20 ~7:15 PM CT): series test 50704790126 drew a SHIELD labelled "Anchor" and a KEY
# labelled "Door". When the label is a common object we have an emoji for and the drawn icon is something else, draw the label.
EMOJI = {'anchor': '⚓', 'door': '🚪', 'key': '🔑', 'candle': '🕯️', 'clock': '⏰', 'coin': '🪙', 'money': '💰', 'book': '📖',
         'phone': '📱', 'heart': '❤️', 'brain': '🧠', 'mind': '🧠', 'rocket': '🚀', 'tree': '🌳', 'seed': '🌱', 'sun': '☀️',
         'moon': '🌙', 'fire': '🔥', 'water': '💧', 'mountain': '⛰️', 'ship': '⛵', 'boat': '⛵', 'sword': '⚔️', 'crown': '👑',
         'lamp': '💡', 'bulb': '💡', 'idea': '💡', 'map': '🗺️', 'compass': '🧭', 'hourglass': '⏳', 'time': '⏳', 'scale': '⚖️',
         'mirror': '🪞', 'ladder': '🪜', 'bridge': '🌉', 'house': '🏠', 'home': '🏠', 'castle': '🏰', 'net': '🥅', 'bell': '🔔',
         'letter': '✉️', 'pen': '🖊️', 'scroll': '📜', 'gift': '🎁', 'trophy': '🏆', 'medal': '🏅', 'chain': '⛓️', 'lock': '🔒',
         'shield': '🛡️', 'target': '🎯', 'storm': '⛈️', 'rain': '🌧️', 'umbrella': '☂️', 'snail': '🐌', 'turtle': '🐢',
         'wallet': '👛', 'battery': '🔋', 'magnet': '🧲', 'flag': '🚩', 'calendar': '📅', 'mask': '🎭', 'eye': '👁️', 'ear': '👂',
         'pencil': '✏️', 'breath': '💨', 'breathe': '💨', 'wind': '💨', 'paper': '📄', 'note': '📝', 'notes': '📝', 'list': '📝',
         'tent': '⛺', 'traffic': '🚗', 'car': '🚗', 'energy': '⚡', 'fortress': '🏰', 'emperor': '👑', 'king': '👑', 'stress': '😣',
         'panic': '😱', 'calm': '😌', 'peace': '🕊️', 'anger': '😠', 'fear': '😨', 'joy': '😊', 'sleep': '😴', 'food': '🍎',
         'run': '🏃', 'walk': '🚶', 'friend': '🤝', 'team': '🤝', 'goal': '🎯', 'plan': '🗒️', 'habit': '🔁', 'step': '👣',
         # 2026-12-20 ~8 PM CT: series test 50706756699 drew a BUILDING for "Brick wall" and a BAG for "Bin" (no icon for either)
         'wall': '🧱', 'brick': '🧱', 'bin': '🗑️', 'trash': '🗑️', 'garbage': '🗑️', 'rubbish': '🗑️', 'armor': '🛡️', 'armour': '🛡️',
         'office': '🏢', 'desk': '🖥️', 'coffee': '☕', 'hour': '⏰', 'hours': '⏰', 'family': '👪', 'hug': '🤗', 'free': '🕊️',
         'freedom': '🕊️', 'wheel': '⚙️', 'gear': '⚙️', 'daylight': '☀️', 'rat': '🐀', 'race': '🏁', 'cold': '🥶', 'work': '💼',
         'urgency': '⏰', 'deadline': '⏰', 'grind': '⚙️', 'tired': '😴', 'sleep': '😴', 'night': '🌙', 'day': '☀️', 'life': '🌱',
         'rock': '🪨', 'rocks': '🪨', 'stone': '🪨', 'hill': '⛰️', 'backpack': '🎒', 'bag': '🎒', 'weight': '🏋️', 'clutter': '📦',
         'stuff': '📦', 'box': '📦', 'floor': '🧹', 'shoulder': '💪', 'pain': '🤕', 'ache': '🤕', 'desire': '💭', 'craving': '🍩',
         'boss': '👔', 'empire': '🏛️', 'ruler': '👑', 'prison': '⛓️', 'cell': '⛓️', 'letter': '✉️', 'text': '💬', 'message': '💬'}


def fix_icons(script, changed):
    try:
        import wb_emoji
        ok = lambda ch: wb_emoji.available() and wb_emoji.icon(ch)
    except Exception:
        ok = lambda ch: True
    for i, p in enumerate(script.get('panels') or []):
        for s in p.get('sentences') or []:
            it = s.get('item')
            if not isinstance(it, dict) or it.get('kind') != 'icon': continue
            lab = str(it.get('label') or '').strip().lower().rstrip('s') if len(str(it.get('label') or '')) > 3 else str(it.get('label') or '').strip().lower()
            _lw = words(it.get('label'))
            want = EMOJI.get(lab) or EMOJI.get(str(it.get('label') or '').strip().lower()) or (EMOJI.get(_lw[-1].lower()) if _lw else None)   # 'Open Door' -> door
            name = str(it.get('name') or '')
            drawn = name.split(':', 1)[1] if name.startswith('emoji:') else name
            if not want or drawn in (want, lab) or name == 'emoji:' + want: continue
            if not ok(want): continue
            changed.append({'check': 'icon', 'room': i + 1, 'label': it.get('label'), 'was': name, 'now': 'emoji:' + want})
            it['name'] = 'emoji:' + want


# 5. hook goes in a circle (2026-12-20 ~8 PM CT) -----------------------------------------------------------------------
# Series test 50706756699 opened "By mastering your thoughts like Aurelius, you finally control your mind, not events.":
# master ~ control, thoughts ~ mind, the same idea twice. A circular hook spends the first seconds saying nothing new.
SAME_IDEA = [set('master mastering mastered control controlling controlled rule ruling command commanding govern tame'.split()),
             set('thought thoughts mind minds thinking head brain'.split()),
             set('feel feeling feelings emotion emotions mood'.split()),
             set('habit habits routine routines'.split()),
             set('money wealth rich riches cash fortune'.split()),
             set('fear afraid scared fears'.split()),
             set('happy happiness joy joyful content'.split()),
             set('time hours days moments'.split()),
             set('work job career labor'.split())]


def _idea_hits(text):
    ws = [w.lower() for w in words(text)]
    return [k for k, g in enumerate(SAME_IDEA) for w in ws if w in g]


def circular(hook):
    """True when the hook names the same idea twice in different words (two different words of one SAME_IDEA group,
    in two different clauses), or repeats one content word."""
    clauses = [c for c in re.split(r'[,;:\u2014]|\bbut\b|\band\b', str(hook or '')) if c.strip()]
    if len(clauses) < 2: return False
    seen = {}
    for ci, c in enumerate(clauses):
        for w in words(c):
            lw = w.lower()
            for k, g in enumerate(SAME_IDEA):
                if lw in g:
                    if k in seen and seen[k][0] != ci and seen[k][1] != lw: return True
                    seen.setdefault(k, (ci, lw))
    cw = [stem(w) for w in content(hook)]
    return len(cw) != len(set(cw))


def clean_hook(script, changed):
    """2026-12-20 ~7:45 PM CT: a spoken first line must not carry an emoji, a '(Part k/3)' tag or the title pasted in with its
    colon ("...hear More: labor six hours and gain freedom ⏰." in 50707676149). Then the writer's own line comes back if the lab
    kept it, else the emoji and tag are stripped."""
    try: s0 = script['panels'][0]['sentences'][0]
    except (KeyError, IndexError, TypeError): return
    old = str(s0.get('say') or ''); t = str(script.get('title', ''))
    head = t.split(':', 1)[0].strip() if ':' in t else ''
    bad = bool(re.search(r'[^\w\s\'\-,.!?$%:;()"]', old)) or '(Part' in old or (head and (head + ':').lower() in old.lower() and not old.lower().startswith(head.lower() + ':'))
    if not bad: return
    writer = str((script.get('opening_lab') or {}).get('writer_line') or '')
    if writer and not re.search(r'[^\w\s\'\-,.!?$%:;()"]', writer) and '(Part' not in writer:
        new = writer
    else:
        new = re.sub(r'\s+', ' ', re.sub(r'\(Part \d+/\d+\)', '', re.sub(r'[^\w\s\'\-,.!?$%:;()"]', '', old))).strip()
    if new and new != old:
        s0['say'] = new; changed.append({'check': 'hook clean', 'was': old, 'now': new})


def fix_hook(script, ask, changed, log):
    try:
        s0 = script['panels'][0]['sentences'][0]
    except (KeyError, IndexError, TypeError):
        return
    old = str(s0.get('say') or '')
    if not circular(old): return
    author = str(script.get('title', '')).split(':', 1)[0].strip()
    new = ''
    if ask:
        try:
            got = ask('You write the first spoken line of a 50-second book Short.',
                      'This opening line says the same idea twice in different words. Rewrite it so it says ONE idea once, '
                      'keeps its claim, names nobody new, puts no words in anybody\'s mouth, is not a question, and is under 16 '
                      'words. Answer JSON {"line": "..."}.\nLINE: ' + old)
            cand = str((got or {}).get('line') or '').strip()
            if cand and not circular(cand) and len(cand.split()) <= 18 and not cand.endswith('?') and re.findall(r'\d+', cand) == re.findall(r'\d+', old):
                new = cand
        except Exception as e:
            log.append('hook model: ' + str(e)[:120])
    if not new:   # local: keep the last clause, the claim; keep the author's name as a frame if it was there
        parts = [c.strip() for c in re.split(r',', old) if c.strip()]
        tail = ', '.join(parts[1:]) if len(parts) > 1 else old
        tail = tail[:1].upper() + tail[1:]
        new = ('Like %s, %s' % (author, tail[:1].lower() + tail[1:])) if author and author.lower() in old.lower() and author.lower() not in tail.lower() else tail
        if circular(new): return
        log.append('HOOK REWRITTEN ON LOCAL RULES')
    s0['say'] = new
    changed.append({'check': 'circular hook', 'was': old, 'now': new})


# 6. transition lines that teach nothing (2026-12-20 ~8 PM CT) --------------------------------------------------------
# "Step through this secret door to see it work." carries a drawing (a key) but says nothing about the book.
TRANSITION_WORDS = set('step steps through door doors room rooms next enter inside walk come let lets go see work follow open opens '
                       'secret hidden way inside behind find look here there now this that it'.split())
# 2026-12-20 ~8:45 PM CT: "Step through this heavy metal door to see deeper." survived (series test 50714460351): adjectives
# of the door and 'see deeper / learn more' teach nothing either.
TRANSITION_WORDS |= set('heavy metal wooden iron steel old dark big small huge tiny golden glowing deeper deep more further '
                        'closer inside learn discover explore reveal'.split())
TRANSITION_START = re.compile(r"^(now\s+)?(step|walk|come|follow|let'?s|lets|open|enter|go|head)\b", re.I)


# 2026-12-21 12:40 PM CT: "Now it gets bold, open the hidden door" and "Let us step inside this quiet room" came back in the
# drawings test runs (50859131362): the verb was not at the start ("Now it gets bold, open ...") and "let us" was not
# "let's". A clause after a comma counts as a start, "let us" counts as "let's", and mood words (bold, quiet...) teach nothing.
TRANSITION_WORDS |= set('let us gets getting got bold quiet calm soft still silent strange weird wild real interesting exciting '
                        'peaceful cozy warm cool bright dim'.split())


EMPTY_BRIDGE = re.compile(r"^(and|but|so|yet)?\s*(that is|that's|this is|here is|here's) where\b|"
                          r"\b(secret|real|deeper|hidden|true|actual) (power|truth|cause|secret|magic|shift|reason|answer)\b.*\b(begins?|hides?|lies|starts?|is found|waits?|goes deeper)\b", re.I)
BRIDGE_WORDS = set('secret real really deeper hidden true actual power truth cause magic shift reason answer begins begin hides hide lies '
                   'starts start found waits wait where inside own daily entire whole changes change view act'.split())


def transition(say):
    s = str(say or '').strip()
    if any(ch.isdigit() for ch in s): return False
    s = re.sub(r"\blet us\b", "let's", s, flags=re.I)
    # 2026-12-21 1:50 PM CT (test run 50870461250): "And that core respect changes how the next room operates entirely." talks
    # about the video's own rooms, not the book. A line about "the next room/door/hall" is a door line whatever else it says.
    if re.search(r"\bnext (room|rooms|door|doorway|hall|hallway|level|floor)\b", s, re.I): return True
    # 2026-12-21 2:00 PM CT (round 2d, runs 50873386038 and 50881530470): every script ended a room on the writer prompt's own
    # example: "And that is where the secret power really begins.", "And that is where the frantic daily rush begins.",
    # "But the deeper truth hides inside your own thoughts.", "The real power is found in this daily act." A stock bridge
    # that only promises more teaches nothing: it is an empty transition line.
    if EMPTY_BRIDGE.search(s) and len([w for w in content(s) if w.lower() not in BRIDGE_WORDS and w.lower() not in TRANSITION_WORDS]) < 3: return True
    cw = content(s)
    if cw and len(re.findall(r"[A-Za-z']+", s)) <= 6 and all(w.lower() in TRANSITION_WORDS for w in cw):
        return True   # "Now it gets weird." / "Open the door." teach nothing on their own
    for part in re.split(r"\s*[,;:?!.\u2014-]\s*", s)[1:]:   # "Now it gets bold, open the hidden door" / "But why? Let's step inside."
        if part and _transition_one(part) and len([w for w in content(s) if w.lower() not in TRANSITION_WORDS]) < 2:
            return True
    return _transition_one(s)


def _transition_one(s):
    if re.search(r'\b(door|doors|room|hallway|gate|corridor|doorway|staircase|stairs)\b', s, re.I) and TRANSITION_START.search(s):
        return True   # "Open the heavy wooden door." (50707676149), "Step through this heavy courtroom door to see what happened." (50715623669): a walk through a door teaches nothing, whatever its adjectives
    if not (TRANSITION_START.search(s) or re.search(r'\b(this|the|next|secret) (door|room)\b', s, re.I)): return False
    left = [w for w in content(s) if w.lower() not in TRANSITION_WORDS]
    return len(left) < 2


def cut_transitions(script, changed):
    for i, p in enumerate(script.get('panels') or []):
        ss = p.get('sentences') or []
        if i == len(script['panels']) - 1: continue      # the last room ends the video (series end line etc.)
        keep = []
        for j, s in enumerate(ss):
            if (i, j) != (0, 0) and transition(s.get('say')) and len(ss) - (len(ss) - len(keep)) > 0 and len(keep) + (len(ss) - j - 1) >= 2:
                changed.append({'check': 'transition', 'room': i + 1, 'cut': s.get('say')}); continue
            if (i, j) != (0, 0) and transition(s.get('say')):
                # 2026-12-21 12:45 PM CT: a room too short to lose the line kept the whole door line. Keep only its part that
                # is not a door ("But why? Let's step inside." -> "But why?"); with none, it is logged, never silent.
                say = str(s.get('say') or '')
                parts = re.split(r"(?<=[,;:?!.])\s+", say)
                head = []
                for part in parts:
                    if transition(part): break
                    head.append(part)
                short = ' '.join(head).strip().rstrip(',;:')
                if short and short != say.strip():
                    if not short.endswith(('.', '?', '!')): short += '.'
                    changed.append({'check': 'transition trimmed', 'room': i + 1, 'was': say, 'now': short}); s['say'] = short
                else:
                    changed.append({'check': 'transition kept (room too short)', 'room': i + 1, 'line': say})
            keep.append(s)
        p['sentences'] = keep


# 7. every drawing's label is said or clearly implied in its room (2026-12-20 ~8 PM CT) ---------------------------------
# A "Bin" under "Drop your anger the second something goes wrong", "Keys" under "You hold the keys to your own prison"
# (the second is a real word in the line, so it stays). A label no word of the room supports is replaced by a picture of a
# content word of its own line; with none, the label becomes that word with the drawing kept only if EMOJI has it.
SYN = {'lamp': 'light write writing night', 'shield': 'protect protects safe guard armor armour defend', 'storm': 'chaos trouble weather',
       'boss': 'bosses manager work job', 'bin': 'drop throw discard toss', 'book': 'read write wrote writing journal meditations',
       'key': 'keys unlock open', 'phone': 'text message call', 'wall': 'walls brick protect', 'brick': 'wall walls',
       'clock': 'time hour minute', 'crown': 'king emperor empire rule ruled', 'heart': 'love', 'brain': 'mind think thoughts',
       # 2026-12-21 1:45 PM CT (round 2c, run 50873386038): match_labels threw away drawings that FIT their line because the
       # line did not say the drawing's own word: SNOW under 'cold morning' became a cold FACE, a CALENDAR under 'daily act'
       # a repeat sign, a BAG under 'weight' a weightlifter, a SUN under 'lighter', PEOPLE under 'others'.
       'snow': 'cold winter freezing frozen ice', 'calendar': 'daily day days habit routine week month year schedule',
       'bag': 'weight burden load carry carrying heavy pack', 'backpack': 'weight burden load carry carrying heavy',
       'sun': 'light lighter bright warm warmth morning day shine', 'people': 'others everyone crowd person strangers society',
       'person': 'stranger someone yourself friend man woman', 'coat': 'warm warmth cold', 'blanket': 'warm warmth comfort',
       'gift': 'kind kindness give giving generous present', 'handshake': 'respect reciprocity trust agree deal',
       'feather': 'light lighter soft gentle', 'scale': 'fair fairness balance justice reciprocity weigh'}


def _emoji_for(word):
    """A picture for one word: quality.EMOJI first, then the canvas's larger word list (canvas_whiteboard.CR_WORD_EMOJI)."""
    w = str(word or '').lower()
    ch = EMOJI.get(w) or EMOJI.get(w.rstrip('s'))
    if ch: return ch
    try:
        import canvas_whiteboard as _cw
        return _cw.CR_WORD_EMOJI.get(w) or _cw.CR_WORD_EMOJI.get(w.rstrip('s')) or ''
    except Exception:
        return ''


def _supported(label, room_text):
    rw = {stem(w.lower()) for w in words(room_text)}
    rw |= {x.rstrip('e') for x in rw}
    for w in words(label):
        lw = w.lower()
        if stem(lw) in rw or stem(lw).rstrip('e') in rw: return True   # chase ~ chasing
        for syn in (SYN.get(lw) or SYN.get(lw.rstrip('s')) or '').split():
            if stem(syn) in rw: return True
    return False


# 2026-12-20 ~9 PM CT: series test 50715623669 replaced a 'Wise Owl', an 'Ego' and a 'Book' all with "Nothing" (a circle):
# abstract words make empty pictures, and one picture three times reads as a mistake. They are never picked, and no
# replacement picture is used twice in one Short.
ABSTRACT = set('nothing something everything anything life today now way thing things alive real fast right truth fact idea ideas '
               'moment day days time times part start end level'.split())


def _weak(ch):
    """A face, a hand gesture or a bare shape (pictures._weak_pic): never chosen here either (round 2c, 2026-12-21)."""
    try:
        import importlib.util, os
        global _PICS
        if '_PICS' not in globals():
            sp = importlib.util.spec_from_file_location('shelfmade_pictures', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pictures.py'))
            _PICS = importlib.util.module_from_spec(sp); sp.loader.exec_module(_PICS)
        return _PICS._weak_pic(ch)
    except Exception:
        return False


def _pic_for(word):
    """_emoji_for, but a face, gesture or bare shape gives way to the scene picture of the word (anger -> a volcano), else none."""
    ch = _emoji_for(word)
    if ch and _weak(ch):
        try: ch = _PICS.SCENE.get(str(word).lower()) or ''
        except Exception: ch = ''
    return ch


def match_labels(script, changed):
    used = set()
    for p in script.get('panels') or []:
        for s in p.get('sentences') or []:
            it = s.get('item')
            if isinstance(it, dict) and str(it.get('name') or '').startswith('emoji:'): used.add(it['name'])
    for i, p in enumerate(script.get('panels') or []):
        ss = p.get('sentences') or []
        room = ' '.join(str(s.get('say') or '') for s in ss)
        for s in ss:
            it = s.get('item')
            if not isinstance(it, dict) or it.get('kind') != 'icon' or not it.get('label'): continue
            drawn = str(it.get('name') or '')
            drawn_word = '' if drawn.startswith('emoji:') else drawn.replace('_', ' ')
            label_ok = _supported(it['label'], room)
            # 2026-12-20 ~7:45 PM CT (50707676149): a JAR labelled "Stone cold", a BAG labelled "Produce enough", a SHIELD labelled
            # "Live free": the label was in the room but the drawing was not. A named drawing must itself be the label or be
            # said in the room; else the label's own picture (EMOJI) is drawn, else a picture of a word of the line, else none.
            draw_ok = not drawn_word or _supported(drawn_word, it['label'] + ' ' + room)
            if label_ok and draw_ok: continue
            if label_ok:
                lw = [w.lower() for w in words(it['label'])]
                ch = next((_pic_for(w) for w in reversed(lw) if _pic_for(w) and 'emoji:' + _pic_for(w) not in used), None)
                if ch:
                    used.add('emoji:' + ch)
                    changed.append({'check': 'drawing', 'room': i + 1, 'label': it['label'], 'was': drawn, 'now': 'emoji:' + ch})
                    it['name'] = 'emoji:' + ch; continue
            pick = next((w for w in content(s.get('say')) if w.lower() not in ABSTRACT and _pic_for(w) and 'emoji:' + _pic_for(w) not in used), None)
            if not pick:   # no picture that the words support: the label is written as a sticky note instead of a wrong drawing
                _cw = [w for w in (content(s.get('say')) or []) if w.lower() not in ABSTRACT and len(w) > 3]
                txt = it['label'] if label_ok else (_cw or [it['label']])[-1]   # 2026-12-20: a note read 'Out' (50716248513)
                changed.append({'check': 'label', 'room': i + 1, 'label': it['label'], 'was': drawn, 'now': 'note: ' + str(txt).title()})
                s['item'] = {'kind': 'text', 'text': str(txt).title()[:14], 'anchor': it.get('anchor')}; continue
            ch = _pic_for(pick)
            changed.append({'check': 'label', 'room': i + 1, 'was': it['label'], 'now': pick.title(), 'icon': 'emoji:' + ch})
            it['label'] = pick.title(); it['name'] = 'emoji:' + ch; used.add('emoji:' + ch)
            if it.get('anchor') is not None: it['anchor'] = pick


SMALL = set('a an and as at but by for in nor of on or the to vs via with from into than'.split())


def title_case(title):
    """'Aurelius: Master your thoughts instead of the world' -> '... Master Your Thoughts Instead of the World' (the channel's
    titles are Title Case; the title lab sometimes returns sentence case, series test 50704181068)."""
    t = str(title or '')
    if ':' not in t: return t
    head, tail = t.split(':', 1)
    out, first = [], True
    for tok in re.split(r'(\s+)', tail):
        if not tok.strip() or not re.match(r'[A-Za-z]', tok): out.append(tok); continue
        low = tok.lower()
        out.append(tok if not first and low in SMALL else (tok[:1].upper() + tok[1:]))
        first = False
    return head + ':' + ''.join(out)


def unchecked_tags(script, changed):
    """2026-12-20 ~8:45 PM CT: series test 50714460351 showed '1916' on room 1 of Marden's Ambition and Success (published 1919).
    books.json holds no years, so a year on a room tag cannot be checked: it is dropped and the room shows 'Level N'."""
    for i, p in enumerate(script.get('panels') or []):
        tg = str(p.get('tag') or '').strip()
        if re.search(r'\b(1[0-9]{3}|20[0-9]{2})\b', tg) or re.search(r'\b\d{2,4}\s*(bc|ad|bce|ce)\b', tg, re.I):
            changed.append({'check': 'tag', 'room': i + 1, 'was': tg, 'now': None}); p['tag'] = None


def check(script, ask=None):
    changed, log = [], []
    try: unchecked_tags(script, changed)
    except Exception as e: log.append('tags: ' + str(e)[:120])
    try: clean_hook(script, changed)
    except Exception as e: log.append('hook clean: ' + str(e)[:120])
    try: fix_hook(script, ask, changed, log)
    except Exception as e: log.append('hook: ' + str(e)[:120])
    try: cut_transitions(script, changed)
    except Exception as e: log.append('transitions: ' + str(e)[:120])
    try: fix_room_titles(script, changed, ask)
    except Exception as e: log.append('room titles: ' + str(e)[:120])
    try: cut_filler(script, changed)
    except Exception as e: log.append('filler: ' + str(e)[:120])
    try: match_labels(script, changed)
    except Exception as e: log.append('labels: ' + str(e)[:120])
    try: fix_icons(script, changed)
    except Exception as e: log.append('icons: ' + str(e)[:120])
    try: grammar(script, ask, changed, log)
    except Exception as e: log.append('grammar: ' + str(e)[:120])
    try:
        tc = title_case(script.get('title'))
        if tc != script.get('title'): changed.append({'check': 'title case', 'was': script.get('title'), 'now': tc}); script['title'] = tc
    except Exception as e: log.append('title case: ' + str(e)[:120])
    script['quality'] = {'changed': changed, 'log': log}
    return script
