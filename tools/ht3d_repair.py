"""How It Ticks 3D: a refused look check REPAIRS ITSELF (2026-12-26, owner by voice 9:47 PM CT: "Just focus on perfection";
9:52 PM CT: "the system should handle things ... you don't have to waste my credit by staying 9 hours").

Runs INSIDE the look job of ht3d-film-cpu.yml, after tools/ht3d_gate.py look refused the eight test frames, with nobody
watching. It never changes a gate line and never rewrites a scene file.

  1. WHAT FILLS THE PICTURE. The scene renders the same eight frames once more as a material ID picture (HT3D_ID_PASS=1 in
     motion_modal/scenes/ht3d_common.py: every material one flat colour, one sample, quarter size, a few seconds).
     Counting the colours gives each material's share of the PIXELS, and laying the ID picture over the real frame gives
     each material's own measured brightness and colour saturation. Why pixels: the doorbell was recoloured three times
     blind on 2026-12-26 (saturation 3, 9, then "12 under 12" against the line 12) because the wall and the floor were
     the biggest OBJECTS, while six of eight frames were close-ups filled by the backplate.
  2. A DEAD SURFACE. A surface that fills a real share of the picture and measures black at a positive exposure, and whose
     top lies in the studio floor's plane, is two faces in one plane. The repair lowers the floor under it (floor_z).
     Measured cause of the scissors refusal of 2026-12-24 (run 51477168578: brightness 56 against the line 115 at +2
     stops, saturation 5 against 12): its green table top lay in the plane of the floor and rendered black.
  3. COLOUR. The washed-out surfaces that fill the most pixels get a studio paint. Never a metal, never anything that
     glows or is see-through, never a material named after a real substance (steel, copper, rubber, cardboard ...), never
     a part the script talks about. The paint is the one whose hue is furthest from the parts that keep their colour,
     two repainted surfaces never get neighbouring hues, and the film's own seed chooses among equally good paints, so
     two repaired films do not come out the same.
  4. RENDER AGAIN AND JUDGE AGAIN with the same gate (tools/ht3d_gate.py look), the exposure steered the same way as in
     the look job. At most two rounds. Every round is logged with its numbers.

The result is ONE small file, look-repair.json: {"materials": {...}, "floor_z": ...} plus the numbers before and after.
The render jobs get it (HT3D_RECOLOR_JSON), it goes on a release with the frames, and when the look passed it is saved in
data/howitticks/recolor/<topic>.json so a remake renders the same picture and a person can bake it into the scene later.

Usage (the look job):
  python3 tools/ht3d_repair.py run <topic> <frames dir> <exposure> --frames 3,154,... --blender <blender binary> [--work repair]
Exit 0 = the repaired look passed. Exit 1 = still refused (or nothing here can repair it); the reason is in the log.
Parked switch: the repo variable HT3D_SELF_REPAIR=off skips this step, and the look job refuses as it did before.
"""
import argparse, colorsys, json, math, os, re, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools')); sys.path.insert(0, str(ROOT / 'motion_modal' / 'scenes'))
import ht3d_gate as G          # noqa: E402
import ht3d_recolor as R       # noqa: E402
import ht3d_camplan as C       # noqa: E402

ROUNDS = 2
ID_SCALE = 25                  # the ID picture is a quarter of the film's size: 180 x 320, 57,600 pixels a frame
MIN_SHARE = .03                # a surface under 3% of the pixels is never repainted: it cannot move the average
DEAD_SHARE = .05               # a surface lying in the floor's plane matters when it and the floor fill 5% of the pixels or more
BURNT_LINE = .05               # a repaired look is refused HERE when 5% or more of its pixels are pure white (see burnt(): the burnt scissors try measured 13.5%, the good roller blind 0.0%)
EXPOSURE_MAX = 4.0             # the repair never steers past what the look job itself can reach (two corrections of +2 stops)
GREY_SAT = 20.                 # a surface whose own measured saturation is under this is washed out (the gate's line for the whole picture is 12)
AIM = (1.5, 2.0)               # round 1 aims the predicted saturation at 1.5 times the gate's line, round 2 at 2 times
MAX_PAINTED = (3, 5)           # surfaces repainted, at most, in round 1 and in round 2 (round 2 includes round 1's)
ACCENTS = ((.03, .17, .24), (.24, .09, .04), (.10, .07, .24), (.03, .18, .11), (.25, .17, .03), (.20, .04, .13), (.04, .11, .26), (.22, .06, .05))   # = ht3d_common.ACCENTS (a test keeps them equal)

