"""How It Ticks 3D: how a parking gate arm knows a car is there (2026-12-14, second 3D batch, rendered free on CPU).
A car rolls up and the striped arm swings up. Replay: a wire loop under the road sends out a weak field (glowing rings); the
car's metal bends the field and the detector light turns green. The cabinet turns see-through: a motor turns a crank, the
crank pushes a rod that swings the arm, and a strong spring helps lift it (slow motion). The car drives on over a second loop
and the arm comes back down. Units are metres. Script: scripts/ht3d/gate_arm.json"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_common import *  # noqa: F401,F403

sc, TL = setup(); at = timeline_at(TL); FPS = TL.get('fps', 24); END = TL['seconds']
studio(sc, floor=(.2, .2, .21), back=(.16, .2, .26), size=4., power=1.)
sc.view_settings.exposure = -.2

ASPH = mat('asphalt', (.06, .06, .065), .85, bump=.25); PAINT = mat('roadpaint', (.95, .85, .2), .6)
YEL = plastic('cabinet', (.95, .68, .05), .3); YB = YEL.node_tree.nodes['Principled BSDF']; YEL.use_backface_culling = False
try: YEL.surface_render_method = 'BLENDED'
except Exception: pass
WHITE = plastic('white', (.94, .94, .92), .3); RED = plastic('red', (.85, .05, .04), .3); BLACK = plastic('black', (.03, .03, .035), .4)
STEEL = brushed('steel', (.72, .73, .75), .22); DARK = mat('dark', (.08, .08, .09), .4, .6)
COPPER = mat('copper', (.85, .42, .18), .3, 1.); WIRE_GLOW = mat('loopglow', (1., .55, .15), .4, emit=0.)
WG = WIRE_GLOW.node_tree.nodes['Principled BSDF']
CARP = mat('carpaint', (.08, .25, .7), .25, .3, coat=1.); GLASS = mat('carglass', (.05, .07, .09), .05, coat=1.)
TYRE = mat('tyre', (.02, .02, .02), .7); RIM = brushed('rim', (.8, .8, .82), .2)
LED = mat('led', (.9, .1, .05), .3, emit=3.); LB = LED.node_tree.nodes['Principled BSDF']
FIELD = mat('field', (.4, .8, 1.), .2, emit=2., alpha=.5); FB = FIELD.node_tree.nodes['Principled BSDF']

# ---------- the road (car drives along +y), the gate across it ----------
box('road', (0, 0, .01), (3.2, 22, .02), ASPH, .0, 0)
for y in range(-10, 11, 2): box('dash%d' % y, (0, y, .021), (.08, .9, .002), PAINT, 0, 0)
LOOPS = []
for k, y0 in enumerate((-1.7, 1.7)):
    pts = [(-1.0, y0 - .6, .023), (1.0, y0 - .6, .023), (1.0, y0 + .6, .023), (-1.0, y0 + .6, .023), (-1.0, y0 - .6, .023)]
    LOOPS.append(tube('loopwire%d' % k, pts, .018, WIRE_GLOW))
RINGS = []
for k in range(4):
    bpy.ops.mesh.primitive_torus_add(major_radius=1., minor_radius=.012, location=(0, -1.7, .05)); r = bpy.context.object
    r.name = 'fieldring%d' % k; r.data.materials.append(FIELD); r.scale = (1, .6, 1); RINGS.append(r)

# ---------- the cabinet and the arm ----------
CX = -2.0
CAB = box('cabinet', (CX, 0, .6), (.5, .5, 1.2), YEL, .03, 1)
box('cabinet_cap', (CX, 0, 1.22), (.56, .56, .05), BLACK, .01, 1)
box('base_plate', (CX, 0, .02), (.7, .7, .04), DARK, .01, 0)
PIV = Vector((CX + .3, 0, 1.0))
ARM = bpy.data.objects.new('gate_arm', None); sc.collection.objects.link(ARM); ARM.location = PIV
def on_arm(o): o.parent = ARM; o.matrix_parent_inverse = Matrix(); return o
on_arm(box('armbeam', (1.75, 0, 0), (3.5, .09, .12), WHITE, .02, 1))
for k in range(7): on_arm(box('stripe%d' % k, (.35 + k * .5, 0, 0), (.22, .095, .125), RED, .01, 0))
on_arm(cyl('arm_hub', (0, 0, 0), .11, .2, STEEL, rot=(math.radians(90), 0, 0), bevel=.01))
on_arm(box('arm_lever', (-.16, 0, -.0), (.3, .05, .05), STEEL, .01, 0))
# motor, crank, rod and spring inside the cabinet
MOT = cyl('motor', (CX - .05, .05, .35), .1, .22, DARK, rot=(math.radians(90), 0, 0), bevel=.01)
cyl('motor_cap', (CX - .05, .17, .35), .07, .04, COPPER, rot=(math.radians(90), 0, 0))
CR = bpy.data.objects.new('crank_wheel', None); sc.collection.objects.link(CR); CR.location = (CX - .05, -.1, .62)
def on_cr(o): o.parent = CR; o.matrix_parent_inverse = Matrix(); return o
on_cr(cyl('crankdisc', (0, 0, 0), .13, .03, STEEL, rot=(math.radians(90), 0, 0), bevel=.005))
on_cr(cyl('crank_pin', (.1, 0, 0), .018, .07, DARK, rot=(math.radians(90), 0, 0)))
for k in range(24):
    a = k * 2 * math.pi / 24
    t = on_cr(box('crank_tooth%d' % k, (.14 * math.cos(a), 0, .14 * math.sin(a)), (.02, .03, .02), STEEL, 0, 0)); t.rotation_euler = (0, -a, 0)
belt = tube('belt', [(CX - .05, -.1, .35), (CX - .05, -.1, .62)], .012, BLACK)
ROD = cyl('push_rod', (0, 0, 0), .016, 1., STEEL, verts=16)
coil = [(.035 * math.cos(a * .35), .035 * math.sin(a * .35), a / 180.) for a in range(0, 181)]
SPRING = tube('lift_spring', coil, .006, mat('springsteel', (.2, .22, .25), .25, 1.))
SP_BOT = Vector((CX + .12, .12, .08))
BOX = box('detector_box', (CX - .1, .18, .95), (.16, .08, .12), DARK, .01, 0)
LIGHT = ball('detector_led', LED, 16, .02); LIGHT.location = (CX - .1, .13, .98)

# ---------- the car ----------
CAR = bpy.data.objects.new('car', None); sc.collection.objects.link(CAR)
def on_car(o): o.parent = CAR; o.matrix_parent_inverse = Matrix(); return o
on_car(box('car_body', (0, 0, .55), (1.75, 4.2, .55), CARP, .12, 2))
on_car(box('car_cabin', (0, -.2, 1.02), (1.5, 2.1, .5), CARP, .12, 2))
on_car(box('car_windows', (0, -.2, 1.04), (1.52, 1.9, .38), GLASS, .1, 1))
WHEELS = []
for sx in (-1, 1):
    for sy in (-1.35, 1.35):
        w = bpy.data.objects.new('carwheel', None); sc.collection.objects.link(w); w.parent = CAR; w.matrix_parent_inverse = Matrix(); w.location = (sx * .82, sy, .34)
        t = cyl('tyre', (0, 0, 0), .34, .24, TYRE, rot=(0, math.radians(90), 0)); t.parent = w; t.matrix_parent_inverse = Matrix()
        r = cyl('rim', (sx * .02, 0, 0), .2, .25, RIM, rot=(0, math.radians(90), 0)); r.parent = w; r.matrix_parent_inverse = Matrix()
        WHEELS.append(w)
for sx in (-1, 1): on_car(ball('headlight', mat('hl', (1, .95, .8), .2, emit=4.), 16, .09)).location = (sx * .6, 2.1, .62)
cam, tgt = camera(sc, 11.)

# ---------- timing ----------
T_UP1 = (at('hook', .5), at('hook', .85))
T_UP2 = (at('motor', .35), at('secret', .95))
T_DN = (at('down', .2), at('down', .9))
def arm_angle(t):
    if t < at('loop_wire', 0): return 90 * span(t, *T_UP1)
    if t < T_DN[0]: return 90 * span(t, *T_UP2)
    return 90 * (1 - span(t, *T_DN))
def car_y(t):
    if t < at('loop_wire', 0): return -9 + 7.3 * span(t, 0, at('hook', .45))
    if t < at('pass', 0): return -9 + 7.3 * span(t, at('loop_wire', .05), at('detect', .3))
    if t < at('down', 0): return -1.7 + 9 * span(t, at('pass', .1), at('pass', 1))
    return 7.3 + 5 * span(t, at('down', 0), at('down', .6))
def field_on(t): return 1. if t >= at('loop_wire', .2) else 0.
def detect(t):
    y = car_y(t); return (abs(y + 1.7) < 1.2) or (t > at('pass', .4) and abs(y - 1.7) < 1.6 and t < at('down', .3))
def shell_alpha(t): return 1 - .85 * span(t, at('motor', 0), at('motor', .3)) * (1 - span(t, at('pass', 0), at('pass', .4)))

C = Vector((0, 0, .6))
SHOTS = {
    'hero': lambda t: (Vector((5.5 - .6 * span(t, 0, 3), -7.5, 2.0)), Vector((-.6, -.5, 1.0)), 32),
    'gate': lambda t: (Vector((3.6, -3.2, 1.2)), Vector((-.6, 0, 1.4)), 30),
    'top': lambda t: (Vector((.3, -2.6, 9.5)), Vector((0, -1.2, 0)), 30),
    'loopclose': dolly((2.2, -4.4, 1.4), (1.5, -3.6, 1.0), (0, -1.7, .05), at('loop_wire', .3), at('loop_wire', 1), 28, 34),
    'detect': orbit(Vector((0, -1.7, .4)), 4.2, 1.8, -60, -20, at('detect', 0), at('detect', 1), 30),
    'cabinet': dolly((-.6, -1.9, 1.1), (-1.1, -1.3, .9), (CX, -.05, .65), at('motor', 0), at('motor', 1), 32, 40),
    'secret': orbit(Vector((CX, 0, .7)), 1.6, .3, -35, 35, at('secret', 0), at('secret', 1), 34),
    'pass': lambda t: (Vector((4.5, 6.5, 1.5)), Vector((0, 0, .9)), 28),
    'down': lambda t: (Vector((3.8, -3.0, 1.5)), Vector((-.2, 0, 1.4)), 26),
    'wide': orbit(C, 9.5, 2.4, 25, -35, at('loop', 0), at('loop', .7), 30),
    'start': lambda t: SHOTS['hero'](0),
}
PLAN = [
    (0, 'hero'), (at('hook', .45), 'hero'), (at('hook', .45), 'gate'), (at('hook', 1), 'gate'),
    (at('loop_wire', 0), 'top'), (at('loop_wire', .3), 'top'), (at('loop_wire', .3), 'loopclose'), (at('loop_wire', 1), 'loopclose'),
    (at('detect', 0), 'detect'), (at('detect', 1), 'detect'),
    (at('motor', 0), 'cabinet'), (at('motor', 1), 'cabinet'),
    (at('secret', 0), 'secret'), (at('secret', 1), 'secret'),
    (at('pass', 0), 'pass'), (at('pass', 1), 'pass'),
    (at('down', 0), 'down'), (at('down', 1), 'down'),
    (at('loop', 0), 'wide'), (at('loop', .7), 'wide'), (END - .15, 'start'), (END + 1, 'start'),
]

def update(t):
    ts = slow(t, at('secret', .15), at('secret', .8), .4)      # the arm lift plays slower in "the secret"
    A = math.radians(arm_angle(ts))
    ARM.rotation_euler = (0, -A, 0)
    c = A * 2.2; CR.rotation_euler = (0, -c, 0)
    MOT.rotation_euler = (math.radians(90), 0, c * 6)
    pin = Vector(CR.location) + Vector((.1 * math.cos(c), 0, .1 * math.sin(c)))
    lev = PIV + Vector((-.3 * math.cos(A), 0, -.3 * math.sin(A)))   # the short lever on the other side of the hub
    place_between(ROD, pin, lev); ROD.scale = (1, 1, ROD.scale.z)
    sp_top = PIV + Vector((-.22 * math.cos(A), .12, -.22 * math.sin(A)))
    d = sp_top - SP_BOT; SPRING.location = SP_BOT; SPRING.rotation_mode = 'QUATERNION'
    SPRING.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized()); SPRING.scale = (1, 1, d.length)
    y = car_y(t); CAR.location = (0, y, 0)
    for w in WHEELS: w.rotation_euler = (y / .34, 0, 0)
    f = field_on(t); WG.inputs['Emission Strength'].default_value = 3. * f + 2. * f * detect(t)
    for k, r in enumerate(RINGS):
        u = (t * .6 + k / 4) % 1.
        bend = .55 if detect(t) and abs(y + 1.7) < 1.2 else 1.
        r.scale = (.5 + 1.1 * u, (.3 + .7 * u) * bend, 1); r.location.z = .05 + .5 * u * f
        r.hide_render = f < .5 or t > at('motor', 0)
    FB.inputs['Alpha'].default_value = .5
    on = detect(t); LB.inputs['Base Color'].default_value = (.1, .9, .2, 1) if on else (.9, .1, .05, 1)
    LB.inputs['Emission Color'].default_value = LB.inputs['Base Color'].default_value
    YB.inputs['Alpha'].default_value = shell_alpha(t)
    pos, look, lens = plan_camera(PLAN, SHOTS, t)
    dd = (pos - look).length; hit = (T_UP1[1] < t < T_UP1[1] + .12) or (T_DN[1] < t < T_DN[1] + .12)
    cam.location = pos + breathe(t, dd) + shake(t, .004 * dd) * hit; tgt.location = look; cam.data.lens = lens

render(sc, TL, update)
