"""How It Ticks 3D: scenes from ready parts (2026-12-27). The PLAN half: pure Python, no Blender, so it runs anywhere.

WHY. Until now every film's picture was a hand-written Blender file (48 of them). A person had to place each part and
each camera by feel, and the faults the owner found came from exactly that: parts cut by the frame edge, one part
standing between the camera and the part the film talks about, opening shots of an empty wall (doorbell, his review of
2026-12-27, FUTURE-PLAN 16). From now a film can be DESCRIBED instead: `motion_modal/scenes/<topic>.scene.json` lists
the parts with their measures, the groups that move, what each beat shows and which part it is about. This file reads
that description, works out every camera from the parts' sizes, and checks the result before anything is rendered.
`ht3d_compile.py` then builds it in Blender with the same kit the hand-written scenes use (ht3d_build / ht3d_common),
so the look, the camera plan, the gates and the delivery are all unchanged. Geary Town's scene compiler (2026-12-26)
is the model. The 48 hand-written scenes stay as they are.

THE SCENE FILE (metres, z is up, the camera's home side is -y):
  "studio":    {"floor": [r,g,b], "back": [r,g,b], "size": 0.6, "power": 1.1}
  "materials": {"steel": {"kind": "brushed", "col": [r,g,b]}, ...}     kind: mat | brushed | plastic | xray | glow
  "groups":    [{"name": "lever", "at": [x,y,z], "in": "other group"}]  a pivot: what is "in" it turns and slides with it
  "parts":     [{"name": "handle", "kind": "box", "at": [x,y,z], "size": [x,y,z], "mat": "red", "in": "lever"}]
               kind box: size | cyl: r, len, axis | ball: r | coil: r, len, turns, wire, axis (starts at "at", runs along
               +axis) | gear: r, teeth, th, axis | tube: pts, r.   "cover": true = a see-through shell (material kind xray).
               "at" is always the place in the WORLD at rest. "touches": [names] = parts this one may sit inside.
  "order":     the beats, the same names and order as the script's beats
  "beats":     {"<beat>": {"about": [parts or groups], "view": "whole" | "close", "side": [x,y,z] (optional),
                           "moves": [{"what": name, "do": "appear", "at": 0.2},
                                     {"what": name, "do": "slide", "by": [x,y,z], "from": 0.2, "to": 0.6, "stay": true},
                                     {"what": name, "do": "swing", "axis": "y", "deg": 30, "from": 0.2, "to": 0.5},
                                     {"what": name, "do": "spin", "axis": "z", "turns": 2},
                                     {"what": name, "do": "shake", "axis": "y", "deg": 4, "at": 0.3, "dur": 0.8},
                                     {"what": name, "do": "stretch", "axis": "x", "to": 1.4, "from": 0.2, "to_at": 0.6},
                                     {"what": name, "do": "flash", "from": 0.3, "to": 0.7},
                                     {"what": name, "do": "hide", "at": 0.5}]}}
               appear: seen from then on. flash: seen only in that window (a spark). hide: gone from "at" to the beat's end.
               A part with an appear or flash move is not seen before it; a part with neither is always seen.
               from/to/at are fractions of the beat. A move without "stay" goes back to rest in the beat's last 15 percent.
               "stay": true keeps it; "until": "<beat>" lets it go back when that beat starts.

WHAT THE DRY RUN CHECKS (tools/ht3d_dry_run.py; 0 problems before any render):
  1  the file is whole: every beat of the script is described, every name exists, measures are positive
  2  no people: no part, group or material is named like a hand, finger, person, face, arm or body
  3  nothing sits inside another part (unless "touches" says so or one of them is a cover)
  4  the first shot shows the WHOLE machine, and in the wide shots of a whole-machine beat it fills at least half of the
     picture's width or height (the film's very last shot pulls far back and is not counted)
  5  in every shot the parts the beat is about are fully inside the picture, at the closest the camera gets
  6  those parts are big enough: at least a quarter of the picture at the widest the camera stands in that beat
  7  no solid part stands between the camera and the part the beat is about (covers are taken off in close-ups)
  8  every beat has something moving
  10 nothing hangs in the air: in every beat each solid part reaches the ground through parts that touch (glow parts are let off)
  9  colour: the floor and the back wall are coloured, not grey, and at least three of the parts' materials are strongly
     coloured (a film of grey blocks on a grey floor was the first thing the writer made: stapler, look-only 52191771678)
"""
import json, math, os