# Studio paints, linear base colours. The first three are the doorbell's (wall, backplate, floor), which passed the look
# gate on 2026-12-26 after the frames were read; the others are built the same way: one strong channel, deep, not neon.
# The last number is taste, 0 to 10, from reading repaired frames: on 2026-12-26 the first local repair of the roller blind
# gave its wall a light plum, which passed the gate (saturation 21) and looked like bubblegum. Calm paints rank first.
# The same evening the doorbell's backplate got plum too (it was the only paint 35 degrees away from the teal wall AND the
# copper): pink again. So: a paint under MIN_TASTE is used only when no other fits, and a repainted surface has to keep
# its distance from the PARTS in front of it (35 degrees of hue), not from the other walls (20 is enough: the doorbell
# that passed by hand has a deep blue backplate on a teal wall, 27 degrees apart).
# 11:27 PM CT the same day: "only when no other fits" was still too generous, see paint_for(): the calm paints get a second,
# relaxed try before any loud one.
PAINTS = (('teal', (.05, .40, .55), 10), ('deep blue', (.05, .17, .48), 10), ('warm wood', (.42, .23, .10), 8), ('forest green', (.06, .36, .20), 8),
          ('plum', (.34, .08, .30), 2), ('terracotta', (.55, .20, .10), 5), ('mustard', (.60, .42, .06), 3), ('violet', (.20, .14, .50), 4))
MIN_TASTE = 5
GROUND_WORDS = ('floor', 'table', 'desk', 'ground', 'mat', 'shelf', 'counter', 'plinth', 'board')   # what things stand on: wood suits it

# A material named after a real substance keeps its colour: steel is steel and rubber is black.
SUBSTANCES = ('steel', 'iron', 'copper', 'brass', 'bronze', 'chrome', 'aluminium', 'aluminum', 'gold', 'silver', 'nickel', 'zinc', 'tin', 'lead',
              'metal', 'wood', 'wooden', 'rubber', 'glass', 'felt', 'cardboard', 'card', 'paper', 'fabric', 'cloth', 'leather', 'cork', 'ceramic',
              'porcelain', 'concrete', 'brick', 'stone', 'rope', 'wax', 'water', 'oil', 'ice', 'ink', 'graphite', 'magnet', 'foam', 'sand', 'sky',
              'flame', 'fire', 'spring', 'wire', 'tyre', 'tire', 'skin')
# The set itself. These may be repainted even when the script mentions them ("on the wall").
SET_WORDS = ('wall', 'floor', 'table', 'desk', 'backdrop', 'ground', 'ceiling', 'base', 'board', 'mat', 'shelf', 'counter', 'plinth', 'stand',
             'backplate', 'plate', 'panel', 'frame', 'housing', 'case', 'body', 'cover', 'shell')


# ---------- colour maths (pure) ----------
def display(col):
    """A linear base colour as 8-bit sRGB: what that surface is on screen when fully lit, before the tone curve."""
    return tuple(R.linear_to_srgb(x) for x in col)


def yuv(r, g, b):
    """8-bit RGB -> (luma, saturation) the way the gate measures them (BT.601 studio range; saturation = the length of
    the two colour-difference values, which is what ffmpeg signalstats SATAVG averages)."""
    y = 16 + (65.481 * r + 128.553 * g + 24.966 * b) / 255.
    u = (-37.797 * r - 74.203 * g + 112. * b) / 255.
    v = (112. * r - 93.786 * g - 18.214 * b) / 255.
    return y, math.hypot(u, v)


def hue(col):
    """Hue in degrees, and how clear that hue is (HSV saturation, 0 to 1)."""
    h, s, _ = colorsys.rgb_to_hsv(*[max(0., min(1., x)) for x in col]); return h * 360., s


def hue_gap(a, b):
    d = abs(a - b) % 360.; return min(d, 360. - d)


def lum(col):
    return .2126 * col[0] + .7152 * col[1] + .0722 * col[2]


# ---------- counting pixels (pure) ----------
def id_table(id_map):
    """{(r, g, b): the name the scene gave the material}. A hidden (see-through) material has no colour in the picture."""
    return {tuple(v['id']): v.get('name') or k for k, v in id_map['materials'].items() if not v.get('hidden')}


