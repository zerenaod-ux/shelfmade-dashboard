"""SEE: every picture is plainly the thing the line says, or the line gets no picture (ShelfMade drawings round 4, 2026-12-22).

WHY THIS REPLACED pictures.py AS THE LIVE PATH. Rounds 1 to 3 picked a picture from the WORDS of a line and then patched
the misses one rule at a time. Seven test runs in round 3 each found NEW wrong pictures (an open padlock for "open tabs",
a broom for "floor", a glass of milk for a lens, wood and then a computer for a table, a sticky note as the opening
picture). Read-back of those 14 Shorts (the fixture tests/fixtures/round3_lines.json, 164 lines, each hand-labelled with the
things a picture for it may plainly show): of the 153 pictures round 3 drew, 97 were NOT a thing their line names (puns,
related-only pictures and symbols for ideas), and 9 lines were sticky notes (tools/sm_see_replay.py, 2026-12-22).
Patching was not converging, so the approach changed:

  1. MEANING FIRST. One model call per Short names, for every line, the ONE physical thing the line itself names with a
     noun (or nothing), the exact word that names it, and what kind of thing it is. Verbs, describing words, feelings and
     ideas never draw.
  2. AN HONEST PICTURE SET. The thing is looked up BY NAME in a set where every name is the everyday name of what the
     picture shows (picture_set/: emoji by their plain names, line drawings from Tabler Icons, a few hand drawings). No
     match on a part of a longer name ("board" is not CLAPPER BOARD, "open" is not OPEN LOCK, "glass" is not GLASS OF MILK).
     A thing with no picture gets NO picture.
  3. A CONFIDENCE FLOOR. A line with no sure picture shows its own key words, written by the pen and underlined. No sticky
     note, no guess. The opening picture is always a real picture (the hook's thing, else the title's thing, else the
     author's book with the author's name).
  4. A LOCK. What this step decides is final: the renderer no longer swaps pictures or turns words into pictures for
     these items (canvas_whiteboard.py reads '_locked' and '_plain').
The rendered frame is judged afterwards by frame_judge.py (a model that LOOKS at the finished board).

pictures.py stays in the repo and still runs when systems/shelfmade/rules.yml says `pictures: words` (the old path, parked).
Nothing is dropped: every sentence keeps an item, so every line still has something drawn while it is spoken.
"""
import importlib.util, json, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
SET = HERE.parents[1] / 'picture_set'

KINDS = ('object', 'tool', 'furniture', 'device', 'vehicle', 'building', 'place', 'nature', 'plant', 'animal', 'food', 'clothing', 'body', 'person')

