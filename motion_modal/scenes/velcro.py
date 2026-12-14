"""How It Ticks 3D: how velcro grabs and rips (2026-12-14). Big object first (a kid's sneaker on a warm wooden floor, its
strap ripping open in frame 1), then the micro secret in a giant close-up: plastic hooks, a carpet of soft loops, the hooks
snagging the loops, and the strip peeling off one row at a time. Then the burr in dog fur that gave a man the idea.
Units: the shoe set is in centimetres; the macro sets (hooks and loops, burr) are separate, far away, at a giant scale.
Script: scripts/ht3d/velcro.json"""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_common import *  # noqa: F401,F403

sc, TL = setup(); at = timeline_at(TL); FPS = TL.get('fps', 24); END = TL['seconds']
sky(sc, .25, 25, 200); sc.view_settings.exposure = -.7
rnd = random.Random(7)

# ---------- materials ----------
WOOD = mat('wood', (.36, .2, .09), .42, coat=.3)
wn = WOOD.node_tree; wv = wn.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = .05; wv.inputs['Distortion'].default_value = 5
wr = wn.nodes.new('ShaderNodeValToRGB'); wr.color_ramp.elements[0].color = (.2, .09, .04, 1); wr.color_ramp.elements[1].color = (.5, .28, .13, 1)
wn.links.new(wv.outputs['Fac'], wr.inputs['Fac']); wn.links.new(wr.outputs['Color'], wn.nodes['Principled BSDF'].inputs['Base Color'])
UPPER = mat('upper', (.75, .12, .1), .7, bump=.3); SOLE = mat('sole', (.92, .92, .9), .5); TOE = mat('toe', (.95, .95, .93), .35, coat=.4)
LACEPAD = mat('tongue', (.9, .85, .2), .8, bump=.3); STRAPM = mat('strap', (.03, .04, .12), .65, bump=.35)
HOOKM = mat('hooks', (.03, .07, .32), .28, coat=.6); LOOPM = mat('loops', (.2, .4, .9), .75, bump=.2)
BASEH = mat('hookbase', (.02, .05, .22), .6, bump=.5); BASEL = mat('loopbase', (.15, .3, .75), .85, bump=.6)
BALLM = mat('ball', (.95, .55, .05), .35, coat=.6); BOX = mat('box', (.1, .45, .3), .5, coat=.3); CARB = mat('car', (.1, .3, .9), .25, coat=1.)
WHEELM = mat('tire', (.03, .03, .03), .7); RUG = mat('rug', (.8, .72, .55), .95, bump=.6)
BURR = mat('burr', (.42, .52, .12), .6, bump=.3); SPIKE = mat('spike', (.55, .5, .2), .5); FUR = mat('fur', (.5, .3, .13), .7)

# ---------- the room: wooden floor, a rug, a ball, a toy car, a box ----------
prim('plane', 'floor', (0, 0, 0), (300, 300, 1), WOOD)
prim('plane', 'rug', (-25, 30, .05), (60, 40, 1), RUG)
ball_o = ball('toyball', BALLM, 48, 9); ball_o.location = (-38, 34, 9)
box('box', (34, 40, 9), (22, 18, 18), BOX, .8, 2)
box('carbody', (-30, -30, 4), (16, 8, 5), CARB, 1.2, 2);
for dx in (-5, 5):
    for dy in (-4.2, 4.2): cyl('wheel', (-30 + dx, -30 + dy, 2.2), 2.2, 1.4, WHEELM, (math.radians(90), 0, 0))

# ---------- the sneaker (length along x, toe at +x), with a velcro strap over the top ----------
box('sole', (0, 0, 1.3), (26, 10, 2.6), SOLE, 1.1, 2)
box('upper', (-1, 0, 5.4), (23, 9, 6.6), UPPER, 2.5, 2)
box('toecap', (9.5, 0, 3.8), (7, 9.3, 4.2), TOE, 2.0, 2)
box('heel', (-10, 0, 7.5), (5, 9.2, 6), UPPER, 2.0, 2)
box('tongue', (2, 0, 8.9), (9, 6, 1.4), LACEPAD, .6, 2, rot=(0, math.radians(-12), 0))
box('landing_pad', (2.5, -4.5, 6.3), (4.2, .5, 4.4), LOOPM, .2, 1)    # the fuzzy loop patch on the outer side
# strap: a ribbon from the inner side (+y) over the top to the outer side (-y), updated every frame so it can peel
SX, SW, NS = 2.5, 3.6, 60
def strap_rest(s):  # s in [0,1] along the strap: inner side -> over the top -> outer side
    a = math.pi * (1 - s) * 1.05 - .05
    return Vector((SX, -4.9 * math.cos(a), 5.2 + 4.6 * math.sin(a)))
