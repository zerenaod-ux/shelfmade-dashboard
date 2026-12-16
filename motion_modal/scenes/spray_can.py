"""How It Ticks 3D, build style (2026-12-16): why a spray can still sprays when it's nearly empty (liquefied propellant).
One garage shelf, the can shown see-through. Script: scripts/ht3d/spray_can.json. Units are metres."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_build import *  # noqa: F401,F403

sc, TL = setup(); at = timeline_at(TL); END = TL['seconds']
studio(sc, floor=(.25, .25, .27), back=(.04, .045, .05), size=.6, power=1.)
CAN = xray('can', (.85, .87, .9), .17); STEEL = brushed('steel', (.75, .75, .78), .2)
PAINT = mat('paint', (.05, .55, .35), .2, coat=.6); PROP = mat('propellant', (.7, .85, 1.), .05, alpha=.45)
GAS = mat('gas', (.85, .92, 1.), .3, emit=.8, alpha=.7); SPR = mat('spray', (.05, .7, .4), .3, emit=.3)
CAPM = plastic('actuator', (.05, .55, .35), .25); PUSH = mat('push', (1., .9, .3), .4, emit=2.)
box('wall', (0, .3, .3), (1., .02, .6), mat('pegboard', (.55, .45, .35), .7, bump=.3), .003, 0)
box('target', (.32, .1, .12), (.01, .2, .24), mat('cardboard', (.75, .65, .5), .8), .002, 0)

R, HC = .032, .16
CANG = group('can', (0, 0, .08), [cyl('can_body', (0, 0, .08), R, HC, CAN, verts=64), cone('can_dome', (0, 0, .168), R, .012, .02, CAN),
                                  cyl('can_cup', (0, 0, .18), .013, .008, STEEL, verts=32)])
PT = cyl('paint', (0, 0, .5), R - .002, 1., PAINT, verts=64)       # unit height, scaled to the level
PR = cyl('prop_layer', (0, 0, .5), R - .002, 1., PROP, verts=64)
TUBE = tube('dip_tube', [(0, 0, .006), (0, 0, .182)], .0022, mat('tube', (.95, .95, .95), .3, alpha=.8))
VALVE = cyl('valve', (0, 0, .184), .004, .01, STEEL, verts=16)
ACT = group('actuator', (0, 0, .196), [cyl('actuator_body', (0, 0, .196), .012, .016, CAPM, verts=32, bevel=.003),
                                       cyl('nozzle', (.012, 0, .198), .0025, .006, mat('hole', (.02, .02, .02), .5), rot=(0, math.radians(90), 0), verts=12)])
GD = dots('gas', 40, GAS, 1., 8); SD = dots('spray', 50, SPR, 1., 8); BD = dots('boil', 16, GAS, 1., 8)
ARR = []
for i in range(3):
    g = empty('push%d' % i, (0, 0, 0))
    adopt(cone('push_head%d' % i, (0, 0, 0), .005, 0, .01, PUSH, rot=(math.radians(180), 0, 0)), g)
    adopt(cyl('push_shaft%d' % i, (0, 0, 0), .0015, .014, PUSH), g, (0, 0, .011)); ARR.append(g)

cam, tgt = film_camera(sc, 9.)
ORDER = ['can', 'fail_fade', 'liquid', 'vapor', 'fail_air', 'tube', 'refill', 'loop']
SHOTS = {
    'can': shot(at, 'can', (.2, -.45, .24), (.17, -.38, .22), (.08, 0, .12), 36),
    'fail_fade': shot(at, 'fail_fade', (.15, -.36, .2), (.13, -.33, .19), (.06, 0, .11), 40),
    'liquid': shot(at, 'liquid', (.06, -.25, .14), (.05, -.22, .13), (0, 0, .07), 45),
    'vapor': shot(at, 'vapor', (.05, -.2, .18), (.045, -.18, .17), (0, 0, .1), 48),
    'fail_air': shot(at, 'fail_air', (.14, -.3, .24), (.12, -.27, .22), (.05, 0, .15), 42),
    'tube': shot(at, 'tube', (.06, -.24, .2), (.05, -.22, .19), (0, 0, .11), 45),
    'refill': shot(at, 'refill', (.2, -.4, .22), (.18, -.37, .21), (.08, 0, .11), 36),
    'loop': shot(at, 'loop', (.17, -.38, .22), (.2, -.45, .24), (.08, 0, .12), 36),
}
PLAN = beat_plan(at, ORDER, END)


def spraying(t):
    """spray strength 0..1 and whether it's paint (1) or gas (0)."""
    s = span(t, at('can', .45), at('can', .55)) * (1 - span(t, at('can', .9), at('can', 1)))
    s += span(t, at('fail_fade', .05), at('fail_fade', .15)) * (1 - .85 * span(t, at('fail_fade', .2), at('fail_fade', .8))) * (1 - span(t, at('fail_fade', .9), at('fail_fade', 1)))
    gas = span(t, at('fail_air', .3), at('fail_air', .4)) * (1 - span(t, at('fail_air', .85), at('fail_air', .95)))
    s += span(t, at('refill', .05), at('refill', .15)) * (1 - span(t, at('refill', .95), at('refill', 1)))
    s += span(t, at('loop', .1), at('loop', .2)) * (1 - span(t, at('loop', .6), at('loop', .7)))
    return min(s, 1.), gas