def count_frame(idb, realb, table, tol):
    """One frame. idb, realb: raw RGB bytes of the ID picture and of the real frame at the SAME size. Returns
    ({name: [pixels, sum of luma, sum of saturation]}, pixels). '' is the empty background, '?' a pixel that is no
    material's colour (there should be none at one sample; they are counted so a broken ID pass is seen)."""
    n = len(idb) // 3
    if n == 0 or len(realb) != len(idb): raise ValueError('the ID picture and the real frame must have the same size')
    out, near = {}, {}
    cols = list(table)
    for i in range(0, n * 3, 3):
        c = (idb[i], idb[i + 1], idb[i + 2])
        name = table.get(c)
        if name is None:
            name = near.get(c)
            if name is None:
                if max(c) <= tol: name = ''
                else:
                    best = min(cols, key=lambda k: max(abs(k[0] - c[0]), abs(k[1] - c[1]), abs(k[2] - c[2]))) if cols else None
                    name = table[best] if best is not None and max(abs(best[0] - c[0]), abs(best[1] - c[1]), abs(best[2] - c[2])) <= tol else '?'
                near[c] = name
        y, s = yuv(realb[i], realb[i + 1], realb[i + 2])
        a = out.get(name)
        if a is None: out[name] = [1, y, s]
        else: a[0] += 1; a[1] += y; a[2] += s
    return out, n


def combine(frames):
    """frames: [(counts, pixels)] from count_frame. Every frame weighs the same, as in the gate's average. Returns
    {name: {'share': part of all pixels, 'luma': its own average, 'sat': its own average, 'frames': in how many frames
    it fills 3% or more, 'most': its largest share in one frame}} and the whole picture's (luma, saturation)."""
    k = len(frames) or 1; out = {}; Y = S = 0.
    for counts, n in frames:
        for name, (px, y, s) in counts.items():
            o = out.setdefault(name, {'share': 0., 'y': 0., 's': 0., 'px': 0, 'frames': 0, 'most': 0.})
            o['share'] += px / n / k; o['y'] += y; o['s'] += s; o['px'] += px
            o['frames'] += 1 if px / n >= MIN_SHARE else 0; o['most'] = max(o['most'], px / n)
            Y += y / n / k; S += s / n / k
    return ({name: {'share': round(o['share'], 4), 'luma': round(o['y'] / o['px'], 1), 'sat': round(o['s'] / o['px'], 1),
                    'frames': o['frames'], 'most': round(o['most'], 3)} for name, o in out.items()}, (round(Y, 1), round(S, 1)))


# ---------- what may be repainted (pure) ----------
def script_words(script):
    """Every word the film says or shows about its machine: the lines, the title, the keywords and the description
    (without its sources and tags)."""
    txt = ' '.join([script.get('title', '')] + [b.get('say', '') for b in script.get('beats', [])] + [k.get('word', '') for k in script.get('keywords', []) or []]
                   + [(script.get('description') or '').split('Sources:')[0]])
    w = set(re.findall(r'[a-z]+', txt.lower()))
    return w | {x[:-1] for x in w if x.endswith('s') and len(x) > 3} | {x[:-2] for x in w if x.endswith('es') and len(x) > 4}


def tokens(name):
    return [t for t in re.split(r'[^a-z]+', str(name).lower()) if len(t) >= 3]


def protected(name, info, words):
    """Why this material keeps its colour, or '' when it may be repainted."""
    if info.get('unknown'): return 'not made by mat()'
    if info.get('emit'): return 'glows'
    if info.get('alpha', 1.) < 1.: return 'see-through'
    if info.get('glass'): return 'glass'
    if info.get('metal', 0.) >= .5: return 'metal'
    tk = tokens(name)
    for t in tk:
        if t in SUBSTANCES: return 'named after a substance (%s)' % t
    if any(t in SET_WORDS for t in tk): return ''
    for t in tk:
        if t in words: return 'the script talks about it (%s)' % t
    return ''


