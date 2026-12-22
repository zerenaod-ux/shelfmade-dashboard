"""Every picture matches its room, and sticky notes are rare (ShelfMade drawing station, 2026-12-21 9:30 AM CT).

Why: the Dec 21 read-back of the first daily build (run 50817151780, see shelfmade/HANDBOOK.md) found sticky notes carrying
the ideas (Fog, Targets, Hall, Loop) and pun drawings that do not fit their room (a RULER for "Rules" on "The Sales Floor",
a WEIGHTLIFTER for "Repeats"). Before, a word with no icon became a sticky note, and an icon was picked by the spelling of a
word, not by what the line means.

What this step does, after quality.check:
  1. PUN FIX (local, always): a picture chosen only because it shares spelling with the word (ruler for rules) is swapped for
     the object that means it (a scroll for rules).
  2. JUDGE (one model call): every picture is shown with its room title and line. The judge says whether a viewer instantly
     links the picture to the line, and for each mismatch and each sticky note proposes ONE concrete object from our
     picture list (a real thing that can be drawn), plus the line's own key word as the label.
  3. CHECK: a proposal is used only if it is in the picture list, not abstract, not already used in this Short. Rejected
     proposals go back to the judge once with the reason ("'idea' is abstract", "'clock' is already used in room 2").
  4. STICKY CAP: at most ONE sticky note per Short. Extra notes take the room title's own picture or the first unused picture
     of a word in the room; a note stays only when nothing drawable fits.
Nothing is dropped: every sentence keeps an item. The changes are logged in script['quality']['pictures'].
"""
import importlib.util, json, re
from pathlib import Path


def _Q():
    """ShelfMade's own quality.py from this folder (another 'quality' module can sit earlier on sys.path in wb_build)."""
    global _QMOD
    try: return _QMOD
    except NameError: pass
    spec = importlib.util.spec_from_file_location('shelfmade_quality', Path(__file__).with_name('quality.py'))
    _QMOD = importlib.util.module_from_spec(spec); spec.loader.exec_module(_QMOD)
    return _QMOD

MAX_STICKY = 1
# spelling look-alikes: the drawing shares the word's letters but not its meaning
PUN = {'runs': '\U0001F9ED', 'rule': '📜', 'rules': '📜', 'ruler': '👑', 'repeat': '🔁', 'repeats': '🔁', 'rep': '🔁', 'reps': '🔁',
       'weigh': '⚖️', 'weighs': '⚖️', 'weight': '🎒', 'weights': '🎒', 'lift': '🎈', 'press': '📰', 'bank': '🏦', 'match': '🔥', 'spring': '🌱', 'bark': '🌳'}
PUN_BAD = {'\U0001F3C3': {'runs'}, '📏': {'rule', 'rules'}, '🏋️': {'repeat', 'repeats', 'reps', 'rep', 'weigh', 'weighs', 'weight', 'weights', 'lift'}, '🏋': {'repeat', 'repeats', 'reps', 'rep', 'weight', 'weights', 'lift'}}
# 2026-12-21 11:50 AM CT: 'drop the extra weight' and 'feel the weight lift' drew a WEIGHTLIFTER (test run 50850750868): a burden is a heavy load, not a gym


# Code points that draw as plain text, not a colour picture (test run 50845548232 drew FLAT PANEL MONITOR 🖵 as a blank page).
TEXT_DEFAULT = [(0x1F321, 0x1F32C), (0x1F336, 0x1F336), (0x1F37D, 0x1F37D), (0x1F394, 0x1F39F), (0x1F3CB, 0x1F3CE),
                (0x1F3D4, 0x1F3DF), (0x1F3F1, 0x1F3F7), (0x1F43F, 0x1F43F), (0x1F441, 0x1F441), (0x1F4FD, 0x1F4FE),
                (0x1F53E, 0x1F54A), (0x1F54F, 0x1F54F), (0x1F568, 0x1F579), (0x1F57B, 0x1F594), (0x1F597, 0x1F5A3),
                (0x1F5A5, 0x1F5FA), (0x1F6C6, 0x1F6CB), (0x1F6CD, 0x1F6CF), (0x1F6E0, 0x1F6EA), (0x1F6F0, 0x1F6F3)]
# words whose plain object has another name (heartbeat is a BEATING HEART, a screen is a computer or a TV)
ALIAS = {'heartbeat': '💓', 'heartbeats': '💓', 'screen': '💻', 'screens': '💻', 'notification': '🔔', 'notifications': '🔔',
         'alert': '🔔', 'alerts': '🔔', 'app': '📱', 'apps': '📱', 'scroll': '📜', 'scrolling': '📱', 'distraction': '📱',
         # 2026-12-21 1:50 PM CT, run 50859131362: 'cup of tea' drew a SAKE bottle and BUBBLE TEA (the last word of a longer
         # Unicode name won); everyday words get the everyday picture
         'hand': '\u270B', 'hands': '\u270B',
         'cup': '☕', 'cups': '☕', 'tea': '☕', 'coffee': '☕', 'mug': '☕', 'drink': '🥤', 'glass': '🥛', 'phone': '📱',
         # 2026-12-21 1:55 PM CT, round 2e run 50883669468: 'control your reactions' drew PASSPORT CONTROL (the label matched
         # one word of a longer Unicode name) and Rome drew a fairy-tale castle
         'tool': '\U0001F527', 'tools': '\U0001F527', 'map': '\U0001F5FA\ufe0f', 'maps': '\U0001F5FA\ufe0f', 'blueprint': '\U0001F4D0', 'blueprints': '\U0001F4D0',   # run 50888876495: FORK AND KNIFE for 'a sharp tool', a target for 'the only map'
         'control': '\U0001F39B\ufe0f', 'controls': '\U0001F39B\ufe0f', 'rome': '\U0001F3DB\ufe0f', 'roman': '\U0001F3DB\ufe0f',
         # round 3, run 51025544329 (2026-12-22): 'tough moves on the board' drew a film CLAPPER BOARD
         'board': '\u265F\ufe0f', 'chessboard': '\u265F\ufe0f', 'chess': '\u265F\ufe0f',
         'wing': '\U0001F54A\ufe0f', 'wings': '\U0001F54A\ufe0f',
         'lens': '\U0001F50D', 'lenses': '\U0001F50D', 'magnifier': '\U0001F50D', 'magnifying': '\U0001F50D'}   # run 51034215346: 'cage into wings' is a bird, not money with wings
# Emoji whose Unicode name only SHARES a word with an everyday label (passport control, customs, baggage claim, left luggage):
# never a picture for that word.
NAME_PUN = {'\U0001F6C2', '\U0001F6C3', '\U0001F6C4', '\U0001F6C5', '\U0001F198'}   # + SOS button for 'helps' (run 50885571450)
# One THING drawn by several pictures counts as one picture for the repeat check (round 2e: a canvas BOOK and the open-book
# emoji in one Short; a canvas BAG and the backpack emoji in another).
FAMILY = [set('📖📕📗📘📙📚📓📔📒'), {'🎒', '👜', '🛍', '💼', '👝', '🧳'}, {'🔑', '🗝'}, {'🏠', '🏡', '🏘'}, {'⏰', '🕰', '⏱', '⏲', '⌚'},
          {'💡', '🔦'}, {'❤', '💕', '💖', '💓', '💗', '💘', '💝', '💞', '♥'},   # run 50888876495: two hearts (Hearts, Health) in one Short
          {'🌱', '🌿', '🪴'}, {'⛰', '🏔', '🗻'}, {'📱', '☎', '📞'}, {'✉', '📧', '📨', '📩'}, {'🚪'}, {'💰', '💵', '🪙', '💸'},
          {'👁', '👀'}, {'🌳', '🌲', '🌴'}]   # round 3, run 51037569285: one eye and two eyes in one Short
_FAM = {m: sorted(f)[0] for f in FAMILY for m in f}
SKIP_NAME = set('face with sign symbol button black white large small medium light dark skin tone heavy mark smiling grinning '
                'squared negative circled emoji modifier variation selector combining regional indicator letter digit keycap'.split())


# Real emoji in the old symbol blocks U+2600 to U+27BF (both presentations). Anything else there is a text glyph that
# draws badly: a TAPE DRIVE symbol for 'drives', an old LIGHTNING glyph (run 50856926586, 2026-12-21 1:15 PM CT).
EMOJI_2600 = set('☀☁☂☃☄☎☑☔☕☘☝☠☢☣☦☪☮☯☸☹☺♀♂♈♉♊♋♌♍♎♏♐♑♒♓♟♠♣♥♦♨♻♾♿⚒⚓⚔⚕⚖⚗⚙⚛⚜⚠⚡⚧⚪⚫⚰⚱⚽⚾⛄⛅⛈⛎⛏⛑⛓⛔⛩⛪⛰⛱⛲⛳⛴⛵⛷⛸⛹⛺⛽✂✅✈✉✊✋✌✍✏✒✔✖✝✡✨✳✴❄❇❌❎❓❔❕❗❣❤➕➖➗➡➰➿')


