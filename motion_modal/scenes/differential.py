"""How It Ticks 3D, build style (2026-12-16): why car wheels don't turn at the same speed (the open differential).
One garage floor with a rear axle on stands. Script: scripts/ht3d/differential.json. Units are metres."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_build import *  # noqa: F401,F403

sc, TL = setup(); at = timeline_at(TL); END = TL['seconds']
# 2026-12-22 remake: the first film measured brightness 103 (target 115) and saturation 4 of 255, all grey. A dark blue
# polished floor under the steel and gold gears; the backdrop colour and the coloured rim light come from studio().
# The old floor: (.3, .3, .32).
studio(sc, floor=(.06, .09, .15), back=(.05, .055, .065), size=2.2, power=1.)
STEEL = brushed('steel', (.72, .72, .75), .22); RINGM = mat('ring_gear', (.9, .65, .25), .25, 1.); SIDE = brushed('side', (.55, .7, .9), .2)
SPIDER = mat('spider', (.95, .3, .1), .3, .8, coat=.3); TIRE = mat('tire', (.04, .04, .045), .6, bump=.4); RIM = brushed('rim', (.8, .8, .82), .2)
PATHM = mat('path', (.95, .8, .2), .4, emit=1.5); SMOKE = mat('smoke', (.85, .85, .85), .6, alpha=.4); CARR = xray('carrier', (.8, .85, .95), .18)
Z = .3
WH = []
for s in (1, -1):
    w = empty('wheel_%d' % s, (s * .85, 0, Z)); w.rotation_mode = 'XYZ'
    adopt(cyl('tire_%d' % s, (0, 0, 0), .3, .2, TIRE, rot=(0, math.radians(90), 0), verts=64, bevel=.05), w)
    adopt(cyl('rim_%d' % s, (0, 0, 0), .19, .21, RIM, rot=(0, math.radians(90), 0), verts=32), w)
    for k in range(5):
        adopt(box('rim_spoke_%d_%d' % (s, k), (0, 0, 0), (.22, .04, .3), RIM, .01, 0, rot=(math.radians(72 * k), 0, 0)), w).rotation_euler = (math.radians(72 * k), 0, 0)
    WH.append(w)
SOLID = cyl('solid_axle', (0, 0, Z), .03, 1.5, STEEL, rot=(0, math.radians(90), 0), verts=24)
HALVES = []
for s in (1, -1):
    h = empty('half_%d' % s, (s * .06, 0, Z)); h.rotation_mode = 'XYZ'
    adopt(cyl('half_shaft_%d' % s, (0, 0, 0), .03, .72, STEEL, rot=(0, math.radians(90), 0), verts=24), h, (s * .36, 0, 0))
    g, sp = gear('side_gear_%d' % s, (0, 0, 0), .07, 14, .03, SIDE, axis='x'); adopt(g, h)
    HALVES.append(h)
CARRIER = empty('carrier', (0, 0, Z)); CARRIER.rotation_mode = 'XYZ'
RG, RGS = gear('ring_gear', (0, 0, 0), .2, 36, .03, RINGM, axis='x'); adopt(RG, CARRIER, (.12, 0, 0))
adopt(cyl('carrier_case', (0, 0, 0), .13, .2, CARR, rot=(0, math.radians(90), 0), verts=48), CARRIER)
SPIDERS = []
for s in (1, -1):
    sg, sps = gear('spider_%d' % s, (0, 0, 0), .045, 10, .025, SPIDER, axis='z'); adopt(sg, CARRIER, (0, 0, s * .065))
    adopt(cyl('spider_pin_%d' % s, (0, 0, 0), .01, .06, STEEL), CARRIER, (0, 0, s * .065))
    SPIDERS.append((sps, s))
PIN, PINS = gear('pinion', (.12, -.26, Z), .06, 12, .05, STEEL, axis='y')
DRIVE = cyl('drive_shaft', (.12, -.75, Z), .035, .9, STEEL, rot=(math.radians(90), 0, 0), verts=24)
TC = -2.5                                         # turning left around a point out at x = -2.5: the outer wheel's path is twice as long
ARCS = [tube('path_%d' % i, [(TC + r * math.cos(a), r * math.sin(a), .004) for a in [k * math.pi / 3 / 30 for k in range(31)]], .015, PATHM)
        for i, r in enumerate((2.5 - .85, 2.5 + .85))]
SM = dots('smoke', 18, SMOKE, 1., 10)

cam, tgt = film_camera(sc, 12.)
ORDER = ['axle', 'turn', 'fail_skid', 'split', 'fail_free', 'spider', 'diff', 'loop']
# NOT PASSED (look check 51325670013, read 6:26 AM CT Dec 23): from this angle the studio wall's edge shows at the left and the
# diff and loop shots still cut a wheel. Do not full-render this film until studio-private FUTURE-PLAN.md item 2.9 is built.
# 2026-12-23 5:53 AM CT, after look check 51319564215: seen from the front the 1.7 m axle is wider than the tall frame, so
# the right wheel was cut in the axle, diff and loop shots (and the 12 percent closer wide shots of 2026-12-22 made it
# worse). These three shots now look along the axle from a three-quarter angle, so both wheels fit and the machine is
# larger. Before: axle (.72, -2.1, 1.15) to (.65, -1.9, 1.05); diff (.8, -2., 1.2) to (.7, -1.8, 1.1); loop (.8, -2.3, 1.25) to (.9, -2.6, 1.4).
SHOTS = {
    # 2026-12-23: the opening shot starts about 20 percent closer (the car axle was small in the tall frame). Before: (.9, -2.6, 1.4) to (.8, -2.3, 1.25).
    'axle': shot(at, 'axle', (1.7, -1.7, 1.1), (1.5, -1.5, 1.0), (0, 0, .3), 24),
    'turn': shot(at, 'turn', (.6, -2.6, 3.4), (.5, -2.4, 3.2), (-.4, .9, 0), 26),
    'fail_skid': shot(at, 'fail_skid', (-1.6, -1.3, .7), (-1.5, -1.2, .65), (-.85, 0, .2), 34),
    'split': shot(at, 'split', (.35, -.9, .7), (.3, -.8, .65), (0, 0, Z), 36),
    'fail_free': shot(at, 'fail_free', (.6, -1.4, .8), (.55, -1.3, .75), (0, -.2, Z), 32),
    'spider': shot(at, 'spider', (.3, -.7, .75), (.28, -.64, .7), (0, 0, Z), 38),
    'diff': shot(at, 'diff', (1.5, -1.5, 1.05), (1.35, -1.35, .98), (0, 0, .3), 24),
    'loop': shot(at, 'loop', (1.5, -1.5, 1.0), (1.7, -1.7, 1.1), (0, 0, .3), 24),
}
PLAN = beat_plan(at, ORDER, END)


def spins(t):
    """(left, right, carrier) wheel speeds in rad/s."""
    base = 4.
    on = span(t, at('axle', .5), at('axle', .7)) * (1 - span(t, at('split', 0), at('split', .15)))
    on2 = span(t, at('diff', .05), at('diff', .2)) * (1 - span(t, at('loop', .6), at('loop', .9)))
    bend = span(t, at('diff', .5), at('diff', .7)) * (1 - span(t, at('loop', .2), at('loop', .4)))
    L = base * (on + on2 * (1 - .4 * bend)); R = base * (on + on2 * (1 + .4 * bend))
    return L, R


def update(t):
    # 2026-12-23 5:20 AM CT: the 10 s opening beat had an empty floor for 1.2 s and only two wheels until 2.75 s (my review
    # of render 51060404526: weak opening). The parts still build from zero, but sooner: wheels at once, the axle at
    # 0.6 s, the drive at 2 s. Before: wheels at .1 of the beat, axle at .25, pin and drive at .4.
    for w in WH: show(w, pop(t, at('axle', 0)))
    show(SOLID, pop(t, at('axle', .06)) * (1 - span(t, at('split', 0), at('split', .1))))
    split = span(t, at('split', .1), at('split', .4))
    for h, s in zip(HALVES, (1, -1)): show(h, pop(t, at('split', .1)))
    for o in (PIN, DRIVE): show(o, pop(t, at('axle', .2)))
    show(CARRIER, pop(t, at('spider', .15)))
    for o in ARCS: o.hide_render = not (at('turn', .1) < t < at('fail_skid', 1))
    for o in ARCS: o.data.bevel_factor_end = span(t, at('turn', .1), at('turn', .6))
    angL = angle(t, lambda u: spins(u)[0]); angR = angle(t, lambda u: spins(u)[1])
    skid = span(t, at('fail_skid', .1), at('fail_skid', .25)) * (1 - span(t, at('fail_skid', .85), at('fail_skid', 1)))
    WH[1].rotation_euler = (angL + wobble(t, at('fail_skid', .3), 1.2, .1, 9) * 0, 0, 0); WH[0].rotation_euler = (angR, 0, 0)
    # fail 1: the inner tire scrubs and smokes, the whole axle shudders
    shud = .012 * skid * math.sin(t * 70)
    WH[1].location = (-.85, shud, Z + abs(shud)); WH[0].location = (.85, 0, Z)
    for i, o in enumerate(SM):
        u = (t * .8 + rnd(i, 1)) % 1.
        o.location = (-.85 + (rnd(i, 2) - .5) * .25, .25 + .6 * u, .02 + .25 * u); show(o, skid * (1 - u), (.06 + .1 * u,) * 3)
    for h, s in zip(HALVES, (1, -1)):
        h.rotation_euler = ((angR if s > 0 else angL), 0, 0)
        h.location = (s * .06, 0, Z)
    carrier = (angL + angR) / 2
    free = span(t, at('fail_free', .15), at('fail_free', .3)) * (1 - span(t, at('spider', 0), at('spider', .1)))
    pin_ang = carrier * 3.3 + angle(t, lambda u: 12 * span(u, at('fail_free', .15), at('fail_free', .3)) * (1 - span(u, at('spider', 0), at('spider', .1))))
    PINS.rotation_euler = (0, 0, pin_ang)
    CARRIER.rotation_euler = (carrier, 0, 0)
    for sps, s in SPIDERS: sps.rotation_euler = (0, 0, s * (angR - angL) / 2 * (.07 / .045))
    move_cam(cam, tgt, PLAN, SHOTS, t)


render(sc, TL, update)
