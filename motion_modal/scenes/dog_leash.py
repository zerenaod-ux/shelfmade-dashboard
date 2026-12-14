"""How It Ticks 3D: how a retractable dog leash reels itself in (2026-12-14, second 3D batch). Big object first: a dog runs
off and the cord flies out of the handle, then the dog comes back and the cord zips home. Then the handle turns see-through:
the spool spins, the flat spiral spring behind it winds tighter, the brake button drops a tooth into the spool's notches
(slow motion), and the spring reels the slack cord back in. Units are metres. Script: scripts/ht3d/dog_leash.json"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_common import *  # noqa: F401,F403

sc, TL = setup(); at = timeline_at(TL); FPS = TL.get('fps', 24); END = TL['seconds']
studio(sc, floor=(.28, .34, .22), back=(.08, .1, .12), size=2.4, power=1.2)
sc.view_settings.exposure = -.2

SHELLM = plastic('shell', (.9, .25, .1), .35); SHB = SHELLM.node_tree.nodes['Principled BSDF']; SHELLM.use_backface_culling = False
try: SHELLM.surface_render_method = 'BLENDED'
except Exception: pass
GRIP = plastic('grip', (.05, .05, .055), .6); SPOOLM = plastic('spool', (.95, .8, .2), .35); CORD = mat('cord', (.1, .3, .95), .5, bump=.3)
STEEL = brushed('steel', (.7, .71, .73), .22); BTN = plastic('btn', (.08, .08, .09), .45); RED = plastic('red', (.8, .08, .05), .3)
FUR = mat('fur', (.8, .5, .2), .7, bump=.15); FUR2 = mat('fur2', (.95, .88, .75), .7, bump=.1); NOSE = plastic('nose', (.02, .02, .02), .25)
COLLAR = plastic('collar', (.8, .1, .1), .4)

# ---------- the handle (spool axis along x; cord leaves the nose toward -y) ----------
HZ = 1.0
HAND = bpy.data.objects.new('pup_handle', None); sc.collection.objects.link(HAND); HAND.location = (0, 0, HZ)
def on_h(o): o.parent = HAND; o.matrix_parent_inverse = Matrix(); return o
on_h(box('case', (0, 0, 0), (.06, .13, .13), SHELLM, .03, 2))
on_h(box('gripbar', (0, .1, -.02), (.05, .05, .13), GRIP, .02, 1))
on_h(box('gripbottom', (0, .05, -.075), (.05, .13, .03), GRIP, .012, 1))
on_h(cyl('nose', (0, -.07, -.03), .012, .02, GRIP, rot=(math.radians(90), 0, 0), verts=24))
BP = on_h(bpy.data.objects.new('button', None)); sc.collection.objects.link(BP); BP.location = (0, .02, .068)
b = box('btn', (0, 0, 0), (.035, .05, .02), BTN, .008, 1); b.parent = BP; b.matrix_parent_inverse = Matrix()
SPOOL = on_h(bpy.data.objects.new('spool', None)); sc.collection.objects.link(SPOOL); SPOOL.location = (0, 0, 0); SPOOL.rotation_mode = 'XYZ'
XA = (0, math.radians(90), 0)
def on_s(o): o.parent = SPOOL; o.matrix_parent_inverse = Matrix(); return o
on_s(cyl('hubspool', (0, 0, 0), .018, .036, SPOOLM, XA, 32))
on_s(cyl('flange_in', (-.019, 0, 0), .052, .004, SPOOLM, XA, 64)); on_s(cyl('flange_out', (.019, 0, 0), .052, .004, xray('fl', (.9, .95, 1.), .18), XA, 64))
for k in range(16):                                         # notches on the outer flange rim
    a = k * 2 * math.pi / 16
    on_s(box('notch%d' % k, (.022, .05 * math.sin(a), .05 * math.cos(a)), (.006, .008, .01), SPOOLM, .001, 0)).rotation_euler = (-a, 0, 0)
WIND = on_h(cyl('cordwound', (0, 0, 0), 1., .032, CORD, XA, 48))
PIV = on_h(bpy.data.objects.new('pawl_pivot', None)); sc.collection.objects.link(PIV); PIV.location = (.022, .035, .058)
pw = box('pawl', (0, -.012, -.008), (.006, .03, .008), RED, .002, 0); pw.parent = PIV; pw.matrix_parent_inverse = Matrix()
SPR = on_h(bpy.data.objects.new('spring_rot', None)); sc.collection.objects.link(SPR); SPR.location = (-.026, 0, 0)
pts = [(0, (.006 + a * .00006) * math.cos(a * .12), (.006 + a * .00006) * math.sin(a * .12)) for a in range(0, 650)]
sp = tube('spring', pts, .0009, STEEL); sp.parent = SPR; sp.matrix_parent_inverse = Matrix()
on_h(cyl('springcase', (-.026, 0, 0), .047, .004, xray('sc', (.8, .85, 1.), .2), XA, 48))
CORD_OUT = cyl('pup_line', (0, 0, 0), .0035, 1, CORD, verts=10)

# ---------- the dog (simple and friendly) ----------
DOG = bpy.data.objects.new('pup', None); sc.collection.objects.link(DOG)
def on_d(o, p=DOG): o.parent = p; o.matrix_parent_inverse = Matrix(); return o
body = on_d(ball('pupbody', FUR, 32, 1.)); body.scale = (.12, .24, .12); body.location = (0, 0, .36)
on_d(ball('pupbelly', FUR2, 24, 1.)).scale = (.1, .18, .08); bpy.data.objects['pupbelly'].location = (0, -.02, .3)
HEAD = on_d(bpy.data.objects.new('pup_head', None)); sc.collection.objects.link(HEAD); HEAD.location = (0, -.26, .5)
hd = on_d(ball('pupskull', FUR, 32, .1), HEAD); on_d(ball('pupsnout', FUR2, 24, 1.), HEAD).scale = (.055, .08, .05); bpy.data.objects['pupsnout'].location = (0, -.08, -.03)
on_d(ball('pupnose', NOSE, 12, .018), HEAD).location = (0, -.155, -.01)
for s in (1, -1):
    on_d(ball('pupeye%d' % s, NOSE, 12, .013), HEAD).location = (.04 * s, -.085, .035)
    e = on_d(ball('pupear%d' % s, FUR, 16, 1.), HEAD); e.scale = (.03, .05, .08); e.location = (.075 * s, .0, .01); e.rotation_euler = (.3, .5 * s, 0)
on_d(prim('torus', 'pupcollar', (0, -.2, .45), (1, 1, 1), COLLAR, rot=(math.radians(70), 0, 0), major_radius=.07, minor_radius=.012), DOG)
LEGS = []
for i, (x, y) in enumerate(((.07, -.15), (-.07, -.15), (.07, .15), (-.07, .15))):
    p = on_d(bpy.data.objects.new('pup_hip%d' % i, None)); sc.collection.objects.link(p); p.location = (x, y, .33)
    l = on_d(cyl('pupleg%d' % i, (0, 0, -.15), .028, .3, FUR, verts=16), p); on_d(ball('puppaw%d' % i, FUR2, 12, .032), p).location = (0, -.01, -.3)
    LEGS.append(p)
TP = on_d(bpy.data.objects.new('pup_tail', None)); sc.collection.objects.link(TP); TP.location = (0, .23, .44)
tl_ = on_d(cyl('puptail', (0, 0, .08), .018, .17, FUR, verts=12), TP)
cam, tgt = camera(sc, 6.)

# ---------- cord length L(t) ----------
KEYS = [(0, .6), (at('hook', .1), .6), (at('hook', .55), 3.2), (at('hook', .66), 3.2), (at('hook', 1), .7),
        (at('pull', 0), .7), (at('pull', 1), 3.0), (at('spring', 1), 3.6), (at('brake', .3), 3.6),
        (at('release', 1), 3.6), (at('rewind', .1), 3.6), (at('rewind', .9), .7), (END, .6)]
def L(t):
    for (a, la), (b, lb) in zip(KEYS, KEYS[1:]):
        if t <= b: return la + (lb - la) * ss((t - a) / max(b - a, 1e-6))
    return KEYS[-1][1]
T_BRK = at('brake', .3)
def button(t): return span(t, at('brake', .12), at('brake', .25)) * (1 - span(t, at('release', .2), at('release', .4)))
def pawl(t):                                   # slow motion as the tooth drops in
    return span(t, at('brake', .2), at('brake', .55))
def shell_alpha(t):
    return 1 - .85 * span(t, at('handle', .15), at('handle', .5)) * (1 - span(t, at('loop', .3), at('loop', .75)))
RW = .044
def wound_r(t): return .02 + .026 * (1 - (L(t) - .6) / 3.2)
def spool_ang(t): return -(L(t) - .6) / .032

def dog_pos(t):
    l = L(t); return Vector((.12 * math.sin(t * .6), -.07 - l - .2, 0))
def dvel(t): return (L(t + .05) - L(t - .05)) / .1

HP = Vector((0, 0, HZ))
SHOTS = {
    'hero': lambda t: (Vector((1.1, .9, 1.25)), (HP * .5 + dog_pos(t) * .5) + Vector((0, 0, .3)), 26),
    'chase': lambda t: (dog_pos(t) + Vector((.9, -.9, .45)), dog_pos(t) + Vector((0, .2, .3)), 30),
    'handle': orbit(HP, .5, .05, 60, 120, at('handle', 0), at('handle', 1), 45),
    'spin': lambda t: (HP + Vector((.32, -.18, .08)), HP + Vector((0, -.01, 0)), 50),
    'spring': dolly((-.36, .12, HZ + .05), (-.26, .07, HZ + .03), HP + Vector((-.026, 0, 0)), at('spring', 0), at('spring', 1), 48, 58),
    'brake': lambda t: (HP + Vector((.24, -.1, .14)), HP + Vector((.02, .03, .05)), 58),
    'dogstop': lambda t: (dog_pos(t) + Vector((-.9, -.8, .5)), dog_pos(t) + Vector((0, 0, .3)), 34),
    'rewind': lambda t: (dog_pos(t) + Vector((.8, -1.1, .65)), dog_pos(t) + Vector((0, .6, .4)), 26),
    'wide': orbit(Vector((0, -.8, .5)), 2.4, .5, 20, 50, at('loop', 0), at('loop', .6), 28),
    'start': lambda t: SHOTS['hero'](0),
}
PLAN = [
    (0, 'hero'), (at('hook', .3), 'hero'), (at('hook', .3), 'chase'), (at('hook', .7), 'chase'), (at('hook', .7), 'hero'), (at('hook', 1), 'hero'),
    (at('handle', 0), 'handle'), (at('handle', 1), 'handle'),
    (at('pull', 0), 'spin'), (at('pull', .5), 'spin'), (at('pull', .5), 'chase'), (at('pull', 1), 'chase'),
    (at('spring', 0), 'spring'), (at('spring', 1), 'spring'),
    (at('brake', 0), 'brake'), (at('brake', .62), 'brake'), (at('brake', .62), 'dogstop'), (at('brake', 1), 'dogstop'),
    (at('release', 0), 'brake'), (at('release', 1), 'brake'),
    (at('rewind', 0), 'spin'), (at('rewind', .35), 'spin'), (at('rewind', .35), 'rewind'), (at('rewind', 1), 'rewind'),
    (at('loop', 0), 'wide'), (at('loop', .6), 'wide'), (END - .15, 'start'), (END + 1, 'start'),
]

def update(t):
    HAND.location = (0, 0, HZ + .01 * math.sin(t * 1.3)); HAND.rotation_euler = (math.radians(4) * math.sin(t * .8), 0, 0)
    SPOOL.rotation_euler = (spool_ang(t), 0, 0); SPR.rotation_euler = (spool_ang(t) * .5, 0, 0)
    r = wound_r(t); WIND.scale = (r, r, 1)
    BP.location = (0, .02, .068 - .008 * button(t)); PIV.rotation_euler = (math.radians(-38) * pawl(t), 0, 0)
    SHB.inputs['Alpha'].default_value = shell_alpha(t)
    p = dog_pos(t); v = dvel(t); DOG.location = p
    face = 0 if v > -.05 else math.pi
    DOG.rotation_euler = (0, 0, face * span(-v, .05, .4) if v < 0 else 0)
    run = min(abs(v) / 2., 1.); ph = t * 14
    for i, lg in enumerate(LEGS): lg.rotation_euler = (math.radians(35) * run * math.sin(ph + (0, math.pi, math.pi, 0)[i]), 0, 0)
    DOG.location.z = .03 * run * abs(math.sin(ph))
    TP.rotation_euler = (math.radians(-30), math.radians(30) * math.sin(t * 9), 0)
    HEAD.rotation_euler = (math.radians(6) * math.sin(t * 2), 0, 0)
    nose = Vector((0, -.08, HZ - .03 + .01 * math.sin(t * 1.3)))
    yaw = DOG.rotation_euler.z; collar = p + Vector((.22 * math.sin(yaw), -.22 * math.cos(yaw), .44))
    place_between(CORD_OUT, nose, collar)
    pos, look, lens = plan_camera(PLAN, SHOTS, t)
    d = (pos - look).length; jolt = T_BRK + .2 < t < T_BRK + .45
    cam.location = pos + breathe(t, d) + shake(t, .005 * d) * jolt; tgt.location = look; cam.data.lens = lens

render(sc, TL, update)