# The everyday name of a thing -> its picture. Written by hand and read line by line (round 4). 'hand:' is a drawing in
# wb_icons.py, 'line:' a Tabler line drawing in picture_set/line_icons.json, anything else is an emoji.
# None means: we know this word and it has NO honest picture (so no other source may supply one).
CURATED = {
    # bags, boxes
    'backpack': '🎒', 'rucksack': '🎒', 'hiking bag': '🎒', 'school bag': '🎒', 'hiking backpack': '🎒', 'knapsack': '🎒',
    'briefcase': '💼', 'suitcase': '🧳', 'luggage': '🧳', 'box': '📦', 'cardboard box': '📦', 'package': '📦', 'parcel': '📦', 'crate': '📦',
    'bag': None, 'pack': None, 'load': None, 'stuff': None, 'thing': None, 'clutter': None, 'pile': None,
    # home
    'house': '🏠', 'home': '🏠', 'cabin': '🏠', 'log cabin': '🏠', 'cottage': '🏠', 'hut': '🛖', 'shack': '🛖', 'shelter': None, 'roof': None, 'room': None,
    'door': '🚪', 'window': '🪟', 'mirror': '🪞', 'table': 'hand:table', 'chair': '🪑', 'desk': 'line:desk', 'bed': '🛏️', 'sofa': '🛋️', 'couch': '🛋️',
    'shelf': 'hand:shelves', 'shelves': 'hand:shelves', 'bookshelf': 'hand:shelves', 'bookcase': 'hand:shelves',
    'light switch': 'hand:light_switch', 'switch': None, 'lamp': 'line:lamp', 'candle': '🕯️', 'flashlight': '🔦', 'torch': '🔦',
    'light bulb': '💡', 'lightbulb': '💡', 'bulb': '💡', 'light': None, 'floor': None, 'wall': '🧱', 'brick wall': '🧱', 'fence': 'line:fence',
    'stairs': 'line:stairs', 'staircase': 'line:stairs', 'ladder': '🪜', 'broom': '🧹', 'bucket': '🪣', 'trash can': 'line:trash', 'bin': 'line:trash',
    'key': '🔑', 'lock': '🔒', 'padlock': '🔒', 'chain': '⛓️', 'chains': '⛓️', 'cage': 'hand:cage', 'birdcage': 'hand:cage', 'trap': '🪤', 'mousetrap': '🪤', 'mouse trap': '🪤',
    # tools
    'hammer': '🔨', 'wrench': '🔧', 'tool': '🔧', 'tools': '🧰', 'toolbox': '🧰', 'axe': '🪓', 'saw': '🪚', 'screwdriver': '🪛', 'shovel': 'line:shovel',
    'gear': '⚙️', 'gears': '⚙️', 'cog': '⚙️', 'engine': 'line:engine', 'magnet': '🧲', 'hook': '🪝', 'rope': '🪢', 'knot': '🪢', 'scissors': '✂️',
    'scale': '⚖️', 'scales': '⚖️', 'balance': '⚖️', 'ruler': '📏', 'compass': '🧭', 'map': '🗺️', 'globe': '🌍', 'telescope': '🔭', 'microscope': '🔬',
    'magnifying glass': '🔍', 'magnifier': '🔍', 'lens': '🔍', 'magnifying lens': '🔍', 'binoculars': 'line:binoculars',
    'nail': None, 'pick': None, 'board': None, 'iron': None,
    # paper, money
    'book': '📖', 'books': '📚', 'scroll': '📜', 'letter': '✉️', 'envelope': '✉️', 'newspaper': '📰', 'notebook': 'line:notebook', 'ledger': '📒', 'list': '📝',
    'checklist': '📝', 'note': '📝', 'page': '📄', 'paper': '📄', 'pen': '🖊️', 'pencil': '✏️', 'calendar': '📅', 'receipt': '🧾', 'receipts': '🧾', 'bill': '🧾', 'bills': '🧾', 'invoice': '🧾',
    'money': '💵', 'cash': '💵', 'dollar': '💵', 'dollars': '💵', 'banknote': '💵', 'coin': '🪙', 'coins': '🪙', 'gold coin': '🪙', 'golden coin': '🪙',
    'money bag': '💰', 'wallet': 'hand:wallet', 'purse': '👛', 'credit card': '💳', 'card': None, 'piggy bank': None, 'jar': 'hand:jar',
    'treasure': 'line:treasure-chest', 'treasure chest': 'line:treasure-chest', 'gem': '💎', 'diamond': '💎', 'jewel': '💎', 'ring': '💍', 'crown': '👑',
    'medal': '🏅', 'trophy': '🏆', 'target': '🎯', 'bullseye': '🎯', 'dart': '🎯',
    # devices
    'phone': '📱', 'smartphone': '📱', 'mobile phone': '📱', 'cell phone': '📱', 'cellphone': '📱', 'laptop': '💻', 'computer': '💻', 'screen': '💻', 'computer screen': '💻',
    'tv': '📺', 'television': '📺', 'tabs': 'line:tabs', 'browser tabs': 'line:tabs', 'open tabs': 'line:tabs', 'tab': None, 'bell': '🔔', 'notification': '🔔', 'notifications': '🔔',
    'alarm': '⏰', 'alarm clock': '⏰', 'clock': '⏰', 'watch': '⌚', 'stopwatch': '⏱️', 'hourglass': '⏳', 'camera': '📷', 'microphone': '🎤', 'headphones': '🎧',
    'megaphone': '📣', 'battery': '🔋', 'plug': '🔌', 'robot': '🤖', 'bot': '🤖',
    # nature
    'mountain': '⛰️', 'hill': '⛰️', 'peak': '⛰️', 'rock': '🪨', 'rocks': '🪨', 'stone': '🪨', 'stones': '🪨', 'boulder': '🪨', 'granite': '🪨', 'pebble': '🪨',
    'brick': '🧱', 'bricks': '🧱', 'wood': '🪵', 'log': '🪵', 'logs': '🪵', 'timber': '🪵', 'plank': '🪵', 'planks': '🪵',
    'tree': '🌳', 'trees': '🌳', 'forest': '🌲', 'woods': '🌲', 'pine': '🌲', 'pine tree': '🌲', 'pine trees': '🌲', 'seed': '🌱', 'seeds': '🌱', 'seedling': '🌱', 'sprout': '🌱',
    'plant': '🪴', 'flower': '🌸', 'leaf': '🍃', 'leaves': '🍃', 'lotus': '🪷', 'cactus': '🌵', 'grass': None, 'garden': None, 'field': None, 'pond': None, 'sand': None,
    'sun': '☀️', 'sunset': '🌅', 'sunrise': '🌅', 'moon': '🌙', 'star': '⭐', 'stars': '✨', 'cloud': '☁️', 'storm': '⛈️', 'storm cloud': '⛈️', 'lightning': '⚡',
    'rain': 'line:cloud-rain', 'wind': 'line:wind', 'gust': 'line:wind', 'gusts': 'line:wind', 'headwind': 'line:wind', 'headwinds': 'line:wind', 'fog': 'line:cloud-fog', 'tornado': 'line:tornado',
    'snow': '❄️', 'snowflake': '❄️', 'ice': '🧊', 'fire': '🔥', 'flame': '🔥', 'flames': '🔥', 'spark': '✨', 'sparks': '✨',
    'water': '💧', 'drop': '💧', 'ocean': '🌊', 'sea': '🌊', 'wave': '🌊', 'waves': '🌊', 'river': None, 'lake': None,
    'world': '🌍', 'earth': '🌍', 'planet': '🪐', 'rainbow': '🌈',
    # travel
    'sailboat': '⛵', 'boat': '⛵', 'ship': '🚢', 'anchor': '⚓', 'car': '🚗', 'bus': '🚌', 'train': '🚆', 'plane': '✈️', 'airplane': '✈️', 'rocket': '🚀',
    'bike': '🚲', 'bicycle': '🚲', 'truck': '🚚', 'tractor': '🚜', 'wheel': 'line:wheel', 'road': 'line:road', 'bridge': 'hand:bridge', 'balloon': '🎈',
    # buildings
    'castle': '🏰', 'church': '⛪', 'school': '🏫', 'hospital': '🏥', 'factory': '🏭', 'bank': '🏦', 'stadium': 'line:building-stadium', 'tower': 'line:tower',
    'temple': None, 'city': None, 'town': None, 'village': None, 'prison': 'hand:cell', 'jail': 'hand:cell', 'cell': 'hand:cell', 'prison cell': 'hand:cell', 'jail cell': 'hand:cell', 'office': None, 'apartment': None, 'shop': None, 'store': None,
    # animals
    'dove': '🕊️', 'bird': '🐦', 'eagle': '🦅', 'owl': '🦉', 'wings': '🪽', 'wing': '🪽', 'feather': '🪶', 'butterfly': '🦋', 'bee': '🐝', 'ant': '🐜', 'spider': '🕷️',
    'web': '🕸️', 'spider web': '🕸️', 'lion': '🦁', 'wolf': '🐺', 'fox': '🦊', 'horse': '🐎', 'dog': '🐕', 'cat': '🐈', 'fish': '🐟', 'snake': '🐍', 'elephant': '🐘',
    'sheep': '🐑', 'turtle': '🐢', 'rabbit': '🐇', 'mouse': '🐁', 'monkey': '🐒', 'bear': '🐻', 'cow': '🐄', 'pig': '🐖', 'nest': '🪹',
    # food
    'apple': '🍎', 'bread': '🍞', 'candy': '🍬', 'beans': '🫘', 'egg': '🥚', 'cake': '🍰', 'coffee': '☕', 'tea': '☕', 'cup': '☕', 'mug': '☕', 'cup of tea': '☕', 'cup of coffee': '☕',
    'glass': None, 'drinking glass': 'line:glass', 'glass of water': 'line:glass', 'bottle': 'line:bottle', 'bowl': '🥣', 'knife': '🔪', 'spoon': '🥄', 'salt': '🧂', 'honey': '🍯',
    # clothes
    'boot': '🥾', 'boots': '🥾', 'hiking boots': '🥾', 'shoe': '👞', 'shoes': '👞', 'shirt': '👕', 'coat': '🧥', 'glasses': '👓', 'hat': '🎩', 'mask': '🎭', 'masks': '🎭', 'umbrella': '☂️',
    # body, people
    'eye': '👁️', 'eyes': '👀', 'ear': '👂', 'ears': '👂', 'hand': '✋', 'hands': '🤲', 'open hands': '🤲', 'empty hands': '🤲', 'palms': '🤲', 'fist': '✊', 'heart': '❤️',
    'brain': '🧠', 'mind': '🧠', 'muscle': '💪', 'muscles': '💪', 'arm': '💪', 'bone': '🦴', 'tooth': '🦷', 'footprints': '👣', 'footsteps': '👣', 'feet': '👣', 'body': '🧍',
    'voice': '🗣️', 'people': '👥', 'crowd': None, 'guard': None, 'guards': None, 'friends': '👫', 'runner': '🏃', 'baby': '👶', 'king': None, 'boss': None, 'person': None, 'someone': None,
    'everyone': None, 'others': None, 'team': None, 'neighbor': None, 'friend': None, 'child': None, 'student': None,
    # games, arms
    'chess piece': '♟️', 'chess pawn': '♟️', 'pawn': '♟️', 'chess board': '♟️', 'chessboard': '♟️', 'chess': '♟️', 'dice': '🎲', 'puzzle': '🧩', 'puzzle piece': '🧩',
    'shield': '🛡️', 'sword': 'line:sword', 'swords': '⚔️', 'bow': None, 'arrow': None, 'gift': '🎁', 'flag': '🚩', 'thread': '🧵', 'needle': '🪡', 'pill': '💊', 'pills': '💊',
    'thermometer': 'line:thermometer', 'trash': None, 'garbage': None,
}

