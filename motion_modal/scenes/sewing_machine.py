"""How It Ticks 3D: the sewing machine (2026-12-14). Big object first (a real sewing machine on a warm craft table,
stitching denim fast), then the micro secret under the needle plate: the rotary hook grabs the top thread's loop,
swings it around the bobbin of bottom thread, and the two threads lock in the cloth. Units are centimetres.
Script: scripts/ht3d/sewing_machine.json"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_common import *  # noqa: F401,F403

sc, TL = setup(); at = timeline_at(TL); FPS = TL.get('fps', 24); END = TL['seconds']
sky(sc, .12, 20, 200); sc.view_settings.exposure = -.6

# ---------- materials (metal is brushed, never mirror glass) ----------
WOOD = mat('wood', (.36, .2, .1), .45, coat=.25)
wn = WOOD.node_tree; wv = wn.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = .03; wv.inputs['Distortion'].default_value = 5
wr = wn.nodes.new('ShaderNodeValToRGB'); wr.color_ramp.elements[0].color = (.2, .1, .05, 1); wr.color_ramp.elements[1].color = (.45, .26, .13, 1)
wn.links.new(wv.outputs['Fac'], wr.inputs['Fac']); wn.links.new(wr.outputs['Color'], wn.nodes['Principled BSDF'].inputs['Base Color'])
BODY = mat('body', (.86, .83, .76), .3, coat=.6); STRIPE = mat('stripe', (.05, .42, .45), .35, coat=.5)
STEEL = mat('steel', (.72, .73, .75), .32, 1.); DARK = mat('dark', (.05, .05, .06), .5); INNER = mat('inner', (.12, .12, .13), .6)
BRASS = mat('brass', (.85, .6, .28), .3, 1.); HOOKM = mat('hook', (.78, .79, .82), .26, 1.)
DENIM = mat('denim', (.07, .14, .32), .85, bump=.6); YEL = mat('ythread', (1., .72, .05), .45, emit=.15); BLUE = mat('bthread', (.15, .75, .95), .45, emit=.15)
RED = mat('red', (.75, .06, .05), .6, bump=.2); PIN = mat('pin', (.95, .85, .1), .3); TAPE = mat('tape', (.95, .78, .1), .5)
COTTON = [mat('c%d' % i, c, .85, bump=.3) for i, c in enumerate(((.85, .35, .4), (.95, .8, .55), (.3, .55, .4), (.9, .9, .85)))]
COVER = mat('cover', (.86, .83, .76), .3, coat=.6); cb = COVER.node_tree.nodes['Principled BSDF']; COVER.blend_method = 'BLEND'

# ---------- the big object: a real sewing machine on a craft table ----------
BED_Z = 6.0; NX, NY = -12.0, -2.0          # needle position
prim('plane', 'table', (0, 0, -.02), (120, 90, 1), WOOD)
box('bed_main', (5, 0, 3), (30, 18, 6), BODY, .6, 1)                        # right part of the bed (x -10..20)
cover = box('bed_cover', (-15, 0, 3), (10, 18, 6), COVER, .6, 1)            # the left part over the hook: turns see-through
box('bed_floor', (-15, 0, .3), (9.6, 17.4, .5), INNER, .05, 0)
box('plate', (NX, NY + .5, BED_Z + .04), (7, 8, .12), STEEL, .05, 0)
box('pillar', (16, 2, 17), (8, 12, 22), BODY, 1.2, 1)
box('arm', (1, 2, 27), (36, 11, 8), BODY, 1.5, 1)
box('head', (-15.5, 1, 21), (9, 12, 16), BODY, 1.2, 1)
box('stripe', (1, -3.6, 27.5), (34, .3, 1.2), STRIPE, .1, 0)
box('stripe2', (-15.5, -5.1, 24), (7, .3, 1), STRIPE, .1, 0)
wheel = cyl('handwheel', (21, 2, 25), 5, 2, STEEL, (0, math.radians(90), 0), 96, .2)
cyl('wheelhub', (22.1, 2, 25), 1.5, .5, DARK, (0, math.radians(90), 0))
cyl('spindle', (8, 4, 31.5), .2, 3, STEEL); spool = cyl('spool', (8, 4, 32.5), 1.6, 3, YEL, verts=64); cyl('spoolcap', (8, 4, 34.1), 1.9, .3, WOOD)
cyl('needlebar', (NX, NY, 15), .3, 10, STEEL)
NEEDLE_BAR = bpy.data.objects['needlebar']
needle = cyl('needle', (NX, NY, 0), .07, 3.4, STEEL, verts=24)
cyl('presserbar', (NX + 1.2, NY + .4, 14), .25, 9, STEEL)
box('foot', (NX + .6, NY - .4, BED_Z + .45), (2.2, 3.2, .25), STEEL, .08, 0)
for i, x in enumerate((-4, 0, 4)): cyl('knob%d' % i, (x, -3.8, 27.5), .9, .6, DARK, (math.radians(90), 0, 0))
# props: pincushion, tape measure, scissors, folded cotton
ball('cushion', RED, 48, 1).location = (24, -18, 2.6); bpy.data.objects['cushion'].scale = (3.4, 3.4, 2.4)
for i in range(7):
    a = i * 2.4; p = cyl('pin%d' % i, (24 + 2.2 * math.cos(a), -18 + 2.2 * math.sin(a), 5.6), .05, 3, STEEL, (math.cos(a) * .5, math.sin(a) * .5, 0))
    ball('pinhead%d' % i, PIN, 16, .35).location = (24 + 2.9 * math.cos(a), -18 + 2.9 * math.sin(a), 6.8)
cyl('tape', (-34, -16, 1.2), 3.2, 2.4, TAPE, verts=64, bevel=.2)
for i, c in enumerate(COTTON): box('fold%d' % i, (32, 14, .6 + i * 1.1), (16, 12, 1.0), c, .3, 1, rot=(0, 0, math.radians(8 * i - 10)))
for s in (1, -1):
    box('blade%d' % s, (-30, 10 + s * .4, .25), (13, 1.1, .2), STEEL, .05, 0, rot=(0, 0, math.radians(18 * s + 10)))
    prim('torus', 'ring%d' % s, (-38, 12 + s * 2.6, .4), (1, 1, 1), DARK, major_radius=1.6, minor_radius=.35)

# ---------- the cloth (denim) with the stitch line already sewn ----------
FAB = bpy.data.objects.new('fabric', None); sc.collection.objects.link(FAB)
fab = box('denim', (0, 0, 0), (26, 60, .18), DENIM, .05, 0); fab.parent = FAB
STITCH, N0, NST = .32, 24, 140
stitches = []
for k in range(NST):
    s = box('st%d' % k, (NX + 12, NY - STITCH * k, .12), (.09, .25, .06), YEL, .02, 0); s.parent = FAB; stitches.append(s)
FAB0 = Vector((-12, 0, BED_Z + .1))

# ---------- the micro secret: rotary hook, bobbin case, bobbin, feed dogs ----------
C = Vector((NX, NY + .35, BED_Z - 2.0)); RH = 1.25
HOOK = bpy.data.objects.new('hook_pivot', None); sc.collection.objects.link(HOOK); HOOK.location = C
ring = prim('torus', 'hookring', C, (1, 1, 1), HOOKM, (math.radians(90), 0, 0), major_radius=RH, minor_radius=.13, major_segments=96, minor_segments=16)
point = cone('hookpoint', C + Vector((RH, -.1, .6)), .18, .0, 1.3, HOOKM)       # at angle 0, pointing up (the way it spins)
back = cyl('hookback', C + Vector((0, .2, 0)), RH + .05, .12, HOOKM, (math.radians(90), 0, 0), 96)
for o in (ring, point, back): parent_keep(o, HOOK)
cyl('bobbincase', C + Vector((0, -.05, 0)), .95, .45, STEEL, (math.radians(90), 0, 0), 64, .03)
bob = cyl('bobbin', C + Vector((0, -.3, 0)), .7, .1, BRASS, (math.radians(90), 0, 0), 64)
cyl('bobbinthread', C + Vector((0, -.33, 0)), .58, .12, BLUE, (math.radians(90), 0, 0), 64)
cyl('shaft', C + Vector((0, 3, 0)), .2, 6, STEEL, (math.radians(90), 0, 0))
DOGS = []
for s in (-1, 1):
    d = box('dog%d' % s, (0, 0, 0), (.25, 1.6, .3), STEEL, .02, 0); DOGS.append((d, s))
    for k in range(5): t = box('dogtooth%d%d' % (s, k), (0, -.6 + .3 * k, .2), (.25, .12, .12), STEEL, .01, 0, rot=(math.radians(45), 0, 0)); t.parent = d

# ---------- threads: top thread (needle), the loop, the bottom thread ----------
def curve(name, n, m, r=.045):
    cv = bpy.data.curves.new(name, 'CURVE'); cv.dimensions = '3D'; cv.bevel_depth = r; cv.bevel_resolution = 3
    sp = cv.splines.new('POLY'); sp.points.add(n - 1); o = bpy.data.objects.new(name, cv); sc.collection.objects.link(o); o.data.materials.append(m)
    return o, sp
TOP, TOPS = curve('topthread', 24, YEL, .055); LOOP, LOOPS = curve('loopthread', 90, YEL, .06); BOT, BOTS = curve('botthread', 16, BLUE, .055)
def setpts(sp, pts):
    n = len(sp.points); L = [0.]
    for a, b in zip(pts, pts[1:]): L.append(L[-1] + (b - a).length)
    tot = max(L[-1], 1e-6); j = 0
    for i in range(n):
        d = tot * i / (n - 1)
        while j < len(pts) - 2 and L[j + 1] < d: j += 1
        u = (d - L[j]) / max(L[j + 1] - L[j], 1e-9); p = pts[j].lerp(pts[j + 1], min(max(u, 0), 1)); sp.points[i].co = (p.x, p.y, p.z, 1)

# ---------- lights: warm lamp, window, key light on the hook ----------
bpy.ops.object.light_add(type='AREA', location=(-30, -30, 60)); lamp = bpy.context.object; lamp.data.energy = 30000; lamp.data.size = 30
lamp.data.color = (1, .82, .6); lamp.rotation_euler = (math.radians(35), 0, math.radians(-40))
bpy.ops.object.light_add(type='AREA', location=(50, 20, 50)); fill = bpy.context.object; fill.data.energy = 9000; fill.data.size = 40
fill.data.color = (.75, .85, 1); fill.rotation_euler = (math.radians(40), 0, math.radians(110))
bpy.ops.object.light_add(type='POINT', location=C + Vector((1.5, -4, 2))); key = bpy.context.object; key.data.shadow_soft_size = 1.5

cam, tgt = camera(sc, 6.); cam.data.clip_end = 2000

# ---------- motion: the main shaft angle th (0 = needle up, pi = needle down) and the hook angle psi ----------
FAST = 2 * math.pi * 2.2      # rad/s in the real-speed parts
T1, T2 = at('xray', .25), at('loop', 0)
T3, T4 = at('lock', .9), at('move', .25)
def fast_th(t): return FAST * t
B = math.ceil((fast_th(T1) + 2.5) / (2 * math.pi)) * 2 * math.pi + math.pi    # needle down, at T2
def herm(t, ta, tb, ya, yb, va, vb):
    h = tb - ta; s = (t - ta) / h; return ((2 * s ** 3 - 3 * s ** 2 + 1) * ya + (s ** 3 - 2 * s ** 2 + s) * h * va + (-2 * s ** 3 + 3 * s ** 2) * yb + (s ** 3 - s ** 2) * h * vb)
TH_M = [(T2, B), (at('loop', .85), B + .3), (at('catch', .95), B + .3), (at('wrap', .95), B + math.pi), (T3, B + math.pi + .25)]
PS_M = [(T2, math.radians(90 - 150)), (at('loop', .85), math.radians(90 - 75)), (at('catch', .7), math.radians(92)),
        (at('wrap', .1), math.radians(92)), (at('wrap', .95), math.radians(90 + 335)), (T3, math.radians(90 + 380))]
def lin(m, t):
    for (a, ya), (b, yb) in zip(m, m[1:]):
        if t <= b: return ya + (yb - ya) * ss((t - a) / max(b - a, 1e-6))
    return m[-1][1]
TH3 = TH_M[-1][1]
def th(t):
    if t <= T1: return fast_th(t)
    if t <= T2: return herm(t, T1, T2, fast_th(T1), B, FAST, 0.)
    if t <= T3: return lin(TH_M, t)
    if t <= T4: return herm(t, T3, T4, TH3, TH3 + FAST * (T4 - T3) / 2, 0., FAST)
    return TH3 + FAST * (T4 - T3) / 2 + FAST * (t - T4)
OFF1 = PS_M[0][1] - 2 * B; OFF2 = PS_M[-1][1] - 2 * TH3
def psi(t):
    if t <= T2: return 2 * th(t) + OFF1
    if t <= T3: return lin(PS_M, t)
    return 2 * th(t) + OFF2
def rim(a, r=RH, dy=-.32): return C + Vector((r * math.cos(a), dy, r * math.sin(a)))
ZTOP, ZBOT = BED_Z + 3.0, C.z + RH - .05
def tip_z(t): return ZBOT + (ZTOP - ZBOT) * (1 + math.cos(th(t))) / 2
def feed(t): return STITCH * (N0 + th(t) / (2 * math.pi))
HB = Vector((NX, NY, BED_Z + .02))

SHOTS = {
    'wide': lambda t: (Vector((-30, -56, 38)), Vector((-4, 0, 14)), 36),
    'needle': lambda t: (Vector((NX - 7, NY - 16, BED_Z + 7)), Vector((NX, NY, BED_Z + 1.6)), 55),
    'inside': lambda t: (Vector((NX - 3, NY - 22, C.z + .5)), C + Vector((0, 0, .9)), 42),
    'hook': lambda t: (C + Vector((1.6, -6.5, 1.8)), C + Vector((.2, 0, 1.0)), 60),
    'wrap': lambda t: (C + Vector((1.2, -8.5, .6)), C + Vector((0, 0, .3)), 55),
    'lock': lambda t: (C + Vector((2.5, -9.5, 1.6)), HB + Vector((0, 0, -.9)), 50),
    'feed': lambda t: (Vector((NX - 3, NY - 9, BED_Z + 4)), Vector((NX, NY + 2, BED_Z + .2)), 45),
}
PLAN = [
    (0, 'wide'), (at('problem', .45), 'needle'),
    (at('xray', 0), 'needle'), (at('xray', .6), 'inside'),
    (at('loop', 0), 'inside'), (at('loop', .5), 'hook'),
    (at('wrap', 0), 'hook'), (at('wrap', .3), 'wrap'),
    (at('lock', 0), 'wrap'), (at('lock', .4), 'lock'),
    (at('move', 0), 'lock'), (at('move', .4), 'feed'),
    (at('loop2', 0), 'feed'), (at('loop2', .7), 'wide'), (END + 1, 'wide'),
]

def update(t):
    a, p = th(t), psi(t)
    tz = tip_z(t); needle.location = (NX, NY, tz + 1.7); NEEDLE_BAR.location = (NX, NY, tz + 3.4 + 5)
    eye = Vector((NX, NY, tz + .3))
    wheel.rotation_mode = 'ZYX'; wheel.rotation_euler = (0, math.radians(90), -a)
    HOOK.rotation_euler = (0, -p, 0)
    fd = feed(t); FAB.location = FAB0 + Vector((0, fd, 0))
    n_done = int(fd / STITCH)
    for k, s in enumerate(stitches): s.location.y = NY - FAB0.y - STITCH * k; s.hide_render = k >= n_done or k < n_done - 70
    for d, s in DOGS:
        d.location = (NX + .45 * s, NY + .3 * math.sin(a), BED_Z - .25 + .3 * max(0, math.cos(a)))
    # top thread: from the guide on the head down the needle to its eye
    setpts(TOPS, [Vector((NX + .6, NY - .3, BED_Z + 14)), Vector((NX + .25, NY - .1, BED_Z + 7)), eye])
    # the loop: puffs out beside the eye, is grabbed by the hook point, carried around the bobbin, then pulled up tight
    in_slow = T2 <= t <= T3 + .6
    lf = span(t, T2, at('loop', .85)) if in_slow else 0.
    cp = span(t, at('catch', .45), at('catch', .75))
    rel = span(t, at('lock', .05), at('lock', .7))
    r0 = .34 * lf; cen = eye + Vector((r0, .18 * lf, -r0 * .9))
    tear = [cen + Vector((-r0 * math.cos(2 * math.pi * i / 40), 0, -r0 * math.sin(2 * math.pi * i / 40))) for i in range(41)]
    carried = [HB]
    a0 = math.radians(92); a1 = max(p, a0 + .01) if t >= at('catch', .7) else a0 + .01
    k = max(2, int((a1 - a0) / .08))
    carried += [rim(a0 + (a1 - a0) * i / k, RH + .12) for i in range(k + 1)] + [HB + Vector((.08, 0, 0))]
    def resample(pts, n=60):
        L = [0.]
        for x, y in zip(pts, pts[1:]): L.append(L[-1] + (y - x).length)
        out = []; j = 0
        for i in range(n):
            d = L[-1] * i / (n - 1)
            while j < len(pts) - 2 and L[j + 1] < d: j += 1
            u = (d - L[j]) / max(L[j + 1] - L[j], 1e-9); out.append(pts[j].lerp(pts[j + 1], min(max(u, 0), 1)))
        return out
    A, Bc = resample(tear), resample(carried)
    pts = [x.lerp(y, cp) for x, y in zip(A, Bc)]
    pts = [x.lerp(HB, rel) for x in pts]
    LOOP.hide_render = not (in_slow and lf > .02 and rel < .98)
    if not LOOP.hide_render: setpts(LOOPS, pts)
    # bottom thread: from the bobbin up through the plate to the cloth
    setpts(BOTS, [C + Vector((.4, -.35, .45)), C + Vector((.15, -.4, 1.4)), HB])
    seethru = span(t, at('xray', .2), at('xray', .6)) * (1 - span(t, at('loop2', .3), at('loop2', .6)))
    cb.inputs['Alpha'].default_value = 1 - .93 * seethru
    key.data.energy = 60 * seethru
    pos, look, lens = plan_camera(PLAN, SHOTS, t)
    cam.location = pos + Vector((math.sin(t * .7), math.cos(t * .5), math.sin(t * .4) * .6)) * .01 * (pos - look).length
    tgt.location = look; cam.data.lens = lens

render(sc, TL, update)
