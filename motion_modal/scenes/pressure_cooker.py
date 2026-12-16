"""How It Ticks 3D, build style (2026-12-16): why a pressure cooker beats boiling water (pressure raises the boiling point).
One stove, the pot shown see-through, a thermometer dial beside it. Script: scripts/ht3d/pressure_cooker.json. Units are metres."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_build import *  # noqa: F401,F403

sc, TL = setup(); at = timeline_at(TL); END = TL['seconds']
studio(sc, floor=(.2, .2, .22), back=(.04, .045, .05), size=1., power=1.)
POT = xray('pot', (.85, .87, .9), .18); STEEL = brushed('steel', (.78, .78, .8), .2)
WATER = mat('water', (.3, .55, .85), .05, glass=.6, alpha=.55); FLAME = mat('flame', (.2, .45, 1.), .4, emit=8.)
BUB = mat('bubble', (.9, .95, 1.), .1, alpha=.6); STEAM = mat('steam', (1, 1, 1), .5, alpha=.3)
BEAN = mat('bean', (.55, .25, .12), .5, coat=.3); RUB = mat('gasket', (.75, .1, .08), .6)
DIALM = mat('dial', (.95, .95, .93), .4); NEEDLE = mat('needle', (.9, .1, .05), .3, emit=.5)
box('stove', (0, 0, -.02), (.9, .6, .04), mat('stove', (.06, .06, .07), .2, coat=.8), .005, 0)
for k in range(12):
    a = 2 * math.pi * k / 12
    box('burner%d' % k, (.08 * math.cos(a), .08 * math.sin(a), .004), (.02, .006, .008), FLAME, .002, 0, rot=(0, 0, a))

PG = group('pot', (0, 0, .09), [cyl('pot_shell', (0, 0, .09), .12, .17, POT, verts=64), cyl('pot_floor', (0, 0, .008), .12, .008, STEEL, verts=64),
                                 box('pot_handle', (.15, 0, .15), (.06, .03, .02), mat('handle', (.05, .05, .05), .4), .006, 0)])
WT = cyl('water', (0, 0, .06), .115, .1, WATER, verts=64)
BEANS = []
for i in range(14):
    b = ball('bean%d' % i, BEAN, 12, .01); b.scale = (1.5, 1, 1); b.location = ((rnd(i, 1) - .5) * .16, (rnd(i, 2) - .5) * .16, .02 + .01 * rnd(i, 3)); BEANS.append(b)
LID = group('lid', (0, 0, .18), [cyl('lid_plate', (0, 0, .18), .125, .012, STEEL, verts=64, bevel=.003),
                                  cyl('lid_knob', (.06, 0, .195), .02, .02, mat('knob', (.05, .05, .05), .4), verts=24, bevel=.005)])
GASK = tube('gasket', [(.12 * math.cos(2 * math.pi * i / 64), .12 * math.sin(2 * math.pi * i / 64), .172) for i in range(65)], .005, RUB)
VENT = cyl('vent_pipe', (0, 0, .195), .006, .02, STEEL, verts=16)
WEIGHT = group('weight', (0, 0, .212), [cyl('weight_body', (0, 0, .212), .016, .022, mat('weight', (.25, .25, .27), .3, .9), verts=24, bevel=.004)])
DIAL = group('dial', (.28, 0, .14), [cyl('dial_face', (.28, 0, .14), .07, .01, DIALM, rot=(math.radians(90), 0, 0), verts=48),
                                    cyl('dial_rim', (.28, .006, .14), .074, .008, STEEL, rot=(math.radians(90), 0, 0), verts=48),
                                    box('dial_stand', (.28, .01, .05), (.012, .01, .1), STEEL, .002, 0)])
TICKS = []
for deg, col in ((-45, (.2, .5, 1.)), (45, (1., .4, .1))):    # 100 C mark and 120 C mark
    tk = box('tick_%d' % deg, (0, 0, 0), (.006, .003, .02), mat('tick%d' % deg, col, .4, emit=2.), .001, 0)
    a = math.radians(deg); tk.location = (.28 + .056 * math.sin(a), -.007, .14 + .056 * math.cos(a)); tk.rotation_euler = (0, a, 0); TICKS.append(tk)
ND = empty('needle', (.28, -.008, .14)); ND.rotation_mode = 'XYZ'
adopt(box('needle_bar', (0, 0, 0), (.004, .002, .055), NEEDLE, .001, 0), ND, (0, 0, .024))
BUBS = dots('bubble', 30, BUB, 1., 10); STM = dots('steam', 24, STEAM, 1., 10); INSIDE = dots('trapped', 26, STEAM, 1., 10)

cam, tgt = film_camera(sc, 10.)
ORDER = ['pot', 'fail_stuck', 'lid', 'fail_boom', 'valve', 'hotter', 'done', 'loop']
SHOTS = {
    'pot': shot(at, 'pot', (.3, -.75, .45), (.26, -.65, .4), (.12, 0, .12), 32),
    'fail_stuck': shot(at, 'fail_stuck', (.36, -.4, .2), (.34, -.36, .19), (.28, 0, .14), 45),
    'lid': shot(at, 'lid', (.15, -.5, .4), (.13, -.45, .37), (0, 0, .15), 40),
    'fail_boom': shot(at, 'fail_boom', (.1, -.45, .3), (.09, -.42, .29), (0, 0, .17), 42),
    'valve': shot(at, 'valve', (.06, -.18, .3), (.055, -.16, .29), (0, 0, .21), 50),
    'hotter': shot(at, 'hotter', (.16, -.7, .3), (.17, -.66, .29), (.14, 0, .13), 34),
    'done': shot(at, 'done', (.05, -.35, .35), (.04, -.32, .33), (0, 0, .12), 42),
    'loop': shot(at, 'loop', (.26, -.65, .4), (.3, -.75, .45), (.12, 0, .12), 32),
}
PLAN = beat_plan(at, ORDER, END)


def temp(t):
    """0 = cold, 1 = 100 C, 2 = about 120 C."""
    T = span(t, at('pot', .3), at('fail_stuck', .4))
    T += span(t, at('hotter', .05), at('hotter', .7))
    return T


def update(t):
    for o in (PG, WT): show(o, pop(t, at('pot', .05)))
    for i, b in enumerate(BEANS): show(b, pop(t, at('pot', .2 + .02 * i)), (1.5, 1, 1))
    show(DIAL, pop(t, at('fail_stuck', .05))); show(ND, pop(t, at('fail_stuck', .1)))
    for tk in TICKS: show(tk, pop(t, at('fail_stuck', .15)))
    T = temp(t); ND.rotation_euler = (0, math.radians(-135 + 90 * T), 0)
    boil = span(t, at('pot', .6), at('fail_stuck', .2)) * (1 - .6 * span(t, at('hotter', .2), at('hotter', .6)))
    for i, o in enumerate(BUBS):
        u = (t * .8 + rnd(i, 4)) % 1.; a = 2 * math.pi * rnd(i, 5); r = .1 * math.sqrt(rnd(i, 6))
        o.location = (r * math.cos(a), r * math.sin(a), .015 + .095 * u); show(o, boil * ss((1 - u) / .1), (.005, .005, .005))
    lid = pop(t, at('lid', .2)); show(LID, lid); show(GASK, pop(t, at('lid', .45)))
    shakeA = span(t, at('fail_boom', .1), at('fail_boom', .8)) * (1 - span(t, at('valve', .3), at('valve', .45)))
    LID.location = (0, 0, .18 + .04 * (1 - min(lid, 1)) + .003 * shakeA * math.sin(t * 60) * (1 + math.sin(t * 7)))
    LID.rotation_euler = (math.radians(1.5 * shakeA * math.sin(t * 47)), 0, 0)
    show(VENT, pop(t, at('valve', .1))); show(WEIGHT, pop(t, at('valve', .2)))
    jig = span(t, at('valve', .5), at('valve', .6)) * (1 - span(t, at('loop', .4), at('loop', .6)))
    WEIGHT.location = (0, 0, .212 + .003 * jig * max(0, math.sin(t * 26)) + .003 * shakeA * max(0, math.sin(t * 60)))
    # open top: steam leaves; lid on: steam swirls inside; valve: little puffs out the top
    stream(STM, t, poly([(0, 0, .12), (.02, 0, .25), (-.02, 0, .4)]), .5, (.012, .012, .012),
           span(t, at('fail_stuck', .2), at('fail_stuck', .4)) * (1 - span(t, at('lid', .1), at('lid', .3))), .08)
    inside = span(t, at('lid', .4), at('lid', .6))
    for i, o in enumerate(INSIDE):
        a = t * (1 + .5 * shakeA) + 2 * math.pi * rnd(i, 7); r = .03 + .08 * rnd(i, 8)
        o.location = (r * math.cos(a), r * math.sin(a), .125 + .04 * rnd(i, 9)); show(o, inside * .9, (.008, .008, .008))
    puff = jig * (.5 + .5 * math.sin(t * 5))
    if jig > .05:
        stream(STM, t, poly([(0, 0, .225), (.005, 0, .3), (.02, 0, .38)]), .9, (.007, .007, .007), puff, .02, 50)
    move_cam(cam, tgt, PLAN, SHOTS, t)


render(sc, TL, update)