# An idea with a picture everybody reads the same way. Used ONLY when the line names no physical thing, and only when
# rules.yml has picture_symbols: on. Kept short on purpose; every other idea gets its words.
SYMBOLS = {'peace': '🕊️', 'goal': '🎯', 'goals': '🎯', 'idea': '💡', 'ideas': '💡', 'love': '❤️', 'justice': '⚖️', 'death': '💀',
           'victory': '🏆', 'danger': '⚠️', 'war': '⚔️', 'music': '🎵'}
# 'time' is NOT a symbol word: the first replay drew an hourglass for "every time your mind drifts" (an idiom, not the idea).

# Words with two everyday physical meanings: the picture is used only when the model's kind is one of these.
AMBIG = {'cell': {'place', 'building'}, 'bat': {'animal'}, 'mouse': {'animal'}, 'seal': {'animal'}, 'ring': {'object', 'clothing'}, 'watch': {'device', 'object', 'clothing'},
         'plane': {'vehicle'}, 'bank': {'building'}, 'rock': {'nature', 'object'}, 'stone': {'nature', 'object'}, 'plant': {'plant', 'nature'}, 'web': {'nature', 'animal', 'object'},
         'star': {'nature'}, 'stars': {'nature'}, 'wave': {'nature'}, 'waves': {'nature'}, 'train': {'vehicle'}, 'bear': {'animal'}, 'fish': {'animal', 'food'},
         'ship': {'vehicle'}, 'bill': {'object'}, 'bills': {'object'}, 'note': {'object'}, 'letter': {'object'}, 'page': {'object'}, 'paper': {'object'}, 'target': {'object'},
         'mask': {'object', 'clothing'}, 'masks': {'object', 'clothing'}, 'tower': {'building'}, 'road': {'place'}, 'bridge': {'building', 'place'}, 'hook': {'object', 'tool'},
         'trap': {'object', 'tool'}, 'scale': {'tool', 'object'}, 'scales': {'tool', 'object'}, 'balance': {'tool', 'object'}, 'saw': {'tool'}, 'spark': {'nature'}, 'sparks': {'nature'},
         'fire': {'nature'}, 'drop': {'nature'}, 'water': {'nature'}, 'wind': {'nature'}, 'storm': {'nature'}, 'mind': {'body'}, 'heart': {'body'}, 'voice': {'body', 'person'},
         'body': {'body', 'person'}, 'hand': {'body'}, 'hands': {'body'}, 'eye': {'body'}, 'eyes': {'body'}, 'world': {'place', 'nature'}, 'earth': {'place', 'nature'},
         'screen': {'device'}, 'bell': {'object', 'device'}, 'alarm': {'device', 'object'}, 'clock': {'device', 'object'}, 'key': {'object', 'tool'}, 'lock': {'object', 'tool'},
         'chain': {'object'}, 'chains': {'object'}, 'gear': {'object', 'tool'}, 'gears': {'object', 'tool'}, 'tool': {'tool', 'object'}, 'tools': {'tool', 'object'},
         'book': {'object'}, 'list': {'object'}, 'box': {'object'}, 'house': {'building'}, 'home': {'building'}, 'school': {'building'}, 'coat': {'clothing'},
         'cup': {'object', 'food'}, 'bowl': {'object', 'food'}, 'ruler': {'tool', 'object'}, 'compass': {'tool', 'object'}, 'map': {'object'}, 'flag': {'object'},
         'crown': {'object', 'clothing'}, 'shield': {'object', 'tool'}, 'gift': {'object'}, 'money': {'object'}, 'cash': {'object'}, 'coin': {'object'}, 'coins': {'object'}}

# Words that may be dropped in front of a thing's name without changing what it is ('a heavy wooden hammer' is a hammer).
ADJ = set('a an the my your his her their our this that these those one two three few some any every each own old new big small tiny little large huge massive heavy light '
          'giant tall short long wide narrow thick thin sharp dull blunt hard soft rough smooth cold hot warm cool dry wet clean dirty dusty shiny bright dim dark glowing '
          'red blue green yellow brown black white grey gray golden gold silver iron steel metal wooden wood stone glass plastic paper leather '
          'quiet loud silent busy empty full open closed broken cracked rusty trusty simple plain real true fake cheap expensive precious rare common '
          'single whole entire fresh raw wild free strong weak fierce gentle calm steep deep shallow high low round square flat solid punctured stuffed overloaded '
          'borrowed stolen lost hidden secret magic lucky favourite favorite personal private public daily morning evening tough clear fine good bad best worst '
          'first last next same other another extra spare basic mere humble proud sturdy fragile ancient modern classic '
          'granite marble oak clay copper bronze brass silk wool cotton concrete rubber tin velvet ivory crystal'.split())

