"""One-canvas whiteboard renderer (ShelfMade long videos): ONE white canvas, a pen hand draws items on the spoken
word, items stay, and the camera pulls back after each panel so the next idea has room. Free: numpy + OpenCV + Pillow + ffmpeg.

Spec (JSON-able dict):
 {'duration': 120.0,
  'panels': [{'title': 'German Army', 'tag': '1942',
              'items': [{'t': 1.0, 'kind': 'icon', 'name': 'tank', 'label': '100'},
                        {'t': 4.0, 'kind': 'text', 'text': 'Stalingrad', 'color': 'r'},
                        {'t': 7.0, 'kind': 'number', 'text': '$10'},
                        {'t': 9.0, 'kind': 'arrow', 'frm': 0, 'to': 1},
                        {'t': 11.0, 'kind': 'cross', 'target': 0}]}]}
 Items fill slots 0..5 of a panel (3 columns x 2 rows) in order; arrow/cross refer to earlier slot numbers.
"""
import math, re, subprocess, sys, json
try:
    import numpy as np, cv2
except ModuleNotFoundError:
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "numpy", "opencv-python"])
    import numpy as np, cv2
import numpy as np, cv2
from PIL import Image, ImageDraw
from wb_icons import ICONS, LT, circ

W, H, FPS = 1280, 720, 30
COLS = 3
INK = {'k': (35, 35, 40), 'r': (45, 45, 210), 'g': (80, 160, 60), 'b': (200, 120, 50), 'y': (30, 190, 240), 'o': (40, 130, 235)}  # BGR
FONT = cv2.FONT_HERSHEY_SCRIPT_SIMPLEX
SLOTS_PER_PANEL = 6
SC = 3                    # slot columns inside a panel
GEOM = (80, 150, 373, 270, 186, 105)   # x0, y0, cell w, cell h, centre dx, centre dy
MAXW, AM, TITLE_SCALE, HS = 360, (125, 110), 2.2, 0.5
OUT = (1280, 720)         # final video size
BRAND, INTRO, END = 'ShelfMade', 2.0, 2.4   # name written by the pen at the start, small corner mark all video, subscribe card at the end
VERT = False
# HOOK OPEN (owner 2026-12-14, first-second rule; switch WB_HOOK_OPEN=1, Shorts only): no title card. Frame 1 is the first drawing
# already being drawn, the camera close on it (big and clear) and following the pencil; the brand stays a corner mark;
# no subscribe card: the last second flies back to the opening framing, so the video loops.
HOOK = False
HOOK_INTRO, HOOK_END, HOOK_ZOOM = 0.0, 1.2, 0.9
HOOK_OPEN_ZOOM = 0.6   # frame 1: close on the first picture (it fills about half the screen width)
# STRONG OPEN (2026-12-20, ShelfMade road plan row 13; switch spec['strong_open'], set by wb_build for hook-open Shorts):
# frame 1 shows the first picture FINISHED and coloured, and the first sentence (the claim) in big words that light up as
# they are spoken. Why: the First Viewer (first 3 seconds, score 0-10) gave 2 to 4 of 10 to six Shorts on 2026-12-20, all
# for one reason: a nearly empty canvas with a pencil slowly drawing an outline and no words on screen.
# The words are a headline for the first sentence only, not running subtitles (creative Shorts still have none).
STRONG_PRE = 3.2   # seconds of drawing done before frame 1
STRONG_MOVE = 3.0  # seconds of strong-open motion (pop + push-in), see _strong_move
ROOM_ACC = []   # per panel accent colour (BGR): every room has its own colour
DOORS = True    # panels are rooms; a door at the end of each room opens into the next one
# CREATIVE (owner 2026-12-14 test, switch WB_CREATIVE=1, only together with HOOK): pictures come alive, ink splats, a moving
# camera, page-flip / pencil-path / dive scene changes instead of the door walk, Pip the doodle buddy. See wb_creative.py.
CREATIVE = False
# creative final (owner 2026-12-14): pictures zig-zag down the whole room so no corner is dead; Pip stands bottom right
CR_COUNT = {}   # panel -> number of pictures (creative layout)
CR_SLOTS = ((190, 320), (530, 450), (190, 690), (530, 765), (190, 1045))   # round 2: left column of 3, right column of 2; Pip keeps the bottom-right corner, no item overlaps him
# round 2 (2026-12-14): concrete ICON names are drawn from full-colour emoji (richer pictures), and a repeated picture gets an alternate
CR_EMOJI = {'alarm': '⏰', 'bag': '👜', 'book': '📖📚', 'boss': '👔', 'brain': '🧠💭',
            'building': '🏢', 'bulb': '💡🔦', 'calendar': '📅', 'car': '🚗', 'cart': '🛒', 'clock': '🕰⏱',
            'cloud': '☁🌥', 'coin': '🪙💲', 'coins': '💰', 'fire': '🔥🕯🧨', 'gear': '⚙', 'heart': '❤💖',
            'hospital': '🏥', 'hourglass': '⏳', 'house': '🏠🏡', 'jar': '🫙', 'key': '🔑🗝', 'lock': '🔒🔐',
            'megaphone': '📣', 'money': '💵💸', 'mouse': '🐭', 'people': '👥', 'person': '🧍🙋', 'phone': '📱☎',
            'plant': '🌱🌳', 'scale': '⚖', 'shield': '🛡', 'skull': '💀', 'snow': '❄', 'storm': '⛈🌩', 'sun': '☀🌅',
            'tank': '🛢', 'target': '🎯🏹', 'umbrella': '☂', 'wallet': '👛'}
CR_EMOJI_ALT = {"🚪": ["🚪", "🏛", "🔓"], "🗳": ["🗳", "📜"], "🔑": ["🔑", "🗝", "🔐", "📦"], "🌱": ["🌱", "🌿", "🌳", "🪴"], "💡": ["💡", "🔦", "✨"], "💰": ["💰", "💵", "🪙"], "⏰": ["⏰", "⏱", "⌛"], "📈": ["📈", "🚀"], "⚖": ["⚖", "🏛"], "🛡": ["🛡", "🏰"], "👷": ["👷", "🧑‍🔧"], "🏭": ["🏭", "🏗"], "❤": ["❤", "💖"], "🧠": ["🧠", "💭"], "🔥": ["🔥", "🕯"], "📚": ["📚", "📖"], "🏠": ["🏠", "🏡"], "🚗": ["🚗", "🚙"], "🌪": ["🌪", "🌀"], "🔍": ["🔍", "🔎"], "✍": ["✍", "🖊"], "🎯": ["🎯", "🏹"], "☀": ["☀", "🌅"], "👤": ["👤", "🧍"], "💼": ["💼", "👔"], "🌧": ["🌧", "☔"], "🏆": ["🏆", "🥇"], "⚠": ["⚠", "🚧"], "📱": ["📱", "☎"], "🕰": ["🕰", "⏳"], "👥": ["👥", "👪"], "💵": ["💵", "💸"], "📜": ["📜", "📄"], "🏛": ["🏛", "🏰"], "🧭": ["🧭", "🗺", "⭐", "🔭"], "👟": ["👟", "👣"], "⚙": ["⚙", "🔧"], "🌍": ["🌍", "🗺"], "🌿": ["🌿", "🍃"], "🍃": ["🍃", "🌿"], "📓": ["📓", "📒"], "📖": ["📖", "📚", "📓"], "⏱": ["⏱", "⌛"], "🌳": ["🌳", "🌲"], "🚀": ["🚀", "✈"], "🧑": ["🧑", "🙋"], "👨": ["👨", "🧔"], "👩": ["👩", "🙋"]}   # a repeated emoji gets a related one (round 3)


# final (owner review 2026-12-14): a label must name what is drawn. The free writer sometimes put "Compass" under a
# target, and a swapped alternate kept the old word ("Compass" under a map, "Pen" under a page). Now a label is kept
# only when it matches the picture (or is a number, an amount or a person's name under a person); otherwise the
# picture's own short name is used.
CR_SHORT = {'🎯': 'Target', '🏹': 'Bow', '🗺': 'Map', '📄': 'Page', '📜': 'Scroll', '🪙': 'Coin', '🧭': 'Compass', '🔭': 'Telescope',
            '⭐': 'Star', '🖊': 'Pen', '✍': 'Writing', '💸': 'Money', '💵': 'Money', '💰': 'Coins', '🌳': 'Tree', '🌲': 'Tree',
            '🪴': 'Plant', '🌱': 'Seed', '🌿': 'Herb', '🍃': 'Leaves', '📓': 'Notebook', '📒': 'Ledger', '📖': 'Book', '📚': 'Books',
            '⌛': 'Hourglass', '⏳': 'Hourglass', '⏱': 'Stopwatch', '⏰': 'Alarm', '🕰': 'Clock', '🔦': 'Torch', '💡': 'Idea',
            '✨': 'Spark', '🏰': 'Castle', '🏛': 'Hall', '🥇': 'Medal', '🏆': 'Trophy', '🚧': 'Roadblock', '⚠': 'Warning',
            '☎': 'Phone', '📱': 'Phone', '👪': 'Family', '👥': 'People', '🔐': 'Lock', '🔒': 'Lock', '🔓': 'Unlocked', '📦': 'Box',
            '🗝': 'Key', '🔑': 'Key', '🚪': 'Door', '👛': 'Wallet', '👜': 'Bag', '⚙': 'Gear', '🔧': 'Wrench', '🚀': 'Rocket',
            '✈': 'Plane', '📅': 'Planner', '🛡': 'Shield', '⚖': 'Scale', '🧠': 'Brain', '💭': 'Thought', '❤': 'Heart', '💖': 'Heart',
            '🔥': 'Fire', '🕯': 'Candle', '🏠': 'Home', '🏡': 'Home', '🚗': 'Car', '🚙': 'Car', '🔍': 'Search', '🔎': 'Search',
            '☀': 'Sun', '🌅': 'Sunrise', '💼': 'Work', '👔': 'Boss', '🌧': 'Rain', '☔': 'Rain', '📈': 'Growth', '🌍': 'World',
            '👟': 'Shoe', '👣': 'Steps', '🗳': 'Vote', '🏭': 'Factory', '🏗': 'Building', '🌪': 'Storm', '🌀': 'Storm'}
CR_SYN = {'target': 'goal aim focus', 'map': 'route plan way path direction', 'compass': 'direction north way', 'page': 'paper note letter',
          'scroll': 'law rule paper', 'coin': 'coins money cash', 'coins': 'coin money cash savings', 'money': 'cash pay income dollar',
          'seed': 'start sprout grow', 'plant': 'grow growth tree', 'tree': 'growth grow', 'book': 'read reading story', 'books': 'book read',
          'planner': 'calendar date day plan schedule', 'lock': 'safe secure locked', 'key': 'unlock access secret', 'gear': 'engine work machine',
          'rocket': 'launch growth fast', 'wallet': 'money purse', 'brain': 'mind think', 'heart': 'love care', 'idea': 'bulb light',
          'medal': 'win award', 'trophy': 'win award', 'clock': 'time', 'alarm': 'time clock', 'hourglass': 'time', 'stopwatch': 'time speed'}


def cr_label(label, ch, orig=''):
    import re, unicodedata
    label = str(label or '').strip()
    if label[:1].islower(): label = label[0].upper() + label[1:]   # one look for every label ('tractor' -> 'Tractor')
    ch = (ch or '').replace('\ufe0f', '')
    if not ch:   # a built-in drawing (bridge, arrow...): never leave it without a label
        return label or str(orig or '').replace('emoji:', '').replace('_', ' ').strip().title()
    try:
        uname = unicodedata.name(ch[0])
    except ValueError:
        uname = ''
    short = CR_SHORT.get(ch) or (uname.split()[-1].title() if uname else label)
    if not label:
        return short
    if re.search(r'[0-9$%]', label):
        return label
    if set(uname.split()) & {'PERSON', 'MAN', 'WOMAN', 'FACE', 'BOY', 'GIRL', 'STANDING', 'RAISING', 'BEARD', 'ADULT', 'CHILD'} and label[:1].isupper():
        return label   # a person's name under a person
    words = set(uname.lower().split()) | set(short.lower().split()) | set(CR_SYN.get(short.lower(), '').split()) | set(str(orig).lower().split())
    toks = re.findall(r'[a-z]+', label.lower())
    if any(w in words or w.rstrip('s') in words or (w + 's') in words for w in toks):
        return label
    # round 8: an idea word ("Pause", "Instinct", "Goal") stays; only a label that names a DIFFERENT object is replaced
    objects = {v.lower() for v in CR_SHORT.values()} | set(CR_EMOJI) | {'pen', 'pencil', 'compass', 'map', 'clock', 'phone', 'book', 'key', 'lock', 'coin'}
    if any(w in objects or w.rstrip('s') in objects for w in toks):
        return short
    return label


