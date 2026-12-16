"""How It Ticks 3D, build style (2026-12-16): why a thermos keeps coffee hot for hours (vacuum gap, mirror walls, stopper).
One kitchen counter, the flask shown see-through. Script: scripts/ht3d/thermos.json. Units are metres."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_build import *  # noqa: F401,F403

sc, TL = setup(); at = timeline_at(TL); END = TL['seconds']
studio(sc, floor=(.3, .27, .24), back=(.04, .045, .055), size=.5, power=1.)
INNER = xray('inner_wall', (.85, .88, .95), .2); OUTER = xray('outer_wall', (.85, .88, .95), .14)
COFFEE = mat('coffee', (.25, .1, .03), .15, coat=.8, emit=.0)
HEAT = mat('heat', (1., .45, .1), .4, emit=4.); AIRM = mat('air_dots', (.75, .85, 1.), .4, emit=1., alpha=.7)
RAY = mat('ray', (1., .15, .05), .4, emit=5.); STEAM = mat('steam', (1, 1, 1), .5, alpha=.35)
CORK = mat('stopper', (.08, .08, .09), .5, coat=.3)
box('counter', (0, 0, -.01), (.7, .5, .02), mat('counter', (.5, .5, .52), .3, coat=.6, bump=.1), .003, 0)

IW = group('inner', (0, 0, .09), [cyl('inner_shell', (0, 0, .09), .035, .16, INNER, verts=64),
                                    cyl('inner_floor', (0, 0, .012), .035, .004, INNER, verts=64)])
CF = cyl('coffee', (0, 0, .07), .033, .11, COFFEE, verts=64)
OW = group('outer', (0, 0, .09), [cyl('outer_shell', (0, 0, .095), .047, .17, OUTER, verts=64),
                                    cyl('outer_floor', (0, 0, .006), .047, .006, OUTER, verts=64),
                                    tube('neck_seal', [(.041 * math.cos(2 * math.pi * i / 48), .041 * math.sin(2 * math.pi * i / 48), .178) for i in range(49)], .006, OUTER)])
NUB = cone('pump_nub', (0, 0, -.0), .006, .003, .01, mat('nub', (.3, .3, .32), .3, .8))
NUB.location = (0, 0, .003); NUB.rotation_euler = (math.radians(180), 0, 0)
STOP = group('stopper', (0, 0, .19), [cyl('stopper_plug', (0, 0, .182), .032, .03, CORK, verts=48, bevel=.004),
                                       cyl('stopper_cap', (0, 0, .2), .048, .014, CORK, verts=48, bevel=.004)])
HD = dots('heat', 40, HEAT, 1., 8); AD = dots('gap_air', 36, AIRM, 1., 8); SD = dots('steam', 16, STEAM, 1., 10)
RAYS = [box('ray%d' % i, (0, 0, 0), (.014, .0025, .0025), RAY, .001, 0) for i in range(10)]
for r in RAYS: r.rotation_mode = 'XYZ'

cam, tgt = film_camera(sc, 9.)
ORDER = ['cup', 'fail_cold', 'walls', 'vacuum', 'fail_glow', 'mirror', 'stopper', 'loop']
SHOTS = {
    'cup': shot(at, 'cup', (.12, -.38, .24), (.1, -.32, .22), (0, 0, .09), 40),
    'fail_cold': shot(at, 'fail_cold', (.16, -.36, .2), (.14, -.32, .19), (0, 0, .09), 38),
    'walls': shot(at, 'walls', (.1, -.3, .22), (.09, -.27, .2), (0, 0, .09), 42),
    'vacuum': shot(at, 'vacuum', (.1, -.24, .17), (.09, -.22, .16), (.02, 0, .09), 45),
    'fail_glow': shot(at, 'fail_glow', (.02, -.05, .32), (.02, -.045, .29), (0, 0, .09), 45),
    'mirror': shot(at, 'mirror', (.12, -.25, .18), (.1, -.22, .17), (0, 0, .09), 45),
    'stopper': shot(at, 'stopper', (.08, -.22, .3), (.07, -.2, .28), (0, 0, .17), 45),
    'loop': shot(at, 'loop', (.1, -.32, .22), (.12, -.38, .24), (0, 0, .09), 40),
}
PLAN = beat_plan(at, ORDER, END)
BS = COFFEE.node_tree.nodes['Principled BSDF']; IB = INNER.node_tree.nodes['Principled BSDF']; OB = OUTER.node_tree.nodes['Principled BSDF']


def update(t):
    show(CF, pop(t, at('cup', .1))); show(IW, pop(t, at('cup', .25)))
    show(OW, pop(t, at('walls', .25))); show(NUB, pop(t, at('vacuum', .1)) * (1 - span(t, at('vacuum', .85), at('vacuum', 1))))
    # coffee temperature: hot glow fades in the first fail, comes back for the rebuild
    cold = span(t, at('fail_cold', .2), at('fail_cold', .9)) * (1 - span(t, at('walls', 0), at('walls', .2)))
    BS.inputs['Base Color'].default_value = (.12 - .05 * cold, .045, .015 + .12 * cold, 1)
    BS.inputs['Emission Color'].default_value = (1., .35, .08, 1); BS.inputs['Emission Strength'].default_value = .06 * (1 - cold)
    # heat leaking: through one wall (fail 1), stopped at the gap once the vacuum is in
    leak = span(t, at('fail_cold', .05), at('fail_cold', .2)) * (1 - span(t, at('fail_cold', .85), at('walls', .1)))
    stuck = span(t, at('vacuum', .6), at('vacuum', .8)) * (1 - span(t, at('fail_glow', 0), at('fail_glow', .1)))
    for i, o in enumerate(HD):
        a = 2 * math.pi * rnd(i, 3); z = .03 + .1 * rnd(i, 4)
        u = (t * .5 + rnd(i, 5)) % 1.
        if leak > .02:
            r = .033 + .1 * u; o.location = (r * math.cos(a), r * math.sin(a), z + .03 * u); show(o, leak * ss((1 - u) / .3), (.004, .004, .004))
        elif stuck > .02:
            r = .033 + .005 * u; o.location = (r * math.cos(a), r * math.sin(a), z); show(o, stuck * ss((1 - u) / .5), (.0035, .0035, .0035))
        else: show(o, 0)
    # the air in the gap gets pumped out through the nub
    pump = span(t, at('vacuum', .15), at('vacuum', .65)); gap_on = pop(t, at('walls', .5))
    for i, o in enumerate(AD):
        a = 2 * math.pi * rnd(i, 6); z = .02 + .15 * rnd(i, 7); r = .041 + .003 * (rnd(i, 8) - .5)
        k = ss((pump - rnd(i, 9) * .7) / .3)
        p = Vector((r * math.cos(a), r * math.sin(a), z + .004 * math.sin(t * 5 + i))).lerp(Vector((0, 0, -.02)), k)
        o.location = p; show(o, gap_on * (1 - k) * (1 - span(t, at('vacuum', .9), at('vacuum', 1)) * 0), (.0022, .0022, .0022))
    # glowing heat rays: cross the gap (fail 2), then bounce back off the mirror walls
    rays = span(t, at('fail_glow', .1), at('fail_glow', .25)) * (1 - span(t, at('stopper', .2), at('stopper', .5)))
    mirror = span(t, at('mirror', .1), at('mirror', .4))
    for i, o in enumerate(RAYS):
        a = 2 * math.pi * (i / 10) - .6; z = .04 + .09 * rnd(i, 10)
        u = (t * .9 + i / 10) % 1.
        r = .035 + .06 * u if mirror < .5 else (.035 + .024 * u if u < .5 else .059 - .024 * (u - .5) * 2)
        o.location = (r * math.cos(a), r * math.sin(a), z); o.rotation_euler = (0, 0, a + (math.pi if (mirror >= .5 and u >= .5) else 0))
        show(o, rays * (1 - ss((u - .85) / .15)))
    # mirror walls: the shells turn silver
    for b, base in ((IB, .2), (OB, .14)):
        b.inputs['Metallic'].default_value = .95 * mirror; b.inputs['Alpha'].default_value = base + .25 * mirror
        b.inputs['Base Color'].default_value = (.85 + .1 * mirror, .88 + .08 * mirror, .95, 1)
    # steam rises from the open top until the stopper goes in
    sp = pop(t, at('stopper', .3)); show(STOP, sp)
    STOP.location = (0, 0, .19 + .05 * (1 - min(sp, 1)))
    steam_on = (span(t, at('cup', .4), at('cup', .6)) * (1 - span(t, at('stopper', .3), at('stopper', .45))))
    stream(SD, t, poly([(0, 0, .13), (.01, 0, .2), (-.01, 0, .27)]), .35, (.005, .005, .005), steam_on, .03, 40)
    move_cam(cam, tgt, PLAN, SHOTS, t)


render(sc, TL, update)