SYSTEM = ('You choose what a whiteboard artist draws while each sentence of a short video is spoken. '
          'For EVERY numbered sentence return one entry. '
          '"things": the physical things that the sentence ITSELF names with a noun, most important first, at most 3: objects, tools, animals, plants, food, '
          'clothing, body parts, places, buildings or vehicles that a camera could photograph. For each give "thing" = its plain everyday name in 1 to 3 words '
          '(for example "backpack", "light switch", "chess board", "browser tabs", "magnifying glass"), "word" = the exact noun copied from the sentence that names it '
          '(one word), and "kind" = one of object, tool, furniture, device, vehicle, building, place, nature, plant, animal, food, clothing, body, person. '
          'Use an empty list when the sentence names no physical thing. NEVER list a verb, a describing word, a feeling, an idea, a quality, a rule, a plan or an amount of time: '
          '"open tabs" is about TABS, not an open lock; "leave it on the floor" names a floor, not a broom; "pick one belief" names nothing; '
          '"no neighbor can cross" names nothing; "pay off" names nothing; a deadline, a punishment, a belief or an ambition is not a thing; a person\'s name is not a thing. '
          'Never a symbol that only stands for an idea. '
          '"key": the 1 to 3 words, copied from the sentence in the same order and next to each other, that carry its point (never only a person\'s name). '
          'Also return "title_thing" and "title_word" for the video title in the same way (null when the title names no physical thing). '
          'Answer with JSON only: {"title_thing":...,"title_word":...,"lines":[{"i":1,"things":[{"thing":"...","word":"...","kind":"..."}],"key":"..."}]}')


# 2026-12-22 round 4, test build 51065809519: "kitchen table" drew nothing although a table has a drawing. A word in front
# that only says WHERE the thing stands or what it is MADE of does not change what the thing is. Any other noun in front
# still stops the search ("trash bag" is not a bag, "light switch" is not a switch).
WHERE_OR_STUFF = set("""kitchen bedroom bathroom office garden hallway living dining classroom school church street desk pocket hand
wall floor ceiling window roof front back wooden wood metal iron steel stone glass paper plastic leather brass copper silver
gold golden clay brick concrete cotton wool silk rubber cardboard marble""".split())


def things_of(entry):
    """The model's things for one line, most important first. Accepts the first shape too (one thing, word, kind on the entry)."""
    if not isinstance(entry, dict): return []
    out = [t for t in (entry.get('things') or []) if isinstance(t, dict)][:3]
    if not out and entry.get('thing') and entry.get('word'): out = [{'thing': entry.get('thing'), 'word': entry.get('word'), 'kind': entry.get('kind')}]
    return out


def _Q():
    global _QMOD
    try: return _QMOD
    except NameError: pass
    spec = importlib.util.spec_from_file_location('shelfmade_quality', HERE / 'quality.py')
    _QMOD = importlib.util.module_from_spec(spec); spec.loader.exec_module(_QMOD)
    return _QMOD


def _P():
    """pictures.py (the parked words-first path): only its small local helpers are reused here."""
    global _PMOD
    try: return _PMOD
    except NameError: pass
    spec = importlib.util.spec_from_file_location('shelfmade_pictures_old', HERE / 'pictures.py')
    _PMOD = importlib.util.module_from_spec(spec); spec.loader.exec_module(_PMOD)
    return _PMOD


_CAT = None


def catalogue():
    """thing name -> picture id ('emoji:X', 'hand:name', 'line:name'), or None for a word we know has no honest picture.
    First source wins: the hand-written table, emoji by their plain names, the line drawings by their listed names."""
    global _CAT
    if _CAT is not None: return _CAT
    cat = {}
    for k, v in CURATED.items():
        cat[k] = None if v is None else (v if v.startswith(('hand:', 'line:')) else 'emoji:' + v)
    try:
        for name, ch in json.loads((SET / 'emoji_names.json').read_text())['names'].items():
            cat.setdefault(name, 'emoji:' + ch)
    except Exception:
        pass
    try:
        for name, d in json.loads((SET / 'line_icons.json').read_text())['icons'].items():
            for t in d['things']: cat.setdefault(t, 'line:' + name)
    except Exception:
        pass
    _CAT = cat
    return cat


def drawable(pic):
    """Can the build really draw this picture? (An emoji the build's font lacks, or a missing drawing, is not a picture.)"""
    try:
        if pic.startswith('emoji:'):
            import wb_emoji
            if not wb_emoji.available(): return True     # no emoji font on this machine (a test runner): cannot check, the build will
            ic = wb_emoji.icon(pic[6:]); return bool(ic['strokes'] or ic['fills'])
        if pic.startswith('hand:'):
            import wb_icons
            return pic[5:] in wb_icons.ICONS
        if pic.startswith('line:'):
            return pic[5:] in json.loads((SET / 'line_icons.json').read_text())['icons']
    except Exception:
        return False
    return False


def _norm(s):
    s = re.sub(r"[’']s\b", '', str(s or '').lower())
    return ' '.join(re.findall(r"[a-z]+", s))


def _singular(w):
    irr = {'leaves': 'leaf', 'knives': 'knife', 'wolves': 'wolf', 'shelves': 'shelf', 'feet': 'foot', 'teeth': 'tooth', 'mice': 'mouse', 'men': 'man', 'women': 'woman', 'children': 'child', 'people': 'people'}
    if w in irr: return irr[w]
    if len(w) > 4 and w.endswith('ies'): return w[:-3] + 'y'
    if len(w) > 4 and w.endswith(('ches', 'shes', 'sses', 'xes')): return w[:-2]
    if len(w) > 3 and w.endswith('s') and not w.endswith('ss'): return w[:-1]
    return w


def lookup(thing):
    """The picture for a thing's name, by NAME only. Leading describing words may be dropped ('a heavy wooden hammer' ->
    'hammer'); a leading NOUN may not ('light switch' is not a 'switch', 'trash bag' is not a 'bag'). Returns
    (picture id, matched name) or (None, None). A name listed with no picture stops the search."""
    cat = catalogue()
    ws = _norm(thing).split()
    for a in range(len(ws)):
        if a > 0 and ws[a - 1] not in ADJ and ws[a - 1] not in WHERE_OR_STUFF: break
        ph = ' '.join(ws[a:])
        for cand in (ph, ' '.join(ws[a:-1] + [_singular(ws[-1])]) if ws[a:] else ph):
            if cand in cat:
                return (cat[cand], cand) if cat[cand] else (None, cand)
    return None, None


def _in_line(word, say):
    w = _norm(word)
    return bool(w) and w in [_norm(x) for x in re.findall(r"[A-Za-z’']+", str(say or ''))]


def _related(word, thing):
    """Does the model's thing name the SAME thing as the word it copied from the line? ('tabs' and 'browser tabs' yes;
    'floor' and 'broom' no.) Same word, same singular, or the same picture."""
    w, t = _norm(word), _norm(thing).split()
    if not w or not t: return False
    if w in t or _singular(w) in [_singular(x) for x in t]: return True
    a, _ = lookup(word); b, _ = lookup(thing)
    return bool(a) and a == b