def _unicode_objects():
    """2026-12-21 10:45 AM CT: our word lists had no horse, chair or chariot, so the judge picked a BIRD for a horse and a
    HAND for a chair (test run 50842884312). Every emoji object is now in the list by its own Unicode name (HORSE, CHAIR,
    RACING CAR -> 'racing car' and 'car'). Faces and people-only symbols are left out."""
    import unicodedata
    out, full = {}, {}
    for rng in ((0x1F300, 0x1F5FF), (0x1F680, 0x1F6FF), (0x1F900, 0x1F9FF), (0x1FA70, 0x1FAFF), (0x2600, 0x26FF), (0x2700, 0x27BF)):
        for c in range(*rng):
            ch = chr(c)
            if ch in FACES or any(a <= c <= b for a, b in TEXT_DEFAULT): continue
            if 0x2600 <= c <= 0x27BF and ch not in EMOJI_2600: continue
            try: nm = unicodedata.name(ch).lower()
            except ValueError: continue
            ws = [w for w in nm.replace('-', ' ').split() if w.isalpha()]
            if not ws or any(w in ('face', 'person', 'man', 'woman', 'skin', 'modifier', 'family', 'couple') for w in ws): continue
            key = ' '.join(ws)
            full.setdefault(key, ch)
            core = [w for w in ws if w not in SKIP_NAME]
            # round 3 (run 51034215346): a note 'Wings' became MONEY WITH WINGS on the opening frame. The last word of a
            # "... WITH ..." name is an extra, not the thing: only the full name maps to such a picture.
            if core and 'with' not in ws: out.setdefault(core[-1], ch)
    out.update(full)   # an exact name wins: 'horse' is HORSE, not CAROUSEL HORSE
    return out


def _vocab():
    """word -> emoji for every picture we can draw (quality.EMOJI, the canvas word list, then every emoji object by name)."""
    Q = _Q()
    v = {}
    try: v.update(_unicode_objects())
    except Exception: pass
    try:
        import canvas_whiteboard as _cw
        v.update(_cw.CR_WORD_EMOJI)
    except Exception:
        pass
    v.update(Q.EMOJI)
    for k in list(v):
        if k in PUN: v[k] = PUN[k]
    v = {k: c for k, c in v.items() if str(c).replace('\ufe0f', '') not in NAME_PUN}
    v.update(ALIAS)
    return v


def _emoji_of(it):
    nm = str(it.get('name') or '')
    return nm[6:] if nm.startswith('emoji:') else ''


def _slots(script):
    out = []
    for i, p in enumerate(script.get('panels') or []):
        for j, s in enumerate(p.get('sentences') or []):
            it = s.get('item')
            if not isinstance(it, dict) or it.get('kind') not in ('icon', 'text'): continue
            out.append((i, j, p, s, it))
    return out


def _name(ch, vocab):
    ch = str(ch).replace('\ufe0f', '')
    return next((w for w, e in vocab.items() if str(e).replace('\ufe0f', '') == ch and len(w) > 2), ch)


def _set(it, ch, label, say=''):
    """Turn the item into a drawing, KEEPING every other key: wb_build.make_spec times each picture by item['anchor']
    (2026-12-21 9:55 AM CT: the first version cleared the item, test run 50831299970 failed 3 tries on KeyError 'anchor')."""
    lab = str(label).strip().title()[:14]
    # 2026-12-21: labels like 'Completely' and 'True' said nothing (run 50853257157); a weak label takes a thing word of its line
    try: _content = {w.lower() for w in _Q().content(lab)}
    except Exception: _content = {lab.lower()}
    # 2026-12-21 12:45 PM CT: also a label that is not a content word at all ('Else', 'Before', run 50855149948)
    if lab.lower().endswith('ly') or lab.lower() in ('true', 'truly', 'now', 'today', 'else', 'before', 'after', 'just', 'then') or not _content:
        try:
            Q = _Q(); cw = [w for w in Q.content(say) if w.lower() not in Q.ABSTRACT and not w.lower().endswith('ly')
                            and w.lower() not in ('else', 'before', 'after', 'just', 'then', 'now', 'today')]
            v = _vocab(); same = [w for w in re.findall(r"[A-Za-z]+", str(say)) if len(w) > 2 and str(v.get(w.lower()) or '').replace('\ufe0f', '') == str(ch).replace('\ufe0f', '')]
            if same or cw: lab = (same or cw)[-1].title()[:14]; label = lab   # a word that names this very picture first ('stop' for a stop sign)
        except Exception:
            pass
    old_anchor = it.get('anchor')
    for k in ('text', '_card'): it.pop(k, None)
    it.update(kind='icon', name='emoji:' + ch, label=lab)
    lw = [w.lower() for w in re.findall(r"[A-Za-z']+", str(say))]
    if old_anchor is None or (str(label).lower() in lw and str(old_anchor).lower() not in lw):
        it['anchor'] = str(label).lower() if str(label).lower() in lw else (old_anchor if old_anchor is not None else (lw[-1] if lw else lab))


def pun_fix(script, done):
    for i, j, p, s, it in _slots(script):
        ch = _emoji_of(it).replace('\ufe0f', '')
        lab = str(it.get('label') or '').lower().split()
        bad = PUN_BAD.get(ch) or PUN_BAD.get(ch + '\ufe0f') or set()
        if lab and lab[-1] in bad:
            new = PUN.get(lab[-1])
            if new:
                done.append({'room': i + 1, 'why': 'pun', 'was': ch, 'now': new, 'label': it.get('label')})
                it['name'] = 'emoji:' + new


FACES = set(chr(c) for c in range(0x1F600, 0x1F650)) | {'\U0001F92F', '\U0001F975', '\U0001F976', '\U0001F971'}


# 2026-12-21 12:50 PM CT (drawings round 2, run 50859131362): the writer drew a TIRED FACE for a person and CLAPPING HANDS for
# "practice reciprocity". A face or a bare hand gesture is a feeling, not a picture of the line. It is replaced, before the
# judge, by a thing the line names, else a concrete scene for an abstract word of the line (SCENE), else a person drawing
# when the line is about a person. The judge is also told a face or a gesture is never ok.
GESTURES = {'\U0001F44F', '\U0001F64C', '\U0001F450', '\U0001F932', '\U0001F64F', '\U0001F44D', '\U0001F44E', '\u270B',
            '\U0001F91A', '\U0001F590', '\U0001F44B', '\U0001F44C', '\u270C', '\U0001F91E', '\U0001F44A', '\U0001F91F'}
SCENE = {'reciprocity': '\U0001F91D', 'reciprocate': '\U0001F91D', 'return': '\U0001F91D', 'fairness': '\u2696\ufe0f', 'fair': '\u2696\ufe0f',
         'justice': '\u2696\ufe0f', 'kindness': '\U0001F381', 'generosity': '\U0001F381', 'give': '\U0001F381', 'giving': '\U0001F381',
         'gift': '\U0001F381', 'share': '\U0001F35E', 'sharing': '\U0001F35E', 'help': '\U0001FA9C', 'helping': '\U0001FA9C',
         'patience': '\u23F3', 'patient': '\u23F3', 'wait': '\u23F3', 'waiting': '\u23F3', 'habit': '\U0001F4C5', 'habits': '\U0001F4C5',
         'routine': '\U0001F4C5', 'daily': '\U0001F4C5', 'focus': '\U0001F3AF', 'goal': '\U0001F3AF', 'goals': '\U0001F3AF',
         'comfort': '\U0001F9F8', 'rest': '\U0001F6CC', 'tired': '\U0001F6CC', 'exhausted': '\U0001F6CC',
         'sleep': '\U0001F6CC', 'worry': '\U0001F30A', 'worries': '\U0001F30A', 'stress': '\U0001F30A',
         'anxiety': '\U0001F30A', 'anger': '\U0001F30B', 'angry': '\U0001F30B', 'rage': '\U0001F30B', 'peace': '\U0001F9D8',
         'calm': '\U0001F9D8', 'growth': '\U0001F331', 'grow': '\U0001F331', 'success': '\U0001F3C6', 'win': '\U0001F3C6',
         'learn': '\U0001F4DA', 'learning': '\U0001F4DA', 'study': '\U0001F4DA', 'wisdom': '\U0001F4DC', 'time': '\u23F3',
         'money': '\U0001F4B0', 'wealth': '\U0001F4B0', 'rich': '\U0001F4B0', 'courage': '\U0001F981', 'brave': '\U0001F981',
         'friendship': '\U0001F91D', 'friends': '\U0001F91D', 'trust': '\U0001F91D', 'respect': '\U0001F91D', 'love': '\u2764\ufe0f',
         'fear': '\U0001F311', 'hope': '\U0001F305', 'change': '\U0001F98B', 'mind': '\U0001F9E0', 'thought': '\U0001F9E0',
         'thoughts': '\U0001F9E0',
         # round 2f (run 50885571450, 1:59 PM CT Dec 21): no model answered and six notes stayed (Information, Around, View,
         # Tricks, Problem, Insight). Common abstract words get a plain picture with no model.
         'information': '\U0001F4C4', 'facts': '\U0001F4C4', 'problem': '\U0001F9E9', 'problems': '\U0001F9E9', 'puzzle': '\U0001F9E9',
         'insight': '\U0001F52D', 'view': '\U0001F52D', 'vision': '\U0001F52D', 'trick': '\U0001F3A9', 'tricks': '\U0001F3A9',
         'truth': '\U0001F48E', 'truths': '\U0001F48E', 'logic': '\U0001F9EE', 'calculation': '\U0001F9EE', 'idea': '\U0001F4A1',
         'ideas': '\U0001F4A1', 'understanding': '\U0001F511', 'knowledge': '\U0001F4DA', 'attention': '\U0001F3AF',
         'moral': '\U0001F9ED', 'morals': '\U0001F9ED', 'duty': '\U0001F9ED', 'world': '\U0001F30D', 'life': '\U0001F331',
         'freedom': '\U0001F54A\ufe0f', 'free': '\U0001F54A\ufe0f', 'choice': '\U0001F500', 'choices': '\U0001F500', 'path': '\U0001F6E4\ufe0f',
         'someone': '\U0001F9D1', 'stranger': '\U0001F9D1', 'others': '\U0001F465', 'people': '\U0001F465',
         'bond': '\U0001F517', 'loyalty': '\U0001F517', 'loyal': '\U0001F517', 'boundary': '\U0001F6A7', 'boundaries': '\U0001F6A7', 'barrier': '\U0001F6A7'}   # run 50886913798: a second heart stayed on 'love is a fickle bond'
