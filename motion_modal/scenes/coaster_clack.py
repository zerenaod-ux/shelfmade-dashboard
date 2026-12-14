"""How It Ticks 3D: coaster_clack (2026-12-14). Big object first: a roller coaster train climbing the lift hill in a sunny park,
riders waving. Then the micro secret under the lead car: the chain hook, the saw-tooth anti-rollback rack and the hanging dog
that slides up each tooth and drops off (the clack). The chain snaps, the train rolls back a few centimetres, and the dog jams
against the next tooth. Everything is a function of time (renders in chunks). Local track coords: s along the slope, y across,
h up from the rails."""
import bpy, math, sys, os
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_common import *

sc, TL = setup(); at = timeline_at(TL); FPS = TL.get('fps', 24); END = TL['seconds']
sky(sc, .25, 40, 150); sc.view_settings.exposure = -.7; sc.view_settings.look = 'AgX - Punchy'   # pastel/washed at Medium
A = math.radians(30); BASE = Vector((0, 0, 1.2))
DIR, UP = Vector((math.cos(A), 0, math.sin(A))), Vector((-math.sin(A), 0, math.cos(A)))
def W(s, y=0., h=0.): return BASE + DIR * s + Vector((0, y, 0)) + UP * h

GRASS = mat('grass', (.1, .25, .06), .9, bump=.5); PATH = mat('path', (.45, .4, .33), .85, bump=.3)
STEEL = mat('steel', (.55, .57, .6), .35, 1.); DARK = mat('darksteel', (.12, .12, .13), .4, 1.)
TIE = mat('tie', (.85, .32, .08), .5, .3); RACKM = mat('rack', (.7, .72, .75), .3, 1.)
CARM = [mat('car0', (.85, .08, .05), .25, coat=1.), mat('car1', (.95, .7, .05), .25, coat=1.), mat('car2', (.08, .3, .8), .25, coat=1.)]
SEAT = mat('seat', (.05, .05, .06), .6); SKIN = mat('skin', (.55, .35, .22), .5)
SHIRTS = [mat('shirt%d' % i, c, .8) for i, c in enumerate(((.1, .55, .3), (.8, .2, .5), (.95, .95, .9), (.2, .3, .7), (.9, .5, .1), (.4, .2, .6)))]
DOGM = mat('dog', (.95, .55, .05), .35, .5, coat=.5)
LEAF = mat('leaf', (.08, .3, .06), .8, bump=.3); BARK = mat('bark', (.2, .12, .06), .9)
TENT = [mat('tent%d' % i, c, .6) for i, c in enumerate(((.9, .1, .1), (.95, .95, .95), (.1, .35, .85)))]

# ---------- the park ----------
prim('plane', 'lawn', (0, 0, 0), (300, 300, 1), GRASS)
box('walkway', (20, -9, .02), (120, 3, .04), PATH, 0, 0)
for i, (x, y) in enumerate(((-12, 14), (4, 22), (30, 26), (-20, -18), (46, 18), (10, -24), (60, -14))):
    cyl('trunk%d' % i, (x, y, 1.5), .25, 3, BARK); prim('ico_sphere', 'crown%d' % i, (x, y, 4.4), (2.3, 2.3, 2.6), LEAF, subdivisions=2)
for i, (x, y) in enumerate(((-8, -12), (-2, -14), (4, -13))):
    cyl('tentwall%d' % i, (x, y, 1.2), 1.6, 2.4, TENT[i % 3], verts=24); cone('tentroof%d' % i, (x, y, 3.2), 1.9, 0, 1.8, TENT[(i + 1) % 3], verts=24)
FW = Vector((-30, 40, 16))   # a Ferris wheel far behind
prim('torus', 'fwheel', FW, (1, 1, 1), STEEL, (math.radians(90), 0, 0), major_radius=13, minor_radius=.25, major_segments=96, minor_segments=12)
for k in range(12):
    a = k * math.pi / 6; d = Vector((math.cos(a), 0, math.sin(a))) * 13
    sp = cyl('fspoke%d' % k, FW + d / 2, .08, 13, STEEL, verts=8); sp.rotation_mode = 'QUATERNION'; sp.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d)
    box('gondola%d' % k, FW + d + Vector((0, 0, -.8)), (1.4, 1.2, 1.2), TENT[k % 3], .1, 0)
for s_ in (FW + Vector((-6, 0, -8)), FW + Vector((6, 0, -8))):
    sp = cyl('fleg', (FW + s_) / 2 + Vector((0, 0, -4)), .3, 24, STEEL, verts=12)

# ---------- THE BIG OBJECT: the lift hill (rails, ties, columns, chain, rack) ----------
S0, S1 = -6., 60.
L = S1 - S0
for y in (-.55, .55):
    r = cyl('rail%s' % y, W((S0 + S1) / 2, y, 0), .06, L, STEEL, verts=16); r.rotation_mode = 'QUATERNION'; r.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(DIR)