ICON_S = 1.9   # icon drawing scale (an icon is 100 units wide)


def configure(vertical=False, max_items=6, hook=None, creative=None):
    """vertical=True: portrait Short (world cells 720x1280, 2x3 slots, output 1080x1920).
    2026-12-10 visual upgrade: a Short whose panels hold 3 items or fewer gets ONE big column (icons about 40% larger),
    so the phone screen is filled instead of leaving the bottom third empty."""
    global W, H, SC, GEOM, MAXW, AM, TITLE_SCALE, HS, OUT, VERT, ICON_S, HOOK, INTRO, END, CREATIVE, DOORS
    VERT = bool(vertical); ICON_S = 1.9
    if hook is not None:
        HOOK = bool(hook) and VERT
        INTRO, END = (HOOK_INTRO, HOOK_END) if HOOK else (2.0, 2.4)
    if creative is not None:
        CREATIVE = bool(creative) and HOOK; DOORS = not CREATIVE
    if vertical and max_items <= 3:
        W, H, SC, GEOM, MAXW, AM, TITLE_SCALE, HS, OUT = 720, 1280, 1, (40, 150, 640, 330, 320, 150), 560, (92, 150), 1.5, 0.42, (1080, 1920)
        ICON_S = 2.6
    elif vertical:
        W, H, SC, GEOM, MAXW, AM, TITLE_SCALE, HS, OUT = 720, 1280, 2, (40, 140, 320, 340, 160, 130), 290, (92, 110), 1.5, 0.42, (1080, 1920)
    else:
        W, H, SC, GEOM, MAXW, AM, TITLE_SCALE, HS, OUT = 1280, 720, 3, (80, 150, 373, 270, 186, 105), 360, (125, 110), 2.2, 0.5, (1280, 720)
    if HOOK and VERT and SC == 2:   # hook test: a 2x2 room uses the full height (taller rows, icons about 25% bigger)
        GEOM, ICON_S = (40, 130, 320, 370, 160, 165), 2.35
    if CREATIVE and VERT: ICON_S = 2.5   # creative final: zig-zag layout over the whole room (CR_SLOTS)


def smooth(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)


def seg_len(pts):
    return sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))


# round 10 (2026-12-14): in the creative look a bare word becomes a picture when one fits ("action" was a lone word in an
# empty room). Words with no picture are drawn as a sticky note card instead of plain text.
CR_WORD_EMOJI = {
    'action': '🏃', 'act': '🏃', 'move': '🏃', 'run': '🏃', 'seed': '🌱', 'grow': '🌱', 'growth': '📈', 'idea': '💡', 'ideas': '💡',
    'think': '🤔', 'thought': '💭', 'thoughts': '💭', 'mind': '🧠', 'brain': '🧠', 'time': '⏰', 'clock': '⏰', 'money': '💰',
    'cash': '💵', 'wealth': '💰', 'rich': '💰', 'fear': '😨', 'afraid': '😨', 'anger': '😠', 'angry': '😠', 'calm': '😌',
    'happy': '😊', 'joy': '😊', 'sad': '😢', 'trust': '🤝', 'deal': '🤝', 'friend': '👫', 'friends': '👫', 'team': '👥',
    'power': '⚡', 'energy': '⚡', 'goal': '🎯', 'goals': '🎯', 'target': '🎯', 'focus': '🔍', 'search': '🔍', 'habit': '🔁',
    'habits': '🔁', 'repeat': '🔁', 'risk': '🎲', 'chance': '🎲', 'luck': '🍀', 'love': '❤', 'heart': '❤', 'work': '💼',
    'job': '💼', 'career': '💼', 'success': '🏆', 'win': '🏆', 'winner': '🏆', 'victory': '🏆', 'fail': '💥', 'failure': '💥',
    'mistake': '❌', 'learn': '📚', 'study': '📚', 'book': '📖', 'books': '📚', 'read': '📖', 'change': '🔄', 'voice': '🗣',
    'speak': '🗣', 'talk': '💬', 'words': '💬', 'home': '🏠', 'house': '🏠', 'world': '🌍', 'earth': '🌍', 'truth': '✅',
    'true': '✅', 'lie': '🤥', 'lies': '🤥', 'path': '🛤', 'road': '🛣', 'journey': '🧭', 'door': '🚪', 'key': '🔑',
    'secret': '🤫', 'light': '💡', 'dark': '🌑', 'night': '🌙', 'sleep': '😴', 'rest': '😴', 'pause': '⏸', 'stop': '🛑',
    'start': '🚀', 'launch': '🚀', 'build': '🧱', 'self': '🪞', 'yourself': '🪞', 'mirror': '🪞', 'nature': '🌳', 'tree': '🌳',
    'storm': '⛈', 'rain': '🌧', 'sun': '☀', 'fire': '🔥', 'water': '💧', 'mountain': '⛰', 'climb': '🧗', 'war': '⚔',
    'fight': '🥊', 'peace': '🕊', 'freedom': '🕊', 'free': '🕊', 'law': '⚖', 'justice': '⚖', 'rule': '📜', 'rules': '📜',
    'plan': '📋', 'list': '📋', 'phone': '📱', 'social': '📱', 'music': '🎵', 'art': '🎨', 'create': '🎨', 'gift': '🎁',
    'food': '🍎', 'eat': '🍎', 'health': '💪', 'strong': '💪', 'strength': '💪', 'courage': '🦁', 'brave': '🦁', 'king': '👑',
    'leader': '👑', 'crown': '👑', 'god': '✨', 'soul': '✨', 'spirit': '✨', 'magic': '✨', 'star': '⭐', 'dream': '💭',
    'dreams': '💭', 'question': '❓', 'why': '❓', 'answer': '❗', 'warning': '⚠', 'danger': '⚠', 'trap': '🪤', 'lock': '🔒',
    'safe': '🔒', 'open': '🔓', 'mail': '✉', 'letter': '✉', 'write': '✍', 'pen': '🖊', 'news': '📰', 'city': '🏙', 'ship': '🚢',
    'boat': '⛵', 'car': '🚗', 'train': '🚆', 'plane': '✈', 'fly': '✈', 'bird': '🐦', 'dog': '🐕', 'cat': '🐈', 'wolf': '🐺',
    'fox': '🦊', 'snake': '🐍', 'crowd': '👥', 'people': '👥', 'alone': '🧍', 'solitude': '🧍', 'family': '👪', 'child': '🧒',
    'children': '🧒', 'body': '🧍', 'eye': '👁', 'eyes': '👀', 'ear': '👂', 'listen': '👂', 'hand': '✋', 'help': '🆘',
    'gold': '🥇', 'prize': '🏅', 'medal': '🏅', 'school': '🏫', 'teacher': '🧑‍🏫', 'science': '🔬', 'nothing': '⭕',
    'zero': '0️⃣', 'balance': '⚖', 'weight': '🏋', 'patience': '⏳', 'wait': '⏳', 'future': '🔮', 'past': '📜', 'history': '📜',
    'memory': '🧠', 'remember': '🧠', 'forget': '🌫', 'silence': '🤫', 'quiet': '🤫', 'noise': '📢', 'loud': '📢', 'shout': '📢',
}


def cr_word_emoji(word):
    """A picture for a lone word in the creative look, or '' when none fits or it cannot be drawn."""
    w = re.sub(r'[^a-z]', '', str(word or '').lower())
    ch = CR_WORD_EMOJI.get(w) or (CR_WORD_EMOJI.get(w[:-1]) if w.endswith('s') else None) or ''
    if not ch: return ''
    try:
        import wb_emoji
        return ch if wb_emoji.available() and wb_emoji.icon(ch) else ''
    except Exception:
        return ''


def slot_center(panel_idx, slot):
    px, py = (panel_idx % COLS) * W, (panel_idx // COLS) * H
    if CREATIVE and VERT and slot < 5:   # round 3: spread the room's pictures evenly top to bottom, zig-zag, never into Pip's corner
        n = max(slot + 1, min(5, CR_COUNT.get(panel_idx, 5)))
        y = 345 + (1020 - 345) * (slot / (n - 1) if n > 1 else 0.0)   # round 11: 1050 -> 1020 so the lowest label never touches the edge
        x = 185 if slot % 2 == 0 else (530 if y <= 800 else (425 if y < 950 else 370))
        # 2026-12-22 (ShelfMade drawings round 3, runs 51025544329 and 51030126610): in a room of 4 or 5 pictures the lower
        # right picture sat ON the label of the picture before it ("Subscriptio" cut by the house, "Few Week" by the list,
        # "Distractio" by the next picture). The left column moves 20 px left from its second picture on, and the lowest
        # right picture moves right to 415 (its right edge 540 still clears Pip, who starts at about 555). label_room()
        # then narrows any label that would still reach a neighbour.
        if n >= 4:
            if slot % 2 == 0 and slot >= 2: x = 165
            elif slot % 2 == 1 and y >= 950: x = 415
        return px + x, py + int(y)
    c, r = slot % SC, slot // SC
    x0, y0, cw, ch, dx, dy = GEOM
    return px + x0 + cw * c + dx, py + y0 + ch * r + dy


def label_room(panel_idx, slot, S):
    """Widest label (pixels) that fits under this slot's picture without touching another picture of the same room
    (creative portrait layout). A label is centred under its picture; a neighbour whose picture box crosses the label's
    height limits it. Never below 150 px, so a long word is drawn smaller, not cut."""
    room = GEOM[2] - 20
    if not (CREATIVE and VERT) or slot >= 5: return room
    n = min(5, CR_COUNT.get(panel_idx, 5))
    cx, cy = slot_center(panel_idx, slot)
    ly0, ly1 = cy + 55 * S + 6, cy + 55 * S + 6 + 62
    for o in range(n):
        if o == slot: continue
        ox, oy = slot_center(panel_idx, o)
        if oy + 55 * S < ly0 or oy - 50 * S > ly1: continue      # that picture is above or below the label line
        if ox > cx: room = min(room, 2 * ((ox - 50 * S) - 12 - cx))
        else: room = min(room, 2 * (cx - (ox + 50 * S) - 12))
    lx, ly = cx - (panel_idx % COLS) * W, cy - (panel_idx // COLS) * H
    if ly >= 900 and lx > W / 2: room = min(room, 2 * (545 - lx))   # Pip stands at the bottom right, from about x 555
    return int(max(150, room))


def text_layer(text, scale, thick):
    (tw, th), base = cv2.getTextSize(text, FONT, scale, thick)
    pad = 10
    img = np.full((th + base + 2 * pad, tw + 2 * pad), 255, np.uint8)
    cv2.putText(img, text, (pad, th + pad), FONT, scale, 0, thick, cv2.LINE_AA)
    return img  # 255 background, dark ink


def fit_font(words, sized, room, start=54, least=30):
    """Largest caption font (start..least) whose line fits in `room` pixels."""
    d = ImageDraw.Draw(Image.new('RGBA', (8, 8)))
    for n in range(start, least - 1, -2):
        f = sized(n)
        if sum(d.textlength(w + ' ', font=f) for w in words) <= room: return f
    return sized(least)


_LINE = None


def line_icon(name):
    """A Tabler line drawing as a whiteboard icon (ink strokes in the 100x100 box), or None. The strokes were flattened by
    systems/shelfmade/picture_set/build_set.py; the biggest closed outline gets a soft wash so it sits with the colour pictures."""
    global _LINE
    if _LINE is None:
        try:
            import json as _json
            from pathlib import Path as _Path
            _LINE = _json.loads((_Path(__file__).resolve().parent / 'systems' / 'shelfmade' / 'picture_set' / 'line_icons.json').read_text())['icons']
        except Exception:
            _LINE = {}
    d = _LINE.get(name)
    if not d: return None
    strokes = [('k', [(float(x), float(y)) for x, y in st]) for st in d['strokes']]
    fills = []
    closed = [pts for _, pts in strokes if len(pts) > 3 and math.dist(pts[0], pts[-1]) < 3.0]
    if closed:
        def area(pts): return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))) / 2.0
        big = max(closed, key=area)
        if area(big) > 900: fills.append(((250, 232, 180), big))
    return {'strokes': strokes, 'fills': fills}


