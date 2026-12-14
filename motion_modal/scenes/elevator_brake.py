"""How It Ticks 3D: why an elevator can't just fall (2026-12-14). Big object first: a real lift shaft (concrete walls, warm
work lights, two steel guide rails) and an elevator car hanging on steel ropes. Then the micro secret: the governor wheel at
the top of the shaft, whose two flyweights swing out when it spins too fast, hook a ratchet ring, stop the governor cable,
and the stopped cable yanks steel wedges up between the car and the rails. Units are metres. Script: scripts/ht3d/elevator_brake.json"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_common import *  # noqa: F401,F403

sc, TL = setup(); at = timeline_at(TL); FPS = TL.get('fps', 24); END = TL['seconds']
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (.01, .012, .02, 1)
w.node_tree.nodes['Background'].inputs['Strength'].default_value = .4
sc.view_settings.exposure = -.4

# ---------- materials (real metal: brushed, not mirror) ----------
CONC = mat('concrete', (.33, .32, .3), .92, bump=.6)
cn = CONC.node_tree; nz = cn.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3; nz.inputs['Detail'].default_value = 8
cr = cn.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (.2, .19, .18, 1); cr.color_ramp.elements[1].color = (.42, .41, .38, 1)
cn.links.new(nz.outputs['Fac'], cr.inputs['Fac']); cn.links.new(cr.outputs['Color'], cn.nodes['Principled BSDF'].inputs['Base Color'])
def brushed(name, col, rough=.3):
    m = mat(name, col, rough, 1.); m.node_tree.nodes['Principled BSDF'].inputs['Anisotropic'].default_value = .6; return m
STAIN = brushed('stainless', (.66, .67, .69), .28); RAIL = brushed('rail', (.45, .46, .48), .35); STEEL = brushed('steel', (.55, .56, .58), .32)
ROPE = mat('rope', (.32, .32, .34), .42, 1., bump=.8); YEL = mat('yellow', (.85, .55, .04), .45, coat=.2); GOVP = mat('govpaint', (.08, .3, .18), .4, coat=.3)
RED = mat('red', (.75, .08, .04), .35, coat=.4); ORANGE = mat('wedge', (.95, .38, .05), .35, .4); DARK = mat('dark', (.04, .04, .045), .5)
WARM = mat('warm', (1., .62, .3), .5, emit=8.); GLOW = mat('glow', (1., .8, .55), .5, emit=3.); SPARK = mat('spark', (1., .55, .15), .5, emit=60.)
BLACK = mat('black', (.02, .02, .02), .6)

# ---------- THE BIG OBJECT: the shaft (front wall cut away so we can see in) ----------
H = 22.; RX = 1.15                     # shaft height, rail blade x
box('back', (0, 1.42, H / 2), (3.2, .2, H + .4), CONC, .01, 0)
for s in (1, -1):
    box('side%d' % s, (1.55 * s, .1, H / 2), (.2, 2.8, H + .4), CONC, .01, 0)
box('pit', (0, .1, -.1), (3.2, 2.8, .2), CONC, .01, 0)
box('ceiling', (0, .1, H + .1), (3.2, 2.8, .2), CONC, .01, 0)
for k in range(7):                     # floor beams, landing sills and warm work lights every floor
    z = 1.2 + 3.2 * k
    box('beam%d' % k, (0, 1.29, z + 2.6), (3.0, .08, .25), DARK, .01, 0)
    box('sill%d' % k, (0, 1.27, z - .05), (1.3, .1, .06), STEEL, .005, 0)
    box('door%d' % k, (0, 1.31, z + 1.0), (1.2, .02, 2.1), STEEL, .005, 0)
    box('slit%d' % k, (0, 1.3, z + 1.0), (.012, .015, 2.05), GLOW, 0, 0)
    for s in (1, -1):
        cyl('lamp%d%d' % (k, s), (1.43 * s, .9, z + 1.9), .05, .12, WARM, rot=(0, math.radians(90), 0), verts=16)
        bpy.ops.object.light_add(type='POINT', location=(1.3 * s, .9, z + 1.9)); L = bpy.context.object; L.data.energy = 55
        L.data.color = (1., .72, .45); L.data.shadow_soft_size = .08
# guide rails (T-section: flange on the wall, blade pointing in) with brackets
for s in (1, -1):
    box('flange%d' % s, (1.42 * s, 0, H / 2), (.04, .14, H), RAIL, .004, 0)
    box('blade%d' % s, ((RX + .13) * s, 0, H / 2), (.26, .016, H), RAIL, .002, 0)
    for k in range(11):
        box('bracket%d%d' % (s, k), (1.42 * s, 0, 1 + 2 * k), (.06, .26, .1), DARK, .01, 0)

# ---------- the car (all parts in car-local space, floor at z=0) ----------
CAR = bpy.data.objects.new('car', None); sc.collection.objects.link(CAR)
def part(o, parent=None): o.parent = parent or CAR; o.matrix_parent_inverse = Matrix(); return o
part(box('cab', (0, 0, 1.2), (1.8, 1.55, 2.4), STAIN, .03, 1))
part(box('doorL', (-.3, -.79, 1.05), (.58, .03, 2.05), STAIN, .006, 0)); part(box('doorR', (.3, -.79, 1.05), (.58, .03, 2.05), STAIN, .006, 0))
part(box('seam', (0, -.805, 1.05), (.008, .01, 2.05), BLACK, 0, 0)); part(box('vision', (-.3, -.81, 1.55), (.12, .01, .35), GLOW, 0, 0))
part(box('header', (0, -.8, 2.2), (1.4, .06, .15), DARK, .01, 0))
for s in (1, -1):                      # the yellow car frame (sling): stiles, crosshead, plank, guide shoes
    part(box('stile%d' % s, (1.0 * s, 0, 1.2), (.08, .2, 2.9), YEL, .01, 0))
    for zz in (-.1, 2.6):
        part(box('shoe%d%.0f' % (s, zz), ((RX + .03) * s, 0, zz), (.12, .12, .16), DARK, .01, 0))
part(box('crosshead', (0, 0, 2.62), (2.1, .22, .18), YEL, .01, 0)); part(box('plank', (0, 0, -.12), (2.1, .3, .16), YEL, .01, 0))
part(box('rail_top', (0, 0, 2.95), (1.7, 1.4, .04), YEL, .005, 0))
for x in (-.85, .85):
    part(cyl('post%.1f' % x, (x, -.65, 2.85), .015, .5, YEL, verts=12))
part(box('inspect', (.45, .3, 2.82), (.3, .2, .22), DARK, .02, 0))
# safety gears: a housing round each rail blade under the car, with an orange wedge on the camera side that rises to clamp
WEDGES = []
for s in (1, -1):
    part(box('gearbox%d' % s, ((RX + .02) * s, .045, -.16), (.16, .07, .24), DARK, .01, 0))       # back half of the housing
    part(box('gearjaw%d' % s, ((RX + .02) * s, .015, -.16), (.16, .012, .2), STEEL, .003, 0))     # fixed jaw behind the blade
    wdg = part(box('wedge%d' % s, ((RX + .02) * s, -.03, -.2), (.13, .03, .12), ORANGE, .004, 0)); WEDGES.append(wdg)
    part(box('guide%d' % s, ((RX + .02) * s, -.05, -.16), (.16, .01, .26), STEEL, .002, 0))       # tapered guide (front plate, see-through slot)
ROD = part(cyl('liftrod', (-.05, .9, 1.25), .012, 2.7, YEL, verts=12))
part(cyl('crossrod', (0, -.06, -.25), .012, 2.3, YEL, rot=(0, math.radians(90), 0), verts=12))
LEVP = part(bpy.data.objects.new('lever_pivot', None)); sc.collection.objects.link(LEVP); LEVP.location = (-.05, .95, 2.78)
LEVER = part(box('lever', (-.13, 0, 0), (.27, .03, .03), RED, .004, 0), LEVP)
part(box('leverbracket', (-.05, .85, 2.72), (.05, .2, .1), YEL, .01, 0))

# ---------- hoist ropes (they snap) ----------
RX4 = (-.15, -.05, .05, .15)
ROPES_LO = [cyl('ropelo%d' % i, (0, 0, 0), .011, 1, ROPE, verts=10) for i in range(4)]
ROPES_HI = [cyl('ropehi%d' % i, (0, 0, 0), .011, 1, ROPE, verts=10) for i in range(4)]
box('machine', (0, .1, H + .02), (1.2, .7, .1), DARK, .02, 0)

# ---------- THE MICRO SECRET: the governor (top of the shaft) ----------
GX, GY, GZ, GR = -.6, .95, H - 1.4, .3
box('govbase', (GX, GY + .14, GZ - .1), (.8, .14, .9), GOVP, .02, 1)
GOV = bpy.data.objects.new('governor', None); sc.collection.objects.link(GOV); GOV.location = (GX, GY, GZ); GOV.rotation_mode = 'XYZ'
YA = (math.radians(90), 0, 0)          # cylinders along y (the wheel faces the camera)
g = lambda o: part(o, GOV)
g(cyl('sheave', (0, 0, 0), GR, .05, STEEL, YA, 96, .004)); g(cyl('groove', (0, 0, 0), GR + .012, .02, ROPE, YA, 96))
g(cyl('hub', (0, -.04, 0), .06, .06, STEEL, YA, 32))
for k in range(6):
    a = k * math.pi / 3
    g(box('spoke%d' % k, (.15 * math.cos(a), -.03, .15 * math.sin(a)), (.26, .012, .03), STEEL, .004, 0)).rotation_euler = (0, -a, 0)
FLY = []
for s in (1, -1):                      # two flyweights: pivot on the wheel face, red weight at the arm's end
    pv = part(bpy.data.objects.new('flypivot%d' % s, None), GOV); sc.collection.objects.link(pv); pv.location = (.15 * s, -.07, 0)
    part(box('flyarm%d' % s, (0, 0, .1 * s), (.02, .015, .2), STEEL, .003, 0), pv)
    part(cyl('flyw%d' % s, (0, -.005, .19 * s), .045, .035, RED, YA, 32, .004), pv)
    part(box('hookt%d' % s, (.03 * s, 0, .225 * s), (.04, .02, .03), STEEL, .003, 0), pv)
    part(cyl('pin%d' % s, (0, -.01, 0), .012, .03, STEEL, YA, 16), pv); FLY.append((pv, s))
# the stationary ratchet ring the flyweights hook when they swing out too far
for k in range(24):
    a = k * 2 * math.pi / 24
    t = box('ring%d' % k, (GX + .372 * math.cos(a), GY - .07, GZ + .372 * math.sin(a)), (.05, .03, .035), DARK, .004, 0); t.rotation_euler = (0, -a - .45, 0)
prim('torus', 'ringband', (GX, GY - .07, GZ), (1, 1, 1), GOVP, YA, major_radius=.405, minor_radius=.015, major_segments=96)
# governor cable: one leg tied to the car's lever, the other down to a tension sheave in the pit
CABLE_CAR = cyl('cable_car', (0, 0, 0), .006, 1, ROPE, verts=8); CABLE_FREE = cyl('cable_free', (GX - GR, GY, GZ / 2), .006, GZ - .4, ROPE, verts=8)
cyl('tension', (GX, GY, .4), GR, .04, STEEL, YA, 64)
MARKS = [box('mark%d' % i, (0, 0, 0), (.018, .018, .05), YEL, .002, 0) for i in range(14)]

# ---------- sparks at the wedges while the car slides ----------
SPARKS = [ball('spark%d' % i, SPARK, 8, .006) for i in range(36)]

bpy.ops.object.light_add(type='AREA', location=(0, -6, 10)); fill = bpy.context.object; fill.data.energy = 900; fill.data.size = 6
fill.rotation_euler = (math.radians(90), 0, 0); fill.data.color = (.75, .82, 1.)
bpy.ops.object.light_add(type='AREA', location=(GX + .5, GY - 1.2, GZ + .6)); gk = bpy.context.object; gk.data.energy = 35; gk.data.size = .6
gk.constraints.new('TRACK_TO').target = GOV
bpy.ops.object.light_add(type='POINT', location=(0, 0, 0)); wk = bpy.context.object; wk.data.energy = 0; wk.data.color = (1., .6, .3)
cam, tgt = camera(sc, 5.6)

# ---------- motion: the car's speed, integrated frame by frame ----------
T_SNAP, T_TRIP, T_ENG, T_HALT, T_RESET = at('fall', .12), at('fall', .62), at('grab', .45), at('stop', .3), at('loop', .2)
V_UP, V_FALL = .45, 1.35
def vel(t):
    if t < T_SNAP:
        return V_UP + .6 * span(t, at('secret', .3), at('secret', .55)) * (1 - span(t, at('secret', .7), at('secret', .95)))
    if t < T_TRIP: return V_UP - (V_UP + V_FALL) * span(t, T_SNAP, T_TRIP)
    if t < T_ENG: return -V_FALL
    return -V_FALL * (1 - span(t, T_ENG, T_HALT))
N = int((END + 1) * FPS) + 2
_Z = [0.]
for i in range(1, N): _Z.append(_Z[-1] + vel((i - 1) / FPS) / FPS)
Z_HALT = 3.0; OFF = Z_HALT - _Z[int(T_HALT * FPS) + 2]
Z0 = OFF
def zcar(t):
    if t >= T_RESET: return Z0 - V_UP * (END - t)         # the loop: a fresh ride ending where frame 1 begins
    return _Z[min(int(t * FPS), N - 1)] + OFF
def speed(t): return V_UP if t >= T_RESET else vel(t)
_A = [0.]                                                   # governor wheel angle (exaggerated ratio so the spin reads)
for i in range(1, N):
    t = (i - 1) / FPS
    _A.append(_A[-1] + (0 if T_TRIP <= t < T_RESET else speed(t) * 3.2 / GR) / FPS)
def gangle(t): return _A[min(int(t * FPS), N - 1)]
def fly(t):
    if T_TRIP <= t < T_RESET: return math.radians(50)
    return math.radians(5 + 34 * span(abs(speed(t)), .5, V_FALL))
def lift(t): return span(t, T_TRIP + .3, T_ENG) * (t < T_RESET)
print('car z: start %.2f, snap %.2f, halt %.2f' % (zcar(0), zcar(T_SNAP), zcar(T_HALT)), flush=True)

def place(o, a, b, r):
    d = b - a; o.location = (a + b) / 2; o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized() if d.length > 1e-6 else Vector((0, 0, 1)))
    o.scale = (1, 1, max(d.length, 1e-3))

SHOTS = {
    'wide': lambda t: (Vector((1.5, -5.2, zcar(t) - .4)), Vector((0, .3, zcar(t) + 2.2)), 19),
    'rails': lambda t: (Vector((1.7, -1.3, zcar(t) + .9)), Vector((RX, 0, zcar(t) + .2)), 30),
    'gov': lambda t: (Vector((GX + .5, GY - 1.75, GZ - .25)), Vector((GX, GY, GZ - .1)), 30),
    'weights': lambda t: (Vector((GX + .12, GY - .95, GZ + .08)), Vector((GX, GY, GZ)), 42),
    'fall': lambda t: (Vector((1.35, -3.3, zcar(t) + 2.6)), Vector((0, .3, zcar(t) + 1.1)), 22),
    'wedge': lambda t: (Vector((RX - .3, -.62, zcar(t) - .02)), Vector((RX + .02, -.02, zcar(t) - .18)), 48),
    'held': lambda t: (Vector((1.3, -2.9, zcar(t) + 1.2)), Vector((.2, .3, zcar(t) + .6)), 24),
}
PLAN = [
    (0, 'wide'), (at('problem', .95), 'wide'),
    (at('shaft', .05), 'wide'), (at('shaft', .5), 'rails'),
    (at('governor', 0), 'rails'), (at('governor', 0), 'gov'), (at('governor', .8), 'gov'),
    (at('secret', 0), 'gov'), (at('secret', .3), 'weights'),
    (at('fall', 0), 'weights'), (at('fall', 0), 'fall'), (at('fall', .5), 'fall'), (at('fall', .5), 'weights'),
    (at('grab', .2), 'weights'), (at('grab', .2), 'wedge'), (at('stop', .35), 'wedge'),
    (at('stop', .35), 'wedge'), (at('stop', .75), 'held'),
    (T_RESET, 'held'), (T_RESET, 'wide'), (END + 1, 'wide'),
]

def update(t):
    z = zcar(t); CAR.location = (0, 0, z)
    # hoist ropes: whole before the snap; after it the top halves whip up and the bottom halves go slack with the car
    zs = zcar(T_SNAP) + 2.8 + 2.5; snapped = T_SNAP <= t < T_RESET; age = max(t - T_SNAP, 0)
    for i, x in enumerate(RX4):
        top = Vector((x, 0, H)); low = Vector((x, 0, z + 2.72))
        if not snapped:
            mid = Vector((x, 0, zs if t < T_SNAP else z + 5.3)); place(ROPES_LO[i], low, mid, 1); place(ROPES_HI[i], mid, top, 1)
        else:
            up = zs + 2.6 * (1 - math.exp(-age * 2.5)); sw = .25 * math.sin(age * 6 + i) * math.exp(-age)
            place(ROPES_HI[i], Vector((x + sw, .05 * i, up)), top, 1)
            place(ROPES_LO[i], low, low + Vector((.5 * math.sin(age * 3 + i) * min(age, 1), .2 * math.cos(age * 2 + i), 1.6 - .9 * min(age, 1))), 1)
    # governor
    GOV.rotation_euler = (0, gangle(t), 0)
    for pv, s in FLY: pv.rotation_euler = (0, fly(t), 0)
    # governor cable: the car leg runs to the lever; marks move with the cable (frozen after the trip)
    attach = Vector((-.3, GY, z + 2.78 + .09 * lift(t)))
    place(CABLE_CAR, attach, Vector((GX + GR, GY, GZ)), 1)
    held = T_TRIP <= t < T_RESET                     # after the trip the cable is held still above the lever
    base = (zcar(T_TRIP) + 2.78) if held else attach.z
    for i, m in enumerate(MARKS):
        m.location = (-.3, GY, base + (i + 1) * 1.25); m.hide_render = m.location.z >= GZ - .35
    LEVP.rotation_euler = (0, -math.radians(22) * lift(t), 0); ROD.location = (-.05, .9, 1.25 + .06 * lift(t))
    for wdg in WEDGES:
        wdg.location.z = -.2 + .07 * lift(t); wdg.location.y = -.03 + .014 * lift(t)
    # sparks while the clamped car slides
    sliding = T_ENG <= t < T_HALT; wk.data.energy = 25 * sliding * (1 - span(t, T_ENG, T_HALT) * .7)
    wk.location = (RX, -.05, z - .25)
    for i, sp in enumerate(SPARKS):
        if not sliding: sp.hide_render = True; continue
        a = ((t - T_ENG) + i * .5 / len(SPARKS)) % .5; sd = math.sin(i * 12.9898) * 43758.5453; r1 = sd - math.floor(sd)
        sp.hide_render = False
        sp.location = Vector((RX - .02 - .3 * r1 * a, -.04 - .25 * a * (1 - r1), z - .28 + 1.2 * a - 4.9 * a * a))
    pos, look, lens = plan_camera(PLAN, SHOTS, t)
    shake = Vector((math.sin(t * 59), math.sin(t * 43), math.sin(t * 51))) * .02 * (snapped and t < T_HALT + .3) * (pos - look).length * .3
    cam.location = pos + shake + Vector((math.sin(t * .7), math.cos(t * .5), math.sin(t * .4) * .6)) * .006 * (pos - look).length
    tgt.location = look; cam.data.lens = lens; fill.location = (pos.x * .5, -6, pos.z + 1)

render(sc, TL, update)