try: import ht3d_camplan as camplan
except Exception: from . import ht3d_camplan as camplan   # noqa

HERE = os.path.dirname(os.path.abspath(__file__))
ASPECT = 720. / 1280.            # picture width / height (a tall Short)
SENSOR = 36.                     # mm, on the picture's longer side (Blender's default, sensor fit AUTO)
EDGE = .90                       # a part counts as "inside the picture" within this share of the half picture
MIN_WHOLE, MIN_ABOUT = .5, 1 / 4.     # MIN_WHOLE was 1/3 until the first real frames: a third of the picture's width is a small machine
# whole words of a name (split at _), so 'handle' and 'armature' are fine and 'hand' and 'arm' are not
# 2026-12-27, live writer run 52190459038: 'arm', 'body' and 'head' were here and refused lever_arm, body_paint and top_arm,
# which are machine parts. A machine has arms, a body and a head; it has no hand, finger or face.
BAD_NAMES = ('hand', 'hands', 'finger', 'fingers', 'thumb', 'thumbs', 'person', 'people', 'human', 'face', 'man', 'woman', 'child', 'kid', 'palm')
KINDS = ('box', 'cyl', 'ball', 'coil', 'gear', 'tube')
DOES = ('appear', 'flash', 'slide', 'swing', 'spin', 'shake', 'stretch', 'hide')
# camera sides tried for a shot, in this order; the first with nothing in the way wins (home side first)
SIDES = ((.55, -.75, .36), (-.55, -.75, .36), (.2, -.9, .25), (-.2, -.9, .25), (.75, -.5, .45), (-.75, -.5, .45), (.35, -.6, .72), (0, -.95, .3))


def ss(x): x = max(0., min(1., x)); return x * x * (3 - 2 * x)
def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def mul(a, k): return (a[0] * k, a[1] * k, a[2] * k)
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def length(a): return math.sqrt(dot(a, a))
def unit(a): n = length(a) or 1.; return (a[0] / n, a[1] / n, a[2] / n)
def lerp(a, b, u): return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u)


def scene_path(topic): return os.path.join(HERE, topic + '.scene.json')
def script_path(topic): return os.path.join(HERE, '..', '..', 'scripts', 'ht3d', topic + '.json')
def load(topic): return json.load(open(scene_path(topic)))


def half(p):
    """Half sizes (x, y, z) of a part's box at rest, and where its middle is."""
    k = p['kind']; at = tuple(p.get('at', (0, 0, 0))); ax = 'xyz'.index(p.get('axis', 'z'))
    if k == 'box': return tuple(s / 2. for s in p['size']), at
    if k == 'ball': return (p['r'],) * 3, at
    if k in ('cyl', 'gear'):
        h = [p['r']] * 3; h[ax] = (p['len'] if k == 'cyl' else p['th']) / 2.; return tuple(h), at
    if k == 'coil':
        h = [p['r'] + p['wire']] * 3; h[ax] = p['len'] / 2.; mid = list(at); mid[ax] += p['len'] / 2.; return tuple(h), tuple(mid)
    if k == 'tube':
        lo = [min(q[i] for q in p['pts']) - p['r'] for i in range(3)]; hi = [max(q[i] for q in p['pts']) + p['r'] for i in range(3)]
        return tuple((hi[i] - lo[i]) / 2. for i in range(3)), tuple((hi[i] + lo[i]) / 2. for i in range(3))
    raise ValueError('unknown kind %r' % k)


def box_of(p):
    h, c = half(p); return sub(c, h), add(c, h)


