"""How It Ticks 3D, build style (2026-12-16): why a lopsided weight makes your phone buzz (an eccentric rotating mass motor).
One table, the phone shown see-through. Script: scripts/ht3d/phone_buzz.json. Units are metres."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_build import *  # noqa: F401,F403

sc, TL = setup(); at = timeline_at(TL); END = TL['seconds']
studio(sc, floor=(.3, .3, .32), back=(.04, .045, .055), size=.5, power=1.)
BODY = xray('phone', (.3, .32, .38), .18); SCREEN = mat('screen', (.1, .25, .7), .15, coat=.8, emit=.4, alpha=.25); SB = SCREEN.node_tree.nodes['Principled BSDF']
MOTOR = brushed('motor', (.9, .9, .93), .15); COPPER = mat('copper', (.95, .45, .2), .25, 1.); BRASS = mat('weight', (1., .72, .2), .2, 1., emit=.6)
PCB = mat('pcb', (.03, .28, .12), .45, coat=.5); TRAIL = mat('trail', (1., .75, .25), .3, emit=4., alpha=.55); RIP = mat('ripple', (.6, .8, 1.), .3, emit=2., alpha=.6)
box('table', (0, 0, -.01), (.7, .5, .02), mat('table', (.55, .4, .25), .35, coat=.5, bump=.2), .003, 0)

PH = empty('phone', (0, 0, .005)); PH.rotation_mode = 'XYZ'
adopt(box('phone_body', (0, 0, 0), (.15, .072, .008), BODY, .004, 0), PH)
SCR = adopt(box('phone_screen', (0, 0, 0), (.14, .064, .0006), SCREEN, .002, 0), PH, (0, 0, .0041))
adopt(box('pcb', (0, 0, 0), (.07, .062, .0012), PCB, .001, 0), PH, (-.042, 0, -.0028))   # dark board behind the motor: contrast
adopt(cyl('motor_can', (0, 0, 0), .0065, .016, MOTOR, rot=(0, math.radians(90), 0), verts=32), PH, (-.056, 0, .0012))
adopt(cyl('motor_cap', (0, 0, 0), .0066, .0025, COPPER, rot=(0, math.radians(90), 0), verts=32), PH, (-.0635, 0, .0012))
SHAFT = empty('shaft', (-.046, 0, .0012), PH); SHAFT.rotation_mode = 'XYZ'
adopt(cyl('shaft_pin', (0, 0, 0), .001, .009, MOTOR, rot=(0, math.radians(90), 0), verts=12), SHAFT, (.002, 0, 0))
DISC = adopt(cyl('balanced_disc', (0, 0, 0), .0055, .004, MOTOR, rot=(0, math.radians(90), 0), verts=24), SHAFT, (.004, 0, 0))
MARK = adopt(box('disc_mark', (0, 0, 0), (.0032, .001, .003), mat('mark', (.9, .1, .1), .4, emit=1.), .0003, 0), SHAFT, (.004, 0, .0022))
WG = empty('weight', (.004, 0, 0), SHAFT)
adopt(box('weight_body', (0, 0, 0), (.005, .009, .0055), BRASS, .0015, 0), WG, (0, 0, .0034))
# the path of the lopsided weight: a glowing ring that shows when it spins fast
ORBIT = adopt(tube('orbit', [(0, .0034 * math.cos(2 * math.pi * k / 48), .0034 * math.sin(2 * math.pi * k / 48)) for k in range(49)], .0009, TRAIL), PH, (-.042, 0, .0012))
RIPS = [tube('ripple%d' % i, [(math.cos(2 * math.pi * k / 48), .5 * math.sin(2 * math.pi * k / 48), 0) for k in range(49)], .004, RIP) for i in range(3)]

cam, tgt = film_camera(sc, 32.)   # macro: keep the whole motor sharp
ORDER = ['phone', 'fail_still', 'weight', 'fail_wild', 'small', 'buzz', 'feel', 'loop']
SHOTS = {
    'phone': shot(at, 'phone', (.12, -.3, .22), (.1, -.26, .19), (0, 0, .0), 40),
    'fail_still': shot(at, 'fail_still', (-.03, -.06, .05), (-.034, -.055, .046), (-.05, 0, .003), 45),
    'weight': shot(at, 'weight', (-.028, -.05, .045), (-.032, -.045, .04), (-.045, 0, .004), 45),
    'fail_wild': shot(at, 'fail_wild', (.15, -.4, .2), (.14, -.38, .19), (.05, 0, .02), 36),
    'small': shot(at, 'small', (-.03, -.05, .045), (-.034, -.046, .042), (-.045, 0, .004), 45),
    'buzz': shot(at, 'buzz', (-.01, -.08, .07), (-.02, -.07, .062), (-.042, 0, .004), 42),
    'feel': shot(at, 'feel', (.12, -.3, .2), (.1, -.27, .18), (0, 0, .0), 40),
    'loop': shot(at, 'loop', (.1, -.26, .19), (.12, -.3, .22), (0, 0, .0), 40),
}
PLAN = beat_plan(at, ORDER, END)


def rate(t):
    """motor speed (rad/s); slow motion in the first half of the buzz beat so you can follow the weight."""
    w = 30 * span(t, at('fail_still', .15), at('fail_still', .3)) * (1 - span(t, at('weight', 0), at('weight', .2)))
    w += 9 * span(t, at('fail_wild', .1), at('fail_wild', .25)) * (1 - span(t, at('fail_wild', .85), at('fail_wild', 1)))
    w += 30 * span(t, at('small', .4), at('small', .6)) * (1 - span(t, at('buzz', 0), at('buzz', .05)))
    w += 4 * span(t, at('buzz', 0), at('buzz', .05)) * (1 - span(t, at('buzz', .55), at('buzz', .65)))
    w += 30 * span(t, at('buzz', .6), at('buzz', .7)) * (1 - span(t, at('loop', .5), at('loop', .8)))
    return w


def update(t):
    show(PH, pop(t, at('phone', .1)))
    SCREEN.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = .3 + .5 * span(t, at('buzz', .6), at('buzz', .7)) * (1 - span(t, at('loop', .5), at('loop', .8)))
    close = span(t, at('fail_still', 0), at('fail_still', .15)) * (1 - span(t, at('feel', 0), at('feel', .2)))
    SB.inputs['Alpha'].default_value = .25 * (1 - .9 * close)          # look through the glass at the motor
    psi = angle(t, rate); SHAFT.rotation_euler = (psi, 0, 0)
    show(ORBIT, ss((rate(t) - 6) / 10) * span(t, at('weight', .3), at('weight', .5)))
    show(DISC, 1 - span(t, at('weight', 0), at('weight', .15))); show(MARK, 1 - span(t, at('weight', 0), at('weight', .15)))
    big = span(t, at('fail_wild', 0), at('fail_wild', .15)) * (1 - span(t, at('small', .05), at('small', .35)))
    wsize = pop(t, at('weight', .25)) * (1 + 1.6 * big)
    show(WG, wsize, (1, 1 + .3 * big, 1 + .3 * big))
    # shake: the phone is pulled toward the weight every turn
    amp = .0 if t < at('weight', .5) else (.0035 * big + .0016 * (1 - big))
    amp *= 1 if rate(t) > .5 else 0
    hop = big * abs(math.sin(psi)) * .012                                     # the giant weight makes it hop and walk
    walk = .12 * span(t, at('fail_wild', .2), at('fail_wild', .9)) * (1 - span(t, at('small', 0), at('small', .2)))
    PH.location = (walk, amp * math.sin(psi), .005 + amp * .5 * max(0, math.cos(psi)) + hop)
    PH.rotation_euler = (0, 0, math.radians(25) * walk / .12)
    # ripples on the table while it buzzes
    rip = span(t, at('feel', .05), at('feel', .2)) * (1 - span(t, at('loop', .5), at('loop', .7)))
    for i, r in enumerate(RIPS):
        u = (t * 1.2 + i / 3) % 1.; s = .09 + .1 * u
        r.location = (PH.location[0], 0, .0005); show(r, rip * (1 - u) + .0, (s, s, 1)) if rip > .01 else show(r, 0)
    move_cam(cam, tgt, PLAN, SHOTS, t)


render(sc, TL, update)
