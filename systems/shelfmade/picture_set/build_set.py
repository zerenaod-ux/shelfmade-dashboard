"""Builds the ShelfMade PICTURE SET (2026-12-22, drawings round 4). Run by hand when the set changes; the build never runs it.

  python systems/shelfmade/picture_set/build_set.py <folder of the unpacked npm package @tabler/icons>

Writes, next to this file:
  line_icons.json   the Tabler outline icons named in LINE below, flattened to pen strokes in the 100x100 icon box
  emoji_names.json  every emoji OBJECT the build's font can draw, by its plain CLDR name ('backpack', 'flashlight')

Sources and licences (checked 2026-12-22, see LICENCES.md in this folder):
  Tabler Icons 3.61.0, MIT licence (the LICENSE file inside the npm package @tabler/icons). Copied here as
  LICENSE-tabler-icons.txt, as the MIT licence asks.
  Emoji names: the Python package 'emoji' 2.16.0 (BSD licence), which carries the Unicode CLDR short names. Only the
  names are used. The pictures come from the Noto Color Emoji font already used by wb_emoji.py (SIL Open Font Licence 1.1).
Needs (on the machine that runs this tool only): pip install emoji svgelements
"""
import json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

# Tabler icon -> the everyday names of the thing it plainly shows. Every icon here was LOOKED AT on a contact sheet
# (round 4). An icon whose drawing is a screen symbol and not the thing (Tabler 'table' is a grid, 'switch' is two
# arrows) is not in this list on purpose.
LINE = {
    'desk': ['desk', 'writing desk'],
    'fence': ['fence', 'wooden fence', 'picket fence'],
    'stairs': ['stairs', 'staircase', 'stairway'],
    'lamp': ['lamp', 'floor lamp', 'table lamp', 'desk lamp'],
    'faucet': ['faucet', 'tap', 'water tap'],
    'pillow': ['pillow', 'cushion'],
    'podium': ['podium', 'lectern'],
    'picnic-table': ['picnic table'],
    'rocking-chair': ['rocking chair'],
    'treasure-chest': ['treasure chest', 'chest of gold'],
    'campfire': ['campfire', 'bonfire', 'camp fire'],
    'windmill': ['windmill'],
    'tower': ['tower', 'watchtower'],
    'building-lighthouse': ['lighthouse'],
    'building-bridge': ['bridge'],
    'building-tunnel': ['tunnel'],
    'barrel': ['barrel', 'cask'],
    'binoculars': ['binoculars'],
    'shovel': ['shovel', 'spade'],
    'chisel': ['chisel'],
    'trowel': ['trowel'],
    'treadmill': ['treadmill'],
    'barbell': ['barbell'],
    'dumbbell': ['dumbbell'],
    'helmet': ['helmet'],
    'sword': ['sword'],
    'horseshoe': ['horseshoe'],
    'acorn': ['acorn'],
    'iceberg': ['iceberg'],
    'twig': ['twig', 'branch'],
    'cane': ['cane', 'walking stick', 'walking cane'],
    'thermometer': ['thermometer'],
    'sunglasses': ['sunglasses'],
    'forklift': ['forklift'],
    'bulldozer': ['bulldozer'],
    'crane': ['construction crane'],
    'drone': ['drone'],
    'submarine': ['submarine'],
    'zeppelin': ['zeppelin', 'airship', 'blimp'],
    'wrecking-ball': ['wrecking ball'],
    'steering-wheel': ['steering wheel'],
    'propeller': ['propeller'],
    'engine': ['engine', 'motor', 'car engine'],
    'direction-sign': ['road sign', 'direction sign'],
    'traffic-cone': ['traffic cone'],
    'road': ['road', 'highway'],
    'grave': ['grave', 'gravestone', 'tombstone', 'headstone'],
    'satellite': ['satellite'],
    'windsock': ['windsock'],
    'cash-register': ['cash register'],
    'hanger': ['hanger', 'coat hanger', 'clothes hanger'],
    'perfume': ['perfume', 'perfume bottle'],
    'fridge': ['fridge', 'refrigerator'],
    'blender': ['blender'],
    'calculator': ['calculator'],
    'printer': ['printer'],
    'router': ['router', 'wifi router'],
    'outlet': ['outlet', 'power outlet', 'wall socket', 'socket'],
    'vinyl': ['vinyl record', 'record player record'],
    'wash-machine': ['washing machine'],
    'lawn-mower': ['lawn mower', 'lawnmower'],
    'microwave': ['microwave', 'microwave oven'],
    'mouse': ['computer mouse'],
    'device-projector': ['projector'],
    'device-cctv': ['security camera', 'surveillance camera'],
    'metronome': ['metronome'],
    'gavel': ['gavel', "judge's gavel", 'judge hammer'],
    'matchstick': ['matchstick', 'match'],
    'trash': ['trash can', 'trash bin', 'garbage can', 'dustbin', 'wastebasket', 'bin'],
    'vault': ['vault', 'bank vault', 'safe'],
    'building-cottage': ['barn'],
    'building-warehouse': ['warehouse'],
    'building-skyscraper': ['skyscraper'],
    'building-wind-turbine': ['wind turbine'],
    'building-arch': ['arch', 'archway'],
    'first-aid-kit': ['first aid kit', 'medical kit'],
    'flask': ['flask', 'lab flask'],
    'tornado': ['tornado', 'twister', 'whirlwind'],
    'cloud-fog': ['fog', 'mist'],
    'wind': ['wind', 'gust', 'breeze', 'headwind'],
    'cloud-rain': ['rain', 'rain cloud'],
    'olympic-torch': ['torch', 'flaming torch'],
    'cube': ['cube'],
    'pyramid': ['pyramid'],
    'sphere': ['sphere'],
    'cone': ['cone'],
    'cylinder': ['cylinder'],
    'prism-light': ['prism'],
    'certificate': ['certificate', 'diploma'],
    'contract': ['contract'],
    'rubber-stamp': ['rubber stamp'],
    'ripple': ['waves', 'ripple', 'wave'],
    'tabs': ['browser tabs', 'tabs', 'open tabs'],
    'browser': ['browser', 'browser window', 'web page', 'website'],
    'weight': ['weight', 'iron weight'],
    'lifebuoy': ['lifebuoy', 'life ring', 'life preserver'],
    'gauge': ['gauge', 'dial', 'speedometer'],
    'filter': ['funnel'],
    'fingerprint': ['fingerprint'],
    'barcode': ['barcode'],
    'spray': ['spray bottle', 'spray can'],
    'device-gamepad': ['game controller', 'gamepad'],
    'presentation': ['flip chart', 'presentation board'],
    'tip-jar': ['tip jar'],
    'air-balloon': ['hot air balloon'],
    'wheel': ['wheel'],
    'bucket': ['bucket', 'pail'],
    'candle': ['candle'],
    'tent': ['tent'],
    'feather': ['feather', 'quill'],
    'anchor': ['anchor'],
    'ladder': ['ladder'],
    'door': ['door'],
    'window': ['window'],
    'wall': ['brick wall'],
    'armchair': ['armchair'],
    'sofa': ['sofa', 'couch'],
    'bed': ['bed'],
    'compass': ['compass'],
    'hourglass': ['hourglass'],
    'key': ['key'],
    'lock': ['lock', 'padlock'],
    'hammer': ['hammer'],
    'axe': ['axe'],
    'shield': ['shield'],
    'crown': ['crown'],
    'telescope': ['telescope'],
    'microscope': ['microscope'],
    'magnet': ['magnet'],
    'scissors': ['scissors'],
    'ruler': ['ruler'],
    'pencil': ['pencil'],
    'umbrella': ['umbrella'],
    'trophy': ['trophy'],
    'rocket': ['rocket'],
    'sailboat': ['sailboat', 'sailing boat'],
    'mountain': ['mountain'],
    'bell': ['bell'],
    'flag': ['flag'],
    'map': ['map'],
    'globe': ['globe'],
    'book': ['book', 'open book'],
    'books': ['books', 'stack of books'],
    'briefcase': ['briefcase'],
    'wallet': ['wallet'],
    'coin': ['coin'],
    'backpack': ['backpack', 'rucksack'],
    'shoe': ['shoe'],
    'shirt': ['shirt'],
    'tie': ['necktie', 'tie'],
    'eyeglass': ['glasses', 'eyeglasses', 'spectacles'],
    'tree': ['tree'],
    'leaf': ['leaf'],
    'seedling': ['seedling', 'sprout'],
    'flower': ['flower'],
    'cactus': ['cactus'],
    'bulb': ['light bulb', 'lightbulb', 'bulb'],
    'plug': ['plug', 'power plug'],
    'battery': ['battery'],
    'camera': ['camera'],
    'microphone': ['microphone'],
    'headphones': ['headphones'],
    'device-tv': ['tv', 'television'],
    'device-laptop': ['laptop'],
    'device-mobile': ['phone', 'smartphone', 'mobile phone', 'cell phone'],
    'keyboard': ['keyboard'],
    'bottle': ['bottle'],
    'mug': ['mug'],
    'cup': ['cup'],
    'bowl': ['bowl'],
    'bread': ['bread', 'loaf of bread'],
    'apple': ['apple'],
    'egg': ['egg'],
    'fish': ['fish'],
    'butterfly': ['butterfly'],
    'spider': ['spider'],
    'horse': ['horse'],
    'dog': ['dog'],
    'cat': ['cat'],
    'skull': ['skull'],
    'bone': ['bone'],
    'brain': ['brain'],
    'heart': ['heart'],
    'eye': ['eye'],
    'ear': ['ear'],
    'home': ['house', 'home'],
    'building': ['office building', 'building'],
    'building-castle': ['castle'],
    'building-church': ['church'],
    'building-factory': ['factory'],
    'building-bank': ['bank building'],
    'building-stadium': ['stadium'],
    'school': ['graduation cap', 'mortarboard'],
    'car': ['car'],
    'bus': ['bus'],
    'train': ['train'],
    'plane': ['plane', 'airplane'],
    'ship': ['ship'],
    'bike': ['bike', 'bicycle'],
    'truck': ['truck'],
    'tractor': ['tractor'],
    'helicopter': ['helicopter'],
    'parachute': ['parachute'],
    'sun': ['sun'],
    'moon': ['moon'],
    'cloud': ['cloud'],
    'snowflake': ['snowflake'],
    'rainbow': ['rainbow'],
    'flame': ['flame', 'fire'],
    'clock': ['clock'],
    'calendar': ['calendar'],
    'mail': ['envelope', 'letter'],
    'mailbox': ['mailbox'],
    'news': ['newspaper'],
    'notebook': ['notebook'],
    'clipboard': ['clipboard'],
    'folder': ['folder'],
    'paperclip': ['paperclip', 'paper clip'],
    'receipt': ['receipt'],
    'ticket': ['ticket'],
    'gift': ['gift', 'present'],
    'shopping-cart': ['shopping cart'],
    'package': ['package', 'parcel'],
    'box': ['box', 'cardboard box'],
    'basket': ['basket'],
    'scale': ['scales', 'balance scale', 'scale'],
    'target': ['target', 'bullseye'],
    'dice': ['dice', 'die'],
    'puzzle': ['puzzle piece', 'jigsaw piece'],
    'chess': ['chess pawn', 'chess piece', 'pawn'],
    'chess-king': ['chess king'],
    'chess-knight': ['chess knight'],
    'masks-theater': ['theater masks', 'theatre masks', 'masks', 'mask'],
    'palette': ['palette', 'paint palette'],
    'brush': ['paintbrush', 'brush'],
    'yarn': ['yarn', 'ball of yarn'],
    'piano': ['piano'],
    'robot': ['robot'],
    'ghost': ['ghost'],
    'pill': ['pill'],
    'stethoscope': ['stethoscope'],
    'bandage': ['bandage'],
    'crutches': ['crutches'],
    'wheelchair': ['wheelchair'],
    'atom': ['atom'],
    'planet': ['planet'],
    'comet': ['shooting star', 'comet'],
    'ufo': ['ufo'],
    'bomb': ['bomb'],
    'swords': ['crossed swords', 'swords'],
    'bow': ['bow and arrow', 'bow'],
    'tool': ['wrench', 'spanner'],
    'plant': ['plant', 'potted plant'],
    'droplet': ['drop', 'water drop', 'droplet'],
    'salt': ['salt shaker', 'salt'],
    'milk': ['milk carton', 'milk'],
    'glass': ['drinking glass', 'glass of water'],
    'paw': ['paw print', 'paw'],
}