def boxes_of(p):
    """The boxes a part can block a sight line with. A tube is one box per stretch, not one box round all of it."""
    if p['kind'] != 'tube': return [box_of(p)]
    r = p['r']; out = []
    for a, b in zip(p['pts'], p['pts'][1:]):
        out.append((tuple(min(a[i], b[i]) - r for i in range(3)), tuple(max(a[i], b[i]) + r for i in range(3))))
    return out


def seen_in(scene, beat):
    """Names of the parts that are in the picture during a beat: not a spark that only flashes, not a part that appears later."""
    order = scene['order']; bi = order.index(beat); gone = set()
    for i, b in enumerate(order):
        for m in scene['beats'].get(b, {}).get('moves', []):
            if m['do'] == 'flash' or (m['do'] == 'appear' and i > bi): gone.add(m['what'])
    for b in order[:bi + 1]:
        for m in scene['beats'].get(b, {}).get('moves', []):
            if m['do'] == 'appear': gone.discard(m['what']) if not any(mm['do'] == 'flash' and mm['what'] == m['what'] for bb in order for mm in scene['beats'].get(bb, {}).get('moves', [])) else None
    hidden = {p['name'] for g in gone for p in members(scene, g)}
    return {p['name'] for p in scene['parts']} - hidden


def members(scene, name):
    """The parts a name stands for: the part itself, or every part in that group (and in groups inside it)."""
    parts = {p['name']: p for p in scene['parts']}
    if name in parts: return [parts[name]]
    inside = {name}; grew = True
    while grew:
        grew = False
        for g in scene.get('groups', []):
            if g.get('in') in inside and g['name'] not in inside: inside.add(g['name']); grew = True
    return [p for p in scene['parts'] if p.get('in') in inside]


def union(parts):
    bs = [box_of(p) for p in parts]
    return tuple(min(b[0][i] for b in bs) for i in range(3)), tuple(max(b[1][i] for b in bs) for i in range(3))


def corners(b):
    lo, hi = b; return [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]


def is_cover(scene, p): return bool(p.get('cover')) or scene['materials'].get(p.get('mat'), {}).get('kind') == 'xray'


# ---------------------------------------------------------------------------------------------------------------------
# the camera, exactly as ht3d_build.shot + ht3d_build.cam_v2 + ht3d_camplan.factors move it (same numbers, no Blender)
# ---------------------------------------------------------------------------------------------------------------------
def camera_at(shot, bi, n, si, v, key, idea, seed, cuts=3):
    """Where the camera really is for beat bi, sub-shot si, v through it. shot = (p0, p1, look, lens)."""
    p0, p1, look, lens0 = shot
    a, c = (si + .15) / cuts, (si + .85) / cuts; w = a + (c - a) * v
    pos, lens = lerp(p0, p1, w), lens0
    if si % 2: pos, lens = lerp(look, pos, .72), lens * 1.25
    u = (si + v) / cuts
    f = camplan.factors(bi, n, si, cuts, v, u, key, idea, seed, wide=True)
    d = sub(pos, look); D = length(d)
    if f['top']: d = lerp(d, (0, -.12 * D, D), f['top'])
    if f['orbit']:
        r = math.radians(f['orbit']); d = (d[0] * math.cos(r) - d[1] * math.sin(r), d[0] * math.sin(r) + d[1] * math.cos(r), d[2])
    d = mul(d, f['dist'])
    if f['side']:
        right = cross(d, (0, 0, 1))
        if length(right) > 1e-6: d = add(d, mul(unit(right), f['side'] * length(d)))
    if look[2] + d[2] < .02: d = (d[0], d[1], .02 - look[2])
    return add(look, d), look, lens * f['lens']


def on_screen(pos, look, lens, pt):
    """A point's place in the picture: (x, y) with the picture's edges at -1 and 1, and how far in front it is."""
    fwd = unit(sub(look, pos)); right = unit(cross(fwd, (0, 0, 1))) if abs(fwd[2]) < .999 else (1, 0, 0); up = cross(right, fwd)
    r = sub(pt, pos); z = dot(r, fwd)
    if z <= 1e-6: return (9., 9., z)
    ty = (SENSOR / 2.) / lens; tx = ty * ASPECT
    return (dot(r, right) / z / tx, dot(r, up) / z / ty, z)