VERB_BEFORE = set("you we they he she it i to can will must should could would may might don't doesn't didn't never always just let lets please ever not cannot can't won't".split())


FIRST_VERB_NEXT = set('your the a an my his her their our this that these those one every each all any some in on up down off out away it them him me us yourself no not never to with for from into over through'.split())


def _verby(word, say):
    """Is the word plainly used as a verb here? The model already said it is a noun; this local check only refuses the
    clear cases: the first word of the line when a command follows ('PICK the', 'LOCK your', 'CHECK in'), the first word of
    a clause, or right after a subject or helper word ('you PICK', 'can ever CROSS', 'to WATCH'). It is narrower than pictures._verb_like on purpose ('stuffed with BRICKS you refuse' is a noun)."""
    ws = [x.lower() for x in re.findall(r"[A-Za-z’']+", str(say or ''))]
    w = str(word or '').lower()
    for k, x in enumerate(ws):
        if x != w: continue
        if k == 0 and (len(ws) == 1 or ws[1] in FIRST_VERB_NEXT): return True      # 'Pick the', 'Lock your', 'Check in'; not 'Mind bends', 'People forget'
        if k > 0 and ws[k - 1] in VERB_BEFORE: return True
        if re.search(r"[,;:]\s+" + re.escape(w) + r"\b", str(say or '').lower()): return True
    return False


def choices(entry, say, used_room, abstract=()):
    """Every thing of one model entry that passes the local checks and has a picture, in the model's order:
    [(picture id, label word)]. Every check here is local and can only REFUSE."""
    out = []
    for t in things_of(entry):
        pic, word = _choose_one(t, say, used_room, abstract)
        if pic and pic not in [p_ for p_, _w in out]: out.append((pic, word))
    return out


def choose(entry, say, used_room, abstract=()):
    """One model entry -> (picture id, label word) or (None, None): the first of choices()."""
    got = choices(entry, say, used_room, abstract)
    return got[0] if got else (None, None)


def _choose_one(entry, say, used_room, abstract=()):
    word, thing, kind = entry.get('word'), entry.get('thing'), str(entry.get('kind') or '').lower()
    if not word or not thing or not _in_line(word, say): return None, None
    w = _norm(word)
    if w in abstract or _verby(w, say): return None, None
    if kind == 'person' and lookup(word)[0] is None: return None, None
    for cand in ([thing] if _related(word, thing) else []) + [word]:
        pic, name = lookup(cand)
        if not pic or not drawable(pic): continue
        allowed = AMBIG.get(_norm(name)) or AMBIG.get(w)
        if allowed and kind not in allowed: continue
        if pic in used_room: continue                          # the same picture twice in one room: not again
        return pic, w
    return None, None


def local_key(say, author=''):
    """Key words for a line the model gave none for: its last two content words when they stand together, else the last."""
    Q = _Q()
    ws = re.findall(r"[A-Za-z’'-]+", str(say or ''))
    skip = {x.lower() for x in str(author or '').split()}
    good = [k for k, w in enumerate(ws) if w.lower() not in Q.STOP and len(w) > 2 and w.lower() not in skip and not w.lower().endswith('ly')]
    if not good: return (ws[-1] if ws else '')
    k = good[-1]
    if k - 1 in good and len(ws[k - 1]) + len(ws[k]) <= 17: return ws[k - 1] + ' ' + ws[k]
    return ws[k]


# words a cut key may not end on or run through: they join two ideas ("headwinds MAKE you", "text SHOWS silence")
KEY_BREAK = set("""your my our their his her its you we they one each every make makes made show shows warn warns remain remains
drift drifts turn turns belong belongs usually ever never just away really actually right way more most than then once comes
gives lets letting feel see sees onto into without within""".split())


def _trim_key(kw, stop):
    """A key the model made too long, cut to words that stand together in it: the first run of 2 or 3 words with no small
    word between them, else the whole key when it is short, else its longest run. Never new words: only a cut."""
    stop = set(stop) | KEY_BREAK
    runs, cur = [], []
    for w in kw:
        if w.lower() in stop:
            if cur: runs.append(cur)
            cur = []
        else:
            cur.append(w)
    if cur: runs.append(cur)
    for r in runs:
        if len(r) >= 2 and len(' '.join(r[:3])) <= 24: return r[:3]
        if len(r) >= 2 and len(' '.join(r[:2])) <= 24: return r[:2]
    kw = list(kw)
    while kw and kw[-1].lower() in stop: kw.pop()
    while kw and kw[0].lower() in stop: kw.pop(0)
    if kw and len(kw) <= 4 and len(' '.join(kw)) <= 24: return kw
    return max(runs, key=lambda r: len(r[0]))[:1] if runs else []


def key_of(entry, say, author=''):
    """The words written on the board for a line with no picture: the model's key when it is really a run of words of the
    line (and not just the author's name), cut to 1 to 3 words that stand together when the model made it longer (it did on
    58 of 164 lines in replay 51059488896, 2026-12-22, and the old rule then threw the key away), else local_key()."""
    k = str((entry or {}).get('key') or '').strip(' .,!?;:"')
    orig = re.findall(r"[A-Za-z’'-]+", str(say or ''))
    low = [w.lower() for w in orig]
    kw = [w.lower() for w in re.findall(r"[A-Za-z’'-]+", k)]
    at = next((a for a in range(len(low) - len(kw) + 1) if low[a:a + len(kw)] == kw), None) if kw else None
    if at is None: return local_key(say, author)
    words = orig[at:at + len(kw)]
    stop = _Q().STOP
    if len(words) > 3 or len(' '.join(words)) > 24 or words[-1].lower() in KEY_BREAK or words[0].lower() in KEY_BREAK:
        words = _trim_key(words, stop)
    names = {x.lower() for x in str(author).split()}
    if words and not all(w.lower() in names for w in words) and any(w.lower() not in stop for w in words):
        if len(words) == 1 and ' ' in local_key(say, author): return local_key(say, author)   # two words read better than one
        return ' '.join(words)
    return local_key(say, author)


def _cap(s):
    s = str(s).strip()
    return s[:1].upper() + s[1:]


def _picture(it, pic, word, label=None, thing=None, key=None):
    it.clear()
    name = pic if pic.startswith('emoji:') else pic.split(':', 1)[1] if pic.startswith('hand:') else pic
    it.update(kind='icon', name=name, label=_cap(label or word)[:14], anchor=_norm(word).split()[0] if _norm(word) else '', _locked=True,
              _thing=str(thing or word), _key=str(key or ''))


