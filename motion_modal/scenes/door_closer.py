"""How It Ticks 3D: the door closer (2026-12-14). Big object first: a heavy walnut door in a warm hallway swings shut
fast, then suddenly slows and clicks closed. Then the micro secret: the metal box at the top turns see-through to show
the spring, the rack-and-pinion piston, the oil, and the tiny hole the oil must squeeze through.
Units are metres. The hinge is at the origin; the door opens toward the camera (-y). Script: scripts/ht3d/door_closer.json"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_common import *  # noqa: F401,F403

sc, TL = setup(); at = timeline_at(TL); FPS = TL.get('fps', 24); END = TL['seconds']
sky(sc, .12, 25, 200); sc.view_settings.exposure = -1.7

# ---------- materials ----------
def woodmat(name, c0, c1, scale=2.5, rough=.45):
    m = mat(name, c1, rough, coat=.25); n = m.node_tree
    wv = n.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'Z'; wv.inputs['Scale'].default_value = scale
    wv.inputs['Distortion'].default_value = 8; wv.inputs['Detail'].default_value = 4
    r = n.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = (*c0, 1); r.color_ramp.elements[1].color = (*c1, 1)
    n.links.new(wv.outputs['Fac'], r.inputs['Fac']); n.links.new(r.outputs['Color'], n.nodes['Principled BSDF'].inputs['Base Color'])
    return m
WALNUT = woodmat('walnut', (.09, .04, .02), (.28, .14, .06))
FLOOR = woodmat('floor', (.25, .14, .07), (.45, .28, .14), 1.2, .35)
WALL = mat('wall', (.38, .45, .36), .9, bump=.05); WHITE = mat('trim', (.85, .83, .78), .4)
ROOM = mat('room', (.8, .62, .42), .85); RUG = mat('rug', (.45, .08, .06), .95, bump=.4)
BRASS = mat('brass', (.85, .6, .28), .3, 1.); ALU = mat('alu', (.78, .79, .8), .32, 1.); STEEL = mat('steel', (.62, .63, .65), .3, 1.)
BLACK = mat('blackarm', (.03, .03, .035), .35, .6); OIL = mat('oil', (.9, .42, .03), .1, alpha=.5)
BLUED = mat('blued', (.08, .12, .3), .3, 1.)
DROP = mat('drop', (1., .62, .1), .1, emit=1.5); POT = mat('pot', (.55, .25, .14), .7); LEAF = mat('leaf', (.06, .3, .08), .6)
FRAME = mat('frame', (.12, .08, .04), .4); ART = mat('art', (.2, .35, .6), .6, emit=.15)
CASE = mat('case', (.78, .79, .8), .32, 1.); cb = CASE.node_tree.nodes['Principled BSDF']; CASE.blend_method = 'BLEND'

# ---------- the hallway (wall at y = 0 with the door opening x 0..0.9, z 0..2.1) ----------
prim('plane', 'floor', (0, -1, 0), (6, 5, 1), FLOOR)
box('wall_l', (-1.55, .06, 1.4), (3.1, .12, 2.8), WALL, .005, 0)
box('wall_r', (2.45, .06, 1.4), (3.1, .12, 2.8), WALL, .005, 0)
box('wall_top', (.45, .06, 2.45), (.9, .12, .7), WALL, .005, 0)
for x0, w in ((-1.55, 3.1), (2.45, 3.1)): box('skirt%.1f' % x0, (x0, -.01, .06), (w, .02, .12), WHITE, .005, 0)
box('casing_l', (-.05, -.015, 1.075), (.1, .03, 2.15), WHITE, .01, 0); box('casing_r', (.95, -.015, 1.075), (.1, .03, 2.15), WHITE, .01, 0)
box('casing_t', (.45, -.015, 2.15), (1.1, .03, .1), WHITE, .01, 0)
# the bright room beyond the door, seen when it opens
box('roomwall', (.45, 3.5, 1.4), (4, .1, 2.8), ROOM, .01, 0)
box('window', (.6, 3.44, 1.5), (1.0, .02, 1.2), mat('glow', (1., .92, .75), .5, emit=3.), 0, 0)
box('roomwall_l', (-1.2, 1.8, 1.4), (.1, 3.5, 2.8), ROOM, .01, 0); box('roomwall_r', (2.1, 1.8, 1.4), (.1, 3.5, 2.8), ROOM, .01, 0)
box('roomceil', (.45, 1.8, 2.8), (3.5, 3.5, .05), WHITE, .01, 0); box('hallceil', (.45, -2.5, 2.8), (6, 5, .05), WHITE, .01, 0)
bpy.ops.object.light_add(type='AREA', location=(.45, 1.5, 2.7)); bpy.context.object.data.energy = 160; bpy.context.object.data.size = 1.5; bpy.context.object.data.color = (1., .88, .7)
# props: a rug, a plant, a framed picture, coat hooks
box('rug', (.45, -1.3, .006), (1.4, 1.0, .012), RUG, .005, 0)
cyl('pot', (1.45, -.35, .18), .16, .36, POT, verts=48, bevel=.01)
for k in range(9):
    a = k * 2.4; l = prim('uv_sphere', 'leaf%d' % k, (1.45 + .14 * math.cos(a), -.35 + .14 * math.sin(a), .5 + .05 * (k % 3)), (.08, .05, .2), LEAF, segments=16, ring_count=8)
box('picframe', (-.9, -.02, 1.55), (.55, .03, .7), FRAME, .01, 0); box('picture', (-.9, -.04, 1.55), (.47, .01, .62), ART, .002, 0)
box('hookrail', (1.7, -.02, 1.7), (.6, .03, .06), FRAME, .01, 0)
for k in range(3): cyl('hook%d' % k, (1.5 + .2 * k, -.07, 1.7), .012, .1, BRASS, (math.radians(90), 0, 0))

# ---------- THE BIG OBJECT: the door, pivoting on an empty at the hinge ----------
DOOR = bpy.data.objects.new('door', None); sc.collection.objects.link(DOOR)
def dpart(o): parent_keep(o, DOOR); return o
dpart(box('slab', (.45, -.025, 1.05), (.88, .05, 2.08), WALNUT, .006, 0))
for (zc, h) in ((1.55, .8), (.55, .8)): dpart(box('panel%.1f' % zc, (.45, -.052, zc), (.62, .006, h), WALNUT, .01, 0))
dpart(cyl('knob_rose', (.8, -.06, 1.0), .03, .015, BRASS, (math.radians(90), 0, 0)))
dpart(prim('uv_sphere', 'knob', (.8, -.1, 1.0), (.03, .035, .03), BRASS, segments=32, ring_count=16))
for zc in (.25, 1.85): dpart(cyl('hinge%.2f' % zc, (0, -.02, zc), .012, .1, BRASS))

# ---------- THE MICRO THING: the closer on the door top (door-local: u along the door, v across, z up) ----------
U0, U1, VC, ZC = .10, .40, -.09, 1.99      # the box spans u 0.10..0.40, centre v -0.09, z 1.99
case = dpart(box('case', ((U0 + U1) / 2, VC, ZC), (U1 - U0 + .02, .07, .075), CASE, .008, 1))
dpart(box('mount', ((U0 + U1) / 2, -.053, ZC), (U1 - U0 - .02, .006, .06), ALU, .002, 0))
XA = (0, math.radians(90), 0)               # cylinders along u
dpart(cyl('tube', (.27, VC, ZC), .021, .24, OIL, XA, 48))            # the oil-filled tube
dpart(cyl('tubewall', (.27, VC, ZC), .0225, .245, mat('glasswall', (.9, .9, .9), .05, alpha=.12), XA, 48))
PIN = dpart(cyl('pinion', (.135, VC, ZC), .014, .04, BRASS, (0, 0, 0), 32))   # pinion, axis z
for k in range(12):
    a = k * 2 * math.pi / 12
    t = box('pt%d' % k, (.135 + .016 * math.cos(a), VC + .016 * math.sin(a), ZC), (.006, .004, .036), BRASS, .001, 0, rot=(0, 0, a)); parent_keep(t, PIN)
dpart(cyl('spindle', (.135, VC, ZC + .045), .006, .04, STEEL))
PIST = bpy.data.objects.new('piston_rig', None); sc.collection.objects.link(PIST); parent_keep(PIST, DOOR)
for o in (cyl('piston', (.19, VC, ZC), .02, .03, STEEL, XA, 48), box('rack', (.17, VC + .019, ZC), (.06, .006, .012), BRASS, .001, 0)):
    parent_keep(o, PIST)
for k in range(8): parent_keep(box('rt%d' % k, (.145 + .007 * k, VC + .016, ZC), (.003, .005, .012), BRASS, .0005, 0), PIST)
# the spring between the piston and the far end (a coil along u; rebuilt each frame as it squeezes)
scv = bpy.data.curves.new('spring', 'CURVE'); scv.dimensions = '3D'; scv.bevel_depth = .0022; scv.bevel_resolution = 3
ssp = scv.splines.new('POLY'); NSP = 240; ssp.points.add(NSP - 1)
SPRING = bpy.data.objects.new('spring', scv); sc.collection.objects.link(SPRING); SPRING.data.materials.append(BLUED); parent_keep(SPRING, DOOR)
def set_spring(u0, u1):
    for i in range(NSP):
        f = i / (NSP - 1); a = f * 2 * math.pi * 9
        ssp.points[i].co = (u0 + (u1 - u0) * f, VC + .016 * math.cos(a), ZC + .016 * math.sin(a), 1)
# the tiny hole: a thin channel under the tube, a speed screw at the end, and amber drops streaming through
dpart(cyl('channel', (.27, VC + .026, ZC - .03), .004, .26, mat('changlass', (.9, .9, .9), .05, glass=.95), XA, 24))
dpart(cyl('orifice', (.39, VC + .026, ZC - .03), .0012, .012, BLACK, XA, 16))
dpart(cyl('screw', (.405, VC + .026, ZC - .03), .006, .01, BRASS, XA, 24))
dpart(cyl('channel2', (.27, VC - .026, ZC - .03), .005, .26, mat('changlass2', (.9, .9, .9), .05, glass=.95), XA, 24))
DROPS = [dpart(prim('uv_sphere', 'drop%d' % k, (0, 0, 0), (.003, .003, .003), DROP, segments=12, ring_count=6)) for k in range(22)]
DROPS2 = [dpart(prim('uv_sphere', 'dropb%d' % k, (0, 0, 0), (.0038, .0038, .0038), DROP, segments=12, ring_count=6)) for k in range(14)]
# the arm: two black links from the spindle to a bracket on the frame head (solved every frame)
F = Vector((.32, -.07, ZC + .06)); box('bracket', (.32, -.04, ZC + .06), (.07, .06, .03), BLACK, .004, 0)
L1, L2 = .2, .24
ARM1 = box('arm1', (0, 0, 0), (1, .018, .01), BLACK, .003, 0); ARM2 = box('arm2', (0, 0, 0), (1, .016, .009), BLACK, .003, 0)
ELB = cyl('elbow', (0, 0, 0), .011, .018, STEEL)
def bar(o, a, b):
    d = b - a; o.location = (a + b) / 2; o.rotation_euler = (0, 0, math.atan2(d.y, d.x)); o.scale = (d.length, 1, 1)

# ---------- lights ----------
bpy.ops.object.light_add(type='AREA', location=(.4, -1.6, 2.75)); ceil = bpy.context.object; ceil.data.energy = 220; ceil.data.size = 1.2
ceil.data.color = (1., .85, .65)
bpy.ops.object.light_add(type='AREA', location=(.5, 3.0, 1.6), rotation=(math.radians(90), 0, 0)); bpy.context.object.data.energy = 300; bpy.context.object.data.size = 1.5
bpy.ops.object.light_add(type='POINT', location=(0, 0, 0)); key = bpy.context.object; key.data.shadow_soft_size = .1; key.data.color = (1., .95, .85)
cam, tgt = camera(sc, 6.)
cam.constraints.clear(); cam.rotation_mode = 'QUATERNION'   # aimed by hand so it can roll 90 degrees for the long box

# ---------- motion ----------
def door_deg(t):
    # frame 1: the door is rushing shut from 80 degrees, then brakes hard and creeps, then clicks
    a = 80 - 45 * span(t, 0, at('problem', .22)) - 32 * span(t, at('problem', .22), at('problem', .9)) - 3 * span(t, at('problem', .93), at('problem', .97))
    a += 85 * span(t, at('spring', .1), at('spring', .6))
    a -= 25 * span(t, at('piston', .1), at('piston', 1)) + 20 * span(t, at('secret', 0), at('secret', 1)) + 28 * span(t, at('slow', 0), at('slow', 1))
    a -= 12 * span(t, at('latch', .4), at('latch', .55))
    a += 80 * span(t, at('loop', .45), at('loop', .97))
    return max(a, 0)
def closing_rate(t, dt=.05): return max(door_deg(t - dt) - door_deg(t), 0) / dt   # degrees per second
def local(t, v):
    th = math.radians(door_deg(t)); c, s = math.cos(th), math.sin(th)
    return Vector((v[0] * c + v[1] * s, -v[0] * s + v[1] * c, v[2]))
CENTER = ((U0 + U1) / 2, VC, ZC)
SHOTS = {
    'wide': lambda t: (Vector((1.75, -3.3, 1.45)), Vector((.45, 0, 1.25)), 24),
    'near': lambda t: (local(t, (.55, -.95, 1.85)), local(t, (.28, VC, ZC)), 28),
    'box': lambda t: (local(t, (.25, -.45, ZC - .05)), local(t, CENTER), 42),
    'spring': lambda t: (local(t, (.3, -.34, ZC - .04)), local(t, (.3, VC, ZC)), 52),
    'pinion': lambda t: (local(t, (.17, -.3, ZC - .03)), local(t, (.18, VC, ZC)), 55),
    'hole': lambda t: (local(t, (.36, -.2, ZC - .07)), local(t, (.36, VC + .026, ZC - .03)), 70),
    'latch': lambda t: (Vector((1.1, -1.5, 1.6)), Vector((.55, 0, 1.5)), 26),
}
PLAN = [
    (0, 'wide'), (at('problem', .95), 'wide'),
    (at('xray', 0), 'wide'), (at('xray', .55), 'near'), (at('xray', .8), 'box'),
    (at('spring', .05), 'box'), (at('spring', .5), 'spring'),
    (at('piston', 0), 'spring'), (at('piston', .4), 'pinion'),
    (at('secret', 0), 'pinion'), (at('secret', .35), 'hole'),
    (at('slow', .2), 'hole'), (at('slow', .6), 'box'),
    (at('latch', .1), 'box'), (at('latch', .1), 'latch'),
    (at('loop', .1), 'latch'), (at('loop', .1), 'wide'), (END + 1, 'wide'),
]
ARMZ = ZC + .06
def update(t):
    th = door_deg(t); DOOR.rotation_euler = (0, 0, -math.radians(th))
    travel = .075 * th / 90.                                     # door open -> rack pushes the piston into the spring
    PIST.location = (travel, 0, 0); PIN.rotation_euler = (0, 0, travel / .016)
    set_spring(.205 + travel, .385)
    seethru = span(t, at('xray', .55), at('xray', .9)) * (1 - span(t, at('latch', .05), at('latch', .1)) + span(t, at('latch', .65), at('latch', .8))) * (1 - span(t, at('loop', .05), at('loop', .3)))
    cb.inputs['Alpha'].default_value = 1 - .93 * min(seethru, 1)
    rate = closing_rate(t); flow = min(rate / 8., 1.) * min(seethru * 1.5, 1)
    clock = t * (.6 + 2.2 * flow)
    for k, d in enumerate(DROPS):            # drops squeeze along the thin channel toward the tiny hole (toward +u)
        f = (k / len(DROPS) + clock * .5) % 1.
        d.location = (.15 + .25 * f, VC + .026, ZC - .03); d.hide_render = flow < .05
        s = .003 * (0.6 if f > .92 else 1.); d.scale = (s / .003,) * 3
    fast = span(t, at('latch', .38), at('latch', .45)) * (1 - span(t, at('latch', .58), at('latch', .65)))
    for k, d in enumerate(DROPS2):           # the second, bigger hole opens only for the last push
        f = (k / len(DROPS2) + t * 3.) % 1.
        d.location = (.15 + .25 * f, VC - .026, ZC - .03); d.hide_render = fast < .1
    P = local(t, (.135, VC, ARMZ)); dx, dy = F.x - P.x, F.y - P.y; d = min(math.hypot(dx, dy), L1 + L2 - 1e-4)
    a = (L1 * L1 - L2 * L2 + d * d) / (2 * d); h = math.sqrt(max(L1 * L1 - a * a, 0)); ux, uy = dx / d, dy / d
    E = Vector((P.x + ux * a + uy * h, P.y + uy * a - ux * h, ARMZ))  # elbow bends out, away from the wall
    bar(ARM1, Vector((P.x, P.y, ARMZ)), E); bar(ARM2, E, Vector((F.x, F.y, ARMZ))); ELB.location = E
    key.location = local(t, (.3, -.2, ZC + .08)); key.data.energy = 4 + 10 * min(seethru, 1)
    ceil.data.energy = 220 * (1 - .6 * min(seethru, 1))   # the hallway dims a little so the see-through box stands out
    pos, look, lens = plan_camera(PLAN, SHOTS, t)
    click = math.exp(-max(t - at('latch', .55), 0) * 9) * (t > at('latch', .55))
    shake = Vector((math.sin(t * 57), 0, math.sin(t * 43))) * .004 * click
    cam.location = pos + shake + Vector((math.sin(t * .6), math.cos(t * .45), math.sin(t * .35) * .5)) * .01 * (pos - look).length
    tgt.location = look; cam.data.lens = lens
    # inside the box the camera rolls 90 degrees, so the long closer runs top to bottom and fills the tall frame
    micro = span(t, at('xray', .6), at('xray', .85)) * (1 - span(t, at('latch', .1), at('latch', .1001)))
    d = (look - cam.location).normalized(); cam.rotation_quaternion = Quaternion(d, math.radians(90) * micro) @ d.to_track_quat('-Z', 'Y')
    cam.data.dof.aperture_fstop = 6 + 8 * micro

render(sc, TL, update)
