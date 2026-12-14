"""How It Ticks 3D: the water tower (2026-12-14). Big object first (a garden tap gushing in front of a house, then the camera
looks up to the giant water tower behind the street), then the secret: the tank turns see-through and fills at night, water
falls down the riser, runs through pipes under the street to every lower house, and a higher water level pushes harder.
Units are metres (real scale). Script: scripts/ht3d/water_tower.json"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_common import *  # noqa: F401,F403

sc, TL = setup(); at = timeline_at(TL); FPS = TL.get('fps', 24); END = TL['seconds']
sky(sc, .35, 32, 200); sc.view_settings.exposure = -.8   # 2026-12-14: was washed out (.9 sky, -.4)
SKY = sc.world.node_tree.nodes['Sky Texture']; BG = sc.world.node_tree.nodes['Background']

# ---------- materials ----------
GRASS = mat('grass', (.08, .2, .04), .9, bump=.6); ASPHALT = mat('asphalt', (.05, .05, .055), .85, bump=.5)
WALK = mat('walk', (.5, .49, .46), .8, bump=.3); LINE = mat('line', (.85, .75, .2), .6)
TANKM = mat('tankpaint', (.55, .72, .82), .3, .0, coat=.4); tb = TANKM.node_tree.nodes['Principled BSDF']; TANKM.blend_method = 'BLEND'
LEGM = mat('legsteel', (.5, .52, .55), .35, 1.)  # brushed steel
RISER = mat('riser', (.55, .57, .6), .3, 1.); rb = RISER.node_tree.nodes['Principled BSDF']; RISER.blend_method = 'BLEND'
WATER = mat('water', (.12, .45, .85), .05, coat=.5, glass=.55)
PULSE = mat('pulse', (.2, .65, 1.), .2, emit=4.)
PIPE = mat('pipe', (.2, .3, .45), .4, .6)
EARTH = mat('earth', (.16, .1, .06), .95, bump=.4)
GROUNDS = [GRASS, ASPHALT, WALK]
for m in GROUNDS: m.blend_method = 'BLEND'
BRICK = mat('brick', (.45, .16, .08), .8, bump=.5); SIDING = [mat('siding%d' % i, c, .7, bump=.15) for i, c in enumerate(((.85, .8, .68), (.55, .66, .72), (.78, .55, .4), (.9, .88, .85)))]
ROOF = mat('roof', (.18, .12, .1), .8, bump=.4); WINDOWM = mat('windows', (1., .78, .45), .2, emit=0.); wnb = WINDOWM.node_tree.nodes['Principled BSDF']
DOOR = mat('door', (.25, .08, .05), .5, coat=.4); BRASS = mat('brass', (.85, .6, .25), .3, 1.)
LEAF = mat('leaf', (.07, .22, .05), .8, bump=.3); BARK = mat('bark', (.18, .1, .05), .9)

# ---------- ground: lawns, street, sidewalks; a dark earth layer below for the x-ray ----------
prim('plane', 'lawn', (0, 0, 0), (400, 400, 1), GRASS)
box('street', (0, 0, .02), (400, 8, .04), ASPHALT, 0, 0)
for y in (-5.2, 5.2): box('walk%s' % y, (0, y, .05), (400, 2.2, .1), WALK, 0, 0)
for x in range(-190, 200, 9): box('dash%d' % x, (x, 0, .045), (3, .15, .01), LINE, 0, 0)
box('earth', (0, 0, -6), (400, 400, .2), EARTH, 0, 0)

# ---------- houses along the north side; ours (x = -12) has the garden tap ----------
def roof(name, x, y, w, d, h):  # a triangular prism along x, apex up, sitting on height h
    sx = 1.47
    prim('cylinder', name, (x, y, h + .5 * sx), (sx, (d / 2 + .5) / .866, w + .8), ROOF, (0, math.radians(-90), 0), 0, 0, vertices=3, radius=1, depth=1)
def house(x, y, w, d, h, m, tag):
    box('house' + tag, (x, y + d / 2, h / 2), (w, d, h), m, .05, 0); roof('roof' + tag, x, y + d / 2, w, d, h)
    for k, wx in enumerate((-w / 3, w / 3)):
        box('win%s%d' % (tag, k), (x + wx, y - .02, h * .55), (1.6, .1, 1.3), WINDOWM, .02, 0)
    box('door' + tag, (x, y - .02, 1.1), (1.1, .12, 2.2), DOOR, .02, 0)
HOUSES = [(-48, 10), (-30, 10), (-12, 10), (6, 10), (24, 10), (42, 10)]
for i, (x, y) in enumerate(HOUSES): house(x, y, 10, 8, 5, SIDING[i % 4], str(i))
for i, x in enumerate((-38, -20, -2, 16, 34)):  # across the street
    box('shouse%d' % i, (x, -14, 2.5), (10, 8, 5), SIDING[(i + 2) % 4], .05, 0); roof('sroof%d' % i, x, -14, 10, 8, 5)
import random
random.seed(3)
for i in range(26):
    x, y = random.uniform(-90, 90), random.choice((random.uniform(22, 50), random.uniform(-40, -18)))
    tr = cyl('trunk%d' % i, (x, y, 1.5), .25, 3, BARK); cr = prim('ico_sphere', 'crown%d' % i, (x, y, 4.6), (2.4, 2.4, 2.8), LEAF, subdivisions=2)
# the garden tap on our house's front wall (y = 10), with a brass spout
TAP = Vector((-9.0, 9.85, .85))
cyl('tapbody', TAP + Vector((0, .1, 0)), .07, .25, BRASS, (math.radians(90), 0, 0)); cyl('spout', TAP + Vector((0, -.08, -.05)), .045, .18, BRASS)
prim('torus', 'taphandle', TAP + Vector((0, .02, .14)), (1, 1, 1), BRASS, major_radius=.09, minor_radius=.018)

# ---------- the water tower behind the houses, and the pump house ----------
T = Vector((26, 58, 0)); TANK_Z, TANK_R, TANK_H = 36, 8.5, 6.0
for k in range(6):
    a = k * math.pi / 3; base = T + Vector((7.5 * math.cos(a), 7.5 * math.sin(a), 0)); top = T + Vector((5.6 * math.cos(a), 5.6 * math.sin(a), TANK_Z - 4))
    d = top - base; leg = cyl('leg%d' % k, (base + top) / 2, .45, d.length, LEGM, verts=24)
    leg.rotation_mode = 'QUATERNION'; leg.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d)
    for zz in (10, 20):  # cross braces
        p = base.lerp(top, zz / (TANK_Z - 4)); q = (T + Vector((7.5 * math.cos(a + math.pi / 3), 7.5 * math.sin(a + math.pi / 3), 0))).lerp(T + Vector((5.6 * math.cos(a + math.pi / 3), 5.6 * math.sin(a + math.pi / 3), TANK_Z - 4)), zz / (TANK_Z - 4))
        dd = q - p; br = cyl('brace%d%d' % (k, zz), (p + q) / 2, .14, dd.length, LEGM, verts=12)
        br.rotation_mode = 'QUATERNION'; br.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(dd)
tank = prim('uv_sphere', 'tank', T + Vector((0, 0, TANK_Z)), (TANK_R, TANK_R, TANK_H), TANKM, segments=96, ring_count=48, radius=1)
prim('torus', 'catwalk', T + Vector((0, 0, TANK_Z - 1.2)), (1, 1, 1), LEGM, major_radius=TANK_R + .5, minor_radius=.12, major_segments=128)
cone('cap', T + Vector((0, 0, TANK_Z + TANK_H + .6)), 2.2, .3, 1.6, TANKM)
riser = cyl('riser', T + Vector((0, 0, (TANK_Z - 2) / 2)), 1.1, TANK_Z - 2, RISER, verts=48)
# water inside the tank: a slightly smaller ball cut flat at the water level
WBALL = prim('uv_sphere', 'water', T + Vector((0, 0, TANK_Z)), (TANK_R - .25, TANK_R - .25, TANK_H - .2), WATER, segments=96, ring_count=48, radius=1)
LVL = box('levelcut', (0, 0, 0), (40, 40, 30), None, 0, 0); LVL.hide_render = True; LVL.display_type = 'WIRE'
md = WBALL.modifiers.new('level', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = LVL; md.solver = 'EXACT'
RCOL = cyl('risercol', T + Vector((0, 0, (TANK_Z - 2) / 2)), .9, TANK_Z - 2.2, WATER, verts=32)
PUMP = Vector((70, 34, 0))
box('pumphouse', PUMP + Vector((0, 0, 3)), (10, 8, 6), BRICK, .05, 0)
roof('proof', PUMP.x, PUMP.y, 10, 8, 6)
box('pumpdoor', PUMP + Vector((0, -4.05, 1.3)), (2, .12, 2.6), DOOR, .02, 0)

# ---------- pipes under the ground (seen when the ground turns see-through) ----------
PATHS = {
    'fill': [PUMP + Vector((0, 0, -1.6)), Vector((T.x, PUMP.y, -1.6)), T + Vector((0, 0, -1.6)), T + Vector((0, 0, TANK_Z - 3))],
    'down': [T + Vector((0, 0, TANK_Z - 3)), T + Vector((0, 0, -1.6)), Vector((T.x, 4.5, -1.6)), Vector((TAP.x, 4.5, -1.6)),
             Vector((TAP.x, TAP.y + .3, -1.6)), TAP + Vector((0, .3, 0))],
}
def pipe_run(pts, r, m, tag):
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        d = b - a
        if d.length < .01: continue
        p = cyl('pipe%s%d' % (tag, i), (a + b) / 2, r, d.length, m, verts=24); p.rotation_mode = 'QUATERNION'; p.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d)
pipe_run(PATHS['fill'][:3], .45, PIPE, 'f'); pipe_run(PATHS['down'][1:5], .4, PIPE, 'd')
for x, y in HOUSES:  # a branch to every house
    if x != TAP.x: pipe_run([Vector((x + 3, 4.5, -1.6)), Vector((x + 3, y + .3, -1.6)), Vector((x + 3, y + .3, .3))], .12, PIPE, 'b%d' % x)
pipe_run([Vector((TAP.x, 4.5, -1.6)), Vector((TAP.x, TAP.y + .3, -1.6)), TAP + Vector((0, .3, 0))], .12, PIPE, 'tapline')
box('mainlinkW', (-50, 4.5, -1.6), (1, .8, .8), PIPE, .1, 0)
def along(pts, u):
    seg = [(b - a).length for a, b in zip(pts, pts[1:])]; L = sum(seg); d = (u % 1) * L
    for (a, b), l in zip(zip(pts, pts[1:]), seg):
        if d <= l: return a.lerp(b, d / max(l, 1e-6))
        d -= l
    return pts[-1]
PULSES = {k: [ball('pulse%s%d' % (k, i), PULSE, 16, .55 if k == 'fill' else .5) for i in range(26)] for k in PATHS}

# ---------- the stream from the tap: a falling arc whose reach grows with the pressure ----------
NA = 60
acv = bpy.data.curves.new('stream', 'CURVE'); acv.dimensions = '3D'; acv.bevel_depth = .03; acv.bevel_resolution = 3
asp = acv.splines.new('POLY'); asp.points.add(NA - 1)
STREAM = bpy.data.objects.new('stream', acv); sc.collection.objects.link(STREAM); STREAM.data.materials.append(WATER)
DROPS = [ball('drop%d' % i, WATER, 16, .035) for i in range(30)]
SPLASH = [ball('splash%d' % i, WATER, 12, .025) for i in range(14)]
def arc(L, u):
    S = TAP + Vector((0, -.12, -.12))
    return Vector((S.x + .05 * math.sin(u * 9), S.y - L * u, S.z * (1 - u * u) + .18 * L * u * (1 - u)))

# ---------- lights ----------
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(50), 0, math.radians(200))); sun = bpy.context.object; sun.data.energy = 3.2; sun.data.angle = math.radians(1.5)
sun.data.color = (1., .9, .78)
bpy.ops.object.light_add(type='POINT', location=TAP + Vector((1.2, -1.5, 1.5))); tapl = bpy.context.object; tapl.data.energy = 60
cam, tgt = camera(sc, 11.)

# ---------- motion ----------
def night(t): return span(t, at('fill', .0), at('fill', .25)) * (1 - span(t, at('fill', .85), at('weight', .2)))
def level(t):  # tank water level 0..1
    l = .55 + .45 * span(t, at('fill', .2), at('fill', .9))
    l -= .4 * span(t, at('pressure', .1), at('pressure', .4)) * (1 - span(t, at('pressure', .6), at('pressure', .9)))
    return l
def pressure(t): return .45 + .55 * level(t)
def flow_on(t):  # the tap runs at the start and at the end
    return (1 - span(t, at('problem', .9), at('xray', .25))) + span(t, at('pressure', 0), at('pressure', .1)) * (1 - 0) * 0 + span(t, at('tap', .0), at('tap', .2))
SHOTS = {
    'tap': lambda t: (Vector((-6.2, 4.2, 1.35)), Vector((-9.4, 8.6, .55)), 30),
    'lookup': lambda t: (Vector((-5.5, 1.5, 1.7)), Vector((18, 52, 30)), 22),
    'tower': lambda t: (Vector((2, 14, 18)), T + Vector((0, 0, 30)), 26),
    'night': lambda t: (Vector((52, 2, 14)), Vector((34, 50, 22)), 24),
    'riser': lambda t: (T + Vector((-14, -16, 22)), T + Vector((0, 0, 18)), 30),
    'pipes': lambda t: (Vector((-34, -30, 32)), Vector((-2, 22, -1.5)), 24),
    'side': lambda t: (Vector((-4, -78, 24)), Vector((6, 34, 17)), 26),
}
PLAN = [
    (0, 'tap'), (at('problem', .85), 'tap'),
    (at('xray', .05), 'tap'), (at('xray', .45), 'lookup'), (at('xray', .9), 'tower'),
    (at('fill', 0), 'tower'), (at('fill', .3), 'night'),
    (at('weight', 0), 'night'), (at('weight', .35), 'riser'),
    (at('pipes', 0), 'riser'), (at('pipes', .35), 'pipes'),
    (at('pressure', 0), 'pipes'), (at('pressure', .25), 'side'),
    (at('tap', 0), 'side'), (at('tap', .35), 'tap'),
    (END + 1, 'tap'),
]

def update(t):
    n = night(t)
    SKY.sun_elevation = math.radians(32 - 38 * n); BG.inputs['Strength'].default_value = .35 - .2 * n
    sun.data.energy = 2.6 * (1 - n) + .5 * n   # night keeps a soft moon light (was pitch black); wnb.inputs['Emission Strength'].default_value = 6 * n
    xr = span(t, at('xray', .6), at('fill', .05)) * (1 - span(t, at('tap', .2), at('tap', .45)))
    tb.inputs['Alpha'].default_value = 1 - .8 * xr; rb.inputs['Alpha'].default_value = 1 - .75 * xr
    gx = span(t, at('pipes', .1), at('pipes', .35)) * (1 - span(t, at('pressure', .2), at('pressure', .4)))
    for m in GROUNDS: m.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 1 - .7 * gx
    l = level(t); LVL.location = T + Vector((0, 0, TANK_Z - TANK_H + 2 * TANK_H * l + 15))
    # pulses: up the riser while filling, down the riser and under the street afterwards
    fillf = span(t, at('fill', .15), at('fill', .3)) * (1 - span(t, at('fill', .85), at('fill', .98)))
    downf = span(t, at('weight', .2), at('weight', .4)) * (1 - span(t, at('tap', .4), at('tap', .7)))
    for k, show in (('fill', fillf), ('down', downf)):
        for i, p in enumerate(PULSES[k]):
            p.location = along(PATHS[k], i / len(PULSES[k]) + t * .09 * (1.4 if k == 'down' else 1)); p.scale = (show,) * 3
            p.hide_render = show < .02
    # the stream
    on = min(1., flow_on(t)); L = (1.0 + 2.6 * pressure(t)) * on
    for i in range(NA):
        q = arc(max(L, .02), i / (NA - 1)); asp.points[i].co = (q.x, q.y, q.z, 1)
    STREAM.hide_render = on < .03
    for i, dr in enumerate(DROPS):
        u = (i / len(DROPS) + t * 1.7) % 1; dr.location = arc(max(L, .02), u) + Vector((.03 * math.sin(i * 7), .02 * math.cos(i * 5), .02 * math.sin(i * 3))); dr.hide_render = on < .03
    land = arc(max(L, .02), 1.)
    for i, s_ in enumerate(SPLASH):
        ph = (i / len(SPLASH) + t * 2.3) % 1; a = i * 2.4
        s_.location = land + Vector((.25 * ph * math.cos(a), .25 * ph * math.sin(a), .25 * ph * (1 - ph) * 2)); s_.hide_render = on < .03
    pos, look, lens = plan_camera(PLAN, SHOTS, t)
    cam.location = pos + Vector((math.sin(t * .7), math.cos(t * .5), math.sin(t * .4) * .6)) * .008 * (pos - look).length
    tgt.location = look; cam.data.lens = lens

render(sc, TL, update)
