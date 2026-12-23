"""How It Ticks 3D, build style (2026-12-16): why a mower cord always snaps back (the recoil starter).
One lawn-mower engine top, starter cover shown see-through. Script: scripts/ht3d/pull_starter.json. Units are metres."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_build import *  # noqa: F401,F403

sc, TL = setup(); at = timeline_at(TL); END = TL['seconds']
# 2026-12-22 remake: the first film measured brightness 90 (target 115), a brown-red see-through cover over a red deck
# on a green floor: muddy, and the parts inside were hard to see. Now a clear, lightly blue cover, a yellow mower deck
# and a dark blue-grey floor, so the rope, spring and pawls inside are what the eye lands on.
# The old colours: floor (.2, .32, .15), cover (.9, .3, .2) at .16, deck (.75, .1, .08).
studio(sc, floor=(.10, .12, .16), back=(.05, .06, .07), size=.8, power=1.)
COVER = xray('cover', (.80, .90, 1.), .10); STEEL = brushed('steel', (.72, .72, .75), .22)
PUL = mat('pulley', (.12, .22, .45), .6, alpha=.25, clear=True); PUL.use_backface_culling = False; ROPE = mat('rope', (.95, .22, .08), .7); SPRM = mat('spring', (.95, .55, .25), .25, 1.)   # 2026-12-22: red rope on the yellow deck, a copper spring; before: pulley (.25, .25, .3) at .4, rope (.95, .85, .2), spring (.35, .35, .38)
ENG = mat('engine', (.15, .15, .17), .4, .5, coat=.3); PAWL = mat('pawl', (1., .45, .05), .3, .5, emit=.5); GRIP = mat('grip', (.05, .05, .05), .5)
box('deck', (0, .1, .02), (.6, .4, .04), mat('deck', (.95, .70, .06), .35, .3, coat=.7), .01, 0)

C = Vector((0, 0, .16))
box('engine_block', (0, .1, .1), (.2, .12, .14), ENG, .01, 0)
FLY = empty('flywheel', C + Vector((0, .04, 0))); FLY.rotation_mode = 'XYZ'
adopt(cyl('fly_disc', (0, 0, 0), .075, .02, ENG, rot=(math.radians(90), 0, 0), verts=48), FLY)
for k in range(8):                                # ribs inside the starter cup for the pawls to catch
    a = 2 * math.pi * k / 8
    adopt(box('cup_rib%d' % k, (0, 0, 0), (.008, .02, .016), STEEL, .002, 0, rot=(0, -a, 0)), FLY, (.042 * math.cos(a), -.018, .042 * math.sin(a))).rotation_euler = (0, -a, 0)
adopt(tube('cup_ring', [(.05 * math.cos(2 * math.pi * i / 48), -.018, .05 * math.sin(2 * math.pi * i / 48)) for i in range(49)], .004, STEEL), FLY)
COV = group('cover', (0, 0, .16), [cyl('cover_shell', (0, -.01, .16), .09, .05, COVER, rot=(math.radians(90), 0, 0), verts=64)])
box('rope_guide', (.095, -.012, .225), (.02, .02, .016), mat('guide', (.1, .1, .1), .4), .004, 0)
PU = empty('pulley', C + Vector((0, -.012, 0))); PU.rotation_mode = 'XYZ'
adopt(cyl('pulley_disc', (0, 0, 0), .06, .022, PUL, rot=(math.radians(90), 0, 0), verts=48), PU)
adopt(tube('rope_wound', [(.064 * math.cos(2 * math.pi * i / 48), 0, .064 * math.sin(2 * math.pi * i / 48)) for i in range(49)], .0055, ROPE), PU)
SPIRAL = tube('recoil_spring', [((.008 + .046 * k / 200) * math.cos(6 * 2 * math.pi * k / 200), 0, (.008 + .046 * k / 200) * math.sin(6 * 2 * math.pi * k / 200)) for k in range(201)], .0012, SPRM)
SPIRAL.location = C + Vector((0, -.024, 0)); SPIRAL.rotation_mode = 'XYZ'
PAWLS = []
for k in range(2):
    pv = empty('pawl_pivot%d' % k, (0, 0, 0), PU); pv.location = (.02 * math.cos(math.pi * k), .016, .02 * math.sin(math.pi * k)); pv.rotation_mode = 'XYZ'
    adopt(box('pawl%d' % k, (0, 0, 0), (.03, .01, .01), PAWL, .002, 0), pv, (.012, 0, 0))
    PAWLS.append((pv, k))
SEG = tube('rope_out', [(0, 0, 0), (0, 0, 1)], .0055, ROPE)
HANDLE = group('handle', (0, 0, 0), [cyl('handle_bar', (0, 0, 0), .009, .07, GRIP, rot=(math.radians(90), 0, 0), verts=16, bevel=.003)])
# 2026-12-22 10:32 PM CT: the tangle was 26 points joined by straight pieces, so it read as a broken mesh (my review of
# remake 51184732336: 6 of 10). Now 220 points along smooth loops lying on the deck. Old points:
# (.11 + .05 * sin(i * .9) + .004 * i, -.06 + .04 * cos(i * 1.3), .045 + .004 * (i % 3)) for i in range(26)
TANGLE = tube('rope_tangle', [(.16 + .06 * math.sin(u * 2.) * math.cos(u * .31), -.05 + .035 * math.sin(u * 1.3 + .6), .047 + .004 * (1 + math.sin(u * 3.1)))
                              for u in (i * .065 for i in range(220))], .0055, ROPE)
HOLE = Vector((.1, -.012, .225))

# 2026-12-22 11:06 PM CT, after look check 51247922919: the pulley disc was a glossy see-through shell (xray, coat .6) whose
# reflections made the pawl close-ups milky, and the pawls glowed pale (emit 2.): now a matt see-through disc and orange
# pawls (emit .5). rewind and fail_drag looked at x .10 and .08, which cut the machine at the left edge: now .06 and .05.
# 2026-12-22 11:46 PM CT, after look check 51252959289 (brightness 130, colour 21 on its 8 frames): pawls now orange and
# readable but dimmed by the pulley disc in front of them: disc alpha .45 to .25. fail_drag still touched the left edge: look x .05 to .03.
cam, tgt = film_camera(sc, 9.)
ORDER = ['engine', 'fail_tangle', 'spring', 'rewind', 'fail_drag', 'pawls', 'free', 'loop']
# 2026-12-22 10:32 PM CT: the four wide shots moved about 22 percent closer (the machine was small in the tall frame).
# Old camera starts: engine (.25, -.6, .35), rewind (.2, -.5, .3), fail_drag (.25, -.55, .32), loop ends (.25, -.6, .35).
SHOTS = {
    'engine': shot(at, 'engine', (.19, -.45, .29), (.17, -.40, .27), (.07, 0, .15), 36),
    'fail_tangle': shot(at, 'fail_tangle', (.25, -.45, .3), (.24, -.42, .28), (.15, -.04, .08), 40),
    'spring': shot(at, 'spring', (.02, -.28, .18), (.02, -.25, .175), (0, 0, .16), 48),
    'rewind': shot(at, 'rewind', (.17, -.42, .27), (.155, -.39, .255), (.06, 0, .17), 40),
    'fail_drag': shot(at, 'fail_drag', (.20, -.45, .28), (.18, -.41, .265), (.03, 0, .16), 36),
    'pawls': shot(at, 'pawls', (.03, -.26, .2), (.025, -.24, .19), (0, 0, .16), 50),
    'free': shot(at, 'free', (.08, -.34, .24), (.07, -.31, .22), (.02, 0, .16), 45),
    'loop': shot(at, 'loop', (.17, -.40, .27), (.19, -.45, .29), (.07, 0, .15), 36),
}
PLAN = beat_plan(at, ORDER, END)


def ext(t):
    """how far the rope is pulled out (m)."""
    e = .25 * span(t, at('engine', .4), at('engine', .6)) * (1 - span(t, at('spring', 0), at('spring', .1)))
    e += .25 * span(t, at('spring', .4), at('spring', .6)) * (1 - span(t, at('rewind', .15), at('rewind', .4)))
    e += .05 * (1 + math.sin(t * 30)) * span(t, at('fail_drag', .25), at('fail_drag', .35)) * (1 - span(t, at('fail_drag', .85), at('fail_drag', .95)))
    e += .25 * span(t, at('pawls', .4), at('pawls', .6)) * (1 - span(t, at('pawls', .75), at('pawls', .95)))
    e += .25 * span(t, at('loop', .1), at('loop', .3)) * (1 - span(t, at('loop', .5), at('loop', .75)))
    return e


def update(t):
    for o in (FLY, PU): show(o, pop(t, at('engine', .05)))
    # 2026-12-22 10:32 PM CT: the cover steps aside in the close-ups (spring; pawls and free). Through it the spring and
    # pawls looked milky. It comes back for the wide shots. Before: the cover stayed on for the whole film.
    away = span(t, at('spring', 0), at('spring', .08)) * (1 - span(t, at('rewind', 0), at('rewind', .08))) \
        + span(t, at('pawls', 0), at('pawls', .08)) * (1 - span(t, at('loop', 0), at('loop', .08)))
    show(COV, pop(t, at('engine', .05)) * (1 - min(1., away)))
    e = ext(t)
    running = span(t, at('fail_drag', .1), at('fail_drag', .25)) + span(t, at('free', .05), at('free', .2)) * (1 - span(t, at('loop', 0), at('loop', .2)))
    fly = angle(t, lambda u: 25 * (span(u, at('fail_drag', .1), at('fail_drag', .25)) * (1 - span(u, at('pawls', 0), at('pawls', .1)))
                                   + span(u, at('free', .05), at('free', .2)) * (1 - span(u, at('loop', 0), at('loop', .2)))))
    FLY.rotation_euler = (0, -fly, 0)
    PU.rotation_euler = (0, -e / .064, 0); SPIRAL.rotation_euler = (0, -e / .064 * .3, 0)
    show(SPIRAL, pop(t, at('spring', .2)) * (1 - span(t, at('pawls', 0), at('pawls', .1)) * (1 - span(t, at('loop', 0), at('loop', .1)))))   # step aside so the pawls show
    # fail 1: the rope lies tangled on the deck
    tang = span(t, at('fail_tangle', .1), at('fail_tangle', .3)) * (1 - span(t, at('spring', 0), at('spring', .1)))
    TANGLE.hide_render = tang < .5
    hp = HOLE + Vector((e, 0, 0))
    if tang >= .5: hp = Vector((.16, -.06, .05))
    show(HANDLE, pop(t, at('engine', .2))); HANDLE.location = hp + Vector((.012, 0, 0))
    place_between(SEG, HOLE, hp); SEG.hide_render = (e < .003 and tang < .5) or tang >= .5
    # pawls swing out while the rope pulls, and fall back when it stops
    pull_speed = abs(ext(t + .05) - ext(t - .05)) / .1
    out = min(1., pull_speed / .4) if t > at('pawls', .2) else 0
    for pv, k in PAWLS:
        show(pv, pop(t, at('pawls', .2))); pv.rotation_euler = (0, -(math.pi * k) - math.radians(55) * out, 0)
    move_cam(cam, tgt, PLAN, SHOTS, t)


render(sc, TL, update)