# ---------- the plan (pure) ----------
def dead_surfaces(stats, id_map, exposure=0.):
    """Surfaces whose TOP lies in the studio floor's plane and that, with the floor, fill a real share of the picture.
    Two faces in one plane render as black speckle whatever the light, so this is read from the geometry (the ID pass
    lists every such object), not guessed from a brightness. Returns [(material, object, zmin)].
    2026-12-26, first version: it also asked for a measured luma under 14. The scissors table measured 31, because the
    look job had already pushed the exposure to +3.89 stops and the speckle is half lit; the fault was missed, the repair
    repainted instead, pushed the exposure to +5.99 and PASSED the gate with a burnt-out picture. The geometry is the fact."""
    mats = {v.get('name') or k: v for k, v in id_map['materials'].items()}
    by_real = {k: (v.get('name') or k) for k, v in id_map['materials'].items()}
    out = []
    for o in id_map.get('on_floor', []):
        if not o.get('top_in_floor') or o.get('area', 0) < 1e-4: continue
        name = by_real.get(o.get('material'), o.get('material'))
        share = sum(s['share'] for s in (stats.get(name), stats.get('floor')) if s)
        if share >= DEAD_SHARE and name in mats: out.append((name, o['object'], o['zmin']))
    return out


def paint_for(old, measured, kept_hues, used_hues, accent_hue, seed, brighter=False, strong=False, is_ground=False, set_hues=()):
    """The new base colour for one surface, and the paint's name.
    old: its colour in the scene. kept_hues: hues of the PARTS that keep their colour and fill the picture.
    set_hues: hues of walls, floors and other set surfaces that keep their colour.
    used_hues: hues already given to other surfaces in this plan. A surface that has a clear hue of its own keeps that
    hue and is only made deeper and brighter ("own colour"); a grey one gets the paint furthest from the kept parts."""
    h0, s0 = hue(old)
    target = min(.50, max(.16, lum(old)))                      # as light as it was, inside the range a paint stays a colour
    if brighter: target = max(target, .30)
    def fit(c):
        # a paint stays near its own depth (0.85 to 1.25 times): made much lighter it turns pastel (the plum above was at 1.7)
        k = target / max(lum(c), 1e-6); k = max(.85, min(1.25, k))
        c = [x * k for x in c]; m = max(c)
        if m > .78: c = [x * .78 / m for x in c]
        if strong:                                             # round 2: pull the weakest channel down, the colour gets purer
            lo = min(c); c = [x - lo * .5 for x in c]
        return tuple(round(max(0., min(1., x)), 3) for x in c)
    if s0 >= .40 and all(hue_gap(h0, u) >= 25 for u in used_hues):
        r, g, b = colorsys.hsv_to_rgb(h0 / 360., max(s0, .82), .55)
        return fit((r, g, b)), 'own colour, deeper'
    scored = []
    for i, (nm, c, taste) in enumerate(PAINTS):
        h, _ = hue(c)
        if any(hue_gap(h, u) < 40 for u in used_hues) or any(hue_gap(h, u) < 20 for u in set_hues): continue
        contrast = min([hue_gap(h, k) for k in kept_hues] or [90.])
        if contrast < 35: continue                             # never the colour of a part: the part would vanish into it
        harmony = 6. if (hue_gap(h, accent_hue) <= 45 or hue_gap(h, accent_hue) >= 150) else 0.
        ground = 6. if (is_ground and nm == 'warm wood') else 0.
        scored.append((min(contrast, 90.) / 3. + taste * 2. + harmony + ground, i, nm, c))
    tasteful = [s for s in scored if PAINTS[s[1]][2] >= MIN_TASTE]
    note = ''
    if not tasteful:
        # No calm paint keeps its full distance. 2026-12-26 11:27 PM CT, read on a real round 2 of the roller blind (round 1's
        # answer forced to "refused", Blender 4.2 here): the floor got plum because plum was the ONLY paint 35 degrees from the
        # tan blind and the sky, and the picture was a magenta floor under a green wall. A loud paint that fits the numbers is
        # worse than a calm one that sits nearer a part. So: first the calm paints with the distances relaxed (25 degrees from
        # the other repainted surfaces, and the furthest from the parts wins), and a loud paint only when no calm one is left.
        relaxed = []
        for i, (nm, c, taste) in enumerate(PAINTS):
            h, _ = hue(c)
            if any(hue_gap(h, u) < 25 for u in used_hues): continue
            contrast = min([hue_gap(h, k) for k in kept_hues] or [90.])
            relaxed.append((min(contrast, 90.) / 1.5 + taste * 2. + (6. if (is_ground and nm == 'warm wood') else 0.), i, nm, c))
        tasteful = [s for s in relaxed if PAINTS[s[1]][2] >= MIN_TASTE]
        if tasteful: note = ' (the calm paint furthest from the parts; none kept the full 35 degrees)'
        else: tasteful = scored or relaxed or [(0., 0) + PAINTS[0][:2]]
    scored = tasteful
    best = max(s[0] for s in scored)
    good = sorted((s for s in scored if s[0] >= best - 6.), key=lambda s: s[1])
    _, _, nm, c = good[seed % len(good)]
    return fit(c), nm + note


