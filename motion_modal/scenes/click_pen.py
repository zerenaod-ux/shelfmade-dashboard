"""How It Ticks 3D, build style (2026-12-16): why a click pen remembers up and down. One desk, one see-through pen.
Script: scripts/ht3d/click_pen.json. Units are metres; the pen stands upright over a sheet of paper."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_build import *  # noqa: F401,F403

sc, TL = setup(); at = timeline_at(TL); END = TL['seconds']
studio(sc, floor=(.34, .22, .12), back=(.05, .05, .06), size=.35, power=1.)
PAPER = mat('paper', (.92, .91, .88), .8, bump=.2); WOOD = mat('wood', (.35, .2, .1), .45, coat=.3, bump=.3)
SHELL = xray('barrel', (.75, .85, 1.), .18); BLUE = plastic('blue', (.05, .18, .7), .25); STEEL = brushed('steel', (.7, .7, .72), .2)
INK = mat('ink', (.02, .05, .35), .2, coat=.5); WHITE = plastic('white', (.9, .9, .88), .3); RED = plastic('red', (.7, .05, .04), .3)
CLOTH = mat('cloth', (.7, .75, .82), .95, bump=1.); BRASS = mat('brass', (.85, .65, .3), .3, 1.)

box('desk', (0, 0, .004), (.5, .4, .008), WOOD, .002, 0)
box('paper', (.02, -.01, .0085), (.21, .28, .001), PAPER, 0, 0)
INKLINE = tube('ink_line', [(-.06 + .012 * i, -.05 + .004 * math.sin(i), .0092) for i in range(10)], .0009, INK, 0.)

TIP_Z = .03
PEN = empty('pen_root', (0, 0, 0))
BAR = group('barrel', (0, 0, TIP_Z + .07), [cyl('barrel_tube', (0, 0, TIP_Z + .07), .0065, .13, SHELL, verts=48),
                                           cone('barrel_cone', (0, 0, TIP_Z + .002), .0065, .0022, .012, SHELL),
                                           box('clip', (0, .0075, TIP_Z + .11), (.003, .002, .05), STEEL, .0008, 0)], PEN)
REFILL = empty('refill', (0, 0, 0), PEN)
adopt(cyl('ref_tube', (0, 0, 0), .0019, .1, INK, verts=24), REFILL, (0, 0, TIP_Z + .058))
adopt(cone('ref_tipcone', (0, 0, 0), .0019, .0007, .006, BRASS), REFILL, (0, 0, TIP_Z + .005))
adopt(ball('ref_ball', STEEL, 12, .0007), REFILL, (0, 0, TIP_Z + .0019))
SPR = coil('spring', .0035, .022, 9, .00045, STEEL); adopt(SPR, PEN, (0, 0, TIP_Z + .006))
BTN = empty('button', (0, 0, TIP_Z + .138), PEN)
adopt(cyl('btn_cap', (0, 0, 0), .0045, .014, BLUE, verts=32, bevel=.001), BTN, (0, 0, .004))
for k in range(8):   # slanted teeth under the button
    a = k * math.pi / 4
    adopt(cone('btn_tooth%d' % k, (0, 0, 0), .0012, 0, .003, WHITE, rot=(math.pi, 0, 0)), BTN, (.0033 * math.cos(a), .0033 * math.sin(a), -.004))
HOOK = group('hook', (.006, 0, TIP_Z + .12), [box('hook_arm', (.006, 0, TIP_Z + .12), (.002, .003, .02), RED, .0005, 0),
                                              box('hook_lip', (.0035, 0, TIP_Z + .111), (.004, .003, .002), RED, .0005, 0)], PEN)
CAM = empty('cam', (0, 0, TIP_Z + .118), PEN); CAM.rotation_mode = 'XYZ'
adopt(cyl('cam_body', (0, 0, 0), .0042, .01, WHITE, verts=32, bevel=.0006), CAM)
for k in range(4):
    a = k * math.pi / 2
    adopt(box('cam_rib%d' % k, (0, 0, 0), (.0016, .002, .009), RED, .0004, 0, rot=(0, 0, a)), CAM, (.0047 * math.cos(a), .0047 * math.sin(a), 0))
NOTCH = group('notch_ring', (0, 0, TIP_Z + .108), [], PEN)
for k in range(8):
    a = k * math.pi / 4 + math.pi / 8; tall = k % 2 == 0
    adopt(box('notch%d' % k, (0, 0, 0), (.0012, .0026, .006 if tall else .012), BLUE, .0003, 0, rot=(0, 0, a)), NOTCH,
          (.0055 * math.cos(a), .0055 * math.sin(a), .003 if tall else 0))
POCKET = group('pocket', (.05, 0, .0095), [box('pocket_cloth', (.05, 0, .0095), (.16, .07, .002), CLOTH, .001, 1)])
BLOT = ball('ink_blot', INK, 24, 1.); BLOT.location = (.0, 0, .0105)

cam, tgt = film_camera(sc, 11.)
ORDER = ['tube', 'push', 'fail_up', 'hook', 'fail_stuck', 'cam', 'notches', 'loop']

# clicks: (time pressed, time released)
def click(b, f, hold=.25): t0 = at(b, f); return (t0, t0 + hold)
C_PUSH = (at('push', .3), at('fail_up', .3))                      # held down through "comes out", let go on "let go"
C_HOOK = click('hook', .55); C_STUCK = click('fail_stuck', .15)
C_CAM = [click('cam', .75), click('notches', .3), click('notches', .62), click('loop', .3), click('loop', .7)]
CLICKS = [C_PUSH, C_HOOK, C_STUCK] + C_CAM


def press(t):   # how far the button is pushed in (0..1)
    return max([span(t, a, a + .08) * (1 - span(t, b, b + .08)) for a, b in CLICKS] + [0.])


def tip_out(t):  # refill out (1) or in (0)
    if t < at('hook', 0):                          # spring only: out while held
        return press(t)
    if t < at('cam', 0):                           # hook: once out, stays out
        return max(press(t), span(t, C_HOOK[0], C_HOOK[0] + .1))
    n = sum(1 for a, b in C_CAM if t >= b)         # cam: every finished click flips it
    st = 1. if n % 2 == 1 else 0.
    return max(st, press(t)) if n % 2 == 0 else st


def cam_turn(t):  # the cam steps 45 degrees on every click (cam phase only)
    tot = 0.
    for a, b in C_CAM: tot += span(t, a + .05, b + .05)
    return tot * math.pi / 4


SHOTS = {
    'tube': shot(at, 'tube', (.17, -.21, .13), (.14, -.18, .115), (0, 0, .085), 75, 70),
    'push': shot(at, 'push', (.06, -.12, .06), (.05, -.11, .055), (0, 0, .045), 55),
    'fail_up': shot(at, 'fail_up', (.05, -.11, .05), (.06, -.12, .06), (0, 0, .045), 55),
    'hook': shot(at, 'hook', (.06, -.09, .17), (.05, -.08, .165), (0, 0, .145), 60),
    'fail_stuck': shot(at, 'fail_stuck', (.12, -.2, .12), (.11, -.18, .1), (.05, 0, .015), 50),
    'cam': shot(at, 'cam', (.045, -.06, .165), (.04, -.055, .16), (0, 0, .148), 75),
    'notches': shot(at, 'notches', (.035, -.05, .16), (.03, -.045, .158), (0, 0, .145), 85),
    'loop': shot(at, 'loop', (.14, -.18, .115), (.17, -.21, .13), (0, 0, .085), 70, 75),
}
PLAN = beat_plan(at, ORDER, END)


# 2026-12-18. THE EMPTY OPENING, FOUND AND FIXED. Measured, not guessed.
#
# Naod's reference Short lands its payoff at 3-4 s. This film showed NOTHING for the first 3.5 s: frame 20
# (0.83 s) and frame 65 (2.7 s) are an empty, out-of-focus desk corner, frame 110 (4.6 s) is a half-built blur,
# and only by frame 200 (8.3 s) does the pen read. Rendered and looked at, not inferred.
#
# Cause: every pen part was keyed to appear as a FRACTION of the opening beat, and nobody had measured how long
# that beat is. The beat table (now readable in blender-logs.zip on the release) says `tube` runs 0.35-7.39 s.
# So the old fractions landed at:
#     BAR    .45 -> 3.52 s      BTN .62 -> 4.71 s      REFILL .70 -> 5.28 s      SPR .78 -> 5.84 s
# The barrel is the first thing on screen, so the film opened on 3.5 seconds of empty desk.
#
# Ruled out earlier, and still ruled out: the CUTS_PER_BEAT pacing change (frames 20/65 are empty at cuts=1 and
# cuts=3, identically) and camera shake (breathe() is about 1 mm). Neither was ever the cause.
#
# Fixed by compressing the same build-up into the FRONT of the beat instead of its back half. Order and effect
# are unchanged; only the timing moves:
#     BAR    .08 -> 0.91 s      BTN .18 -> 1.62 s      REFILL .26 -> 2.18 s      SPR .34 -> 2.74 s
# First object on screen at 0.91 s instead of 3.52 s.
#
# Checked across all 44 scenes: most bring their first object in at .05-.25 of the opening beat, so this was not
# systemic. TWO OTHERS ARE STILL OUT OF LINE and are NOT touched here, because neither has been rendered and
# looked at: mech_pencil (LEADP .25, BAR .5) and scissors (SCREW .4 of 'pivot'). Measure them the same way -
# render a few opening frames, read the beat table off the release - before changing either.
def update(t):
    show(BAR, pop(t, at('tube', .08))); show(REFILL, pop(t, at('tube', .26))); 
    show(BTN, pop(t, at('tube', .18)))
    show(HOOK, pop(t, at('hook', .25)) * (1 - span(t, at('cam', .05), at('cam', .2))))
    cs = pop(t, at('cam', .3)); show(CAM, cs); show(NOTCH, cs)
    p = press(t); o = tip_out(t)
    jolt = wobble(t, at('fail_up', .3), .9, .004, 7)            # the refill bounces when it shoots back in
    REFILL.location = (0, 0, -.006 * o + jolt)
    show(SPR, pop(t, at('tube', .34)), (1, 1, 1 - .45 * o))
    BTN.location = (0, 0, TIP_Z + .138 - .005 * p - .003 * o)
    CAM.rotation_euler = (0, 0, cam_turn(t)); CAM.location = (0, 0, TIP_Z + .118 - .004 * o)
    # fail 2: the pen tips over into a shirt pocket and leaks
    k = span(t, at('fail_stuck', .25), at('fail_stuck', .55)) * (1 - span(t, at('cam', 0), at('cam', .12)))
    PEN.location = (0, 0, .0 * k); PEN.rotation_euler = (0, math.radians(78) * k, 0)   # it falls over onto the pocket cloth
    show(POCKET, ss(k * 3)); show(BLOT, .014 * span(t, at('fail_stuck', .5), at('fail_stuck', .95)) * (1 - span(t, at('cam', 0), at('cam', .12))), (1.4, 1, .08))
    BLOT.location = (.034, 0, .0105)
    INKLINE.data.bevel_factor_end = span(t, at('loop', .3), at('loop', .9)) if o > .5 or t > at('loop', .3) else 0.
    INKLINE.hide_render = t < at('loop', .3)
    move_cam(cam, tgt, PLAN, SHOTS, t)


render(sc, TL, update)
