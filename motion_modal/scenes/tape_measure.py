"""How It Ticks 3D, SHOWCASE film (owner 2026-12-19: "focus on one video ... make it amazing"): why the hook on a tape
measure is loose. Script: scripts/ht3d/tape_measure.json. Units are centimetres.

What is different from the other build films, and why (views study of 2026-12-19, studio-private HT3D.md):
  * it opens on the PAYOFF in a bright, lived-in workshop (a tape held in a hand, the hook wiggling right in front of
    the lens), not on one object alone on a dark studio floor. The four films with 1000+ views all opened on a living
    everyday moment; the five films under 160 views all opened on a lone object in a dark studio;
  * the object fills the frame and the camera is already travelling on frame 1;
  * it ends on a full line the viewer can check on their own tape (no loop line).

The blade is one mesh whose points are moved every frame (length out of the case, the flop, the cupped curve), so the
printed scale stays glued to the steel. Its scale is a picture drawn here in numpy (Blender's Python has no PIL)."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_build import *  # noqa: F401,F403
import numpy as np

sc, TL = setup(); at = timeline_at(TL); END = TL['seconds']
# an open, sky-lit room: sky .22 washed the whole frame out (mean pixel 220 of 255 on Blender 4.2, look check 50521734824)
sky(sc, float(os.environ.get('SKY', '.026')), 38, 150)
sc.view_settings.exposure = float(os.environ.get('EXPO', '-1.0'))   # -1.0 since 2026-12-19: at -1.6 the REAL render (Blender 4.2, run 50556903871) measured mean pixel 68 to 120 of 255, dim; the local preview (Blender 5) reads about 50 brighter and cannot be trusted for brightness. Check brightness on a look check run, not locally

# ---------------- materials ----------------
BENCH = mat('bench', (.27, .15, .08), .45, coat=.3, bump=.15)   # dark walnut since 2026-12-19: on the first full render (50525405722) bench, support and workpiece were all tan and whole frames read as one beige block
PLANK = mat('plank', (.78, .6, .38), .55, coat=.15, bump=.2)
WORK = mat('workpiece', (.86, .7, .48), .5, coat=.2, bump=.2)     # pale maple: a clear edge against the dark bench
MAT_ = mat('cutting_mat', (.06, .2, .17), .75, bump=.05)           # a dark green cutting mat under the blade: yellow print and bare steel both stand out
WALL = mat('wall', (.36, .6, .68), .85)                     # a cool wall, so the warm wood and the yellow tape stand out
BLOCK = mat('wallblock', (.86, .86, .84), .7, bump=.1)
YEL = plastic('case_yellow', (.95, .62, .02), .3); BLK = mat('rubber', (.03, .03, .035), .6)
SHELL = xray('case_xray', (1., .8, .3), .2)
STEEL = brushed('steel', (.72, .73, .75), .22); DARK = mat('dark', (.02, .02, .02), .5)
SPRING = mat('spring', (.02, .12, .8), .35, .2, coat=.3, emit=.5)
SKIN = mat('skin', (.86, .6, .45), .55); SLEEVE = mat('sleeve', (.1, .25, .6), .8, bump=.3)
PENCIL = plastic('pencil', (.9, .7, .05), .4); REDP = plastic('red', (.75, .08, .05), .35)
GREEN = mat('green_glow', (.1, 1., .25), .3, emit=1.6); REDG = mat('red_glow', (1., .08, .03), .3, emit=2.2)

# ---------------- the workshop: bench, back wall, a few lived-in things ----------------
prim('plane', 'benchtop', (0, 0, 0), (220, 90, 1), BENCH)
prim('plane', 'backwall', (0, 60, 140), (220, 160, 1), WALL, rot=(math.radians(90), 0, 0))   # tall walls, open top: the sky lights the room
prim('plane', 'leftwall', (-120, 0, 140), (90, 160, 1), WALL, rot=(math.radians(90), 0, math.radians(90)))
prim('plane', 'rightwall', (175, 0, 140), (90, 160, 1), WALL, rot=(math.radians(90), 0, math.radians(-90)))
box('shelf', (10, 56, 34), (120, 8, 1.6), PLANK, .2, 1)
box('toolbox', (58, 40, 6), (26, 13, 12), REDP, .8, 2); box('toolbox_lid', (58, 40, 12.6), (27, 14, 1.6), DARK, .5, 2)
cyl('mug', (-46, 36, 4.5), 4, 9, mat('mug', (.92, .92, .9), .2, coat=.5), verts=64, bevel=.3)
box('offcut_a', (82, 22, 1.5), (26, 8, 3), WORK, .2, 1, rot=(0, 0, math.radians(14))); box('offcut_b', (96, 34, 2), (18, 9, 4), PLANK, .2, 1, rot=(0, 0, math.radians(-22)))
for k, (x, h, m) in enumerate(((-34, 9, REDP), (-22, 6, PLANK), (-10, 11, mat('jar', (.3, .55, .5), .2, coat=.6)), (30, 7, YEL), (44, 10, REDP))):
    cyl('shelf_thing%d' % k, (x, 56, 34.8 + h / 2), 2.6, h, m, verts=32, bevel=.3)
cyl('pencil', (26, -13, .45), .42, 15, PENCIL, rot=(0, math.radians(90), math.radians(24)), verts=6)
cone('pencil_tip', (33.6, -9.6, .45), .42, .04, 1.6, WORK, rot=(0, math.radians(90), math.radians(24)), verts=12)
box('square_a', (-48, 20, .25), (22, 3.2, .5), STEEL, .05, 0, rot=(0, 0, math.radians(-18)))
box('square_b', (-56, 27, .25), (3.2, 16, .5), STEEL, .05, 0, rot=(0, 0, math.radians(-18)))

ZB = 2.2                    # height of the blade above the bench
MX = -18.                   # the mouth of the case: where the blade comes out
XE = 24.                    # the edge we measure to (end of the workpiece, and later the face of the wall)
TH = .22                    # hook thickness (a real one is about 1 mm; a little thicker here so the eye can see the slide)
W, LMAX = 2.5, 130.
SUPPORT = box('support', (-17, 0, (ZB - .09) / 2), (46, 9, ZB - .09), MAT_, .12, 1)          # x from -40 to 6
WORKP = group('workp', (18, 0, 0), [box('workpiece', (18, 0, (ZB - .09) / 2), (12, 5, ZB - .09), WORK, .1, 1)])   # x 12..24
WALLB = group('wallb', (XE + 3, 0, 0), [box('wall_block', (XE + 3, 9.2, 7), (6, 21.6, 14), BLOCK, .04, 0)])   # face at x = XE, y from -1.6 on: the camera looks along the face from y < -1.6


# ---------------- the printed scale (numpy picture: yellow, inch ticks, 7-segment numbers) ----------------
PPC = 24                                               # pixels per centimetre along the blade
IW, IH = int(LMAX * PPC), 64
img = np.zeros((IH, IW, 4), np.float32); img[..., :3] = (.93, .68, .03); img[..., 3] = 1
INCH = 2.54 * PPC
FLIP = os.environ.get('GLYPHFLIP', '0') == '1'   # checked by eye 2026-12-19: no flip, v not flipped, reads normally from the -y side
SEG = {'0': 'abcdef', '1': 'bc', '2': 'abged', '3': 'abgcd', '4': 'fgbc', '5': 'afgcd', '6': 'afgedc', '7': 'abc', '8': 'abcdefg', '9': 'abcdfg'}


def digit(x0, y0, ch, w=9, h=18, t=3):
    seg = {'a': (0, h - t, w, h), 'g': (0, h // 2 - 1, w, h // 2 + 2), 'd': (0, 0, w, t), 'f': (0, h // 2, t, h), 'b': (w - t, h // 2, w, h),
           'e': (0, 0, t, h // 2), 'c': (w - t, 0, w, h // 2)}
    for s in SEG[ch]:
        a, b, c, d = seg[s]; a, c = (w - c, w - a) if FLIP else (a, c); img[y0 + b:y0 + d, x0 + a:x0 + c, :3] = (.04, .04, .04)


for q in range(int(LMAX / 2.54 * 8) + 1):              # an eighth of an inch per tick
    x = int(q * INCH / 8)
    if x >= IW - 2: break
    ln = 30 if q % 8 == 0 else 20 if q % 4 == 0 else 13 if q % 2 == 0 else 8
    xi = IW - 2 - x                                       # the picture's x runs with world +x (hook end on the right), so numbers read normally
    img[IH - ln:IH, xi:xi + 2, :3] = (.04, .04, .04); img[0:ln // 2, xi:xi + 2, :3] = (.04, .04, .04)
    if q % 8 == 0 and q:
        txt = str(q // 8)
        for k, ch in enumerate(txt): digit(xi - 5 - 12 * ((k + 1) if FLIP else (len(txt) - k)), 23, ch)
im = bpy.data.images.new('scale', IW, IH); im.pixels.foreach_set(img.ravel()); im.pack()
TAPE = mat('tape', (.93, .68, .03), .32, coat=.5)
tn = TAPE.node_tree; tb = tn.nodes['Principled BSDF']
tex = tn.nodes.new('ShaderNodeTexImage'); tex.image = im; tex.extension = 'EXTEND'
uvn = tn.nodes.new('ShaderNodeUVMap'); tn.links.new(uvn.outputs['UV'], tex.inputs['Vector'])
sep = tn.nodes.new('ShaderNodeSeparateXYZ'); tn.links.new(uvn.outputs['UV'], sep.inputs['Vector'])
PRINT = tn.nodes.new('ShaderNodeValue'); PRINT.outputs[0].default_value = 1.          # how far along the ribbon the scale is printed (0..1)
lt = tn.nodes.new('ShaderNodeMath'); lt.operation = 'GREATER_THAN'; tn.links.new(sep.outputs['X'], lt.inputs[0]); tn.links.new(PRINT.outputs[0], lt.inputs[1])   # u = 1 at the hook end
mixc = tn.nodes.new('ShaderNodeMix'); mixc.data_type = 'RGBA'; mixc.inputs['A'].default_value = (.7, .71, .73, 1)     # bare steel before it is printed
tn.links.new(lt.outputs['Value'], mixc.inputs['Factor']); tn.links.new(tex.outputs['Color'], mixc.inputs['B'])
tn.links.new(mixc.outputs['Result'], tb.inputs['Base Color'])
met = tn.nodes.new('ShaderNodeMath'); met.operation = 'SUBTRACT'; met.inputs[0].default_value = 1.; tn.links.new(lt.outputs['Value'], met.inputs[1])
tn.links.new(met.outputs['Value'], tb.inputs['Metallic'])

# ---------------- the blade: a strip of NX x NY points, indexed by s = distance from the hook end ----------------
NX, NY = 261, 7
me = bpy.data.meshes.new('blade'); S = np.linspace(0, LMAX, NX); Yv = np.linspace(-W / 2, W / 2, NY)
verts = [(float(s), float(y), 0.) for s in S for y in Yv]
faces = [(i * NY + j, i * NY + j + 1, (i + 1) * NY + j + 1, (i + 1) * NY + j) for i in range(NX - 1) for j in range(NY - 1)]
me.from_pydata(verts, [], faces); me.update()
uv = me.uv_layers.new(name='UVMap')
for lp in me.loops:
    i, j = divmod(lp.vertex_index, NY); uv.data[lp.index].uv = (1 - S[i] / LMAX, j / (NY - 1))
BLADE = bpy.data.objects.new('blade', me); sc.collection.objects.link(BLADE); me.materials.append(TAPE)
for p in me.polygons: p.use_smooth = True
sol = BLADE.modifiers.new('thick', 'SOLIDIFY'); sol.thickness = .035
SG, YG = np.repeat(S, NY), np.tile(Yv, NX)
CUPSHAPE = (2 * YG / W) ** 2 * .3                         # edges up, the middle stays on the board: the rain-gutter curve


def blade_points(L, cup, k, q_edge, mouth, tilt=0.):
    """World points of the strip. L = length out of the mouth, cup 0..1, k = curvature of the flop past q_edge (1/cm)."""
    q = np.clip(L - SG, 0, None)                              # distance from the mouth (steel still inside sits at the mouth)
    inside = SG > L
    over = np.clip(q - q_edge, 0, None)
    if k > 1e-5:
        x = np.minimum(q, q_edge) + np.sin(np.minimum(k * over, math.pi * .6)) / k
        z = -(1 - np.cos(np.minimum(k * over, math.pi * .6))) / k
        extra = np.clip(k * over - math.pi * .6, 0, None) / k                # past a steep bend it just hangs
        x = x + extra * math.cos(math.pi * .6); z = z - extra * math.sin(math.pi * .6)
    else:
        x, z = q, np.zeros_like(q)
    z = z + CUPSHAPE * cup * (~inside) + x * tilt
    y = np.where(inside, YG * .2, YG)
    return np.stack([mouth[0] + x, mouth[1] + y, mouth[2] + z], 1)


# ---------------- the hook: a tab riveted on the blade end and a lip that hangs down ----------------
HOOK = empty('hook')
adopt(box('hook_tab', (0, 0, 0), (2.4, 2.1, .07), STEEL, .02, 0), HOOK, (-1.2 + TH, 0, .06))
LIP = adopt(box('hook_lip', (0, 0, 0), (TH, 2.5, 1.35), STEEL, .03, 0), HOOK, (TH / 2, 0, -.6))
LIPRED = adopt(box('hook_lip_red', (0, 0, 0), (TH * 1.04, 2.54, 1.37), REDG, .03, 0), HOOK, (TH / 2, 0, -.6))
for k, sx in enumerate((-.45, -1.35)):                         # the slots are cut in the hook, so they slide with it
    adopt(box('slot%d' % k, (0, 0, 0), (.62, .3, .075), DARK, .02, 0), HOOK, (sx + TH / 2, 0, .065))
RIVETS = [cyl('rivet%d' % k, (0, 0, 0), .13, .16, STEEL, verts=20, bevel=.03) for k in range(2)]   # the rivets stay on the steel
ZERO = box('zero_line', (0, 0, 0), (.03, .12, 2.6), GREEN, 0, 0)                                    # a thin rod in front of the blade                                   # where the scale says zero

# ---------------- the case, the reel and the recoil spring ----------------
CASE = empty('case')
CR = 3.5
solid = [cyl('case_body', (0, 0, 0), CR, 3.4, YEL, rot=(math.radians(90), 0, 0), verts=64, bevel=.35),
         box('case_foot', (1.2, 0, -2.3), (5.6, 3.4, 2.3), YEL, .35, 2),
         cyl('case_cap', (0, -1.72, 0), 2.2, .12, BLK, rot=(math.radians(90), 0, 0), verts=48),
         box('case_lock', (1.6, 0, 3.3), (1.8, 1.5, .9), BLK, .2, 2)]
CSOLID = empty('case_solid', (0, 0, 0), CASE)
for o in solid: adopt(o, CSOLID, o.location.copy())
CXRAY = empty('case_xray_g', (0, 0, 0), CASE)
adopt(cyl('case_shell', (0, 0, 0), CR, 3.4, SHELL, rot=(math.radians(90), 0, 0), verts=64, bevel=.35), CXRAY)
adopt(box('case_foot_x', (0, 0, 0), (5.6, 3.4, 2.3), SHELL, .35, 2), CXRAY, (1.2, 0, -2.3))
REEL = empty('reel', (0, 0, 0), CASE); REEL.rotation_mode = 'XYZ'
adopt(cyl('reel_hub', (0, 0, 0), 2.0, 2.7, xray('hub', (.9, .9, .95), .1), rot=(math.radians(90), 0, 0), verts=48), REEL)
adopt(cyl('reel_axle', (0, 0, 0), .32, 3.0, STEEL, rot=(math.radians(90), 0, 0), verts=24), REEL)
for a in range(3):
    adopt(box('reel_spoke%d' % a, (0, 0, 0), (3.9, .25, .25), STEEL, .05, 0, rot=(0, a * math.pi / 3, 0)), REEL, (0, -1.3, 0))
WOUND = adopt(prim('cylinder', 'wound_blade', (0, 0, 0), (1, 1, 1), YEL, (math.radians(90), 0, 0), radius=1., depth=2.5, vertices=64, end_fill_type='NOTHING'), CASE)
wsol = WOUND.modifiers.new('thick', 'SOLIDIFY'); wsol.thickness = .12; wsol.offset = 1
NS = 220
scu = bpy.data.curves.new('spiral', 'CURVE'); scu.dimensions = '3D'; scu.bevel_depth = .09; scu.bevel_resolution = 3
ssp = scu.splines.new('POLY'); ssp.points.add(NS - 1)
SPIRAL = bpy.data.objects.new('spiral', scu); sc.collection.objects.link(SPIRAL); scu.materials.append(SPRING); adopt(SPIRAL, CASE)
scu.extrude = .9; SPIRAL.rotation_euler = (math.radians(90), 0, 0)   # a flat band like a clock spring; its width runs along the axle


def spiral(turns, phase):
    for i, p in enumerate(ssp.points):
        u = i / (NS - 1); a = 2 * math.pi * turns * u + phase; r = .42 + 1.4 * u
        p.co = (r * math.cos(a), r * math.sin(a), 0, 1)


# ---------------- a simple hand holding the case (opening and ending only) ----------------
HAND = empty('hand'); HAND.rotation_mode = 'XYZ'
adopt(box('palm', (0, 0, 0), (5.2, 3.2, 6.2), SKIN, 1.2, 2), HAND, (-4.2, 0, .4))
for k in range(4):                                             # four fingers wrapped over the top of the case
    adopt(cyl('finger%d' % k, (0, 0, 0), .78, 6.0, SKIN, rot=(0, math.radians(90 - 12 * k), 0), verts=24, bevel=.7), HAND, (-.8, -1.35 + .9 * k, 3.6 - .25 * k))
    adopt(cyl('fingertip%d' % k, (0, 0, 0), .74, 2.6, SKIN, rot=(0, math.radians(25), 0), verts=24, bevel=.7), HAND, (2.6, -1.35 + .9 * k, 2.9 - .25 * k))
adopt(cyl('thumb', (0, 0, 0), .95, 5.2, SKIN, rot=(0, math.radians(70), 0), verts=24, bevel=.9), HAND, (-.6, -2.3, -1.2))
adopt(cyl('forearm', (0, 0, 0), 2.7, 30, SLEEVE, rot=(0, math.radians(72), 0), verts=40, bevel=1.0), HAND, (-19.5, 0, 5.2))
adopt(cyl('wrist', (0, 0, 0), 2.3, 4.5, SKIN, rot=(0, math.radians(72), 0), verts=40, bevel=.9), HAND, (-7.4, 0, 1.3))

# ---------------- light: a sunny window plus soft fill, so nothing sits in the dark ----------------
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(52), 0, math.radians(-35))); sun = bpy.context.object; sun.data.energy = float(os.environ.get('SUN', '2.0')); sun.data.angle = math.radians(4)
bpy.ops.object.light_add(type='AREA', location=(-30, -60, 70)); fill = bpy.context.object; fill.data.energy = float(os.environ.get('FILL', '40000')); fill.data.size = 60
fill.rotation_euler = (math.radians(40), 0, math.radians(-25))
bpy.ops.object.light_add(type='AREA', location=(20, -12, 14)); key = bpy.context.object; key.data.energy = 60; key.data.size = 8
KT = key.constraints.new('TRACK_TO'); KT.target = HOOK

cam, tgt = film_camera(sc, 9.)
ORDER = ['wiggle', 'strip', 'fail_flop', 'curve', 'fail_long', 'spring', 'hook', 'fail_hook', 'slide', 'end']
B = {b: (at(b, 0), at(b, 1)) for b in ORDER}


def inb(t, b): return B[b][0] <= t < B[b][1]
def held(t): return t < B['strip'][0] or t >= B['end'][0]           # the opening and the ending: a real tape in a hand


# ---- the state of everything, as plain functions of time ----
L_HOOK = XE - TH - MX                                              # blade length when the scale's zero sits exactly on the edge


def length(t):
    if held(t): return 26.                                          # tip 2 cm past the end of the mat, so the lip hangs free
    if t < B['fail_flop'][0]: return 22.
    if t < B['curve'][0]: return 22 + 22 * span(t, at('fail_flop', .05), at('fail_flop', .55))
    if t < B['fail_long'][0]: return 44.
    if t < B['spring'][0]: return 44 + 84 * span(t, at('fail_long', .05), at('fail_long', .8))
    if t < B['hook'][0]:
        reel_in = 128 - 120 * span(t, at('spring', .2), at('spring', .42))
        pull = 16 * span(t, at('spring', .5), at('spring', .64)) * (1 - span(t, at('spring', .76), at('spring', .81)))
        again = 22 * span(t, at('spring', .9), at('spring', .99))          # pulled out once more, ready for its hook
        return reel_in + pull + again
    if t < B['fail_hook'][0]:
        return 30 + (L_HOOK - 30) * span(t, at('hook', .5), at('hook', .72))
    if t < B['slide'][0]:                                           # rigid hook: against the wall the steel stops one hook-thickness short
        return L_HOOK - TH * span(t, at('fail_hook', .5), at('fail_hook', .62))
    return L_HOOK                                                   # sliding hook: the steel never has to move


def hook_off(t):
    """How far the lip sits from the steel's end: TH = pulled out (hooked over an edge), 0 = pushed in (against a wall)."""
    if held(t):
        return TH * (.5 + .5 * math.sin((t - (0 if t < 10 else B['end'][0])) * 2 * math.pi * 2.6))
    if t < B['slide'][0]: return TH                                # riveted solid in the 'pulled' place
    u = span(t, at('slide', .34), at('slide', .44)) * (1 - span(t, at('slide', .56), at('slide', .64))) + span(t, at('slide', .72), at('slide', .8))
    return TH * (1 - u)                                             # pull .. push .. pull .. push


