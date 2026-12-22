"""How It Ticks 3D, build style (2026-12-16): why a heavy garage door feels light (a counterbalance torsion spring).
One garage, seen from inside. Script: scripts/ht3d/garage_door.json. Units are metres."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_build import *  # noqa: F401,F403

sc, TL = setup(); at = timeline_at(TL); END = TL['seconds']
# 2026-12-22 remake (owner: brightness and picture "not impressive"; the first film measured saturation 9 of 255: a white
# door on a cream wall over a grey floor). New colours: a deep blue wall, an amber lacquered door, a dark polished floor
# and a brass-coloured spring, so the spring (the part the film is about) is the brightest thing in the frame.
# The old colours: wall (.8, .78, .74), door (.92, .92, .94), floor (.35, .35, .36), spring (.06, .06, .07).
studio(sc, floor=(.10, .11, .13), back=(.04, .11, .26), size=4., power=1.)
WALL = mat('wall', (.07, .17, .30), .8, bump=.2); DOOR = mat('door', (.92, .52, .08), .3, .1, coat=.8)   # amber, not red: the red 'door weight' arrow has to show on it (look check 51054089147)
STEEL = brushed('steel', (.7, .7, .72), .25); BLACK = mat('black', (.05, .05, .05), .4)
SPRM = mat('spring_brass', (.95, .68, .22), .28, 1., coat=.4); RED = mat('red', (1., .2, .1), .4, emit=2.); GRN = mat('green', (.2, 1., .35), .4, emit=2.)
OUT = mat('outside', (.6, .78, 1.), .5, emit=1.5)
W, H = 2.4, 2.12                                  # door opening
box('wall_l', (-W / 2 - .5, -.06, 1.4), (1., .12, 2.8), WALL, .01, 0); box('wall_r', (W / 2 + .5, -.06, 1.4), (1., .12, 2.8), WALL, .01, 0)
box('header', (0, -.06, H + .34), (W, .12, .68), WALL, .01, 0)
box('outside', (0, -1.5, 1.4), (6, .05, 3), OUT, 0, 0)
for s in (1, -1):
    tube('track_%d' % s, [(s * (W / 2 + .04), .05, .1)] + [(s * (W / 2 + .04), .05 + .45 - .45 * math.cos(a), H + .02 + .45 * math.sin(a))
                                                          for a in [i * math.pi / 2 / 8 for i in range(9)]] + [(s * (W / 2 + .04), 3.2, H + .47)], .025, STEEL)
PATH = poly([(0, .05, 0), (0, .05, H)] + [(0, .05 + .45 - .45 * math.cos(a), H + .45 * math.sin(a)) for a in [i * math.pi / 2 / 8 for i in range(1, 9)]]
            + [(0, 3.2, H + .45)])
PH = H / 4
PANELS = []
for i in range(4):
    p = empty('panel%d' % i, (0, 0, 0)); p.rotation_mode = 'QUATERNION'
    adopt(box('panel_body%d' % i, (0, 0, 0), (W - .02, .045, PH - .012), DOOR, .008, 0), p)
    for k in range(4):
        adopt(box('panel_rib%d_%d' % (i, k), (0, 0, 0), (W / 4 - .06, .012, PH - .12), DOOR, .006, 0), p, ((k - 1.5) * W / 4, .028, 0))
    PANELS.append(p)
SZ = H + .3                                       # torsion shaft height
SH = group('shaft', (0, .2, SZ), [cyl('shaft_bar', (0, .2, SZ), .016, W + .3, STEEL, rot=(0, math.radians(90), 0), verts=24),
                                 box('bracket', (0, .1, SZ), (.08, .2, .12), STEEL, .01, 0)])
DRUMS = []
for s in (1, -1):
    d = empty('drum_%d' % s, (s * (W / 2 - .05), .2, SZ)); d.rotation_mode = 'XYZ'
    adopt(cyl('drum_body_%d' % s, (0, 0, 0), .07, .07, STEEL, rot=(0, math.radians(90), 0), verts=32), d)
    for k in range(4):
        adopt(box('drum_web_%d_%d' % (s, k), (0, 0, 0), (.075, .012, .13), BLACK, .003, 0, rot=(math.radians(45 * k), 0, 0)), d).rotation_euler = (math.radians(45 * k), 0, 0)
    DRUMS.append(d)
CABLES = [tube('cable_%d' % s, [(0, 0, 0), (0, 0, 1)], .006, STEEL) for s in (1, -1)]
ROPE = tube('pull_rope', [(0, 0, 0), (0, 0, 1)], .012, mat('rope', (.75, .65, .45), .8))
SPR = coil('torsion_spring', .055, .8, 26, .011, SPRM, 'x'); SPR.location = (.06, .2, SZ); SPR.rotation_mode = 'XYZ'
SPR2 = coil('torsion_spring_l', .055, .8, 26, .011, SPRM, 'x'); SPR2.location = (-.86, .2, SZ); SPR2.rotation_mode = 'XYZ'


def arrow(name, m, up):
    g = empty(name, (0, 0, 0))
    adopt(cyl(name + '_s', (0, 0, 0), .03, .5, m), g, (0, 0, -.25 if up else .25))
    adopt(cone(name + '_h', (0, 0, 0), .08, 0, .16, m, rot=(0, 0, 0) if up else (math.radians(180), 0, 0)), g, (0, 0, .08 if up else -.08))
    return g


UPA = arrow('spring_pull', GRN, True); DNA = arrow('door_weight', RED, False)
cam, tgt = film_camera(sc, 12.)
ORDER = ['door', 'fail_heavy', 'drum', 'fail_slam', 'spring', 'balance', 'lift', 'loop']
SHOTS = {
    'door': shot(at, 'door', (2.2, 4.6, 1.8), (1.9, 4., 1.7), (0, 0, 1.2), 30),
    'fail_heavy': shot(at, 'fail_heavy', (1.2, 3.2, .9), (1., 2.9, .9), (0, 0, .6), 32),
    'drum': shot(at, 'drum', (1.9, 1.6, 2.5), (1.7, 1.4, 2.5), (1.1, .2, SZ), 34),
    'fail_slam': shot(at, 'fail_slam', (1.8, 4., 1.2), (1.7, 3.8, 1.1), (0, 0, .9), 30),
    'spring': shot(at, 'spring', (.9, 1.5, 2.6), (.8, 1.3, 2.55), (.3, .2, SZ), 36),
    'balance': shot(at, 'balance', (2.4, 4., 2.), (2.2, 3.7, 1.9), (0, .2, 1.5), 30),
    'lift': shot(at, 'lift', (2., 4.8, 1.7), (2.1, 4.9, 1.8), (0, .5, 1.5), 28),
    'loop': shot(at, 'loop', (1.9, 4., 1.7), (2.2, 4.6, 1.8), (0, 0, 1.2), 30),
}
PLAN = beat_plan(at, ORDER, END)


def opening(t):
    o = .03 * span(t, at('fail_heavy', .2), at('fail_heavy', .4)) * (1 - span(t, at('fail_heavy', .45), at('fail_heavy', .5)))
    o += 1.0 * span(t, at('drum', .5), at('drum', .9)) * (1 - span(t, at('fail_slam', .2), at('fail_slam', .32)))
    o += 1.3 * span(t, at('lift', .1), at('lift', .55)) * (1 - span(t, at('loop', .1), at('loop', .7)))
    return o


def update(t):
    o = opening(t)
    slam = wobble(t, at('fail_slam', .32), .7, .04, 9) + wobble(t, at('fail_heavy', .5), .5, .015, 11)
    for i, p in enumerate(PANELS):
        pos, d = along(PATH, (o + (i + .5) * PH) / PATH[1][-1]); p.location = pos + Vector((slam, 0, 0))
        p.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d)
        show(p, pop(t, at('door', .1 + .08 * i)))
    bottom = along(PATH, o / PATH[1][-1])[0]
    # fail 1: a rope straight up from the door
    rope_on = pop(t, at('door', .55)) * (1 - span(t, at('drum', 0), at('drum', .2)))
    place_between(ROPE, bottom + Vector((0, .05, .1)), Vector((0, .3, SZ + .2))); ROPE.hide_render = rope_on < .05
    show(SH, pop(t, at('drum', .1)))
    for d, c, s in zip(DRUMS, CABLES, (1, -1)):
        show(d, pop(t, at('drum', .2)))
        d.rotation_euler = (o / .07, 0, 0)
        place_between(c, Vector((s * (W / 2 - .02), .26, SZ - .02)), bottom + Vector((s * (W / 2 - .03), .05, .05)))
        c.hide_render = t < at('drum', .35)
    w = pop(t, at('spring', .2)); twist = span(t, at('spring', .4), at('spring', .9))
    for sp in (SPR, SPR2):                      # the spring winds up as you crank it, and unwinds as the door goes up
        show(sp, w); sp.rotation_mode = 'ZYX'; sp.rotation_euler = (0, math.radians(90), twist * 6 - o / .07 * .2)
    vis = pop(t, at('balance', .15)) * (1 - span(t, at('lift', .6), at('lift', .8)))
    show(UPA, vis); show(DNA, vis)
    UPA.location = (.5, .5, SZ - .45); DNA.location = (-.5, .5, bottom.z + 1.)
    move_cam(cam, tgt, PLAN, SHOTS, t)


render(sc, TL, update)