PERSON = '\U0001F9D1'
PERSON_WORDS = set('he she him her man woman person people someone everyone others teacher student friend philosopher sage king '
                   'emperor monk father mother child children boy girl neighbor neighbour stranger'.split())


# faces outside the main block (SHUSHING FACE U+1F92B, YAWNING U+1F971...), handshake excluded
FACES_MORE = {chr(c) for c in list(range(0x1F910, 0x1F930)) + list(range(0x1F970, 0x1F97B)) + [0x1F9D0, 0x1FAE0, 0x1FAE1, 0x1FAE2, 0x1FAE3, 0x1FAE4, 0x1FAE5, 0x1FAE8]} - {'\U0001F91D', '\U0001F91E', '\U0001F91F', '\U0001F918', '\U0001F919', '\U0001F91A', '\U0001F91B', '\U0001F91C'}


# 2026-12-21 1:45 PM CT (round 2c, test run 50873386038): "It costs you nothing, but it feels like a gift." drew a red
# CIRCLE labelled 'Costs nothing'. A bare shape or mark says nothing; it is treated like a face: replaced by a thing or a
# scene of its line (here the gift).
SHAPES = set('\u2B55\u26AA\u26AB\u2B1B\u2B1C\u274C\u274E\u2705\u2753\u2754\u2757\u2755\u2795\u2796\u2797\u2716\u2714\u2611\u25AA\u25AB\u25FB\u25FC\u25FD\u25FE') | \
    {chr(c) for c in list(range(0x1F534, 0x1F53E)) + list(range(0x1F7E0, 0x1F7EC)) + [0x1F4AF, 0x1F6AB, 0x1F518, 0x1F532, 0x1F533]}


def _weak_pic(ch):
    c = (ch or '').replace('\ufe0f', '')
    return bool(c) and (c[:1] in FACES or c[:1] in FACES_MORE or c[:1] in GESTURES or c in GESTURES or c[:1] in SHAPES)


def _body_named(ch, say):
    """2026-12-21 1:50 PM CT (test run 50870461250): a PERSEVERING FACE labelled 'Stress' and a SHUSHING FACE labelled
    'Silence' were kept because the picture list names them after the label word. A face or a gesture stays only when the line
    names the face or the gesture itself (its own Unicode words: 'clapped' for CLAPPING HANDS, 'smile' for SMILING FACE)."""
    import unicodedata
    # round 2d (run 50881530470): "under your warm hands" drew CLAPPING hands. A line that names a hand gets one open hand.
    if ch.replace('\ufe0f', '')[:1] == '\u270B' and re.search(r"\bhands?\b", str(say), re.I): return True
    # round 3 (run 51030126610): a THUMBS DOWN was 'named' by "strip our lives right down"; direction and size words of a
    # gesture's name do not name it. A FEARFUL FACE under "fear beats love" IS named: the first four letters decide.
    try: nm = [w.lower() for w in unicodedata.name(ch.replace('\ufe0f', '')[:1]).split() if len(w) > 3 and w not in ('FACE', 'WITH', 'SIGN', 'HAND', 'HANDS', 'DOWN', 'LEFT', 'RIGHT', 'OVER', 'BACK', 'OPEN', 'RAISED', 'INDEX', 'POINTING', 'BACKHAND', 'WHITE', 'BLACK', 'LARGE', 'SMALL', 'SLIGHTLY')]
    except Exception: return False
    lw = [w.lower() for w in re.findall(r"[A-Za-z']+", str(say)) if len(w) > 3]
    return any(a[:5] == b[:5] or (len(b) == 4 and a[:4] == b) for a in nm for b in lw)


def body_fix(script, done):
    """A face or a hand gesture (not named by its own line) becomes a thing the line names, a scene for an abstract word,
    or a person drawing for a line about a person. Nothing found: logged and left to the judge."""
    vocab = _vocab(); slots = _slots(script); Q = _Q()
    used = {(_emoji_of(it) or '').replace('\ufe0f', '') for *_, it in slots if _emoji_of(it)}
    for i, j, p, s, it in slots:
        ch = _emoji_of(it)
        if it.get('kind') == 'text' or not _weak_pic(ch): continue
        say = s.get('say') or ''
        if _body_named(ch, say): continue   # "she clapped" keeps its clapping hands
        lw = [w.lower() for w in re.findall(r"[A-Za-z']+", say)]
        cands = [(w, c) for w, c in _line_things(say, vocab, Q.ABSTRACT) if not _weak_pic(c)]
        # 2026-12-21 1:45 PM CT (round 2c, run 50873386038): "a tired stranger standing on a cold morning" drew a BED labelled
        # 'Cold Morning' ('tired' is a SCENE word and came before the person). A FACE on a line that names a person is that
        # person: the person drawing comes first, and its label is the person word ('Stranger').
        pw = next((w for w in lw if w in PERSON_WORDS), None)
        is_face = ch.replace('\ufe0f', '')[:1] in FACES or ch.replace('\ufe0f', '')[:1] in FACES_MORE
        if pw and is_face: cands.append((pw, PERSON))
        cands += [(w, SCENE[w]) for w in reversed(lw) if w in SCENE]
        if pw or re.search(r"(?<![.!?]\s)(?<!^)\b[A-Z][a-z]{3,}", say.strip()):
            cands.append((pw or 'person', PERSON))
        pick = next(((w, c) for w, c in cands if c.replace('\ufe0f', '') not in used), None)
        if not pick:
            done.append({'room': i + 1, 'why': 'face or gesture kept for the judge: nothing drawable in its line', 'was': ch}); continue
        used.discard(ch.replace('\ufe0f', '')); used.add(pick[1].replace('\ufe0f', ''))
        done.append({'room': i + 1, 'why': 'face, gesture or bare shape is not the line', 'was': ch, 'now': pick[1], 'label': pick[0]})
        # the old label described the old picture ('Cold Morning' under a person, 'Costs nothing' under a gift): the new
        # picture takes the word it was picked for, unless the old label already says that word
        old_lab = str(it.get('label') or '')
        keep = old_lab and pick[0].lower()[:5] in old_lab.lower()
        _set(it, pick[1], old_lab if keep else pick[0], say)


def _named_in_line(it, say, vocab):
    lw = {w.lower().rstrip('s') for w in re.findall(r"[A-Za-z']+", str(say))}
    ch = _emoji_of(it).replace('\ufe0f', '')
    names = {_name(ch or it.get('name'), vocab).lower().rstrip('s')}
    try:   # the emoji's own Unicode name: RED APPLE, WOLF FACE
        import unicodedata
        names |= {w.lower().rstrip('s') for w in unicodedata.name(ch[:1]).split() if len(w) > 2 and w not in ('FACE', 'WITH', 'SIGN')}
    except Exception:
        pass
    return bool(names & lw)


def _ok(word, vocab, used, abstract):
    w = str(word or '').strip().lower()
    if not w: return None, 'empty'
    if w in abstract: return None, "'%s' is abstract, pick a thing you can hold or see" % w
    ch = vocab.get(w) or vocab.get(w.rstrip('s'))
    if not ch: return None, "'%s' is not in the picture list" % w
    if ch.replace('\ufe0f', '') in used: return None, "'%s' is already used in this Short" % w
    if ch.replace('\ufe0f', '')[:1] in FACES: return None, "'%s' is a face; pick an object, not a feeling" % w
    if ch.replace('\ufe0f', '')[:1] in GESTURES: return None, "'%s' is a hand gesture; pick an object" % w
    return ch, ''


STEM_ALIAS = {'tool': '🔧', 'tools': '🔧', 'jail': '⛓️', 'lightbulb': '💡', 'lightbulbs': '💡', 'lightning': '⚡',
              # round 3, run 51037569285: 'a small, dim flashlight' kept a RUNNER (for 'act'); a sunset kept a name note
              'flashlight': '🔦', 'flashlights': '🔦', 'torch': '🔦', 'sunset': '🌇', 'sunsets': '🌇', 'sunrise': '🌅',
              # run 51041233435: 'a clear glass magnifying lens' drew a GLASS OF MILK
              'lens': '🔍', 'lenses': '🔍', 'magnifier': '🔍'}


def _lookup(w, vocab):
    """2026-12-21 11:20 AM CT: 'Doorway' found nothing (only 'door' is in the list), so the judge drew a BRIDGE for a doorway
    and a moon for a lightbulb (test run 50847311973). A word now also matches the longest list word it starts with
    (doorway -> door, lightbulb -> light) when at most 4 letters are left over."""
    w = str(w or '').lower().strip()
    if not w: return None
    ch = STEM_ALIAS.get(w) or vocab.get(w) or vocab.get(w.rstrip('s'))
    if ch: return ch
    best = max((k for k in vocab if len(k) >= 4 and ' ' not in k and w.startswith(k) and len(w) - len(k) <= 4), key=len, default=None)
    return vocab.get(best) if best else None


_CONCRETE = None


