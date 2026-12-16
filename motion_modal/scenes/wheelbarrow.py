"""How It Ticks 3D, build style (2026-12-16): why a wheelbarrow makes bricks feel light (a second-class lever).
One yard. Script: scripts/ht3d/wheelbarrow.json. Units are metres."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_build import *  # noqa: F401,F403

sc, TL = setup(); at = timeline_at(TL); END = TL['seconds']
studio(sc, floor=(.32, .3, .26), back=(.05, .06, .07), size=2.4, power=1.)
TUB = mat('tub', (.08, .35, .65), .3, .6, coat=.5); BRICK = mat('brick', (.6, .2, .1), .85, bump=.5)
WOOD = mat('handle', (.55, .35, .15), .45, coat=.3); TIRE = mat('tire', (.04, .04, .045), .6); RIM = brushed('rim', (.75, .75, .78), .25)
UP = mat('up', (.15, .9, .3), .4, emit=2.); DOWN = mat('down', (1., .25, .1), .4, emit=2.)
AX = (.38, 0, .16)                                # wheel axle: the pivot

ROOT = empty('barrow', AX); ROOT.rotation_mode = 'XYZ'
W = .32
tub_parts = [box('tub_floor', (.08, 0, .28), (.5, .4, .02), TUB, .01, 0),
             box('tub_back', (-.17, 0, .38), (.02, .4, .2), TUB, .008, 0),
             box('tub_front', (.34, 0, .4), (.02, .4, .22), TUB, .008, 0, rot=(0, math.radians(-25), 0)),
             box('tub_l', (.08, .2, .38), (.5, .02, .2), TUB, .008, 0), box('tub_r', (.08, -.2, .38), (.5, .02, .2), TUB, .008, 0),
             box('leg_l', (-.1, .13, .14), (.03, .03, .26), RIM, .005, 0), box('leg_r', (-.1, -.13, .14), (.03, .03, .26), RIM, .005, 0)]
TUBG = group('tub', AX, tub_parts, ROOT); TUBG.location = (0, 0, 0)
bricks = []
for i in range(18):
    x, y, z = .0 + .14 * (i % 3), -.06 + .12 * ((i // 3) % 2), .32 + .06 * (i // 6)
    bricks.append(box('brick%d' % i, (x, y, z), (.12, .1, .058), BRICK, .004, 0))
for i in range(3):
    bricks.append(box('brick_top%d' % i, (.04 + .12 * i, 0, .5), (.1, .12, .058), BRICK, .004, 0, rot=(0, 0, math.radians(90))))
BRK = group('bricks', AX, bricks, ROOT); BRK.location = (0, 0, 0)
WHEEL = empty('wheel', (0, 0, 0), ROOT); WHEEL.rotation_mode = 'XYZ'
SPIN = empty('wheel_spin', (0, 0, 0), WHEEL); SPIN.rotation_mode = 'XYZ'
adopt(cyl('tire', (0, 0, 0), .155, .07, TIRE, rot=(math.radians(90), 0, 0), verts=64, bevel=.02), SPIN)
adopt(cyl('hub', (0, 0, 0), .09, .075, RIM, rot=(math.radians(90), 0, 0), verts=32), SPIN)
for k in range(5):
    adopt(box('spoke%d' % k, (0, 0, 0), (.15, .02, .01), RIM, .003, 0, rot=(0, math.radians(72 * k), 0)), SPIN, (0, -.04, 0)).rotation_euler = (0, math.radians(72 * k), 0)
HANDLES = []
for s in (1, -1):
    h = empty('handle_%d' % s, (.2 - AX[0], s * .15, .26 - AX[2]), ROOT)
    adopt(box('handle_bar_%d' % s, (0, 0, 0), (1., .035, .035), WOOD, .01, 0), h, (-.5, 0, 0))
    adopt(cyl('grip_%d' % s, (0, 0, 0), .025, .12, TIRE, rot=(0, math.radians(90), 0)), h, (-.97, 0, 0))
    HANDLES.append(h)


def arrow(name, m, pointing):
    g = empty(name, (0, 0, 0)); g.rotation_mode = 'XYZ'
    adopt(cyl(name + '_shaft', (0, 0, 0), .018, .2, m), g, (0, 0, -.1 * pointing))
    adopt(cone(name + '_head', (0, 0, 0), .045, 0, .08, m, rot=(0, math.radians(180), 0) if pointing < 0 else (0, 0, 0)), g, (0, 0, .0))
    return g


WT = arrow('weight', DOWN, -1); LIFT = arrow('lift', UP, 1)

cam, tgt = film_camera(sc, 10.)
ORDER = ['bricks', 'fail_lift', 'wheel', 'fail_short', 'handles', 'lift', 'roll', 'loop']
SHOTS = {
    'bricks': shot(at, 'bricks', (.6, -2.1, 1.1), (.5, -1.8, .95), (0, 0, .3), 40),
    'fail_lift': shot(at, 'fail_lift', (.3, -1.3, .7), (.25, -1.2, .65), (0, 0, .3), 42),
    'wheel': shot(at, 'wheel', (.9, -.9, .4), (.85, -.8, .38), (.38, 0, .18), 45),
    'fail_short': shot(at, 'fail_short', (-.3, -1.5, .6), (-.25, -1.4, .55), (0, 0, .3), 40),
    'handles': shot(at, 'handles', (-.2, -2., .9), (-.15, -1.85, .85), (-.15, 0, .3), 38),
    'lift': shot(at, 'lift', (-.1, -2.1, .8), (-.05, -1.95, .75), (-.1, 0, .4), 36),
    'roll': shot(at, 'roll', (.4, -2.3, .9), (1.2, -2.2, .9), (.6, 0, .35), 36),
    'loop': shot(at, 'loop', (.5, -1.8, .95), (.6, -2.1, 1.1), (0, 0, .3), 40),
}
PLAN = beat_plan(at, ORDER, END)


def update(t):
    show(TUBG, pop(t, at('bricks', .45))); show(BRK, pop(t, at('bricks', .1)))
    show(WHEEL, pop(t, at('wheel', .3)))
    short = pop(t, at('fail_short', .1)); grow = span(t, at('handles', .15), at('handles', .6))
    for h in HANDLES: show(h, short, (.25 + .75 * grow, 1, 1))
    # tilt about the axle (degrees, + = handles up)
    tilt = 2.5 * span(t, at('fail_short', .35), at('fail_short', .55)) * (1 - span(t, at('fail_short', .8), at('fail_short', .95)))
    tilt += 14 * span(t, at('lift', .2), at('lift', .6)) * (1 - span(t, at('loop', .2), at('loop', .5)))
    jig = wobble(t, at('fail_lift', .25), 1.4, .006, 11)
    roll = .9 * span(t, at('roll', .1), at('roll', .9)) * (1 - span(t, at('loop', 0), at('loop', .01)))
    ROOT.location = (AX[0] + roll, 0, AX[2] + jig); ROOT.rotation_euler = (0, math.radians(tilt), 0)
    SPIN.rotation_euler = (0, roll / .155, 0)
    # the brick pile sinks a little in the stuck fail (nothing lifts)
    WT.location = (.15 + roll, 0, .62); show(WT, pop(t, at('fail_lift', .1)) * (1 - span(t, at('roll', .1), at('roll', .3))), (1, 1, 1.4))
    hx = .2 - .97 * (.25 + .75 * grow)
    a = math.radians(tilt); lx, lz = hx - AX[0], .26 - AX[2]
    LIFT.location = (AX[0] + roll + lx * math.cos(a) + lz * math.sin(a), -.15, AX[2] + jig - lx * math.sin(a) + lz * math.cos(a) + .14)
    small = .35 + .9 * (1 - grow)                 # long handles: you lift a lot less
    show(LIFT, (pop(t, at('fail_short', .3)) * (1 - span(t, at('fail_short', .9), at('fail_short', 1))) +
                pop(t, at('lift', .3)) * (1 - span(t, at('roll', .1), at('roll', .3)))), (small, small, small))
    move_cam(cam, tgt, PLAN, SHOTS, t)


render(sc, TL, update)
