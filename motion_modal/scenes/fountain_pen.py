"""How It Ticks 3D, build style (2026-12-16): why a fountain pen doesn't flood the page (capillary feed with an air channel).
One desk with paper; the pen is shown about 3x real size and see-through. Script: scripts/ht3d/fountain_pen.json. Units are metres."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_build import *  # noqa: F401,F403

sc, TL = setup(); at = timeline_at(TL); END = TL['seconds']
studio(sc, floor=(.28, .18, .1), back=(.04, .045, .055), size=.45, power=1.)
GOLD = mat('nib', (.95, .72, .3), .2, 1., coat=.3); TANK = xray('tank', (.85, .9, 1.), .2)
INK = mat('ink', (.03, .08, .5), .1, coat=.6); FEED = mat('feed', (.03, .03, .035), .4, coat=.2); AIRM = mat('air', (.9, .95, 1.), .1, alpha=.7)
SLITM = mat('slit', (.01, .01, .01), .5)
box('desk', (0, 0, -.006), (.6, .45, .012), mat('desk', (.3, .18, .1), .4, coat=.4, bump=.2), .003, 0)
box('paper', (0, 0, .0005), (.25, .3, .001), mat('paper', (.94, .93, .9), .8, bump=.1), 0, 0)

PEN = empty('pen', (0, 0, .002)); PEN.rotation_mode = 'XYZ'; PEN.rotation_euler = (0, math.radians(-40), 0)
NIB = adopt(cone('nib_body', (0, 0, 0), .0008, .01, .034, GOLD, verts=32), PEN, (0, 0, .017)); NIB.scale = (.35, 1, 1)
SLIT = adopt(box('nib_slit', (0, 0, 0), (.006, .0008, .022), SLITM, 0, 0), PEN, (.0, 0, .012))
SINK = adopt(box('slit_ink', (0, 0, 0), (.0065, .0009, 1.), INK, 0, 0), PEN, (0, 0, .023))
FD = adopt(box('feed_body', (0, 0, 0), (.006, .008, .04), FEED, .002, 0), PEN, (-.0045, 0, .03))
CH = adopt(tube('ink_channel', [(-.0012, .0, .05), (-.0012, 0, .006)], .0011, INK), PEN)
AIRC = adopt(tube('air_groove', [(-.0075, .002, .006), (-.0075, .002, .05)], .0009, mat('groove', (.15, .15, .17), .4)), PEN)
TK = adopt(cyl('tank_shell', (0, 0, 0), .013, .085, TANK, verts=48), PEN, (-.002, 0, .093))
TINK = adopt(cyl('tank_ink', (0, 0, 0), .0118, 1., INK, verts=48), PEN, (-.002, 0, .06))
BUBS = dots('air_bubble', 10, AIRM, 1., 10)
for b in BUBS: adopt(b, PEN)
BLOB = cyl('ink_blob', (0, 0, .0012), 1., .0012, INK, verts=48)
FLOOD = adopt(tube('ink_gush', [(0, 0, .05), (0, 0, -.002)], .004, INK), PEN)
L1 = tube('dry_line', [(0, -.05 + .1 * i / 20, .0012) for i in range(21)], .0011, INK)
L2 = tube('good_line', [(-.03 + .004 * math.sin(i * .8), -.05 + .1 * i / 40, .0012) for i in range(41)], .0011, INK)   # a wavy handwriting line

cam, tgt = film_camera(sc, 9.)
ORDER = ['tank', 'fail_flood', 'slit', 'fail_dry', 'air', 'feed', 'write', 'loop']
SHOTS = {                                         # the pen stands at y = -.05 until it writes
    'tank': shot(at, 'tank', (.14, -.36, .17), (.12, -.32, .15), (-.03, -.05, .05), 40),
    'fail_flood': shot(at, 'fail_flood', (.12, -.26, .09), (.11, -.24, .085), (0, -.04, .015), 42),
    'slit': shot(at, 'slit', (.04, -.13, .07), (.035, -.12, .065), (-.01, -.05, .013), 50),
    'fail_dry': shot(at, 'fail_dry', (.15, -.28, .12), (.13, -.25, .11), (0, 0, .02), 40),
    'air': shot(at, 'air', (.0, -.18, .1), (.0, -.16, .095), (-.035, -.05, .045), 45),
    'feed': shot(at, 'feed', (-.04, -.14, .05), (-.035, -.13, .048), (-.012, -.05, .014), 48),
    'write': shot(at, 'write', (.12, -.3, .16), (.1, -.26, .14), (-.03, 0, .02), 40),
    'loop': shot(at, 'loop', (.12, -.32, .15), (.14, -.36, .17), (-.03, -.05, .05), 40),
}
PLAN = beat_plan(at, ORDER, END)


def update(t):
    show(TK, pop(t, at('tank', .15))); show(NIB, pop(t, at('tank', .15)), (.35, 1, 1))
    # tank ink level (local units): drops in the flood, refilled for the rebuild, then drops slowly while writing
    lvl = .075 - .05 * span(t, at('fail_flood', .1), at('fail_flood', .7)) * (1 - span(t, at('slit', 0), at('slit', .15)))
    lvl -= .012 * span(t, at('write', .1), at('write', .9)) * (1 - span(t, at('loop', 0), at('loop', .2)))
    show(TINK, pop(t, at('tank', .15)), (1, 1, lvl)); TINK.location = (-.002, 0, .0535 + lvl / 2)
    gush = span(t, at('tank', .6), at('tank', .8)) * (1 - span(t, at('fail_flood', .7), at('fail_flood', .85)))
    show(FLOOD, gush)
    r = .045 * span(t, at('fail_flood', 0), at('fail_flood', .7)) * (1 - span(t, at('slit', 0), at('slit', .15)))
    show(BLOB, 1 if r > .001 else 0, (r, r, 1)); BLOB.scale = (max(r, .001), max(r, .001) * .8, 1)
    show(SLIT, pop(t, at('slit', .2)))
    # ink creeping into the slit; draining dry in fail 2
    sfill = span(t, at('slit', .45), at('slit', .8)) * (1 - span(t, at('fail_dry', .3), at('fail_dry', .55))) + span(t, at('feed', .3), at('feed', .6))
    sfill = min(sfill, 1.) * .022; show(SINK, 1 if sfill > .0005 else 0, (1, 1, max(sfill, .0005))); SINK.location = (0, 0, .023 - sfill / 2)
    # the pen moves across the paper while drawing (fail 2 and the payoff)
    mv1 = span(t, at('fail_dry', .05), at('fail_dry', .8)); mv2 = span(t, at('write', .1), at('write', .9))
    y = -.05 + .1 * (mv1 if t < at('air', 0) else (mv2 if t >= at('write', 0) else 0))
    if t >= at('loop', 0): y = .05 - .1 * span(t, at('loop', .1), at('loop', .5))
    x = -.03 + .004 * math.sin((y + .05) / .1 * 40 * .8) if t >= at('write', 0) else 0
    PEN.location = (x, y, .002)
    L1.hide_render = t < at('fail_dry', .05) or t > at('loop', .2); L1.data.bevel_factor_end = min(mv1, .3) if t < at('air', 0) else .3
    L2.hide_render = t < at('write', .1); L2.data.bevel_factor_end = mv2
    show(FD, pop(t, at('feed', .1))); show(CH, pop(t, at('feed', .2))); CH.data.bevel_factor_end = span(t, at('feed', .25), at('feed', .5))
    show(AIRC, pop(t, at('air', .3)))
    # air bubbles slip up the groove into the tank as ink leaves
    bub = span(t, at('air', .45), at('air', .6)) * (1 - span(t, at('feed', 0), at('feed', .1))) + span(t, at('write', .1), at('write', .2)) * (1 - span(t, at('loop', .2), at('loop', .4)))
    for i, b in enumerate(BUBS):
        u = (t * .7 + i / len(BUBS)) % 1.
        b.location = (-.0075 + .004 * u * (u > .6), .002, .008 + .07 * u); show(b, min(bub, 1) * ss((1 - u) / .2), (.0016, .0016, .0016))
    move_cam(cam, tgt, PLAN, SHOTS, t)


render(sc, TL, update)