def build_item(panel_idx, slot, it):
    """Return {'parts': [...], 'fills': [...], 'kind':...}; parts are ('s', colour, pts) or ('t', colour, layer, x, y)."""
    kind = it['kind']; cx, cy = slot_center(panel_idx, slot)
    parts, fills = [], []
    if kind == 'icon':
        ic = ICONS.get(it['name'])
        if ic is None and str(it['name']).startswith('line:'):   # 2026-12-22 round 4: a line drawing from systems/shelfmade/picture_set (Tabler Icons, MIT)
            ic = line_icon(str(it['name'])[5:])
        if ic is None and str(it['name']).startswith('emoji:'):
            try:
                import wb_emoji; ic = wb_emoji.icon(it['name'][6:])
            except Exception:
                ic = None
        if ic is None and it.get('_orig') in ICONS:   # creative: an emoji that cannot be drawn falls back to the original line icon
            ic = ICONS[it['_orig']]
        if ic is None:
            ic = ICONS['paper']
        S = ICON_S * (1.2 if CREATIVE and VERT and CR_COUNT.get(panel_idx, 5) <= 3 else 1.0)   # round 10: fewer pictures, bigger pictures
        ox, oy = cx - 50 * S, cy - 50 * S
        tr = lambda p: [(ox + x * S, oy + y * S) for x, y in p]
        for col, pts in ic['strokes']:
            parts.append(('s', col, tr(pts), 6 if CREATIVE else 5))
        fills = [(col, tr(pts)) for col, pts in ic['fills']]
        if CREATIVE:   # richer drawing: a sketchy second line, a shine on the biggest shape, sparkles
            import wb_creative
            parts += wb_creative.richer(ic, tr, S)
        if CREATIVE:   # scribble shading under the picture, like a pencil shadow
            import wb_creative
            for h_ in wb_creative.hatch(cx + 18 * S, cy + 47 * S, 62 * S, 7): parts.append(('s', (150, 150, 162), h_, 3))
        if it.get('label'):
            lay = text_layer(str(it['label']), 1.5, 2)
            _room = label_room(panel_idx, slot, S)   # 2026-12-22: never into a neighbour picture
            if lay.shape[1] > _room:
                f = _room / lay.shape[1]; lay = cv2.resize(lay, (_room, max(8, int(lay.shape[0] * f))), interpolation=cv2.INTER_AREA)
            parts.append(('t', it.get('lcolor', 'k'), lay, cx - lay.shape[1] / 2, cy + 55 * S + 6))
    elif kind in ('text', 'number'):
        lay = text_layer(str(it['text']), 2.3 if kind == 'text' else 3.0, 3 if kind == 'text' else 4)
        h, w = lay.shape
        _free = bool(it.get('_plain')) and CREATIVE and VERT   # plain words get their own, wider limit just below
        if w > MAXW and not _free:
            f = MAXW / w; lay = cv2.resize(lay, (MAXW, max(10, int(h * f))), interpolation=cv2.INTER_AREA); h, w = lay.shape
        if (it.get('_plain') or (kind == 'number' and it.get('_locked'))) and CREATIVE and VERT:
            # plain words (and a number box) stay inside the frame and out of Pip's corner (he stands bottom right from about x 555)
            _lx, _ly = cx - (panel_idx % COLS) * W, cy - (panel_idx // COLS) * H
            # 2026-12-22 6:50 AM CT: the words SLIDE sideways to fit before they shrink. Centred on a slot near the edge they
            # were squeezed to about half size ("Test each thought" beside a full-size "Trusty tool" on one Short).
            _lo, _hi = 44, (545 if _ly >= 900 else W - 44)
            if it.get('_plain'):   # and they stay on their own side, so they never run under the picture in the other column
                if _lx < W / 2: _hi = min(_hi, int(0.52 * W))
                else: _lo = int(0.34 * W if _ly >= 900 else 0.40 * W)   # beside Pip the place is narrow: start a little further left (2026-12-22)
            _room = int(min(_hi - _lo, 0.55 * W if it.get('_plain') else MAXW))
            if it.get('_plain'):
                # 2026-12-22 7:45 AM CT, test build 51062118564 short1: "Glowing magnifying glass" beside Pip was shrunk to about
                # half the size of the other words on the board. Now every plain-words line is written at ONE size (scale 1.6,
                # close to what a two-word key was shrunk to before), and a line too long for its place goes on TWO lines
                # (split at the space nearest the middle) before it is ever made smaller.
                _t = str(it['text']).strip()
                lay = text_layer(_t, 1.6, 3); h, w = lay.shape
                if w > _room and ' ' in _t:
                    _sp = [k for k, c_ in enumerate(_t) if c_ == ' ']
                    _cut = min(_sp, key=lambda k: abs(k - len(_t) / 2))
                    _a, _b = text_layer(_t[:_cut], 1.6, 3), text_layer(_t[_cut + 1:], 1.6, 3)
                    _w2 = max(_a.shape[1], _b.shape[1]); _gap = 8
                    lay = np.full((_a.shape[0] + _gap + _b.shape[0], _w2), 255, _a.dtype)
                    lay[:_a.shape[0], (_w2 - _a.shape[1]) // 2:(_w2 - _a.shape[1]) // 2 + _a.shape[1]] = _a
                    lay[_a.shape[0] + _gap:, (_w2 - _b.shape[1]) // 2:(_w2 - _b.shape[1]) // 2 + _b.shape[1]] = _b
                    h, w = lay.shape
            if w > _room:
                f = _room / w; lay = cv2.resize(lay, (_room, max(10, int(h * f))), interpolation=cv2.INTER_AREA); h, w = lay.shape
            _x0 = cx - _lx
            x, y = _x0 + min(max(_lx - w / 2, _lo), _hi - w), cy - h / 2
        else:
            x, y = cx - w / 2, cy - h / 2
        col = it.get('color', 'r' if kind == 'number' else 'k')
        if it.get('_plain'):
            # 2026-12-22 round 4: a line with no sure picture shows its own key words, written by the pen and underlined in
            # the room's colour. Not a sticky note and not a guessed picture (systems/shelfmade/stations/script/see.py).
            pass
        elif CREATIVE and it.get('_card'):   # round 10: a word with no picture sits on a tilted sticky note, not bare on the wall
            m = 26; a_ = math.radians(-4)
            pts = [(-w / 2 - m, -h / 2 - m), (w / 2 + m, -h / 2 - m), (w / 2 + m, h / 2 + m), (-w / 2 - m, h / 2 + m)]
            rot = [(cx + px_ * math.cos(a_) - py_ * math.sin(a_), cy + px_ * math.sin(a_) + py_ * math.cos(a_)) for px_, py_ in pts]
            fills = [((255, 236, 150), rot), ((240, 205, 110), [rot[0], rot[1], (rot[1][0], rot[1][1] + 14), (rot[0][0], rot[0][1] + 14)])]
            parts.append(('s', 'k', rot + [rot[0]], 3))
        if kind == 'number':
            parts.append(('s', 'r', [(x - 8, y - 4), (x + w + 8, y - 4), (x + w + 8, y + h + 4), (x - 8, y + h + 4), (x - 8, y - 4)], 4))
        parts.append(('t', col, lay, x, y))
        if it.get('_plain'):   # the underline, drawn after the words
            uy = y + h + 14
            parts.append(('s', 'a', [(x - 6 + (w + 12) * q / 12.0, uy + 3 * math.sin(q * 1.1)) for q in range(13)], 6))
    elif kind == 'arrow':
        a = slot_center(panel_idx, it['frm']); b = slot_center(panel_idx, it['to'])
        d = math.dist(a, b) or 1; ux, uy = (b[0] - a[0]) / d, (b[1] - a[1]) / d
        s = (a[0] + ux * AM[0], a[1] + uy * AM[1] * (1 if abs(uy) > .3 else 0.2)); e = (b[0] - ux * AM[0], b[1] - uy * AM[1] * (1 if abs(uy) > .3 else 0.2))
        parts.append(('s', 'k', [s, e], 6))
        hx, hy = -uy, ux
        parts.append(('s', 'k', [(e[0] - ux * 26 + hx * 16, e[1] - uy * 26 + hy * 16), e, (e[0] - ux * 26 - hx * 16, e[1] - uy * 26 - hy * 16)], 6))
    elif kind == 'cross':
        tx, ty = slot_center(panel_idx, it['target'])
        parts.append(('s', 'r', [(tx - 80, ty - 80), (tx + 80, ty + 80)], 9))
        parts.append(('s', 'r', [(tx + 80, ty - 80), (tx - 80, ty + 80)], 9))
    elif kind == 'title':
        px, py = (panel_idx % COLS) * W, (panel_idx // COLS) * H
        x = px + 60
        if it.get('tag'):
            lay = text_layer(str(it['tag']), TITLE_SCALE, 3); h, w = lay.shape
            parts.append(('s', 'r', [(x - 6, py + 34), (x + w + 6, py + 34), (x + w + 6, py + 34 + h + 6), (x - 6, py + 34 + h + 6), (x - 6, py + 34)], 4))
            parts.append(('t', 'k', lay, x, py + 38)); x += w + 24
        lay = text_layer(str(it['text']), TITLE_SCALE, 3)
        lim = px + W - (270 if VERT else 40)
        ty = py + 38
        if CREATIVE and it.get('tag'):   # round 4: in the creative look the room name always sits on its own line under the tag, full size   # round 2: a long room name goes on its own line under the tag instead of shrinking
            x, ty, lim = px + 60, py + 38 + lay.shape[0] + 18, px + W - 40
        if x + lay.shape[1] > lim:
            f = (lim - x) / lay.shape[1]; lay = cv2.resize(lay, (int(lay.shape[1] * f), max(8, int(lay.shape[0] * f))), interpolation=cv2.INTER_AREA)
        parts.append(('t', 'k', lay, x, ty))
    elif kind == 'door':
        S = 2.1; ox, oy = cx - 50 * S, cy - 50 * S
        tr = lambda p: [(ox + x * S, oy + y * S) for x, y in p]
        v = int(it.get('variant', 0)) % 4
        if v == 0:     # a door swung open onto a dark, lit room
            parts.append(('s', 'k', tr([(22, 6), (78, 6), (78, 96), (22, 96), (22, 6)]), 6))
            parts.append(('s', 'k', tr([(78, 6), (95, -3), (95, 101), (78, 96)]), 6))
            parts.append(('s', 'k', tr(circ(88, 52, 3, 12)), 5))
            fills = [((60, 44, 84), tr([(23, 7), (77, 7), (77, 95), (23, 95)])), ((255, 212, 110), tr([(23, 95), (77, 95), (66, 74), (34, 74)])), ((190, 132, 78), tr([(79, 7), (94, -1), (94, 99), (79, 95)]))]
        elif v == 1:   # elevator: doors slide apart, arrow points down
            parts.append(('s', 'k', tr([(22, 14), (78, 14), (78, 96), (22, 96), (22, 14)]), 6))
            parts.append(('s', 'k', tr([(22, 14), (38, 14), (38, 96), (22, 96)]), 5)); parts.append(('s', 'k', tr([(62, 14), (78, 14), (78, 96), (62, 96)]), 5))
            parts.append(('s', 'r', tr([(50, -8), (50, 8)]), 6)); parts.append(('s', 'r', tr([(42, 2), (50, 10), (58, 2)]), 6))
            fills = [((70, 60, 96), tr([(39, 15), (61, 15), (61, 95), (39, 95)])), ((255, 212, 110), tr([(39, 95), (61, 95), (56, 80), (44, 80)])), ((196, 204, 216), tr([(23, 15), (37, 15), (37, 95), (23, 95)])), ((196, 204, 216), tr([(63, 15), (77, 15), (77, 95), (63, 95)]))]
        elif v == 2:   # trapdoor in the floor with a ladder going down
            parts.append(('s', 'k', tr([(14, 62), (86, 62), (98, 90), (2, 90), (14, 62)]), 6))
            parts.append(('s', 'k', tr([(14, 62), (86, 62), (80, 28), (20, 28), (14, 62)]), 6))
            for yy in (68, 76, 84): parts.append(('s', 'k', tr([(36, yy), (64, yy)]), 4))
            fills = [((60, 44, 84), tr([(15, 63), (85, 63), (96, 89), (4, 89)])), ((190, 132, 78), tr([(21, 29), (79, 29), (84, 61), (16, 61)]))]
        else:          # portal: swirling rings
            parts.append(('s', 'k', tr(circ(50, 50, 42, 40)), 6)); parts.append(('s', 'k', tr(circ(50, 50, 28, 32)), 5)); parts.append(('s', 'k', tr(circ(50, 50, 14, 24)), 5))
            fills = [((92, 64, 180), tr(circ(50, 50, 41, 40))), ((132, 100, 226), tr(circ(50, 50, 27, 32))), ((206, 190, 250), tr(circ(50, 50, 13, 24)))]
    elif kind == 'path':     # CREATIVE scene change: the pencil draws a wavy path from the last picture into the next room
        a = slot_center(panel_idx, it.get('_from', 0)); b0 = slot_center(it['_to'], 0); b = ((panel_idx % COLS) * W + W - 60, b0[1] - 40)   # final 2026-12-14: the path leads to this room's door edge and the camera follows it, so nothing is left cut off at the next room's edge
        pts = []
        for k in range(41):
            u = k / 40; x = a[0] + (b[0] - a[0]) * u; y = a[1] + (b[1] - a[1]) * u + math.sin(u * math.pi * 3) * 70 * math.sin(u * math.pi)
            pts.append((x, y))
        parts.append(('s', 'a', pts, 7))
        e = pts[-1]; q = pts[-3]; d = math.dist(q, e) or 1; ux, uy = (e[0] - q[0]) / d, (e[1] - q[1]) / d; hx, hy = -uy, ux
        parts.append(('s', 'a', [(e[0] - ux * 28 + hx * 18, e[1] - uy * 28 + hy * 18), e, (e[0] - ux * 28 - hx * 18, e[1] - uy * 28 - hy * 18)], 7))
    elif kind == 'frame':
        px, py = (panel_idx % COLS) * W, (panel_idx // COLS) * H
        parts.append(('s', ROOM_ACC[panel_idx] if panel_idx < len(ROOM_ACC) else 'a', [(px + 18, py + 18), (px + W - 18, py + 18), (px + W - 18, py + H - 18), (px + 18, py + H - 18), (px + 18, py + 18)], 9))
    total = 0.0
    for p in parts:
        p_len = seg_len(p[2]) if p[0] == 's' else p[2].shape[1] * 1.6
        total += p_len
    return {'parts': parts, 'fills': fills, 'total': max(total, 1.0), 'kind': kind}


def make_hand(mood='idle'):
    import wb_hand
    return wb_hand.make_hand(mood)


class Renderer:
    def __init__(self, spec):
        self.spec = spec; panels = spec['panels']; self.n = len(panels)
        if CREATIVE:   # round 2-3: richer full-colour pictures, and never the same picture twice in one video
            seen = {}
            CR_COUNT.clear()
            for pi_, p in enumerate(panels):
                CR_COUNT[pi_] = len(p.get('items', [])[:5])
                for it in p.get('items', []):
                    if it.get('_locked') or it.get('_plain'):
                        # 2026-12-22 round 4: the picture step (see.py) already decided this item from the MEANING of its
                        # line. No swap to an alternate, no word turned into a picture, no sticky note, no new label here.
                        continue
                    if it.get('kind') == 'text':   # round 10: a lone word becomes a picture when one fits, else a sticky note
                        ch = cr_word_emoji(it.get('text'))
                        if ch and seen.get(ch, 0) == 0:
                            it.update(kind='icon', name='emoji:' + ch, label=str(it.get('text', '')).strip().title()[:14])
                        else:
                            it['_card'] = True; continue
                    if it.get('kind') != 'icon': continue
                    nm = str(it.get('name', ''))
                    if nm.startswith('emoji:'):
                        ch = nm[6:].replace('\ufe0f', '')
                        alts = CR_EMOJI_ALT.get(ch, [ch])
                    else:
                        ch = nm; alts = [a for a in CR_EMOJI.get(nm, '') if a != '\ufe0f']
                    n = seen.get(ch, 0); seen[ch] = n + 1
                    if alts and n > 0 and it.get('_say') is not None:
                        # 2026-12-20 ~8 PM CT: the second shield in series test 50706756699 became a CASTLE (the alternate) under
                        # a line about a shield and a room that never says castle. A repeat now takes the alternate only when the
                        # room's words support it; else a picture of a word of its own line; else a sticky note.
                        alt = alts[n % len(alts)]
                        room_w = set(re.findall(r'[a-z]+', str(it.get('_room', '')).lower()))
                        aname = CR_SHORT.get(alt.replace('\ufe0f', ''), '').lower()
                        if aname and (aname in room_w or aname + 's' in room_w):
                            pass
                        else:
                            pick = ''
                            for w in re.findall(r'[A-Za-z]+', str(it.get('_say', ''))):
                                ch2 = cr_word_emoji(w)
                                if ch2 and seen.get(ch2, 0) == 0 and ch2 != ch: pick = ch2; break
                            if pick:
                                seen[pick] = 1; it['name'] = 'emoji:' + pick; it['label'] = w.title()[:14]; it['_orig'] = nm
                                continue
                            it['kind'] = 'text'; it['text'] = str(it.get('label') or '').strip().title()[:14] or 'Note'; it['_card'] = True
                            continue
                    if alts:
                        if not nm.startswith('emoji:'): it['_orig'] = nm
                        it['name'] = 'emoji:' + alts[n % len(alts)]
                    it['label'] = cr_label(it.get('label', ''), it['name'][6:] if str(it['name']).startswith('emoji:') else '', (it.get('_orig') or nm) if n == 0 else '')
        rows = max(1, math.ceil(self.n / COLS))
        import wb_cover
        cv = spec.get('cover') or {'title': panels[0].get('title', ''), 'emoji': '\U0001F4A1'}
        self.accent = tuple(spec.get('accent') or wb_cover.accent_for(cv['title']))
        INK['a'] = self.accent[::-1]
        self.world = np.empty((rows * H, COLS * W, 3), np.uint8); self.world[:] = wb_cover.BG[::-1]
        rng = np.random.default_rng(3); g = rng.integers(-3, 4, self.world.shape[:2], dtype=np.int16)
        self.world = np.clip(self.world.astype(np.int16) + g[:, :, None], 0, 255).astype(np.uint8)
        global ROOM_ACC
        base_i = wb_cover.PALETTE.index(self.accent) if self.accent in wb_cover.PALETTE else 0
        rooms = [wb_cover.PALETTE[(base_i + q * 3) % len(wb_cover.PALETTE)] if (DOORS or CREATIVE) else self.accent for q in range(self.n)]   # every room its own colour
        ROOM_ACC = [r[::-1] for r in rooms]
        for q in range(self.n):
            tn = np.array(wb_cover.tint(rooms[q])[::-1], np.int16)
            qx, qy = (q % COLS) * W, (q // COLS) * H
            self.world[qy + 22:qy + H - 22, qx + 22:qx + W - 22] = np.clip(tn + g[qy + 22:qy + H - 22, qx + 22:qx + W - 22, None], 0, 255).astype(np.uint8)
        self.base = self.world.copy()
        self.cover_img = wb_cover.cover(cv['title'], cv['emoji'], self.accent, W, H, VERT)
        self.items = []
        for pi, p in enumerate(panels):
            its = [{'t': p.get('t0', 0.0), 'kind': 'title', 'text': p.get('title', ''), 'tag': p.get('tag')}]
            its[0]['t'] = (max(INTRO, p['items'][0]['t'] - 1.4) if pi == 0 else p['items'][0]['t'] - 1.4) if p.get('items') else 0.0
            if DOORS and pi > 0 and p.get('start') is not None: its[0]['t'] = max(its[0]['t'], p['start'] + 0.05)   # the title is written after we step into the room
            for i, it in enumerate(p.get('items', [])[:(5 if (DOORS or CREATIVE) else SLOTS_PER_PANEL)]):
                its.append(dict(it, _slot=i))
            if HOOK and pi == 0 and len(its) > 1:
                its[1]['t'] = -0.9                                   # frame 1: the first picture is already being drawn
                if spec.get('strong_open'): its[1]['t'] = -STRONG_PRE; its[1]['_pre'] = True   # strong open: it is FINISHED before frame 1
                its[0]['t'] = (its[2]['t'] if len(its) > 2 else its[1]['t'] + 2.0) - 0.05   # the room title comes after it
            if CREATIVE and pi > 0 and len(its) > 1 and p.get('start') is not None:   # the next room's first picture is already being drawn as the scene change lands
                its[1]['t'] = p['start'] - 0.7
                its[0]['t'] = its[1]['t'] + 0.9   # final 2026-12-14: the room name follows within a second (was after the 2nd picture, rooms looked empty for 3 s)
            self.items += [(pi, it) for it in its]
            last = max(it['t'] for it in its)
            if CREATIVE and pi + 1 < self.n and panels[pi + 1].get('start') is not None and self._trans(pi) == 'path':
                self.items.append((pi, {'t': panels[pi + 1]['start'] - 0.95, 'kind': 'path', '_from': len(its) - 2, '_to': pi + 1, '_slot': 0}))
            if DOORS and pi + 1 < self.n and panels[pi + 1].get('start') is not None:
                gap = float(spec.get('gap', 1.4)); dt = max(last + 0.6, panels[pi + 1]['start'] - gap - 1.3)
                self.items.append((pi, {'t': dt, 'kind': 'door', '_slot': 5, 'variant': pi})); last = dt + 1.4
            self.items.append((pi, {'t': last + 2.2 if not DOORS else last + 0.2, 'kind': 'frame', '_last': True}))
        self.sched = []
        self.items.sort(key=lambda x: x[1]['t'])
        prev_end = -1 if not (HOOK and spec.get('strong_open')) else -STRONG_PRE - 1   # strong open: the first picture may start 3.2 s before frame 1
        built = []
        for pi, it in self.items:
            b = build_item(pi, it.get('_slot', 0), it); b['panel'] = pi; b['t'] = it['t']; b['it'] = it
            built.append(b)
        for i, b in enumerate(built):
            start = max(b['t'], prev_end + 0.05)
            nat = {'icon': 1.5, 'text': 0.9, 'number': 1.1, 'arrow': 0.7, 'cross': 0.5, 'title': 1.2, 'frame': 0.9, 'door': 1.7, 'path': 0.9}[b['kind']]
            if b['kind'] in ('icon', 'text', 'number', 'title', 'door'):
                nat = max(nat, b['total'] / 900.0 * 1.2)
            if i + 1 < len(built):
                avail = max(0.35, built[i + 1]['t'] - start - 0.08)
                if b['kind'] in ('icon', 'text', 'number'):
                    nat = min(max(nat, min(avail, 3.5)), avail)     # pen keeps drawing until the next thing is said
                elif b['kind'] in ('arrow', 'cross'):
                    nat = min(max(nat, min(avail, 1.2)), avail)
                else:
                    nat = min(nat, avail)
            if b['it'].get('_pre'): nat = min(nat, 1.8)                # strong open: drawn in 1.8 s, colour spreads, all before frame 1
            b['start'], b['dur'] = start, nat; prev_end = start + nat
            b['drawn'] = 0.0; b['done'] = False
        self.items = built
        self.hands = {m: make_hand(m) for m in ('idle', 'wow', 'happy', 'think')}; self.hand, self.hand_a = self.hands['idle']; self.vis = 1.0 if HOOK else 0.0; self.tip = (W / 2, H / 2)
        self.moods = sorted((float(a), b) for a, b in spec.get('moods', []))
        self.punches = sorted(float(x) for x in spec.get('punches', []))
        self._head = self._build_head(spec.get('headline')) if (HOOK and spec.get('strong_open')) else None
        self._tease = self._build_tease(spec.get('tease')) if HOOK else None   # HOLD BEAT (2026-12-20), see _build_tease
        self._prerolled = not (HOOK and spec.get('strong_open'))
        if self._head: self._defer_pre_label(self._head['end'])
        self._caps = self._build_caps(spec.get('captions', [])) if VERT and not CREATIVE else []   # creative: no subtitles (owner rule)
        lg = text_layer(BRAND, 2.0, 3); lw = int(W * (0.30 if VERT else 0.17)); lg = cv2.resize(lg, (lw, max(8, int(lg.shape[0] * lw / lg.shape[1]))), interpolation=cv2.INTER_AREA)
        self.logo = (255 - lg).astype(np.float32) / 255.0 * 0.62
        self.logo_xy = (W - lw - 24, 20) if VERT else (W - lw - 30, 26)
        self._camera_keys()
        self.follow = sorted((b['start'], slot_center(b['panel'], b['it'].get('_slot', 0)), b['panel']) for b in self.items if b['kind'] in ('icon', 'number', 'text')) if HOOK else []
        import wb_scout
        self.scouts = [[wb_scout.make_scout(f, rooms[q]) for f in range(5)] for q in range(self.n)] if DOORS else []
        self.pops = [(b['start'] + b['dur'], slot_center(b['panel'], b['it'].get('_slot', 0))) for b in self.items if b['kind'] in ('icon', 'number', 'text')]
        self.under = self.base.copy(); self.alive, self.splats, self._rest, self._flip_from = [], [], None, None
        if CREATIVE:
            import wb_creative
            self.buddy = wb_creative.Buddy(self.accent[::-1], H)
            self.punches2 = sorted([(te, 0.035) for te, _ in self.pops] + [(te, 0.07) for te in self.punches])

    def _trans(self, pi):
        import wb_creative
        return wb_creative.TRANSITIONS[pi % len(wb_creative.TRANSITIONS)]

    def creative_events(self):
        """Extra sound cues for the CREATIVE test: a soft blop for each splat, a whoosh for each scene change."""
        if not CREATIVE: return []
        ev = [(te, 0.2, 'splat') for te, _ in self.pops]
        ev += [(t0 - 0.3, 0.6, 'whoosh') for t0 in self.flips + self.dives + self.morphs] + [(t0, 0.9, 'whoosh') for t0 in self.pans]
        return ev

    def _camera_keys(self):
        first, last = {}, {}
        for b in self.items:
            pi = b['panel']
            first[pi] = min(first.get(pi, 1e9), b['start']); last[pi] = max(last.get(pi, 0), b['start'] + b['dur'])
        keys = []
        def pv(pi): return ((pi % COLS) * W + W / 2, (pi // COLS) * H + H / 2, float(W))
        def ov(k):
            xs0, ys0, xs1, ys1 = 0, 0, 0, 0
            cols = [(q % COLS) for q in range(k + 1)]; rows = [(q // COLS) for q in range(k + 1)]
            x0, x1 = min(cols) * W, (max(cols) + 1) * W; y0, y1 = min(rows) * H, (max(rows) + 1) * H
            bw, bh = (x1 - x0) * 1.08, (y1 - y0) * 1.08
            vw = max(bw, bh * W / H, W * 1.45)
            return ((x0 + x1) / 2, (y0 + y1) / 2, vw)
        keys.append((0.0,) + pv(0))
        tin = max(0.0, first[0] - 0.6); self.jumps = []; self.flips, self.dives, self.pans, self.morphs = [], [], [], []; self.flip_room = {}
        if CREATIVE:
            for pi in range(self.n):
                if pi + 1 >= self.n or self.spec['panels'][pi + 1].get('start') is None:
                    keys.append((tin,) + pv(pi)); continue
                st = self.spec['panels'][pi + 1]['start']; kind = self._trans(pi)
                if kind == 'flip':
                    tf = st - 0.25; keys += [(tin,) + pv(pi), (tf - 0.01,) + pv(pi), (tf + 0.01,) + pv(pi + 1)]; self.flips.append(tf); self.flip_room[tf] = pi; tin = tf + 0.02
                elif kind == 'path':
                    tp = st - 0.95; a, b = pv(pi), pv(pi + 1)
                    keys += [(tin,) + a, (tp,) + a, (tp + 0.5, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, W * 1.45), (tp + 1.0,) + b]; self.pans.append(tp); tin = tp + 1.0
                else:   # dive or morph: close on the last picture, cut to the next room's first picture (already being drawn)
                    td = st - 0.15; its_ = [b_ for b_ in self.items if b_['panel'] == pi and b_['kind'] in ('icon', 'number', 'text')]
                    lt = max(its_, key=lambda b_: b_['start']) if its_ else None
                    tx, ty = slot_center(pi, lt['it'].get('_slot', 0)) if lt else pv(pi)[:2]; nx, ny = slot_center(pi + 1, 0)
                    z = W * (0.42 if kind == 'dive' else 0.55)
                    keys += [(tin,) + pv(pi), (td - 0.6,) + pv(pi), (td - 0.02, tx, ty, z), (td + 0.02, nx, ny, z), (td + 0.75,) + pv(pi + 1)]
                    (self.dives if kind == 'dive' else self.morphs).append(td); tin = td + 0.75
            keys.sort(key=lambda k: k[0]); self.keys = keys
            return
        for pi in range(self.n):
            tout = last[pi] + 0.15
            dr = [b for b in self.items if b['panel'] == pi and b['kind'] == 'door']
            if DOORS and dr: tout = dr[0]['start'] + dr[0]['dur'] + 0.05
            keys.append((tin,) + pv(pi)); keys.append((tout,) + pv(pi))
            if pi + 1 < self.n:
                st = self.spec['panels'][pi + 1].get('start')
                if DOORS and st is not None:
                    dx, dy = slot_center(pi, 5); jt = max(tout + 0.9, st - 0.15)       # walk into the doorway, then step out into the next room
                    keys.append((jt - 0.03, dx, dy, W * 0.13)); keys.append((jt + 0.02,) + (pv(pi + 1)[0], pv(pi + 1)[1], W * 0.2)); self.jumps.append(jt)
                    keys.append((jt + 1.1,) + pv(pi + 1)); tin = jt + 1.1
                else:
                    tin = max(tout + 1.2, first[pi + 1] - 0.6)
                    keys.append(((tout + tin) / 2,) + ov(pi + 1))
        end = float(self.spec.get('duration', 0))
        if end > keys[-1][0] + 4 and not HOOK:   # hook mode ends on the loop back to the opening instead of the overview
            keys.append((end - 3.0,) + pv(self.n - 1)); keys.append((end - 0.3,) + ov(self.n))
        keys.sort(key=lambda k: k[0]); self.keys = keys

    def camera(self, t):
        base = self._camera_base(t)
        if not HOOK or not self.follow: return base
        D = float(self.spec.get('duration', 0))
        f0 = self.follow[0]
        if t >= D - HOOK_END * 0.2:                                  # the loop: back to the opening framing
            u = smooth(min(1.0, (t - (D - HOOK_END * 0.2)) / (HOOK_END * 0.8)))
            a = self._hook_view(t, base); b = (f0[1][0], f0[1][1] + self._open_dy(), W * HOOK_OPEN_ZOOM)
            return tuple(a[i] + (b[i] - a[i]) * u for i in range(3))
        return self._hook_view(t, base)

    def _open_dy(self):
        """STRONG OPEN: the opening close-up looks a little lower, so the finished picture sits in the top third and the big words have the middle."""
        return W * HOOK_OPEN_ZOOM * H / W * 0.22 if getattr(self, '_head', None) else 0.0

    def _hook_target(self, t, pi, pts):
        """Where the hook camera wants to be: close on the first picture at the start, then the whole room, leaning toward the newest picture."""
        cur = pts[0]
        for f in pts:
            if f[0] - 0.3 <= t: cur = f
        rx, ry = (pi % COLS) * W + W / 2, (pi // COLS) * H + H / 2
        if pi == 0 and cur is pts[0]: return cur[1][0], cur[1][1] + self._open_dy(), W * HOOK_OPEN_ZOOM
        if CREATIVE: return rx, ry, float(W)                     # creative: the whole room (pictures fill it top to bottom)
        return rx + (cur[1][0] - rx) * 0.5, (pi // COLS) * H + H * HOOK_ZOOM / 2, W * HOOK_ZOOM   # top pinned: the room title always shows

    def _hook_view(self, t, base):
        cx, cy, vw = base
        if not (W * 0.98 <= vw <= W * 1.05): return base               # overviews and door jumps keep their own camera
        if CREATIVE and any(-0.7 < self._t - x < 1.05 for x in self.pans + self.dives + self.morphs): return base   # scene changes keep their own camera
        pi = int(min(self.n - 1, max(0, (cx // W) + COLS * (cy // H))))
        pts = [f for f in self.follow if f[2] == pi]
        if not pts: return base
        a = self._hook_target(t - 0.8, pi, pts); b = self._hook_target(t, pi, pts)
        if a == b: return b
        k = [f[0] - 0.3 for f in pts if f[0] - 0.3 <= t]; u = smooth((t - (k[-1] if k else t)) / 0.8)   # ease 0.8 s into each new target
        return tuple(a[i] + (b[i] - a[i]) * u for i in range(3))

    def _camera_base(self, t):
        k = self.keys
        if t <= k[0][0]: return k[0][1:]
        for a, b in zip(k, k[1:]):
            if a[0] <= t <= b[0]:
                u = smooth((t - a[0]) / max(1e-6, b[0] - a[0]))
                return (a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u, math.exp(math.log(a[3]) + (math.log(b[3]) - math.log(a[3])) * u))
        return k[-1][1:]

    def advance(self, t):
        active = None
        for b in self.items:
            if t < b['start'] or b['done'] and not (b['start'] <= t <= b['start'] + b['dur'] + 0.2):
                continue
            p = smooth((t - b['start']) / b['dur']) if b['dur'] > 0 else 1.0
            target = p * b['total']
            tip = self._draw_to(b, target)
            if p < 1.0 or t <= b['start'] + b['dur'] + 0.2:
                active = tip or active
            if p >= 1.0 and not b['done']:
                self._finish(b)
        if active:
            self.tip = active; self._rest = active
        elif CREATIVE and self._rest is not None:   # the pencil never stops: small doodle loops beside the last drawing
            self.tip = (self._rest[0] + 26 + 22 * math.cos(t * 7.0), self._rest[1] + 14 * math.sin(t * 9.5))
        self.vis += ((1.0 if (active or CREATIVE) else 0.0) - self.vis) * 0.3

    def _draw_to(self, b, target):
        pos, tip = 0.0, None
        for part in b['parts']:
            ln = seg_len(part[2]) if part[0] == 's' else part[2].shape[1] * 1.6
            lo, hi = pos, pos + ln
            if b['drawn'] < hi and target > lo:
                a = max(b['drawn'], lo) - lo; z = min(target, hi) - lo
                if part[0] == 's':
                    tip = self._stroke(part, a, z) or tip
                else:
                    tip = self._text(part, a / ln, z / ln) or tip
            pos = hi
        b['drawn'] = max(b['drawn'], target)
        return tip

    def _stroke(self, part, a, z):
        col, pts, th = (part[1] if isinstance(part[1], tuple) else INK[part[1]]), part[2], part[3]
        acc, tip = 0.0, None
        for i in range(len(pts) - 1):
            L = math.dist(pts[i], pts[i + 1])
            if acc + L <= a: acc += L; continue
            s = max(0.0, (a - acc) / L) if L else 0; e = min(1.0, (z - acc) / L) if L else 1
            if e > s:
                p0 = (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * s, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * s)
                p1 = (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * e, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * e)
                cv2.line(self.world, (int(round(p0[0])), int(round(p0[1]))), (int(round(p1[0])), int(round(p1[1]))), col, th, cv2.LINE_AA)
                tip = p1
            acc += L
            if acc >= z: break
        return tip

    def _text(self, part, u0, u1):
        col, lay, x, y = INK[part[1]], part[2], int(part[3]), int(part[4])
        h, w = lay.shape; c0, c1 = int(u0 * w), max(int(u0 * w) + 1, int(u1 * w))
        c1 = min(c1, w)
        y0, y1 = max(0, y), min(self.world.shape[0], y + h); x0, x1 = max(0, x + c0), min(self.world.shape[1], x + c1)
        if y1 <= y0 or x1 <= x0: return None
        sub = lay[y0 - y: y1 - y, x0 - x: x1 - x].astype(np.float32) / 255.0
        reg = self.world[y0:y1, x0:x1].astype(np.float32)
        colv = np.array(col, np.float32)[None, None, :]
        self.world[y0:y1, x0:x1] = np.minimum(reg, sub[:, :, None] * 255 + (1 - sub[:, :, None]) * colv).astype(np.uint8)
        return (x + c1, y + h * 0.55)

    def _finish(self, b):
        b['done'] = True
        if b['fills']:
            layer = np.zeros_like(self.world); mask = np.zeros(self.world.shape[:2], np.uint8)
            for col, pts in b['fills']:
                rgb = col if isinstance(col, tuple) else LT.get(col, (230, 230, 230)); cv2.fillPoly(layer, [np.array(pts, np.int32)], rgb[::-1]); cv2.fillPoly(mask, [np.array(pts, np.int32)], 255)
            white = (np.abs(self.world.astype(np.int16) - self.base.astype(np.int16)).sum(axis=2) < 30) & (mask > 0)
            self.world[white] = layer[white]
        if CREATIVE: self._creative_finish(b)

    # ---- CREATIVE test (wb_creative.py) ----
    def _bbox(self, b, pad):
        xs, ys = [], []
        for p in b['parts']:
            if p[0] == 's': xs += [q[0] for q in p[2]]; ys += [q[1] for q in p[2]]
            else: xs += [p[3], p[3] + p[2].shape[1]]; ys += [p[4], p[4] + p[2].shape[0]]
        for _, pts in b['fills']: xs += [q[0] for q in pts]; ys += [q[1] for q in pts]
        Hh, Ww = self.world.shape[:2]
        return (max(0, int(min(xs)) - pad), max(0, int(min(ys)) - pad), min(Ww, int(max(xs)) + pad), min(Hh, int(max(ys)) + pad))

    def _creative_finish(self, b):
        import wb_creative
        t = getattr(self, '_t', 0.0)
        if b['kind'] in ('cross', 'arrow', 'path'):    # a later mark over a picture freezes it, so the mark is never covered
            x0, y0, x1, y1 = self._bbox(b, 0)
            for a in self.alive:
                ax0, ay0, ax1, ay1 = a['box']
                if ax0 < x1 and x0 < ax1 and ay0 < y1 and y0 < ay1: a['frozen'] = True
            return
        if b['kind'] not in ('icon', 'number'): return
        # the moving part is the picture itself: its own strokes and fills (not the label, not the scribble shading)
        geo = {'parts': [p for p in b['parts'] if p[0] == 's' and p[1] != wb_creative.HATCH], 'fills': b['fills']}
        if b['kind'] == 'number': geo = {'parts': b['parts'], 'fills': []}
        gx0, gy0, gx1, gy1 = self._bbox(geo, 0); pad = int(max(gx1 - gx0, gy1 - gy0) * 0.32) + 50
        Hh, Ww = self.world.shape[:2]; box = (max(0, gx0 - pad), max(0, gy0 - pad), min(Ww, gx1 + pad), min(Hh, gy1 + pad)); x0, y0, x1, y1 = box
        sprite = self.world[y0:y1, x0:x1].copy()
        m = np.zeros(sprite.shape[:2], np.uint8)
        for p in geo['parts']:
            if p[0] == 's': cv2.polylines(m, [np.array([(q[0] - x0, q[1] - y0) for q in p[2]], np.int32)], False, 255, p[3] + 5, cv2.LINE_AA)
            else: m[max(0, int(p[4]) - y0):max(0, int(p[4]) - y0) + p[2].shape[0], max(0, int(p[3]) - x0):max(0, int(p[3]) - x0) + p[2].shape[1]] = 255
        for _, pts in geo['fills']: cv2.fillPoly(m, [np.array([(q[0] - x0, q[1] - y0) for q in pts], np.int32)], 255, cv2.LINE_AA)
        m = cv2.GaussianBlur(m, (3, 3), 0)
        k = len(self.alive)
        self.alive.append({'box': box, 'sprite': sprite, 'mask': m.astype(np.float32) / 255.0, 't0': t + 0.25, 'kind': wb_creative.MOTIONS[k % len(wb_creative.MOTIONS)], 'i': k, 'frozen': False, 'bottom': gy1 - y0})
        if b['kind'] == 'icon':
            cx, cy = slot_center(b['panel'], b['it'].get('_slot', 0)); r = 50 * ICON_S * 0.82
            pts, drops = wb_creative.blob(cx, cy - 4, r, seed=1000 + k)
            import wb_cover; col = wb_creative.splat_colour(wb_cover.PALETTE[(k * 3 + 1) % len(wb_cover.PALETTE)][::-1])   # every blot its own colour
            self.splats.append({'t0': t, 'c': (cx, cy - 4), 'pts': pts, 'drops': drops, 'col': col, 'done': False})

    def _grow_splats(self, t):
        """Paint splats spread behind finished pictures in 0.3 s (only on empty paper, never over ink), then droplets fly out."""
        for sp in self.splats:
            if sp['done'] or t < sp['t0']: continue
            u = min(1.0, (t - sp['t0']) / 0.3); e = 1 - (1 - u) ** 3; cx, cy = sp['c']
            pts = ((sp['pts'] - (cx, cy)) * e + (cx, cy)).astype(np.int32)
            x0, y0 = max(0, pts[:, 0].min() - 40), max(0, pts[:, 1].min() - 40); x1, y1 = min(self.world.shape[1], pts[:, 0].max() + 40), min(self.world.shape[0], pts[:, 1].max() + 40)
            mk = np.zeros((y1 - y0, x1 - x0), np.uint8); cv2.fillPoly(mk, [pts - (x0, y0)], 255, cv2.LINE_AA)
            if u > 0.55:
                for dx, dy, rr in sp['drops']: cv2.circle(mk, (int(cx + (dx - cx) * e - x0), int(cy + (dy - cy) * e - y0)), int(rr * min(1, (u - 0.55) / 0.45)), 255, -1, cv2.LINE_AA)
            reg, und, bas = self.world[y0:y1, x0:x1], self.under[y0:y1, x0:x1], self.base[y0:y1, x0:x1]
            free = (np.abs(reg.astype(np.int16) - bas.astype(np.int16)).sum(axis=2) < 30) & (mk > 127)
            reg[free] = sp['col']; und[mk > 127] = sp['col']
            if u >= 1.0: sp['done'] = True

    def _alive_crop(self, crop, x0, y0, t):
        """Pictures move after they are drawn: erase the still picture from this frame's crop and paste it moved."""
        import wb_creative
        h, w = crop.shape[:2]
        for a in self.alive:
            if a['frozen'] or t < a['t0']: continue
            bx0, by0, bx1, by1 = a['box']
            if bx1 <= x0 or by1 <= y0 or bx0 >= x0 + w or by0 >= y0 + h: continue
            bw, bh = bx1 - bx0, by1 - by0
            M = wb_creative.motion_matrix(a['kind'], t, a['t0'], bw, bh, a['i'], a.get('bottom'))
            spr = cv2.warpAffine(a['sprite'], M, (bw, bh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
            msk = cv2.warpAffine(a['mask'], M, (bw, bh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
            cx0, cy0 = max(bx0, x0), max(by0, y0); cx1, cy1 = min(bx1, x0 + w), min(by1, y0 + h)
            sx, sy = cx0 - bx0, cy0 - by0; ox, oy = cx0 - x0, cy0 - y0; ww, hh = cx1 - cx0, cy1 - cy0
            dst = crop[oy:oy + hh, ox:ox + ww]
            m0 = a['mask'][sy:sy + hh, sx:sx + ww][:, :, None]
            und = self.under[cy0:cy1, cx0:cx1].astype(np.float32)
            d = dst.astype(np.float32) * (1 - m0) + und * m0                       # the paper (and splat) under the still picture
            m1 = msk[sy:sy + hh, sx:sx + ww][:, :, None]
            d = d * (1 - m1) + spr[sy:sy + hh, sx:sx + ww].astype(np.float32) * m1
            dst[:] = np.clip(d, 0, 255).astype(np.uint8)
        return crop

    def _build_caps(self, caps):
        """caps = [{'t0','t1','words':[w,..]}]: each chunk is pre-drawn once per highlighted word (white text, dark outline, current word in yellow)."""
        from PIL import ImageFont
        import wb_cover
        path = next((f for f in wb_cover.FONTS if __import__('os').path.exists(f)), None)
        sized = lambda n: ImageFont.truetype(path, n) if path else ImageFont.load_default()
        out = []
        for cp in caps:
            words = cp['words']; variants = []
            font = fit_font(words, sized, W - 40)   # 2026-12-10: long words ran off the screen ("xpecting anything back")
            for hi in range(len(words)):
                im = Image.new('RGBA', (W, 96), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
                total = sum(d.textlength(w + ' ', font=font) for w in words); x = (W - total) / 2
                for j, w in enumerate(words):
                    d.text((x, 14), w, font=font, fill=(255, 214, 0, 255) if j == hi else (255, 255, 255, 255), stroke_width=6, stroke_fill=(30, 30, 35, 255)); x += d.textlength(w + ' ', font=font)
                a = np.array(im); variants.append((a[:, :, :3][:, :, ::-1].astype(np.float32), a[:, :, 3:4].astype(np.float32) / 255.0))
            out.append((cp['t0'], cp['t1'], cp['times'], variants))
        return out

    def _build_head(self, hd):
        """STRONG OPEN headline: {'words': [...], 'times': [...], 'end': t}. All words are on screen from frame 1 (white, thick dark
        outline); words already spoken turn yellow. Pre-drawn once per number of spoken words. Returns None when there is nothing to show."""
        if not hd or not hd.get('words'): return None
        from PIL import ImageFont
        import wb_cover
        path = next((f for f in wb_cover.FONTS if __import__('os').path.exists(f)), None)
        if not path: return None
        words = [w for w in hd['words'] if w.strip()][:14]; times = list(hd.get('times', []))[:len(words)]
        while len(times) < len(words): times.append((times[-1] if times else 0.0) + 0.3)
        box_w = W - 70
        for size in (96, 88, 80, 72, 64, 56):
            font = ImageFont.truetype(path, size); probe = ImageDraw.Draw(Image.new('RGBA', (8, 8)))
            lines, cur = [], []
            for i, w in enumerate(words):
                if cur and probe.textlength(' '.join(words[j] for j in cur + [i]), font=font) > box_w: lines.append(cur); cur = []
                cur.append(i)
            if cur: lines.append(cur)
            if len(lines) <= 4 and all(probe.textlength(' '.join(words[j] for j in ln), font=font) <= box_w for ln in lines): break
        lh = int(size * 1.16); hh = lh * len(lines) + 40; sw = max(6, size // 10)
        variants = []
        for said in range(len(words) + 1):
            im = Image.new('RGBA', (W, hh), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
            for li, ln in enumerate(lines):
                total = d.textlength(' '.join(words[j] for j in ln), font=font); x = (W - total) / 2
                for j in ln:
                    d.text((x, 14 + li * lh), words[j], font=font, fill=(255, 214, 0, 255) if j < said else (255, 255, 255, 255), stroke_width=sw, stroke_fill=(28, 28, 34, 255))
                    x += d.textlength(words[j] + ' ', font=font)
            a = np.array(im); variants.append((a[:, :, :3][:, :, ::-1].astype(np.float32), a[:, :, 3:4].astype(np.float32) / 255.0))
        end = float(hd.get('end', times[-1] + 0.8))
        return {'var': variants, 'times': times, 'end': end, 'h': hh}

    def _build_tease(self, ts):
        """HOLD BEAT (2026-12-20, ShelfMade experiment 2). The leaving-point map (idea A2, run 50673289568, 8 Shorts, YouTube
        audienceWatchRatio normalised to the start) found 19 of 24 big drops at 4.7 to 11 s, right AFTER the opening, and only
        4 of 24 in the first 3 s. So a sticky note slides in at about 4.5 s with an open question ('Stay for #3: <last room>')
        and leaves at about 10.5 s; when the last room starts, the same note pops back as the pay-off. One change only: no
        sound, no camera move. spec['tease'] = {'ask', 'pay', 't0', 't1', 'pay_t'}; None = off."""
        if not ts or not ts.get('ask'): return None
        from PIL import ImageFont
        import wb_cover
        path = next((f for f in wb_cover.FONTS if __import__('os').path.exists(f)), None)
        if not path: return None
        def note(text):
            font = ImageFont.truetype(path, 40 if VERT else 34); probe = ImageDraw.Draw(Image.new('RGBA', (8, 8)))
            words, lines, cur = text.split(), [], ''
            for w in words:
                nxt = (cur + ' ' + w).strip()
                if cur and probe.textlength(nxt, font=font) > W * (0.56 if VERT else 0.40): lines.append(cur); cur = w
                else: cur = nxt
            if cur: lines.append(cur)
            lines = lines[:3]; lh = int(font.size * 1.2)
            nw = int(max(probe.textlength(l, font=font) for l in lines)) + 56; nh = lh * len(lines) + 40
            im = Image.new('RGBA', (nw + 24, nh + 24), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
            d.rounded_rectangle((16, 18, nw + 16, nh + 18), 14, fill=(0, 0, 0, 70))                  # soft shadow
            d.rounded_rectangle((8, 8, nw + 8, nh + 8), 14, fill=(255, 226, 92, 255), outline=(40, 34, 20, 255), width=3)
            for i, l in enumerate(lines): d.text((36, 26 + i * lh), l, font=font, fill=(30, 28, 34, 255))
            im = im.rotate(-3, resample=Image.BICUBIC, expand=True)
            a = np.array(im); return a[:, :, :3][:, :, ::-1].astype(np.float32), a[:, :, 3:4].astype(np.float32) / 255.0
        ask = note(ts['ask']); pay = note(ts.get('pay') or ts['ask'])
        return {'ask': ask, 'pay': pay, 't0': float(ts.get('t0', 4.5)), 't1': float(ts.get('t1', 10.5)), 'pay_t': ts.get('pay_t')}

    def _tease_draw(self, out, t):
        tz = self._tease
        if tz is None: return
        for key, t0, t1 in (('ask', tz['t0'], tz['t1']), ('pay', tz['pay_t'], (tz['pay_t'] or 0) + 1.6)):
            if t0 is None or not (t0 <= t < t1): continue
            bgr, al = tz[key]; h, w = al.shape[:2]
            u_in = smooth(min(1.0, (t - t0) / 0.35)); u_out = smooth(min(1.0, max(0.0, (t1 - t) / 0.3)))
            x = int(14 - (1 - u_in) * (w + 40)); y = int(H * (0.865 if VERT else 0.80)) - h // 2 + int(math.sin(t * 2.4) * 4)   # bottom LEFT: Pip stands bottom right; test 50674006424 showed the note at mid-height covering the third picture
            x0, y0 = max(0, x), max(0, y); x1, y1 = min(W, x + w), min(H, y + h)
            if x1 <= x0 or y1 <= y0: continue
            a = al[y0 - y:y1 - y, x0 - x:x1 - x] * u_out
            reg = out[y0:y1, x0:x1].astype(np.float32)
            out[y0:y1, x0:x1] = (reg * (1 - a) + bgr[y0 - y:y1 - y, x0 - x:x1 - x] * a).astype(np.uint8)
            return

    def _defer_pre_label(self, hend):
        """STRONG OPEN label fix (2026-12-20, seen on gh704): the first picture is finished before frame 1, so its label
        ('Time', 'Home'...) was already written on the wall and showed faintly through the big words. The label is now
        taken out of that picture and written as its own small step just after the big words leave (owner rule
        2026-12-14 kept: every picture still gets its label, only later)."""
        for b in list(self.items):
            if not b['it'].get('_pre'): continue
            lab = [p for p in b['parts'] if p[0] == 't']
            if not lab: continue
            b['parts'] = [p for p in b['parts'] if p[0] != 't']
            b['total'] = max(1.0, sum(seg_len(p[2]) for p in b['parts'] if p[0] == 's'))
            st = hend + 0.45
            self.items.append({'kind': 'label', 'parts': lab, 'fills': [], 'total': max(1.0, sum(p[2].shape[1] * 1.6 for p in lab)),
                               'panel': b['panel'], 't': st, 'it': {'_slot': b['it'].get('_slot', 0)},
                               'start': st, 'dur': 0.7, 'drawn': 0.0, 'done': False})

    def _headline(self, out, t):
        hd = self._head
        if hd is None or t > hd['end'] + 0.35: return
        said = sum(1 for tt in hd['times'] if tt <= t + 1e-6)
        bgr, al = hd['var'][said]
        fade = 1.0 if t <= hd['end'] else max(0.0, 1 - (t - hd['end']) / 0.35)
        y = int(H * 0.61 - hd['h'] / 2); y = max(0, min(H - hd['h'], y))
        a = al * fade
        reg = out[y:y + hd['h']].astype(np.float32); out[y:y + hd['h']] = (reg * (1 - a) + bgr * a).astype(np.uint8)

    def _strong_move(self, out, t):
        """STRONG OPEN motion (2026-12-20, second try). The first try (finished picture + big words, build 50634274949) scored
        4 and 4 with the First Viewer (first 3 seconds, 0-10), the same as before: 'almost completely static'. So the picture
        now POPS in on frame 1 (from 90% size with a small overshoot in 0.4 s) and the camera keeps pushing in until 3 s."""
        u = min(1.0, t / 0.4)
        pop = 0.90 + 0.10 * (1 + 2.2 * (u - 1) ** 3 + 1.2 * (u - 1) ** 2) if u < 1 else 1.0   # ease-out with overshoot
        z = pop * (1 + 0.14 * smooth(min(1.0, t / STRONG_MOVE)))
        if abs(z - 1) < 0.002: return out
        M = cv2.getRotationMatrix2D((W / 2, H * 0.30), math.sin(t * 2.1) * 1.2, z)   # centred on the picture, a slight sway
        return cv2.warpAffine(out, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)   # REPLICATE drew a striped band at the edge on frame 1 (test 50635384170)

    def _preroll(self):
        """STRONG OPEN: do the drawing that belongs before frame 1 (first picture, its colour, its paint splat)."""
        self._prerolled = True
        n = int(STRONG_PRE * FPS)
        for i in range(n):
            tt = -STRONG_PRE + i / FPS; self._t = tt; self.advance(tt)
            if CREATIVE: self._grow_splats(tt)

    def _caption(self, out, t):
        for t0, t1, times, var in self._caps:
            if t0 <= t < t1:
                hi = max(j for j, tt in enumerate(times) if tt <= t + 1e-6) if any(tt <= t for tt in times) else 0
                bgr, al = var[hi]; y = H - 140
                reg = out[y:y + 96].astype(np.float32); out[y:y + 96] = (reg * (1 - al) + bgr * al).astype(np.uint8)
                return

    def _scout(self, out, t, x0, y0, sc):
        """The explorer: waits in the room, walks to the door when it is drawn, steps in (shrinks into the doorway), and arrives in the next room."""
        if not self.scouts: return
        D = float(self.spec.get('duration', 0)); hs_h = (120 if not VERT else 140)
        for pi in range(self.n):
            px, py = (pi % COLS) * W, (pi // COLS) * H
            t_in = (self.jumps[pi - 1] + 0.25) if pi > 0 and len(self.jumps) >= pi else 0.0
            t_out = self.jumps[pi] if pi < len(self.jumps) else D
            if not (t_in <= t < t_out + 0.02) or (pi == 0 and t < INTRO + 0.5): continue
            sx0, sy0 = px + 110, py + H - (62 if not VERT else 235)                 # feet when waiting
            door = [b for b in self.items if b['panel'] == pi and b['kind'] == 'door']
            fr, alpha, size = 4, 1.0, 1.0
            if door:
                dcx, dcy = slot_center(pi, 5); gx, gy = dcx - 70, dcy + 104; ws = door[0]['start'] + 0.2; we = door[0]['start'] + door[0]['dur'] + 0.7
                if t < ws: x, y = sx0, sy0; fr = 4
                elif t < we: u = smooth((t - ws) / (we - ws)); x, y = sx0 + (gx - sx0) * u, sy0 + (gy - sy0) * u; fr = int(t * 8) % 4
                else:
                    u = smooth((t - we) / max(0.2, t_out - we)); x, y = gx + (dcx - gx) * u, gy + (dcy + 40 - gy) * u; size = 1 - 0.8 * u; alpha = 1 - 0.7 * u; fr = int(t * 8) % 4
            else: x, y = sx0, sy0; fr = 4; y -= abs(math.sin(t * 5)) * 18 if t > D - 3 else 0       # last room: hops for joy
            if pi > 0 and t < t_in + 0.5: alpha *= (t - t_in) / 0.5
            spr, al = self.scouts[pi][fr]
            hh = hs_h * size * sc; ww = hh * spr.shape[1] / spr.shape[0]
            if hh < 3: continue
            s = cv2.resize(spr, (max(2, int(ww)), max(2, int(hh))), interpolation=cv2.INTER_AREA); a = cv2.resize(al[:, :, 0], (s.shape[1], s.shape[0]), interpolation=cv2.INTER_AREA)[:, :, None] * alpha
            ox, oy = int((x - x0) * sc - s.shape[1] / 2), int((y - y0) * sc - s.shape[0])
            ya0, xa0 = max(0, oy), max(0, ox); ya1, xa1 = min(H, oy + s.shape[0]), min(W, ox + s.shape[1])
            if ya1 > ya0 and xa1 > xa0:
                aa = a[ya0 - oy:ya1 - oy, xa0 - ox:xa1 - ox]
                out[ya0:ya1, xa0:xa1] = (out[ya0:ya1, xa0:xa1] * (1 - aa) + s[ya0 - oy:ya1 - oy, xa0 - ox:xa1 - ox] * aa).astype(np.uint8)

    def _pops(self, out, t, x0, y0, sc):
        """A ring of light pulses out of every picture the moment it is finished."""
        for te, (wx, wy) in self.pops:
            u = (t - te) / 0.6
            if 0 <= u <= 1:
                ov = out.copy(); cv2.circle(ov, (int((wx - x0) * sc), int((wy - y0) * sc)), int((40 + 150 * u) * sc), (60, 190, 255), max(2, int(5 * sc)), cv2.LINE_AA)
                a = 0.55 * (1 - u); out[:] = (out.astype(np.float32) * (1 - a) + ov.astype(np.float32) * a).astype(np.uint8)

    def _buddy(self, out, t, x0, y0, sc):
        """Pip stands in the empty bottom corner, reacts to the sentence and points at the newest picture."""
        newest = None
        for te, (wx, wy) in self.pops:
            if te <= t: newest = ((wx - x0) * sc, (wy - y0) * sc)
        if newest and not (0 <= newest[0] < W and 0 <= newest[1] < H): newest = None
        hop = 0.0
        for te in self.punches:
            u = (t - te) / 0.5
            if 0 <= u <= 1: hop = max(hop, math.sin(math.pi * u))
        bx, by, walk = W - 92, H - 40, None
        cuts = sorted([x for x in self.flips + self.dives + self.morphs] + [x + 0.5 for x in self.pans])
        for c in cuts:   # Pip walks off to the right as the room ends and comes in from the left in the next room
            if c - 0.75 <= t < c:
                u = (t - (c - 0.75)) / 0.75; bx = bx + (W + 110 - bx) * smooth(u); walk = t * 3.2; hop = max(hop, abs(math.sin(u * math.pi * 2)) * 0.5)
            elif c <= t < c + 1.0:
                u = (t - c) / 1.0; bx = -110 + (bx + 110) * smooth(u); walk = t * 3.2; hop = max(hop, abs(math.sin(u * math.pi * 2)) * 0.5)
        self.buddy.draw(out, bx, by, self._mood(t), t, point=newest if walk is None else None, hop=hop, walk=walk)

    def _mood(self, t):
        m = 'idle'
        for tt, mo in self.moods:
            if tt <= t: m = mo
            else: break
        return m

    def _punch(self, t):
        p = 0.0
        if CREATIVE:   # a zoom punch on every finished picture, a bigger one on big lines
            for te, amp in self.punches2:
                if te > t: break
                u = (t - te) / 0.42
                if 0 <= u <= 1: p = max(p, amp * math.sin(math.pi * u))
            return p
        for te in self.punches:
            if te > t: break
            u = (t - te) / 0.42
            if 0 <= u <= 1: p = max(p, 0.05 * math.sin(math.pi * u))
        return p

    def _pencil(self, out, tx, ty, hs):
        self.hand, self.hand_a = self.hands.get(self._mood(self._t), self.hands['idle'])
        hand = cv2.resize(self.hand, None, fx=hs, fy=hs, interpolation=cv2.INTER_AREA); ha = cv2.resize(self.hand_a, None, fx=hs, fy=hs, interpolation=cv2.INTER_AREA)
        ox, oy = int(tx - 34 * hs), int(ty - 34 * hs)
        hh, hw = hand.shape[:2]
        ya0, xa0 = max(0, oy), max(0, ox); ya1, xa1 = min(H, oy + hh), min(W, ox + hw)
        if ya1 > ya0 and xa1 > xa0:
            a = ha[ya0 - oy: ya1 - oy, xa0 - ox: xa1 - ox, None]
            out[ya0:ya1, xa0:xa1] = (out[ya0:ya1, xa0:xa1] * (1 - a) + hand[ya0 - oy: ya1 - oy, xa0 - ox: xa1 - ox] * a).astype(np.uint8)

    def _card(self, t, lines, t0, per, cover=False):
        import wb_cover
        """White card; each (text, colour, width fraction) line is written left to right by the pencil, one after another."""
        out = (self.cover_img.copy() if cover else np.full((H, W, 3), 255, np.uint8) + 0); n = len(lines); tip = None
        if not cover: out[:] = self.base[:H, :W][:, :, :] if False else np.array((250, 246, 234)[::-1], np.uint8)
        for k, (txt, col, wf) in enumerate(lines):
            lay = text_layer(txt, 4.0, 6); lw = int(W * wf); lay = cv2.resize(lay, (lw, max(8, int(lay.shape[0] * lw / lay.shape[1]))), interpolation=cv2.INTER_AREA)
            h, w = lay.shape; x = (W - w) // 2; y = int(H / 2 + (k - (n - 1) / 2) * (h + 70) - h / 2)
            if cover:
                px0, py0, px1, py1 = wb_cover.pill(VERT); lay = cv2.resize(lay, (int((px1 - px0) * 0.78), max(8, int(lay.shape[0] * (px1 - px0) * 0.78 / lay.shape[1]))), interpolation=cv2.INTER_AREA); h, w = lay.shape
                x = px0 + ((px1 - px0) - w) // 2; y = py0 + ((py1 - py0) - h) // 2
            u = smooth((t - t0 - k * per) / per)
            if u <= 0: continue
            c1 = max(1, int(u * w)); sub = lay[:, :c1].astype(np.float32) / 255.0
            reg = out[y:y + h, x:x + c1].astype(np.float32); colv = np.array(INK[col] if not cover else INK['k'], np.float32)[None, None, :]
            out[y:y + h, x:x + c1] = np.minimum(reg, sub[:, :, None] * 255 + (1 - sub[:, :, None]) * colv).astype(np.uint8)
            if u < 1.0 or k == n - 1: tip = (x + c1, y + h * 0.55)
        if tip: self._pencil(out, tip[0], tip[1], HS)
        return out

    def frame(self, t):
        if not self._prerolled: self._preroll()
        self._t = t
        self.advance(t)
        if CREATIVE: self._grow_splats(t)
        D = float(self.spec.get('duration', 0))
        if t < INTRO:
            return self._card(t, [(BRAND, 'k', 0.30 if not VERT else 0.56)], 0.2, 1.5, cover=True)
        if t >= D and not HOOK:
            return self._card(t, [('Subscribe', 'k', 0.52 if not VERT else 0.66), ('to ' + BRAND, 'a', 0.74 if not VERT else 0.88)], D + 0.1, 0.95)
        cx, cy, vw = self.camera(t); vh = vw * H / W
        x0, y0 = int(round(cx - vw / 2)), int(round(cy - vh / 2)); w, h = int(round(vw)), int(round(vh))
        x0 = max(0, min(self.world.shape[1] - w, x0)) if w <= self.world.shape[1] else 0
        y0 = max(0, min(self.world.shape[0] - h, y0)) if h <= self.world.shape[0] else 0
        if HOOK and w < W * 0.99:                                 # close-ups stay inside one room (no neighbour room at the edge)
            rx = min((int(cx) // W) * W, self.world.shape[1] - W); ry = min((int(cy) // H) * H, self.world.shape[0] - H)
            x0 = max(rx, min(rx + W - w, x0)); y0 = max(ry, min(ry + H - h, y0))
        crop = self.world[y0:y0 + h, x0:x0 + w]
        if CREATIVE: crop = self._alive_crop(crop.copy(), x0, y0, t)
        out = cv2.resize(crop, (W, H), interpolation=cv2.INTER_AREA if w > W else cv2.INTER_LINEAR)
        if self._head and t < STRONG_MOVE: out = self._strong_move(out, t)   # moves the picture only: Pip, logo and words stay still
        if self.vis > 0.03 and not (self._head and t <= self._head['end']):   # strong open: no pencil scribbling under the big words
            sc = W / vw; tx, ty = (self.tip[0] - x0) * sc, (self.tip[1] - y0) * sc
            off = (1 - smooth(self.vis)) * 320
            self._pencil(out, tx + off, ty + off, HS)
        self._pops(out, t, x0, y0, W / vw); self._scout(out, t, x0, y0, W / vw)
        for jt in getattr(self, 'jumps', []):
            if abs(t - jt) < 0.16:
                a = 1 - abs(t - jt) / 0.16; out = (out.astype(np.float32) * (1 - 0.85 * a) + 255 * 0.85 * a).astype(np.uint8)
        for jt in getattr(self, 'jumps', []):
            if jt + 0.1 < t < jt + 1.3:
                u = (t - jt - 0.1) / 1.2; a = 0.5 * (1 - smooth(u)); out = (out.astype(np.float32) * (1 - a) + np.array((60, 40, 70), np.float32) * a).astype(np.uint8)   # the room's light comes on
        if CREATIVE: self._buddy(out, t, x0, y0, W / vw)
        pz = self._punch(t)
        if pz > 0.002:
            ww, hh = int(W / (1 + pz)), int(H / (1 + pz)); xx0, yy0 = (W - ww) // 2, (H - hh) // 2
            out = cv2.resize(out[yy0:yy0 + hh, xx0:xx0 + ww], (W, H), interpolation=cv2.INTER_LINEAR)
        if CREATIVE:
            sh = 0.0
            for te in self.punches + self.dives:
                if 0 <= t - te < 0.35: sh = max(sh, 1 - (t - te) / 0.35)
            if sh > 0:   # a small camera shake on big moments
                Mx = np.float32([[1, 0, math.sin(t * 61) * 9 * sh], [0, 1, math.cos(t * 47) * 7 * sh]])
                out = cv2.warpAffine(out, Mx, (W, H), borderMode=cv2.BORDER_REPLICATE)
            for td in self.dives:
                if abs(t - td) < 0.12:
                    a = 1 - abs(t - td) / 0.12; out = (out.astype(np.float32) * (1 - 0.8 * a) + 255 * 0.8 * a).astype(np.uint8)
        if self._caps and not (self._head and t <= self._head['end'] + 0.35): self._caption(out, t)
        if self._head: self._headline(out, t)
        if self._tease: self._tease_draw(out, t)
        lx, ly = self.logo_xy; lh, lw = self.logo.shape
        reg = out[ly:ly + lh, lx:lx + lw].astype(np.float32); a = self.logo[:, :, None]
        out[ly:ly + lh, lx:lx + lw] = (reg * (1 - a) + np.array(INK['k'], np.float32) * a).astype(np.uint8)
        if CREATIVE:
            import wb_creative
            for tf in self.flips:
                if tf <= t < tf + 0.55:
                    # round 12: the page that turns must be the room we just left. A stale snapshot showed an older room
                    # (Dec 14 test, room 2 turned over instead of room 3), so a snapshot older than 0.2 s is rebuilt from the room.
                    old = self._flip_from
                    if old is None or tf - getattr(self, '_flip_from_t', -9.0) > 0.2:
                        pr = self.flip_room.get(tf, 0); rx, ry = (pr % COLS) * W, (pr // COLS) * H
                        old = self.world[ry:ry + H, rx:rx + W].copy()
                        self._flip_from, self._flip_from_t = old, tf
                    out = wb_creative.page_flip(old, out, smooth((t - tf) / 0.55))
            for tm in self.morphs:
                if tm <= t < tm + 0.5 and self._flip_from is not None:
                    out = wb_creative.morph(self._flip_from, out, smooth((t - tm) / 0.5))
            if not any(tf <= t < tf + 0.55 for tf in self.flips) and not any(tm <= t < tm + 0.5 for tm in self.morphs): self._flip_from, self._flip_from_t = out.copy(), t
        if HOOK and t > D + END - 0.45:   # the loop: the last frames melt into frame 1, so the replay has no visible jump
            if getattr(self, '_first', None) is None: self._first = Renderer(self.spec).frame(0.0)
            a = smooth((t - (D + END - 0.45)) / 0.4); out = (out.astype(np.float32) * (1 - a) + self._first.astype(np.float32) * a).astype(np.uint8)
        return out


def render(spec, out_mp4, audio=None, fps=FPS, progress=None, vertical=False):
    configure(vertical, max((len(p.get('items', [])) for p in spec.get('panels', [])), default=6)); r = Renderer(spec); dur = float(spec['duration']) + END
    cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '%dx%d' % (W, H), '-r', str(fps), '-i', '-']
    if audio: cmd += ['-i', str(audio)]
    if OUT != (W, H): cmd += ['-vf', 'scale=%d:%d:flags=lanczos' % OUT]
    cmd += ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p']
    if audio: cmd += ['-af', ('loudnorm=I=-14:TP=-1.5:LRA=11,' if CREATIVE else '') + 'apad'] + (['-ar', '48000'] if CREATIVE else []) + ['-c:a', 'aac', '-b:a', '160k', '-shortest']   # CREATIVE: voice clearly loud (-16 LUFS)   # -14 since 2026-12-19 (owner: Bella too low; was -16, builds measured -16.4 to -16.6 LUFS). -14 is the level YouTube plays at
    cmd += [str(out_mp4)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = int(dur * fps)
    try:
        for i in range(n):
            p.stdin.write(r.frame(i / fps).tobytes())
            if progress and i % 300 == 0: progress(i, n)
    finally:
        p.stdin.close(); p.wait()
    if p.returncode: raise RuntimeError('ffmpeg failed')
    if audio and CREATIVE: level_to(out_mp4)
    return out_mp4


def level_to(mp4, target=-14.0):
    """2026-12-20: MEASURE the finished file and raise it to the target with one gain and a limiter; picture untouched.
    Why: on 2026-12-19 the filter above was moved to loudnorm I=-14 and recorded as done, but nobody measured a build made
    with it. The first two such builds (run 50631237678, 2026-12-20) came out at -15.4 and -15.6 LUFS (metric: integrated
    loudness, ffmpeg ebur128): one-pass loudnorm holds back to protect peaks and lands about 1.5 below what it is asked.
    Instagram and TikTok take this file as it is, so the level has to be right HERE (YouTube uploads are also checked
    in tools/yt_direct.py louder()). Never fails a build: on any problem the file stays as rendered."""
    import re as _re, os as _os
    def _lufs(f):
        r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(f), '-vn', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True)
        m = _re.findall(r'I:\s+(-?\d+(?:\.\d+)?) LUFS', r.stderr); return float(m[-1]) if m else None
    try:
        was = _lufs(mp4)
        if was is None or was >= target - 0.5: print('SOUND %s LUFS, target %.0f: kept' % (was, target), flush=True); return
        tmp = str(mp4) + '.lvl.mp4'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(mp4), '-c:v', 'copy', '-af', 'volume=%.2fdB,alimiter=limit=0.84:level=false' % (target - was + 0.4),
                        '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', tmp], check=True)
        now = _lufs(tmp)
        if now is not None and now > was: _os.replace(tmp, str(mp4)); print('SOUND %.1f -> %.1f LUFS (target %.0f)' % (was, now, target), flush=True)
        else: _os.remove(tmp); print('SOUND %.1f LUFS: raise failed, kept as rendered' % was, flush=True)
    except Exception as e:
        print('SOUND step skipped:', str(e)[:120], flush=True)


if __name__ == '__main__':
    spec = json.loads(open(sys.argv[1]).read()); render(spec, sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
