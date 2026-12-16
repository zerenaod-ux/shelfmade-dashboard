"""How It Ticks 3D, build style (2026-12-16): why a bottle opener needs its little lip (a second-class lever).
One bar top, one bottle. Script: scripts/ht3d/bottle_opener.json. Units are metres."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_build import *  # noqa: F401,F403

sc, TL = setup(); at = timeline_at(TL); END = TL['seconds']
studio(sc, floor=(.22, .13, .07), back=(.04, .045, .05), size=.6, power=1.)
GLASS = mat('bottle', (.16, .38, .12), .05, coat=.4, glass=.9)
CAPM = mat('cap', (.75, .08, .06), .25, .9, coat=.5); STEEL = brushed('steel', (.72, .72, .75), .22)
DARK = mat('dark', (.05, .05, .05), .4)
box('bar_top', (0, 0, -.01), (.9, .6, .02), mat('counter', (.3, .18, .09), .35, coat=.4, bump=.2), .004, 0)

cyl('bottle_body', (0, 0, .08), .03, .16, GLASS, verts=64)
cone('bottle_shoulder', (0, 0, .185), .03, .013, .05, GLASS)
cyl('bottle_neck', (0, 0, .229), .013, .038, GLASS, verts=48)
cyl('bottle_lip', (0, 0, .249), .0148, .006, GLASS, verts=48, bevel=.002)

TOPZ = .262                                       # top face of the cap
P = (-.012, 0, TOPZ + .001)                        # where the opener's tip rests on the cap: the pivot
cap_parts = [cyl('cap_top', (0, 0, TOPZ - .003), .0165, .006, CAPM, verts=64, bevel=.0012)]
for k in range(21):                               # a crown cap has 21 crimped teeth
    a = 2 * math.pi * k / 21
    cap_parts.append(box('crimp%d' % k, (.0168 * math.cos(a), .0168 * math.sin(a), TOPZ - .0075), (.0022, .0042, .006), CAPM, .0005, 0, rot=(0, 0, a)))
CAP = group('cap', P, cap_parts); CAP.rotation_mode = 'XYZ'

BAR = group('plain_bar', (.04, 0, TOPZ + .006), [box('plain_bar_body', (.04, 0, TOPZ + .006), (.11, .022, .003), STEEL, .001, 0)])
BAR.rotation_mode = 'XYZ'
op = [box('opener_body', (.046, 0, TOPZ + .002), (.12, .03, .003), STEEL, .001, 0),
      box('opener_hole', (.006, 0, TOPZ + .0021), (.02, .018, .0032), DARK, .002, 0),
      box('opener_lip', (.0185, 0, TOPZ - .004), (.003, .026, .011), STEEL, .0008, 0),
      box('opener_hook', (.0165, 0, TOPZ - .0095), (.005, .026, .0025), STEEL, .0008, 0),
      box('opener_grip', (.09, 0, TOPZ + .002), (.04, .034, .006), mat('grip', (.05, .05, .06), .5, coat=.3), .002, 0)]
OPN = group('opener', P, op); OPN.rotation_mode = 'XYZ'

cam, tgt = film_camera(sc, 9.)
ORDER = ['cap', 'fail_pull', 'bar', 'fail_slip', 'lip', 'lever', 'pop', 'loop']
CAPC = (0, 0, TOPZ - .004)
SHOTS = {
    'cap': shot(at, 'cap', (.14, -.32, .3), (.11, -.27, .29), (0, 0, .17), 45),
    'fail_pull': shot(at, 'fail_pull', (.05, -.11, .29), (.045, -.1, .285), CAPC, 60),
    'bar': shot(at, 'bar', (.07, -.14, .3), (.06, -.13, .295), (.02, 0, TOPZ), 55),
    'fail_slip': shot(at, 'fail_slip', (.09, -.17, .29), (.08, -.16, .285), (.04, 0, TOPZ - .02), 50),
    'lip': shot(at, 'lip', (.035, -.1, .268), (.03, -.09, .266), (.012, 0, TOPZ - .004), 70),
    'lever': shot(at, 'lever', (.1, -.19, .3), (.09, -.17, .3), (.03, 0, TOPZ + .01), 50),
    'pop': shot(at, 'pop', (.12, -.25, .3), (.12, -.25, .31), (0, 0, .28), 42),
    'loop': shot(at, 'loop', (.11, -.27, .29), (.14, -.32, .3), (0, 0, .17), 45),
}
PLAN = beat_plan(at, ORDER, END)


def lever(t):
    """opener lift angle (degrees, + = handle up) and cap state."""
    a = 14 * span(t, at('lever', .25), at('lever', .9)) + 6 * span(t, at('pop', 0), at('pop', .25))
    a *= 1 - span(t, at('loop', .1), at('loop', .4))
    return a


def update(t):
    show(CAP, pop(t, at('cap', .15)))
    # fail 1: the cap barely twitches when pulled
    CAP.location = (P[0], 0, P[2] + .0015 * span(t, at('fail_pull', .2), at('fail_pull', .45)) * (1 - span(t, at('fail_pull', .5), at('fail_pull', .6)))
                    + wobble(t, at('fail_pull', .6), .8, .0008, 12))
    # fail 2: a plain bar slips off the round cap and clatters to the counter
    slip = span(t, at('fail_slip', .15), at('fail_slip', .55)); drop = span(t, at('fail_slip', .4), at('fail_slip', .75))
    show(BAR, pop(t, at('bar', .2)) * (1 - span(t, at('lip', 0), at('lip', .15))))
    BAR.location = (.04 + .03 * slip, .01 * slip, TOPZ + .006 - .245 * drop * drop)
    BAR.rotation_euler = (math.radians(30) * drop, math.radians(-10 - 60 * drop), 0)
    show(OPN, pop(t, at('lip', .2)))
    a = lever(t); OPN.rotation_euler = (0, -math.radians(a), 0)
    # the cap edge under the lip rises with the lever, then the cap pops free and flips away
    fly = span(t, at('pop', .2), at('pop', .75)); back = span(t, at('loop', .1), at('loop', .4))
    tilt = min(a, 14) * (1 - fly) * (1 - back)
    if fly > 0 and back < 1:
        CAP.location = (P[0] - .05 * fly, .01 * fly, P[2] + .09 * math.sin(math.pi * min(fly, 1) * .8) + .02 * fly)
        CAP.rotation_euler = (math.radians(40 * fly), -math.radians(14 + 400 * fly), 0)
        if back > 0: CAP.location = (P[0], 0, P[2]); CAP.rotation_euler = (0, 0, 0)
    else:
        CAP.rotation_euler = (0, -math.radians(tilt * .55), 0)
    move_cam(cam, tgt, PLAN, SHOTS, t)


render(sc, TL, update)