spine = box('spine', W((S0 + S1) / 2, 0, -.35), (L, .35, .35), TIE, .03, 0); spine.rotation_euler = (0, -A, 0)
for k in range(int(L / .9)):
    s = S0 + k * .9; t_ = box('tie%d' % k, W(s, 0, -.1), (.12, 1.3, .1), TIE, .02, 0); t_.rotation_euler = (0, -A, 0)
for k in range(int(L / 4)):
    s = S0 + 2 + k * 4; top = W(s, 0, -.4)
    if top.z > .3:
        for y in (-.7, .7): cyl('col%d%s' % (k, y), Vector((top.x, y, top.z / 2)), .14, top.z, TIE, verts=12)
        box('cross%d' % k, Vector((top.x, 0, top.z * .5)), (.1, 1.5, .1), TIE, .02, 0)
# the anti-rollback rack: saw teeth along the hill at y = +.24. Each tooth ramps up toward the top of the hill, then drops.
P, H, RY, RH = .3, .07, .24, -.05
verts, faces = [], []
for k in range(int(L / P)):
    s = S0 + k * P
    for yy in (RY - .035, RY + .035):
        verts += [tuple(W(s, yy, RH)), tuple(W(s + P - .002, yy, RH + H)), tuple(W(s + P - .002, yy, RH))]
    b = len(verts) - 6
    faces += [(b, b + 1, b + 4, b + 3), (b + 1, b + 2, b + 5, b + 4), (b, b + 3, b + 5, b + 2), (b, b + 2, b + 1), (b + 3, b + 4, b + 5)]
rm = bpy.data.meshes.new('rack'); rm.from_pydata(verts, [], faces); rm.update()
RACK = bpy.data.objects.new('rack', rm); sc.collection.objects.link(RACK); RACK.data.materials.append(RACKM)
rb = box('rackbase', W((S0 + S1) / 2, RY, RH - .03), (L, .09, .05), RACKM, .005, 0); rb.rotation_euler = (0, -A, 0)
# the lift chain at y = 0: links that slide up the hill
NL, LP = 150, .2
LINKS = []
for i in range(NL):
    l = box('link%d' % i, (0, 0, 0), (.16, .05, .035), DARK, .01, 0); l.rotation_mode = 'XYZ'; LINKS.append(l)

# ---------- the train ----------
CARS = []
for c in range(3):
    car = bpy.data.objects.new('car%d' % c, None); sc.collection.objects.link(car); CARS.append(car)
    def part(o): o.parent = car; o.matrix_parent_inverse.identity(); return o
    part(box('body%d' % c, (0, 0, .55), (1.7, 1.25, .55), CARM[c], .12, 2))
    part(box('nose%d' % c, (.9, 0, .5), (.25, 1.2, .45), CARM[c], .1, 2)) if c == 0 else None
    for k, xx in enumerate((.35, -.35)):
        part(box('seat%d%d' % (c, k), (xx - .1, 0, .95), (.12, 1.05, .45), SEAT, .04, 1))
        for j, yy in enumerate((-.27, .27)):
            part(box('torso%d%d%d' % (c, k, j), (xx + .05, yy, 1.1), (.24, .32, .4), SHIRTS[(c * 4 + k * 2 + j) % 6], .08, 2))
            part(prim('uv_sphere', 'head%d%d%d' % (c, k, j), (xx + .05, yy, 1.43), (.12, .11, .14), SKIN, segments=24, ring_count=12, radius=1))
            if c == 0:   # the front riders wave their arms up
                for sg in (-1, 1): part(box('arm%d%d%d%d' % (c, k, j, sg), (xx + .08, yy + .2 * sg, 1.45), (.07, .07, .3), SKIN, .03, 1, rot=(math.radians(-35 * sg), 0, 0)))
    part(box('bar%d' % c, (.55, 0, 1.0), (.06, 1.1, .06), STEEL, .02, 0))
    for xx in (.55, -.55):
        for yy in (-.55, .55): part(cyl('wheel%d%s%s' % (c, xx, yy), (xx, yy, .12), .11, .08, DARK, (math.radians(90), 0, 0), 24))
    part(box('hook%d' % c, (.2, 0, .05), (.12, .05, .35), DARK, .01, 0)) if c == 0 else None
# the secret: the anti-rollback dog under the lead car, hinged at its front end, trailing back over the rack
DOGPIV_S, DOGPIV_H, DOGL = .35, .3, .42
DOGPV = bpy.data.objects.new('dog_pivot', None); sc.collection.objects.link(DOGPV)
dog = box('dog', (-DOGL / 2, 0, 0), (DOGL, .05, .05), DOGM, .01, 0); dog.parent = DOGPV; dog.matrix_parent_inverse.identity()
tip = prim('uv_sphere', 'dogtip', (-DOGL, 0, 0), (.035, .03, .035), DOGM, segments=16, ring_count=8, radius=1); tip.parent = DOGPV; tip.matrix_parent_inverse.identity()
hinge = cyl('doghinge', (0, 0, 0), .04, .1, STEEL, (math.radians(90), 0, 0), 16); hinge.parent = DOGPV; hinge.matrix_parent_inverse.identity()
mount = box('dogmount', (DOGPIV_S, RY, .27), (.04, .03, .07), DARK, .005, 0); mount.parent = CARS[0]; mount.matrix_parent_inverse.identity()

