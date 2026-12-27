"""How It Ticks 3D, build style (2026-12-16): why scissors cut harder near the hinge (two levers on one pivot).
One craft table. Script: scripts/ht3d/scissors.json. Units are metres."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_build import *  # noqa: F401,F403

sc, TL = setup(); at = timeline_at(TL); END = TL['seconds']
studio(sc, floor=(.55, .55, .58), back=(.05, .05, .06), size=.5, power=1.)
STEEL = brushed('steel', (.78, .78, .8), .18); ORANGE = plastic('handle', (.95, .4, .05), .3)
CARD = mat('cardboard', (.6, .42, .24), .8, bump=.4); HOT = mat('force', (1., .2, .1), .4, emit=2.)
# 2026-12-27: the table top lay in the SAME plane as the studio floor (z=0), and two surfaces in one plane render black.
# Look check run 52133351989: brightness 75 against 115 at +4 stops, colour saturation 9 against 12, and at +4 stops the
# orange handles and red arrows washed out to white (the people check then read a pale blob as a finger; no hand is built
# in this file). Now the top sits 2 mm above the floor, and the mat is a brighter teal. Before: centre z -.005, height .01,
# colour (.12, .35, .25).
box('table', (0, 0, .0005), (.8, .6, .003), mat('mat', (.08, .42, .52), .7), .001, 0)

H = .05                                           # height the scissors float at
ROOT = empty('scissors', (0, 0, H))


def half(name, z, sign):
    g = empty(name, (0, 0, z), ROOT); g.rotation_mode = 'XYZ'
    b = box(name + '_blade', (0, 0, 0), (.1, .012, .0025), STEEL, .0012, 0); adopt(b, g, (.05, -.004 * sign, 0))
    tipb = cone(name + '_tip', (0, 0, 0), .006, .0005, .02, STEEL, rot=(0, math.radians(90), 0)); adopt(tipb, g, (.108, -.004 * sign, 0))
    tipb.scale = (1, 1, 1)
    adopt(box(name + '_shank', (0, 0, 0), (.03, .008, .003), STEEL, .001, 0), g, (-.018, 0, 0))
    ring = tube(name + '_ring', [(.014 * math.cos(2 * math.pi * i / 32), .01 * math.sin(2 * math.pi * i / 32), 0) for i in range(33)], .0035, ORANGE)
    adopt(ring, g, (-.048, .006 * sign, 0))
    return g


A = half('upper', .0016, 1); B = half('lower', -.0016, -1)
SCREW = adopt(cyl('screw', (0, 0, 0), .0045, .009, mat('screw', (.85, .7, .3), .25, 1.), verts=32, bevel=.001), ROOT, (0, 0, 0))
ARROWS = []
for k, s in enumerate((1, -1)):                   # glowing squeeze arrows at the cut
    g = empty('force%d' % k, (0, 0, 0)); g.rotation_mode = 'XYZ'
    adopt(cyl('force_shaft%d' % k, (0, 0, 0), .002, .02, HOT, rot=(math.radians(90), 0, 0)), g, (0, s * .02, 0))
    adopt(cone('force_head%d' % k, (0, 0, 0), .005, 0, .01, HOT, rot=(math.radians(90 * s), 0, 0)), g, (0, s * .006, 0))
    ARROWS.append((g, s))

CARDG = empty('card', (0, 0, 0))
adopt(box('card_lower', (0, 0, 0), (.16, .002, H - .004), CARD, .0005, 0), CARDG, (.082, 0, (H - .004) / 2))
STRIP = adopt(box('card_strip', (0, 0, 0), (.16, .002, .016), CARD, .0005, 0), CARDG, (.082, 0, H + .006))
STRIP.rotation_mode = 'XYZ'

cam, tgt = film_camera(sc, 9.)
ORDER = ['blades', 'fail_slide', 'pivot', 'tip', 'fail_tip', 'hinge', 'cut', 'loop']
SHOTS = {
    'blades': shot(at, 'blades', (.02, -.2, .26), (.02, -.17, .23), (.03, 0, .04), 40),
    'fail_slide': shot(at, 'fail_slide', (.05, -.2, .2), (.05, -.18, .18), (.04, 0, .035), 42),
    'pivot': shot(at, 'pivot', (-.01, -.07, .13), (-.008, -.06, .12), (0, 0, H), 55),
    'tip': shot(at, 'tip', (.08, -.16, .2), (.075, -.14, .18), (.06, 0, H), 45),
    'fail_tip': shot(at, 'fail_tip', (.09, -.09, .13), (.085, -.08, .12), (.075, 0, H), 50),
    'hinge': shot(at, 'hinge', (.04, -.16, .2), (.035, -.14, .18), (.04, 0, H), 45),
    'cut': shot(at, 'cut', (.03, -.1, .15), (.025, -.09, .14), (.025, 0, H), 50),
    'loop': shot(at, 'loop', (.02, -.17, .23), (.02, -.2, .26), (.03, 0, .04), 40),
}
PLAN = beat_plan(at, ORDER, END)
OPEN = 28


def card_x(t):                                    # where the cut point sits along the blades
    return .075 - .055 * span(t, at('hinge', .15), at('hinge', .7)) + .055 * span(t, at('loop', 0), at('loop', .3))


def update(t):
    # opening angle of each half (degrees)
    ang = OPEN
    ang -= OPEN * .9 * span(t, at('fail_slide', .1), at('fail_slide', .3)) * (1 - span(t, at('pivot', 0), at('pivot', .3)))
    ang -= OPEN * .45 * span(t, at('fail_tip', .1), at('fail_tip', .35)) * (1 - span(t, at('fail_tip', .75), at('fail_tip', .95)))
    ang += wobble(t, at('fail_tip', .35), .9, 2.5, 10)
    ang -= OPEN * .97 * span(t, at('cut', .15), at('cut', .55)) * (1 - span(t, at('loop', .4), at('loop', .7)))
    # fail 1: no pivot, so the blades slide apart instead of cutting
    apart = span(t, at('fail_slide', .3), at('fail_slide', .6)) * (1 - span(t, at('pivot', .05), at('pivot', .4)))
    A.location = (.02 * apart, .04 * apart, .0016 + .002 * apart); B.location = (.02 * apart, -.045 * apart, -.0016 - .03 * apart)
    A.rotation_euler = (math.radians(-25) * apart, 0, math.radians(ang)); B.rotation_euler = (math.radians(30) * apart, 0, -math.radians(ang))
    # 2026-12-18. SAME EMPTY OPENING as click_pen and mech_pencil. Beat table: `blades` runs 0.35-5.66 s, so
    # .15 put the blades on screen at 1.15 s and frame 20 (0.83 s) was EMPTY.
    # It looked worse here than in the other two and I first called it a camera fault, "seeing past the set".
    # WRONG, and the render disproved it: frame 65 shows the blades tight and sharp. This scene's backdrop is
    # near-black by design (studio(..., back=(.05,.05,.06))), so an empty frame reads as black rather than as a
    # beige desk. Same cause, different-looking symptom. Checking frame 65 is what settled it.
    for g in (A, B): show(g, pop(t, at('blades', .04)))   # 0.56 s
    show(SCREW, pop(t, at('pivot', .4)))
    # the cardboard: bends in fail 1, sits near the tips, then slides deep toward the hinge
    x = card_x(t); show(CARDG, pop(t, at('blades', .5)))
    CARDG.location = (x, 0, 0); CARDG.rotation_mode = 'XYZ'
    CARDG.rotation_euler = (math.radians(12) * span(t, at('fail_slide', .25), at('fail_slide', .5)) * (1 - span(t, at('pivot', 0), at('pivot', .3))), 0, 0)
    cut = span(t, at('cut', .5), at('cut', .8)) * (1 - span(t, at('loop', .5), at('loop', .7)))
    STRIP.location = (.082 + .01 * cut, -.03 * cut, H + .006 - .02 * cut); STRIP.rotation_euler = (math.radians(-70) * cut, 0, 0)
    # squeeze arrows: small out at the tip, big near the hinge
    f = .45 + 1.6 * span(t, at('hinge', .3), at('hinge', .8))
    vis = pop(t, at('fail_tip', .2)) * (1 - span(t, at('fail_tip', .9), at('fail_tip', 1))) + pop(t, at('cut', .1)) * (1 - span(t, at('cut', .85), at('cut', 1)))
    for g, s in ARROWS:
        g.location = (x, 0, H); show(g, min(vis, 1.2), (1, f, 1))
    move_cam(cam, tgt, PLAN, SHOTS, t)


render(sc, TL, update)