# emoji that are not objects a pen should pick by NAME (symbols, signs, buttons, faces, people, flags)
NAME_SKIP = re.compile(r"\b(button|symbol|arrow|keycap|flag|square|circle|diamond|triangle|o’clock|o'clock|thirty|skin tone|mark|exclamation|"
                       r"question|japanese|sign|face|person|man|woman|men|women|boy|girl|people|family|couple|hand|hands|finger|fingers|fist|thumbs|"
                       r"index|heart|zodiac|aries|taurus|gemini|cancer|leo|virgo|libra|scorpio|sagittarius|capricorn|aquarius|pisces|ophiuchus|"
                       r"moon face|sun with face|wind face|medium|large|small|input|id|ok|new|free|cool|up!|sos|vs|atm|wc|ng|cl|soon|top|end|back|on!|"
                       r"cross|prohibited|no |non-|not |warning|restroom|baggage|customs|passport|litter|water closet|cinema|signal|vibration|"
                       r"mobile phone off|dotted|shuffle|repeat|play|pause|stop|record|eject|fast|reverse|next|last|bright|dim|multiply|plus|minus|divide|"
                       r"infinity|currency|trade|copyright|registered|part alternation|eight|hundred|1st|2nd|3rd|silhouette|speaking|mahjong|joker|"
                       r"flower playing|chart|medical|recycling|fleur|trident|name badge|beginner|hollow|check|cross mark|curly|double|wavy|"
                       r"tm|bust|busts|footprints|superhero|supervillain|mage|fairy|vampire|merperson|elf|genie|zombie|troll|baby|child|adult|older)\b")