NEAR = [bpy.data.objects['rail-0.55']] + [o for o in bpy.data.objects if o.name.startswith('wheel') and o.name.endswith('-0.55')]
# ---------- lights ----------
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(45), 0, math.radians(150))); sun = bpy.context.object; sun.data.energy = 2.6; sun.data.angle = math.radians(1.5)
bpy.ops.object.light_add(type='AREA', location=(0, 0, 0)); key = bpy.context.object; key.data.size = .6
cam, tgt = camera(sc, 16.)

# ---------- motion ----------
V = .55                                     # lift speed, m/s
T_SNAP = at('snap', .35); T_GO = at('loop', .1)
def s_lead(t):
    s0 = 4. + V * min(t, T_SNAP)
    if t <= T_SNAP: return s0
    # pick the snap so the dog has just climbed most of a tooth: it rolls back the rest, then jams
    u0 = ((s0 + DOGPIV_S - DOGL - S0) / P) % 1
    back = u0 * P - .004
    s = s0 - back * span(t, T_SNAP, T_SNAP + .45)
    return s + V * max(0., t - T_GO)
def chain_on(t): return t < T_SNAP or t > T_GO
def tooth_h(s_tip):
    u = ((s_tip - S0) / P) % 1
    return RH + H * u
def update(t):
    s = s_lead(t)
    for c, car in enumerate(CARS):
        sc_ = s - c * 2.0
        car.location = W(sc_, 0, .02); car.rotation_euler = (0, -A, 0)
    # the dog: hinge on the lead car, tip resting on the rack teeth
    piv = W(s + DOGPIV_S, RY, DOGPIV_H)
    s_tip = s + DOGPIV_S - DOGL * .97
    drop = DOGPIV_H - (tooth_h(s_tip) + .035)
    th = math.asin(max(-1., min(1., drop / DOGL)))
    DOGPV.location = piv; DOGPV.rotation_euler = (0, -A - th, 0)   # rotate the trailing arm down onto the tooth
    # the chain: slides up with the train; after the snap it stops and a gap opens under the lead car
    chain_s = V * min(t, T_SNAP) + V * max(0., t - T_GO)
    gap = not chain_on(t)
    for i, l in enumerate(LINKS):
        ss_ = S0 + ((i * LP + chain_s) % (NL * LP))
        l.location = W(ss_, 0, -.06); l.rotation_euler = (0, -A, 0)
        l.hide_render = gap and abs(ss_ - (s + .2)) < .5
    pos, look, lens = plan_camera(PLAN, SHOTS, t)
    jolt = math.exp(-max(t - T_SNAP, 0) * 3) * (t > T_SNAP) * (t < T_GO)
    shake = Vector((math.sin(t * 57), math.sin(t * 43), math.sin(t * 61))) * .02 * jolt * (pos - look).length
    cam.location = pos + shake + Vector((math.sin(t * .6), math.cos(t * .45), math.sin(t * .3))) * .006 * (pos - look).length
    tgt.location = look; cam.data.lens = lens
    close = lens >= 34
    # cutaway for the close-ups: the near rail and near wheels sat between the camera and the chain, rack and dog
    for o in NEAR: o.hide_render = close
    cam.data.dof.aperture_fstop = 22 if close else 11        # close-ups stay sharp (door_closer lesson)
    key.location = W(s + DOGPIV_S - .2, -.8, .6); key.data.energy = 120 if close else 0
    key.rotation_euler = (math.radians(60), 0, 0)

SHOTS = {
    'wide': lambda t: (W(s_lead(t) - 3, -15, 1.5) + Vector((0, 0, -3)), W(s_lead(t) + 2, 0, .8), 26),
    'train': lambda t: (W(s_lead(t) + 4.5, -4.2, 1.8), W(s_lead(t) - 1, 0, .8), 30),
    'chain': lambda t: (W(s_lead(t) + .9, -1.3, .2), W(s_lead(t) + .1, 0, -.05), 34),
    'rack': lambda t: (W(s_lead(t) - 1.0, -1.25, .2), W(s_lead(t) + .5, RY, -.03), 40),   # beside the track, below the car bodies
    'dog': lambda t: (W(s_lead(t) + .15, -1.1, .18), W(s_lead(t) + DOGPIV_S - .25, RY, .03), 50),
    'snap': lambda t: (W(s_lead(t) + 1.2, -2.2, .7), W(s_lead(t) - .2, .1, .1), 30),
}
PLAN = [
    (0, 'wide'), (at('problem', .7), 'train'),
    (at('chain', .05), 'train'), (at('chain', .45), 'chain'),
    (at('track', 0), 'chain'), (at('track', .35), 'rack'),
    (at('secret', 0), 'rack'), (at('secret', .35), 'dog'),
    (at('snap', 0), 'dog'), (at('snap', .2), 'snap'),
    (at('catch', 0), 'snap'), (at('catch', .3), 'dog'),
    (at('loop', 0), 'dog'), (at('loop', 0), 'train'), (at('loop', .6), 'wide'), (END + 1, 'wide'),
]

render(sc, TL, update)