def on_wall(t):
    if inb(t, 'fail_hook'): return span(t, at('fail_hook', .42), at('fail_hook', .52))
    if inb(t, 'slide'): return span(t, at('slide', .3), at('slide', .36)) * (1 - span(t, at('slide', .54), at('slide', .58))) + span(t, at('slide', .68), at('slide', .74))
    return 0.


def mouth(t):
    # 2026-12-19: no hand. Owner rule of 2026-12-15 for How It Ticks: "don't put a person" (HT3D.md: no people, no hands).
    # The first two renders opened on a tape held in a cartoon hand; that broke the rule and was caught before delivery.
    # The tape now lies on the cutting mat in the workshop, its hook past the mat's end, sliding on its rivets.
    return Vector((MX, 0, ZB))


def two(b, split, A, Bs):
    """A beat in two shots: A until split, then Bs. Each is (pos0, pos1, look0, look1, lens0, lens1); both keep travelling."""
    t0, t1 = at(b, 0), at(b, 1); ts = t0 + (t1 - t0) * split

    def f(t):
        S_, a, bb = (A, t0, ts) if t < ts else (Bs, ts, t1)
        u = span(t, a, bb) * .85 + .15 * (t - a) / max(bb - a, 1e-6)      # eased, but never quite still
        return Vector(S_[0]).lerp(Vector(S_[1]), u), Vector(S_[2]).lerp(Vector(S_[3]), u), S_[4] + (S_[5] - S_[4]) * u
    return f