def flatten(svg_path, n_curve=10):
    """One Tabler svg file -> pen strokes [[(x, y), ...], ...] in the 100x100 box (the icon is 24x24)."""
    from svgelements import SVG, Path as SPath, Shape, Move, Close, Line
    out = []
    for el in SVG.parse(str(svg_path)).elements():
        if not isinstance(el, Shape): continue
        if str(getattr(el, 'stroke', '') or '').lower() in ('none', '') and el.values.get('stroke') == 'none': continue   # Tabler's invisible 24x24 box
        p = SPath(el)
        cur = []
        for seg in p:
            if isinstance(seg, Move):
                if len(cur) > 1: out.append(cur)
                cur = [(seg.end.x, seg.end.y)]
                continue
            if isinstance(seg, (Line, Close)):
                if seg.end is not None: cur.append((seg.end.x, seg.end.y))
                continue
            length = seg.length(error=1e-3) or 0.0
            k = max(3, min(24, int(length * 2.5)))
            for i in range(1, k + 1):
                pt = seg.point(i / k); cur.append((pt.x, pt.y))
        if len(cur) > 1: out.append(cur)
    S = 100.0 / 24.0
    res = []
    out = [st for st in out if not (len(st) >= 4 and {(round(x), round(y)) for x, y in st} <= {(0, 0), (24, 0), (24, 24), (0, 24)})]   # the box again, by shape
    for st in out:
        pts = [(round(x * S, 1), round(y * S, 1)) for x, y in st]
        ded = [pts[0]] + [b for a, b in zip(pts, pts[1:]) if a != b]
        if len(ded) > 1: res.append(ded)
        elif len(ded) == 1:                       # a dot (a Tabler 'M x y h.01'): a tiny stroke the pen can make
            x, y = ded[0]; res.append([(x, y), (x + 0.6, y)])
    return res