def predict(old, new, measured_luma, measured_sat):
    """The saturation the repainted surface should measure. A fully lit flat surface would show the new colour's own
    saturation; the real one is dimmer or brighter by how its measured luma compares with the old colour's."""
    lit = max(.25, min(1.1, measured_luma / max(yuv(*display(old))[0], 1.)))
    return max(measured_sat, yuv(*display(new))[1] * lit)


def make_plan(stats, id_map, script, look, exposure, round_no=1, before=None, topic=''):
    """One repair round. stats: combine()'s per-material numbers of the frames the gate just refused. look: the gate's
    result ({'broken': [...], 'brightness': .., 'saturation': ..}). before: the override already in force (round 2).
    Returns {'materials': {...}, 'floor_z': ..., 'why': [lines], 'changed': bool}. Nothing to do -> changed False."""
    before = R.clean(before or {})
    plan = {'materials': dict(before['materials']), 'why': [], 'changed': False}
    if 'floor_z' in before: plan['floor_z'] = before['floor_z']
    broken = set(look.get('broken') or [])
    words = script_words(script)
    mats = {}
    for k, v in id_map['materials'].items(): mats.setdefault(v.get('name') or k, v)
    # 1) a dead surface is repaired first and ALONE: what the picture measures afterwards is not known until it is rendered
    dead = dead_surfaces(stats, id_map, exposure)
    if dead and 'floor_z' not in plan:
        z = min(d[2] for d in dead) - .001
        plan['floor_z'] = round(z, 5); plan['changed'] = True
        for name, obj, zmin in dead:
            plan['why'].append('DEAD SURFACE %s (object %s): its top lies in the plane of the studio floor, and the two fill %.0f%% of the pixels '
                               '(measured luma %.0f at %+.2f stops). Two faces in one plane render black. Floor lowered to z=%.4f; the exposure starts again from 0.'
                               % (name, obj, 100 * sum((stats.get(n) or {}).get('share', 0) for n in (name, 'floor')),
                                  (stats.get(name) or stats.get('floor'))['luma'], exposure, z))
        plan['restart_exposure'] = True
        return plan
    if not ({'colour', 'brightness'} & broken): return plan
    # 2) which surfaces
    seed = C.seed_of(topic or script.get('topic') or id_map.get('topic') or '')
    back = (mats.get('backdrop') or {}).get('col') or ACCENTS[seed % len(ACCENTS)]
    accent_hue = hue(back)[0]
    kept, set_kept, cand = [], [], []
    for name, st in stats.items():
        if name in ('', '?') or name not in mats: continue
        info = mats[name]; why = protected(name, info, words)
        col = info.get('now') or info.get('col') or (.5, .5, .5)
        if name in before['materials']: why = why or 'already repainted'
        h, s = hue(col)
        is_set = name in ('floor', 'backdrop') or any(t in SET_WORDS or t in GROUND_WORDS for t in tokens(name))
        if why:
            if st['share'] >= .02 and s >= .25 and name not in before['materials']: kept.append((name, h, st['share'], why))
            continue
        washed = st['sat'] < GREY_SAT
        dark = 'brightness' in broken and st['luma'] < 60
        if st['share'] >= MIN_SHARE and (('colour' in broken and washed) or dark): cand.append((st['share'] * max(1., GREY_SAT - st['sat']), name, col, st, dark))
        elif st['share'] >= .02 and s >= .25: (set_kept if is_set else kept).append((name, h, st['share'], 'keeps its colour'))
    cand.sort(reverse=True)
    total = look.get('saturation')
    if total is None: total = sum(st['share'] * st['sat'] for st in stats.values())
    aim = G.SAT_LINE * AIM[min(round_no, len(AIM)) - 1]; most = MAX_PAINTED[min(round_no, len(MAX_PAINTED)) - 1]
    used = [hue(c)[0] for c in plan['materials'].values()]
    kept_hues = [h for _, h, _, _ in kept]; set_hues = [h for _, h, _, _ in set_kept]
    pred = float(total)
    for _, name, col, st, dark in cand:
        if len(plan['materials']) >= most: break
        if 'colour' in broken and pred >= aim and not dark: break
        if 'colour' not in broken and not dark: continue
        new, paint = paint_for(col, st, kept_hues, used, accent_hue, seed + len(used), brighter='brightness' in broken, strong=round_no > 1,
                               is_ground=any(t in GROUND_WORDS for t in tokens(name)), set_hues=set_hues)
        gain = st['share'] * (predict(col, new, st['luma'], st['sat']) - st['sat'])
        pred += gain; used.append(hue(new)[0]); plan['materials'][name] = list(new); plan['changed'] = True
        plan['why'].append('REPAINT %s: %.0f%% of the pixels (in %d of the frames, up to %.0f%% of one), measured saturation %.0f and luma %.0f, was (%s), now %s (%s). '
                           'Predicted gain %.1f.' % (name, 100 * st['share'], st['frames'], 100 * st['most'], st['sat'], st['luma'],
                                                     ', '.join('%.2f' % x for x in col), paint, ', '.join('%.2f' % x for x in new), gain))
    if round_no > 1 and before['materials']:
        # round 2 also deepens what round 1 painted, when that surface is still washed out
        for name, col in before['materials'].items():
            st = stats.get(name)
            if st and st['share'] >= MIN_SHARE and st['sat'] < GREY_SAT and 'colour' in broken:
                lo = min(col); new = [round(max(0., x - lo * .5), 3) for x in col]
                if new != list(col):
                    plan['materials'][name] = new; plan['changed'] = True
                    plan['why'].append('DEEPER %s: still saturation %.0f after round 1, now (%s).' % (name, st['sat'], ', '.join('%.2f' % x for x in new)))
    if plan['changed']:
        plan['why'].append('KEPT as they are: ' + (', '.join('%s (%s, %.0f%%)' % (n, w, 100 * sh) for n, _, sh, w in sorted(kept + set_kept, key=lambda k: -k[2])[:8]) or 'nothing coloured fills 2% or more'))
        plan['predicted_saturation'] = round(pred, 1)
    return plan


