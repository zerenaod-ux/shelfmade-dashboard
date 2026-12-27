"""How It Ticks 3D, build style (2026-12-16): why a doorbell says ding and then dong (a solenoid and a spring).
One chime box on a wall. Script: scripts/ht3d/doorbell.json. Units are metres."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_build import *  # noqa: F401,F403

sc, TL = setup(); at = timeline_at(TL); END = TL['seconds']
# 2026-12-26 7:28 PM CT: with the teal wall the look check measured colour saturation 9, still under 12 (run 52035056204). The floor was grey
# (.3, .28, .25) and is a large part of the picture, so it is now warm wood. Not seen by eye yet: the look job is the judge.
studio(sc, floor=(.42, .23, .10), back=(.07, .07, .08), size=.4, power=1.)
# 2026-12-26: a painted teal wall. It was cream (.75, .72, .66), filled the frame and the look check measured colour saturation 3 against the line 12 (run 51970608345).
# 2026-12-26 8:40 PM CT, after LOOKING at the refused frames (release ht3d-cpucheck-doorbell-lookrefused-52041393343): six of the eight
# frames are close-ups filled by the BACKPLATE, not the wall. It was near black (.12, .12, .13), then cream by my blind guess (.95, .88, .72):
# grey either way. It is deep blue now, so copper, gold and steel stand out. And the pale glow cylinder over the coil hid the coil in the
# close-ups (owner rule of Dec 23: nothing see-through over the part): the glow material is now a cover that steps out (clear=True).
# The first try put this note in the middle of the line and cut BAR off (run 52027761022: name 'BAR' is not defined). My error.
WALL = mat('wall', (.05, .40, .55), .8, bump=.2); BAR = brushed('tone_bar', (.85, .7, .35), .18)
COPPER = mat('copper', (.85, .42, .2), .3, 1.); STEEL = brushed('steel', (.6, .6, .63), .25)
GLOW = mat('current', (.3, .7, 1.), .3, emit=2.5, alpha=.22, clear=True); WAVE = mat('wave', (1., .85, .5), .3, emit=3., alpha=.6)
BTNM = plastic('button', (.9, .9, .88), .3)
box('wall', (0, .03, .1), (.5, .01, .4), WALL, .002, 0)
box('backplate', (0, .022, .1), (.2, .006, .17), plastic('backplate', (.05, .17, .48), .4), .004, 0)

Z = .1
BARS = []
for s, h in ((1, .13), (-1, .1)):                 # +x = high "ding" bar, -x = low "dong" bar
    p = empty('bar_pivot_%d' % s, (s * .072, .012, Z + h / 2), None); p.rotation_mode = 'XYZ'
    adopt(box('bar_%d' % s, (0, 0, 0), (.004, .026, h), BAR, .001, 0), p, (0, 0, -h / 2))
    adopt(cyl('bar_mount_%d' % s, (0, 0, 0), .004, .02, STEEL, rot=(math.radians(90), 0, 0)), p, (0, .005, -.004))
    BARS.append(p)
    w = tube('wave_%d' % s, [(0, .02 * math.cos(2 * math.pi * i / 40), .02 * math.sin(2 * math.pi * i / 40)) for i in range(41)], .0012, WAVE)
    w.location = (s * .075, 0, Z); BARS.append(w)
DING, DWAVE, DONG, NWAVE = BARS

COIL = empty('coil', (0, 0, Z))
adopt(cyl('coil_former', (0, 0, 0), .01, .044, plastic('former', (.15, .15, .16), .4), rot=(0, math.radians(90), 0)), COIL)
wind = coil('coil_wire', .0118, .04, 22, .0012, COPPER, 'x'); adopt(wind, COIL, (-.02, 0, 0))
GL = adopt(cyl('coil_glow', (0, 0, 0), .0145, .046, GLOW, rot=(0, math.radians(90), 0)), COIL)
PL = empty('plunger', (0, 0, Z))
adopt(cyl('plunger_rod', (0, 0, 0), .0055, .06, STEEL, rot=(0, math.radians(90), 0), bevel=.001), PL)
for s in (1, -1):
    adopt(cyl('plunger_felt_%d' % s, (0, 0, 0), .0058, .004, mat('felt', (.08, .08, .09), .9), rot=(0, math.radians(90), 0)), PL, (s * .031, 0, 0))
SPR = coil('spring', .004, .05, 12, .0007, STEEL, 'x')   # a tension spring behind the bars, pulling the plunger left
SPR.location = (-.09, .0165, Z)
adopt(box('spring_arm', (0, 0, 0), (.003, .017, .003), STEEL, .0005, 0), PL, (-.03, .009, 0))
box('spring_anchor', (-.092, .018, Z), (.006, .006, .012), STEEL, .001, 0)
BTN = empty('button', (.17, -.0, Z - .05))
adopt(box('button_plate', (0, 0, 0), (.04, .008, .06), plastic('btn_plate', (.15, .15, .16), .4), .004, 0), BTN, (0, .02, 0))
CAPB = adopt(cyl('button_cap', (0, 0, 0), .009, .008, BTNM, rot=(math.radians(90), 0, 0), bevel=.002), BTN, (0, .012, 0))
WIRE = tube('wire', [(.17, .02, Z - .05), (.15, .02, Z - .06), (.06, .02, Z - .06), (.02, .016, Z - .012)], .0012, GLOW)

cam, tgt = film_camera(sc, 9.)
ORDER = ['bars', 'coil', 'fail_stick', 'hit', 'fail_one', 'spring', 'dong', 'loop']
SHOTS = {
    'bars': shot(at, 'bars', (.04, -.36, .16), (.03, -.31, .15), (0, 0, Z), 40),
    'coil': shot(at, 'coil', (.06, -.17, .14), (.05, -.15, .13), (.04, 0, Z - .02), 45),
    'fail_stick': shot(at, 'fail_stick', (.02, -.12, .12), (.015, -.11, .115), (0, 0, Z), 55),
    'hit': shot(at, 'hit', (.07, -.14, .12), (.065, -.13, .115), (.04, 0, Z), 50),
    'fail_one': shot(at, 'fail_one', (.03, -.15, .13), (.025, -.14, .125), (.03, 0, Z), 48),
    'spring': shot(at, 'spring', (-.05, -.13, .12), (-.045, -.12, .115), (-.035, 0, Z), 52),
    'dong': shot(at, 'dong', (-.06, -.16, .13), (-.05, -.15, .125), (-.03, 0, Z), 45),
    'loop': shot(at, 'loop', (.03, -.31, .15), (.04, -.36, .16), (0, 0, Z), 40),
}
PLAN = beat_plan(at, ORDER, END)
REST, DINGX, DONGX = -.012, .039, -.039


def pressed(t):
    iv = [(at('coil', .45), at('coil', .9)), (at('fail_stick', .15), at('fail_stick', .85)), (at('hit', .15), at('spring', .85)),
          (at('loop', .15), at('loop', .55))]
    return max(span(t, a, a + .12) * (1 - span(t, b, b + .12)) for a, b in iv)


def plunger_x(t):
    x = REST
    x += (0 - REST) * span(t, at('fail_stick', .2), at('fail_stick', .3))
    x += DINGX * span(t, at('hit', .2), at('hit', .3))                    # flies past the middle into the high bar
    x -= .012 * span(t, at('hit', .3), at('hit', .4))                     # bounces back a little and stays pulled in
    fly = span(t, at('dong', .08), at('dong', .16))
    x += (DONGX - (DINGX - .012)) * fly
    x += (REST - DONGX) * span(t, at('dong', .2), at('dong', .45))          # the spring settles it in the middle
    x += (DINGX - REST) * span(t, at('loop', .2), at('loop', .28)) - .012 * span(t, at('loop', .28), at('loop', .36))
    x += (DONGX - (DINGX - .012)) * span(t, at('loop', .58), at('loop', .66)) + (REST - DONGX) * span(t, at('loop', .7), at('loop', .9))
    return x


def ring(bar, wave, t, hits):
    v = 0.; w = 0.
    for h in hits:
        v += wobble(t, h, 1.4, 5., 14); w = max(w, span(t, h, h + .02) * (1 - span(t, h + .5, h + .8)) if t >= h else 0)
        if h <= t < h + .9: wave_u = (t - h) / .9; show(wave, (1 - wave_u) * 1.2 + .01, (1, 1 + 2.5 * wave_u, 1 + 2.5 * wave_u)); return_flag = True
    bar.rotation_euler = (0, 0, math.radians(v))
    if not any(h <= t < h + .9 for h in hits): show(wave, 0)


def update(t):
    for b in (DING, DONG): show(b, pop(t, at('bars', .1)))
    test = at('bars', .55)
    ring(DING, DWAVE, t, [test, at('hit', .3), at('loop', .28)])
    ring(DONG, NWAVE, t, [at('dong', .16), at('loop', .66)])
    show(COIL, pop(t, at('coil', .1))); show(BTN, pop(t, at('coil', .3)))
    p = pressed(t); CAPB.location = (0, .012 + .004 * p, 0)
    # 2026-12-27 (owner, by voice, 11:39 AM CT, on this film: "a plastic thing hiding the item"): the see-through glow
    # cylinder over the coil is never drawn any more, in any shot. The glowing wire still shows the current.
    # Before: show(GL, p * (1 if t > at('coil', .1) else 0)).
    show(GL, 0); WIRE.hide_render = p < .05 or t < at('coil', .3)
    show(PL, pop(t, at('fail_stick', .05)))
    PL.location = (plunger_x(t), 0, Z + wobble(t, at('fail_stick', .3), .5, .0012, 13))
    x = plunger_x(t); show(SPR, pop(t, at('spring', .2)), (1, 1, (x + .06) / .05))
    move_cam(cam, tgt, PLAN, SHOTS, t)


render(sc, TL, update)
