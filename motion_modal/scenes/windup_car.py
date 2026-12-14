"""How It Ticks 3D: the wind-up toy car (2026-12-14). Big object first (a red tin car racing across a wooden playroom
floor past toy blocks), then the micro secret: the body turns see-through to show the coiled steel spring, the click
catch on the toothed ratchet, and the gear train from a big gear down to the small one on the rear axle.
Units are centimetres (the car is about 12 long). Script: scripts/ht3d/windup_car.json"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_common import *  # noqa: F401,F403
import bmesh

sc, TL = setup(); at = timeline_at(TL); FPS = TL.get('fps', 24); END = TL['seconds']
sky(sc, .12, 25, 120); sc.view_settings.exposure = -.6

# ---------- materials (metal is brushed: roughness .3, never mirror glass) ----------
FLOOR = mat('floor', (.36, .2, .1), .4, coat=.25)
fn = FLOOR.node_tree; fw = fn.nodes.new('ShaderNodeTexWave'); fw.wave_type = 'BANDS'; fw.inputs['Scale'].default_value = .02
fw.inputs['Distortion'].default_value = 8; fw.inputs['Detail'].default_value = 4
fr = fn.nodes.new('ShaderNodeValToRGB'); fr.color_ramp.elements[0].color = (.2, .1, .045, 1); fr.color_ramp.elements[1].color = (.46, .27, .13, 1)
fn.links.new(fw.outputs['Fac'], fr.inputs['Fac']); fn.links.new(fr.outputs['Color'], fn.nodes['Principled BSDF'].inputs['Base Color'])
RUG = mat('rug', (.12, .25, .45), .95, bump=.6)
PAINT = mat('paint', (.75, .05, .03), .25, coat=1.)
pb = PAINT.node_tree.nodes['Principled BSDF']; PAINT.blend_method = 'BLEND'
CHROME = mat('chrome', (.9, .9, .92), .28, 1.); STEEL = mat('steel', (.62, .63, .66), .35, 1.); BRASS = mat('brass', (.88, .6, .24), .3, 1.)
SPRING = mat('spring', (.25, .27, .32), .3, 1.)  # blued spring steel
RUBBER = mat('rubber', (.02, .02, .02), .7); GLASSD = mat('window', (.05, .07, .1), .05, coat=1.); GLASSD.blend_method = 'BLEND'; gb = GLASSD.node_tree.nodes['Principled BSDF']
LAMP = mat('lamp', (1., .9, .6), .2, emit=2.)
BLOCKS = [mat('blockr', (.8, .12, .06), .5, coat=.4), mat('blocky', (.95, .7, .08), .5, coat=.4), mat('blockb', (.1, .3, .8), .5, coat=.4),
          mat('blockg', (.12, .6, .2), .5, coat=.4)]
SOFA = mat('sofa', (.32, .36, .3), .9, bump=.4); WALL = mat('wall', (.85, .8, .7), .9)
LEVER = mat('pawl', (.95, .25, .05), .35, coat=.5)


def gear(name, r, teeth, thick, m, depth=.12):
    """A real toothed gear (one mesh). Axis = local z. Pitch radius r; teeth stick out by depth."""
    me = bpy.data.meshes.new(name); bm_ = bmesh.new(); pts = []
    for i in range(teeth):
        a = i * 2 * math.pi / teeth; s = 2 * math.pi / teeth
        for frac, rr in ((0, r - depth), (.18, r + depth), (.5, r + depth), (.68, r - depth)):
            pts.append((rr * math.cos(a + frac * s), rr * math.sin(a + frac * s)))
    bot = [bm_.verts.new((x, y, -thick / 2)) for x, y in pts]; top = [bm_.verts.new((x, y, thick / 2)) for x, y in pts]
    bm_.faces.new(bot[::-1]); bm_.faces.new(top)
    for i in range(len(pts)):
        j = (i + 1) % len(pts); bm_.faces.new((bot[i], bot[j], top[j], top[i]))
    bm_.to_mesh(me); bm_.free(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.data.materials.append(m)
    o.rotation_mode = 'ZYX'; return o


# ---------- the room: wooden floor, a rug, toy blocks, a sofa, a wall with warm window light ----------
prim('plane', 'floor', (0, 0, 0), (1500, 1500, 1), FLOOR)
box('rug', (420, 115, .25), (260, 180, .5), RUG, .2, 0)
box('wall', (300, 160, 120), (1500, 4, 240), WALL, 0, 0)
box('sofa', (250, 110, 22), (220, 70, 44), SOFA, 6, 2); box('sofaback', (250, 140, 55), (220, 14, 60), SOFA, 5, 2)
import random
random.seed(7)
for i in range(22):  # toy blocks scattered along the car's path (they slide past and show the speed)
    x = -120 + i * 34 + random.uniform(-8, 8); y = random.uniform(13, 40) if i % 4 else -random.uniform(42, 58); s = random.uniform(3.5, 5.5)
    box('block%d' % i, (x, y, s / 2), (s, s, s), BLOCKS[i % 4], .35, 1, rot=(0, 0, random.uniform(0, 1.5)))
    if i % 3 == 0: box('blocktop%d' % i, (x + 1, y, s + s * .45), (s * .9, s * .9, s * .9), BLOCKS[(i + 1) % 4], .3, 1, rot=(0, 0, random.uniform(0, 1.5)))
bb = ball('toyball', mat('toyball', (.9, .15, .4), .35, coat=.6), 48, 6); bb.location = (180, 48, 6)

# ---------- the car (local frame: x forward, y left, z up; origin on the floor under its middle) ----------
CAR = bpy.data.objects.new('car', None); sc.collection.objects.link(CAR)
def part(o): o.parent = CAR; o.matrix_parent_inverse = Matrix(); return o
RW = 1.3                                  # wheel radius
A = Vector((1.0, 0, 2.7)); C = Vector((-3.3, 0, RW))   # spring arbor, rear axle
B = A + (C - A) * (2.1 / (C - A).length)                 # middle axle: G1 (1.6) meshes P2 (.5); G2 (1.5) meshes P3 (.5)
body = part(box('body', (0, 0, 2.05), (12.0, 5.6, 2.9), PAINT, .9, 2))
cabin = part(box('cabin', (-.6, 0, 4.1), (5.8, 4.9, 1.9), PAINT, .8, 2))
for sx in (1, -1):
    part(box('win%d' % sx, (-.6, sx * 2.5, 4.15), (4.6, .1, 1.3), GLASSD, .25, 1))
part(box('windshield', (2.25, 0, 4.15), (.12, 4.3, 1.3), GLASSD, .25, 1))
for sx in (1, -1):
    part(box('bumper%d' % sx, (sx * 6.05, 0, 1.2), (.4, 5.8, .55), CHROME, .2, 1))
    for sy in (1, -1):
        if sx > 0: part(cyl('lamp%d' % sy, (6.0, sy * 1.8, 2.3), .45, .2, LAMP, (0, math.radians(90), 0)))
WHEELS = []
for wx in (3.3, -3.3):
    for sy in (1, -1):
        w = bpy.data.objects.new('wheel', None); sc.collection.objects.link(w); part(w); w.location = (wx, sy * 2.75, RW); w.rotation_mode = 'XYZ'
        t = prim('torus', 'tire', (0, 0, 0), (1, 1, 1), RUBBER, (math.radians(90), 0, 0), major_radius=RW - .35, minor_radius=.36, major_segments=64, minor_segments=24)
        t.parent = w; h = cyl('hub', (0, 0, 0), .75, .5, CHROME, (math.radians(90), 0, 0)); h.parent = w
        for k in range(5):
            a = k * 2 * math.pi / 5; nut = cyl('nut', (.4 * math.cos(a), sy * .3, .4 * math.sin(a)), .09, .12, STEEL, (math.radians(90), 0, 0)); nut.parent = w
        WHEELS.append(w)
part(box('chassis', (0, 0, .62), (11.0, 5.0, .14), STEEL, .05, 0))
for p, y in ((A, 0), (B, 0), (C, 0)):
    part(cyl('axle', (p.x, 0, p.z), .1, 6.0, CHROME, (math.radians(90), 0, 0)))
part(box('frameL', (-1.1, 1.75, 2.0), (8.0, .12, 2.6), STEEL, .05, 0));
# spring drum (open toward the camera, the -y side) with the spiral inside, the ratchet behind it
part(cyl('drumback', (A.x, -.35, A.z), 1.5, .1, STEEL, (math.radians(90), 0, 0), 64))
drum = part(prim('torus', 'drumrim', (A.x, -.75, A.z), (1, 1, .55), STEEL, (math.radians(90), 0, 0), major_radius=1.5, minor_radius=.08, major_segments=96, minor_segments=12))
NS = 420
cv = bpy.data.curves.new('spiral', 'CURVE'); cv.dimensions = '3D'; cv.bevel_depth = .045; cv.bevel_resolution = 2
sp = cv.splines.new('POLY'); sp.points.add(NS - 1)
SPIRAL = bpy.data.objects.new('spiral', cv); sc.collection.objects.link(SPIRAL); SPIRAL.data.materials.append(SPRING); part(SPIRAL)
SPIRAL.scale = (1, 1, 1)
def set_spiral(s, ang):
    """s: 1 = wound tight (coils hug the arbor), 0 = run down (coils spread to the drum wall). ang: arbor angle."""
    turns = 5.5 + 2.5 * s; r0 = .28; r1 = 1.38 - .55 * s
    for i in range(NS):
        u = i / (NS - 1); phi = u * turns * 2 * math.pi + ang * (1 - u)
        r = r0 + (r1 - r0) * (u ** (1 - .45 * s))
        sp.points[i].co = (A.x + r * math.cos(phi), -.62, A.z + r * math.sin(phi), 1)
ARBOR = part(cyl('arbor', (A.x, -.6, A.z), .28, .4, BRASS, (math.radians(90), 0, 0)))
RATCHET = part(gear('ratchet', 1.72, 24, .14, BRASS, .1)); RATCHET.location = (A.x, -.22, A.z)
G1 = part(gear('G1', 1.6, 32, .16, BRASS)); G1.location = (A.x, .4, A.z)
P2 = part(gear('P2', .5, 10, .3, STEEL)); P2.location = (B.x, .4, B.z)
G2 = part(gear('G2', 1.5, 30, .16, BRASS)); G2.location = (B.x, .95, B.z)
P3 = part(gear('P3', .5, 10, .3, STEEL)); P3.location = (C.x, .95, C.z)
# the click catch (pawl) resting on the ratchet teeth at the top
PAWL = bpy.data.objects.new('pawlpivot', None); sc.collection.objects.link(PAWL); part(PAWL); PAWL.location = (A.x - 1.9, -.22, A.z + 1.95)
pw = box('pawl', (0, 0, 0), (1.5, .12, .22), LEVER, .04, 0); pw.parent = PAWL; pw.location = (.72, 0, 0); PAWL.rotation_mode = 'XYZ'
part(cyl('pawlpin', (A.x - 1.9, -.3, A.z + 1.95), .1, .3, CHROME, (math.radians(90), 0, 0)))
# the wind-up key on the right side (-y), on the arbor
KEY = bpy.data.objects.new('key', None); sc.collection.objects.link(KEY); part(KEY); KEY.location = (A.x, -3.1, A.z); KEY.rotation_mode = 'XYZ'
ks = cyl('keyshaft', (0, .2, 0), .14, .8, CHROME, (math.radians(90), 0, 0)); ks.parent = KEY
for sx in (1, -1):
    kb = prim('uv_sphere', 'keywing', (sx * .62, -.25, 0), (.48, .08, .34), BRASS, segments=32, ring_count=16, radius=1); kb.parent = KEY

# ---------- lights: warm window light, a soft fill, a key light that wakes up for the close-ups ----------
bpy.ops.object.light_add(type='AREA', location=(150, -260, 170)); win = bpy.context.object; win.data.energy = 9e5; win.data.size = 160
win.data.color = (1., .82, .6); win.rotation_euler = (math.radians(55), 0, math.radians(-30))
bpy.ops.object.light_add(type='AREA', location=(0, 0, 200)); fill = bpy.context.object; fill.data.energy = 2.5e5; fill.data.size = 300
bpy.ops.object.light_add(type='AREA', location=(0, 0, 0)); key = bpy.context.object; key.data.size = 6; key.data.color = (1., .95, .85)
cam, tgt = camera(sc, 5.6)

# ---------- motion: spring energy -> arbor angle -> gears -> wheels -> distance ----------
TURNS = 6.0                     # arbor turns from fully wound to run down
RATIO = (1.6 / .5) * (1.5 / .5)  # 9.6 wheel turns per arbor turn
def wound(t):
    s = .5 * (1 - span(t, 0, at('problem', .85)))                                   # racing at the start, runs down and stops
    s += span(t, at('wind', .05), at('wind', .9))                                   # the key winds it full
    s -= .02 * math.sin(t * 9) * span(t, at('lock', .1), at('lock', .3)) * (1 - span(t, at('lock', .7), at('lock', .95)))  # the catch holds against the spring
    s -= .9 * span(t, at('release', .15), at('loop', .95)) * 1.0                    # lets go and unwinds to the end
    return max(0., min(1., s))
def winding(t): return at('wind', .05) < t < at('wind', .9)
_S = [wound(i / FPS) for i in range(int((END + 2) * FPS) + 2)]
_X = [0.]
for i in range(1, len(_S)):
    ds = _S[i - 1] - _S[i]
    _X.append(_X[-1] + (max(ds, 0) * TURNS * 2 * math.pi * RATIO * RW if not (at('wind', 0) < i / FPS < at('release', .1)) else 0))
def idx(t): return min(int(t * FPS), len(_S) - 1)
def arbor(t): return _S[idx(t)] * TURNS * 2 * math.pi
def drive(t): return _X[idx(t)] / RW     # wheel angle from the distance rolled
def car_x(t): return _X[idx(t)] - 140
def W(t, v): return Vector((car_x(t), 0, 0)) + Vector(v)
SHOTS = {
    'chase': lambda t: (W(t, (-10.5, -19, 7)), W(t, (.6, 0, 2.3)), 34),
    'side': lambda t: (W(t, (.5, -19, 4.2)), W(t, (-.3, 0, 2.5)), 40),
    'spring': lambda t: (W(t, (A.x + .6, -9.5, A.z + 1.2)), W(t, (A.x, -.6, A.z)), 52),
    'catch': lambda t: (W(t, (A.x - .6, -6.2, A.z + 3.2)), W(t, (A.x - .9, -.3, A.z + 1.5)), 50),
    'gears': lambda t: (W(t, (-1.0, -10.5, 5.0)), W(t, (-1.0, .6, 2.1)), 36),
    'wheel': lambda t: (W(t, (-1.2, -9.0, 1.4)), W(t, (-3.3, -1.5, 1.4)), 38),
}
PLAN = [
    (0, 'chase'), (at('problem', .9), 'chase'),
    (at('xray', .0), 'chase'), (at('xray', .35), 'side'), (at('xray', .7), 'spring'),
    (at('wind', 0), 'spring'), (at('lock', .05), 'spring'), (at('lock', .35), 'catch'),
    (at('release', 0), 'catch'), (at('release', .4), 'spring'),
    (at('gears', 0), 'spring'), (at('gears', .45), 'gears'),
    (at('fast', 0), 'gears'), (at('fast', .5), 'wheel'),
    (at('loop', 0), 'wheel'), (at('loop', .45), 'chase'), (END + 1, 'chase'),
]

def update(t):
    CAR.location = (car_x(t), 0, 0)
    a = arbor(t); set_spiral(_S[idx(t)], a)
    for o in (ARBOR,): o.rotation_mode = 'ZYX'; o.rotation_euler = (math.radians(90), 0, a)
    RATCHET.rotation_euler = (math.radians(90), 0, a); G1.rotation_euler = (math.radians(90), 0, a)
    b = -a * 1.6 / .5; P2.rotation_euler = (math.radians(90), 0, b + .3); G2.rotation_euler = (math.radians(90), 0, b)
    d = drive(t); P3.rotation_euler = (math.radians(90), 0, -d + .2)
    for w in WHEELS: w.rotation_euler = (0, d, 0)
    KEY.rotation_euler = (0, -a, 0)
    tooth = 2 * math.pi / 24; ph = (a % tooth) / tooth           # the catch rides up each tooth and drops: click
    lift = (span(t, at('release', .05), at('release', .2)) * .6)  # it is pushed clear once the drive runs
    PAWL.rotation_euler = (0, math.radians((15 - 8 * ph) * (1 - lift) - 18 * lift), 0)   # + = tip down onto the teeth
    xr = span(t, at('xray', .1), at('xray', .45)) * (1 - span(t, at('loop', .25), at('loop', .5)))
    pb.inputs['Alpha'].default_value = 1 - .95 * xr; gb.inputs['Alpha'].default_value = 1 - .95 * xr
    pos, look, lens = plan_camera(PLAN, SHOTS, t)
    key.location = W(t, (A.x + 4, -9, A.z + 6)); key.rotation_euler = (math.radians(50), 0, math.radians(20)); key.data.energy = 2500 * xr + 50
    cam.location = pos + Vector((math.sin(t * .7), math.cos(t * .5), math.sin(t * .4) * .6)) * .01 * (pos - look).length
    tgt.location = look; cam.data.lens = lens

render(sc, TL, update)