def _concrete():
    """Things, not word pictures: an emoji whose whole Unicode name is one word (DOOR, MOUNTAIN, EAGLE, ANCHOR), plus
    STEM_ALIAS. The wider list also maps 'walk', 'life', 'build', 'dark' to pictures; those are ideas, so a line that says
    'walk' or 'life' does not override the judge (2026-12-21)."""
    global _CONCRETE
    if _CONCRETE is None:
        import unicodedata
        _CONCRETE = {}
        for rng in ((0x1F300, 0x1F5FF), (0x1F680, 0x1F6FF), (0x1F900, 0x1F9FF), (0x1FA70, 0x1FAFF), (0x2600, 0x26FF), (0x2700, 0x27BF)):
            for c in range(*rng):
                ch = chr(c)
                if ch in FACES or any(a <= c <= b for a, b in TEXT_DEFAULT): continue
                if 0x2600 <= c <= 0x27BF and ch not in EMOJI_2600: continue
                try: nm = unicodedata.name(ch).lower()
                except ValueError: continue
                if nm.isalpha(): _CONCRETE.setdefault(nm, ch)
        _CONCRETE.update(STEM_ALIAS)
    return _CONCRETE


def _line_things(say, vocab, abstract):
    """Concrete things the line itself names, last word first (the end of a line usually carries its picture)."""
    out = []
    words = re.findall(r"[A-Za-z]+", str(say))
    DET = {'your', 'the', 'a', 'an', 'my', 'his', 'her', 'their', 'this', 'that', 'these', 'those', 'our', 'its', 'it', 'them', 'him', 'you', 'me', 'up', 'down', 'through', 'into'}
    for k in range(len(words) - 1, -1, -1):
        lw = words[k].lower()
        if len(lw) < 3 or lw in abstract: continue
        # 2026-12-21 1:15 PM CT: 'Train your rational mind' drew a TRAIN (run 50856926586). A word right before your/the/a...
        # or opening the line is a verb there, not a thing.
        if k == 0 or (k + 1 < len(words) and words[k + 1].lower() in DET): continue
        # round 3 (run 51030126610): "picking between friends and a deadline" drew a PICK. An -ing or -ed word is a thing
        # only when the picture list holds that exact word (ring, king, bed), never by its first letters.
        if (lw.endswith('ing') or lw.endswith('ed')) and lw not in _concrete() and lw not in STEM_ALIAS: continue
        # run 51044865104: 'one wooden apple' drew WOOD. A material word right before another word describes that word.
        if lw in ('wooden', 'golden', 'woolen', 'stony', 'icy', 'fiery', 'sandy', 'glassy', 'rocky') and k + 1 < len(words): continue
        ch = _lookup(lw, _concrete())
        if ch and ch.replace('\ufe0f', '')[:1] not in FACES and (lw, ch) not in out: out.append((lw, ch))
    return out


def _verify(ask, pairs, log):
    """One focused yes/no question per proposed replacement: does a viewer instantly link this object to this line?
    A refused object goes back to the judge with the reason (2026-12-21: the judge's own picks were never checked, so a
    BOX stood for 'your body is a jail cell')."""
    if not ask or not pairs: return {}
    rows = ['%d. line: %s | new object: %s | old picture: %s' % (k + 1, p[0], p[1], (p[2] if len(p) > 2 else '') or 'sticky note')
            for k, p in enumerate(pairs)]
    try:
        got = ask('You check one picture per line of a whiteboard explainer video. Be strict.',
                  'For each numbered pair: would a viewer INSTANTLY link the new object to what the line means, and does it '
                  'show the line better than the old picture? A loose or decorative link is "no"; if the old picture already '
                  'fits (a dove for "peaceful"), answer "no" (2026-12-21: a dove was swapped for an olive in run 50853257157). '
                  'If the line names a thing and the new object is a DIFFERENT thing, answer "no" (a crate or a brick for "the table", run 50881530470). '
                  'Answer JSON {"items": [{"n": 1, "yes": true, "reason": ""}]}.\n' + '\n'.join(rows))
    except Exception as e:
        log.append('pictures verify: ' + str(e)[:100]); return {}
    out = {}
    for e in (got.get('items') if isinstance(got, dict) else []) or []:
        try: n = int(e.get('n')) - 1
        except Exception: continue
        if 0 <= n < len(pairs): out[n] = (bool(e.get('yes')), str(e.get('reason') or '')[:80])
    return out


def judge(script, ask, done, log):
    Q = _Q()
    vocab = _vocab(); slots = _slots(script)
    if not ask or not slots: return
    words = sorted(w for w in vocab if len(w) > 2 and ' ' not in w and w not in Q.ABSTRACT and str(vocab[w])[:1] not in FACES)
    rows = []
    for k, (i, j, p, s, it) in enumerate(slots):
        pic = ('STICKY NOTE "%s"' % it.get('text')) if it.get('kind') == 'text' else _name(_emoji_of(it) or it.get('name'), vocab)
        rows.append('%d. room "%s" | line: %s | picture: %s | label: %s' % (k + 1, p.get('title') or '', s.get('say') or '', pic, it.get('label') or it.get('text') or ''))
    system = ('You check pictures in a whiteboard explainer video. A viewer must instantly link each picture to the meaning of '
              'its line. A picture chosen because it shares spelling with a word (a ruler for "rules", a weightlifter for '
              '"repeats") is WRONG. A container or a size drawn only for a describing word (a jar for "full", a box for "empty", '
              'a mountain for "big") is WRONG too: draw what the line is about. A sticky note with a word is a last resort.')
    base = ('For each numbered picture answer ok true/false and a short reason. Say ok=true unless the picture is clearly '
            'unrelated to its line, is a pun, or is a face or a bare hand gesture (clapping, thumbs up) the line does not name; do not replace a picture that already fits. For every picture that is not ok, and for every '
            'STICKY NOTE, give "object": ONE concrete object from ALLOWED that shows what the line means (a thing you can draw; '
            'prefer a thing the line itself names, such as a backpack for a hiker; never a person for a person, never a trap or weapon unless the line says so), '
            'not a feeling or an idea), and "label": one or two words taken from the line itself. Never repeat an object. '
            'Answer JSON {"items": [{"n": 1, "ok": true, "reason": "", "object": "", "label": ""}, ...]} with one entry per '
            'picture.\nALLOWED: ' + ', '.join(words) + '\nPICTURES:\n' + '\n'.join(rows))
    used = {(_emoji_of(it) or '').replace('\ufe0f', '') for _, _, _, _, it in slots if _emoji_of(it)}
    # round 2e (run 50883669468): the judge gave a BACKPACK to a Short that already had a canvas bag. Every picture of a
    # thing already shown (its whole FAMILY, canvas drawings included) counts as used.
    for _x in slots:
        _pid = _pic_id(_x[4])
        if _pid and not _pid.startswith('canvas:'): used |= next((f for f in FAMILY if _pid in f), {_pid})
    want = {}
    feedback = ''
    for round_ in (1, 2):
        try:
            got = ask(system, base + feedback)
        except Exception as e:
            log.append('pictures judge: ' + str(e)[:120]); return
        items = got.get('items') if isinstance(got, dict) else None
        if not isinstance(items, list): log.append('pictures judge: no items'); return
        bad = []; props = []; taken = set()
        for e in items:
            try: n = int(e.get('n')) - 1
            except Exception: continue
            if not (0 <= n < len(slots)): continue
            i, j, p, s, it = slots[n]
            sticky = it.get('kind') == 'text'
            if e.get('ok') and not sticky: continue
            if round_ == 2 and n not in want: continue
            if not sticky and _named_in_line(it, s.get('say') or '', vocab):
                # 2026-12-21 10:15 AM CT, test run 50840256586: the judge swapped an APPLE under "red apple" for a tree and a
                # WOLF under "lonely wolf" for a scared face. A picture the line itself names is never replaced.
                continue
            want[n] = e
            mine = (_emoji_of(it) or '').replace('\ufe0f', '')
            say = s.get('say') or ''
            # 2026-12-21 11:20 AM CT: a thing the line itself names wins over the judge's own pick (doorway -> door,
            # lightbulb -> light), unless the Short already shows it.
            named = [(w, c) for w, c in _line_things(say, vocab, Q.ABSTRACT) if c.replace('\ufe0f', '') != mine
                     and c.replace('\ufe0f', '') not in used | taken]   # taken: picked earlier this round (3 horses, run 50856926586)   # never the same picture twice in a Short (test run 50850750868 drew two anchors)
            if named and str(e.get('object') or '').lower() not in {w for w, _ in named}:
                ch, why, obj, by_line = named[0][1], '', named[0][0], True
            elif str(e.get('object') or '').lower() in {w for w, _ in named}:
                obj = str(e.get('object')).lower(); ch, why, by_line = dict(named)[obj], '', True   # round 3: also a thing only STEM_ALIAS knows
            else:
                ch, why = _ok(e.get('object'), vocab, used - {mine}, Q.ABSTRACT)
                obj, by_line = e.get('object'), False
            if not ch:
                bad.append('%d: %s' % (n + 1, why)); continue
            label = str(e.get('label') or '').strip()
            if by_line: label = obj
            if not label or not Q._supported(label, say):   # the label is a word of the line (rule 8)
                cw = [w for w in Q.content(say) if w.lower() not in Q.ABSTRACT]
                label = (cw[-1] if cw else obj)
            if ch.replace('\ufe0f', '') in taken:
                bad.append("%d: '%s' is already used in this Short" % (n + 1, obj)); continue
            taken.add(ch.replace('\ufe0f', ''))
            props.append((n, i, it, sticky, mine, ch, obj, label, say, e, by_line))
        # every proposal the line does not name is checked once more before it is drawn
        check = [x for x in props if not x[10]]
        verdict = _verify(ask, [(x[8], x[6], ('sticky note' if x[3] else _name(x[4], vocab))) for x in check], log)
        refused = {check[k][0]: r for k, (ok, r) in verdict.items() if not ok}
        for (n, i, it, sticky, mine, ch, obj, label, say, e, by_line) in props:
            if n in refused:
                bad.append('%d: a viewer would not link "%s" to the line (%s)' % (n + 1, obj, refused[n])); continue
            if not by_line and ch.replace('\ufe0f', '') in used - {mine}:   # two answers of one round picked the same object
                bad.append("%d: '%s' is already used in this Short" % (n + 1, obj)); continue
            used.discard(mine); used |= next((f for f in FAMILY if ch.replace('\ufe0f', '') in f), {ch.replace('\ufe0f', '')})
            done.append({'room': i + 1, 'why': ('sticky' if sticky else 'mismatch') + ': ' + str(e.get('reason') or '')[:80]
                         + (' (named in the line)' if by_line else ''),
                         'was': ('note: ' + str(it.get('text'))) if sticky else mine, 'now': ch, 'object': obj, 'label': label})
            _set(it, ch, label, say)
            want.pop(n, None)
        if not bad or not want: return
        feedback = '\nYOUR LAST ANSWER WAS REFUSED FOR: ' + '; '.join(bad) + '. Answer again for those numbers only.'


