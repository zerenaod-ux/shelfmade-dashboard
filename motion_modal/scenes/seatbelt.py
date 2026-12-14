"""How It Ticks 3D (owner 2026-12-14): the seatbelt film, built and rendered in Blender (Cycles).
Big object first (a real car cabin with a driver wearing the belt), then the micro thing (the retractor: spool, spring,
ratchet teeth, lever and the secret steel ball). Everything moves from a function of time, so any range of frames can be
rendered on its own (the film is split across several GPUs and joined).

Run: blender -b -P motion_modal/scenes/seatbelt.py   with env TIMELINE (timeline.json), OUT (frames dir), F0, F1 (frames, 1-based),
SAMPLES, SCALE (resolution %), DEVICE (GPU or CPU)."""
import bpy, json, math, os, time
from mathutils import Vector, Quaternion

TL = json.load(open(os.environ.get('TIMELINE', 'timeline.json')))
FPS = TL.get('fps', 24); B = {b['action']: b for b in TL['beats']}; END = TL['seconds']
OUT = os.environ.get('OUT', '/tmp/frames'); os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = 720, 1280; sc.render.resolution_percentage = int(os.environ.get('SCALE', '100'))
sc.render.fps = FPS; sc.render.engine = 'CYCLES'; sc.cycles.samples = int(os.environ.get('SAMPLES', '40'))
sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6; sc.render.use_persistent_data = True
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
if os.environ.get('DEVICE', 'GPU') == 'GPU':
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('OPTIX', 'CUDA'):
        try:
            prefs.compute_device_type = kind; prefs.get_devices(); [setattr(d, 'use', True) for d in prefs.devices]
            sc.cycles.device = 'GPU'; print('DEVICE', kind, flush=True); break
        except Exception as e: print('no', kind, e)

# ---------- world: real daylight sky ----------
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree
sky = nt.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'NISHITA'; sky.sun_elevation = math.radians(38); sky.sun_rotation = math.radians(140)
nt.links.new(sky.outputs['Color'], nt.nodes['Background'].inputs['Color']); nt.nodes['Background'].inputs['Strength'].default_value = .25
sc.view_settings.exposure = -.7

