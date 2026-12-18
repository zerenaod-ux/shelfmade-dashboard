"""How It Ticks 3D, build style (2026-12-16): why mechanical pencil lead never slips back in (the clutch).
One desk, one see-through pencil shown about 3x real size. Script: scripts/ht3d/mech_pencil.json. Units are metres."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_build import *  # noqa: F401,F403

sc, TL = setup(); at = timeline_at(TL); END = TL['seconds']
studio(sc, floor=(.3, .2, .12), back=(.05, .05, .06), size=.5, power=1.)
PAPER = mat('paper', (.92, .91, .88), .8, bump=.2); WOOD = mat('wood', (.35, .2, .1), .45, coat=.3, bump=.3)
SHELL = xray('barrel', (.9, .95, 1.), .16); LEAD = mat('lead', (.06, .06, .07), .35, .6); STEEL = brushed('steel', (.42, .43, .46), .25)
BRASS = mat('brass', (.85, .62, .28), .28, 1.); RUB = plastic('rubber', (.75, .08, .06), .6); BLUE = plastic('blue', (.05, .2, .65), .25)
GRAPH = mat('graphite', (.12, .12, .13), .6)

box('desk', (0, 0, .004), (.6, .5, .008), WOOD, .002, 0)
box('paper', (0, 0, .0085), (.3, .36, .001), PAPER, 0, 0)
LINE = tube('pencil_line', [(-.004 - .014 * i, .02 * math.sin(i * .7) * .3, .0092) for i in range(12)], .0011, GRAPH, 0.)

TIP = .03                                         # z of the barrel tip when standing on the paper
PEN = empty('pencil_root', (0, 0, 0))
BAR = group('barrel', (0, 0, TIP + .1), [cyl('barrel_tube', (0, 0, TIP + .1), .014, .18, SHELL, verts=48),
                                        cone('barrel_cone', (0, 0, TIP + .004), .004, .014, .02, SHELL)], PEN)
LEADP = empty('lead', (0, 0, 0), PEN)
adopt(cyl('lead_rod', (0, 0, 0), .0016, .12, LEAD, verts=24), LEADP, (0, 0, .06))   # lead bottom at LEADP z
RET = adopt(cyl('retainer', (0, 0, 0), .0034, .006, RUB, verts=24), PEN, (0, 0, TIP + .012))
CL = empty('clutch', (0, 0, TIP + .07), PEN)      # three jaws around the lead
JAWS = []
for k in range(3):
    a = k * 2 * math.pi / 3
    pv = empty('jaw_pivot%d' % k, (0, 0, .018), CL); pv.rotation_mode = 'XYZ'; pv.rotation_euler = (0, 0, a)
    adopt(box('jaw%d' % k, (0, 0, 0), (.003, .0036, .026), STEEL, .0006, 0), pv, (.0031, 0, -.013))
    JAWS.append(pv)
RING = adopt(cyl('ring', (0, 0, 0), .0068, .004, BRASS, verts=32, bevel=.0008), PEN, (0, 0, TIP + .066))   # squeezes the jaw tips shut
SPR = coil('spring', .0085, .03, 8, .0006, STEEL); adopt(SPR, PEN, (0, 0, TIP + .1))
BTN = adopt(cyl('button', (0, 0, 0), .009, .03, BLUE, verts=32, bevel=.002), PEN, (0, 0, TIP + .195))

cam, tgt = film_camera(sc, 11.)
ORDER = ['tube', 'fail_slide', 'jaws', 'grip', 'fail_stuck', 'click', 'rubber', 'loop']
CLICKS = [at('fail_stuck', .55), at('click', .25), at('rubber', .2), at('rubber', .6), at('loop', .25), at('loop', .6)]
OUTS = [0, 1, 1, 1, 1, 1]                         # the stuck click moves nothing; the rest advance the lead
STEP = .003
DOWN = .0092 - (TIP - .006 + .005)                # pencil z that puts a .005 lead tip on the paper


def click_phase(t, c):                            # 0 -> 1 (pushed) -> 0 over about .7 s
    return span(t, c, c + .2) * (1 - span(t, c + .35, c + .6))


def state(t):
    """lead tip z (relative to barrel tip), clutch offset, jaw opening, button press."""
    press = 0.; clutch = 0.; open_ = 0.; adv = 0.
    for c, works in zip(CLICKS, OUTS):
        p = click_phase(t, c); press = max(press, p)
        if t >= c + .6: adv += STEP * works
        if c <= t < c + .6 and works:
            clutch = -.006 * p; open_ = span(t, c + .12, c + .2) * (1 - span(t, c + .45, c + .58))
            adv += STEP * span(t, c, c + .2)       # the lead rides down with the clutch, then stays (rubber holds it)
    wear = .006 * span(t, at('fail_stuck', 0), at('fail_stuck', .35))
    slide = .03 * span(t, at('fail_slide', .25), at('fail_slide', .6)) * (1 - span(t, at('jaws', 0), at('jaws', .2)))
    tip = .005 + adv - wear - slide
    return tip, clutch, open_, press


def jaws_on(t): return pop(t, at('jaws', .3))


SHOTS = {
    'tube': shot(at, 'tube', (.24, -.3, .2), (.2, -.26, .18), (0, 0, .1), 60),
    'fail_slide': shot(at, 'fail_slide', (.08, -.14, .06), (.07, -.12, .055), (0, 0, .03), 60),
    'jaws': shot(at, 'jaws', (.05, -.09, .11), (.045, -.08, .108), (0, 0, .1), 70),
    'grip': shot(at, 'grip', (.1, -.18, .09), (.09, -.16, .08), (0, 0, .05), 55),
    'fail_stuck': shot(at, 'fail_stuck', (.08, -.13, .05), (.075, -.12, .048), (0, 0, .03), 65),
    'click': shot(at, 'click', (.05, -.09, .11), (.045, -.08, .108), (0, 0, .1), 70),
    'rubber': shot(at, 'rubber', (.06, -.1, .06), (.05, -.09, .055), (0, 0, .055), 60),
    'loop': shot(at, 'loop', (.2, -.26, .18), (.24, -.3, .2), (0, 0, .1), 60),
}
PLAN = beat_plan(at, ORDER, END)


# 2026-12-18. SAME EMPTY OPENING AS click_pen, measured the same way and fixed the same way.
# Beat table from the build log: `tube` runs 0.35-5.68 s. So the old cues landed at
#     LEADP .25 -> 1.68 s      BAR .5 -> 3.02 s
# and frame 20 (0.83 s) was rendered and LOOKED AT: an empty, out-of-focus desk corner. Nothing on screen.
# Moved to the front of the beat, same order, same effect:
#     LEADP .06 -> 0.67 s      BAR .12 -> 0.99 s
# THEN CORRECTED, after looking at the re-render. That first attempt put the LEAD on screen before the
# BARREL, and frame 20 showed a thin black stick floating in mid-air with no pencil around it. Not empty
# any more, but meaningless. The barrel is the object a viewer recognises, so it has to lead:
#     BAR .04 -> 0.56 s       LEADP .12 -> 0.99 s
# The lead then slides into a pencil that is already there, which is what the narration describes.
# This was flagged on 2026-12-18 but deliberately NOT changed until it had been rendered and seen, because the
# click_pen work had already produced three wrong guesses that day.
def update(t):
    show(BAR, pop(t, at('tube', .04))); show(LEADP, pop(t, at('tube', .12)))
    tip, clutch, op, press = state(t)
    j = jaws_on(t); show(CL, j); show(RING, pop(t, at('jaws', .75)))
    show(BTN, pop(t, at('click', .05))); show(SPR, pop(t, at('rubber', .55)), (1, 1, 1 - .25 * press))
    show(RET, pop(t, at('rubber', .1)))
    # writing: the pencil comes down onto the paper (fail 1 and the grip beat) and draws in the loop
    down = span(t, at('fail_slide', .1), at('fail_slide', .3)) * (1 - span(t, at('fail_slide', .8), at('fail_slide', .95))) \
        + span(t, at('grip', .2), at('grip', .4)) * (1 - span(t, at('grip', .85), at('grip', .98))) \
        + span(t, at('loop', .62), at('loop', .7))
    lift = .02 * (1 - min(down, 1.))
    PEN.location = (-.12 * span(t, at('loop', .7), at('loop', .98)), 0, DOWN + lift)
    LEADP.location = (0, 0, TIP - .006 + tip)
    CL.location = (0, 0, TIP + .07 + clutch)
    for pv in JAWS: pv.rotation_euler = (0, math.radians(-14) * op, pv.rotation_euler[2])
    BTN.location = (0, 0, TIP + .195 - .006 * press)
    LINE.hide_render = t < at('loop', .7); LINE.data.bevel_factor_end = span(t, at('loop', .7), at('loop', .98))
    move_cam(cam, tgt, PLAN, SHOTS, t)


render(sc, TL, update)
