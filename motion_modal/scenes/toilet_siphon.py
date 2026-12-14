"""How It Ticks 3D: why a toilet flush pulls everything away (2026-12-14, second 3D batch). Big object first: a white toilet
whose bowl swirls empty in the first seconds. Then the china turns see-through: the handle lifts the flap, the tank dumps into
the bowl, the water climbs the bent pipe until the bend is full (the siphon starts), the falling water drags the bowl empty
(slow motion), air gurgles in and breaks it, and the float valve refills the tank. Units are metres. Script: scripts/ht3d/toilet_siphon.json"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_common import *  # noqa: F401,F403

sc, TL = setup(); at = timeline_at(TL); FPS = TL.get('fps', 24); END = TL['seconds']
studio(sc, floor=(.55, .56, .58), back=(.18, .22, .26), size=1.6, power=1.1)
sc.view_settings.exposure = -.3

CHINA = mat('china', (.93, .94, .95), .12, coat=.8); CB = CHINA.node_tree.nodes['Principled BSDF']; CHINA.use_backface_culling = False
try: CHINA.surface_render_method = 'BLENDED'
except Exception: pass
WATER = mat('water', (.12, .45, .95), .08, coat=.5, emit=.5, alpha=.82); WATER.use_backface_culling = False
try: WATER.surface_render_method = 'BLENDED'
except Exception: pass
CHROME = brushed('chrome', (.85, .86, .88), .12); RUB = plastic('rubber', (.08, .08, .09), .6); RED = plastic('red', (.8, .1, .05), .3)
FLOAT = plastic('float', (.95, .55, .1), .4); BUB = mat('bubble', (.85, .95, 1.), .05, alpha=.5, emit=1.5); TILE = mat('tile', (.8, .82, .85), .3, coat=.3)
SWIRL = mat('swirl', (.15, .5, 1.), .1, emit=.6, alpha=.85); sw = SWIRL.node_tree
wv = sw.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'RINGS'; wv.inputs['Scale'].default_value = 3; wv.inputs['Distortion'].default_value = 6
mx = sw.nodes.new('ShaderNodeMixRGB'); mx.inputs['Color1'].default_value = (.1, .4, .95, 1); mx.inputs['Color2'].default_value = (.75, .9, 1, 1)
sw.links.new(wv.outputs['Fac'], mx.inputs['Fac']); sw.links.new(mx.outputs['Color'], sw.nodes['Principled BSDF'].inputs['Base Color'])

# ---------- the big object: the toilet (front at -y, tank at +y) ----------
box('wall', (0, .42, .8), (1.6, .04, 1.6), TILE, .005, 0)
BOWL = prim('cone', 'bowl', (0, -.05, .33), (1, 1.25, 1), CHINA, radius1=.12, radius2=.2, depth=.16, vertices=64, end_fill_type='NOTHING')
prim('torus', 'rim', (0, -.05, .41), (1, 1.25, 1), CHINA, major_radius=.2, minor_radius=.016, major_segments=64)
cone('foot', (0, .05, .12), .16, .12, .24, CHINA, verts=48).scale = (1, 1.4, 1)
SEATM = plastic('seat', (.95, .95, .96), .3)
SEAT = prim('torus', 'seat', (0, -.05, .432), (1, 1.25, 1), SEATM, major_radius=.17, minor_radius=.028, major_segments=64)
LID = cyl('lid_up', (0, .14, .66), .2, .02, SEATM, rot=(math.radians(80), 0, 0), verts=64); LID.scale = (1, 1.25, 1)
TANK = box('tank', (0, .27, .68), (.46, .2, .36), CHINA, .02, 1)
box('lid', (0, .27, .875), (.48, .22, .03), CHINA, .012, 1)
HP = bpy.data.objects.new('handle_pivot', None); sc.collection.objects.link(HP); HP.location = (-.17, .165, .8)
h = box('handle', (-.03, -.012, 0), (.07, .012, .02), CHROME, .006, 0); h.parent = HP; h.matrix_parent_inverse = Matrix()
arm = box('lifter', (.08, .02, 0), (.16, .006, .008), CHROME, .002, 0); arm.parent = HP; arm.matrix_parent_inverse = Matrix()
# tank inside
TW = box('tankwater', (0, .27, .6), (.42, .16, .2), WATER, .004, 0)
FP = bpy.data.objects.new('flap_pivot', None); sc.collection.objects.link(FP); FP.location = (0, .33, .53)
fl = cyl('flap', (0, -.05, 0), .045, .012, RUB, verts=32); fl.parent = FP; fl.matrix_parent_inverse = Matrix()
cyl('drainseat', (0, .28, .515), .05, .012, CHROME, verts=32)
cyl('overflow', (.08, .33, .65), .015, .24, CHROME, verts=16)
cyl('fillvalve', (-.15, .3, .64), .015, .22, plastic('gray', (.5, .5, .52), .4), verts=16)
FLT = cyl('floatcup', (-.15, .3, .6), .03, .05, FLOAT, verts=24)
CHAIN = cyl('lift_wire', (0, 0, 0), .002, 1, CHROME, verts=6)
# bowl water, the bent pipe (trapway) and the water in it
BW = cyl('bowlwater', (0, -.06, .3), .15, .006, SWIRL, verts=64); BW.scale = (1, 1.25, 1)
PATH = [(0, -.06, .2), (0, -.02, .16), (0, .05, .17), (0, .1, .26), (0, .13, .33), (0, .17, .35), (0, .21, .32), (0, .23, .22), (0, .23, .1), (0, .23, -.02)]
tube('pipe', PATH, .042, CHINA)
TRAP = tube('trapwater', PATH, .034, WATER, .45)
TRAP.data.bevel_mode = 'ROUND'
BUBBLES = [ball('bub%d' % i, BUB, 10, .008 + .006 * ((i * .37) % 1)) for i in range(18)]
DROPS = [ball('drop%d' % i, WATER, 8, .006) for i in range(30)]
cam, tgt = camera(sc, 7.)

# ---------- one flush as a function of "flush time" u (s) ----------
def lin(u, a, b): return max(0., min(1., (u - a) / (b - a)))
def state(u):
    if u < 0: return dict(flap=0, tank=1, bowl=0, trap_end=.45, trap_start=0, swirl=0, refill=1)
    flap = lin(u, 0, .25) * (1 - lin(u, 2.2, 2.6))
    tank = 1 - lin(u, .1, 2.2) + lin(u, 3.4, 8.)
    bowl = lin(u, .25, 1.0) - 1.6 * lin(u, 1.45, 2.8) + .6 * lin(u, 3.4, 6.)
    trap_end = .45 + .55 * lin(u, .6, 1.45) - .55 * lin(u, 3.4, 6.)
    trap_start = .95 * lin(u, 1.45, 2.8) * (1 - lin(u, 3.0, 3.4))
    return dict(flap=flap, tank=min(tank, 1), bowl=bowl, trap_end=trap_end, trap_start=trap_start, swirl=lin(u, 1.3, 2.9) * (1 - lin(u, 2.9, 3.4)), refill=lin(u, 3.4, 8.))
T_H = at('hook', .18)
def flush_u(t):
    if t < at('handle', .2):                           # the hook: one fast, real-time flush
        return t - T_H
    pts = [(at('handle', .2), 0.), (at('handle', 1), .6), (at('bend', 1), 1.0), (at('secret', 1), 1.45),
           (at('siphon', 1), 2.8), (at('gulp', 1), 3.4), (END - .3, 9.)]
    for (a, ua), (b, ub) in zip(pts, pts[1:]):
        if t <= b: return ua + (ub - ua) * max(0., min(1., (t - a) / (b - a)))
    return 9.
def china_alpha(t):
    a = span(t, at('tank', .1), at('tank', .5)) * (1 - span(t, at('loop', .55), END - .4))
    return 1 - .87 * a

SHOTS = {
    'hero': lambda t: (Vector((.55 - .15 * span(t, 0, 1.2), -1.05 + .3 * span(t, 0, 1.2), .95)), Vector((-.05, .05, .55)), 30),
    'swirl': lambda t: (Vector((0, -.55, .85)), Vector((0, -.06, .33)), 34),
    'tank': orbit(Vector((0, .1, .55)), 1.3, .35, -50, 30, at('tank', 0), at('tank', 1), 30),
    'handle': dolly((-.45, -.35, 1.0), (-.32, -.12, .9), (-.05, .26, .66), at('handle', 0), at('handle', 1), 32, 38),
    'side': dolly((1.25, .05, .45), (1.1, .05, .4), (0, .08, .3), at('bend', 0), at('bend', 1), 34),
    'bend': dolly((.9, .1, .4), (.55, .15, .32), (0, .15, .3), at('secret', 0), at('secret', 1), 36, 42),
    'siphon': orbit(Vector((0, .1, .27)), 1.0, .2, 80, 110, at('siphon', 0), at('siphon', 1), 32),
    'gulp': lambda t: (Vector((.45, .3, .45)), Vector((0, .2, .3)), 40),
    'refill': orbit(Vector((0, .2, .62)), 1.0, .3, 60, 10, at('loop', 0), at('loop', .55), 32),
    'start': lambda t: SHOTS['hero'](0),
}
PLAN = [
    (0, 'hero'), (1.25, 'hero'), (1.25, 'swirl'), (at('hook', 1), 'swirl'),
    (at('tank', 0), 'tank'), (at('tank', 1), 'tank'),
    (at('handle', 0), 'handle'), (at('handle', 1), 'handle'),
    (at('bend', 0), 'side'), (at('bend', 1), 'side'),
    (at('secret', 0), 'bend'), (at('secret', 1), 'bend'),
    (at('siphon', 0), 'siphon'), (at('siphon', 1), 'siphon'),
    (at('gulp', 0), 'gulp'), (at('gulp', 1), 'gulp'),
    (at('loop', 0), 'refill'), (at('loop', .55), 'refill'), (END - .15, 'start'), (END + 1, 'start'),
]

def update(t):
    u = flush_u(t); s = state(u)
    FP.rotation_euler = (math.radians(-70) * s['flap'], 0, 0)
    HP.rotation_euler = (0, math.radians(-25) * s['flap'], 0)
    lv = .52 + .2 * s['tank']; TW.scale = (1, 1, max(s['tank'], .02)); TW.location = (0, .27, .52 + .1 * max(s['tank'], .02))
    FLT.location = (-.15, .3, max(lv - .02, .55))
    place_between(CHAIN, Vector((0, .3, .54 + .05 * s['flap'])), Vector((-.17 + .16 * math.cos(math.radians(25) * s['flap']), .185, .8 + .16 * math.sin(math.radians(25) * s['flap']))))
    bz = .33 + .045 * s['bowl']; BW.location = (0, -.06, bz); BW.hide_render = s['bowl'] < -.95
    BW.scale = (1 - .45 * max(-s['bowl'], 0), 1.25 * (1 - .45 * max(-s['bowl'], 0)), 1)
    BW.rotation_euler = (0, 0, -u * 4 * s['swirl'] - t * .3)
    TRAP.data.bevel_factor_end = max(min(s['trap_end'], 1), .02); TRAP.data.bevel_factor_start = min(s['trap_start'], s['trap_end'] - .02)
    CB.inputs['Alpha'].default_value = china_alpha(t)
    gul = 2.7 < u < 3.5
    for i, b in enumerate(BUBBLES):
        if not gul: b.hide_render = True; continue
        b.hide_render = False; f = ((u - 2.7) * 1.6 + i / len(BUBBLES)) % 1; k = 2 + int(f * 5)
        p0, p1 = Vector(PATH[min(k, 9)]), Vector(PATH[min(k + 1, 9)]); b.location = p0.lerp(p1, (f * 5) % 1) + Vector((.015 * math.sin(i), .01 * math.cos(i * 1.7), 0))
    pour = .1 < u < 2.4
    for i, d in enumerate(DROPS):                         # water pouring from under the rim
        if not pour: d.hide_render = True; continue
        d.hide_render = False; a = i * 2.39996; f = ((u * 1.8) + i / len(DROPS)) % 1
        d.location = (.16 * math.cos(a) * (1 - .3 * f), -.05 + .2 * math.sin(a) * (1 - .3 * f), .4 - .09 * f)
    pos, look, lens = plan_camera(PLAN, SHOTS, t)
    d = (pos - look).length
    cam.location = pos + breathe(t, d); tgt.location = look; cam.data.lens = lens

render(sc, TL, update)
