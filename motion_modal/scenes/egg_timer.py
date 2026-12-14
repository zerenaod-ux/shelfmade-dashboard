"""How It Ticks 3D: how a wind-up kitchen timer counts down (2026-12-14, second 3D batch). Big object first: a red and white
timer next to an egg; it is twisted, ticks, and dings. Then the base turns see-through: the dial winds a flat spring, a toothed
escape wheel and a rocking anchor let it go one tooth at a time, the gears creep, a lever climbs a bump on the dial shaft and,
at zero, drops: the hammer hits the bell (slow motion). Units are metres. Script: scripts/ht3d/egg_timer.json"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_common import *  # noqa: F401,F403

sc, TL = setup(); at = timeline_at(TL); FPS = TL.get('fps', 24); END = TL['seconds']
studio(sc, floor=(.75, .72, .66), back=(.22, .3, .34), size=.45, power=1.1)
sc.view_settings.exposure = -.4

REDM = plastic('red', (.8, .06, .04), .28); RB = REDM.node_tree.nodes['Principled BSDF']; REDM.use_backface_culling = False
try: REDM.surface_render_method = 'BLENDED'
except Exception: pass
WHITE = plastic('white', (.93, .93, .9), .3); BLACK = plastic('black', (.03, .03, .03), .4)
BRASS = mat('brass', (.85, .62, .22), .28, 1.); STEEL = brushed('steel', (.7, .71, .73), .2); BLUE = mat('bluesteel', (.15, .25, .6), .25, 1.)
EGG = mat('egg', (.95, .9, .8), .5, bump=.1); WOOD = mat('board', (.55, .35, .18), .55, bump=.3)

box('board', (.03, .02, .006), (.3, .22, .012), WOOD, .006, 0)
Z = .012
# ---------- the big object: the timer ----------
BASE = cyl('base', (0, 0, Z + .02), .042, .04, REDM, verts=64, bevel=.006)
DIAL = bpy.data.objects.new('dial', None); sc.collection.objects.link(DIAL); DIAL.location = (0, 0, Z + .048)
def on_d(o): o.parent = DIAL; o.matrix_parent_inverse = Matrix(); return o
on_d(cyl('dialtop', (0, 0, 0), .043, .016, WHITE, verts=64, bevel=.004))
on_d(cyl('knob', (0, 0, .011), .012, .01, WHITE, verts=32, bevel=.003)); on_d(box('grip', (0, 0, .018), (.03, .006, .012), WHITE, .003, 1))
for k in range(60):
    a = k * 2 * math.pi / 60; L = .007 if k % 5 == 0 else .0035
    on_d(box('tickmark%d' % k, ((.04 - L / 2) * math.cos(a), (.04 - L / 2) * math.sin(a), .0082), (L, .0012, .0004), BLACK, 0, 0)).rotation_euler = (0, 0, a)
box('pointer', (0, -.044, Z + .045), (.004, .006, .008), BLACK, .001, 0)
ball('eggy', EGG, 48, 1.).scale = (.022, .022, .03); bpy.data.objects['eggy'].location = (.075, .05, Z + .03)

# ---------- inside the base ----------
SH = bpy.data.objects.new('arbor_shaft', None); sc.collection.objects.link(SH); SH.location = (0, 0, Z + .005)
def on_sh(o): o.parent = SH; o.matrix_parent_inverse = Matrix(); return o
on_sh(cyl('shaft', (0, 0, .02), .0025, .04, STEEL, verts=16))
def gear(name, r, teeth, m, z, parent):
    o = bpy.data.objects.new(name, None); sc.collection.objects.link(o); o.parent = parent; o.matrix_parent_inverse = Matrix()
    d = cyl(name + '_disc', (0, 0, 0), r, .0018, m, verts=64); d.parent = o; d.matrix_parent_inverse = Matrix()
    for k in range(teeth):
        a = k * 2 * math.pi / teeth
        tt = box(name + '_tooth%d' % k, (r * math.cos(a), r * math.sin(a), 0), (.0024, .0016, .0018), m, 0, 0); tt.rotation_euler = (0, 0, a); tt.parent = o; tt.matrix_parent_inverse = Matrix()
    o.location.z = z; return o
G1 = gear('gear_big', .026, 48, BRASS, .006, SH)
CAMD = cyl('cam_disc', (0, 0, .03), .014, .003, STEEL, verts=48); CAMD.parent = SH; CAMD.matrix_parent_inverse = Matrix()
bump = box('cam_bump', (.016, 0, .03), (.006, .006, .003), STEEL, .002, 0); bump.parent = SH; bump.matrix_parent_inverse = Matrix()
SPR = bpy.data.objects.new('spring_rot', None); sc.collection.objects.link(SPR); SPR.location = (0, 0, Z + .021)
pts = [((.004 + a * .000045) * math.cos(a * .1), (.004 + a * .000045) * math.sin(a * .1), 0) for a in range(0, 360)]
sp = tube('mainspring', pts, .0006, BLUE); sp.parent = SPR; sp.matrix_parent_inverse = Matrix()
G2 = bpy.data.objects.new('wheel_mid', None); sc.collection.objects.link(G2); G2.location = (.024, .022, Z + .011)
gear('gear_mid', .012, 24, BRASS, 0, G2); gear('pinion_mid', .005, 10, STEEL, -.005, G2)
cyl('arbor_mid', (.024, .022, Z + .01), .0015, .025, STEEL, verts=12)
ESC = bpy.data.objects.new('escape_wheel', None); sc.collection.objects.link(ESC); ESC.location = (-.012, .028, Z + .016)
cyl('escdisc', (0, 0, 0), .009, .0015, BRASS, verts=48).parent = ESC; bpy.data.objects['escdisc'].matrix_parent_inverse = Matrix()
for k in range(15):
    a = k * 2 * math.pi / 15
    tt = box('esctooth%d' % k, (.0105 * math.cos(a), .0105 * math.sin(a), 0), (.0045, .0012, .0015), BRASS, 0, 0); tt.rotation_euler = (0, 0, a + .5); tt.parent = ESC; tt.matrix_parent_inverse = Matrix()
cyl('arbor_esc', (-.012, .028, Z + .012), .0015, .02, STEEL, verts=12)
ANC = bpy.data.objects.new('anchor_pallet', None); sc.collection.objects.link(ANC); ANC.location = (-.012, .044, Z + .016)
for s in (1, -1):
    a = box('pallet%d' % s, (.006 * s, -.006, 0), (.0025, .012, .0015), STEEL, 0, 0); a.rotation_euler = (0, 0, -.45 * s); a.parent = ANC; a.matrix_parent_inverse = Matrix()
a = box('anchorbar', (0, 0, 0), (.016, .0025, .0015), STEEL, 0, 0); a.parent = ANC; a.matrix_parent_inverse = Matrix()
FOL = bpy.data.objects.new('lever_follower', None); sc.collection.objects.link(FOL); FOL.location = (.012, -.026, Z + .035)
f = box('followarm', (-.006, .01, 0), (.0025, .022, .002), STEEL, 0, 0); f.rotation_euler = (0, 0, .5); f.parent = FOL; f.matrix_parent_inverse = Matrix()
HAM = bpy.data.objects.new('hammer_lever', None); sc.collection.objects.link(HAM); HAM.location = (.006, -.024, Z + .022)
hm = box('hammerarm', (.006, -.001, 0), (.014, .002, .002), STEEL, 0, 0); hm.rotation_euler = (0, 0, -.15); hm.parent = HAM; hm.matrix_parent_inverse = Matrix()
hh = ball('hammerhead', STEEL, 16, .0035); hh.location = (.013, -.002, 0); hh.parent = HAM; hh.matrix_parent_inverse = Matrix()
BELL = prim('uv_sphere', 'bell', (.024, -.017, Z + .018), (1, 1, .55), BRASS, segments=48, ring_count=24, radius=.011)
cam, tgt = camera(sc, 22.)

# ---------- the dial angle D (degrees of time left) ----------
T_D1 = at('hook', .86); T_D2 = at('ding', .45)
KEYS = [(0, 0), (at('hook', .06), 0), (at('hook', .22), 240), (at('hook', .3), 240), (T_D1, 0), (at('wind', .12), 0), (at('wind', .55), 210),
        (at('problem', 1), 202), (at('escape', 1), 192), (at('gears', 1), 160), (at('cam', .9), 14), (T_D2, 0), (END, 0)]
def D(t):
    for (a, da), (b, db) in zip(KEYS, KEYS[1:]):
        if t <= b:
            u = (t - a) / max(b - a, 1e-6)
            return da + (db - da) * (ss(u) if db > da else u)
    return 0.
def ding_ang(t):
    for T, k in ((T_D2, .25), (T_D1, 1.)):        # the second ding plays in slow motion
        if t >= T:
            el = t - T; e = el if k == 1. else (k * el if el < 1.6 else k * 1.6 + el - 1.6)
            return math.radians(-18) * math.exp(-e * 6) * math.cos(e * 40) if e < 1.2 else 0.
    return 0.
def follower(t):
    d = D(t); return math.radians(25) * (1 - min(d, 40) / 40) * (d > .5)
def shell_alpha(t): return 1 - .84 * span(t, at('wind', .55), at('wind', .9)) * (1 - span(t, at('loop', .3), at('loop', .7)))

C = Vector((0, 0, Z + .03))
SHOTS = {
    'hero': lambda t: (Vector((.12 - .03 * span(t, 0, 2), -.17 + .04 * span(t, 0, 2), .09)), C + Vector((.015, .01, 0)), 42),
    'top': lambda t: (Vector((.02, -.09, .17)), Vector((0, 0, Z + .05)), 55),
    'orbit': orbit(C, .18, .06, -40, 40, at('wind', 0), at('wind', 1), 50),
    'spring': dolly((.08, -.1, .08), (.06, -.07, .07), (0, 0, Z + .021), at('wind', .55), at('wind', 1), 60, 70),
    'problem': orbit(C, .17, .1, 40, 80, at('problem', 0), at('problem', 1), 48),
    'escape': dolly((-.07, .1, .07), (-.045, .075, .055), (-.012, .036, Z + .016), at('escape', 0), at('escape', 1), 70, 85),
    'gears': orbit(Vector((.005, .015, Z + .012)), .12, .1, 160, 220, at('gears', 0), at('gears', 1), 55),
    'cam': dolly((.09, -.08, .06), (.065, -.06, .055), (.012, -.02, Z + .03), at('cam', 0), at('cam', 1), 65, 75),
    'ding': lambda t: (Vector((.085, -.07, .04)), Vector((.028, -.02, Z + .02)), 75),
    'wide': orbit(C, .2, .06, 100, 40, at('loop', 0), at('loop', .6), 45),
    'start': lambda t: SHOTS['hero'](0),
}
PLAN = [
    (0, 'hero'), (at('hook', .28), 'hero'), (at('hook', .28), 'top'), (at('hook', 1), 'top'),
    (at('wind', 0), 'orbit'), (at('wind', .55), 'orbit'), (at('wind', .55), 'spring'), (at('wind', 1), 'spring'),
    (at('problem', 0), 'problem'), (at('problem', 1), 'problem'),
    (at('escape', 0), 'escape'), (at('escape', 1), 'escape'),
    (at('gears', 0), 'gears'), (at('gears', 1), 'gears'),
    (at('cam', 0), 'cam'), (at('cam', 1), 'cam'),
    (at('ding', 0), 'ding'), (at('ding', 1), 'ding'),
    (at('loop', 0), 'wide'), (at('loop', .6), 'wide'), (END - .15, 'start'), (END + 1, 'start'),
]

def update(t):
    d = math.radians(D(t))
    DIAL.rotation_euler = (0, 0, d); SH.rotation_euler = (0, 0, d); SPR.rotation_euler = (0, 0, d * 1.8)
    G2.rotation_euler = (0, 0, -d * 2.2); e = d * 40; ESC.rotation_euler = (0, 0, e)
    ANC.rotation_euler = (0, 0, math.radians(9) * math.sin(e * 15 / 2))
    FOL.rotation_euler = (0, 0, follower(t))
    HAM.rotation_euler = (0, 0, follower(t) * .6 + ding_ang(t))
    RB.inputs['Alpha'].default_value = shell_alpha(t)
    pos, look, lens = plan_camera(PLAN, SHOTS, t)
    dd = (pos - look).length; hit = any(T < t < T + .15 for T in (T_D1, T_D2 + 0.))
    cam.location = pos + breathe(t, dd) + shake(t, .006 * dd) * hit; tgt.location = look; cam.data.lens = lens

render(sc, TL, update)