def update(t):
    show(CANG, pop(t, at('can', .05)))
    old = t < at('liquid', 0)                   # the first build: plain squeezed air over the paint
    lvl = .12 - .08 * span(t, at('fail_fade', .1), at('fail_fade', .8)) if old else .1 - .07 * span(t, at('refill', .1), at('refill', .9)) * (1 - span(t, at('loop', 0), at('loop', .1)))
    show(PT, pop(t, at('can', .15)), (1, 1, lvl)); PT.location = (0, 0, .004 + lvl / 2)
    pl = 0 if old else .016 * pop(t, at('liquid', .25))
    show(PR, 1 if pl > .0005 else 0, (1, 1, max(pl, .001))); PR.location = (0, 0, .004 + lvl + pl / 2)
    s, gas = spraying(t)
    tube_on = (pop(t, at('can', .2)) if old else 0) + (0 if old else pop(t, at('tube', .2)))
    show(VALVE, min(tube_on, 1.2)); show(ACT, (pop(t, at('can', .3)) if old else pop(t, at('fail_air', .15))))
    TUBE.hide_render = tube_on < .05
    press = max(s, gas); ACT.location = (0, 0, .196 - .003 * press)
    # gas in the headspace: dense and fast at first; spreads out and slows as the can empties (fail 1)
    top = .004 + lvl + pl
    spread = (span(t, at('fail_fade', .1), at('fail_fade', .8)) if old else 0.)
    for i, o in enumerate(GD):
        n_on = 1 if (rnd(i, 1) > .6 * spread) else 0
        z = top + (.17 - top) * rnd(i, 2); a = 2 * math.pi * rnd(i, 3) + t * (2.5 - 2 * spread) * (1 if i % 2 else -1)
        r = (R - .004) * math.sqrt(rnd(i, 4))
        o.location = (r * math.cos(a), r * math.sin(a), z + .004 * math.sin(t * 6 + i))
        show(o, n_on * pop(t, at('can', .1)) * (0 if (not old and t < at('vapor', .1)) else 1), (.0022, .0022, .0022))
    # boiling off the liquid propellant: bubbles rise from the surface into the gas
    boil = 0 if old else span(t, at('vapor', .1), at('vapor', .3)) * (.6 + .6 * span(t, at('refill', .1), at('refill', .3)))
    for i, o in enumerate(BD):
        u = (t * .9 + rnd(i, 5)) % 1.; a = 2 * math.pi * rnd(i, 6); r = .025 * math.sqrt(rnd(i, 7))
        o.location = (r * math.cos(a), r * math.sin(a), top - .006 + .03 * u); show(o, min(boil, 1) * ss((1 - u) / .3), (.0018, .0018, .0018))
    # push arrows on the liquid surface: steady after the rebuild
    push = 0 if old else span(t, at('vapor', .4), at('vapor', .6)) * (1 - span(t, at('loop', .7), at('loop', .9)))
    for i, g in enumerate(ARR):
        g.location = ((i - 1) * .016, 0, top + .008 + .003 * math.sin(t * 8 + i)); show(g, push)
    # the spray out of the nozzle toward the card
    nz = Vector((.015, 0, .198 - .003 * press))
    path = poly([nz, nz + Vector((.15, 0, -.01)), nz + Vector((.3, 0, -.04))])
    dribble = old and t > at('fail_fade', .5)
    for i, o in enumerate(SD):
        u = (t * (1.6 if not dribble else .4) + rnd(i, 8)) % 1.
        if dribble:
            p = nz + Vector((.005, 0, -.06 * u)); f = s
        else:
            p, d = along(path, u); p = p + Vector((0, (rnd(i, 9) - .5) * .06 * u, (rnd(i, 10) - .5) * .05 * u)); f = s if not gas else 0
        o.location = p; show(o, f * ss((1 - u) / .2), (.0025, .0025, .0025))
    if gas > .05:
        for i, o in enumerate(SD[:30]):
            u = (t * 2 + rnd(i, 11)) % 1.; p, d = along(path, u * .6)
            o.location = p + Vector((0, (rnd(i, 12) - .5) * .05 * u, (rnd(i, 13) - .5) * .04 * u)); o.data.materials[0] = GAS
            show(o, gas * ss((1 - u) / .3), (.003, .003, .003))
    else:
        for o in SD: o.data.materials[0] = SPR
    move_cam(cam, tgt, PLAN, SHOTS, t)


render(sc, TL, update)