def framing(pos, look, lens, b):
    """(is every corner inside the picture, share of the picture the box takes on its bigger side)."""
    pts = [on_screen(pos, look, lens, c) for c in corners(b)]
    inside = all(abs(p[0]) <= EDGE and abs(p[1]) <= EDGE and p[2] > 0 for p in pts)
    wx = (max(p[0] for p in pts) - min(p[0] for p in pts)) / 2.; wy = (max(p[1] for p in pts) - min(p[1] for p in pts)) / 2.
    return inside, max(wx, wy)


def hits(a, b, box):
    """Does the straight line from a to b pass through the box (slab test)?"""
    lo, hi = box; t0, t1 = 0., 1.
    for i in range(3):
        d = b[i] - a[i]
        if abs(d) < 1e-12:
            if a[i] < lo[i] or a[i] > hi[i]: return False
            continue
        u0, u1 = (lo[i] - a[i]) / d, (hi[i] - a[i]) / d
        if u0 > u1: u0, u1 = u1, u0
        t0, t1 = max(t0, u0), min(t1, u1)
        if t0 > t1: return False
    return t1 - t0 > 1e-9


def covered(scene, pos, about, others):
    """Share of the about-box's sight lines that a solid part blocks (middle and the middle of each face)."""
    lo, hi = about; mid = lerp(lo, hi, .5)
    pts = [mid] + [tuple((lo[i] if s < 0 else hi[i]) if i == ax else mid[i] for i in range(3)) for ax in range(3) for s in (-1, 1)]
    pts = [lerp(p, mid, .15) for p in pts]          # just inside the faces, so a neighbour that only touches does not count
    blocked = 0
    for p in pts:
        if any(hits(pos, lerp(pos, p, .97), bx) for o in others for bx in boxes_of(o)): blocked += 1
    return blocked / float(len(pts))


def samples(cuts=3):
    return [(si, v) for si in range(cuts) for v in (0., .25, .5, .75, 1.)]