STRAP_LEN = sum((strap_rest((i + 1) / NS) - strap_rest(i / NS)).length for i in range(NS))
sm = bpy.data.meshes.new('strap'); sm.from_pydata([(0, 0, 0)] * (NS * 2 + 2), [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(NS)])
STRAP = bpy.data.objects.new('strap', sm); sc.collection.objects.link(STRAP); STRAP.data.materials.append(STRAPM)
sol = STRAP.modifiers.new('t', 'SOLIDIFY'); sol.thickness = .35
for p in STRAP.data.polygons: p.use_smooth = True
TAB = box('tab', (0, 0, 0), (SW * .9, 1.6, .5), STRAPM, .2, 1); TAB.rotation_mode = 'QUATERNION'
def set_strap(peel):
    """peel 0 = closed; 1 = the free end (outer side) has torn off the pad and points up and out."""
    pts = [strap_rest(i / NS) for i in range(NS + 1)]
    cut = 1 - .55 * peel; k0 = int(cut * NS)
    if peel > 1e-3:
        base = pts[k0]; out = (Vector((0, -1, .9)).normalized()).lerp(Vector((0, -.2, 1)).normalized(), .5)
        for i in range(k0, NS + 1):
            d = (i - k0) / NS * STRAP_LEN; pts[i] = base + out * d + Vector((0, -.4, 0)) * d * d / 40
    co = []
    for p in pts: co += [*(p + Vector((SW / 2, 0, 0))), *(p - Vector((SW / 2, 0, 0)))]
    STRAP.data.vertices.foreach_set('co', co); STRAP.data.update()
    d = (pts[-1] - pts[-2]).normalized(); TAB.location = pts[-1] + d * .6
    TAB.rotation_quaternion = Vector((0, 1, 0)).rotation_difference(d)

# ---------- the macro set: a giant hook strip (bottom) and loop strip (top) ----------
M0 = Vector((2000, 0, 0)); NR, PITCH, ROWL = 12, 1.2, 14.
box('hookbase', M0 + Vector((0, 0, -.25)), (NR * PITCH + 2, ROWL + 2, .5), BASEH, .1, 0)
HOOK_ROWS = []
for i in range(NR):
    x = (i - (NR - 1) / 2) * PITCH
    cv = bpy.data.curves.new('hooks%d' % i, 'CURVE'); cv.dimensions = '3D'; cv.bevel_depth = .075; cv.bevel_resolution = 3
    for j in range(11):
        y = (j - 5) * PITCH + (.6 if i % 2 else 0) - .3; s = 1 if (i + j) % 2 else -1; h = 1.25 + rnd.uniform(-.1, .1); r = .3
        sp = cv.splines.new('POLY'); pts = [(0, y, 0), (0, y, h * .5)]
        for k in range(14):
            a = math.pi - (math.pi * 1.35) * k / 13
            pts.append((s * (r + r * math.cos(a)), y, h + r * math.sin(a)))
        sp.points.add(len(pts) - 1)
        for k, p in enumerate(pts): sp.points[k].co = (*p, 1)
    o = bpy.data.objects.new('hookrow%d' % i, cv); sc.collection.objects.link(o); o.data.materials.append(HOOKM); o.location = M0 + Vector((x, 0, 0))
    HOOK_ROWS.append(o)