def name_notes(script, done):
    """Round 3 (run 51037569285): the opening frame of a Short was a sticky note with the author's name ('Coleridge', under
    "Can simple math ever explain the deep feeling of a sunset, asks Coleridge?"). A note that only carries the author's
    name is drawn: first a thing its line names (a sunset), else, when the line says the name, a person with that name."""
    Q = _Q(); vocab = _vocab(); slots = _slots(script)
    author = {w.lower() for w in re.findall(r"[A-Za-z]+", str(script.get('title') or '').split(':')[0]) if len(w) > 2}
    if not author: return
    used = {_pic_id(x[4]) for x in slots if x[4].get('kind') == 'icon'}
    for i, j, p, s, it in slots:
        if it.get('kind') != 'text': continue
        tw = [w.lower() for w in re.findall(r"[A-Za-z]+", str(it.get('text') or ''))]
        if not tw or not all(w in author for w in tw): continue
        say = s.get('say') or ''
        pick = next(((w, c) for w, c in _line_things(say, vocab, Q.ABSTRACT)
                     if not _weak_pic(c) and _FAM.get(c.replace('\ufe0f', ''), c.replace('\ufe0f', '')) not in used), None)
        if not pick and any(w in [x.lower() for x in _words(say)] for w in tw) and PERSON not in used:
            pick = (str(it.get('text')), PERSON)
        if not pick: continue
        used.add(_FAM.get(pick[1].replace('\ufe0f', ''), pick[1].replace('\ufe0f', '')))
        done.append({'room': i + 1, 'why': 'a note with only the author name', 'was': 'note: ' + str(it.get('text')), 'now': pick[1], 'label': pick[0]})
        _set(it, pick[1], pick[0], say)


def cap_sticky(script, done, ask=None, log=None):
    Q = _Q()
    vocab = _vocab(); slots = _slots(script)
    used = {(_emoji_of(it) or '').replace('\ufe0f', '') for *_, it in slots if _emoji_of(it)}
    notes = [x for x in slots if x[4].get('kind') == 'text']
    # 2026-12-21 11:50 AM CT: the one allowed note said "Entirely" (test run 50850750868). A note must carry a thing or a
    # strong word; a note on an adverb or an abstract word is never the one we keep.
    # round 2h (run 50888876495): the one kept note said "Long" (from "all day long"). Short filler words are weak too.
    WEAK_NOTE = set('long around else before after again away back down over under very more most much many some any every all '
                    'still just even only also then there here now today always never often soon later about above below'.split())
    weak = [x for x in notes if str(x[4].get('text') or '').strip().lower().endswith('ly') or str(x[4].get('text') or '').strip().lower() in Q.ABSTRACT
            or str(x[4].get('text') or '').strip().lower() in WEAK_NOTE or len(str(x[4].get('text') or '').strip()) < 4]
    keep = [x for x in notes if x not in weak][:MAX_STICKY]
    # 2026-12-21 12:55 PM CT: the one kept note said "Comfort" (run 50859131362), a word with a plain picture (a sofa). A note
    # whose word has a SCENE is drawn instead; the note stays only for a word nothing draws.
    drawn = []
    for x in list(keep):
        w = str(x[4].get('text') or '').strip().lower()
        sc = SCENE.get(w) or SCENE.get(w.rstrip('s'))
        if sc and sc.replace('\ufe0f', '') not in used:
            used.add(sc.replace('\ufe0f', '')); keep.remove(x); drawn.append(x)
            done.append({'room': x[0] + 1, 'why': 'sticky word has a plain picture', 'was': 'note: ' + str(x[4].get('text')), 'now': sc, 'label': x[4].get('text')})
            _set(x[4], sc, x[4].get('text'), x[3].get('say') or '')
    extra = [x for x in notes if x not in keep and x not in drawn]
    # round 2f: an over-cap note whose own word, or a word of its line, has a SCENE is drawn first, with no model.
    for x in list(extra):
        i, j, p, s, it = x
        cand = [str(it.get('text') or '').strip().lower()] + [w.lower() for w in reversed(re.findall(r"[A-Za-z]+", str(s.get('say') or '')))]
        for w in cand:
            sc = SCENE.get(w) or SCENE.get(w.rstrip('s'))
            if sc and _FAM.get(sc.replace('\ufe0f', ''), sc.replace('\ufe0f', '')) not in {_FAM.get(u, u) for u in used}:
                used.add(sc.replace('\ufe0f', '')); extra.remove(x)
                done.append({'room': i + 1, 'why': 'sticky cap (scene)', 'was': 'note: ' + str(it.get('text')), 'now': sc, 'label': w})
                _set(it, sc, w, s.get('say') or ''); break
    if extra and ask:   # 2026-12-21: one focused question about the notes over the cap (run 50845548232 drew 'off' for Heartbeat)
        words = sorted(w for w in vocab if len(w) > 2 and ' ' not in w and w not in Q.ABSTRACT and str(vocab[w])[:1] not in FACES)
        rows = ['%d. room "%s" | line: %s | note: %s' % (k + 1, p.get('title') or '', s.get('say') or '', it.get('text')) for k, (i, j, p, s, it) in enumerate(extra)]
        try:
            got = ask('You pick one drawable object for a line of a whiteboard explainer video.',
                      'For each numbered line give "object": ONE concrete object from ALLOWED that a viewer instantly links to '
                      'the line (prefer a thing the line names; no faces, no puns). Answer JSON {"items": [{"n": 1, "object": ""}]}.'
                      '\nALLOWED: ' + ', '.join(words) + '\nLINES:\n' + '\n'.join(rows))
            for e in (got.get('items') if isinstance(got, dict) else []) or []:
                try: n = int(e.get('n')) - 1
                except Exception: continue
                if not (0 <= n < len(extra)): continue
                i, j, p, s, it = extra[n]
                ch, why = _ok(e.get('object'), vocab, used, Q.ABSTRACT)
                if not ch: (log or []).append('cap judge refused %s: %s' % (e.get('object'), why)); continue
                used.add(ch.replace('\ufe0f', ''))
                done.append({'room': i + 1, 'why': 'sticky cap (judge)', 'was': 'note: ' + str(it.get('text')), 'now': ch, 'object': e.get('object')})
                _set(it, ch, it.get('text') or e.get('object'), s.get('say') or '')
        except Exception as e:
            (log or []).append('cap judge: ' + str(e)[:100])
    for i, j, p, s, it in [x for x in extra if x[4].get('kind') == 'text']:
        pick = None
        line = [w for w in reversed(Q.content(s.get('say') or ''))]
        # round 2d (run 50881530470): a note 'Table' became a BRICK (picked for 'builds', a word of ANOTHER line) still
        # labelled 'Table', and a note 'Daily' became a QUESTION MARK. Only a word of the note's own line may draw it, the
        # label is that word, and a shape or a gesture is never picked.
        for w in line:
            # run 51044865104: a note 'True' under "true ideas just pay off" became MOBILE PHONE OFF. A filler word or the
            # line's verb never draws the picture.
            if w.lower() in WEAK_LABEL or w.lower().endswith('ly') or _verb_like(w, s.get('say') or ''): continue
            ch, _ = _ok(w, vocab, used, Q.ABSTRACT)
            if ch and not _weak_pic(ch): pick = (w, ch); break
        if not pick:
            done.append({'room': i + 1, 'why': 'sticky kept: nothing drawable in its line', 'note': it.get('text')}); continue
        used.add(pick[1].replace('\ufe0f', ''))
        done.append({'room': i + 1, 'why': 'sticky cap', 'was': 'note: ' + str(it.get('text')), 'now': pick[1], 'label': pick[0]})
        _set(it, pick[1], pick[0], s.get('say') or '')


