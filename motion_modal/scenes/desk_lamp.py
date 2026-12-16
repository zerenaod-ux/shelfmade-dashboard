"""How It Ticks 3D, build style (2026-12-16): why a desk lamp stays where you leave it (a spring-balanced arm).
One desk. Script: scripts/ht3d/desk_lamp.json. Units are metres."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_build import *  # noqa: F401,F403

sc, TL = setup(); at = timeline_at(TL); END = TL['seconds']
studio(sc, floor=(.25, .16, .1), back=(.04, .045, .055), size=1.2, power=.9)
PAINT = mat('lamp_paint', (.9, .55, .1), .3, .2, coat=.7); STEEL = brushed('steel', (.75, .75, .78), .2)
BLACK = mat('black', (.03, .03, .035), .4, coat=.3); BULB = mat('bulb', (1., .9, .7), .3, emit=12.)
box('desk', (0, 0, -.01), (1.4, .8, .02), mat('desk', (.35, .22, .12), .4, coat=.4, bump=.2), .004, 0)
box('paper', (.32, -.05, .0005), (.21, .297, .001), mat('paper', (.93, .92, .9), .8), 0, 0)

B = (0, 0, .03); LA = .3; UA = .3
BASE = group('base', B, [cyl('base_disc', (0, 0, .015), .08, .03, BLACK, verts=64, bevel=.006),
                         box('base_bracket', (-.03, 0, .06), (.03, .03, .06), PAINT, .004, 0)])
SHO = empty('shoulder', (0, 0, .03)); SHO.rotation_mode = 'XYZ'
adopt(box('lower_arm', (0, 0, 0), (.016, .022, LA), PAINT, .005, 0), SHO, (0, 0, LA / 2))
ELB = empty('elbow', (0, 0, LA), SHO); ELB.rotation_mode = 'XYZ'
adopt(box('upper_arm', (0, 0, 0), (.014, .02, UA), PAINT, .005, 0), ELB, (0, 0, UA / 2))
HEAD = empty('head', (0, 0, UA), ELB); HEAD.rotation_mode = 'XYZ'
adopt(cone('shade', (0, 0, 0), .06, .02, .08, PAINT, rot=(math.radians(180), 0, 0)), HEAD, (0, 0, .05))
adopt(cyl('bulb', (0, 0, 0), .035, .004, BULB), HEAD, (0, 0, .088))
KNOBS = [adopt(cyl('knob_%d' % i, (0, 0, 0), .014, .012, STEEL, rot=(math.radians(90), 0, 0), verts=12, bevel=.002), p, (0, -.018, 0))
         for i, p in enumerate((SHO, ELB))]
for k in KNOBS: k.rotation_mode = 'XYZ'
S1 = coil('spring_low', .007, 1., 16, .0014, STEEL); S2 = coil('spring_up', .006, 1., 14, .0013, STEEL)
lamp = bpy.data.lights.new('lamp_light', 'SPOT'); lamp.energy = 6; lamp.spot_size = math.radians(70); lamp.color = (1, .9, .75)
LAMP = bpy.data.objects.new('lamp_light', lamp); sc.collection.objects.link(LAMP); adopt(LAMP, HEAD, (0, 0, .09))

cam, tgt = film_camera(sc, 10.)
ORDER = ['arm', 'fail_flop', 'tight', 'fail_stiff', 'springs', 'balance', 'move', 'loop']
SHOTS = {
    'arm': shot(at, 'arm', (.5, -1.05, .5), (.42, -.92, .46), (.2, 0, .22), 40),
    'fail_flop': shot(at, 'fail_flop', (.55, -.9, .35), (.5, -.82, .32), (.15, 0, .18), 38),
    'tight': shot(at, 'tight', (.12, -.3, .38), (.1, -.26, .36), (.08, 0, .3), 50),
    'fail_stiff': shot(at, 'fail_stiff', (.4, -.75, .45), (.36, -.7, .43), (.2, 0, .22), 40),
    'springs': shot(at, 'springs', (-.05, -.45, .25), (-.03, -.4, .24), (.03, 0, .15), 45),
    'balance': shot(at, 'balance', (.45, -.95, .5), (.4, -.88, .48), (.2, 0, .22), 38),
    'move': shot(at, 'move', (.6, -.95, .55), (.55, -.9, .5), (.24, 0, .2), 36),
    'loop': shot(at, 'loop', (.42, -.92, .46), (.5, -1.05, .5), (.2, 0, .22), 40),
}
PLAN = beat_plan(at, ORDER, END)
P0 = (25, 100)


def pose(t):
    a1, a2 = P0
    flop = span(t, at('fail_flop', .2), at('fail_flop', .4)) * (1 - span(t, at('tight', 0), at('tight', .3)))
    a2 += 62 * flop + wobble(t, at('fail_flop', .4), .8, 6, 5) * (1 if t < at('tight', 0) else 0)
    a1 += wobble(t, at('fail_stiff', .3), .9, 1.2, 14) + wobble(t, at('fail_stiff', .6), .7, 1.0, 14)
    sw = span(t, at('balance', .1), at('balance', .3)) * (1 - span(t, at('balance', .85), at('balance', 1)))
    ph = (t - at('balance', 0)) * 1.4
    a1 += 15 * math.sin(ph) * sw; a2 += 22 * math.sin(ph * .8 + .5) * sw
    mv = span(t, at('move', .1), at('move', .45)) * (1 - span(t, at('loop', .2), at('loop', .6)))
    a1 += 15 * mv; a2 -= 28 * mv
    return a1, a2


def pt(a1, a2, d_low=None, d_up=None):
    x0, z0 = 0, .03
    if d_low is not None: return Vector((x0 + d_low * math.sin(math.radians(a1)), 0, z0 + d_low * math.cos(math.radians(a1))))
    ex, ez = x0 + LA * math.sin(math.radians(a1)), z0 + LA * math.cos(math.radians(a1))
    return Vector((ex + d_up * math.sin(math.radians(a1 + a2)), 0, ez + d_up * math.cos(math.radians(a1 + a2))))


def update(t):
    for o in (BASE, SHO): show(o, pop(t, at('arm', .1)))
    a1, a2 = pose(t)
    SHO.rotation_euler = (0, math.radians(a1), 0); ELB.rotation_euler = (0, math.radians(a2), 0)
    HEAD.rotation_euler = (0, math.radians(180 - a1 - a2 + 15), 0)
    lamp.energy = 6 * span(t, at('arm', .5), at('arm', .7))
    turn = span(t, at('tight', .3), at('tight', .9))
    for k in KNOBS:
        show(k, pop(t, at('tight', .15)) * (1 - span(t, at('springs', 0), at('springs', .2))))
        k.rotation_euler = (math.radians(90), math.radians(540) * turn, 0)
    s = pop(t, at('springs', .2))
    a = Vector((-.035, -.02, .085)); b = pt(a1, a2, d_low=.13) + Vector((0, -.02, 0)); place_between(S1, a, b)
    S1.hide_render = s < .02
    a = pt(a1, a2, d_low=.24) + Vector((0, .02, 0)); b = pt(a1, a2, d_up=.08) + Vector((0, .02, 0)); place_between(S2, a, b)
    S2.hide_render = pop(t, at('springs', .45)) < .02
    move_cam(cam, tgt, PLAN, SHOTS, t)


render(sc, TL, update)
