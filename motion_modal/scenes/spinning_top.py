"""How It Ticks 3D, build style (2026-12-16): why a spinning top refuses to fall (angular momentum and precession).
One table. Script: scripts/ht3d/spinning_top.json. Units are metres."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_build import *  # noqa: F401,F403

sc, TL = setup(); at = timeline_at(TL); END = TL['seconds']
studio(sc, floor=(.3, .3, .32), back=(.05, .05, .07), size=.5, power=1.)
WOOD = mat('top_wood', (.75, .5, .25), .35, coat=.6, bump=.2); RED = plastic('red', (.85, .08, .06), .25)
BLUE = plastic('blue', (.05, .25, .8), .25); STEEL = brushed('tip', (.7, .7, .72), .2)
box('table', (0, 0, -.01), (.7, .5, .02), mat('table', (.15, .16, .18), .25, coat=.8), .003, 0)

PREC = empty('precession', (0, 0, 0)); PREC.rotation_mode = 'XYZ'
TILT = empty('tilt', (0, 0, 0), PREC); TILT.rotation_mode = 'XYZ'
SPIN = empty('spin', (0, 0, 0), TILT); SPIN.rotation_mode = 'XYZ'
for o, loc in ((cone('top_cone', (0, 0, 0), .006, .042, .045, WOOD), (0, 0, .0255)),
               (cone('top_tip', (0, 0, 0), .0005, .006, .006, STEEL), (0, 0, .003)),
               (cyl('top_disc', (0, 0, 0), .046, .016, WOOD, verts=64, bevel=.006), (0, 0, .054)),
               (cyl('top_stem', (0, 0, 0), .006, .045, WOOD, verts=24, bevel=.002), (0, 0, .08))):
    adopt(o, SPIN, loc)
for k in range(6):
    a = 2 * math.pi * k / 6
    adopt(box('stripe%d' % k, (0, 0, 0), (.04, .012, .003), RED if k % 2 else BLUE, .001, 0, rot=(0, 0, a)), SPIN,
          (.024 * math.cos(a), .024 * math.sin(a), .0625)).rotation_euler = (0, 0, a)
    adopt(box('band%d' % k, (0, 0, 0), (.004, .022, .014), RED if k % 2 else BLUE, .001, 0, rot=(0, 0, a)), SPIN,
          (.046 * math.cos(a), .046 * math.sin(a), .054)).rotation_euler = (0, 0, a)

cam, tgt = film_camera(sc, 9.)
ORDER = ['top', 'fail_fall', 'spin', 'stand', 'precess', 'fail_slow', 'spin_again', 'loop']
SHOTS = {
    'top': shot(at, 'top', (.1, -.38, .2), (.08, -.32, .17), (0, 0, .045), 42),
    'fail_fall': shot(at, 'fail_fall', (.12, -.32, .12), (.1, -.28, .11), (.02, 0, .03), 42),
    'spin': shot(at, 'spin', (.02, -.16, .2), (.02, -.14, .18), (0, 0, .06), 50),
    'stand': shot(at, 'stand', (.1, -.25, .1), (.08, -.23, .09), (0, 0, .05), 48),
    'precess': shot(at, 'precess', (.0, -.3, .26), (.06, -.28, .24), (0, 0, .05), 45),
    'fail_slow': shot(at, 'fail_slow', (.14, -.3, .12), (.12, -.27, .11), (0, 0, .04), 42),
    'spin_again': shot(at, 'spin_again', (.05, -.2, .14), (.04, -.18, .13), (0, 0, .055), 48),
    'loop': shot(at, 'loop', (.08, -.32, .17), (.1, -.38, .2), (0, 0, .045), 42),
}
PLAN = beat_plan(at, ORDER, END)
FAST = 26.


def speed(t):
    """spin rate (rad/s)."""
    w = FAST * span(t, at('spin', .2), at('spin', .45))
    w *= 1 - .75 * span(t, at('fail_slow', 0), at('fail_slow', .65)) - .25 * span(t, at('fail_slow', .65), at('fail_slow', .8))
    w += FAST * span(t, at('spin_again', .15), at('spin_again', .35)) * (1 if t > at('spin_again', 0) else 0)
    return max(w, 0.)


def update(t):
    show(PREC, pop(t, at('top', .1)))
    psi = angle(t, speed)
    # fail 1: no spin, it just tips over onto its side
    fall = span(t, at('fail_fall', .15), at('fail_fall', .4)) * (1 - span(t, at('spin', 0), at('spin', .2)))
    tilt = 68 * fall * fall + wobble(t, at('fail_fall', .4), .6, 4, 6) * fall
    # a nudge in the stand beat: it leans and comes right back
    tilt += 6 * span(t, at('stand', .45), at('stand', .55)) * (1 - span(t, at('stand', .55), at('stand', .8)))
    # precession: a steady lean whose direction circles
    lean = 11 * span(t, at('precess', .2), at('precess', .5)) * (1 - span(t, at('spin_again', .1), at('spin_again', .4)))
    lean += 14 * span(t, at('fail_slow', .2), at('fail_slow', .65))
    drop = span(t, at('fail_slow', .68), at('fail_slow', .85)) * (1 - span(t, at('spin_again', 0), at('spin_again', .15)))
    tilt += lean + (68 - lean) * drop
    phi = angle(t, lambda u: 2.2 * span(u, at('precess', .2), at('precess', .4)) * (1 - span(u, at('fail_slow', .68), at('fail_slow', .8)))
                + 2.5 * span(u, at('fail_slow', .3), at('fail_slow', .6)) * (1 - span(u, at('fail_slow', .68), at('fail_slow', .8))))
    PREC.rotation_euler = (0, 0, phi); TILT.rotation_euler = (math.radians(tilt), 0, 0)
    SPIN.rotation_euler = (0, 0, psi)
    a = math.radians(tilt); PREC.location = (0, 0, max(0., .046 * math.sin(a) - .054 * math.cos(a)))   # rests on its rim when down
    move_cam(cam, tgt, PLAN, SHOTS, t)


render(sc, TL, update)