def _words_item(it, key):
    it.clear()
    first = re.findall(r"[A-Za-z’']+", key)
    it.update(kind='text', text=_cap(key)[:24], anchor=(first[0].lower() if first else ''), color='k', _plain=True)


def _author(script):
    t = str(script.get('title') or '')
    return t.split(':', 1)[0].strip() if ':' in t else ''


def _has_number(it, say):
    if not isinstance(it, dict) or it.get('kind') != 'number': return False
    digits = re.findall(r'\d+', str(it.get('text') or ''))
    words = 'one two three four five six seven eight nine ten eleven twelve twenty thirty forty fifty hundred thousand million'.split()
    low = str(say).lower()
    return bool(digits) and (any(d in low for d in digits) or any(w in low for w in words))


def apply(script, ask=None, symbols=True):
    """Decide every item of the script. ask(system, user) -> dict is the model (None or a failure = the local rule only:
    a writer's picture stays only when the line names it by its exact name; everything else becomes the line's words)."""
    Q = _Q(); log = []; lines = []
    author = _author(script)
    rows = [(i, j, p, s) for i, p in enumerate(script.get('panels') or []) for j, s in enumerate(p.get('sentences') or [])]
    ans, by = {}, 'local rules'
    if ask and rows:
        try:
            user = 'Video title: %s\nSentences:\n%s' % (script.get('title', ''), '\n'.join('%d. %s' % (n + 1, r[3].get('say', '')) for n, r in enumerate(rows)))
            got = ask(SYSTEM, user)
            if isinstance(got, dict) and isinstance(got.get('lines'), list):
                ans = {int(e['i']): e for e in got['lines'] if isinstance(e, dict) and str(e.get('i', '')).isdigit()}
                ans['title'] = {'thing': got.get('title_thing'), 'word': got.get('title_word'), 'kind': 'object'}
                by = 'model'
        except Exception as e:
            log.append('see: no model answer (%s); local rule only' % str(e)[:100])
    used = {}                                    # room -> pictures drawn in it
    video = set()                                # 2026-12-23 (test build 51070117501 short2: the anchor was drawn in three rooms of one Short): a picture is drawn once per video; a later line naming the same thing gets its next honest picture or its words
    drawn = 0
    for n, (i, j, p, s) in enumerate(rows):
        say = str(s.get('say') or ''); it = s.get('item')
        if not isinstance(it, dict): it = {}; s['item'] = it
        room = used.setdefault(i, set())
        e = ans.get(n + 1)
        rec = {'room': i + 1, 'line': say[:80]}
        if _has_number(it, say) and n > 0:              # the first line always gets a real picture, never a number box
            it['_locked'] = True; rec['draws'] = 'number ' + str(it.get('text')); lines.append(rec); continue
        pic, word = (None, None)
        if e is not None:
            pic, word = choose(e, say, room | video, Q.ABSTRACT)
        elif by != 'model':
            pic, word = _writer_named(it, say, room | video)
        if not pic and symbols:
            pic, word = _symbol(say, room | video)
        if not pic and n == 0:
            pic, word, lab = _opening(script, ans.get('title'), author)
            if pic:
                _picture(it, pic, word or 'book', lab, thing=('an open book' if pic == 'emoji:📖' else word), key=key_of(e, say, author)); room.add(pic); drawn += 1
                video.add(pic); rec['draws'] = pic + ' (opening: ' + str(lab) + ')'; lines.append(rec); continue
        if pic:
            _thing = next((t.get('thing') for t in things_of(e) if _norm(t.get('word')) == word), None)
            _picture(it, pic, word, thing=_thing or word, key=key_of(e, say, author)); room.add(pic); video.add(pic); drawn += 1
            if e is not None:   # the line's other honest pictures, for the frame judge: a dropped picture becomes the next one, not words
                it['_alts'] = [[p_, w_] for p_, w_ in choices(e, say, (room | video) - {pic}, Q.ABSTRACT) if p_ != pic]
            rec['draws'] = pic + ' "' + word + '"'
        else:
            key = key_of(e, say, author)
            # 2026-12-22, test build 51062118564 short2: the words "Metal wheel" were written right beside the picture of
            # the wheel. Words never repeat a thing already drawn in the room: the line's other words are written instead.
            _seen = {_singular(str(x.get('item', {}).get('anchor') or '')) for x in (p.get('sentences') or [])[:j]
                     if isinstance(x.get('item'), dict) and x['item'].get('kind') == 'icon'} - {''}
            if _seen & {_singular(w) for w in _norm(key).split()}:
                _alt = local_key(' '.join(w for w in re.findall(r"[A-Za-z’'-]+", say) if _singular(_norm(w)) not in _seen), author)
                if _alt and not (_seen & {_singular(w) for w in _norm(_alt).split()}): key = _alt
            _words_item(it, key); rec['draws'] = 'words "' + key + '"'
            if things_of(e): rec['no_picture_for'] = ', '.join(str(t.get('thing'))[:24] for t in things_of(e))
        lines.append(rec)
    q = script.setdefault('quality', {})
    q['pictures'] = {'mode': 'meaning', 'by': by, 'pictures': drawn, 'words': len(rows) - drawn, 'lines': lines, 'log': log,
                     'sticky_notes': 0}
    return script


def _writer_named(it, say, room):
    """No model: the writer's own picture stays only when the line names it by its exact catalogue name, as a noun."""
    if not isinstance(it, dict) or it.get('kind') != 'icon': return None, None
    name = str(it.get('name') or '')
    mine = name if name.startswith('emoji:') else 'hand:' + name
    for w in re.findall(r"[A-Za-z’']+", say):
        pic, nm = lookup(w)
        if pic and (pic == mine or pic.replace('\ufe0f', '') == mine.replace('\ufe0f', '')) and not _P()._verb_like(w.lower(), say) and not _verby(w.lower(), say) and _norm(nm) not in AMBIG and drawable(pic) and pic not in room:
            return pic, w.lower()
    return None, None


def _symbol(say, room):
    for w in re.findall(r"[A-Za-z]+", say):
        ch = SYMBOLS.get(w.lower())
        if ch and ('emoji:' + ch) not in room and not _verby(w.lower(), say) and drawable('emoji:' + ch):
            return 'emoji:' + ch, w.lower()
    return None, None