LOOP_ROWS = []
for i in range(NR):
    x = (i - (NR - 1) / 2) * PITCH + .6
    e = bpy.data.objects.new('looprow%d' % i, None); sc.collection.objects.link(e); e.location = M0 + Vector((x, 0, 0))
    strip = box('loopstrip%d' % i, (0, 0, .3), (PITCH * 1.02, ROWL + 2, .6), BASEL, .05, 0); strip.parent = e
    cv = bpy.data.curves.new('loops%d' % i, 'CURVE'); cv.dimensions = '3D'; cv.bevel_depth = .045; cv.bevel_resolution = 2
    for j in range(26):
        y = rnd.uniform(-ROWL / 2, ROWL / 2); xx = rnd.uniform(-.5, .5); psi = rnd.uniform(0, math.pi); r = rnd.uniform(.32, .55)
        u = Vector((math.cos(psi), math.sin(psi), 0)); sp = cv.splines.new('POLY'); sp.points.add(15)
        for k in range(16):
            th_ = math.pi * k / 15; p = Vector((xx, y, -.05)) + u * r * math.cos(th_) + Vector((0, 0, -r * math.sin(th_) * 1.4))
            sp.points[k].co = (*p, 1)
    lo = bpy.data.objects.new('loops%d' % i, cv); sc.collection.objects.link(lo); lo.data.materials.append(LOOPM); lo.parent = e
    LOOP_ROWS.append(e)

# ---------- the burr set: a prickly burr caught in dog fur ----------
M1 = Vector((4000, 0, 0))
fcv = bpy.data.curves.new('fur', 'CURVE'); fcv.dimensions = '3D'; fcv.bevel_depth = .05; fcv.bevel_resolution = 1
for k in range(420):
    x, y = rnd.uniform(-9, 9), rnd.uniform(-9, 9); lean = Vector((rnd.uniform(.3, .8), rnd.uniform(-.2, .2), 0)); hgt = rnd.uniform(3.5, 5.5)
    sp = fcv.splines.new('POLY'); sp.points.add(7)
    for q in range(8):
        u = q / 7; p = Vector((x, y, 0)) + Vector((0, 0, hgt * u)) + lean * hgt * u * u
        sp.points[q].co = (*p, 1)
fo = bpy.data.objects.new('fur', fcv); sc.collection.objects.link(fo); fo.data.materials.append(FUR); fo.location = M1
box('skin', M1 + Vector((0, 0, -.3)), (20, 20, .6), FUR, .1, 0)
BURRO = bpy.data.objects.new('burr', None); sc.collection.objects.link(BURRO); BURRO.location = M1 + Vector((0, 0, 4.2))
core = ball('burrcore', BURR, 48, 1.6); core.parent = BURRO
gold = (1 + 5 ** .5) / 2
for k in range(70):
    zz = 1 - 2 * (k + .5) / 70; rr = math.sqrt(1 - zz * zz); a = 2 * math.pi * k / gold
    d = Vector((rr * math.cos(a), rr * math.sin(a), zz))
    c = cone('spike', d * 2.1, .14, .02, 1.2, SPIKE, verts=10); c.rotation_mode = 'QUATERNION'; c.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d); c.parent = BURRO
    tipc = prim('torus', 'barb', d * 2.75, (1, 1, 1), SPIKE, (0, 0, 0), major_radius=.13, minor_radius=.03, major_segments=12, minor_segments=6)
    tipc.rotation_mode = 'QUATERNION'; tipc.rotation_quaternion = Vector((1, 0, 0)).rotation_difference(d.cross(Vector((0, 0, 1))).normalized() if abs(d.z) < .99 else Vector((1, 0, 0))); tipc.parent = BURRO

