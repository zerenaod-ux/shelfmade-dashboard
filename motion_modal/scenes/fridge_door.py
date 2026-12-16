"""How It Ticks 3D, build style (2026-12-16): why a fridge door pulls itself shut the last inch (a magnet strip in the gasket).
One kitchen. Script: scripts/ht3d/fridge_door.json. Units are metres."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_build import *  # noqa: F401,F403

sc, TL = setup(); at = timeline_at(TL); END = TL['seconds']
studio(sc, floor=(.45, .42, .38), back=(.12, .13, .15), size=2.4, power=1.)
WHITE = mat('enamel', (.92, .93, .95), .2, coat=.9); STEEL = brushed('steel', (.7, .7, .73), .2)
GASK = mat('gasket', (.85, .85, .87), .6); GX = xray('gasket_xray', (.9, .9, .92), .2); MAG = mat('magnet_n', (.85, .08, .06), .3, .2, coat=.6, emit=.35); MAGS_S = mat('magnet_s', (.08, .2, .9), .3, .2, coat=.6, emit=.35)
FIELD = mat('field', (.3, .7, 1.), .3, emit=3., alpha=.6); WARM = mat('warm_air', (1., .5, .15), .4, emit=2., alpha=.7)
COLD = mat('cold_air', (.5, .8, 1.), .4, emit=1.5, alpha=.6); INSIDE = mat('inside', (.95, .97, 1.), .4, emit=.6)
W, D, H = .7, .68, 1.7
box('cab_back', (0, D / 2, H / 2), (W, .03, H), WHITE, .01, 0)
box('cab_l', (-W / 2 + .015, 0, H / 2), (.03, D, H), WHITE, .01, 0); box('cab_r', (W / 2 - .015, 0, H / 2), (.03, D, H), WHITE, .01, 0)
box('cab_top', (0, 0, H - .015), (W, D, .03), WHITE, .01, 0); box('cab_bot', (0, 0, .05), (W, D, .1), WHITE, .01, 0)
box('cab_inside', (0, D / 2 - .03, H / 2), (W - .06, .01, H - .2), INSIDE, 0, 0)
for z in (.55, .95, 1.3): box('shelf%d' % int(z * 100), (0, 0, z), (W - .07, D - .06, .01), mat('glass_shelf%d' % int(z * 100), (.8, .9, 1.), .05, alpha=.4), .002, 0)
HX, HY = -W / 2, -D / 2                            # hinge line at the front left corner
DOOR = empty('door', (HX, HY, 0)); DOOR.rotation_mode = 'XYZ'
DOORM = mat('door_enamel', (.92, .93, .95), .2, coat=.9, alpha=.999); DB = DOORM.node_tree.nodes['Principled BSDF']
adopt(box('door_panel', (0, 0, 0), (W, .06, H - .02), DOORM, .015, 0), DOOR, (W / 2, -.035, H / 2))
adopt(box('door_handle', (0, 0, 0), (.03, .04, .5), STEEL, .01, 0), DOOR, (W - .06, -.09, 1.1))
GS = []
for name, m, r in (('gasket', GASK, .012), ('gasket_xray', GX, .013)):
    pts = [(.03, .0, .06), (W - .03, 0, .06), (W - .03, 0, H - .06), (.03, 0, H - .06), (.03, 0, .06)]
    GS.append(adopt(tube(name, pts, r, m), DOOR, (0, -.004, 0)))
def ring(inset):
    return [(.03 + inset, 0, .06 + inset), (W - .03 - inset, 0, .06 + inset), (W - .03 - inset, 0, H - .06 - inset), (.03 + inset, 0, H - .06 - inset), (.03 + inset, 0, .06 + inset)]
# 2026-12-16 review: the strip must read as a magnet: thick, two coloured poles (red N, blue S) side by side
MAGS = adopt(tube('magnet_strip', ring(-.006), .011, MAG), DOOR, (0, -.004, 0))
MAGS2 = adopt(tube('magnet_strip_s', ring(.016), .011, MAGS_S), DOOR, (0, -.004, 0))
# the steel the magnet grabs: a bright strip around the cabinet's front edge
STRIP = tube('cabinet_steel', [(-W / 2 + .03, HY - .002, .06), (W / 2 - .03, HY - .002, .06), (W / 2 - .03, HY - .002, H - .06), (-W / 2 + .03, HY - .002, H - .06), (-W / 2 + .03, HY - .002, .06)], .009, brushed('cab_steel', (.85, .86, .9), .15))
PULLM = mat('pull', (.35, .85, 1.), .2, emit=6., alpha=.85)
STREAK = dots('pull', 48, PULLM, 1., 8)       # streaks that pull the door shut across the last inch
LATCH = adopt(box('latch_hook', (0, 0, 0), (.05, .09, .05), STEEL, .006, 0), DOOR, (W + .02, .0, 1.0))      # an old-style outside latch
CATCH = box('latch_catch', (W / 2 + .015, HY + .05, 1.0), (.03, .04, .03), STEEL, .006, 0)
FL = []   # replaced by the pull streaks (2026-12-16 review)
WA = dots('warm', 30, WARM, 1., 8); CA = dots('cold', 24, COLD, 1., 8)

cam, tgt = film_camera(sc, 12.)
ORDER = ['box', 'fail_gap', 'latch', 'fail_trap', 'magnet', 'pull', 'seal', 'loop']
SHOTS = {
    'box': shot(at, 'box', (1.6, -3.2, 1.4), (1.4, -2.8, 1.3), (0, 0, .85), 32),
    'fail_gap': shot(at, 'fail_gap', (1.1, -1.4, 1.2), (1., -1.3, 1.15), (.3, -.35, .9), 34),
    'latch': shot(at, 'latch', (1.0, -.9, 1.2), (.95, -.85, 1.18), (.35, -.35, 1.), 34),
    'fail_trap': shot(at, 'fail_trap', (1.5, -2.6, 1.3), (1.4, -2.4, 1.25), (0, 0, .9), 32),
    'magnet': shot(at, 'magnet', (1.05, -1.05, 1.2), (.95, -.95, 1.15), (.15, -.5, .95), 28),
    'pull': shot(at, 'pull', (.85, -1.75, 1.45), (.75, -1.55, 1.42), (.22, -.36, 1.25), 32),
    'seal': shot(at, 'seal', (.7, -1.05, 1.62), (.64, -.95, 1.6), (.3, -.37, 1.5), 40),
    'loop': shot(at, 'loop', (1.4, -2.8, 1.3), (1.6, -3.2, 1.4), (0, 0, .85), 32),
}
PLAN = beat_plan(at, ORDER, END)


def door_angle(t):
    """degrees open (0 = shut)."""
    a = 50 * (1 - span(t, at('box', .35), at('box', .75)))
    a += 6 * span(t, at('fail_gap', .05), at('fail_gap', .2)) * (1 - span(t, at('latch', .2), at('latch', .45)))   # bounces back open a crack
    a += wobble(t, at('fail_trap', .25), .5, 1.2, 10) + wobble(t, at('fail_trap', .55), .5, 1.2, 10)
    a += 70 * span(t, at('magnet', 0), at('magnet', .15)) * (1 - span(t, at('pull', .1), at('pull', .5)))
    snap = span(t, at('pull', .5), at('pull', .62))       # the magnet grabs it near the end
    a += 4 * span(t, at('pull', .4), at('pull', .5)) * (1 - snap)
    a += 40 * span(t, at('loop', .05), at('loop', .3)) * (1 - span(t, at('loop', .5), at('loop', .8)))
    return max(a, 0.)


def update(t):
    a = door_angle(t); DOOR.rotation_euler = (0, 0, -math.radians(a))
    show(DOOR, pop(t, at('box', .05)))
    l_on = pop(t, at('latch', .1)) * (1 - span(t, at('magnet', 0), at('magnet', .1)))
    show(LATCH, l_on); show(CATCH, l_on)
    xr = span(t, at('magnet', .15), at('magnet', .35)) * (1 - span(t, at('loop', .6), at('loop', .9)))
    DB.inputs['Alpha'].default_value = 1 - .8 * xr
    show(GS[0], 1 - xr * .999); show(GS[1], xr); show(MAGS, xr); show(MAGS2, xr)
    squash = span(t, at('seal', .1), at('seal', .4)) * (1 - span(t, at('loop', 0), at('loop', .1)))
    for g in GS: g.scale = (g.scale[0], 1 - .45 * squash, g.scale[2])
    # field lines bridge the gap only when the door is close
    near = ss((14 - a) / 10) * xr * (1 - span(t, at('seal', .5), at('seal', .8)))
    th = -math.radians(a); c, s_ = math.cos(th), math.sin(th); lx = W - .03 - .006
    for i, o in enumerate(STREAK):            # from the strip on the door to the steel on the cabinet, faster as the gap closes
        z = .1 + (H - .2) * rnd(i, 7); u = (t * (1.2 + 2.5 * near) + rnd(i, 8)) % 1.
        dx, dy = HX + lx * c - (-.006) * s_, HY + lx * s_ + (-.006) * c
        cx, cy = W / 2 - .03, HY - .002
        o.location = (dx + (cx - dx) * u, dy + (cy - dy) * u, z)
        show(o, near * ss(u / .15) * ss((1 - u) / .15), (.008, .014 + .03 * (1 - u), .008))
    for i, f in enumerate(FL):
        z = .15 + 1.4 * i / 9; x = .3 + .05 * math.sin(i)
        hx = HX + x * math.cos(math.radians(a)); hy = HY - x * math.sin(math.radians(a))
        f.location = (hx, hy - .02, z); f.rotation_euler = (math.radians(-90), 0, 0)
        show(f, near * (.7 + .3 * math.sin(t * 6 + i)), (1, 1, 1 + 30 * math.sin(math.radians(a))))
    # warm air sneaks in through the crack (fail 1)
    crack = span(t, at('fail_gap', .15), at('fail_gap', .35)) * (1 - span(t, at('latch', .2), at('latch', .4)))
    for i, o in enumerate(WA):
        u = (t * .5 + rnd(i, 1)) % 1.
        o.location = (W / 2 + .1 - .5 * u, -D / 2 - .3 + .5 * u, .3 + 1.2 * rnd(i, 2)); show(o, crack * ss((1 - u) / .3) * ss(u / .1), (.012, .012, .012))
    cold = span(t, at('seal', .3), at('seal', .5)) * (1 - span(t, at('loop', .05), at('loop', .2)))
    for i, o in enumerate(CA):
        o.location = ((rnd(i, 3) - .5) * .5, (rnd(i, 4) - .5) * .5, .2 + 1.3 * rnd(i, 5) + .02 * math.sin(t * 2 + i))
        show(o, cold * .9, (.012, .012, .012))
    move_cam(cam, tgt, PLAN, SHOTS, t)


render(sc, TL, update)
