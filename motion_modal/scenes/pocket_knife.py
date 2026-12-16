"""How It Ticks 3D, build style (2026-12-16): why a pocket knife can't snap shut (the liner lock).
One workbench. Script: scripts/ht3d/pocket_knife.json. Units are metres."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_build import *  # noqa: F401,F403

sc, TL = setup(); at = timeline_at(TL); END = TL['seconds']
studio(sc, floor=(.3, .22, .14), back=(.04, .045, .05), size=.5, power=1.)
BLADE = brushed('blade', (.82, .82, .85), .15); SCALE_SOLID = mat('scale', (.12, .2, .32), .35, coat=.6, bump=.2)
LINER = brushed('liner', (.6, .6, .63), .3); LOCK = mat('lock_bar', (.95, .6, .1), .3, .8, emit=.4)
WOOD = mat('block', (.65, .45, .25), .6, bump=.4); WEDGEM = plastic('wedge', (.9, .15, .1), .3)
box('bench', (0, 0, -.02), (.6, .4, .02), mat('bench', (.4, .27, .15), .5, coat=.3, bump=.3), .003, 0)

Z = .03
KNIFE = empty('knife', (0, 0, Z))
PIV = (-.005, 0, 0)
SC = []
for s in (1, -1):
    SC.append(adopt(box('scale_%d' % s, (0, 0, 0), (.1, .003, .022), SCALE_SOLID, .0015, 0), KNIFE, (-.052, s * .0068, 0)))
LN = adopt(box('liner_near', (0, 0, 0), (.1, .0012, .02), LINER, .0004, 0), KNIFE, (-.052, -.0045, 0))
adopt(box('liner_back', (0, 0, 0), (.06, .0012, .02), LINER, .0004, 0), KNIFE, (-.072, .0045, 0))
adopt(cyl('pivot_pin', (0, 0, 0), .003, .016, mat('pin', (.85, .7, .3), .25, 1.), rot=(math.radians(90), 0, 0), verts=24), KNIFE, PIV)
LB = empty('lock_bar', (-.026, .0045, 0), KNIFE)             # the bent strip of liner: slides from the side to behind the tang
adopt(box('lock_bar_body', (0, 0, 0), (.028, .0012, .016), LOCK, .0004, 0), LB)
BL = empty('blade', PIV, KNIFE); BL.rotation_mode = 'XYZ'
adopt(box('blade_body', (0, 0, 0), (.07, .0025, .017), BLADE, .0008, 0), BL, (.04, 0, .001))
adopt(cone('blade_tip', (0, 0, 0), .0085, .0005, .02, BLADE, rot=(0, math.radians(90), 0), verts=4), BL, (.083, 0, .001)).scale = (1, .15, 1)
adopt(box('blade_tang', (0, 0, 0), (.014, .0025, .016), BLADE, .001, 0), BL, (-.0, 0, 0))
BLOCK = box('wood_block', (0, 0, 0), (.04, .04, .03), WOOD, .003, 0); BLOCK.rotation_mode = 'XYZ'
WEDGE = box('wedge', (0, 0, 0), (.012, .004, .008), WEDGEM, .001, 0); WEDGE.rotation_mode = 'XYZ'

cam, tgt = film_camera(sc, 9.)
ORDER = ['hinge', 'fail_fold', 'wedge', 'fail_lost', 'liner', 'snap', 'lock', 'loop']
SHOTS = {
    'hinge': shot(at, 'hinge', (.0, -.46, .2), (.0, -.4, .17), (-.01, 0, Z), 40),
    'fail_fold': shot(at, 'fail_fold', (.04, -.42, .15), (.04, -.38, .14), (.02, 0, Z), 40),
    'wedge': shot(at, 'wedge', (-.01, -.15, .12), (-.008, -.14, .115), (-.005, 0, Z + .01), 45),
    'fail_lost': shot(at, 'fail_lost', (.0, -.36, .2), (.0, -.33, .18), (-.02, 0, Z), 40),
    'liner': shot(at, 'liner', (-.03, -.14, .17), (-.03, -.13, .16), (-.03, 0, Z), 45),
    'snap': shot(at, 'snap', (-.05, -.11, .15), (-.045, -.1, .14), (-.02, 0, Z), 48),
    'lock': shot(at, 'lock', (.05, -.4, .15), (.04, -.37, .14), (.02, 0, Z), 40),
    'loop': shot(at, 'loop', (.0, -.4, .17), (.0, -.46, .2), (-.01, 0, Z), 40),
}
PLAN = beat_plan(at, ORDER, END)


def blade_angle(t):
    """0 = open, 180 = closed in the handle (degrees)."""
    a = 180 * (1 - span(t, at('hinge', .25), at('hinge', .7)))
    a += 150 * span(t, at('fail_fold', .35), at('fail_fold', .5)) * (1 - span(t, at('wedge', 0), at('wedge', .2)))
    a += 180 * span(t, at('liner', 0), at('liner', .15)) * (1 - span(t, at('snap', .15), at('snap', .45)))
    a += wobble(t, at('lock', .45), .6, 2.5, 12)
    a += 180 * span(t, at('loop', .35), at('loop', .7))
    return a


def update(t):
    show(KNIFE, pop(t, at('hinge', .05)))
    a = blade_angle(t); BL.rotation_euler = (0, -math.radians(a), 0)
    # the lock bar: rests against the closed blade's side, slides behind the tang when the blade is fully open
    opened = 1 - ss((a - 2) / 20)
    snapped = opened * span(t, at('snap', .4), at('snap', .5)) * (1 - span(t, at('loop', .15), at('loop', .3)))
    LB.location = (-.026, .0045 - .0045 * snapped, 0)
    show(LB, pop(t, at('liner', .3)))
    # a wooden block pushes on the blade tip (fail 1 and the locked test)
    push = span(t, at('fail_fold', .1), at('fail_fold', .4)) * (1 - span(t, at('fail_fold', .7), at('fail_fold', .9))) \
        + span(t, at('lock', .2), at('lock', .45)) * (1 - span(t, at('lock', .8), at('lock', .95)))
    vis = pop(t, at('fail_fold', .05)) * (1 - span(t, at('fail_fold', .85), at('fail_fold', .95))) + \
        pop(t, at('lock', .1)) * (1 - span(t, at('lock', .9), at('lock', 1)))
    BLOCK.location = (.13 - .03 * push, 0, Z + .028 + .01 * push); show(BLOCK, vis)
    # the wedge: jammed behind the spine, then pops out and bounces away
    out = span(t, at('fail_lost', .15), at('fail_lost', .6))
    WEDGE.location = (-.006 - .06 * out, .03 * out, Z + .015 + .05 * math.sin(math.pi * out) - .03 * out)
    WEDGE.rotation_euler = (0, 6 * out, 3 * out); show(WEDGE, pop(t, at('wedge', .3)) * (1 - span(t, at('fail_lost', .55), at('fail_lost', .65))))
    # see-through scales from the liner beat on
    xr = span(t, at('liner', .05), at('liner', .25)) * (1 - span(t, at('loop', .75), at('loop', .95)))
    for o in (SC[1], LN): show(o, 1 - xr * .999)                # open up the near side so the lock bar shows
    move_cam(cam, tgt, PLAN, SHOTS, t)


render(sc, TL, update)