def repairable(look):
    """Only brightness and colour can be repaired here. A camera that is too flat or a person in the picture cannot."""
    b = set(look.get('broken') or [])
    if not b: return False, 'the gate did not say what is broken'
    other = b - {'colour', 'brightness'}
    if other: return False, 'refused for %s, which has no automatic repair' % ', '.join(sorted(other))
    return True, ''


# ---------- pictures (ffmpeg) ----------
def frame_bytes(png, w, h, nearest=False):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(png), '-vf', 'scale=%d:%d:flags=%s' % (w, h, 'neighbor' if nearest else 'area'),
                        '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True)
    return r.stdout


def size_of(png):
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', str(png)], capture_output=True, text=True)
    w, h = r.stdout.strip().split(',')[:2]; return int(w), int(h)


def measure(id_dir, frames_dir, id_map):
    """Lay each ID picture over its real frame and count. Returns (per-material stats, (luma, saturation) of the picture)."""
    table = id_table(id_map); tol = int(id_map.get('tolerance', 20)); frames = []
    for p in sorted(Path(id_dir).glob('*.png')):
        real = Path(frames_dir) / p.name
        if not real.exists(): continue
        w, h = size_of(p)
        frames.append(count_frame(frame_bytes(p, w, h, True), frame_bytes(real, w, h), table, tol))
    if not frames: raise RuntimeError('no ID picture has a real frame beside it')
    return combine(frames)


def burnt(frames_dir):
    """Part of all pixels that are pure white (every channel 250 or more), over the test frames. The gate's brightness
    line is an AVERAGE, so a picture with a dark table and burnt-out parts can pass it: on 2026-12-26 the first local repair
    of scissors passed at +5.99 stops (brightness 117, saturation 21) with every blade and the cardboard pure white.
    A repaired look like that is not accepted. This adds a check to the repair; it changes no gate line."""
    n = w = 0
    for p in sorted(Path(frames_dir).glob('*.png')):
        b = frame_bytes(p, 180, 320)
        n += len(b) // 3; w += sum(1 for i in range(0, len(b) - 2, 3) if b[i] >= 250 and b[i + 1] >= 250 and b[i + 2] >= 250)
    return w / n if n else 0.