def mat(name, col, rough=.5, metal=0., coat=0., emit=0., bump=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree.nodes; b = n['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if coat: b.inputs['Coat Weight'].default_value = coat
    if emit: b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = emit
    if bump:  # fabric / grain texture
        tx = n.new('ShaderNodeTexNoise'); tx.inputs['Scale'].default_value = 900; bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump
        m.node_tree.links.new(tx.outputs['Fac'], bp.inputs['Height']); m.node_tree.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m
FABRIC = mat('fabric', (.035, .035, .04), .95, bump=.35); STITCH = mat('stitch', (.09, .09, .1), .9, bump=.3)
TRIM = mat('trim', (.16, .15, .14), .6, bump=.08); DASH = mat('dash', (.03, .03, .035), .55, bump=.1); HEAD = mat('headliner', (.62, .59, .54), .95, bump=.2)
SCREEN = mat('screen', (.25, .55, 1.), .3, emit=2.5); CHROME = mat('chrome', (.95, .95, .96), .05, 1); STEEL = mat('steel', (.75, .76, .78), .3, 1)
BRASS = mat('brass', (.9, .62, .25), .25, 1); LEVER = mat('lever', (.95, .25, .05), .35, coat=.5); WEB = mat('webbing', (.025, .025, .03), .7, bump=.4)
SHIRT = mat('shirt', (.06, .2, .55), .8, bump=.2); JEANS = mat('jeans', (.05, .07, .14), .85, bump=.3); SKIN = mat('skin', (.3, .17, .1), .5); EYE = mat('eye', (.01, .01, .012), .15)
HAIR = mat('hair', (.03, .02, .015), .6); SHOE = mat('shoe', (.02, .02, .02), .5); ROAD = mat('road', (.06, .06, .065), .9, bump=.3)
LINE = mat('line', (.9, .9, .85), .6); GRASS = mat('grass', (.08, .22, .05), .9, bump=.4); LEAF = mat('leaf', (.05, .25, .06), .8); BARK = mat('bark', (.18, .1, .05), .9)
PAINT = mat('paint', (.6, .04, .03), .2, coat=1.)
COVER = mat('cover', (.16, .15, .14), .6)  # the pillar trim over the retractor; it turns see-through for the x-ray
cb = COVER.node_tree.nodes['Principled BSDF']; COVER.blend_method = 'BLEND'

def prim(kind, name, loc, scale, m, rot=(0, 0, 0), bevel=0., sub=0, smooth=True, **kw):
    getattr(bpy.ops.mesh, 'primitive_%s_add' % kind)(location=loc, rotation=rot, **kw); o = bpy.context.object; o.name = name
    o.scale = scale; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 4; b.limit_method = 'ANGLE'
    if sub: s = o.modifiers.new('s', 'SUBSURF'); s.levels = s.render_levels = sub
    o.data.materials.append(m)
    if smooth: bpy.ops.object.shade_smooth()
    return o
def box(name, loc, size, m, bevel=.02, sub=1, rot=(0, 0, 0)): return prim('cube', name, loc, (size[0] / 2, size[1] / 2, size[2] / 2), m, rot, bevel, sub)
def cyl(name, loc, r, depth, m, rot=(0, 0, 0), verts=48, bevel=0.): return prim('cylinder', name, loc, (1, 1, 1), m, rot, bevel, 0, radius=r, depth=depth, vertices=verts)
def ball(name, m, segs=32): return prim('uv_sphere', name, (0, 0, 0), (1, 1, 1), m, segments=segs, ring_count=segs // 2, radius=1)

# ---------- THE BIG OBJECT: the car (forward = +x, driver on the left = +y) ----------
CAR = []  # everything that shakes with the car when it brakes
def car(o): CAR.append(o); return o
car(box('floor', (0, 0, -.02), (3.4, 1.8, .06), DASH, .01, 0))
car(box('carpet', (0.3, .37, .02), (1.4, .7, .03), FABRIC, .01, 0))
for side in (1, -1):  # doors with armrests, sills, window frames
    y = .88 * side
    car(box('door%d' % side, (.35, y, .38), (1.6, .06, .76), TRIM, .03))
    car(box('arm%d' % side, (.4, y - .06 * side, .55), (.55, .08, .05), STITCH, .015))
    car(box('sill%d' % side, (-.3, y, .1), (2.6, .1, .2), PAINT, .03))
    car(box('beltline%d' % side, (.35, y, .78), (1.6, .07, .04), DASH, .015, 0))
    car(box('rearpanel%d' % side, (-1.0, y, .55), (.9, .06, 1.1), TRIM, .03))
    car(box('apillar%d' % side, (1.12, y * .97, .98), (.07, .06, .5), TRIM, .02, 1, rot=(0, math.radians(-40), 0)))
    car(box('bpillar%d' % side, (-.42, y * .98, .62), (.13, .07, 1.24), TRIM, .03))
car(box('roof', (0, 0, 1.27), (3.0, 1.8, .05), HEAD, .02, 0))
car(box('roofpaint', (0, 0, 1.31), (3.1, 1.9, .03), PAINT, .01, 0))
car(box('cowl', (1.3, 0, .72), (.5, 1.76, .1), DASH, .02, 0))
# dashboard: long padded dash, binnacle, centre screen, vents, console, gear lever, wheel, pedals
car(box('dash', (.95, 0, .74), (.42, 1.76, .3), DASH, .08, 2))
car(box('binnacle', (.82, .37, .9), (.18, .36, .1), DASH, .04, 2))
car(box('gauges', (.735, .37, .86), (.01, .3, .08), SCREEN, .005, 0))
car(box('screen', (.76, 0, .9), (.03, .3, .18), SCREEN, .01, 0, rot=(0, math.radians(-12), 0)))
for vy in (-.6, -.12, .12, .62):
    car(box('vent%.2f' % vy, (.75, vy, .79), (.02, .14, .05), STEEL, .008, 0))
car(box('console', (.3, 0, .26), (.9, .24, .26), DASH, .04, 1))
car(cyl('gearknob', (.42, 0, .5), .03, .1, CHROME))
car(cyl('column', (.72, .37, .8), .035, .3, DASH, rot=(0, math.radians(-62), 0)))
car(prim('torus', 'wheel', (.58, .37, .87), (1, 1, 1), DASH, (0, math.radians(-62), 0), major_radius=.18, minor_radius=.022, major_segments=64, minor_segments=16))
car(cyl('hub', (.585, .37, .87), .06, .04, DASH, rot=(0, math.radians(-62), 0)))
for a in (0, 2.1, 4.2):
    v = Vector((0, math.cos(a), math.sin(a))) * .1
    car(box('spoke%d' % a, (.58, .37 + v.y, .87 + v.z * .5), (.02, .03, .12), DASH, .005, 0, rot=(a, math.radians(-62), 0)))
for py, ps in ((.25, .1), (.43, .06), (.52, .06)):
    car(box('pedal%.2f' % py, (.86, py, .12), (.02, ps, .08), STEEL, .005, 0, rot=(0, math.radians(-30), 0)))
# seats: driver, passenger, rear bench (cushion, bolstered back, headrest)
def seat(y, tag):
    car(box('cushion' + tag, (.18, y, .3), (.52, .5, .12), FABRIC, .05, 2))
    for s in (1, -1):
        car(box('bolster%s%d' % (tag, s), (.18, y + .22 * s, .34), (.5, .08, .1), STITCH, .04, 2))
    back = box('back' + tag, (-.12, y, .72), (.13, .5, .72), FABRIC, .05, 2, rot=(0, math.radians(-14), 0)); car(back)
    for s in (1, -1):
        car(box('bbolster%s%d' % (tag, s), (-.1, y + .23 * s, .72), (.14, .07, .6), STITCH, .04, 2, rot=(0, math.radians(-14), 0)))
    car(box('headrest' + tag, (-.2, y, 1.17), (.1, .26, .18), FABRIC, .05, 2, rot=(0, math.radians(-10), 0)))
    car(cyl('post%s' % tag, (-.19, y + .07, 1.06), .006, .12, CHROME)); car(cyl('post2%s' % tag, (-.19, y - .07, 1.06), .006, .12, CHROME))
    car(box('rail' + tag, (.15, y, .16), (.6, .36, .08), DASH, .01, 0))
seat(.37, 'D'); seat(-.37, 'P')
car(box('rearcushion', (-.85, 0, .32), (.5, 1.6, .14), FABRIC, .05, 2)); car(box('rearback', (-1.12, 0, .74), (.14, 1.6, .7), FABRIC, .05, 2, rot=(0, math.radians(-12), 0)))

# ---------- the driver (a simple person, moved every frame) ----------
HIP = Vector((.12, .37, .43)); WHEEL = Vector((.58, .37, .87))
LIMB = {}
def limb(name, m, r):
    o = ball(name, m); LIMB[name] = (o, r); car(o); return o
for n, m, r in (('torso', SHIRT, 0), ('pelvis', JEANS, 0), ('neck', SKIN, .045), ('head', SKIN, 0), ('hair', HAIR, 0), ('eyeL', EYE, 0), ('eyeR', EYE, 0),
                ('uarmL', SHIRT, .05), ('uarmR', SHIRT, .05), ('farmL', SKIN, .038), ('farmR', SKIN, .038), ('handL', SKIN, 0), ('handR', SKIN, 0),
                ('thighL', JEANS, .075), ('thighR', JEANS, .075), ('shinL', JEANS, .055), ('shinR', JEANS, .055), ('shoeL', SHOE, 0), ('shoeR', SHOE, 0)):
    limb(n, m, r)
def seg(name, a, b, r=None):
    o, r0 = LIMB[name]; r = r or r0; d = b - a
    o.location = (a + b) / 2; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    o.scale = (r, r, d.length / 2 + r * .5)
def blob(name, c, radii, q=Quaternion()):
    o, _ = LIMB[name]; o.location = c; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = q; o.scale = radii
def frame_of(theta):  # torso pitch: positive leans forward
    up = Vector((math.sin(theta), 0, math.cos(theta))); fw = Vector((math.cos(theta), 0, -math.sin(theta))); return up, fw
def body_points(theta):
    up, fw = frame_of(theta); y = Vector((0, 1, 0))
    return {'shoulder_out': HIP + up * .52 + fw * .085 + y * .1, 'chest': HIP + up * .33 + fw * .135 + y * .02, 'up': up, 'fw': fw}
def ik(s, h, l1=.3, l2=.3, pole=Vector((0, 0, -1))):
    d = h - s; L = min(d.length, l1 + l2 - 1e-3); dn = d.normalized(); a = (l1 * l1 - l2 * l2 + L * L) / (2 * L); hh = math.sqrt(max(l1 * l1 - a * a, 0))
    p = (pole - dn * pole.dot(dn)).normalized(); return s + dn * a + p * hh, s + dn * L
def pose(theta):
    up, fw = frame_of(theta); q = Quaternion((0, 1, 0), theta)
    blob('pelvis', HIP + Vector((.04, 0, .02)), (.17, .19, .11))
    blob('torso', HIP + up * .3 + fw * .01, (.13, .2, .3), q)
    seg('neck', HIP + up * .58, HIP + up * .68)
    blob('head', HIP + up * .77 + fw * .02, (.1, .085, .115), q); blob('hair', HIP + up * .81 - fw * .015, (.1, .088, .09), q)
    for s2, n2 in ((1, 'eyeL'), (-1, 'eyeR')): blob(n2, HIP + up * .79 + fw * .108 + Vector((0, .034 * s2, 0)), (.008, .011, .011), q)
    for s, n in ((1, 'L'), (-1, 'R')):
        sh = HIP + up * .5 + Vector((0, .19 * s, 0)); hand = WHEEL + Vector((-.04, .17 * s, .02))
        el, hd = ik(sh, hand, pole=Vector((0, .6 * s, -1)))
        seg('uarm' + n, sh, el); seg('farm' + n, el, hd); blob('hand' + n, hd, (.045, .035, .05))
        k = Vector((.5, .37 + .1 * s, .52)); f = Vector((.7, .37 + .12 * s, .1))
        seg('thigh' + n, HIP + Vector((.02, .1 * s, -.02)), k); seg('shin' + n, k, f); blob('shoe' + n, f + Vector((.06, 0, -.03)), (.12, .045, .045))

# ---------- the belt: retractor -> up the pillar -> D-ring -> shoulder -> chest -> buckle, and the lap belt ----------
M = Vector((-.36, .77, .3))      # the retractor, at the foot of the B-pillar (axis along the car, x)
R_SPOOL = .034
R0 = M + Vector((0, -R_SPOOL, 0)); D = Vector((-.36, .8, 1.02)); BUCKLE = Vector((.1, .12, .4)); ANCHOR = Vector((-.05, .7, .25))
LAP = [Vector((.31, .25, .55)), Vector((.34, .4, .565)), Vector((.2, .59, .565))]
box('dring', D + Vector((0, -.01, 0)), (.05, .02, .07), STEEL, .008, 0); car(bpy.context.object)
car(box('buckle', BUCKLE + Vector((0, 0, -.06)), (.05, .04, .12), DASH, .01, 1, rot=(math.radians(20), 0, 0)))
car(box('latch', BUCKLE + Vector((.0, .0, .005)), (.05, .012, .05), CHROME, .004, 0))
car(box('anchor', ANCHOR, (.05, .02, .05), STEEL, .006, 0))
NB = 64
bm = bpy.data.meshes.new('belt'); bm.from_pydata([(0, 0, 0)] * (NB * 2), [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(NB - 1)])
BELT = bpy.data.objects.new('belt', bm); sc.collection.objects.link(BELT); BELT.data.materials.append(WEB); car(BELT)
sol = BELT.modifiers.new('t', 'SOLIDIFY'); sol.thickness = .0035
for p in BELT.data.polygons: p.use_smooth = True
def belt_path(theta):
    P = body_points(theta); fw = P['fw']; cabin = Vector((0, -1, 0))
    pts = []  # (point, normal)
    def run(a, b, n, k):
        for i in range(k): t = i / k; pts.append((a.lerp(b, t), n))
    run(R0, D, cabin, 14)
    over = P['shoulder_out'] + fw * .012 + P['up'] * .015
    run(D, over, (cabin + fw).normalized(), 8)
    run(over, P['chest'] + fw * .012, fw, 14)
    run(P['chest'] + fw * .012, BUCKLE, fw, 12)
    ln = Vector((.5, 0, 1)).normalized(); chain = [BUCKLE] + LAP + [ANCHOR]
    for a, b in zip(chain, chain[1:]): run(a, b, ln if b is not ANCHOR else Vector((.3, -1, .3)).normalized(), 3)
    pts.append((ANCHOR, Vector((.3, -1, .3)).normalized()))
    return pts[:NB] + [pts[-1]] * max(0, NB - len(pts))
def belt_length(theta):
    P = body_points(theta); return ((D - R0).length + (P['shoulder_out'] - D).length + (P['chest'] - P['shoulder_out']).length + (BUCKLE - P['chest']).length)
def set_belt(theta):
    pts = belt_path(theta); co = []
    for i, (p, n) in enumerate(pts):
        t = (pts[min(i + 1, NB - 1)][0] - pts[max(i - 1, 0)][0]); t = t.normalized() if t.length > 1e-6 else Vector((0, 0, 1))
        side = t.cross(n); side = side.normalized() * .024 if side.length > 1e-6 else Vector((.024, 0, 0))
        co += [*(p + side), *(p - side)]
    BELT.data.vertices.foreach_set('co', co); BELT.data.update()

# ---------- THE MICRO THING: the retractor (spool, spring, ratchet teeth, lever, steel ball in a cup) ----------
XA = (0, math.radians(90), 0)  # cylinders along x
car(box('backplate', M + Vector((-.035, 0, -.03)), (.008, .11, .2), STEEL, .004, 0))
roll = cyl('roll', M, R_SPOOL, .05, WEB, XA, 64); car(roll)
gear = cyl('ratchet', M + Vector((.03, 0, 0)), .04, .007, BRASS, XA, 96, .001); car(gear); bpy.context.view_layer.update()
for k in range(18):
    a = k * 2 * math.pi / 18; c = M + Vector((.03, .043 * math.cos(a), .043 * math.sin(a)))
    t = box('tooth%d' % k, c, (.007, .013, .007), BRASS, .001, 0, rot=(a + .5, 0, 0)); t.parent = gear; t.matrix_parent_inverse = gear.matrix_world.inverted()
cv = bpy.data.curves.new('spring', 'CURVE'); cv.dimensions = '3D'; cv.bevel_depth = .0013; sp = cv.splines.new('POLY'); NS = 160; sp.points.add(NS - 1)
for i in range(NS):
    a = i / NS * 5 * 2 * math.pi; r = .006 + .024 * i / NS; sp.points[i].co = (0, r * math.cos(a), r * math.sin(a), 1)
spring = bpy.data.objects.new('spring', cv); sc.collection.objects.link(spring); spring.data.materials.append(STEEL); spring.location = M + Vector((.037, 0, 0)); car(spring)
car(cyl('axle', M + Vector((.01, 0, 0)), .006, .08, CHROME, XA))
CUP = M + Vector((.03, .012, -.09))
car(cyl('cup', CUP, .017, .008, STEEL, (0, 0, 0), 48, .002))
BALL = ball('ball', CHROME, 48); BALL.scale = (.0105,) * 3; car(BALL)
PIV = M + Vector((.03, .045, -.058))
lever = box('lever', PIV + Vector((0, -.028, 0)), (.006, .056, .006), LEVER, .002, 0); car(lever)
lever_e = bpy.data.objects.new('lever_pivot', None); sc.collection.objects.link(lever_e); lever_e.location = PIV; car(lever_e); bpy.context.view_layer.update()
lever.parent = lever_e; lever.matrix_parent_inverse = lever_e.matrix_world.inverted()
cover = box('cover', M + Vector((.005, -.005, -.025)), (.12, .1, .22), COVER, .02, 1); car(cover)
car(box('pillar_low', M + Vector((-.02, .02, .4)), (.13, .06, .6), TRIM, .03))
gear.rotation_mode = roll.rotation_mode = 'ZYX'

# ---------- the outside: a road with lane lines and trees that slide past when the car drives ----------
GROUND = -.35
prim('plane', 'grass', (0, 0, GROUND - .01), (400, 400, 1), GRASS)
prim('plane', 'road', (0, 0, GROUND), (400, 4.5, 1), ROAD)
DASHES, TREES = [], []
for i in range(30):
    DASHES.append(box('dash%d' % i, (0, -1.9, GROUND + .005), (3, .14, .01), LINE, 0, 0))
for i in range(28):
    s = 1 if i % 2 else -1
    tr = cyl('trunk%d' % i, (0, 0, 0), .15, 2.0, BARK); top = prim('ico_sphere', 'crown%d' % i, (0, 0, 1.9), (1.6, 1.6, 2.0), LEAF, subdivisions=2)
    top.parent = tr; TREES.append((tr, s * (9 + (i * 7) % 6), (i * 13.7) % 120))

# ---------- lights ----------
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(50), 0, math.radians(140))); sun = bpy.context.object; sun.data.energy = 2.5; sun.data.angle = math.radians(2)
bpy.ops.object.light_add(type='AREA', location=(.1, 0, 1.2)); dome = bpy.context.object; dome.data.energy = 35; dome.data.size = 1.2; car(dome)
bpy.ops.object.light_add(type='AREA', location=M + Vector((.35, -.3, .25))); key = bpy.context.object; key.data.size = .25; car(key)
kt = key.constraints.new('TRACK_TO'); kt.target = BALL

# ---------- camera ----------
bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam; cam.data.sensor_width = 36
tgt = bpy.data.objects.new('target', None); sc.collection.objects.link(tgt)
cam.constraints.new('TRACK_TO').target = tgt; cam.data.dof.use_dof = True; cam.data.dof.focus_object = tgt; cam.data.dof.aperture_fstop = 4

# ---------- motion: everything from the time t (seconds) ----------
def ss(x): x = max(0., min(1., x)); return x * x * (3 - 2 * x)
def span(t, a, b): return ss((t - a) / max(b - a, 1e-6))
def at(name, frac): b = B[name]; return b['start'] + (b['end'] - b['start']) * frac
REST, LEAN = math.radians(-12), math.radians(16)
T_BRAKE = at('brake', .08); T_LOCK = at('lock', .12); T_SETTLE = at('release', .1)
def lean(t):
    if t < T_BRAKE:
        a = span(t, at('problem', .02), at('problem', .55)) - span(t, at('problem', .75), at('xray', .4))   # reach forward, sit back
        b = span(t, at('spool', .05), at('spool', .45)) - span(t, at('spool', .62), at('secret', .3))      # lean again, sit back
        return REST + (LEAN - REST) * max(a, b)
    if t < T_SETTLE:   # slow motion: the hard stop throws the body forward until the lever locks the belt
        return REST + (math.radians(12) - REST) * span(t, T_BRAKE, T_LOCK)
    return math.radians(12) + (REST - math.radians(12)) * span(t, T_SETTLE, at('release', .55))
L0 = belt_length(REST)
def speed(t):  # car speed in m/s
    return 14 * (1 - span(t, T_BRAKE, T_BRAKE + .9)) + 14 * span(t, at('release', .5), at('drive', .4))
def distance(t, dt=1 / FPS):
    n = int(t * FPS); return sum(speed(i / FPS) for i in range(n)) * dt
def ball_lever(t):
    roll_f = span(t, at('brake', .35), at('brake', .55)) * (1 - span(t, at('release', .2), at('release', .4)))
    lift = .55 * span(t, at('brake', .62), at('brake', .8)) + .45 * span(t, at('lock', .02), at('lock', .2))
    lift *= 1 - span(t, at('release', .38), at('release', .55))
    return roll_f, lift
SHOTS = {  # camera position, target, lens (mm)
    'wide': (Vector((.62, -.5, 1.0)), Vector((.05, .45, .72)), 16),
    'wide2': (Vector((.52, -.36, .95)), Vector((.0, .5, .66)), 19),
    'pillarfar': (Vector((.05, .72, .85)), M + Vector((0, 0, .15)), 24),
    'pillar': (M + Vector((.32, -.04, .1)), M + Vector((.02, 0, -.01)), 30),
    'spool': (M + Vector((.26, -.04, .04)), M + Vector((.02, 0, .0)), 50),
    'secret': (M + Vector((.19, -.03, -.05)), CUP + Vector((0, 0, .012)), 85),
    'mech': (M + Vector((.22, -.04, -.01)), M + Vector((.03, .01, -.045)), 55),
    'held': (Vector((.62, -.4, .9)), Vector((.1, .42, .72)), 18),
    'back': (Vector((-.55, 0, 1.0)), Vector((1.5, .1, .85)), 20),
}
PLAN = [  # (time, shot); two entries with the same time = a cut
    (0, 'wide'), (at('problem', .9), 'wide2'),
    (at('xray', .05), 'wide2'), (at('xray', .05), 'pillarfar'), (at('xray', .55), 'pillar'),
    (at('spool', 0), 'pillar'), (at('spool', .3), 'spool'),
    (at('secret', 0), 'spool'), (at('secret', .35), 'secret'),
    (at('brake', 0), 'secret'), (at('brake', .2), 'mech'),
    (at('lock', .55), 'mech'), (at('lock', .55), 'held'),
    (at('release', .4), 'held'), (at('release', .4), 'spool'),
    (at('drive', .3), 'spool'), (at('drive', .3), 'back'), (at('drive', .82), 'back'), (at('drive', .82), 'wide'), (END + 1, 'wide'),
]
def camera(t):
    for (t0, a), (t1, b) in zip(PLAN, PLAN[1:]):
        if t <= t1:
            u = span(t, t0, t1); A, Bs = SHOTS[a], SHOTS[b]
            pos = A[0].lerp(Bs[0], u); look = A[1].lerp(Bs[1], u); lens = A[2] + (Bs[2] - A[2]) * u
            drift = Vector((math.sin(t * .7) * .01, math.cos(t * .5) * .01, math.sin(t * .4) * .006)) * (pos - look).length
            return pos + drift, look, lens
    return SHOTS['wide'][0], SHOTS['wide'][1], SHOTS['wide'][2]

def update(t):
    th = lean(t); pose(th); set_belt(th)
    ang = (belt_length(th) - L0) / R_SPOOL          # the spool turns exactly as much as the belt moves
    roll.rotation_euler = gear.rotation_euler = (0, math.radians(90), -ang); spring.rotation_euler = (ang * .6, 0, 0)
    rf, lift = ball_lever(t)
    BALL.location = CUP + Vector((.006 * rf, 0, .004 + .0105 + .004 * rf))
    lever_e.rotation_euler = (-math.radians(-4 + 19 * lift), 0, 0)
    seethru = span(t, at('xray', .3), at('xray', .6)) * (1 - span(t, at('drive', .25), at('drive', .3)))
    cb.inputs['Alpha'].default_value = 1 - .9 * seethru
    key.data.energy = 25 * span(t, at('xray', .0), at('xray', .4)) * (1 - span(t, at('drive', .25), at('drive', .3)))
    x = distance(t)
    for i, o in enumerate(DASHES): o.location.x = 40 - ((x + i * 6) % 180)
    for tr, y, off in TREES: tr.location = (60 - ((x + off) % 120), y, GROUND + 1.0)
    pos, look, lens = camera(t)
    jolt = math.exp(-max(t - T_BRAKE, 0) * 4) * (t > T_BRAKE)   # the hard stop shakes the camera
    shake = Vector((math.sin(t * 61) * .006, math.sin(t * 47) * .004, math.sin(t * 53) * .006)) * jolt * (pos - look).length * 3
    cam.location = pos + shake; tgt.location = look; cam.data.lens = lens

F0, F1 = int(os.environ.get('F0', '1')), int(os.environ.get('F1', str(int(END * FPS))))
t_all = time.time()
LIST = [int(x) for x in os.environ.get('FRAMES', '').split(',') if x] or range(F0, F1 + 1)
for f in LIST:
    t = (f - 1) / FPS
    update(t); sc.frame_set(f); sc.render.filepath = os.path.join(OUT, 'f_%05d.png' % f)
    bpy.ops.render.render(write_still=True)
print('RENDER_SECONDS', round(time.time() - t_all, 1), 'FRAMES', len(LIST), flush=True)