def _opening(script, title_entry, author):
    """The first picture of the Short is always a real picture: the title's own thing, else the author's book."""
    t = str(script.get('title') or '')
    if isinstance(title_entry, dict) and title_entry.get('word') and title_entry.get('thing') and _in_line(title_entry['word'], t):
        w = _norm(title_entry['word'])
        for cand in ([title_entry['thing']] if _related(title_entry['word'], title_entry['thing']) else []) + [title_entry['word']]:
            pic, name = lookup(cand)
            if pic and drawable(pic) and _norm(name) not in AMBIG and w not in AMBIG:
                return pic, w, w
    if author and drawable('emoji:📖'):
        return 'emoji:📖', 'book', author.split()[-1]
    return None, None, None



# ---------------------------------------------------------------------------------------------------------------------
# COVERAGE (2026-12-22 7:26 AM CT, round 4). "No picture beats a wrong one" is right for one line, but test build
# 51065809519 short1 (James) showed the other side: 9 of its 12 lines named nothing the set can draw (a dark room, a
# heater, a quiet song, background noise) and the board was mostly words. Zero wrong pictures and still not a whiteboard
# video. So two things, both before the voice is made:
#   menu()    the writer is shown names the set CAN draw and asked to explain through them (wb_writer.py).
#   repair()  a room with fewer pictures than its floor gets its words-only lines rewritten ONCE by the writer, each
#             around one object from the menu. A rewrite is used only when the local checks then really find the
#             picture; otherwise the line stays exactly as it was. The first and the last sentence are never rewritten
#             (the hook and the closing loop have their own checks).

MENU_SKIP = set("""book person people man woman boy girl baby child hand hands face eye eyes foot feet leg arm nose mouth ear tooth
skull bone coffin gun pistol knife bomb cigarette syringe pill pills toilet poo zzz friends gust ears fist palms dollar runner
notification muscle wings swords die tabs browser grave prison""".split())


def menu(n=110, seed='', used=()):
    """Up to n one-word names of ordinary things the set can draw, one name per picture. Only names a person chose: the
    hand-written table, the hand drawings and the line drawings that were looked at on the contact sheet. The raw emoji
    names are left out of the menu (the first list held "bald", "foggy", "gust", "khanda"); they still work in lookup().
    The same seed gives the same list (a build can be replayed); different Shorts get different lists."""
    import hashlib, random
    cat = catalogue(); used = set(used)
    names, seen = [], set()
    for name, pic in cat.items():
        if not pic or ' ' in name or len(name) < 3 or name in MENU_SKIP or name in AMBIG or pic in used or pic in seen: continue
        if name in SYMBOLS or not name.isalpha() or not drawable(pic): continue
        if not (name in CURATED or pic.startswith(('hand:', 'line:'))): continue
        seen.add(pic); names.append(name)
    rnd = random.Random(int(hashlib.sha256(str(seed).encode()).hexdigest()[:12], 16))
    rnd.shuffle(names)
    return sorted(names[:n])


def floor_for(lines_in_room):
    """Pictures a room needs: 3 of 4 (and of 5), 2 of 3, 1 of 2. A number box counts as a picture."""
    return 3 if lines_in_room >= 4 else max(1, lines_in_room - 1)


REWRITE_SYSTEM = ('You rewrite single sentences of a short whiteboard video so that an artist can draw each one. '
                  'Keep what the sentence says and its place in the argument, keep the tone of the sentences around it, and keep it 8 to 12 words. '
                  'Each rewritten sentence must NAME exactly one object from the list you are given, with that exact word, as a real physical object '
                  'the idea is shown through (not "craving creates pain" but "craving is a cup with a hole in it"). '
                  'Use a different object for each sentence, and never an object another sentence of the video already names. '
                  # 2026-12-23, test build 51449038318: 4 of 5 second tries were the old sentence with the object stuck on its end.
                  'Write a NEW sentence: do not keep the old wording and add the object at the end '
                  '(old "Treat every person with deep respect and care." must NOT become "Treat every person with deep respect using a shovel."; '
                  'good: "Respect is a warm blanket you hand to every person."). Put the object in the first half of the sentence. '
                  'No numbers, no new facts, no new people, no question marks. '
                  'Answer with JSON only: {"lines":[{"i":<sentence number>,"say":"<the new sentence>","word":"<the object word, copied from the list>"}]}')


def _noun_use(word, say):
    """Stricter than _verby, for a REWRITTEN line only: the object word must stand as a noun, that is right after an
    article, a possessive, a number word or a describing word ("a single candle", "your phone", "an open window"), or be
    a plural. "hammer out what you feel" has the word but not the object (found by the first test of repair)."""
    ws = [_norm(x) for x in re.findall(r"[A-Za-z’']+", str(say or ''))]
    for k, w in enumerate(ws):
        if w != word: continue
        if k > 0 and ws[k - 1] in ADJ: return True
        if _singular(w) != w: return True
    return False


def _tacked(old, say, word):
    """True when the rewrite is the old sentence with an object stuck on its end. Test build 51070117501, 2026-12-23:
    "Treat every single person with deep respect and care." came back as "Treat every single person with deep respect
    using a shovel." It passed every check and was SPOKEN. A rewrite must rebuild the sentence around the object."""
    a = [_norm(x) for x in re.findall(r"[A-Za-z’']+", str(old or ''))]
    b = [_norm(x) for x in re.findall(r"[A-Za-z’']+", str(say or ''))]
    k = 0
    while k < min(len(a), len(b)) and a[k] == b[k]: k += 1
    return bool(a and k >= max(4, round(0.6 * len(a))) and word in b[-3:])


SENSE_SYSTEM = ('You check rewritten sentences of a short whiteboard video before a voice reads them aloud. For each sentence decide: would an '
                'ordinary listener hear it as a natural, sensible sentence, and is the named object a fitting everyday picture of the idea '
                '(a cup with a hole for craving: yes; "treat people with respect using a shovel": no, the object has nothing to do with it)? '
                'Be strict: when in doubt answer false. Answer with JSON only: {"lines":[{"i":<sentence number>,"ok":true or false}]}')


def _is_picture(it):
    return isinstance(it, dict) and not it.get('_plain')