def build_line(pkg):
    icons = json.loads((Path(pkg) / 'icons.json').read_text())
    out, missing = {}, []
    for name, things in LINE.items():
        if not things: continue
        f = Path(pkg) / 'icons' / 'outline' / (name + '.svg')
        if name not in icons or not f.exists(): missing.append(name); continue
        out[name] = {'things': things, 'strokes': flatten(f)}
    (HERE / 'line_icons.json').write_text(json.dumps({'source': 'Tabler Icons %s (MIT), outline style, flattened by build_set.py' % json.loads((Path(pkg) / 'package.json').read_text())['version'],
                                                      'icons': out}, separators=(',', ':')))
    (HERE / 'LICENSE-tabler-icons.txt').write_text((Path(pkg) / 'LICENSE').read_text())
    return out, missing


def build_emoji():
    import emoji
    sys.path.insert(0, str(HERE.parents[2]))
    import wb_emoji
    out, bad = {}, 0
    for ch, d in emoji.EMOJI_DATA.items():
        if d.get('status', 2) > 2 or len(ch.replace('\ufe0f', '')) != 1: continue       # fully qualified single code point only
        name = d['en'].strip(':').replace('_', ' ').replace('-', ' ').lower()
        if NAME_SKIP.search(name) or not re.fullmatch(r"[a-z' ]+", name): continue
        c = ord(ch[0])
        if 0x1F600 <= c <= 0x1F64F or 0x1F1E6 <= c <= 0x1F1FF or (c < 0x2600 and not 0x231A <= c <= 0x23FF): continue   # 231A-23FF: watch, hourglass, alarm clock, stopwatch, keyboard
        try:
            ic = wb_emoji.icon(ch)
            if not ic['strokes'] and not ic['fills']: raise ValueError
        except Exception:
            bad += 1; continue
        out.setdefault(name, ch)
    (HERE / 'emoji_names.json').write_text(json.dumps({'source': "CLDR short names from the Python package 'emoji' %s; only emoji the Noto Color Emoji font drew on the build date" % emoji.__version__,
                                                       'names': out}, ensure_ascii=False, indent=0))
    return out, bad


if __name__ == '__main__':
    line, missing = build_line(sys.argv[1])
    print('line icons', len(line), 'missing', missing)
    em, bad = build_emoji()
    print('emoji names', len(em), 'not drawable here', bad)