def named_first(script, done):
    """A sticky note, or a named canvas drawing, whose own label (or a word of its line) names a drawable object gets
    that object first, with no model: 'Chair' -> a chair, 'Wild Horse' -> a horse (test run 50842884312)."""
    Q = _Q(); vocab = _vocab(); slots = _slots(script)
    used = {(_emoji_of(it) or '').replace('\ufe0f', '') for *_, it in slots if _emoji_of(it)}
    for i, j, p, s, it in slots:
        if it.get('kind') != 'text' and _emoji_of(it): continue
        if it.get('kind') == 'icon' and not _emoji_of(it) and _named_in_line(it, s.get('say') or '', vocab): continue
        lab = [w.lower() for w in re.findall(r"[A-Za-z]+", str(it.get('label') or it.get('text') or ''))]
        line_w = {x.lower().rstrip('s') for x in re.findall(r"[A-Za-z]+", str(s.get('say') or ''))} | {x.lower() for x in re.findall(r"[A-Za-z]+", str(s.get('say') or ''))}
        room_used = {(_emoji_of(x[4]) or '').replace('\ufe0f', '') for x in slots if x[0] == i}
        for w in reversed(lab):
            if w in WEAK_LABEL or w.endswith('ly'): continue   # round 3 (run 51030126610): a note 'Down' became a THUMBS DOWN
            # run 51041233435: a clock labelled 'check' under "Check in with yourself" became a CHECK MARK. A label word the
            # line uses as its verb names no object.
            if _verb_like(w, s.get('say') or ''): continue
            ch, _ = _ok(w, vocab, used, Q.ABSTRACT)
            if not ch and w not in Q.ABSTRACT:   # 2026-12-21: 'Doorway' -> door; never a picture the Short already shows (two stars in run 50850750868)
                c2 = _lookup(w, vocab)
                if c2 and c2.replace('\ufe0f', '')[:1] not in FACES and c2.replace('\ufe0f', '') not in used | room_used: ch = c2
            if ch and _weak_pic(ch) and not _body_named(ch, s.get('say') or ''): ch = None   # round 2d: clapping hands for 'warm hands'
            if ch and w in line_w:
                used.add(ch.replace('\ufe0f', ''))
                done.append({'room': i + 1, 'why': 'named in its own label', 'was': ('note: ' + str(it.get('text'))) if it.get('kind') == 'text' else it.get('name'), 'now': ch, 'label': w})
                _set(it, ch, it.get('label') or it.get('text') or w, s.get('say') or '')
                break


def _pic_id(it):
    e = (_emoji_of(it) or '').replace('\ufe0f', '')
    if e: return _FAM.get(e, e)
    if it.get('kind') != 'icon': return ''
    # 2026-12-21 1:45 PM CT (round 2c, run 50873386038): a canvas PHONE and the phone emoji were both in one Short; the
    # repeat check saw 'canvas:phone' and the emoji as different pictures. A canvas drawing counts as its word's emoji.
    # round 2e: the renderer draws a canvas name as ITS emoji (canvas_whiteboard.CR_EMOJI) and turns a second copy into a
    # sticky note ("Book" note in run 50883669468), so the repeat check must see the same emoji the renderer will.
    try:
        import canvas_whiteboard as _cw
        _c = [a for a in _cw.CR_EMOJI.get(str(it.get('name') or ''), '') if a != '\ufe0f']
        if _c: return _FAM.get(_c[0], _c[0])
    except Exception:
        pass
    nm = str(it.get('name') or '').lower().replace('_', ' ').split()
    for w in reversed(nm):
        c = ALIAS.get(w) or _concrete().get(w) or _concrete().get(w.rstrip('s'))
        if c: return _FAM.get(c.replace('\ufe0f', ''), c.replace('\ufe0f', ''))
    return 'canvas:' + ' '.join(nm)


def dedupe(script, done):
    """2026-12-21 12:20 PM CT: no picture twice in a Short, canvas drawings included (a SWITCH twice and a BRAIN twice in
    run 50853257157; the used-set only knew emoji). The later copy takes an unused thing its line names, else an unused
    picture of a word of its line; with nothing left it stays and is logged."""
    Q = _Q(); vocab = _vocab(); slots = _slots(script)
    seen = {}; used = {_pic_id(x[4]) for x in slots}

    def _other(say):
        cands = [(w, c) for w, c in _line_things(say, vocab, Q.ABSTRACT)]
        cands += [(w, ALIAS.get(w.lower()) or vocab.get(w.lower()) or vocab.get(w.lower().rstrip('s'))) for w in reversed(Q.content(say)) if w.lower() not in Q.ABSTRACT
                  and not _verb_like(w, say) and w.lower() not in WEAK_LABEL]   # round 3 (run 51030126610): 'eats' drew an APPLE for "high rent eats your whole life"
        cands += [(w.lower(), SCENE.get(w.lower()) or SCENE.get(w.lower().rstrip('s'))) for w in reversed(re.findall(r"[A-Za-z]+", say))]   # round 2g: a scene word of the line (bond -> a link)
        return next(((w, c) for w, c in cands if c and _FAM.get(c.replace('\ufe0f', ''), c.replace('\ufe0f', '')) not in used and not _weak_pic(c)), None)

    for k, (i, j, p, s, it) in enumerate(slots):
        pid = _pic_id(it)
        if not pid: continue
        if pid not in seen: seen[pid] = k; continue
        target = (i, s, it); pick = _other(s.get('say') or '')
        if not pick:   # round 2c: the later line names nothing else ("Turn off your phone"); the earlier copy changes instead
            i0, _, _, s0, it0 = slots[seen[pid]]
            pick = _other(s0.get('say') or '')
            if pick: target = (i0, s0, it0); seen[pid] = k
        if not pick:
            # run 51041233435: two backpacks ('extra weight', 'one bag of clutter'); the renderer turns a second copy into a
            # sticky note ("Bag"). With nothing else to draw, the later copy takes another picture of the SAME family (a
            # shopping bag for the second bag), which the renderer draws as a picture.
            exact = {(_emoji_of(x[4]) or '').replace('\ufe0f', '') for x in slots}
            alt = next((m for f in FAMILY if pid in f for m in sorted(f) if m not in exact and not _weak_pic(m)), None)
            if alt and _emoji_of(it):
                done.append({'room': i + 1, 'why': 'repeat: another picture of the same kind', 'was': pid, 'now': alt})
                _set(it, alt, it.get('label') or '', s.get('say') or ''); continue
            done.append({'room': i + 1, 'why': 'repeat kept: nothing else drawable in its line', 'picture': pid}); continue
        _np = _FAM.get(pick[1].replace('\ufe0f', ''), pick[1].replace('\ufe0f', '')); used.add(_np); seen[_np] = k
        done.append({'room': target[0] + 1, 'why': 'repeat', 'was': pid, 'now': pick[1], 'label': pick[0]})
        _set(target[2], pick[1], pick[0], target[1].get('say') or '')


# ---------------------------------------------------------------- round 3 (2026-12-22, from run 50888876495) ------------
# 1. A picture that is only RELATED to its line (wood for "a wooden box", a meditating person for "protect your peace", a
#    memo for "the book lists quiet reflection") passed the judge, which asked "is it unrelated?". related() asks the
#    sharper question: is the picture the THING the line is about? A related-only picture gets the thing itself.
# 2. Labels followed the writer: "Lists", "Step", "Build", "Sizes" are the line's verb or a side word, not what is drawn.
#    label_fix() makes every label a thing word of its own line (never the verb, an adverb or an abstract word).
# 3. The one kept sticky note also goes to the model once: a note stays only when no object passes the checks.
MATERIAL = {'wooden': 'wood', 'golden': 'gold', 'woolen': 'wool', 'silken': 'silk', 'leaden': 'lead', 'stony': 'stone',
            'icy': 'ice', 'fiery': 'fire', 'sandy': 'sand', 'glassy': 'glass', 'rocky': 'rock', 'iron': 'iron',
            'stone': 'stone', 'paper': 'paper', 'glass': 'glass', 'gold': 'gold', 'silver': 'silver', 'wood': 'wood',
            'steel': 'steel', 'brick': 'brick'}
VERB_BEFORE = set('you we they he she it who that which to and then can will must should could would may might do does did '
                  "don't doesn't didn't never always just let lets please i ever not cannot can't won't".split())   # 'ever': run 51044865104, an ORTHODOX CROSS for "no neighbor can ever cross"
DET_AFTER = set('your the a an my his her their this that these those our its it them him you me us up down off out away '
                'through into over back'.split())
WEAK_LABEL = set('true truly now today else before after just then long around again away back very more most much many some '
                 'any every all still even only also there here always never often soon later about big small good bad new '
                 'old real own same other another such single entire whole daily down up over under off out away fully '
                 'right left less quick quicker fast faster first last next'.split())


def _words(say):
    return re.findall(r"[A-Za-z']+", str(say or ''))


def _verb_like(word, say):
    """Is this word used as a verb (or an opener) in the line? Local and careful: the first word of a line or clause
    (after a comma), a word right after a subject or helper word, or a word right before your/the/a."""
    ws = [w.lower() for w in _words(say)]
    w = str(word or '').lower()
    raw = str(say or '').lower()
    for k, x in enumerate(ws):
        if x != w: continue
        if k == 0: return True
        if ws[k - 1] in VERB_BEFORE: return True
        if k + 1 < len(ws) and ws[k + 1] in DET_AFTER and ws[k - 1] not in ('a', 'an', 'the', 'your', 'my', 'his', 'her', 'their', 'our', 'this', 'that'): return True
        if re.search(r"[,;:]\s+" + re.escape(w) + r"\b", raw): return True
        # 'The book lists quiet reflection', 'Your mind holds the map': determiner, one noun, then an -s word that is not last
        if k == 2 and w.endswith('s') and ws[0] in ('the', 'a', 'an', 'this', 'that', 'your', 'my', 'his', 'her', 'our', 'their') and k + 1 < len(ws): return True
    return False