def plan(scene, script, topic=None):
    """Work out every beat's shot. Returns ({beat: (p0, p1, look, lens)}, report lines, problems)."""
    order = scene['order']; n = len(order); cuts = 3
    kw = [k.get('beat') for k in (script.get('keywords') or []) if k.get('beat') in order]
    key = order.index(kw[0]) if kw else n // 2
    idea = script.get('visual_idea'); seed = camplan.seed_of(topic or script.get('topic'))
    solid = [p for p in scene['parts'] if not is_cover(scene, p)]
    whole = union(solid or scene['parts'])
    shots, report, problems = {}, [], []
    for bi, b in enumerate(order):
        spec = scene['beats'].get(b, {})
        view = spec.get('view') or ('whole' if bi in (0, n - 1) else 'close')
        names = spec.get('about') or []
        about_parts = [p for nm in names for p in members(scene, nm)] or solid
        about = whole if view == 'whole' else union(about_parts)
        ids = {p['name'] for p in about_parts} if view != 'whole' else {p['name'] for p in solid}
        # in a close-up the covers are gone (CLEAR CLOSE-UPS rule), in a whole view they are see-through: neither blocks
        there = seen_in(scene, b)
        others = [p for p in solid if p['name'] not in ids and p['name'] in there]
        look = lerp(about[0], about[1], .5)
        size = max(about[1][i] - about[0][i] for i in range(3))
        lens = 40. if view == 'whole' else 55.
        sides = ([tuple(spec['side'])] if spec.get('side') else []) + [SIDES[(i + bi) % len(SIDES)] for i in range(len(SIDES))]
        best = None
        for side in sides:
            dirn = unit(side); d = max(size * 1.2, .02)
            # 2026-12-27, first real frames (look-only 52191505473, light_switch): the whole-machine beats were fitted so the WHOLE
            # machine stayed inside the picture even in the beat's middle shot, which stands 1.74 times closer. So the wide
            # shots stood that much too far back and the machine was a small thing on a big floor for the film's first 7
            # seconds: the empty opening the owner refused on the doorbell. Now a whole-machine beat fits the whole machine in
            # its WIDE shots (first and last of the three) and only the parts the beat is about in its middle, closer shot.
            sm = samples(cuts); inner = union(about_parts) if (view == 'whole' and names) else None
            def inside_all(cams):
                if view != 'whole': return all(framing(c[0], c[1], c[2], about)[0] for c in cams)
                return all(framing(c[0], c[1], c[2], about)[0] for c, (si, v) in zip(cams, sm) if si % 2 == 0) and \
                    (inner is None or all(framing(c[0], c[1], c[2], inner)[0] for c, (si, v) in zip(cams, sm) if si % 2))
            for _ in range(80):                                   # step back until the parts are inside
                shot = (add(look, mul(dirn, d * 1.06)), add(look, mul(dirn, d)), look, lens)
                cams = [camera_at(shot, bi, n, si, v, key, idea, seed, cuts) for si, v in sm]
                if inside_all(cams): break
                d *= 1.07
            else:
                continue
            if view == 'whole':    # how big the machine is in the wide shots; the film's very last shot pulls far back and is judged apart
                fr = [framing(c[0], c[1], c[2], about)[1] for c, (si, v) in zip(cams, sm) if si % 2 == 0 and not (bi == n - 1 and si == cuts - 1)]
            else:
                fr = [framing(c[0], c[1], c[2], about)[1] for c in cams]
            cov = max(covered(scene, c[0], about, others) for c in cams) if others else 0.
            cand = (cov, -min(fr), shot, min(fr), max(fr), side)
            if best is None or cand[:2] < best[:2]: best = cand
            if cov == 0.: break
        if best is None:
            problems.append('beat %s: no camera place keeps %s inside the picture' % (b, ', '.join(names) or 'the machine')); continue
        cov, _, shot, smin, smax, side = best
        shots[b] = shot
        report.append('%-12s %-5s about %-28s side (%.2f, %.2f, %.2f)  distance %.3f m  fills %2.0f%% to %2.0f%% of the picture  covered %2.0f%%'
                      % (b, view, ', '.join(names) or 'whole machine', side[0], side[1], side[2], length(sub(shot[1], look)), smin * 100, smax * 100, cov * 100))
        need = MIN_WHOLE if view == 'whole' else MIN_ABOUT
        if smin < need:
            problems.append('beat %s: %s fills only %.0f%% of the picture at its widest (at least %.0f%%)' % (b, ', '.join(names) or 'the whole machine', smin * 100, need * 100))
        if cov > .30:
            problems.append('beat %s: a solid part stands between the camera and %s from every side tried (%.0f%% of its sight lines)' % (b, ', '.join(names) or 'the machine', cov * 100))
    return shots, report, problems


FLOAT_GAP = .002     # metres: parts this near count as touching


def floating(scene, solid):
    """Check 10 (2026-12-29): nothing hangs in the air. In every beat each solid part that is in the picture must reach the
    ground through parts that touch (within FLOAT_GAP), at rest. Glowing parts (a spark, a stream, a trace line) are let off.
    Why: soap_pump's first look in the sunny world (run 52556923091) passed every gate and showed a piston, a ball and a ring
    hanging over a table, because the see-through tube and chamber that joined them are taken off in close-ups."""
    out = []; told = set()
    real = [p for p in solid if scene['materials'].get(p.get('mat'), {}).get('kind') != 'glow']
    def near(a, b):
        return any(all(lo1[i] - FLOAT_GAP <= hi2[i] and lo2[i] - FLOAT_GAP <= hi1[i] for i in range(3))
                   for lo1, hi1 in boxes_of(a) for lo2, hi2 in boxes_of(b))
    for b in scene.get('order', []):
        seen = seen_in(scene, b); here = [p for p in real if p['name'] in seen]
        held = {p['name'] for p in here if min(lo[2] for lo, _ in boxes_of(p)) <= FLOAT_GAP}
        grew = True
        while grew:
            grew = False
            for p in here:
                if p['name'] not in held and any(q['name'] in held and near(p, q) for q in here): held.add(p['name']); grew = True
        for p in here:
            if p['name'] not in held and p['name'] not in told:
                told.add(p['name'])
                out.append('beat %s: %s hangs in the air (nothing solid joins it to the ground); a see-through cover does not count, it is taken off in close-ups' % (b, p['name']))
    return out


