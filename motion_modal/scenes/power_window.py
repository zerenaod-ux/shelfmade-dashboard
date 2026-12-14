"""How It Ticks 3D: how a car power window goes up (2026-12-14, second 3D batch). Big object first: a car door whose glass
glides up at the press of a switch. Then the door skin turns see-through: a small motor spins a worm screw, the worm turns a
big toothed sector, the sector swings two arms crossed like scissors, and their tops push the glass up the rails until it hits
the seal and the motor stalls. Units are metres. Script: scripts/ht3d/power_window.json"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_common import *  # noqa: F401,F403

sc, TL = setup(); at = timeline_at(TL); FPS = TL.get('fps', 24); END = TL['seconds']
studio(sc, floor=(.18, .18, .2), back=(.04, .045, .06), size=2., power=1.25)
sc.view_settings.exposure = -.2

PAINT = mat('paint', (.55, .03, .03), .18, coat=1.); PB = PAINT.node_tree.nodes['Principled BSDF']; PAINT.use_backface_culling = False
try: PAINT.surface_render_method = 'BLENDED'
except Exception: pass
GLASS = mat('glass', (.6, .75, .85), .03, glass=.95, alpha=.55); TRIM = plastic('trim', (.02, .02, .025), .35); RUBM = mat('rubber', (.03, .03, .03), .8)
STEEL = brushed('steel', (.6, .61, .63), .3); ZINC = brushed('zinc', (.75, .74, .7), .35); MOTOR = plastic('motor', (.05, .05, .06), .4)
BRASS = mat('brass', (.85, .62, .22), .3, 1.); COPPER = mat('copper', (.85, .45, .25), .3, 1.); SW = plastic('switch', (.08, .08, .09), .3); LED = mat('led', (1., .6, .1), .3, emit=12.)

# ---------- the big object: the door (x along the car, -y is outside) ----------
box('door_skin', (0, 0, .62), (1.1, .07, .64), PAINT, .03, 2)
box('beltline', (0, -.005, .945), (1.06, .08, .02), TRIM, .006, 1)
for s in (-1, 1): box('frame%d' % s, (.53 * s, 0, 1.18), (.04, .05, .48), TRIM, .01, 1)
box('frametop', (0, 0, 1.42), (1.1, .05, .04), TRIM, .01, 1)
box('seal', (0, 0, 1.395), (1.02, .03, .015), RUBM, .005, 0)
box('handle', (.3, -.04, .8), (.16, .02, .035), TRIM, .01, 1)
box('mirror', (-.62, -.05, 1.0), (.16, .08, .1), PAINT, .03, 2)
box('armrest', (0, .07, .7), (.6, .1, .04), plastic('in', (.15, .14, .13), .6), .015, 1)
SWP = bpy.data.objects.new('switch_rocker', None); sc.collection.objects.link(SWP); SWP.location = (-.15, .07, .725)
s_ = box('switchcap', (0, 0, 0), (.03, .045, .012), SW, .004, 1); s_.parent = SWP; s_.matrix_parent_inverse = Matrix()
box('switchled', (-.15, .095, .725), (.006, .006, .006), LED, 0, 0)
for s in (-1, 1): box('rail%d' % s, (.33 * s, .0, .62), (.03, .02, .6), ZINC, .004, 0)
BODYP = mat('bodypaint', (.55, .03, .03), .18, coat=1.)
for s in (-1, 1):                       # the rest of the car around the door
    box('fender%d' % s, (.98 * s, .05, .55), (.84, .22, .6), BODYP, .05, 2)
    prim('torus', 'tire%d' % s, (1.05 * s, -.04, .33), (1, 1, 1), mat('tirem', (.02, .02, .02), .8), (math.radians(90), 0, 0), major_radius=.24, minor_radius=.09, major_segments=64, minor_segments=16)
    cyl('hubcap%d' % s, (1.05 * s, -.05, .33), .2, .06, STEEL, rot=(math.radians(90), 0, 0), verts=48)
box('rocker', (0, .03, .2), (2.6, .2, .16), TRIM, .03, 1)
box('roof', (0, .1, 1.46), (1.9, .3, .05), BODYP, .02, 1)
GL = box('glass', (0, 0, 0), (.62, .006, .44), GLASS, .01, 0)
CH = box('glass_channel', (0, 0, 0), (.64, .02, .02), STEEL, .004, 0)
# scissor arms, sector gear, worm and motor
L = .58; PX, PZ = -.22, .38
ARM_A = bpy.data.objects.new('lever_armA', None); sc.collection.objects.link(ARM_A); ARM_A.location = (PX, .01, PZ)
a = box('armA', (L / 2, 0, 0), (L, .008, .03), STEEL, .004, 0); a.parent = ARM_A; a.matrix_parent_inverse = Matrix()
SEC = bpy.data.objects.new('gear_sector', None); sc.collection.objects.link(SEC); SEC.location = (PX, .02, PZ)
for k in range(26):
    ang = math.radians(-150 + k * 4.2)
    tt = box('sectortooth%d' % k, (.1 * math.cos(ang), 0, .1 * math.sin(ang)), (.012, .006, .006), BRASS, 0, 0); tt.rotation_euler = (0, -ang, 0); tt.parent = SEC; tt.matrix_parent_inverse = Matrix()
sd = cyl('sectordisc', (0, 0, 0), .095, .005, BRASS, rot=(math.radians(90), 0, 0), verts=48); sd.parent = SEC; sd.matrix_parent_inverse = Matrix()
ARM_B = box('lever_armB', (0, 0, 0), (L, .008, .03), STEEL, .004, 0)
cyl('pivot_center', (0, 0, 0), .01, .03, ZINC, rot=(math.radians(90), 0, 0), verts=16); PIVC = bpy.data.objects['pivot_center']
box('slide_track', (PX + .3, .01, PZ - .01), (.6, .02, .01), ZINC, .002, 0)
WY = PZ - .118
WORM = bpy.data.objects.new('gear_worm', None); sc.collection.objects.link(WORM); WORM.location = (PX, .02, WY)
pts = [(-.04 + i * .0004, .011 * math.cos(i * .3), .011 * math.sin(i * .3)) for i in range(200)]
w = tube('wormthread', pts, .0025, STEEL); w.parent = WORM; w.matrix_parent_inverse = Matrix()
wc = cyl('wormcore', (0, 0, 0), .008, .085, STEEL, rot=(0, math.radians(90), 0), verts=16); wc.parent = WORM; wc.matrix_parent_inverse = Matrix()
cyl('motor_can', (PX + .1, .02, WY), .03, .1, MOTOR, rot=(0, math.radians(90), 0), verts=32, bevel=.006)
cyl('motor_cap', (PX + .155, .02, WY), .022, .012, COPPER, rot=(0, math.radians(90), 0), verts=32)
tube('motor_wire', [(PX + .16, .02, WY), (PX + .25, .03, WY + .05), (-.12, .06, .62), (-.15, .07, .72)], .003, plastic('wire', (.8, .1, .05), .4))
cam, tgt = camera(sc, 7.)

# ---------- motion: the scissor angle ----------
DN, UP = math.radians(9), math.asin(.52 / L)
KEYS = [(0, DN), (at('hook', .25), DN), (at('hook', .85), UP), (at('door', .15), UP), (at('door', .85), DN), (at('worm', .1), DN),
        (at('worm', 1), DN + .2), (at('secret', 1), DN + .5), (at('lift', .95), UP), (at('stop', .45), UP), (at('stop', 1), DN + .55),
        (at('loop', .7), DN), (END, DN)]
def th(t):
    for (a, va), (b, vb) in zip(KEYS, KEYS[1:]):
        if t <= b: return va + (vb - va) * ss((t - a) / max(b - a, 1e-6))
    return DN
def dth(t): return (th(t + .04) - th(t - .04)) / .08
N = int((END + 1) * FPS) + 2; _W = [0.]
for i in range(1, N): _W.append(_W[-1] + dth((i - 1) / FPS) * 45 / FPS)
def worm(t): return _W[min(int(t * FPS), N - 1)]
def skin_alpha(t): return 1 - .8 * span(t, at('door', .1), at('door', .45)) * (1 - span(t, at('loop', .3), at('loop', .75)))
def press(t): return 1. if abs(dth(t)) > .02 else 0.

C = Vector((0, 0, .85))
SHOTS = {
    'hero': lambda t: (Vector((-1.3 + .2 * span(t, 0, 2.5), -1.9, 1.05)), Vector((0, 0, 1.0)), 30),
    'switch': lambda t: (Vector((-.32, .32, .95)), Vector((-.15, .07, .72)), 45),
    'door': orbit(C, 2.0, .2, -25, 20, at('door', 0), at('door', 1), 30),
    'motor': dolly((-.05, -.6, .5), (-.12, -.45, .4), (PX + .08, .02, WY), at('motor', 0), at('motor', 1), 40, 48),
    'worm': lambda t: (Vector((PX + .05, -.28, WY + .06)), Vector((PX, .02, WY + .02)), 55),
    'secret': orbit(Vector((0, 0, .6)), 1.25, .1, 10, -25, at('secret', 0), at('secret', 1), 32),
    'lift': dolly((.5, -1.2, .6), (.3, -1.0, 1.1), (0, 0, .95), at('lift', 0), at('lift', 1), 30),
    'stop': lambda t: (Vector((.25, -.7, 1.45)), Vector((0, 0, 1.35)), 38),
    'wide': orbit(C, 2.1, .25, 30, -10, at('loop', 0), at('loop', .6), 30),
    'start': lambda t: SHOTS['hero'](0),
}
PLAN = [
    (0, 'hero'), (at('hook', .2), 'hero'), (at('hook', .2), 'switch'), (at('hook', .45), 'switch'), (at('hook', .45), 'hero'), (at('hook', 1), 'hero'),
    (at('door', 0), 'door'), (at('door', 1), 'door'),
    (at('motor', 0), 'motor'), (at('motor', 1), 'motor'),
    (at('worm', 0), 'worm'), (at('worm', 1), 'worm'),
    (at('secret', 0), 'secret'), (at('secret', 1), 'secret'),
    (at('lift', 0), 'lift'), (at('lift', 1), 'lift'),
    (at('stop', 0), 'stop'), (at('stop', 1), 'stop'),
    (at('loop', 0), 'wide'), (at('loop', .6), 'wide'), (END - .15, 'start'), (END + 1, 'start'),
]

def update(t):
    a = th(t); h = L * math.sin(a); s = L * math.cos(a)
    ARM_A.rotation_euler = (0, -a, 0); SEC.rotation_euler = (0, -a, 0)
    place_between(ARM_B, Vector((PX + s, .0, PZ)), Vector((PX, .0, PZ + h))); ARM_B.rotation_mode = 'QUATERNION'
    ARM_B.scale = (1, 1, 1); d = Vector((-s, 0, h)); ARM_B.rotation_quaternion = Vector((1, 0, 0)).rotation_difference(-d.normalized())
    PIVC.location = (PX + s / 2, .0, PZ + h / 2)
    top = PZ + h + .02; CH.location = (0, 0, top); GL.location = (0, 0, top + .22)
    WORM.rotation_euler = (worm(t), 0, 0)
    SWP.rotation_euler = (math.radians(12) * (1 if dth(t) > .02 else (-1 if dth(t) < -.02 else 0)), 0, 0)
    PB.inputs['Alpha'].default_value = skin_alpha(t)
    pos, look, lens = plan_camera(PLAN, SHOTS, t)
    dd = (pos - look).length; stall = at('stop', .4) < t < at('stop', .5)
    cam.location = pos + breathe(t, dd) + shake(t, .002 * dd) * stall; tgt.location = look; cam.data.lens = lens

render(sc, TL, update)