def head_noun(script, done):
    """Local, no model: a picture drawn for a MATERIAL or describing word that stands right before a thing the line names
    ('a wooden box' drawn as wood) becomes that thing."""
    Q = _Q(); vocab = _vocab(); slots = _slots(script)
    used = {_pic_id(x[4]) for x in slots}
    for i, j, p, s, it in slots:
        if it.get('kind') != 'icon': continue
        say = s.get('say') or ''; ws = _words(say)
        mine = _pic_id(it)
        for k in range(len(ws) - 1):
            a, b = ws[k].lower(), ws[k + 1].lower()
            mat = MATERIAL.get(a)
            if not mat: continue
            mch = _lookup(mat, vocab) or _lookup(a, vocab)
            if not mch or _FAM.get(mch.replace('\ufe0f', ''), mch.replace('\ufe0f', '')) != mine: continue
            ch = _lookup(b, _concrete()) or Q.EMOJI.get(b) or Q.EMOJI.get(b.rstrip('s')) or ALIAS.get(b)   # quality.EMOJI holds our own things (box, jar, bin)
            if not ch or b in Q.ABSTRACT or _weak_pic(ch): continue
            pid = _FAM.get(ch.replace('\ufe0f', ''), ch.replace('\ufe0f', ''))
            if pid in used or ch.replace('\ufe0f', '')[:1] in FACES: continue
            used.add(pid)
            done.append({'room': i + 1, 'why': 'material word, the line names the thing', 'was': mine, 'now': ch, 'label': b})
            _set(it, ch, b, say); break


def related(script, ask, done, log):
    """One model call over EVERY picture: is it the thing its line is ABOUT ("same"), only near it ("related"), a different
    sense of a word ("pun"), or "unrelated"? A picture the line names by spelling is replaced only for "pun" (a PICK for
    "picking between", an APPLE for "eats your life", an HOURGLASS for "every single time"); a real apple under "red apple"
    is "same" and stays. Each proposed object is checked like the judge's picks (in the list, not abstract, not a face or
    gesture, not used) and verified by a second question before it is drawn. Refused picks go back once with the reason."""
    Q = _Q(); vocab = _vocab(); slots = _slots(script)
    if not ask or not slots: return
    cand = [(k, x) for k, x in enumerate(slots) if x[4].get('kind') == 'icon']
    if not cand: return
    words = sorted(w for w in vocab if len(w) > 2 and ' ' not in w and w not in Q.ABSTRACT and str(vocab[w])[:1] not in FACES)
    def _hint(x):
        # run 51037569285: the weaker free model let a RUNNER stand under "a small, dim flashlight". Each row now lists the
        # drawable things its line names, so the model only has to compare.
        th = [w for w, c in _line_things(x[3].get('say') or '', vocab, Q.ABSTRACT) if not _weak_pic(c)][:3]
        return (' | the line names: ' + ', '.join(th)) if th else ''
    rows = ['%d. room "%s" | line: %s | picture: %s%s' % (n + 1, x[2].get('title') or '', x[3].get('say') or '',
                                                           _name(_emoji_of(x[4]) or x[4].get('name'), vocab), _hint(x)) for n, (k, x) in enumerate(cand)]
    system = ('You check pictures in a whiteboard explainer video. Be strict and concrete. A picture must show the thing its '
              'line is ABOUT, the picture a person would draw first after hearing the line.')
    base = ('When a row says "the line names: X" and the picture is a different thing, the picture is "related" or "pun" and '
            'the object is X, unless the picture plainly shows the main thing of the line better than X. '
            'For each numbered picture answer "fit": "same" when the picture is the thing or scene the line is about; '
            '"pun" when it only matches the SPELLING or another sense of a word in the line (a pick axe for "picking between '
            'two things", an apple for "rent eats your life", an hourglass for "every single time", thumbs down for "strip '
            'it down", a film clapper for "moves on the board", a train for "train your mind"); '
            '"related" when it only shows something near the idea (the material instead of the thing: wood for "a wooden box"; '
            'a tool for the act: a memo for "the book lists quiet reflection"; a generic person for an idea: a meditating '
            'person for "protect your peace"; fog for "people forget kindness"); or "unrelated". '
            'For every answer that is not "same" give "object": ONE concrete object from ALLOWED that the line names or '
            'plainly means (a box, a shield, a wrench, a map, a key for "the iron key"), never a face, a hand gesture or a '
            'bare person, and "label": one or two words copied from the line that name that object. If nothing in ALLOWED is '
            'better than the picture, answer "same". Never give the same object twice, and never an object another line '
            'already shows. Answer JSON {"items": [{"n": 1, "fit": "same", "object": "", "label": "", "reason": ""}]} with '
            'one entry per picture.\nALLOWED: ' + ', '.join(words) + '\nPICTURES:\n' + '\n'.join(rows))
    used = set()
    for x in slots:
        pid = _pic_id(x[4])
        if pid and not pid.startswith('canvas:'): used |= next((f for f in FAMILY if pid in f), {pid})
    feedback = ''; want = None
    for round_ in (1, 2):
        try:
            got = ask(system, base + feedback)
        except Exception as e:
            log.append('pictures related: ' + str(e)[:120]); return
        items = got.get('items') if isinstance(got, dict) else None
        if not isinstance(items, list): log.append('pictures related: no items'); return
        props = []; taken = set(); bad = []
        for e in items:
            try: n = int(e.get('n')) - 1
            except Exception: continue
            fit = str(e.get('fit') or '').lower()
            if not (0 <= n < len(cand)) or fit not in ('related', 'unrelated', 'pun'): continue
            if want is not None and n not in want: continue
            k, (i, j, p, s, it) = cand[n]
            say = s.get('say') or ''; mine = _pic_id(it)
            is_named = _named_in_line(it, say, vocab)
            # a picture its line names stays unless it is a pun; a bare person is always open to a better object
            if is_named and fit != 'pun' and (_emoji_of(it) or '').replace('\ufe0f', '') != PERSON: continue
            named = [(w, c) for w, c in _line_things(say, vocab, Q.ABSTRACT)
                     if _FAM.get(c.replace('\ufe0f', ''), c.replace('\ufe0f', '')) not in used | taken | {mine} and not _weak_pic(c)]
            obj = str(e.get('object') or '').strip().lower()
            if named and obj not in {w for w, _ in named}:
                obj, ch, by_line = named[0][0], named[0][1], True
            elif obj in {w for w, _ in named}:
                ch, by_line = dict(named)[obj], True      # the line's own thing (also one only STEM_ALIAS knows: flashlight)
            else:
                ch, why = _ok(obj, vocab, used - {mine}, Q.ABSTRACT)
                by_line = False
                if not ch: bad.append('%d: %s' % (n + 1, why)); continue
            pid = _FAM.get(ch.replace('\ufe0f', ''), ch.replace('\ufe0f', ''))
            if pid == mine: continue
            if pid in taken: bad.append("%d: '%s' is already used in this Short" % (n + 1, obj)); continue
            if _weak_pic(ch): bad.append("%d: '%s' is a face, a gesture or a bare shape; pick an object" % (n + 1, obj)); continue
            taken.add(pid)
            label = obj if by_line else str(e.get('label') or '').strip()
            props.append((n, i, it, mine, ch, obj, label, say, e, by_line, fit))
        # every pick is verified, also one the line names: a pun can hide there too
        verdict = _verify(ask, [(x[7], x[5], _name(_emoji_of(x[2]) or x[2].get('name'), vocab)) for x in props], log)
        for q, (n, i, it, mine, ch, obj, label, say, e, by_line, fit) in enumerate(props):
            ok, why = verdict.get(q, (False, 'the check gave no answer'))
            if not ok:
                bad.append('%d: a viewer would not link "%s" to the line (%s)' % (n + 1, obj, why)); continue
            used.discard(mine); used |= next((f for f in FAMILY if ch.replace('\ufe0f', '') in f), {_FAM.get(ch.replace('\ufe0f', ''), ch.replace('\ufe0f', ''))})
            done.append({'room': i + 1, 'why': fit + ': ' + str(e.get('reason') or '')[:80] + (' (named in the line)' if by_line else ''),
                         'was': mine, 'now': ch, 'object': obj, 'label': label or obj})
            _set(it, ch, label or obj, say)
        if not bad or round_ == 2:
            for b_ in bad: log.append('related refused ' + b_[:110])
            return
        want = {int(b_.split(':')[0]) - 1 for b_ in bad}
        feedback = '\nYOUR LAST ANSWER WAS REFUSED FOR: ' + '; '.join(bad) + '. Answer again for those numbers only, with a different object.'


def _label_ok(label, say, abstract, verbs=True):
    lab = [w.lower() for w in _words(label)]
    if not lab or len(lab) > 2 or len(' '.join(lab)) > 14: return False
    line = [w.lower() for w in _words(say)]
    stems = {w.rstrip('s') for w in line} | set(line)
    for w in lab:
        if w not in stems and w.rstrip('s') not in stems: return False
    head = lab[-1]
    if head in abstract or head in WEAK_LABEL or head.endswith('ly') or len(head) < 3: return False
    if verbs and _verb_like(head, say): return False
    return True


def _names_picture(label, it, say, vocab):
    """Does the label's last word name this very picture (Map under a map, Station under a station)?"""
    ch = (_emoji_of(it) or '').replace('\ufe0f', '')
    lab = _words(label)
    if not ch or not lab: return False
    c = _lookup(lab[-1].lower(), vocab)
    return bool(c and c.replace('\ufe0f', '') == ch)


def _local_label(it, lab, say, vocab, abstract):
    """With no usable model answer. In order: the word of the line that names this very picture; the label now when it is
    a usable word of the line ('Walk' under a walking person stays: a local rule cannot tell it is worse than 'Pixels',
    the last word of that line); a concrete thing the line names. Never 'the last word of the line': run 51034215346 put
    'Souls' under a hut and 'Pride' under a shield that way."""
    ch = (_emoji_of(it) or '').replace('\ufe0f', '')
    for w in _words(say):
        c = _lookup(w.lower(), vocab)
        if ch and c and c.replace('\ufe0f', '') == ch and _label_ok(w, say, abstract): return w
    if lab and _label_ok(lab, say, abstract, verbs=False): return ''
    for w, c in _line_things(say, vocab, abstract):
        if _label_ok(w, say, abstract): return w
    return ''


