"""How It Ticks 3D, build style (2026-12-16): why a roller blind stops where you let go (spring roller with a pawl and ratchet).
One window. Script: scripts/ht3d/roller_blind.json. Units are metres."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_build import *  # noqa: F401,F403

sc, TL = setup(); at = timeline_at(TL); END = TL['seconds']
studio(sc, floor=(.4, .36, .3), back=(.08, .08, .09), size=2.5, power=1.)
WALL = mat('wall', (.78, .74, .68), .85, bump=.2); FRAME = mat('frame', (.92, .92, .9), .35, coat=.5)
SKY = mat('sky', (.55, .75, 1.), .5, emit=2.); FAB = mat('fabric', (.85, .55, .2), .9, bump=.6)
ROLL = xray('roller', (.9, .9, .95), .25); STEEL = brushed('steel', (.72, .72, .75), .22)
PAWL = mat('pawl', (1., .25, .1), .3, .5, emit=1.5); SPRM = mat('spring', (.3, .3, .33), .3, .9)
box('wall_l', (-.85, 0, 1.3), (.7, .1, 2.6), WALL, .01, 0); box('wall_r', (.85, 0, 1.3), (.7, .1, 2.6), WALL, .01, 0)
box('wall_top', (0, 0, 2.3), (1., .1, .6), WALL, .01, 0); box('wall_bot', (0, 0, .4), (1., .1, .8), WALL, .01, 0)
box('sky', (0, .4, 1.4), (1.4, .02, 1.4), SKY, 0, 0); box('sill', (0, -.08, .8), (1.1, .16, .03), FRAME, .005, 0)
for x in (-.5, .5): box('jamb%d' % (x > 0), (x, -.03, 1.4), (.04, .04, 1.2), FRAME, .005, 0)

RZ, RR, Y = 1.93, .028, -.09                      # roller height, radius, depth
ROLLER = empty('roller', (0, Y, RZ)); ROLLER.rotation_mode = 'XYZ'
adopt(cyl('roller_tube', (0, 0, 0), RR, .98, ROLL, rot=(0, math.radians(90), 0), verts=32), ROLLER)
adopt(cyl('roller_fabric_wrap', (0, 0, 0), RR - .002, .95, xray('wrap', (.85, .55, .2), .3), rot=(0, math.radians(90), 0), verts=32), ROLLER)
SPR = coil('roller_spring', .016, .8, 34, .0025, SPRM, 'x'); SPR.location = (-.4, Y, RZ); SPR.rotation_mode = 'ZYX'
for x in (-.52, .52): box('bracket%d' % (x > 0), (x, Y + .02, RZ), (.02, .08, .08), STEEL, .005, 0)
RAT, RATS = gear('ratchet', (.5, Y, RZ), .014, 10, .008, STEEL, axis='x')
CAPE = empty('end_cap', (.485, Y, RZ)); CAPE.rotation_mode = 'XYZ'
adopt(cyl('end_cap_disc', (0, 0, 0), RR, .006, STEEL, rot=(0, math.radians(90), 0), verts=32), CAPE)
PV = empty('pawl_pivot', (0, 0, .022), CAPE); PV.rotation_mode = 'XYZ'
adopt(box('pawl_body', (0, 0, 0), (.006, .006, .02), PAWL, .002, 0), PV, (.008, 0, -.008))
FABRIC = box('fabric', (0, 0, 0), (.94, .004, 1.), FAB, .0, 0)
BAR = box('bottom_bar', (0, 0, 0), (.96, .02, .025), FRAME, .006, 0)
PULL = group('pull', (0, Y - .02, 0), [cyl('pull_cord', (0, Y - .02, -.05), .002, .1, mat('cord', (.9, .9, .88), .6), verts=8),
                                       ball('pull_ring', FRAME, 16, .012)])

cam, tgt = film_camera(sc, 11.)
ORDER = ['roll', 'fail_drop', 'spring', 'fail_snap', 'pawl', 'hold', 'tug', 'loop']
SHOTS = {
    'roll': shot(at, 'roll', (.9, -3.2, 1.5), (.8, -2.9, 1.45), (0, 0, 1.4), 32),
    'fail_drop': shot(at, 'fail_drop', (.8, -3.6, 1.1), (.7, -3.4, 1.05), (0, 0, 1.0), 30),
    'spring': shot(at, 'spring', (-.15, -.55, 2.4), (-.12, -.5, 2.36), (-.2, Y, RZ), 38),
    'fail_snap': shot(at, 'fail_snap', (.6, -2.6, 1.6), (.55, -2.4, 1.6), (0, 0, 1.5), 32),
    'pawl': shot(at, 'pawl', (.62, -.28, 2.0), (.6, -.25, 1.99), (.49, Y, RZ), 45),
    'hold': shot(at, 'hold', (.8, -3., 1.5), (.75, -2.85, 1.48), (0, 0, 1.4), 32),
    'tug': shot(at, 'tug', (.7, -.5, 2.05), (.68, -.45, 2.03), (.45, Y, RZ - .05), 36),
    'loop': shot(at, 'loop', (.8, -2.9, 1.45), (.9, -3.2, 1.5), (0, 0, 1.4), 32),
}
PLAN = beat_plan(at, ORDER, END)


def length(t):
    L = .15 + .55 * span(t, at('roll', .3), at('roll', .7))
    L += 1.15 * span(t, at('fail_drop', .2), at('fail_drop', .55)) * (1 - span(t, at('spring', 0), at('spring', .2)))
    L -= .55 * span(t, at('spring', 0), at('spring', .2)) * (1 if t < at('fail_snap', 0) else 1)
    L += .55 * span(t, at('spring', .5), at('spring', .8))
    L -= .55 * span(t, at('fail_snap', .2), at('fail_snap', .3)) * (1 - span(t, at('pawl', .3), at('pawl', .6)))
    L += .1 * span(t, at('hold', .2), at('hold', .4))
    L += .05 * span(t, at('tug', .1), at('tug', .18)) - .7 * span(t, at('tug', .25), at('tug', .55))
    L += .55 * span(t, at('loop', .1), at('loop', .5))
    return max(L, .1)


def update(t):
    L = length(t); ang = -L / RR
    for o in (ROLLER, FABRIC, BAR, PULL): show(o, pop(t, at('roll', .1)))
    ROLLER.rotation_euler = (ang, 0, 0); CAPE.rotation_euler = (ang, 0, 0)
    bounce = wobble(t, at('fail_snap', .3), .8, .06, 7) + wobble(t, at('hold', .45), .5, .01, 9)
    FABRIC.location = (0, Y - RR + .002, RZ - L / 2); FABRIC.scale = (1, 1, L)
    FABRIC.hide_render = t < at('roll', .1)
    BAR.location = (0, Y - RR, RZ - L - .012 + bounce); PULL.location = (0, Y - RR - .015, RZ - L - .03 + bounce)
    # the spring inside the roller twists tighter as the blind comes down
    show(SPR, pop(t, at('spring', .15))); SPR.rotation_euler = (0, math.radians(90), ang * .15)
    for o in (RAT, CAPE): show(o, pop(t, at('pawl', .2)))
    # pawl: drops into the ratchet when slow, flung outward when the roller spins fast
    v = abs(length(t + .04) - length(t - .04)) / .08
    fling = min(1., max(0., (v - .6) / .8))
    PV.rotation_euler = (math.radians(-60) * fling, 0, 0)
    move_cam(cam, tgt, PLAN, SHOTS, t)


render(sc, TL, update)
