"""How It Ticks 3D: colour override and material ID pass, the parts that need no Blender (2026-12-26), so they can be
tested anywhere. Used by ht3d_common.py (inside Blender) and by tools/ht3d_repair.py (the look job's self-repair).

WHY (2026-12-26). The look gate refused the doorbell three times for colour (average saturation 3, then 9, then "12 under
12", ffmpeg signalstats SATAVG of the eight test frames, line 12) while the wall and the floor were recoloured blind.
The cause was seen only when the frames were read: six of eight frames were close-ups filled by ONE surface, the
backplate. So a repair has to know which material fills the most PIXELS of the test frames. Two things make that possible:

  1. an ID PASS (HT3D_ID_PASS=1): the same frames, every material drawn as one flat colour of its own, one sample, no
     lights. Counting the colours gives each material's share of the picture. id_colors() makes the colours.
  2. an OVERRIDE the scene code reads in mat() and studio(): {"materials": {"wall": [r, g, b]}, "floor_z": -0.011}.
     The scene file is never rewritten. Where it comes from, first hit wins:
        HT3D_RECOLOR=<path to a json file>        (the look job's repair rounds)
        HT3D_RECOLOR_JSON=<the json itself>       (the render jobs get the look job's result this way)
        data/howitticks/recolor/<topic>.json      (saved by the look job when a repaired look passed, so a remake
                                                   renders the same picture)
     HT3D_RECOLOR=off ignores all three: the scene exactly as its file says (the old behaviour, parked, not deleted).

What an override may NEVER touch is decided here, in may_recolor(), and again when the plan is made: nothing that glows,
nothing see-through, no glass, no metal.
"""
import json
import os

OFF = ('off', '0', 'none', 'no')


def clean(d):
    """Only what is well formed survives: material colours as three numbers from 0 to 1, floor_z as a small number at
    or under the floor. Anything else is dropped, so a broken file can never stop a render."""
    out = {'materials': {}}
    if not isinstance(d, dict): return out
    for k, v in (d.get('materials') or {}).items() if isinstance(d.get('materials'), dict) else ():
        try:
            c = [float(x) for x in v]
        except (TypeError, ValueError):
            continue
        if len(c) == 3 and all(0. <= x <= 1. for x in c) and isinstance(k, str) and k: out['materials'][k] = [round(x, 4) for x in c]
    try:
        z = float(d.get('floor_z'))
        if -1. <= z <= 0.: out['floor_z'] = round(z, 5)
    except (TypeError, ValueError):
        pass
    return out


def saved_path(topic, scenes_dir):
    return os.path.join(scenes_dir, '..', '..', 'data', 'howitticks', 'recolor', '%s.json' % topic)


def load(topic, scenes_dir, env=None):
    """(override, where it came from). Never fails: a missing or broken source gives an empty override."""
    env = os.environ if env is None else env
    src = (env.get('HT3D_RECOLOR') or '').strip()
    if src.lower() in OFF: return clean({}), 'off'
    tries = []
    if src: tries.append((src, 'file'))
    inline = (env.get('HT3D_RECOLOR_JSON') or '').strip()
    if inline: tries.append((inline, 'inline'))
    if topic: tries.append((saved_path(topic, scenes_dir), 'file'))
    for what, kind in tries:
        try:
            if kind == 'inline': d = json.loads(what); where = 'HT3D_RECOLOR_JSON'
            elif os.path.isfile(what): d = json.load(open(what)); where = os.path.normpath(what)
            else: continue
        except (ValueError, OSError):
            continue
        c = clean(d)
        if c['materials'] or 'floor_z' in c: return c, where
    return clean({}), ''


def may_recolor(emit=0., glass=0., alpha=1., metal=0.):
    """A material that glows, lets light through or is a metal keeps the colour its scene gave it, always."""
    return not emit and not glass and alpha >= 1. and metal < .5


def colour_for(name, col, override, emit=0., glass=0., alpha=1., metal=0.):
    """The colour mat() should use: the override's, when there is one for this name and the material may be recoloured."""
    c = (override or {}).get('materials', {}).get(name)
    if c is None or not may_recolor(emit, glass, alpha, metal): return tuple(col), False
    return tuple(c), tuple(round(x, 4) for x in c) != tuple(round(x, 4) for x in col)


# ---------- ID pass colours ----------
def id_colors(n):
    """n colours (8-bit sRGB triples) that are far apart and never black (black is the empty background). The steps of
    the grid shrink only when more colours are needed; id_tolerance() says how far a pixel may be from its colour."""
    k = 2
    while k ** 3 < max(n, 1): k += 1
    lv = [int(round(40 + (240 - 40) * i / (k - 1))) for i in range(k)]
    out = [(r, g, b) for r in lv for g in lv for b in lv]
    # spread neighbours in the list apart, so two materials made one after the other do not get near-equal colours
    step = next(s for s in range(max(1, len(out) // 2) + 1, len(out) * 2 + 2) if _coprime(s, len(out)))
    return [out[(i * step) % len(out)] for i in range(n)]


def _coprime(a, b):
    while b: a, b = b, a % b
    return a == 1


def id_tolerance(n):
    k = 2
    while k ** 3 < max(n, 1): k += 1
    return max(4, min(24, int((240 - 40) / (k - 1) / 2) - 2))


def srgb_to_linear(v8):
    """8-bit sRGB value -> the linear value a Blender emission needs to come out as exactly that value in 'Standard' view."""
    c = v8 / 255.
    return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4


def linear_to_srgb(x):
    """linear 0..1 -> 8-bit sRGB (what a flat, fully lit surface of that base colour is on screen, before the tone curve)."""
    x = max(0., min(1., x))
    c = x * 12.92 if x <= .0031308 else 1.055 * x ** (1 / 2.4) - .055
    return c * 255.