def label_fix(script, ask, done, log):
    """Every label names what is drawn. In order, with no model: a label that names its picture stays; a label whose last
    word names the picture keeps that word ('wooden shield' under a shield -> 'Shield', also when the line never says
    shield: it is true to the picture); a word of the line that names the picture wins. Only for the rest the model
    proposes one label copied from the line (a noun, or adjective + noun); each answer is checked locally (words of the
    line, not abstract, not an adverb, not the line's verb) and a refused answer is logged."""
    Q = _Q(); vocab = _vocab(); slots = _slots(script)
    todo = []

    def _put(i, s, it, lab, new, why):
        it['label'] = new.strip().title()[:14]
        lw = [w.lower() for w in _words(s.get('say') or '')]
        head = new.split()[-1].lower()
        if head in lw: it['anchor'] = head
        done.append({'room': i + 1, 'why': why, 'was': lab, 'label': it['label']})

    for k, (i, j, p, s, it) in enumerate(slots):
        if it.get('kind') != 'icon': continue
        lab = str(it.get('label') or '').strip(); say = s.get('say') or ''
        if lab and (not re.search(r"[A-Za-z]", lab) or re.search(r"\d", lab)): continue      # '$2,000', '12 days' stay
        if lab and _label_ok(lab, say, Q.ABSTRACT) and _names_picture(lab, it, say, vocab): continue
        ch = (_emoji_of(it) or '').replace('\ufe0f', '')
        line_word = next((w for w in _words(say) if ch and (_lookup(w.lower(), vocab) or '').replace('\ufe0f', '') == ch and _label_ok(w, say, Q.ABSTRACT)), '')
        if line_word:
            if line_word.lower() != lab.lower(): _put(i, s, it, lab, line_word, 'label is the word of the line that names the picture')
            continue
        if lab and _names_picture(lab, it, say, vocab):
            head = _words(lab)[-1]
            if head.lower() != lab.lower(): _put(i, s, it, lab, head, 'label names the picture')
            continue
        # run 51044865104: 'Morning' under a sun became 'Harsh Reality' (the model's pick). A label that is already a
        # usable word of its line stays; only a label that is not (the verb, an adverb, a word the line never says) is asked.
        if lab and _label_ok(lab, say, Q.ABSTRACT): continue
        todo.append((k, i, s, it, lab))
    if not todo: return
    answers = {}
    if ask:
        rows = ['%d. line: %s | picture: %s | label now: %s' % (n + 1, s.get('say') or '', _name(_emoji_of(it) or it.get('name'), vocab), lab or '(none)')
                for n, (k, i, s, it, lab) in enumerate(todo)]
        try:
            got = ask('You write the one or two word label under a picture in a whiteboard explainer video.',
                      'For each numbered line give "label": ONE or TWO words copied exactly from the line that NAME what the '
                      'picture stands for in that line: a noun, or an adjective plus a noun ("Borrowed Coat", "Headwinds", '
                      '"Opposition", "Map"). Never the verb of the line ("Lists", "Step", "Build", "Tackle"), never an adverb or '
                      'a bare describing word ("Stuck", "Strong"), at most 14 letters. If the label now already does this, '
                      'repeat it. Answer JSON {"items": [{"n": 1, "label": ""}]}.\nLINES:\n' + '\n'.join(rows))
            for e in (got.get('items') if isinstance(got, dict) else []) or []:
                try: n = int(e.get('n')) - 1
                except Exception: continue
                if 0 <= n < len(todo): answers[n] = str(e.get('label') or '').strip()
        except Exception as e:
            log.append('pictures labels: ' + str(e)[:120])
    for n, (k, i, s, it, lab) in enumerate(todo):
        say = s.get('say') or ''
        got_ = answers.get(n) or ''; new = got_
        if new and not _label_ok(new, say, Q.ABSTRACT) and _label_ok(new.split()[-1], say, Q.ABSTRACT): new = new.split()[-1]   # 'Quiet Reflection' is over 14 letters: the noun alone
        if not _label_ok(new, say, Q.ABSTRACT):
            if got_: log.append('label refused: "%s" for "%s"' % (got_[:20], say[:50]))
            new = _local_label(it, lab, say, vocab, Q.ABSTRACT)
        if not new or new.lower() == lab.lower(): continue
        _put(i, s, it, lab, new, 'label names a thing of the line')


def last_note(script, ask, done, log):
    """The one kept sticky note gets one focused question too; it stays a note only when no object passes the checks
    (in the list, not abstract, not a face, not used) AND the second question."""
    Q = _Q(); vocab = _vocab(); slots = _slots(script)
    notes = [x for x in slots if x[4].get('kind') == 'text']
    if not ask or not notes: return
    used = set()
    for x in slots:
        pid = _pic_id(x[4])
        if pid and not pid.startswith('canvas:'): used |= next((f for f in FAMILY if pid in f), {pid})
    words = sorted(w for w in vocab if len(w) > 2 and ' ' not in w and w not in Q.ABSTRACT and str(vocab[w])[:1] not in FACES)
    rows = ['%d. room "%s" | line: %s | note: %s' % (n + 1, p.get('title') or '', s.get('say') or '', it.get('text')) for n, (i, j, p, s, it) in enumerate(notes)]
    try:
        got = ask('You pick one drawable object for a line of a whiteboard explainer video.',
                  'Each line now shows only a sticky note with a word. For each numbered line give "object": ONE concrete '
                  'object from ALLOWED that a viewer instantly links to what the line means (prefer a thing the line names; no '
                  'faces, no hand gestures, no puns), and "label": one or two words copied from the line that name it. If no '
                  'object truly fits, give "object": "". Answer JSON {"items": [{"n": 1, "object": "", "label": ""}]}.'
                  '\nALLOWED: ' + ', '.join(words) + '\nLINES:\n' + '\n'.join(rows))
    except Exception as e:
        log.append('pictures last note: ' + str(e)[:120]); return
    props = []
    for e in (got.get('items') if isinstance(got, dict) else []) or []:
        try: n = int(e.get('n')) - 1
        except Exception: continue
        if not (0 <= n < len(notes)) or not str(e.get('object') or '').strip(): continue
        i, j, p, s, it = notes[n]
        ch, why = _ok(e.get('object'), vocab, used, Q.ABSTRACT)
        if not ch or _weak_pic(ch): log.append('last note refused %s: %s' % (e.get('object'), why or 'weak picture')); continue
        used.add(_FAM.get(ch.replace('\ufe0f', ''), ch.replace('\ufe0f', '')))
        props.append((i, s, it, ch, str(e.get('object')), str(e.get('label') or '').strip()))
    verdict = _verify(ask, [(x[1].get('say') or '', x[4], 'sticky note "%s"' % x[2].get('text')) for x in props], log)
    for k, (i, s, it, ch, obj, label) in enumerate(props):
        if not verdict.get(k, (False, ''))[0]:
            log.append('last note: "%s" refused by the check for room %d' % (obj, i + 1)); continue
        done.append({'room': i + 1, 'why': 'last note drawn', 'was': 'note: ' + str(it.get('text')), 'now': ch, 'object': obj})
        _set(it, ch, label or it.get('text') or obj, s.get('say') or '')


def _patient(ask, log):
    """round 2f (run 50885571450): 'no free model answered' (per-minute limits) left the judge and the cap without a model
    and six sticky notes stayed. Wait 70 s and ask again, up to 2 more times; the build keeps going either way."""
    if not ask: return ask
    def _ask(system, user):
        import time
        for k in range(3):
            try: return ask(system, user)
            except Exception as e:
                if k == 2 or 'no' not in str(e).lower() or 'answered' not in str(e).lower(): raise
                log.append('pictures: no model answered, waiting 70 s (try %d)' % (k + 1)); time.sleep(70)
    return _ask


def apply(script, ask=None):
    done, log = [], []
    ask = _patient(ask, log)
    try: pun_fix(script, done)
    except Exception as e: log.append('pun: ' + str(e)[:120])
    try: body_fix(script, done)
    except Exception as e: log.append('body: ' + str(e)[:120])
    try: named_first(script, done)
    except Exception as e: log.append('named: ' + str(e)[:120])
    try: name_notes(script, done)
    except Exception as e: log.append('name notes: ' + str(e)[:120])
    try: judge(script, ask, done, log)
    except Exception as e: log.append('judge: ' + str(e)[:120])
    try: cap_sticky(script, done, ask, log)
    except Exception as e: log.append('cap: ' + str(e)[:120])
    # round 3 (2026-12-22): the thing itself for a material word, the related-only check, the last note, then no repeats
    # (after every swap), and last the labels (they name what is finally drawn).
    try: head_noun(script, done)
    except Exception as e: log.append('head noun: ' + str(e)[:120])
    try: related(script, ask, done, log)
    except Exception as e: log.append('related: ' + str(e)[:120])
    try: last_note(script, ask, done, log)
    except Exception as e: log.append('last note: ' + str(e)[:120])
    try: dedupe(script, done)
    except Exception as e: log.append('dedupe: ' + str(e)[:120])
    try: label_fix(script, ask, done, log)
    except Exception as e: log.append('labels: ' + str(e)[:120])
    notes = sum(1 for *_, it in _slots(script) if it.get('kind') == 'text')
    q = script.setdefault('quality', {})
    q['pictures'] = {'changed': done, 'log': log, 'sticky_notes': notes, 'pictures': len(_slots(script))}
    return script
