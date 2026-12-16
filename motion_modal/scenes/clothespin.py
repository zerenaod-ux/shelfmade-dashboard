"""How It Ticks 3D, build style (2026-12-16): why a clothespin never lets go (two levers and a torsion spring).
One washing line. Script: scripts/ht3d/clothespin.json. Units are metres."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_build import *  # noqa: F401,F403

sc, TL = setup(); at = timeline_at(TL); END = TL['seconds']
studio(sc, floor=(.35, .45, .3), back=(.35, .5, .7), size=.6, power=1.1)
WOOD = mat('pine', (.78, .6, .38), .5, coat=.2, bump=.3); STEEL = brushed('wire', (.75, .75, .78), .2)
SHIRT = mat('shirt', (.15, .45, .85), .85, bump=.3); ROPE = mat('rope', (.92, .9, .85), .7); BAND = mat('band', (.9, .15, .2), .5)
AIR = mat('air', (.85, .95, 1.), .3, emit=1.2, alpha=.5)
L = .3                                            # height of the line
tube('line', [(0, -.6, L), (0, .6, L)], .0025, ROPE)
SH = empty('shirt', (0, 0, L)); SH.rotation_mode = 'XYZ'
adopt(box('shirt_body', (0, 0, 0), (.003, .24, .26), SHIRT, .002, 0), SH, (.004, 0, -.13))
adopt(box('shirt_fold', (0, 0, 0), (.003, .24, .02), SHIRT, .002, 0), SH, (-.004, 0, -.008))

PIN = empty('pin', (0, 0, L + .03)); PIN.rotation_mode = 'XYZ'      # origin at the spring: the pivot
HALVES = []
for s in (1, -1):
    h = empty('stick_%d' % s, (0, 0, 0), PIN); h.rotation_mode = 'XYZ'
    adopt(box('stick_body_%d' % s, (0, 0, 0), (.006, .012, .075), WOOD, .0015, 0), h, (s * .0046, 0, .004))
    adopt(box('stick_jaw_%d' % s, (0, 0, 0), (.004, .012, .012), WOOD, .0012, 0), h, (s * .0016, 0, -.03))
    HALVES.append((h, s))
SPRG = empty('spring', (0, 0, 0), PIN)
sp = coil('torsion_coil', .0045, .014, 4, .0009, STEEL, 'y'); adopt(sp, SPRG, (0, .007, 0))
ARMS = []
for s in (1, -1):
    a = adopt(tube('spring_arm_%d' % s, [(0, 0, 0), (s * .006, 0, -.018)], .0009, STEEL), SPRG, (s * .003, 0, 0)); ARMS.append(a)
BANDO = tube('rubber_band', [(.009 * math.cos(2 * math.pi * i / 40), .0085 * math.sin(2 * math.pi * i / 40), 0) for i in range(41)], .0016, BAND)
BANDO.location = (0, 0, L + .003)
WIND = dots('air', 26, AIR, 1., 8)
WPATH = poly([(-.4, -.1, L - .1), (.4, .1, L - .08)])

cam, tgt = film_camera(sc, 9.)
ORDER = ['sticks', 'fail_wind', 'band', 'fail_band', 'spring', 'lever', 'grip', 'loop']
SHOTS = {
    'sticks': shot(at, 'sticks', (.45, -.55, .4), (.38, -.47, .38), (0, 0, .22), 40),
    'fail_wind': shot(at, 'fail_wind', (.55, -.7, .35), (.5, -.65, .34), (.05, 0, .2), 38),
    'band': shot(at, 'band', (.06, -.12, .33), (.05, -.1, .325), (0, 0, L + .01), 60),
    'fail_band': shot(at, 'fail_band', (.08, -.14, .34), (.07, -.13, .335), (0, 0, L + .01), 55),
    'spring': shot(at, 'spring', (.05, -.09, .35), (.045, -.08, .345), (0, 0, L + .03), 65),
    'lever': shot(at, 'lever', (.1, -.12, .34), (.09, -.11, .34), (0, 0, L + .02), 55),
    'grip': shot(at, 'grip', (.3, -.45, .36), (.28, -.42, .35), (0, 0, .24), 42),
    'loop': shot(at, 'loop', (.38, -.47, .38), (.45, -.55, .4), (0, 0, .22), 40),
}
PLAN = beat_plan(at, ORDER, END)


def update(t):
    for h, s in HALVES: show(h, pop(t, at('sticks', .35)))
    show(SH, pop(t, at('sticks', .1)))
    # fail 1: nothing squeezes, the wind takes the shirt and the sticks
    gust = span(t, at('fail_wind', .2), at('fail_wind', .7)) * (1 - span(t, at('band', 0), at('band', .25)))
    gone = span(t, at('fail_wind', .45), at('fail_wind', .9)) * (1 - span(t, at('band', 0), at('band', .25)))
    SH.location = (.25 * gone, .1 * gone, L - .3 * gone * gone)
    flap = math.sin(t * 9) * .12 * span(t, at('grip', .3), at('grip', .5)) * (1 - span(t, at('loop', .3), at('loop', .6)))
    SH.rotation_euler = (0, math.radians(-55) * gust + flap, math.radians(30) * gone)
    PIN.location = (.12 * gone, -.03 * gone, L + .03 - .33 * gone * gone); PIN.rotation_euler = (0, math.radians(120) * gone, 0)
    on = span(t, at('fail_wind', .1), at('fail_wind', .3)) * (1 - span(t, at('fail_wind', .8), at('fail_wind', 1))) \
        + span(t, at('grip', .3), at('grip', .45)) * (1 - span(t, at('grip', .9), at('grip', 1)))
    stream(WIND, t, WPATH, .8, (.012, .0015, .0015), on, .2)
    # the jaw angle: + opens the jaws
    ang = 0.
    ang += 3 * wobble(t, at('fail_band', .25), .8, 1., 8) / 1.   # tries to open, the band won't let it
    ang += 8 * span(t, at('lever', .2), at('lever', .55)) * (1 - span(t, at('grip', .05), at('grip', .2)))
    for h, s in HALVES: h.rotation_euler = (0, -s * math.radians(ang), 0)
    # the band: on, then snaps off and flies away
    snap = span(t, at('fail_band', .55), at('fail_band', .8))
    show(BANDO, pop(t, at('band', .3)) * (1 - span(t, at('fail_band', .75), at('fail_band', .85))), (1 + 1.5 * snap, 1 + 1.5 * snap, 1))
    BANDO.location = (.05 * snap, -.02 * snap, L + .003 + .04 * snap)
    show(SPRG, pop(t, at('spring', .25)))
    for a, s in zip(ARMS, (1, -1)):
        a.rotation_mode = 'XYZ'; a.rotation_euler = (0, -s * math.radians(ang), 0)
    move_cam(cam, tgt, PLAN, SHOTS, t)


render(sc, TL, update)