def repair(script, ask=None, seed=''):
    """Rewrite words-only lines of rooms under their picture floor (see the note above). ask(system, user) -> dict.
    Changes nothing when ask is None, fails, or no rewrite passes the checks. Reports in quality.pictures.coverage."""
    panels = script.get('panels') or []
    rows = [(i, j, p, s) for i, p in enumerate(panels) for j, s in enumerate(p.get('sentences') or [])]
    q = script.setdefault('quality', {}).setdefault('pictures', {})
    rep = {'floors': [], 'asked': [], 'rewritten': [], 'refused': []}
    q['coverage'] = rep
    if not rows: return script
    last = len(rows) - 1
    want = []
    for i, p in enumerate(panels):
        sents = p.get('sentences') or []
        have = sum(1 for s in sents if _is_picture(s.get('item')))
        need = floor_for(len(sents))
        rep['floors'].append({'room': i + 1, 'pictures': have, 'floor': need})
        if have >= need: continue
        cand = [n for n, (ri, _j, _p, s) in enumerate(rows) if ri == i and not _is_picture(s.get('item')) and n not in (0, last)]
        want += cand[:need - have]
    if not want or not ask: return script
    used_pics = set()
    used_words = set()
    for (_i, _j, _p, s) in rows:
        it = s.get('item') or {}
        if it.get('kind') == 'icon':
            nm = str(it.get('name') or '')
            used_pics.add(nm if nm.startswith('emoji:') else nm if nm.startswith('line:') else 'hand:' + nm)
        used_words |= {_singular(w) for w in _norm(s.get('say')).split()}
    names = [m for m in menu(110, seed or script.get('title', ''), used_pics) if _singular(m) not in used_words]
    user = ('Video title: %s\nAll sentences, for context:\n%s\n\nRewrite ONLY these sentence numbers: %s\nObjects you may use: %s'
            % (script.get('title', ''), '\n'.join('%d. %s' % (n + 1, r[3].get('say', '')) for n, r in enumerate(rows)),
               ', '.join(str(n + 1) for n in want), ', '.join(names)))
    rep['asked'] = [n + 1 for n in want]
    try:
        got = ask(REWRITE_SYSTEM, user)
        new = {int(e['i']): e for e in (got or {}).get('lines', []) if isinstance(e, dict) and str(e.get('i', '')).isdigit()}
    except Exception as e:
        rep['refused'].append('no answer: ' + str(e)[:80]); return script
    Q = _Q()
    taken = set(used_pics)

    def check(n, e):
        """(say, word, pic, name) when the rewrite passes every local check, else the reason as a string."""
        old = str(rows[n][3].get('say') or '')
        say, word = ' '.join(str(e.get('say') or '').split()), _norm(e.get('word'))
        nw = len(re.findall(r"[A-Za-z’'-]+", say))
        if not (6 <= nw <= 14): return 'length %d words' % nw
        if re.search(r'\d', say) or '?' in say: return 'a number or a question'
        if not word or not _in_line(word, say): return 'the object word is not in the sentence'
        if word in Q.ABSTRACT or _verby(word, say) or not _noun_use(word, say): return 'the word is used as a verb or names an idea'
        if _tacked(old, say, word): return 'the object was stuck on the end of the old sentence'
        pic, name = lookup(word)
        if not pic or not drawable(pic): return 'no picture for "%s"' % word
        if _norm(name) in AMBIG or word in AMBIG: return '"%s" has two meanings' % word
        if pic in taken: return 'picture already used in this video'
        return say, word, pic, name

    # 2026-12-23: round one, then ONE more ask for the lines whose rewrite was refused, with the reason (build 51070117501:
    # 5 of 7 rewrites used words outside the list and the room stayed at 0 pictures).
    good, why1 = {}, {}
    for n in want:
        e = new.get(n + 1)
        r = check(n, e) if e else 'no rewrite'
        if isinstance(r, tuple) and r[2] not in {g[2] for g in good.values()}: good[n] = r
        else: why1[n] = r if isinstance(r, str) else 'picture already used in this video'
    if why1:
        try:
            left = [m for m in names if m not in {g[1] for g in good.values()}]
            user2 = (user.split('\n\nRewrite ONLY')[0] + '\n\nRewrite ONLY these sentence numbers again. Your first try was refused:\n'
                     + '\n'.join('%d: %s' % (n + 1, w) for n, w in sorted(why1.items()))
                     + '\nUse ONLY a word from this list, exactly as written, and build the whole sentence around it: ' + ', '.join(left))
            got2 = ask(REWRITE_SYSTEM, user2)
            for e in (got2 or {}).get('lines', []):
                if not (isinstance(e, dict) and str(e.get('i', '')).isdigit()): continue
                n = int(e['i']) - 1
                if n not in why1: continue
                r = check(n, e)
                if isinstance(r, str): rep.setdefault('refused_text', []).append('%d: %s' % (n + 1, ' '.join(str(e.get('say') or '').split())[:90]))
                if isinstance(r, tuple) and r[2] not in {g[2] for g in good.values()}:
                    good[n] = r; why1.pop(n)
                elif isinstance(r, str): why1[n] = r + ' (second try)'
        except Exception as e:
            rep.setdefault('log', []).append('second try: no answer (%s)' % str(e)[:60])
    for n, w in sorted(why1.items()): rep['refused'].append('%d: %s' % (n + 1, w))
    # the sense check: a second pair of eyes that can only REFUSE. No answer = no rewrite is used (the lines stay as written).
    if good:
        try:
            ans = ask(SENSE_SYSTEM, '\n'.join('%d. %s  (object: %s)' % (n + 1, g[0], g[1]) for n, g in sorted(good.items())))
            okd = {int(e['i']) - 1 for e in (ans or {}).get('lines', []) if isinstance(e, dict) and str(e.get('i', '')).isdigit() and e.get('ok') is True}
        except Exception as e:
            okd = set(); rep.setdefault('log', []).append('sense check: no answer (%s); no rewrite used' % str(e)[:60])
        for n in sorted(set(good) - okd):
            rep['refused'].append('%d: the sense check said no: "%s"' % (n + 1, good[n][0][:70])); good.pop(n)
    for n in want:
        if n not in good: continue
        i, j, p, s = rows[n]
        old = str(s.get('say') or '')
        say, word, pic, name = good[n]
        if say[-1:] not in '.!': say += '.'
        s['say_before_pictures'] = old
        s['say'] = say
        it = s.get('item')
        if not isinstance(it, dict): it = {}; s['item'] = it
        _picture(it, pic, word, thing=name, key='')
        taken.add(pic)
        rep['rewritten'].append({'line': n + 1, 'room': i + 1, 'was': old, 'now': say, 'draws': pic + ' "' + word + '"'})
    q['pictures'] = sum(1 for r in rows if _is_picture(r[3].get('item')))
    q['words'] = len(rows) - q['pictures']
    rep['after'] = [{'room': i + 1, 'pictures': sum(1 for s in (p.get('sentences') or []) if _is_picture(s.get('item'))),
                     'floor': floor_for(len(p.get('sentences') or []))} for i, p in enumerate(panels)]
    return script

