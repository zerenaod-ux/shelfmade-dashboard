"""How It Ticks 3D: how a toaster knows when to pop (2026-12-14, second 3D batch). Big object first: a chrome toaster with
two slices on a warm studio counter. Then the shell turns see-through: the carriage rides down, a hook grabs the latch, the
wires glow, a two-metal strip bends with the heat, knocks the latch free, and the stretched spring throws the toast up
(slow motion). Units are metres. Script: scripts/ht3d/toaster.json"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_common import *  # noqa: F401,F403

sc, TL = setup(); at = timeline_at(TL); FPS = TL.get('fps', 24); END = TL['seconds']
studio(sc, floor=(.32, .2, .12), back=(.05, .045, .05), size=.9, power=1.)
sc.view_settings.exposure = -.2

CHROME = brushed('chrome', (.8, .81, .83), .16, .5)
SHELL = brushed('shell', (.8, .81, .83), .16, .5); SB = SHELL.node_tree.nodes['Principled BSDF']; SHELL.use_backface_culling = False
try: SHELL.surface_render_method = 'BLENDED'
except Exception: pass
BLACK = plastic('black', (.02, .02, .022), .4); RED = plastic('red', (.7, .05, .03), .3)
MICA = mat('mica', (.55, .45, .32), .4, alpha=.22); STEEL = brushed('steel', (.55, .56, .58), .3)
COPPER = mat('copper', (.85, .45, .25), .3, 1.); BRASS = mat('brass', (.8, .62, .25), .3, 1.)
WIRE = mat('wire', (.25, .24, .23), .4, .8); WB = WIRE.node_tree.nodes['Principled BSDF']
WB.inputs['Emission Color'].default_value = (1., .32, .05, 1)
BREAD = mat('bread', (.86, .7, .48), .75, bump=.9); BB = BREAD.node_tree.nodes['Principled BSDF']
CRUST = mat('crust', (.6, .38, .18), .6, bump=.5); CB = CRUST.node_tree.nodes['Principled BSDF']

# ---------- the big object: the toaster ----------
W, D, HB, Z0 = .30, .17, .195, .015
for x in (-.12, .12):
    for y in (-.06, .06): cyl('foot%.2f%.2f' % (x, y), (x, y, Z0 / 2), .012, Z0, BLACK, verts=16)
BODY = box('body', (0, 0, Z0 + HB / 2), (W, D, HB), SHELL, .03, 2)
for y in (-.036, .036):
    box('slot%.3f' % y, (0, y, Z0 + HB - .001), (.24, .022, .006), BLACK, .004, 0)
box('trimL', (-W / 2 + .004, 0, Z0 + .012), (.01, D - .01, .02), BLACK, .004, 0)
box('trimR', (W / 2 - .004, 0, Z0 + .012), (.01, D - .01, .02), BLACK, .004, 0)
box('leverslot', (W / 2 + .001, 0, Z0 + .12), (.004, .012, .11), BLACK, .002, 0)
DIAL = cyl('dial', (W / 2 + .006, .045, Z0 + .05), .016, .012, BLACK, rot=(0, math.radians(90), 0), verts=32, bevel=.002)
box('dialmark', (W / 2 + .013, .045, Z0 + .062), (.002, .003, .01), RED, 0, 0)
cyl('cord', (-W / 2 - .05, .05, .006), .004, .1, BLACK, rot=(0, math.radians(90), 0), verts=12)

# heating walls: mica cards with zigzag wire on each face
for y in (-.072, 0, .072):
    box('mica%.3f' % y, (0, y, Z0 + .1), (.23, .003, .13), MICA, 0, 0)
    for s in (-1, 1):
        pts = []
        for k in range(15):
            x = -.105 + k * .015
            pts += [(x, y + s * .0035, Z0 + .04), (x, y + s * .0035, Z0 + .16)] if k % 2 == 0 else [(x, y + s * .0035, Z0 + .16), (x, y + s * .0035, Z0 + .04)]
        tube('wire%.3f%d' % (y, s), pts, .0011, WIRE)

# carriage (rides on a rod at the right end) with two slices in wire cages
CAR = bpy.data.objects.new('carriage', None); sc.collection.objects.link(CAR)
def on_car(o): o.parent = CAR; o.matrix_parent_inverse = Matrix(); return o
on_car(box('carbar', (0, 0, 0), (.24, .12, .006), STEEL, .002, 0))
on_car(box('cararm', (.13, 0, .01), (.03, .03, .02), STEEL, .002, 0))
on_car(box('leverstem', (.155, 0, .01), (.03, .008, .008), STEEL, .002, 0))
LEVER = on_car(box('leverknob', (.185, 0, .012), (.035, .04, .022), BLACK, .008, 1))
HOOK = on_car(box('hook', (.128, -.02, .03), (.008, .006, .03), BRASS, .002, 0))
SLICES, CRUSTS = [], []
for y in (-.036, .036):
    for s in (-1, 1): on_car(box('cage%.3f%d' % (y, s), (0, y + s * .011, .065), (.2, .002, .11), STEEL, 0, 0))
    sl = on_car(box('slice%.3f' % y, (0, y, .066), (.11, .012, .12), BREAD, .012, 1)); SLICES.append(sl)
cyl('rod', (.13, 0, Z0 + .1), .003, .17, STEEL, verts=12)

# the latch, the two-metal strip and the spring (right end, inside)
LP = bpy.data.objects.new('latch_pivot', None); sc.collection.objects.link(LP); LP.location = (.128, -.035, Z0 + .07)
LATCH = box('latch', (0, 0, .02), (.006, .006, .04), BRASS, .002, 0); LATCH.parent = LP; LATCH.matrix_parent_inverse = Matrix()
BP = bpy.data.objects.new('bimetal_pivot', None); sc.collection.objects.link(BP); BP.location = (.14, -.05, Z0 + .03)
for i, (m, dx) in enumerate(((COPPER, -.0016), (STEEL, .0016))):
    o = box('bimetal%d' % i, (dx, 0, .04), (.003, .014, .08), m, .001, 0); o.parent = BP; o.matrix_parent_inverse = Matrix()
SP = bpy.data.objects.new('spring_top', None); sc.collection.objects.link(SP); SP.location = (.128, .03, Z0 + .185)
pts = [(.007 * math.cos(a * .4), .007 * math.sin(a * .4), -a * .03 / 150) for a in range(151)]
SPRING = tube('spring', pts, .0011, STEEL); SPRING.parent = SP; SPRING.matrix_parent_inverse = Matrix()

GLOW = []
for y in (-.036, .036):
    bpy.ops.object.light_add(type='POINT', location=(0, y, Z0 + .1)); L = bpy.context.object; L.data.color = (1., .4, .1)
    L.data.shadow_soft_size = .05; GLOW.append(L)
CRUMBS = [ball('crumb%d' % i, CRUST, 6, .0025) for i in range(10)]
cam, tgt = camera(sc, 7.)

# ---------- timing ----------
T_DOWN0, T_DOWN1 = at('hook', .22), at('hook', .36)
T_HEAT0 = at('hook', .95)
T_REL = at('release', .55)
T_POP = T_REL + .12
K = .18; SLOW = 1.7                     # slow motion: the flight runs at 18% speed for 1.7 s of screen time
CZ_UP, CZ_DN = Z0 + .085, Z0 + .03
def flight(t):                          # seconds of real flight since the pop (slowed)
    if t < T_POP: return -1.
    return K * (t - T_POP) if t < T_POP + SLOW else K * SLOW + (t - T_POP - SLOW)
G, V0 = 9.8, 1.55
def carz(t):
    if t < T_DOWN0: return CZ_UP
    if t < T_REL: return CZ_UP + (CZ_DN - CZ_UP) * span(t, T_DOWN0, T_DOWN1)
    e = flight(t)
    return CZ_DN + (CZ_UP - CZ_DN) * min(1., max(e, 0) / .035)
def toast_lift(t):                      # the slices fly on above the carriage, then land back
    e = flight(t)
    if e <= .035: return 0.
    u = e - .035; h = V0 * u - .5 * G * u * u
    return max(h, 0.)
def heat(t):
    if t < T_HEAT0 or t >= T_REL + .05: return 0.
    return span(t, T_HEAT0, at('heat', .3))
def brown(t): return span(t, at('heat', .1), T_REL)
def bend(t):
    if t < T_HEAT0: return 0.
    if t < T_REL: return span(t, at('secret', 0), T_REL) ** 1.4
    return 1 - span(t, T_REL + 1, END)
def latch_ang(t):
    if T_REL - .2 <= t < T_POP + 1.5: return math.radians(35) * span(t, T_REL - .2, T_REL)
    return math.radians(35) * (1 - span(t, T_POP + 1.5, T_POP + 2.5)) * (t >= T_POP + 1.5)
def shell_alpha(t):
    a = span(t, at('inside', .05), at('inside', .5)) * (1 - span(t, at('pop', .0), at('pop', .25)))
    a += span(t, at('pop', .78), at('loop', .2)) * (1 - span(t, at('loop', .7), END - .4))
    return 1 - .86 * min(a, 1)

C = Vector((0, 0, Z0 + .1)); RX = Vector((.128, -.03, Z0 + .07))
def carzv(t): return Vector((0, 0, carz(t)))
SHOTS = {
    'hero': lambda t: (Vector((.5 - .22 * span(t, 0, at('hook', .2)), -.42 + .14 * span(t, 0, at('hook', .2)), .17)), Vector((.17, 0, Z0 + .1)), 42),
    'lever': dolly((.15, -.6, .26), (.05, -.48, .22), C, at('hook', .45), at('hook', 1), 34),
    'orbit': orbit(C, .5, .16, -35, 40, at('inside', 0), at('inside', 1), 38),
    'down': dolly((.3, -.32, .3), (.22, -.22, .2), (0, 0, Z0 + .09), at('lever', 0), at('lever', .6), 45, 55),
    'hook': lambda t: (Vector((.3, -.24, .13)), Vector((.128, -.03, carz(t) + .03)), 50),
    'wires': dolly((-.1, -.42, .42), (-.02, -.3, .34), (0, 0, Z0 + .12), at('heat', 0), at('heat', .5), 40, 48),
    'glow': orbit(Vector((0, 0, Z0 + .11)), .4, .05, -60, -20, at('heat', .5), at('heat', 1), 42),
    'strip': dolly((.42, -.3, .12), (.32, -.22, .1), (.14, -.05, Z0 + .07), at('secret', 0), at('secret', 1), 45, 55),
    'latch': lambda t: (Vector((.34, -.25, .11)), Vector((.13, -.04, Z0 + .075)), 50),
    'pop': lambda t: (Vector((.3, -.5, .07)), Vector((0, 0, .21 + .6 * min(toast_lift(t), .13))), 30),
    'wide': orbit(C, .55, .2, 30, -10, at('loop', 0), at('loop', .7), 36),
    'start': lambda t: SHOTS['hero'](0),
}
PLAN = [
    (0, 'hero'), (at('hook', .62), 'hero'), (at('hook', .62), 'lever'), (at('hook', 1), 'lever'),
    (at('inside', 0), 'orbit'), (at('inside', 1), 'orbit'),
    (at('lever', 0), 'down'), (at('lever', .55), 'down'), (at('lever', .55), 'hook'), (at('lever', 1), 'hook'),
    (at('heat', 0), 'wires'), (at('heat', .5), 'wires'), (at('heat', .5), 'glow'), (at('heat', 1), 'glow'),
    (at('secret', 0), 'strip'), (at('secret', 1), 'strip'),
    (at('release', 0), 'latch'), (T_REL + .05, 'latch'), (T_REL + .05, 'pop'), (at('pop', 1), 'pop'),
    (at('loop', 0), 'wide'), (at('loop', .62), 'wide'), (END - .15, 'start'), (END + 1, 'start'),
]

def update(t):
    cz = carz(t); CAR.location = (0, 0, cz)
    lift = toast_lift(t)
    for i, sl in enumerate(SLICES):
        sl.location = (0, (-.036, .036)[i], .066 + lift); sl.rotation_euler = (0, math.radians(8) * math.sin(lift * 40) * (lift > 0) * (1 - 2 * i), 0)
    b = brown(t)
    BB.inputs['Base Color'].default_value = (.86 - .38 * b, .7 - .42 * b, .48 - .36 * b, 1)
    h = heat(t); WB.inputs['Emission Strength'].default_value = 7 * h
    for L in GLOW: L.data.energy = 6 * h
    SB.inputs['Alpha'].default_value = shell_alpha(t)
    BP.rotation_euler = (0, math.radians(-28) * bend(t), 0)
    LP.rotation_euler = (math.radians(0), 0, latch_ang(t))
    SP.scale = (1, 1, max((Z0 + .185 - .005) - (cz + .01), .02) / .03)
    DIAL.rotation_euler = (math.radians(-110 * span(t, 0, at('hook', .6))), math.radians(90), 0)
    for i, cr in enumerate(CRUMBS):
        e = flight(t); sd = math.sin(i * 12.99) * 437.5; r = sd - math.floor(sd)
        if e <= 0 or e > .6: cr.hide_render = True; continue
        cr.hide_render = False; cr.location = (-.05 + .1 * r, (-.036, .036)[i % 2] + .02 * (r - .5), Z0 + .2 + (1.2 + r) * e - 4.9 * e * e)
    pos, look, lens = plan_camera(PLAN, SHOTS, t)
    d = (pos - look).length
    cam.location = pos + breathe(t, d) + shake(t, .004 * d, 1.) * (T_POP <= t < T_POP + .25)
    tgt.location = look; cam.data.lens = lens

render(sc, TL, update)