HT = (MX + 26., 0, ZB)                      # where the hook is in the opening and the ending (tape lying on the mat)
HK = (XE, 0, ZB - .5)                 # where the hook is while we measure
SHOTS = {
    # frame 1: the hook, big, already sliding in and out, the camera already travelling; then the hand and the workshop
    'wiggle': two('wiggle', .42, ((11.4, -5.2, 5.6), (10.4, -4.0, 4.8), HT, HT, 70, 82),
                  ((24.8, -21, 9.4), (18.8, -16, 6.9), (-3.7, 0, 3.4), (-2.2, 0, 3.0), 32, 36)),
    'strip': shot(at, 'strip', (-10, -11, 16), (-6, -8, 11.5), (-7, 0, ZB), 48, 56),   # closer since 2026-12-19: the strip was a thin line in a wide empty frame
    'fail_flop': shot(at, 'fail_flop', (17, -27, 8.5), (13, -20, 6), (9, 0, 1.4), 36, 42),
    'curve': two('curve', .5, ((30, -9, 6), (24, -15, 8), (15, 0, ZB), (14, 0, ZB), 40, 44),
                 ((37, -3.2, 5.2), (33.5, -2.2, 4.4), (16, 0, ZB + .1), (16, 0, ZB + .1), 50, 56)),   # then straight down the gutter
    'fail_long': two('fail_long', .55, ((22, -10, 4.5), (50, -13, 6), (24, 0, ZB), (52, 0, ZB - .5), 34, 32),
                     ((120, -60, 34), (132, -74, 42), (44, 0, 1), (44, 0, 1), 26, 24)),
    'spring': two('spring', .46, ((-21.2, -30, 8), (-21.2, -22, 6.2), (-21.2, 0, ZB + 2.9), (-21.2, 0, ZB + 2.9), 55, 60),
                  ((4, -21, 8.5), (-3, -16, 6.5), (-15, 0, ZB + 1.8), (-15, 0, ZB + 1.6), 36, 42)),   # closer since 2026-12-19: case and blade were small in an empty bench
    'hook': two('hook', .45, ((17.5, -8, 4.6), (16.5, -7, 4.2), (11.6, 0, ZB - .2), (11.6, 0, ZB - .2), 60, 72),
                ((34, -16, 8.5), (30, -11, 6), (20, 0, ZB - .4), (23, 0, ZB - .4), 40, 54)),
    'fail_hook': two('fail_hook', .42, ((24.9, -12, 2.9), (24.5, -10.5, 2.6), HK, HK, 95, 110),
                     ((24.6, -11, 2.7), (24.2, -9.5, 2.4), HK, HK, 110, 125)),
    'slide': two('slide', .5, ((24.3, -9.5, 2.5), (24.1, -8.8, 2.3), HK, HK, 120, 135),
                 ((24.8, -11, 3.4), (24.4, -9.6, 2.9), HK, HK, 110, 125)),
    'end': two('end', .4, ((11.0, -4.8, 5.4), (10.4, -4.0, 4.8), HT, HT, 80, 72),
               ((16.8, -14, 6.4), (28.8, -27, 12.4), (-.2, 0, 3.0), (-3.2, 0, 3.4), 40, 30)),
}
PLAN = beat_plan(at, ORDER, END)