def sheet(frames_dir, out_jpg):
    """All test frames side by side in one small picture, for the release."""
    fs = sorted(Path(frames_dir).glob('*.png'))
    if not fs: return
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-pattern_type', 'glob', '-i', str(Path(frames_dir) / '*.png'),
                    '-vf', 'scale=270:-2,tile=%dx1' % len(fs), '-q:v', '4', str(out_jpg)], check=False)


# ---------- the run (Blender is called here; everything it decides with is above) ----------
def blender(cmd, scene, env_extra, log):
    env = dict(os.environ); env.update({k: str(v) for k, v in env_extra.items()})
    for k in [k for k, v in env_extra.items() if v is None]: env.pop(k, None)
    args = [cmd, str(scene)] if Path(cmd).name.startswith('python') else [cmd, '-b', '-P', str(scene)]
    with open(log, 'w') as f: subprocess.run(args, env=env, stdout=f, stderr=subprocess.STDOUT)
    return Path(log).read_text(errors='replace')


def steer(render, frames_dir, exposure, corrections=2):
    """Render the frames, then correct the exposure from what was measured, the same way the look job does (at most two
    corrections). render(exposure) renders into frames_dir. Returns the exposure the frames in the folder were made with."""
    e = min(exposure, EXPOSURE_MAX); render(e)
    for _ in range(corrections):
        vals = [v for v in (G.luma(f) for f in sorted(Path(frames_dir).glob('*.png'))) if v is not None]
        if not vals: break
        e2 = min(EXPOSURE_MAX, round(e + G.stops_for(sum(vals) / len(vals)), 2))
        if e2 == e: break
        e = e2; render(e)
    return e


