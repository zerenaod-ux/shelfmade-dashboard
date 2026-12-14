"""How It Ticks 3D: the escalator (2026-12-14). Big object first (a real escalator in a warm shopping mall, steps moving),
then the micro secret: the side wall peels away to show that every step rides on two pairs of wheels on two tracks
(orange = front wheels, blue = back wheels). On the slope the tracks run apart, so the step stands up as a stair; at the
top the back track rises to meet the front one, the steps lie flat, slide through the comb and flip under.
Units are metres. Script: scripts/ht3d/escalator.json"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_common import *  # noqa: F401,F403

sc, TL = setup(); at = timeline_at(TL); FPS = TL.get('fps', 24); END = TL['seconds']
sky(sc, .03, 25, 120); sc.view_settings.exposure = -1.1

# ---------- materials ----------
TREAD = mat('tread', (.62, .63, .65), .32, 1.)
tn = TREAD.node_tree; wv = tn.nodes.new('ShaderNodeTexWave'); wv.bands_direction = 'Y'; wv.inputs['Scale'].default_value = 90.; wv.wave_profile = 'SAW'
bp = tn.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .9; bp.inputs['Distance'].default_value = .004
tc = tn.nodes.new('ShaderNodeTexCoord'); tn.links.new(tc.outputs['Object'], wv.inputs['Vector']); tn.links.new(wv.outputs['Fac'], bp.inputs['Height'])
tn.links.new(bp.outputs['Normal'], tn.nodes['Principled BSDF'].inputs['Normal'])
YEL = mat('yellow', (1., .78, .05), .45); BLACK = mat('rubber', (.02, .02, .022), .55); DARK = mat('dark', (.08, .08, .09), .45, .6)
ORANGE = mat('orange', (1., .38, .03), .35, coat=.5, emit=.4); BLUE = mat('blue', (.05, .45, 1.), .35, coat=.5, emit=.4)
STAIN = mat('stainless', (.75, .76, .78), .3, 1.); GLASS = mat('glass', (.75, .9, .95), .05, alpha=.18)
COVER = mat('cover', (.75, .76, .78), .3, 1.); cb = COVER.node_tree.nodes['Principled BSDF']; COVER.blend_method = 'BLEND'
FLOOR = mat('floor', (.78, .74, .68), .18, coat=.4)
fnn = FLOOR.node_tree; ck = fnn.nodes.new('ShaderNodeTexChecker'); ck.inputs['Scale'].default_value = 1.; ck.inputs['Color1'].default_value = (.36, .3, .25, 1); ck.inputs['Color2'].default_value = (.27, .22, .18, 1)
fnn.links.new(ck.outputs['Color'], fnn.nodes['Principled BSDF'].inputs['Base Color'])
WALL = mat('wall', (.62, .5, .38), .7); SLAB = mat('slab', (.42, .38, .33), .45, coat=.3); PLATE = mat('plate', (.55, .56, .58), .35, 1., bump=.5)
LEAF = mat('leaf', (.06, .3, .08), .7); POT = mat('pot', (.25, .16, .1), .6)
SIGN = [mat('sign%d' % i, c, .5, emit=4.) for i, c in enumerate(((1., .55, .2), (.3, .7, 1.), (1., .3, .45)))]

# ---------- the track path (front wheel axle), in the x-z plane ----------
HGT, R1, R2, FLAT_B, FLAT_T, RS = 3.5, 1.5, 2.5, 3.6, 3.2, .6
def build_path():
    pts = []
    for i in range(int(FLAT_B / .01)): pts.append((Vector((-FLAT_B + i * .01, 0, 0)), 0.))
    for i in range(60): a = math.radians(30) * i / 60; pts.append((Vector((R1 * math.sin(a), 0, R1 * (1 - math.cos(a)))), 0.))
    e1 = Vector((R1 * math.sin(math.radians(30)), 0, R1 * (1 - math.cos(math.radians(30)))))
    z_end = HGT - R2 * (1 - math.cos(math.radians(30))); L = (z_end - e1.z) / math.sin(math.radians(30))
    d = Vector((math.cos(math.radians(30)), 0, math.sin(math.radians(30))))
    for i in range(int(L / .01)): pts.append((e1 + d * (i * .01), 0.))
    e2 = e1 + d * L; cen = e2 + R2 * Vector((math.sin(math.radians(30)), 0, -math.cos(math.radians(30))))   # convex arc: centre below
    for i in range(100):
        b = math.radians(30) * (1 - i / 100); pts.append((cen + R2 * Vector((-math.sin(b), 0, math.cos(b))), 0.))
    e3 = cen + Vector((0, 0, R2))
    for i in range(int(FLAT_T / .01)): pts.append((e3 + Vector((i * .01, 0, 0)), 0.))
    e4 = e3 + Vector((FLAT_T, 0, 0)); c4 = e4 - Vector((0, 0, RS))
    upper = list(pts)
    for i in range(120): f = math.pi * i / 120; pts.append((c4 + RS * Vector((math.sin(f), 0, math.cos(f))), f))
    for p, _ in reversed(upper): pts.append((p - Vector((0, 0, 2 * RS)), math.pi))
    c0 = upper[0][0] - Vector((0, 0, RS))
    for i in range(120): f = math.pi * i / 120; pts.append((c0 + RS * Vector((-math.sin(f), 0, -math.cos(f))), math.pi + f))
    return pts, upper, e3, e4
PATH, UPPER, TOP0, TOPEND = build_path()
CUM = [0.]
for (a, _), (b, _) in zip(PATH, PATH[1:] + PATH[:1]): CUM.append(CUM[-1] + (b - a).length)
LOOPLEN = CUM[-1]
import bisect
def at_s(s):
    s %= LOOPLEN; i = max(0, bisect.bisect_right(CUM, s) - 1); j = (i + 1) % len(PATH)
    u = (s - CUM[i]) / max(CUM[i + 1] - CUM[i], 1e-9); (a, fa), (b, fb) = PATH[i], PATH[j]
    if fb < fa - 1: fb += 2 * math.pi
    return a.lerp(b, u), fa + (fb - fa) * u

# ---------- one step (front axle at the origin, travel = +x), copied all around the loop ----------
PITCH, DEPTH, WR, REAR_X = .4, .385, .05, -.33
def step_parts():
    parts = [box('tread', (-.19, 0, .2), (DEPTH - .01, 1.0, .04), TREAD, .004, 0),
             box('riser', (-.383, 0, .105), (.014, .98, .19), TREAD, .003, 0),
             box('edge_b', (-.36, 0, .221), (.035, 1.0, .004), YEL, 0, 0)]
    for y in (-.485, .485): parts.append(box('edge_s', (-.19, y, .221), (DEPTH - .01, .03, .004), YEL, 0, 0))
    for y in (-.47, .47): parts.append(box('yoke', (-.17, y, .09), (.34, .02, .17), DARK, .005, 0))
    parts.append(cyl('axle', (0, 0, 0), .012, .9, STAIN, (math.radians(90), 0, 0), 16))
    wheels = []
    for y, x, m in ((-.42, 0, ORANGE), (.42, 0, ORANGE), (-.55, REAR_X, BLUE), (.55, REAR_X, BLUE)):
        w = cyl('wheel', (x, y, 0), WR, .03, m, (math.radians(90), 0, 0), 32, .004); w.rotation_mode = 'ZYX'; wheels.append(w); parts.append(w)
    return parts, wheels
NSTEP = int(LOOPLEN / PITCH); PITCH = LOOPLEN / NSTEP   # an even gap all the way round
STEPS = []
tmpl, twheels = step_parts()
for k in range(NSTEP):
    e = bpy.data.objects.new('step%d' % k, None); sc.collection.objects.link(e); e.rotation_mode = 'XYZ'; ws = []
    for p in tmpl:
        c = p if k == 0 else p.copy()
        if k: sc.collection.objects.link(c)
        loc = Vector(p['home']) if 'home' in p else p.location.copy(); p['home'] = list(loc); c.parent = e; c.location = loc
        if p in twheels: ws.append(c)
    STEPS.append((e, ws))

# ---------- tracks (orange front, blue back), drawn as the wheels' own paths, near and far side ----------
def rail(name, pts, y, m):
    cv = bpy.data.curves.new(name, 'CURVE'); cv.dimensions = '3D'; cv.bevel_depth = .018; cv.bevel_resolution = 0
    sp = cv.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts): sp.points[i].co = (p.x, y, p.z - WR - .018, 1)
    o = bpy.data.objects.new(name, cv); sc.collection.objects.link(o); o.data.materials.append(m); return o
up_front = [p for p, _ in UPPER[::4]] + [TOPEND]
up_rear = [p + Vector((REAR_X, 0, 0)) for p, _ in UPPER[::4]] + [TOPEND + Vector((REAR_X, 0, 0))]
for y in (-.42, .42): rail('rail_f', up_front, y, ORANGE)
for y in (-.55, .55): rail('rail_r', up_rear, y, BLUE)

# ---------- the escalator body: side walls (near one peels away), glass, handrails, combs, floors ----------
def ribbon(name, y, z0, z1, m, thick=.04):
    vs, fs = [], []
    for i, (p, _) in enumerate(UPPER[::10] + [(TOPEND + Vector((1.2, 0, 0)), 0)]):
        vs += [(p.x, y, p.z + z0), (p.x, y, p.z + z1)]
        if i: fs.append((2 * i - 2, 2 * i - 1, 2 * i + 1, 2 * i))
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    o.data.materials.append(m); so = o.modifiers.new('t', 'SOLIDIFY'); so.thickness = thick; return o
near = ribbon('wall_near', -.78, -1.9, .18, COVER)
ribbon('wall_far', .78, -1.9, .18, STAIN)
for y in (-.62, .62):
    ribbon('glass', y, .3, 1.05, GLASS, .012)
    hr = bpy.data.curves.new('hand', 'CURVE'); hr.dimensions = '3D'; hr.bevel_depth = .04; hr.bevel_resolution = 4
    sp = hr.splines.new('POLY'); pts = [p for p, _ in UPPER[::20]] + [TOPEND + Vector((.8, 0, 0))]; sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts): sp.points[i].co = (p.x, y, p.z + 1.08, 1)
    o = bpy.data.objects.new('handrail', hr); sc.collection.objects.link(o); o.data.materials.append(BLACK); o.scale = (1, 1, 1)
X_TC = TOP0.x + .9; X_BC = -FLAT_B + 1.4
box('upperslab', (X_TC + 8, 6, HGT + .225 - .25), (16, 14, .5), SLAB, .01, 0)
box('topplate', (X_TC + 1.2, 0, HGT + .225), (2.4, 1.1, .012), PLATE, .002, 0)
box('lowfloor', (-10, 2, .1), (30, 30, .2), FLOOR, .01, 0)
box('botplate', (X_BC - 1.2, 0, .222), (2.4, 1.1, .012), PLATE, .002, 0)
for X, z, sgn in ((X_TC, HGT + .225, -1), (X_BC, .222, 1)):
    for i in range(38):
        y = -.47 + i * .0254
        box('comb', (X + sgn * .03, y, z - .004), (.07, .012, .012), STAIN, .002, 0, rot=(0, math.radians(-12 * sgn), 0))
    box('combbase', (X - sgn * .03, 0, z + .004), (.06, 1.05, .02), YEL, .004, 0)
# the mall: warm walls, shop signs, plants, ceiling lights
box('backwall', (2, 9, 4), (30, .3, 8), WALL, .01, 0)
box('ceiling', (2, 0, 8.3), (34, 26, .3), mat('ceil', (.3, .26, .22), .8), .01, 0)
for i, x in enumerate((-6, -1, 4, 9)): box('lamp%d' % i, (x, 0, 8.12), (1.6, 1.6, .04), mat('lampm%d' % i, (1, .85, .65), .5, emit=6.), .01, 0)
for i, x in enumerate((-6, 1, 8)):
    box('shop%d' % i, (x, 8.8, 1.6), (4, .1, 2.6), mat('win%d' % i, (.9, .85, .7), .1, emit=1.2), .01, 0)
    box('sign%d' % i, (x, 8.75, 3.2), (2.6, .1, .5), SIGN[i], .02, 0)
for i, (x, y) in enumerate(((-5, -2.4), (-2.5, 3.5), (6, -2.0))):
    cyl('pot%d' % i, (x, y, .5), .35, .6, POT, verts=32); ball('bush%d' % i, LEAF, 24, .55).location = (x, y, 1.1)
for i, x in enumerate((-6, -1, 4, 9)):
    bpy.ops.object.light_add(type='AREA', location=(x, 0, 7.5)); L = bpy.context.object; L.data.energy = 450; L.data.size = 2.5; L.data.color = (1, .85, .65)
bpy.ops.object.light_add(type='AREA', location=(0, -8, 5)); F = bpy.context.object; F.data.energy = 500; F.data.size = 6
F.rotation_euler = (math.radians(70), 0, 0); F.data.color = (.9, .92, 1)
bpy.ops.object.light_add(type='POINT', location=(0, -1.6, 1)); key = bpy.context.object; key.data.shadow_soft_size = .4

cam, tgt = camera(sc, 5.6)

# ---------- motion ----------
V = .5
def s_of(k, t): return k * PITCH + V * t
MID = UPPER[len(UPPER) // 2][0]
def cut_point(frac):
    i = int(len(UPPER) * frac); return UPPER[i][0]
TRANS = TOP0 + Vector((-.9, 0, -.12))
SHOTS = {
    'wide': lambda t: (Vector((-5.5, -8.0, 1.7)), Vector((1.8, 0, 2.3)), 22),
    'wide2': lambda t: (Vector((-1.5, -5.6, 2.2)), MID + Vector((0, 0, -.1)), 26),
    'side': lambda t: (MID + Vector((.5, -2.6, -.25)), MID + Vector((0, 0, -.15)), 34),
    'wheels': lambda t: (MID + Vector((.25, -1.25, -.12)), MID + Vector((-.1, -.3, -.05)), 45),
    'flat': lambda t: (TRANS + Vector((.1, -2.4, -.05)), TRANS + Vector((.2, 0, .05)), 34),
    'comb': lambda t: (Vector((X_TC - .9, -.35, HGT + .45)), Vector((X_TC + .05, -.1, HGT + .22)), 40),
    'under': lambda t: (TOPEND + Vector((-.75, -2.7, -.45)), TOPEND + Vector((-.25, 0, -.6)), 28),
}
PLAN = [
    (0, 'wide'), (at('problem', .9), 'wide'),
    (at('xray', 0), 'wide'), (at('xray', .4), 'wide2'),
    (at('tracks', 0), 'wide2'), (at('tracks', .35), 'side'),
    (at('climb', 0), 'side'), (at('climb', .35), 'wheels'),
    (at('flat', 0), 'wheels'), (at('flat', .3), 'flat'),
    (at('comb', 0), 'flat'), (at('comb', .3), 'comb'),
    (at('under', 0), 'comb'), (at('under', .3), 'under'),
    (at('loop', 0), 'under'), (at('loop', .55), 'wide'), (END + 1, 'wide'),
]

def update(t):
    for k, (e, ws) in enumerate(STEPS):
        p, f = at_s(s_of(k, t)); e.location = p; e.rotation_euler = (0, f, 0)
        spin = s_of(k, t) / WR
        for w in ws: w.rotation_euler = (math.radians(90), 0, spin)
    peel = span(t, at('xray', .3), at('xray', .75)) * (1 - span(t, at('loop', .3), at('loop', .6)))
    cb.inputs['Alpha'].default_value = 1 - .95 * peel
    key.data.energy = 120 * peel
    pos, look, lens = plan_camera(PLAN, SHOTS, t)
    key.location = look + Vector((.4, -1.2, .6))
    cam.location = pos + Vector((math.sin(t * .7), math.cos(t * .5), math.sin(t * .4) * .6)) * .01 * (pos - look).length
    tgt.location = look; cam.data.lens = lens

render(sc, TL, update)
