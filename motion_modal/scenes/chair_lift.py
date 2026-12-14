"""How It Ticks 3D: how an office chair goes up and down (2026-12-14, second 3D batch). Big object first: an office chair
on five wheels. Then the black tube under the seat turns see-through: a piston splits it into two rooms of squeezed gas (blue
specks), a valve at the top stays shut, the lever presses its pin, gas flows from room to room and the rod lifts the seat;
a stack of books lands on the seat (slow motion) and pushes it down. Units are metres. Script: scripts/ht3d/chair_lift.json"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_common import *  # noqa: F401,F403

sc, TL = setup(); at = timeline_at(TL); FPS = TL.get('fps', 24); END = TL['seconds']
studio(sc, floor=(.2, .21, .23), back=(.04, .05, .07), size=1.6, power=1.5)
sc.view_settings.exposure = -.1

CHROME = brushed('chrome', (.82, .83, .85), .14, .5); BLK = plastic('blk', (.02, .02, .022), .45)
FAB = mat('fabric', (.1, .25, .62), .85, bump=1.2); MESH = mat('mesh', (.03, .03, .035), .7, bump=1.5)
SHROUD = mat('shroud', (.02, .02, .022), .4, coat=.3); SHB = SHROUD.node_tree.nodes['Principled BSDF']; SHROUD.use_backface_culling = False
try: SHROUD.surface_render_method = 'BLENDED'
except Exception: pass
TUBEM = xray('tube', (.7, .8, 1.), .14); GAS = mat('gas', (.2, .6, 1.), .4, emit=4.); GASF = mat('gasflow', (.3, .9, 1.), .4, emit=9.)
BRASS = mat('brass', (.85, .65, .25), .3, 1.); RED = plastic('red', (.75, .06, .03), .3)
BOOKS = [plastic('b%d' % i, c, .55) for i, c in enumerate(((.7, .1, .08), (.08, .35, .2), (.85, .6, .1)))]; PAGES = mat('pages', (.9, .88, .8), .8)

# ---------- the big object: the chair ----------
for k in range(5):                     # five-star base with casters
    a = k * 2 * math.pi / 5 + .3
    leg = box('leg%d' % k, (.17 * math.cos(a), .17 * math.sin(a), .075), (.33, .05, .035), BLK, .012, 1); leg.rotation_euler = (0, math.radians(-4), a)
    cyl('caster%d' % k, (.32 * math.cos(a), .32 * math.sin(a), .03), .028, .035, BLK, rot=(math.radians(90), 0, a), verts=32, bevel=.006)
    cyl('fork%d' % k, (.32 * math.cos(a), .32 * math.sin(a), .065), .01, .03, CHROME, verts=16)
cyl('hubcap', (0, 0, .09), .045, .05, BLK, verts=48, bevel=.01)
ZB, ZT = .1, .36                         # the gas tube (fixed in the base)
cyl('tube', (0, 0, (ZB + ZT) / 2), .026, ZT - ZB, TUBEM, verts=48)
cyl('sleeve', (0, 0, (ZB + ZT) / 2), .034, ZT - ZB, TUBEM, verts=48)
cyl('cap_bot', (0, 0, ZB), .035, .01, CHROME, verts=48)
cyl('cap_top', (0, 0, ZT), .035, .012, CHROME, verts=48)
SH = cyl('shroud', (0, 0, (ZB + ZT) / 2 + .02), .04, ZT - ZB - .02, SHROUD, verts=48)
VALVE = cyl('valve', (0, 0, ZT + .01), .01, .012, BRASS, verts=24)

SEAT = bpy.data.objects.new('seat', None); sc.collection.objects.link(SEAT)
def on_seat(o): o.parent = SEAT; o.matrix_parent_inverse = Matrix(); return o
on_seat(box('cushion', (0, 0, .07), (.5, .48, .08), FAB, .035, 2))
on_seat(box('pan', (0, 0, .02), (.34, .3, .03), BLK, .01, 1))
on_seat(box('mech', (0, 0, -.005), (.16, .14, .04), BLK, .008, 0))
on_seat(box('backpost', (0, .27, .2), (.06, .03, .34), BLK, .01, 1))
on_seat(box('back', (0, .29, .48), (.46, .05, .44), MESH, .05, 2))
for s in (1, -1):
    on_seat(box('armpost%d' % s, (.24 * s, 0, .16), (.03, .05, .2), BLK, .008, 1))
    on_seat(box('armpad%d' % s, (.24 * s, -.02, .27), (.07, .26, .03), BLK, .012, 1))
LP = on_seat(bpy.data.objects.new('lever_pivot', None)); sc.collection.objects.link(LP); LP.location = (.07, -.02, -.01)
lev = box('lever', (.12, 0, 0), (.24, .02, .012), BLK, .004, 0); lev.parent = LP; lev.matrix_parent_inverse = Matrix()
tip = box('levertip', (.24, 0, .005), (.05, .03, .02), RED, .006, 0); tip.parent = LP; tip.matrix_parent_inverse = Matrix()
ROD = cyl('piston_rod', (0, 0, 0), .011, 1., CHROME, verts=32)
PISTON = cyl('piston', (0, 0, 0), .024, .016, BRASS, verts=48, bevel=.002)
PIN = cyl('pin', (0, 0, 0), .003, .05, BRASS, verts=12)

# gas specks: top room, bottom room, and a stream through the valve and down the sleeve
R = [(math.sin(i * 12.9898) * 43758.5453) % 1 for i in range(400)]
SPECKS = [ball('mist%d' % i, GAS, 8, .0028) for i in range(70)]
FLOW = [ball('gasjet%d' % i, GASF, 8, .0032) for i in range(26)]
BSTACK = bpy.data.objects.new('books', None); sc.collection.objects.link(BSTACK)
for i, (m, h) in enumerate(zip(BOOKS, (.05, .04, .06))):
    z0 = sum((.05, .04, .06)[:i]) + h / 2
    b = box('book%d' % i, (.01 * i, -.01 * i, z0), (.3 - .03 * i, .22, h), m, .006, 1); b.parent = BSTACK; b.matrix_parent_inverse = Matrix(); b.rotation_euler = (0, 0, .1 * i - .1)
    p = box('pg%d' % i, (.01 * i + .004, -.01 * i - .004, z0), (.29 - .03 * i, .214, h - .008), PAGES, .002, 0); p.parent = BSTACK; p.matrix_parent_inverse = Matrix(); p.rotation_euler = (0, 0, .1 * i - .1)
cam, tgt = camera(sc, 6.)

# ---------- motion ----------
H0 = .0; RISE = .09; SINK = -.07
T_PULL = at('hook', .1)
def lever(t):
    a = span(t, T_PULL, T_PULL + .4) * (1 - span(t, at('hook', .75), at('hook', .9)))
    a += span(t, at('lever', .25), at('lever', .45)) * (1 - span(t, at('sit', .95), at('loop', .15)))
    return min(a, 1)
T_BOOK = at('sit', .15); K = .2; SLOW = 1.5; T_LAND = T_BOOK + SLOW + .035
def book_t(t):
    if t < T_BOOK: return -1.
    return K * (t - T_BOOK) if t < T_BOOK + SLOW else K * SLOW + (t - T_BOOK - SLOW)
def height(t):
    h = .05 * span(t, T_PULL + .2, at('hook', .75))            # the hook: the chair rises by itself
    h += (RISE - .05) * span(t, at('rise', 0), at('rise', .8))
    h += (SINK - RISE) * span(t, T_LAND, at('sit', 1))
    h -= (h - 0) * span(t, at('loop', .45), END - .2)
    return h
def books_z(t, h):
    e = book_t(t); top = .46 + h + .115
    if e < 0: return None
    z = top + .55 - 4.9 * e * e
    return max(z, top)
def valve_open(t): return lever(t) > .5
def shroud_alpha(t):
    a = span(t, at('tube', .45), at('tube', .8)) * (1 - span(t, at('loop', .3), at('loop', .7)))
    return 1 - .9 * a

C = Vector((0, 0, .35))
def zz(t): return height(t)
SHOTS = {
    'hero': lambda t: (Vector((.95 - .2 * span(t, 0, at('hook', .7)), -1.25 + .25 * span(t, 0, at('hook', .7)), .5)), Vector((0, 0, .38 + zz(t) * .5)), 34),
    'lever': lambda t: (Vector((.55, -.35, .3)), Vector((.25, -.02, .44 + zz(t))), 45),
    'base': orbit(Vector((0, 0, .2)), .75, .12, 200, 260, at('tube', 0), at('tube', .5), 38),
    'tube': dolly((.42, -.5, .3), (.22, -.27, .28), (0, 0, .25), at('tube', .45), at('tube', 1), 42, 50),
    'inside': orbit(Vector((0, 0, .26)), .32, .02, -30, 30, at('inside', 0), at('inside', 1), 50),
    'valve': lambda t: (Vector((.16, -.17, .41)), Vector((0, 0, .37)), 58),
    'pull': lambda t: (Vector((.62, -.5, .5 + zz(t))), Vector((.18, 0, .44 + zz(t))), 40),
    'rise': orbit(Vector((0, 0, .42)), 1.05, .1, -20, 25, at('rise', 0), at('rise', 1), 32),
    'books': lambda t: (Vector((.85, -.95, .6)), Vector((0, 0, .5 + zz(t))), 30),
    'sinktube': lambda t: (Vector((.28, -.3, .26)), Vector((0, 0, .26)), 45),
    'wide': orbit(Vector((0, 0, .4)), 1.2, .15, 50, 20, at('loop', 0), at('loop', .6), 32),
    'start': lambda t: SHOTS['hero'](0),
}
PLAN = [
    (0, 'hero'), (at('hook', .72), 'hero'), (at('hook', .72), 'lever'), (at('hook', 1), 'lever'),
    (at('tube', 0), 'base'), (at('tube', .45), 'base'), (at('tube', .45), 'tube'), (at('tube', 1), 'tube'),
    (at('inside', 0), 'inside'), (at('inside', 1), 'inside'),
    (at('valve', 0), 'valve'), (at('valve', 1), 'valve'),
    (at('lever', 0), 'pull'), (at('lever', 1), 'pull'),
    (at('rise', 0), 'rise'), (at('rise', 1), 'rise'),
    (at('sit', 0), 'books'), (at('sit', .7), 'books'), (at('sit', .7), 'sinktube'), (at('sit', 1), 'sinktube'),
    (at('loop', 0), 'wide'), (at('loop', .6), 'wide'), (END - .15, 'start'), (END + 1, 'start'),
]

def update(t):
    h = height(t); SEAT.location = (0, 0, .46 + h)
    LP.rotation_euler = (0, math.radians(-14) * lever(t), 0)
    pz = .2 + h * 1.4                                       # piston (the rod lifts the seat)
    PISTON.location = (0, 0, pz)
    place_between(ROD, Vector((0, 0, pz)), Vector((0, 0, .46 + h)))
    PIN.location = (0, 0, ZT + .02 - .006 * lever(t))
    SHB.inputs['Alpha'].default_value = shroud_alpha(t); SH.location = (0, 0, (ZB + ZT) / 2 + .02 + h * .3)
    for i, sp in enumerate(SPECKS):                          # gas in two rooms, jiggling (more squeezed = denser)
        top = i % 2 == 0; lo, hi = (pz + .012, ZT - .008) if top else (ZB + .008, pz - .012)
        z = lo + (hi - lo) * ((R[i] + .07 * math.sin(t * (3 + R[i + 100] * 4) + i)) % 1)
        a = R[i + 200] * 6.283 + t * (.5 + R[i]); r = .019 * math.sqrt(R[i + 300])
        sp.location = (r * math.cos(a), r * math.sin(a), z)
    op = valve_open(t)
    for i, f in enumerate(FLOW):                             # the stream through the open valve and down the sleeve
        if not op: f.hide_render = True; continue
        f.hide_render = False; u = ((t * .9) + i / len(FLOW)) % 1
        ang = i * .9; rr = .03
        if u < .2: p = Vector((.012 * (1 - u / .2) + rr * (u / .2) * math.cos(ang), rr * (u / .2) * math.sin(ang), ZT - .005))
        else: p = Vector((rr * math.cos(ang), rr * math.sin(ang), ZT - .005 - (u - .2) / .8 * (ZT - ZB - .01)))
        f.location = p
    bz = books_z(t, h)
    if bz is None: BSTACK.location = (0, -.02, -5)
    else: BSTACK.location = (0, -.02, bz)
    if t > at('loop', .4): BSTACK.location = (0, -.02, bz + 3 * span(t, at('loop', .4), at('loop', .7)) if bz else -5)
    pos, look, lens = plan_camera(PLAN, SHOTS, t)
    d = (pos - look).length; landed = T_BOOK + .45 < t < T_BOOK + .75 + SLOW
    cam.location = pos + breathe(t, d) + shake(t, .006 * d) * (abs(t - T_LAND - .1) < .15)
    tgt.location = look; cam.data.lens = lens

render(sc, TL, update)
