"""How It Ticks 3D, build style test (2026-12-15): how a vacuum cleaner works, built from zero on one rug.
Storytelling copied from the codebruh reference (problem, fix, name the part; two funny fails), look kept realistic and shiny
(studio light, coated plastic, brushed metal, see-through shell). No people. Units are metres.
Script: scripts/ht3d/vacuum_v2.json. Every value below is a function of time t."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_common import *  # noqa: F401,F403

sc, TL = setup(); at = timeline_at(TL); FPS = TL.get('fps', 24); END = TL['seconds']
studio(sc, floor=(.30, .20, .12), back=(.05, .05, .06), size=1.2, power=1.)
sc.view_settings.exposure = -.1

RUGM = mat('rug', (.16, .24, .36), .95, bump=.7)
SHELL = xray('shell', (1., .42, .36), .2)
RED = plastic('red', (.62, .04, .03), .25); BLACK = plastic('black', (.02, .02, .022), .4)
GREY = plastic('grey', (.12, .12, .13), .45); HOSEM = mat('hose', (.09, .09, .1), .5, coat=.3, bump=.4)
STEEL = brushed('steel', (.6, .61, .63), .25); COPPER = mat('copper', (.85, .45, .25), .3, 1.)
FAN = plastic('fanblue', (.1, .35, .8), .2); YEL = plastic('yellow', (.95, .7, .05), .3)
BAGM = mat('bag', (.78, .74, .66), .9, bump=.8); BAGA = BAGM.node_tree.nodes['Principled BSDF']
TOWEL = mat('towel', (.92, .92, .9), .95, bump=1.)
HEPA = mat('hepa', (.95, .95, .93), .7, bump=.3)
CRUMB = mat('crumb', (.55, .36, .18), .7, bump=.5)
DUSTM = mat('dust', (.5, .49, .47), 1., bump=1., alpha=.32); DUSTM.use_backface_culling = False
AIRM = mat('air', (.35, .65, 1.), .2, emit=1.1, alpha=.45)
BLURM = mat('blur', (.1, .35, .8), .3, alpha=.35)

ROOT = bpy.data.objects.new('body_root', None); sc.collection.objects.link(ROOT)   # whole vacuum (moves only in the loop)
def on(o, p=None): o.parent = p or ROOT; o.matrix_parent_inverse = Matrix(); return o
def empty(name, loc, p=None):
    e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); e.location = loc; return on(e, p)
def group(name, loc, objs):
    g = empty(name, loc)
    for o in objs: o.location = Vector(o.location) - Vector(loc); on(o, g)
    return g

# ---------- the set: one rug on a wooden floor, towels folded at the back ----------
box('rug', (-.2, 0, .004), (1.5, 1.0, .008), RUGM, .004, 0)
TOWELS = [box('fabric_towel%d' % i, (.56, .02 * (i - 1), .017 + .03 * i), (.24, .3, .028), TOWEL, .012, 2) for i in range(3)]
TOWEL_TOP = .017 + .03 * 2 + .015

# ---------- the vacuum, part by part (each part is a group that pops in) ----------
Z = .13                                           # height of the air path inside the box
CASTER = ball('caster', BLACK, 16, .02); CASTER.location = (-.14, 0, .02)
BOX = group('body_box', (0, 0, Z), [
    box('shellbox', (0, 0, Z), (.38, .24, .2), SHELL, .03, 2),
    box('skirt', (0, 0, .035), (.4, .26, .03), RED, .012, 1),
    box('handle', (0, 0, .245), (.2, .04, .03), RED, .012, 1),
    cyl('intake', (-.192, 0, Z), .036, .02, BLACK, rot=(0, math.radians(90), 0), bevel=.003),
    cyl('wheelL', (.12, -.135, .045), .045, .025, BLACK, rot=(math.radians(90), 0, 0), bevel=.004),
    cyl('wheelR', (.12, .135, .045), .045, .025, BLACK, rot=(math.radians(90), 0, 0), bevel=.004),
    CASTER])

FANP = empty('rotor', (.07, 0, Z))                # spins about its own x; its yaw (z) turns it around
FANP.rotation_mode = 'XYZ'
on(cyl('rotor_hub', (0, 0, 0), .018, .03, STEEL, rot=(0, math.radians(90), 0)), FANP)
on(cone('rotor_nose', (-.03, 0, 0), .018, .0, .03, STEEL, rot=(0, math.radians(-90), 0)), FANP)   # the nose shows which way it faces
for k in range(6):
    a = k * math.pi / 3
    on(box('rotor_blade%d' % k, (0, .05 * math.cos(a), .05 * math.sin(a)), (.008, .05, .07), FAN, .004, 0, rot=(a + math.pi / 2, math.radians(28), 0)), FANP)
BLUR = on(cyl('shroud_blur', (0, 0, 0), .085, .006, BLURM, rot=(0, math.radians(90), 0)), FANP)
FANPOP = group('shroud_fanpop', (.07, 0, Z), [])
FANP.parent = FANPOP; FANP.matrix_parent_inverse = Matrix(); FANP.location = (0, 0, 0)

MOTOR = group('shroud_motor', (.135, 0, Z), [
    cyl('mot_can', (.135, 0, Z), .045, .06, COPPER, rot=(0, math.radians(90), 0), bevel=.003),
    cyl('mot_capA', (.104, 0, Z), .047, .006, STEEL, rot=(0, math.radians(90), 0)),
    cyl('mot_capB', (.166, 0, Z), .047, .006, STEEL, rot=(0, math.radians(90), 0)),
    cyl('mot_shaft', (.095, 0, Z), .006, .05, STEEL, rot=(0, math.radians(90), 0))])

BAGBALL = ball('fabric_bagball', BAGM, 32, 1.); BAGBALL.location = (-.075, 0, Z); BAGBALL.scale = (.085, .085, .075)
BAG = group('fabric_bag', (-.075, 0, Z), [BAGBALL])
BAGPOP = BAG

HEPAP = group('shroud_hepa', (.172, 0, Z), [box('hepa_frame', (.172, 0, Z), (.014, .19, .15), GREY, .003, 0)] +
              [box('hepa_pleat%d' % k, (.172, -.08 + .016 * k, Z), (.016, .006, .13), HEPA, .002, 0) for k in range(11)])

# hose: from the box intake, arcing up and down to the floor nozzle (grows along its length)
P0, P1, P2 = Vector((-.2, 0, Z)), Vector((-.46, 0, .36)), Vector((-.6, 0, .075))
HOSE_PTS = [P0.lerp(P1, u).lerp(P1.lerp(P2, u), u) for u in [i / 24 for i in range(25)]]
HOSE = on(tube('shroud_hose', [tuple(p) for p in HOSE_PTS], .022, HOSEM, 0.))
NOZ = group('shroud_nozzle', (-.6, 0, .03), [
    box('noz_top', (-.6, 0, .046), (.1, .32, .014), RED, .006, 1),
    box('noz_shell', (-.6, 0, .026), (.1, .32, .03), SHELL, .006, 0),
    cyl('noz_neck', (-.6, 0, .062), .024, .03, BLACK)])
BRUSHP = empty('wheel_brush', (-.6, 0, .024), NOZ); BRUSHP.location = (0, 0, -.006)
on(cyl('brush_core', (0, 0, 0), .009, .29, BLACK, rot=(math.radians(90), 0, 0)), BRUSHP)
for k in range(26):
    a = k * .9; y = -.135 + k * .0108
    on(box('brush_tuft%d' % k, (0, y, 0), (.004, .006, .03), YEL, .001, 0, rot=(0, a, 0)), BRUSHP)
BRUSHPOP = group('shroud_brushpop', (-.6, 0, .024), []); BRUSHP.parent = BRUSHPOP; BRUSHP.matrix_parent_inverse = Matrix(); BRUSHP.location = (0, 0, 0)
BRUSHPOP.parent = NOZ; BRUSHPOP.matrix_parent_inverse = Matrix(); BRUSHPOP.location = (0, 0, -.006)

cam, tgt = camera(sc, 6.)

# ---------- timing (from the real voice; comments show the words) ----------
T_FAN, T_BOX = 3.9, 4.75                        # "a fan inside a box"
T_ON, T_BLOW = 6.0, 6.9                         # "switch it on", "it blows"
T_FLIP0, T_FLIP1 = 11.0, 12.3                   # "turn the fan around"
T_HOSE0, T_HOSE1, T_NOZ = 16.9, 18.3, 18.15     # "through a hose"
T_FANHIT, T_OUT, T_LAND = 26.6, 28.4, 29.7      # "into the fan", "blast out the back", "onto your towels"
T_BAG = 32.9                                    # "a cloth bag"
T_MOTOR, T_FAST = 43.3, 44.2                    # "an electric motor"
T_BRUSH, T_BRUSHON = 50.9, 51.3                 # "a spinning brush"
T_HEPA = 58.3                                   # "one last filter"
T_PUSH0 = 63.9                                  # "push it across the rug"


def pop(t, t0, d=.4):
    if t < t0: return 0.
    u = min((t - t0) / d, 1.); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (u - 1) ** 3 + c1 * (u - 1) ** 2


def omega(t):                                   # fan speed (rad/s on screen)
    w = 7 * span(t, T_ON, T_ON + .5) * (1 - span(t, T_FLIP0 - .2, T_FLIP0 + .2)) + 7 * span(t, T_FLIP1, T_FLIP1 + .4)
    w = min(w, 7.)
    w *= 1 - .55 * span(t, at('motor', 0), at('motor', .12)) * (1 - span(t, T_FAST - .4, T_FAST))   # "a weak fan barely pulls"
    return w + 7 * span(t, T_FAST - .4, T_FAST)
def angle(t, f):
    n = int(t * 48); return sum(f(i / 48) for i in range(n)) / 48 + f(t) * (t - n / 48)
def flow(t):                                    # how strong the air stream is (0..1)
    return min(omega(t) / 7, 1.4)
def fast(t): return span(t, T_FAST - .4, T_FAST)


# ---------- paths ----------
def poly(pts):
    pts = [Vector(p) for p in pts]; L = [0.]
    for a, b in zip(pts, pts[1:]): L.append(L[-1] + (b - a).length)
    return pts, L
def along(path, u):
    pts, L = path; s = max(0., min(1., u)) * L[-1]
    for i in range(len(pts) - 1):
        if s <= L[i + 1] or i == len(pts) - 2:
            k = (s - L[i]) / max(L[i + 1] - L[i], 1e-9); return pts[i].lerp(pts[i + 1], min(k, 1.)), (pts[i + 1] - pts[i]).normalized()
INSIDE = [(-.2, 0, Z), (-.075, 0, Z), (.07, 0, Z), (.135, 0, Z), (.2, 0, Z)]
OUT_BACK = [(.32, 0, Z + .01), (.5, 0, Z + .03)]
NOZ_IN = [(-.6, 0, .01), (-.6, 0, .07)] + [tuple(p) for p in reversed(HOSE_PTS)]
AIR_BLOW = poly([(.2, 0, Z), (.07, 0, Z), (-.2, 0, Z), (-.38, 0, Z - .02), (-.62, 0, Z - .05)])      # fail 1: out the front
AIR_BOX = poly([(-.45, 0, Z)] + INSIDE + OUT_BACK)                                              # flipped, no hose yet
AIR_HOSE = poly([(-.6, 0, .0)] + NOZ_IN + INSIDE + OUT_BACK)                                    # with the hose
U_FAN_H = AIR_HOSE[1][NOZ_IN.__len__() + 3] / AIR_HOSE[1][-1]                                   # where the fan sits on that path
U_BAG_H = AIR_HOSE[1][NOZ_IN.__len__() + 2] / AIR_HOSE[1][-1]
U_EXH_H = AIR_HOSE[1][NOZ_IN.__len__() + 5] / AIR_HOSE[1][-1]


def rnd(i, k=0): s = math.sin(i * 12.9898 + k * 78.233) * 43758.5453; return s - math.floor(s)


# ---------- particles ----------
AIR = [ball('mist_air%d' % i, AIRM, 10, 1.) for i in range(30)]
DUST = [ball('mist_dust%d' % i, DUSTM, 12, 1.) for i in range(26)]
FINEM = mat('fine', (.2, .19, .18), .9)
FINE = [ball('mist_fine%d' % i, FINEM, 8, 1.) for i in range(24)]
NA, NB, NC = 12, 10, 8
CR = [box('crumb%d' % i, (0, 0, 0), (.018, .015, .011), CRUMB, .004, 0) for i in range(NA + NB + NC)]
for i, c in enumerate(CR): c.rotation_euler = (rnd(i, 1) * 6, rnd(i, 2) * 6, rnd(i, 3) * 6)
def crumb_rest(i):                              # crumbs lie on the rug in a strip in front of where the nozzle lands
    return Vector((-.7 - .06 * rnd(i, 4), -.14 + .28 * rnd(i, 5), .012))
DUST_REST = [Vector((-.28 - .22 * rnd(i, 6), -.22 + .44 * rnd(i, 7), .016)) for i in range(len(DUST))]
BAGSPOT = [Vector((-.075 + .07 * (rnd(i, 8) - .5), .1 * (rnd(i, 9) - .5), Z - .045 + .03 * rnd(i, 10))) for i in range(NA + NB + NC)]
TOWELSPOT = [Vector((.5 + .12 * rnd(i, 11), -.12 + .24 * rnd(i, 12), TOWEL_TOP + .003)) for i in range(NA)]


def suck_path(i):                               # crumb's own path: its rug spot, into the nozzle, up the hose, into the box
    return poly([tuple(crumb_rest(i))] + NOZ_IN + INSIDE[:3])
SP = [suck_path(i) for i in range(NA + NB + NC)]
def u_at(path, x):                              # fraction of the path where it first reaches the point index x of INSIDE
    return path[1][len(path[0]) - 3 + x] / path[1][-1]


def crumb_pos(i, t):
    """Returns (world position, scale, visible). Group A: fail 2 (into the fan, chopped, out onto the towels).
    Group B: caught by the bag. Group C: stuck in the rug until the brush beats them loose, then into the bag."""
    rest = crumb_rest(i); p = SP[i]
    if i < NA:
        t0 = 19.2 + 1.6 * rnd(i, 13); tf = T_FANHIT + .7 * rnd(i, 14)
        if t < t0: return rest, 1., True
        if t < tf: return along(p, u_at(p, 2) * ss((t - t0) / (tf - t0)) ** .8)[0], 1., True
        if t < T_OUT: return Vector((.07 + .05 * math.sin(t * 9 + i), .06 * math.sin(t * 13 + i * 2), Z + .05 * math.cos(t * 11 + i))), .5, True
        k = min((t - T_OUT - .08 * rnd(i, 15)) / (T_LAND - T_OUT), 1.)
        if k < 0: return Vector((.12, 0, Z)), .5, True
        a, b = Vector((.2, 0, Z)), TOWELSPOT[i]
        q = a.lerp(b, k); q.z += .12 * math.sin(math.pi * k)
        return q, .7, True
    if i < NA + NB:
        t0 = 34.9 + 1.4 * rnd(i, 16); tf = t0 + 2.2
        if t < t0: return rest, 1., True
        if t < tf: return along(p, u_at(p, 1) * ss((t - t0) / (tf - t0)) ** .8)[0], 1., True
        return BAGSPOT[i] + Vector((0, 0, .004 * math.sin(t * 3 + i))), 1., True
    t0 = T_BRUSHON + .3 + 1.2 * rnd(i, 17); tf = t0 + 1.8
    jig = Vector((0, 0, .003 * abs(math.sin(t * 17 + i)))) * span(t, at('brush', 0), at('brush', .1))
    if t < t0: return rest + jig, 1., True
    if t < tf:
        k = (t - t0) / (tf - t0)
        if k < .15: q = rest.lerp(Vector((-.6, rest.y * .6, .02)), k / .15); q.z += .03 * math.sin(math.pi * k / .15); return q, 1., True
        return along(p, u_at(p, 1) * ss((k - .15) / .85) ** .8)[0], 1., True
    return BAGSPOT[i], 1., True


SHOTS = {
    'hero': lambda t: (Vector((-.78, -.8, .52)), Vector((-.22, 0, .08)), 30),
    'boxin': dolly((-.62, -.72, .4), (-.5, -.6, .34), (.0, 0, .12), T_FAN - .6, T_BOX + .6, 34),
    'blow': dolly((-1.15, -.7, .45), (-1.25, -.75, .5), (-.25, 0, .1), at('fail_blow', 0), at('fail_blow', 1), 28),
    'flip': dolly((-.24, -.46, .42), (-.2, -.42, .4), (.05, 0, Z), at('flip', 0), at('flip', 1), 38),
    'hose': dolly((-1.1, -.62, .66), (-1.0, -.58, .6), (-.3, 0, .1), at('hose', 0), at('hose', 1), 29),
    'chop': dolly((-.1, -.5, .3), (.05, -.48, .26), (.06, 0, Z), at('fail_spray', 0), T_OUT, 40),
    'towels': dolly((.9, -.55, .38), (.82, -.5, .34), (.46, 0, .07), T_OUT - .2, at('fail_spray', 1), 34),
    'bag': dolly((-.32, -.6, .34), (-.22, -.56, .3), (-.05, 0, Z), at('bag', 0), at('bag', 1), 36),
    'motor': dolly((.08, -.52, .3), (.14, -.48, .26), (.1, 0, Z), at('motor', 0), at('motor', 1), 42),
    'brush': dolly((-.98, -.4, .15), (-.92, -.36, .13), (-.62, 0, .03), at('brush', 0), at('brush', 1), 32),
    'hepa': dolly((.52, -.36, .3), (.46, -.32, .27), (.16, 0, Z), at('hepa', 0), at('hepa', 1), 40),
    'loop': dolly((-.7, -.74, .48), (-.78, -.8, .52), (-.22, 0, .08), at('loop', 0), END - .3, 30),
}
PLAN = [
    (0, 'hero'), (T_FAN - .7, 'hero'), (T_FAN - .3, 'boxin'), (at('box', 1), 'boxin'),
    (at('box', 1), 'blow'), (at('fail_blow', 1), 'blow'),
    (at('flip', 0), 'flip'), (at('flip', 1), 'flip'),
    (at('hose', 0), 'hose'), (at('hose', 1), 'hose'),
    (at('fail_spray', 0), 'chop'), (T_OUT - .2, 'chop'), (T_OUT - .2, 'towels'), (at('fail_spray', 1), 'towels'),
    (at('bag', 0), 'bag'), (at('bag', 1), 'bag'),
    (at('motor', 0), 'motor'), (at('motor', 1), 'motor'),
    (at('brush', 0), 'brush'), (at('brush', 1), 'brush'),
    (at('hepa', 0), 'hepa'), (at('hepa', 1), 'hepa'),
    (at('loop', 0), 'loop'), (END - .3, 'loop'), (END + 1, 'hero'),
]


def show(o, s, base=(1, 1, 1)):
    o.hide_render = s <= 1e-3
    o.scale = tuple(max(s, 1e-3) * b for b in base)


def update(t):
    # pop-ins
    show(FANPOP, pop(t, T_FAN)); show(BOX, pop(t, T_BOX))
    HOSE.data.bevel_factor_end = span(t, T_HOSE0, T_HOSE1); HOSE.hide_render = t < T_HOSE0
    show(NOZ, pop(t, T_NOZ)); show(BAG, pop(t, T_BAG) * (1 + .07 * span(t, 35, 38.5)))
    show(MOTOR, pop(t, T_MOTOR)); show(BRUSHPOP, pop(t, T_BRUSH)); show(HEPAP, pop(t, T_HEPA))
    # fan: spin, turn around, blur when the motor makes it fast
    FANP.rotation_euler = (angle(t, omega), 0, math.pi * span(t, T_FLIP0, T_FLIP1))
    BLURM.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = .35 * fast(t)
    BLUR.hide_render = fast(t) < .02
    BRUSHP.rotation_euler = (0, -angle(t, lambda x: 11 * span(x, T_BRUSHON, T_BRUSHON + .4)), 0)
    # the loop: push it across the rug
    ROOT.location = (-.12 * span(t, T_PUSH0, T_PUSH0 + 1.1) * (1 - span(t, END - 1.4, END - .3)), 0, 0)

    # air streaks
    blowing = T_BLOW - .3 <= t < T_FLIP0
    hose_on = t >= T_HOSE1
    f = flow(t) * (1 + 1.2 * fast(t))
    for i, o in enumerate(AIR):
        ph = rnd(i, 20); dy = (rnd(i, 21) - .5) * .09; dz = (rnd(i, 22) - .5) * .07
        if blowing:
            path, rate, spread = AIR_BLOW, .7, 1 + 2.5 * 0
        elif t >= T_FLIP1 + .3:
            path, rate = (AIR_HOSE, .45) if hose_on else (AIR_BOX, .7)
        elif 1.4 < t < 3.0:                     # "you need moving air": a few streaks drift across the rug
            path, rate = poly([(-.9, -.3, .08), (-.3, -.1, .12), (.3, .1, .1)]), .5
        else:
            show(o, 0); continue
        w = 1. if 1.4 < t < 3.0 and not blowing else f
        if w < .05: show(o, 0); continue
        u = (t * rate * (.6 + .4 * w) + ph) % 1.
        if blowing: u = u                       # out the front
        p, d = along(path, u)
        side = Vector((0, dy, dz)) * (1 + 3 * span(u, .55, 1.) * blowing)
        o.location = p + side
        o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d.to_track_quat('X', 'Z')
        fade = ss(u / .08) * ss((1 - u) / .12)
        if hose_on and HEPAP.scale[0] > .5 and False: pass
        show(o, fade * min(w, 1.), (.026 + .02 * fast(t), .0025, .0025))

    # fail 1: the dust on the rug blows everywhere, then settles out of shot
    for i, o in enumerate(DUST):
        r = DUST_REST[i]; tb = T_BLOW + .35 * rnd(i, 23)
        if t < tb: o.location = r; show(o, 1, (.014, .014, .006)); continue
        e = t - tb
        if e > 4.4: show(o, 0); continue
        v = Vector((-.2 - .16 * rnd(i, 24), (rnd(i, 25) - .5) * .5, .1 + .14 * rnd(i, 26)))
        q = r + v * e; q.z = max(.016, r.z + v.z * e - .02 * e * e)
        o.location = q; g = 1 + 1.6 * min(e, 1.2)
        show(o, (1 - span(e, 3.4, 4.4)), (.014 * g, .014 * g, .012 * g))

    # the finest dust: out the back, until the HEPA filter catches it
    for i, o in enumerate(FINE):
        ph = rnd(i, 27)
        if t < at('hepa', 0) + .2 or t > END - .5: show(o, 0); continue
        caught = t > T_HEPA + .3
        u = ((t * .5 + ph) % 1.)
        a = Vector((-.075, (rnd(i, 28) - .5) * .06, Z + (rnd(i, 29) - .5) * .05)); b = Vector((.6, a.y * 3, Z + .06 * (rnd(i, 30) - .5)))
        if caught:
            stop = Vector((.163, (rnd(i, 31) - .5) * .17, Z + (rnd(i, 32) - .5) * .12)); q = a.lerp(stop, min(u * 1.6, 1.))
            o.location = q; show(o, 1, (.0065,) * 3)
        else:
            o.location = a.lerp(b, u); show(o, ss(u / .1) * ss((1 - u) / .15), (.0065,) * 3)

    for i, o in enumerate(CR):
        q, s, vis = crumb_pos(i, t); o.location = q; show(o, s if vis else 0)

    pos, look, lens = plan_camera(PLAN, SHOTS, t)
    d = (pos - look).length
    cam.location = pos + breathe(t, d)
    tgt.location = look; cam.data.lens = lens


render(sc, TL, update)