def update(t):
    h = held(t); M = mouth(t); L = length(t)
    # --- the blade ---
    cup = 1. if h else span(t, at('curve', .12), at('curve', .4)) if t < B['fail_long'][0] else 1.
    if h or t >= B['fail_long'][0]: k = 0.
    else:
        flop = span(t, at('fail_flop', .2), at('fail_flop', .6)) * (1 - span(t, at('curve', .12), at('curve', .42)))
        k = .11 * flop * (1 + .25 * math.sin(t * 9) * (1 - span(t, at('fail_flop', .6), at('fail_flop', 1.))))
        k += .02 * wobble(t, at('curve', .42), 1.0, 1., 4.)
    far = max(0., L - 24.)                                           # a long blade sags a little, a real one does too
    tilt = 0. - (.00014 * far if (not h and L > 24 and t >= B['curve'][0]) else 0.)
    pts = blade_points(L, cup, k, MX * 0 + 24., M, tilt)
    me.vertices.foreach_set('co', pts.ravel()); me.update()
    PRINT.outputs[0].default_value = -1. if (h or t >= B['fail_flop'][0]) else 1. - (22. / LMAX) * 1.03 * span(t, at('strip', .25), at('strip', .85))
    BLADE.hide_render = False
    # --- the hook rides the steel's end ---
    tip = Vector(pts[NY // 2]); end_dir = (Vector(pts[NY // 2]) - Vector(pts[NY + NY // 2])).normalized()
    has_hook = h or t >= at('hook', .1)
    off = hook_off(t)
    HOOK.rotation_mode = 'XYZ'; HOOK.rotation_euler = (0, -math.atan2(end_dir.z, end_dir.x), 0)
    HOOK.location = tip + end_dir * off + Vector((0, 0, .05))
    show(HOOK, 1. if h else pop(t, at('hook', .1)))
    for k2, r in enumerate(RIVETS):
        r.location = tip + end_dir * (-.45 - .9 * k2 + TH / 2 + TH / 2) + Vector((0, 0, .1)); show(r, 1. if has_hook else 0.)
    # --- zero line and the right / wrong glow (only where we measure) ---
    measuring = (inb(t, 'fail_hook') or inb(t, 'slide')) and t > at('fail_hook', .1)
    zx = tip.x + TH                                                 # the scale's zero: one hook-thickness past the steel's end
    ZERO.location = (zx, -1.45, ZB - .35); show(ZERO, 1. if measuring else 0.)
    w = on_wall(t)
    face = (tip.x + off + TH) if w > .5 else (tip.x + off)          # the face that touches: outer on a wall, inner on an edge
    wrong = measuring and abs(face - zx) > TH * .35 and w > .9
    LIPRED.hide_render = not wrong
    ZERO.data.materials[0] = REDG if wrong else GREEN
    # --- what we measure against ---
    wp = (pop(t, at('hook', .42)) if t < B['fail_hook'][0] else 1.) if t >= at('hook', .42) and not h else 0.
    show(WORKP, wp * (1 - w)); show(WALLB, w if not h else 0.)
    show(SUPPORT, 1.)
    # --- the case, the reel, the spring ---
    has_case = h or t >= at('spring', .04)
    CASE.location = M + Vector((-3.25, 0, 2.95)); CASE.rotation_mode = 'XYZ'; CASE.rotation_euler = (0, 0., 0)
    see = 0. if h else span(t, at('spring', .1), at('spring', .16)) * (1 - span(t, at('hook', .0), at('hook', .12)))
    show(CASE, 1. if h else pop(t, at('spring', .04)))
    CSOLID.hide_render = False; show(CSOLID, 1. if (has_case and see < .5) else 0.)
    show(CXRAY, 1. if (has_case and see >= .5) else 0.)
    inner = see >= .5
    for o in (REEL, WOUND, SPIRAL): show(o, 1. if inner else 0.)
    wound = max(0., 128. - L)
    wr = 2.05 + .75 * wound / 128.; show(WOUND, 1. if inner else 0., (wr, wr, 1))      # local z is the reel's axle
    REEL.rotation_euler = (0, L / 2.2, 0)
    spiral(3.2 + 2.6 * min(L, 128.) / 128. + (2.2 * max(0., L - 8) / 16. if t > at('spring', .45) else 0.), L / 2.2)
    # --- the hand ---
    show(HAND, 0.); HAND.location = CASE.location + Vector((0, 0, 0)); HAND.rotation_euler = (0, .02, 0)
    key.location = tip + Vector((4, -9, 8)); key.data.energy = 40 if h else 70
    move_cam(cam, tgt, PLAN, SHOTS, t)
    if os.environ.get('DEBUGCAM'):                                  # look checks only: 'x,y,z,lx,ly,lz,lens'
        v = [float(x) for x in os.environ['DEBUGCAM'].split(',')]; cam.location = v[0:3]; tgt.location = v[3:6]; cam.data.lens = v[6]


render(sc, TL, update)