def run(topic, frames_dir, exposure, frames, blender_cmd, work='repair', rounds=ROUNDS, look=None, say=print):
    work = Path(work); work.mkdir(parents=True, exist_ok=True)
    scene = ROOT / 'motion_modal' / 'scenes' / ('%s.py' % topic); script_path = ROOT / 'scripts' / 'ht3d' / ('%s.json' % topic)
    script = json.loads(script_path.read_text())
    log = work / 'blender-repair.log'; over = work / 'look-repair.json'
    report = {'topic': topic, 'run': os.environ.get('GITHUB_RUN_ID', ''), 'rounds': [], 'passed': False, 'exposure': exposure}
    def done(ok, why=''):
        report['passed'] = ok; report['why'] = why; report['exposure'] = exposure
        (work / 'repair-report.json').write_text(json.dumps(report, indent=1))
        say('REPAIR %s%s' % ('PASSED' if ok else 'NOT PASSED', (': ' + why) if why else ''))
        return ok
    if look is None:
        look = json.loads(Path(os.environ.get('LOOK_JSON', 'look.json')).read_text())
    report['before'] = {'brightness': look.get('brightness'), 'saturation': look.get('saturation'), 'broken': look.get('broken'), 'exposure': exposure}
    say('REPAIR %s: the gate refused for %s (brightness %s, saturation %s, exposure %+.2f stops)' % (
        topic, ', '.join(look.get('broken') or ['?']), look.get('brightness'), look.get('saturation'), exposure))
    ok, why = repairable(look)
    if not ok: return done(False, why)
    sheet(frames_dir, work / 'before.jpg')
    # an override saved by an earlier repaired look of this topic is in force already (the scene code reads it); build on it
    plan = R.load(topic, str(ROOT / 'motion_modal' / 'scenes'), {})[0]
    if plan['materials'] or 'floor_z' in plan:
        over.write_text(json.dumps(dict(plan, topic=topic), indent=1)); say('REPAIR starts from the saved override: %s' % json.dumps(plan))
    base_env = {'FRAMES': frames, 'HT3D_ID_PASS': None}
    for rn in range(1, rounds + 1):
        idp = work / ('id%d' % rn); shutil.rmtree(idp, ignore_errors=True)
        env = dict(base_env, HT3D_ID_PASS='1', OUT=str(idp), SCALE=str(ID_SCALE), SAMPLES='1', EXPOSURE='0')
        if over.exists(): env['HT3D_RECOLOR'] = str(over)
        blender(blender_cmd, scene, env, work / ('blender-id%d.log' % rn))
        if not (idp / 'id_map.json').exists(): return done(False, 'the ID pass made no id_map.json (see blender-id%d.log on the release)' % rn)
        id_map = json.loads((idp / 'id_map.json').read_text())
        stats, whole = measure(idp, frames_dir, id_map)
        unknown = stats.get('?', {}).get('share', 0)
        top = sorted(((s['share'], n, s) for n, s in stats.items() if n not in ('', '?')), reverse=True)[:8]
        say('REPAIR round %d, what fills the picture (share of pixels | own saturation | own luma): ' % rn
            + '; '.join('%s %.0f%% | %.0f | %.0f' % (n, 100 * sh, s['sat'], s['luma']) for sh, n, s in top)
            + (' | pixels of no material: %.1f%%' % (100 * unknown) if unknown > .005 else ''))
        plan = make_plan(stats, id_map, script, look, exposure, rn, plan, topic)
        for line in plan['why']: say('REPAIR round %d %s' % (rn, line))
        if not plan['changed']: return done(False, 'round %d found nothing it may change (every surface that fills the picture is protected or already coloured)' % rn)
        save = {'topic': topic, 'made': 'tools/ht3d_repair.py, look job run %s' % (os.environ.get('GITHUB_RUN_ID') or 'local'),
                'materials': plan['materials'], 'why': plan['why']}
        if 'floor_z' in plan: save['floor_z'] = plan['floor_z']
        over.write_text(json.dumps(save, indent=1))
        def render(e):
            blender(blender_cmd, scene, dict(base_env, HT3D_RECOLOR=str(over), EXPOSURE=str(e), OUT=str(frames_dir)), log)
        exposure = steer(render, frames_dir, 0. if plan.get('restart_exposure') else exposure)
        os.environ['LOOK_JSON'] = str(work / ('look-round%d.json' % rn))
        passed = G.look(str(frames_dir), str(script_path), str(log))
        look = json.loads(Path(os.environ['LOOK_JSON']).read_text())
        white = burnt(frames_dir); look['burnt'] = round(white, 3)
        if passed and white >= BURNT_LINE:
            passed = False; look['broken'] = ['brightness']; look['burnt_out'] = True
            say('REPAIR round %d: the gate passed it, but %.0f%% of the pixels are pure white (line %.0f%%). A burnt-out picture is not accepted.' % (rn, 100 * white, 100 * BURNT_LINE))
        sheet(frames_dir, work / ('round%d.jpg' % rn))
        report['rounds'].append({'round': rn, 'plan': save, 'predicted_saturation': plan.get('predicted_saturation'), 'exposure': exposure,
                                 'brightness': look.get('brightness'), 'saturation': look.get('saturation'), 'broken': look.get('broken'), 'burnt': look.get('burnt'),
                                 'stats_before_this_round': stats, 'on_floor': id_map.get('on_floor', [])[:6]})
        say('REPAIR round %d result: brightness %s (line %s), saturation %s (line %d), pure white %.1f%%, exposure %+.2f stops, %s' % (
            rn, look.get('brightness'), look.get('brightness_line'), look.get('saturation'), G.SAT_LINE, 100 * white, exposure, 'PASSED' if passed else 'still refused for ' + ', '.join(look.get('broken') or ['?'])))
        if passed:
            save.update(before=report['before'], after={'brightness': look.get('brightness'), 'saturation': look.get('saturation'), 'exposure': exposure}, rounds=rn)
            over.write_text(json.dumps(save, indent=1))
            (work / 'recolor-min.json').write_text(json.dumps(R.clean(save), separators=(',', ':')))
            (work / 'exposure.txt').write_text(str(exposure))
            return done(True, 'round %d' % rn)
        ok, why = repairable(look)
        if not ok: return done(False, 'after round %d: %s' % (rn, why))
    return done(False, 'still refused after %d rounds' % rounds)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['run']); ap.add_argument('topic'); ap.add_argument('frames_dir'); ap.add_argument('exposure', type=float)
    ap.add_argument('--frames', required=True); ap.add_argument('--blender', required=True); ap.add_argument('--work', default='repair')
    ap.add_argument('--rounds', type=int, default=ROUNDS)
    a = ap.parse_args()
    Path(a.work).mkdir(parents=True, exist_ok=True)
    def say(line):                                   # the console and repair-log.txt (the file goes on the release)
        print(line, flush=True)
        with open(Path(a.work) / 'repair-log.txt', 'a') as f: f.write(line + '\n')
    sys.exit(0 if run(a.topic, a.frames_dir, a.exposure, a.frames, a.blender, a.work, a.rounds, say=say) else 1)