def check(scene, script, topic=None):
    """Every problem of a scene description, as plain sentences. Empty list = good to render."""
    out = []
    parts = {}; groups = {g['name']: g for g in scene.get('groups', [])}
    for p in scene.get('parts', []):
        nm = p.get('name', '?')
        if nm in parts or nm in groups: out.append('the name %s is used twice' % nm)
        parts[nm] = p
        if p.get('kind') not in KINDS: out.append('part %s: unknown kind %r' % (nm, p.get('kind'))); continue
        if p.get('mat') not in scene.get('materials', {}): out.append('part %s: material %r is not in "materials"' % (nm, p.get('mat')))
        if p.get('in') and p['in'] not in groups: out.append('part %s: its group %r does not exist' % (nm, p['in']))
        try:
            h, _ = half(p)
            if min(h) <= 0: out.append('part %s: a measure is zero or negative' % nm)
        except Exception as e: out.append('part %s: measures missing (%s)' % (nm, e))
        if p.get('cover') and scene.get('materials', {}).get(p.get('mat'), {}).get('kind') != 'xray':
            out.append('part %s: a cover must use a material of kind xray, so close-ups can take it off' % nm)
    for g in groups.values():
        if g.get('in') and g['in'] not in groups: out.append('group %s: its group %r does not exist' % (g['name'], g['in']))
    for nm in list(parts) + list(groups) + list(scene.get('materials', {})):
        if any(w in BAD_NAMES for w in nm.lower().split('_')): out.append('%s: named like a person or a hand; How It Ticks shows no people and no hands' % nm)
    if out: return out
    beats = [b.get('action') for b in script.get('beats', [])]
    if scene.get('order') != beats: out.append('"order" must be the script\'s beats in the same order: %s' % ', '.join(map(str, beats)))
    for b in scene.get('order', []):
        spec = scene.get('beats', {}).get(b)
        if spec is None: out.append('beat %s is not described' % b); continue
        for nm in spec.get('about', []):
            if nm not in parts and nm not in groups: out.append('beat %s: "about" names %r, which does not exist' % (b, nm))
            elif not members(scene, nm): out.append('beat %s: the group %s holds no part' % (b, nm))
        if not spec.get('moves'): out.append('beat %s: nothing moves' % b)
        for m in spec.get('moves', []):
            if m.get('what') not in parts and m.get('what') not in groups: out.append('beat %s: a move names %r, which does not exist' % (b, m.get('what')))
            if m.get('do') not in DOES: out.append('beat %s: unknown move %r' % (b, m.get('do')))
            if m.get('until') and m['until'] not in scene['order']: out.append('beat %s: "until" names the beat %r, which does not exist' % (b, m['until']))
    if out: return out
    def sat(col):
        hi, lo = max(col[:3]), min(col[:3]); return 0. if hi <= 0 else (hi - lo) / float(hi)
    st = scene.get('studio', {})
    for k in ('floor', 'back'):
        if sat(st.get(k, (0, 0, 0))) < .35: out.append('colour: the studio "%s" is grey or missing; give it a strong colour (its biggest and smallest of r, g, b far apart)' % k)
    used = {p.get('mat') for p in scene['parts'] if not is_cover(scene, p)}
    strong = [m for m in used if sat(scene['materials'][m].get('col', (0, 0, 0))) >= .45 and scene['materials'][m].get('kind') != 'glow']
    if len(strong) < 3: out.append('colour: only %d of the parts\' materials are strongly coloured (%s); at least 3 must be, so the parts can be told apart' % (len(strong), ', '.join(sorted(strong)) or 'none'))
    solid = [p for p in scene['parts'] if not is_cover(scene, p)]
    out += floating(scene, solid)
    for i, p in enumerate(solid):
        for q in solid[i + 1:]:
            if q['name'] in p.get('touches', []) or p['name'] in q.get('touches', []): continue
            vol = lambda x: half(x)[0][0] * half(x)[0][1] * half(x)[0][2]
            for a, c in (((p, q), (q, p)) if vol(p) <= vol(q) else ((q, p), (p, q))):     # the smaller one is the one "inside"
                (lo, hi), (_, mid) = box_of(c), half(a)
                if all(lo[k] < mid[k] < hi[k] for k in range(3)):
                    out.append('the middle of %s is inside %s (move one, or list it in "touches")' % (a['name'], c['name'])); break
    _, _, problems = plan(scene, script, topic)
    return out + problems


