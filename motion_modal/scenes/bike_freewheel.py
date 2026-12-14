"""How It Ticks 3D: why a bike clicks when you coast (2026-12-14). Big object first (a rider on a real bike rolling down a
sunny path, legs still, back wheel turning), then the micro secret inside the rear hub: the steel ratchet ring with slanted
teeth and the spring-loaded pawls that catch when you pedal and click over the teeth when you coast.
Units are centimetres; the bike rolls along +x, the axles point along y, the drive side is -y (the camera side).
Script: scripts/ht3d/bike_freewheel.json"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_common import *  # noqa: F401,F403

sc, TL = setup(); at = timeline_at(TL); FPS = TL.get('fps', 24); END = TL['seconds']
sky(sc, .35, 14, 120); sc.view_settings.exposure = -.6

# ---------- materials (metal is brushed, not mirror) ----------
PAINT = mat('paint', (.55, .05, .04), .22, coat=1.)
STEEL = mat('steel', (.72, .73, .75), .32, 1.); DARKSTEEL = mat('darksteel', (.22, .22, .24), .35, 1.)
RUBBER = mat('rubber', (.025, .025, .028), .75, bump=.2); RIM = mat('rim', (.6, .61, .63), .28, 1.)
BRASS = mat('pawl', (.95, .45, .08), .3, .6, coat=.4); SADDLE = mat('saddle', (.04, .04, .045), .5)
SKIN = mat('skin', (.36, .21, .13), .5); SHIRT = mat('jersey', (.05, .35, .55), .7, bump=.2); SHORTS = mat('shorts', (.03, .03, .04), .7)
SHOE = mat('shoe', (.9, .9, .88), .45); HELMET = mat('helmet', (.95, .75, .1), .3, coat=.6)
ROAD = mat('path', (.33, .29, .24), .9, bump=.4); GRASS = mat('grass', (.12, .3, .05), .9, bump=.5)
LEAF = mat('leaf', (.12, .32, .06), .8, bump=.3); BARK = mat('bark', (.2, .12, .06), .9, bump=.3); ROCK = mat('rock', (.4, .38, .35), .8, bump=.5)
LINE = mat('line', (.92, .9, .82), .6)
SHELL = mat('shell', (.75, .76, .78), .3, 1., alpha=.999); CASS = mat('cassette', (.7, .71, .73), .3, 1., alpha=.999)
FADE = [SHELL.node_tree.nodes['Principled BSDF'], CASS.node_tree.nodes['Principled BSDF']]

# ---------- the bike ----------
R = Vector((-40, 0, 34)); F = Vector((62, 0, 34)); BB = Vector((0, 0, 27)); WR = 34.
def tube(name, a, b, r, m):
    d = b - a; o = cyl(name, (a + b) / 2, r, d.length, m, verts=24)
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized()); return o
ST, HT, HB = Vector((-12, 0, 76)), Vector((55, 0, 74)), Vector((58, 0, 60))
for name, a, b, r in (('seattube', BB, ST, 1.6), ('toptube', ST, HT, 1.5), ('downtube', BB, HB, 1.9), ('headtube', HB, HT + Vector((1, 0, 4)), 1.9)):
    tube(name, a, b, r, PAINT)
for s in (1, -1):
    tube('chainstay%d' % s, BB + Vector((0, 4 * s, 0)), R + Vector((0, 6 * s, 0)), 1.1, PAINT)
    tube('seatstay%d' % s, ST + Vector((0, 2 * s, -4)), R + Vector((0, 6 * s, 0)), .9, PAINT)
    tube('fork%d' % s, HB + Vector((0, 3 * s, 0)), F + Vector((2, 5 * s, 0)), 1.1, PAINT)
tube('seatpost', ST, ST + Vector((-3, 0, 9)), 1.3, STEEL); box('saddle', ST + Vector((-2, 0, 10)), (26, 13, 4), SADDLE, 1.5, 2)
tube('stem', HT + Vector((1, 0, 4)), HT + Vector((10, 0, 8)), 1.4, STEEL)
BAR = HT + Vector((10, 0, 8)); tube('bar', BAR + Vector((0, -22, 0)), BAR + Vector((0, 22, 0)), 1.2, STEEL)
for s in (1, -1): tube('grip%d' % s, BAR + Vector((0, 16 * s, 0)), BAR + Vector((0, 23 * s, 0)), 1.6, RUBBER)

WHEEL_R = bpy.data.objects.new('wheel_rear', None); sc.collection.objects.link(WHEEL_R); WHEEL_R.location = R
WHEEL_F = bpy.data.objects.new('wheel_front', None); sc.collection.objects.link(WHEEL_F); WHEEL_F.location = F
def wheel(c, holder, rear):
    parts = [prim('torus', 'tire', c, (1, 1, 1), RUBBER, (math.radians(90), 0, 0), major_radius=WR - 1.6, minor_radius=1.7, major_segments=96, minor_segments=16),
             prim('torus', 'rim', c, (1, 1, 1), RIM, (math.radians(90), 0, 0), major_radius=WR - 3.6, minor_radius=.9, major_segments=96, minor_segments=12)]
    for k in range(24):  # spokes, alternating flanges, so the wheel reads as turning
        a = k * 2 * math.pi / 24; s = 1 if k % 2 else -1
        hub = c + Vector((3.8 * math.cos(a), 3.2 * s, 3.8 * math.sin(a))); rim = c + Vector(((WR - 4.2) * math.cos(a + .25 * s), 0, (WR - 4.2) * math.sin(a + .25 * s)))
        parts.append(tube('spoke', hub, rim, .12, STEEL))
    if not rear:
        parts.append(cyl('fhub', c, 1.8, 9, STEEL, (math.radians(90), 0, 0)))
    for p in parts: parent_keep(p, holder)
wheel(R, WHEEL_R, True); wheel(F, WHEEL_F, False)

# ---------- the rear hub, axle along y, drive side -y (the micro secret) ----------
# turns with the WHEEL: hub shell, flanges, the steel ratchet ring with slanted inner teeth
NT = 18; RT_IN, RT_OUT = 1.75, 2.35
for p in (cyl('hubshell', R + Vector((0, .5, 0)), 2.6, 6.2, SHELL, (math.radians(90), 0, 0), 64),
          cyl('flangeL', R + Vector((0, 3.3, 0)), 4.3, .5, SHELL, (math.radians(90), 0, 0), 64),
          cyl('flangeR', R + Vector((0, -3.0, 0)), 4.3, .5, SHELL, (math.radians(90), 0, 0), 64)):
    parent_keep(p, WHEEL_R)
ring = prim('torus', 'ratchet_ring', R + Vector((0, -2.25, 0)), (1, 1, 1), STEEL, (math.radians(90), 0, 0), major_radius=2.55, minor_radius=.35, major_segments=96, minor_segments=12)
parent_keep(ring, WHEEL_R)
for k in range(NT):  # each tooth: a ramp that rises slowly and drops sharply
    a = k * 2 * math.pi / NT
    t = box('tooth%d' % k, R + Vector((2.05 * math.cos(a), -2.25, 2.05 * math.sin(a))), (.9, .7, .32), STEEL, .03, 0,
            rot=(0, -(a + math.pi / 2) + .45, 0))
    parent_keep(t, WHEEL_R)
# turns with the GEAR (the pedals): freehub body, three pawls with springs, the cassette of cogs
GEAR = bpy.data.objects.new('gear', None); sc.collection.objects.link(GEAR); GEAR.location = R
FREEHUB = cyl('freehub', R + Vector((0, -5.6, 0)), 1.5, 4.4, DARKSTEEL, (math.radians(90), 0, 0), 64); parent_keep(FREEHUB, GEAR)
parent_keep(cyl('carrier', R + Vector((0, -2.3, 0)), 1.45, .9, DARKSTEEL, (math.radians(90), 0, 0), 64), GEAR)   # the pawl carrier stays when the rest pulls away
for _n in ('carrier', 'freehub', 'hubshell', 'flangeL', 'flangeR'):   # 2026-12-14: smooth-shaded end caps looked like a big steel ball
    for _p in bpy.data.objects[_n].data.polygons: _p.use_smooth = abs(_p.normal.z) < .5
PAWLS = []
for k in range(3):
    a = k * 2 * math.pi / 3 + .3
    piv = Vector((1.45 * math.cos(a), -2.25, 1.45 * math.sin(a)))
    tang = Vector((-math.sin(a), 0, math.cos(a)))
    e = bpy.data.objects.new('pawlpivot%d' % k, None); sc.collection.objects.link(e); e.location = R + piv; parent_keep(e, GEAR)
    body = box('pawl%d' % k, R + piv + tang * .45, (.9, .6, .3), BRASS, .05, 0, rot=(0, -(a + math.pi / 2), 0))
    parent_keep(body, e)
    cv = bpy.data.curves.new('spring%d' % k, 'CURVE'); cv.dimensions = '3D'; cv.bevel_depth = .03; sp = cv.splines.new('POLY'); sp.points.add(29)
    for i in range(30):
        q = R + piv + tang * (.25 + .5 * i / 29) + Vector((math.cos(a), 0, math.sin(a))) * (-.15 + .08 * math.sin(i * 1.3)) + Vector((0, .25 * math.cos(i * 1.3), 0))
        sp.points[i].co = (*q, 1)
    so = bpy.data.objects.new('spring%d' % k, cv); sc.collection.objects.link(so); so.data.materials.append(STEEL); parent_keep(so, GEAR)
    PAWLS.append(e)
bpy.context.view_layer.update()
# which way to tilt each pawl so its tip rises toward the teeth (checked numerically, not guessed)
SIGN = []
for e in PAWLS:
    tip0 = (e.children[0].matrix_world @ Vector((0, 0, 0)))
    e.rotation_euler = (0, .3, 0); bpy.context.view_layer.update(); r1 = ((e.children[0].matrix_world @ Vector((.45, 0, 0))) - R).xz.length
    e.rotation_euler = (0, -.3, 0); bpy.context.view_layer.update(); r2 = ((e.children[0].matrix_world @ Vector((.45, 0, 0))) - R).xz.length
    e.rotation_euler = (0, 0, 0); SIGN.append(1 if r1 > r2 else -1)
COGS = [(5.6, -6.0), (5.0, -6.6), (4.4, -7.2), (3.8, -7.8), (3.3, -8.4), (2.9, -9.0)]
COGO = []
for r, y in COGS:
    c = cyl('cog', R + Vector((0, y, 0)), r, .25, CASS, (math.radians(90), 0, 0), int(r * 9) * 2, .02); parent_keep(c, GEAR); COGO.append(c)
CHAIN_Y, RING_R, COG_R = -7.8, 10., 3.8

# ---------- cranks, chainring, chain ----------
CRANK = bpy.data.objects.new('crank', None); sc.collection.objects.link(CRANK); CRANK.location = BB
parent_keep(cyl('chainring', BB + Vector((0, CHAIN_Y, 0)), RING_R, .4, DARKSTEEL, (math.radians(90), 0, 0), 96, .05), CRANK)
parent_keep(cyl('bbshell', BB, 2.2, 8, DARKSTEEL, (math.radians(90), 0, 0)), CRANK)
PED = []
for s in (-1, 1):
    arm = box('crankarm%d' % s, BB + Vector((8.5 * s, 10 * (-1 if s < 0 else 1) * 1.0, 0)), (17, 1.4, 2.4), DARKSTEEL, .5, 1)
    parent_keep(arm, CRANK)
    pe = bpy.data.objects.new('pedal%d' % s, None); sc.collection.objects.link(pe); pe.location = BB + Vector((17 * s, 13 * (-1 if s < 0 else 1), 0)); parent_keep(pe, CRANK)
    PED.append(pe)
def chain_path():
    # upper run: chainring top -> cog top; lower run: cog bottom -> chainring bottom, with arcs around each
    pts = []
    def arc(c, r, a0, a1, n):
        for i in range(n): a = a0 + (a1 - a0) * i / n; pts.append(Vector((c.x + r * math.cos(a), CHAIN_Y, c.z + r * math.sin(a))))
    def line(p, q, n):
        for i in range(n): pts.append(p.lerp(q, i / n))
    ring_c, cog_c = Vector((BB.x, 0, BB.z)), Vector((R.x, 0, R.z))
    arc(ring_c, RING_R, math.pi / 2, -math.pi / 2, 60)                       # front of the chainring, top to bottom
    line(Vector((BB.x, CHAIN_Y, BB.z - RING_R)), Vector((R.x, CHAIN_Y, R.z - COG_R)), 80)
    arc(cog_c, COG_R, -math.pi / 2, -3 * math.pi / 2, 30)                      # back of the cog, bottom to top
    line(Vector((R.x, CHAIN_Y, R.z + COG_R)), Vector((BB.x, CHAIN_Y, BB.z + RING_R)), 80)
    L = [0.]
    for a, b in zip(pts, pts[1:] + pts[:1]): L.append(L[-1] + (b - a).length)
    return pts, L
CP, CL = chain_path(); CLEN = CL[-1]
def chain_at(s):
    s %= CLEN; lo, hi = 0, len(CP)
    while hi - lo > 1:
        m = (lo + hi) // 2
        if CL[m] <= s: lo = m
        else: hi = m
    a, b = CP[lo], CP[(lo + 1) % len(CP)]; u = (s - CL[lo]) / max(CL[lo + 1] - CL[lo], 1e-6)
    return a.lerp(b, u), (b - a).normalized()
PITCH = 1.27; NL = int(CLEN / PITCH)
LINKS = []
for i in range(NL):
    l = box('link', (0, 0, 0), (1.25, .55, .75), DARKSTEEL if i % 2 else STEEL, .12, 0); l.rotation_mode = 'QUATERNION'; LINKS.append(l)

# ---------- the rider (legs follow the pedals) ----------
HIP = ST + Vector((2, 0, 12)); SH = Vector((30, 0, 118)); HEAD = Vector((42, 0, 132))
LIMB = {}
def limb(name, m):
    o = ball(name, m); LIMB[name] = o; return o
for n, m in (('torso', SHIRT), ('head', SKIN), ('helmet', HELMET), ('thighL', SHORTS), ('thighR', SHORTS), ('shinL', SKIN), ('shinR', SKIN),
             ('shoeL', SHOE), ('shoeR', SHOE), ('uarmL', SHIRT), ('uarmR', SHIRT), ('farmL', SKIN), ('farmR', SKIN)):
    limb(n, m)
def seg(name, a, b, r):
    o = LIMB[name]; d = b - a; o.location = (a + b) / 2; o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized()); o.scale = (r, r, d.length / 2 + r * .4)
def blob(name, c, radii, q=None):
    o = LIMB[name]; o.location = c; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = q or Quaternion(); o.scale = radii
def ik(s, h, l1, l2, pole):
    d = h - s; L = min(d.length, l1 + l2 - 1e-3); dn = d.normalized(); a = (l1 * l1 - l2 * l2 + L * L) / (2 * L); hh = math.sqrt(max(l1 * l1 - a * a, 0))
    p = (pole - dn * pole.dot(dn)).normalized(); return s + dn * a + p * hh, s + dn * L
seg('torso', HIP + Vector((0, 0, 4)), SH, 15); blob('head', HEAD, (9, 8, 10)); blob('helmet', HEAD + Vector((-1, 0, 4)), (11, 10, 8))
for s, n in ((1, 'L'), (-1, 'R')):
    sh = SH + Vector((0, 18 * s, -3)); hand = BAR + Vector((0, 19 * s, 0)); el, hd = ik(sh, hand, 32, 30, Vector((0, .4 * s, -1)))
    seg('uarm' + n, sh, el, 4.5); seg('farm' + n, el, hd, 3.6)

# ---------- the outside: a sunny path with lines, grass, trees and rocks that slide by ----------
GROUND = 0.
prim('plane', 'grass', (0, 0, GROUND - .3), (6000, 6000, 1), GRASS)
prim('plane', 'path', (0, 0, GROUND - .1), (6000, 140, 1), ROAD)
DASHES, TREES = [], []
for i in range(24):
    DASHES.append(box('dash%d' % i, (0, 120, GROUND), (120, 8, .4), LINE, 0, 0))
for i in range(40):
    y = (380 + (i * 137) % 700) if i % 3 else -(900 + (i * 97) % 500)
    tr = cyl('trunk%d' % i, (0, 0, 0), 14, 260, BARK); cr = prim('ico_sphere', 'crown%d' % i, (0, 0, 260), (150, 150, 190), LEAF, subdivisions=3)
    cr.parent = tr; TREES.append((tr, y, (i * 397) % 5200))
FENCE = []
FW = mat('fencewood', (.45, .3, .16), .8, bump=.4)
for i in range(30):
    p = box('post%d' % i, (0, 0, 0), (8, 8, 90), FW, .8, 0); FENCE.append(p)
RAIL = [box('rail%d' % k, (0, 230, 40 + 30 * k), (6000, 4, 6), FW, .5, 0) for k in range(2)]
ROCKS = []
for i in range(14):
    rk = prim('ico_sphere', 'rock%d' % i, (0, 0, 0), (12 + i % 4 * 6, 10 + i % 3 * 5, 8 + i % 2 * 5), ROCK, subdivisions=2); ROCKS.append((rk, -(170 + (i * 53) % 240), (i * 331) % 3000))

# ---------- lights ----------
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(68), 0, math.radians(120))); sun = bpy.context.object; sun.data.energy = 3.2; sun.data.angle = math.radians(2)
sun.data.color = (1., .88, .72)
bpy.ops.object.light_add(type='AREA', location=R + Vector((12, -30, 16))); key = bpy.context.object; key.data.size = 14
kt = key.constraints.new('TRACK_TO'); kt.target = WHEEL_R

cam, tgt = camera(sc, 5.6)

# ---------- motion: wheel angle and gear angle are integrated, so the clicks and the pedals stay exactly in step ----------
W = 6.0   # wheel turn rate (rad/s) when rolling at normal speed
SLOW = .22  # slow motion while we look inside
def slowmo(t): return 1 - (1 - SLOW) * span(t, at('xray', .0), at('xray', .35)) * (1 - span(t, at('backward', .0), at('backward', .25)))
def engaged(t): return span(t, at('pedal', .05), at('pedal', .25)) * (1 - span(t, at('coast', .05), at('coast', .25)))
def w_rate(t): return W * slowmo(t)
def g_rate(t):  # the gear only turns when you pedal (locked to the wheel), or backward when you back-pedal
    return w_rate(t) * engaged(t) - .55 * W * span(t, at('backward', .15), at('backward', .3)) * (1 - span(t, at('backward', .85), at('loop', .1)))
N = int((END + 2) * FPS) + 2
TW, TG = [0.], [0.]
for i in range(1, N):
    t = (i - 1) / FPS; TW.append(TW[-1] + w_rate(t) / FPS); TG.append(TG[-1] + g_rate(t) / FPS)
def th(arr, t): return arr[min(int(t * FPS), len(arr) - 1)]
PITCH_A = 2 * math.pi / NT
def pawl_angle(t):
    phi = th(TW, t) - th(TG, t)   # how far the ring has slid past the pawls
    frac = (phi / PITCH_A) % 1.
    coast = .42 * (1 - .8 * frac)   # the ramp pushes the pawl down, the tooth drop lets it snap up
    return .42 * engaged(t) + coast * (1 - engaged(t))

def hubc(dy=0.): return R + Vector((0, dy, 0))
SHOTS = {
    'wide': lambda t: (Vector((10, -215, 66)), Vector((10, 0, 60)), 24),
    'rear': lambda t: (R + Vector((14, -80, 10)), R + Vector((4, 0, 0)), 34),
    'hub': lambda t: (R + Vector((4, -24, 4)), hubc(-3), 45),
    'micro': lambda t: (R + Vector((1.5, -11.5, 2.2)), hubc(-2.3), 50),
    'pawl': lambda t: (R + Vector((2.6, -8.4, 2.9)), hubc(-2.3) + Vector((.9, 0, 1.2)), 70),
    'legs': lambda t: (Vector((-12, -150, 48)), Vector((-12, 0, 42)), 28),
}
PLAN = [
    (0, 'wide'), (at('problem', .6), 'rear'),
    (at('xray', 0), 'rear'), (at('xray', .45), 'hub'),
    (at('pawls', 0), 'hub'), (at('pawls', .35), 'micro'),
    (at('pedal', .7), 'micro'), (at('coast', .0), 'micro'),
    (at('click', 0), 'micro'), (at('click', .3), 'pawl'),
    (at('backward', 0), 'pawl'), (at('backward', 0), 'legs'), (at('backward', .8), 'legs'),
    (at('loop', 0), 'legs'), (at('loop', .55), 'wide'), (END + 1, 'wide'),
]

def update(t):
    tw, tg = th(TW, t), th(TG, t)
    WHEEL_R.rotation_euler = (0, tw, 0); WHEEL_F.rotation_euler = (0, tw, 0)
    GEAR.rotation_euler = (0, tg, 0)
    tc = tg * COG_R / RING_R; CRANK.rotation_euler = (0, tc, 0)
    a = pawl_angle(t)
    for e, s in zip(PAWLS, SIGN): e.rotation_euler = (0, s * a, 0)
    travel = tc * RING_R
    for i, l in enumerate(LINKS):
        p, d = chain_at(i * PITCH + travel); l.location = p; l.rotation_quaternion = Vector((1, 0, 0)).rotation_difference(d)
    see = span(t, at('xray', .2), at('xray', .6)) * (1 - span(t, at('backward', .0), at('backward', .2)))
    for b in FADE: b.inputs['Alpha'].default_value = 1 - .93 * see
    gone = see > .9   # the cassette, the outer freehub and the chain pull away so nothing hides the pawls
    for o in COGO + [FREEHUB] + LINKS: o.hide_render = gone
    # 2026-12-14 key frames: the near-side red chainstay and seatstay filled the hub close-ups. Hide them while the camera is in close.
    for n in ('chainstay-1', 'seatstay-1'):
        o = bpy.data.objects.get(n)
        if o: o.hide_render = cam.data.lens >= 40
    cam.data.dof.aperture_fstop = 5.6 if cam.data.lens < 30 else 22
    key.data.energy = 300 + 2500 * see
    bpy.context.view_layer.update()
    for (s, n), pe in zip(((-1, 'R'), (1, 'L')), PED):
        foot = pe.matrix_world.translation; hip = HIP + Vector((0, 10 * (1 if n == 'L' else -1), 0))
        kn, ft = ik(hip, foot + Vector((0, 0, 4)), 44, 44, Vector((1, 0, .2)))
        seg('thigh' + n, hip, kn, 7); seg('shin' + n, kn, ft, 5); blob('shoe' + n, foot + Vector((3, 0, 2)), (12, 4.5, 4))
    x = th(TW, t) * WR
    for i, o in enumerate(DASHES): o.location.x = 900 - ((x + i * 250) % 6000)
    for tr, y, off in TREES: tr.location = (2600 - ((x * .9 + off) % 5200), y, GROUND + 130)
    for i, p in enumerate(FENCE): p.location = (1500 - ((x + i * 200) % 6000), 230, 45)
    for rk, y, off in ROCKS: rk.location = (1500 - ((x + off) % 3000), y, GROUND)
    pos, look, lens = plan_camera(PLAN, SHOTS, t)
    cam.location = pos + Vector((math.sin(t * .7), math.cos(t * .5), math.sin(t * .4) * .6)) * .01 * (pos - look).length
    tgt.location = look; cam.data.lens = lens

render(sc, TL, update)