# ---------- lights ----------
bpy.ops.object.light_add(type='AREA', location=(30, -45, 60)); win = bpy.context.object; win.data.energy = 20000; win.data.size = 60
win.rotation_euler = (math.radians(40), 0, math.radians(30)); win.data.color = (1., .9, .78)
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(55), 0, math.radians(200))); sun = bpy.context.object; sun.data.energy = 2.5; sun.data.color = (1., .87, .7)
bpy.ops.object.light_add(type='AREA', location=M0 + Vector((6, -14, 12))); mk = bpy.context.object; mk.data.size = 12; mk.data.energy = 1200
mk.constraints.new('TRACK_TO').target = HOOK_ROWS[NR // 2]
bpy.ops.object.light_add(type='AREA', location=M0 + Vector((-10, 8, 10))); mk2 = bpy.context.object; mk2.data.size = 10; mk2.data.energy = 600; mk2.data.color = (.8, .9, 1.)
mk2.constraints.new('TRACK_TO').target = HOOK_ROWS[NR // 2]
bpy.ops.object.light_add(type='AREA', location=M1 + Vector((8, -12, 14))); bk = bpy.context.object; bk.data.size = 12; bk.data.energy = 1100
bk.constraints.new('TRACK_TO').target = BURRO

cam, tgt = camera(sc, 5.6)

# ---------- motion ----------
def peel(t):  # the shoe strap: rips open at the start, closes, and rips open again at the very end (the loop)
    return (span(t, .0, 1.6) * (1 - span(t, at('problem', .75), at('problem', .95))) + span(t, at('loop', .35), END))
def strip_height(t):  # the loop strip: far above, comes down (press), then stays down
    return 7.5 - 5.8 * span(t, at('press', .1), at('press', .55))
def sideways(t): return .35 * span(t, at('hold', .05), at('hold', .35)) * (1 - span(t, at('rip', .0), at('rip', .15)))
def row_lift(t, i):  # peel row by row (from the -x end to the +x end)
    t0 = at('rip', .12) + i * (at('rip', .8) - at('rip', .12)) / NR
    return span(t, t0, t0 + .45)
def hook_tug(t, i):  # a hook row bends toward the pull while its loops let go, then springs back
    t0 = at('rip', .12) + i * (at('rip', .8) - at('rip', .12)) / NR
    return math.sin(math.pi * max(0., min(1., (t - t0) / .45))) * .35
LOOPS_ON = at('loops', 0)

SHOTS = {
    'wide': lambda t: (Vector((30, -34, 24)), Vector((1, -1, 5.5)), 40),
    'strap': lambda t: (Vector((10, -17, 15)), Vector((2.5, -3.5, 7.5)), 45),
    'dive': lambda t: (Vector((3.5, -7, 8.5)), Vector((2.5, -4.6, 6.3)), 55),
    'hooks': lambda t: (M0 + Vector((4.5, -10, 6)), M0 + Vector((0, 0, .9)), 40),
    'loops': lambda t: (M0 + Vector((3.5, -11, strip_height(t) - 2.8)), M0 + Vector((0, 0, strip_height(t) - .2)), 40),
    'press': lambda t: (M0 + Vector((2.8, -10.5, 2.4)), M0 + Vector((0, 0, 1.3)), 48),
    'rip': lambda t: (M0 + Vector((5, -15, 5)), M0 + Vector((1, 0, 1.8)), 40),
    'burr': lambda t: (M1 + Vector((6, -10, 8)), M1 + Vector((0, 0, 3.6)), 45),
}
PLAN = [
    (0, 'wide'), (at('problem', .55), 'strap'),
    (at('zoom', 0), 'strap'), (at('zoom', .25), 'dive'), (at('zoom', .25), 'hooks'), (at('zoom', .9), 'hooks'),
    (at('loops', 0), 'hooks'), (at('loops', 0), 'loops'), (at('loops', .9), 'loops'),
    (at('press', 0), 'loops'), (at('press', .3), 'press'),
    (at('hold', .9), 'press'), (at('rip', .05), 'rip'), (at('rip', 1.), 'rip'),
    (at('idea', 0), 'rip'), (at('idea', 0), 'burr'), (at('idea', 1.), 'burr'),
    (at('loop', 0), 'burr'), (at('loop', 0), 'strap'), (at('loop', .5), 'wide'), (END + 1, 'wide'),
]

def update(t):
    set_strap(peel(t))
    loops_visible = t >= LOOPS_ON - .05
    for i, e in enumerate(LOOP_ROWS):
        lift = row_lift(t, i)
        e.location = M0 + Vector(((i - (NR - 1) / 2) * PITCH + .6 + sideways(t), 0, (strip_height(t) if loops_visible else 40) + 5.5 * lift))
        e.rotation_euler = (0, -.5 * lift * (1 - lift), 0)
    for i, o in enumerate(HOOK_ROWS):
        o.rotation_euler = (0, .12 * sideways(t) / .35 + hook_tug(t, i) * (1 if strip_height(t) < 3 else 0), 0)
    BURRO.rotation_euler = (0, 0, t * .25)
    pos, look, lens = plan_camera(PLAN, SHOTS, t)
    cam.location = pos + Vector((math.sin(t * .7), math.cos(t * .5), math.sin(t * .4) * .6)) * .012 * (pos - look).length
    tgt.location = look; cam.data.lens = lens

render(sc, TL, update)