# ---------------------------------------------------------------------------------------------------------------------
# what every moving thing does at time t (pure, so the dry run and the tests can ask too)
# ---------------------------------------------------------------------------------------------------------------------
def movers(scene):
    """Names that get their own pivot: every group, and every part a move names."""
    names = [g['name'] for g in scene.get('groups', [])]
    for b in scene.get('order', []):
        for m in scene['beats'].get(b, {}).get('moves', []):
            if m['what'] not in names: names.append(m['what'])
    return names


def state(scene, at, t):
    """{name: {'seen': 0 to 1 (pop start time in 'pop'), 'off': (x,y,z), 'rot': [deg x,y,z], 'scale': [x,y,z]}} at time t."""
    out = {n: {'seen': 1., 'pop': None, 'off': (0., 0., 0.), 'rot': [0., 0., 0.], 'scale': [1., 1., 1.]} for n in movers(scene)}
    first_seen = {}
    for b in scene['order']:
        for m in scene['beats'].get(b, {}).get('moves', []):
            if m['do'] in ('appear', 'flash'):
                first_seen.setdefault(m['what'], m['do'])
    for n, kind in first_seen.items(): out[n]['seen'] = 0.
    for b in scene['order']:
        for m in scene['beats'].get(b, {}).get('moves', []):
            o = out[m['what']]; do = m['do']; ax = 'xyz'.index(m.get('axis', 'y'))
            a, c = at(b, m.get('from', .15)), at(b, m.get('to_at', m.get('to', .7)) if do == 'stretch' else m.get('to', .7))
            if do == 'appear':
                t0 = at(b, m.get('at', .15))
                if t >= t0 or (t0 < .8): o['seen'] = 1.; o['pop'] = t0     # ht3d_build.pop brings first-second parts in from frame 1
                continue
            if do == 'flash':
                if a <= t <= c: o['seen'] = 1.; o['pop'] = None
                continue
            if do == 'hide':
                if at(b, m.get('at', .5)) <= t < (at(m['until'], 0) if m.get('until') else at(b, 1)): o['seen'] = 0.
                continue
            if do == 'spin':
                o['rot'][ax] += 360. * m.get('turns', 1) * max(0., min(1., (t - a) / max(c - a, 1e-6))); continue
            if do == 'shake':
                t0 = at(b, m.get('at', .3)); dur = m.get('dur', .8); e = t - t0
                if 0 <= e <= dur: o['rot'][ax] += m.get('deg', 4) * math.sin(e * m.get('f', 9.) * 2 * math.pi) * (1 - e / dur)
                continue
            prog = ss((t - a) / max(c - a, 1e-6))
            if m.get('until'): prog *= 1 - ss((t - at(m['until'], 0)) / max(at(m['until'], .12) - at(m['until'], 0), 1e-6))
            elif not m.get('stay'): prog *= 1 - ss((t - at(b, .85)) / max(at(b, 1) - at(b, .85), 1e-6))
            if do == 'slide': o['off'] = add(o['off'], mul(tuple(m['by']), prog))
            elif do == 'swing': o['rot'][ax] += m['deg'] * prog
            elif do == 'stretch': o['scale'][ax] *= 1 + (m['to'] - 1) * prog
    return out
