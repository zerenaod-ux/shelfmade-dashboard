"""How It Ticks 3D: the automatic watch (2026-12-14). Big object first: a steel watch tumbles onto a walnut desk and
keeps ticking with no battery. Then it floats up and flips to show the glass back: the gold half-moon rotor swings,
turns the gear train one way only, winds the mainspring in its drum, and a tiny click stops it slipping back.
Units are centimetres (the case is 4 cm across). Script: scripts/ht3d/automatic_watch.json"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_common import *  # noqa: F401,F403

sc, TL = setup(); at = timeline_at(TL); FPS = TL.get('fps', 24); END = TL['seconds']
sky(sc, .12, 20, 200); sc.view_settings.exposure = -1.4

# ---------- materials ----------
def woodmat(name, c0, c1, scale=.04, rough=.4):
    m = mat(name, c1, rough, coat=.4); n = m.node_tree
    wv = n.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'X'; wv.inputs['Scale'].default_value = scale
    wv.inputs['Distortion'].default_value = 7; wv.inputs['Detail'].default_value = 4
    r = n.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = (*c0, 1); r.color_ramp.elements[1].color = (*c1, 1)
    n.links.new(wv.outputs['Fac'], r.inputs['Fac']); n.links.new(r.outputs['Color'], n.nodes['Principled BSDF'].inputs['Base Color'])
    return m
DESK = woodmat('desk', (.07, .03, .015), (.24, .12, .05))
STEEL = mat('steel', (.72, .73, .75), .28, 1.); POLISH = mat('polish', (.85, .86, .88), .18, 1.)
DIAL = mat('dial', (.02, .07, .25), .3, .4); WHITE = mat('index', (.92, .92, .9), .25, .6); RED = mat('red', (.9, .12, .05), .3, coat=.5)
GLASS = mat('glass', (.95, .97, 1.), .02, glass=1.); LEATHER = mat('leather', (.22, .1, .04), .55, bump=.25)
GOLD = mat('gold', (.95, .72, .35), .3, 1.); BRASS = mat('brass', (.88, .6, .26), .3, 1.); RHOD = mat('plate', (.7, .7, .72), .35, 1.)
RUBY = mat('ruby', (.8, .02, .05), .05, glass=.6); BLUE = mat('blued', (.05, .1, .35), .25, 1.)
SPRINGM = mat('mainspring', (.55, .56, .6), .25, 1.); LID = mat('lid', (.88, .6, .26), .3, 1., alpha=.25)
MUG = mat('mug', (.12, .3, .28), .25, coat=.6); COFFEE = mat('coffee', (.05, .02, .01), .05); BOOK = mat('book', (.1, .18, .12), .6, bump=.15)
PAGES = mat('pages', (.9, .87, .8), .8); KEYM = mat('key', (.75, .62, .35), .3, 1.)
# gold rotor with Geneva stripes
gn = GOLD.node_tree; gw = gn.nodes.new('ShaderNodeTexWave'); gw.inputs['Scale'].default_value = 1.6; gw.inputs['Distortion'].default_value = 0
gr = gn.nodes.new('ShaderNodeValToRGB'); gr.color_ramp.elements[0].color = (.8, .58, .25, 1); gr.color_ramp.elements[1].color = (.98, .8, .45, 1)
gn.links.new(gw.outputs['Fac'], gr.inputs['Fac']); gn.links.new(gr.outputs['Color'], gn.nodes['Principled BSDF'].inputs['Base Color'])

# ---------- the desk and props ----------
prim('plane', 'desk', (0, 0, 0), (80, 60, 1), DESK)
cyl('mug', (-16, 14, 5), 4.2, 10, MUG, verts=96, bevel=.2); cyl('coffee', (-16, 14, 9.6), 3.9, .1, COFFEE, verts=96)
prim('torus', 'handle', (-20.6, 14, 5.4), (1, 1, 1), MUG, (math.radians(90), 0, 0), major_radius=2.1, minor_radius=.5)
box('notebook', (14, 12, .9), (15, 21, 1.8), BOOK, .3, 2, rot=(0, 0, math.radians(-14)))
box('nbpages', (14, 12, .9), (14.4, 20.4, 1.4), PAGES, .05, 0, rot=(0, 0, math.radians(-14)))
prim('torus', 'keyring', (9, -10, .25), (1, 1, 1), KEYM, (0, 0, 0), major_radius=1.4, minor_radius=.12)
for k, a in enumerate((.3, 1.2)):
    box('key%d' % k, (9 + 3.2 * math.cos(a), -10 + 3.2 * math.sin(a), .25), (5, 1.4, .25), KEYM, .1, 0, rot=(0, 0, a))

# ---------- THE BIG OBJECT: the watch (local z points out of the dial) ----------
WATCH = bpy.data.objects.new('watch', None); sc.collection.objects.link(WATCH); WATCH.rotation_mode = 'QUATERNION'
def wpart(o): o.parent = WATCH; o.matrix_parent_inverse = Matrix(); return o
case = wpart(cyl('case', (0, 0, 0), 2.0, 1.1, STEEL, verts=128, bevel=.06))
hollow = cyl('hollow', (0, 0, -.35), 1.72, 1.2, None, verts=96); wpart(hollow); hollow.hide_render = True; hollow.display_type = 'WIRE'
md = case.modifiers.new('hollow', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = hollow; md.solver = 'EXACT'; case.modifiers.move(len(case.modifiers) - 1, 0)
wpart(prim('torus', 'bezel', (0, 0, .55), (1, 1, 1), POLISH, major_radius=1.95, minor_radius=.12, major_segments=128, minor_segments=24))
wpart(cyl('dial', (0, 0, .42), 1.86, .06, DIAL, verts=128)); wpart(cyl('crystal', (0, 0, .6), 1.86, .08, GLASS, verts=128))
for k in range(12):
    a = k * math.pi / 6; w = .14 if k else .2
    wpart(box('idx%d' % k, (1.5 * math.sin(a), 1.5 * math.cos(a), .47), (w, .42, .05), WHITE, .02, 0, rot=(0, 0, -a)))
HANDS = {}
for name, L, W, z, m in (('hour', 1.0, .14, .5, WHITE), ('minute', 1.5, .1, .53, WHITE), ('second', 1.68, .035, .56, RED)):
    pv = bpy.data.objects.new('pv_' + name, None); sc.collection.objects.link(pv); wpart(pv)
    h = box('hand_' + name, (0, L / 2 - .15, z), (W, L, .025), m, .008, 0); h.parent = pv; h.matrix_parent_inverse = Matrix(); HANDS[name] = pv
wpart(cyl('cap', (0, 0, .58), .09, .04, RED))
wpart(cyl('crown', (2.15, 0, 0), .32, .4, POLISH, (0, math.radians(90), 0), 48, .02))
for sx in (1, -1):
    for sy in (1, -1):
        wpart(box('lug', (sx * 1.0, sy * 2.05, -.05), (.45, .7, .55), STEEL, .08, 1))
for sy in (1, -1):   # leather strap, a gentle curve down from each end
    for k, (dy, dz, tilt) in enumerate(((2.9, -.15, -.12), (4.6, -.55, -.35), (6.0, -1.3, -.7))):
        wpart(box('strap%d%d' % (sy, k), (0, sy * dy, dz), (2.0, 1.8, .32), LEATHER, .1, 1, rot=(sy * -tilt, 0, 0)))
# ---------- THE MICRO THING: the movement, seen through the glass back (local -z side) ----------
wpart(cyl('plate', (0, 0, -.05), 1.7, .1, RHOD, verts=128)); wpart(cyl('back', (0, 0, -.56), 1.72, .06, GLASS, verts=128))
def gear(name, loc, r, teeth, thick, m, pinion=0.):
    pv = bpy.data.objects.new('g_' + name, None); sc.collection.objects.link(pv); pv.location = loc; wpart(pv)
    for o in [cyl(name, (0, 0, 0), r, thick, m, verts=64)] + [box('%s_t%d' % (name, k), (r * math.cos(k * 2 * math.pi / teeth), r * math.sin(k * 2 * math.pi / teeth), 0),
                                                               (.09, .05, thick), m, .005, 0, rot=(0, 0, k * 2 * math.pi / teeth)) for k in range(teeth)]:
        o.parent = pv; o.matrix_parent_inverse = Matrix()
    for k in range(4):  # spokes cut-outs read as dark windows
        sp = box('%s_win%d' % (name, k), (r * .5 * math.cos(k * math.pi / 2 + .78), r * .5 * math.sin(k * math.pi / 2 + .78), -thick / 2 - .002), (r * .45, r * .3, .005), BLUE, .002, 0, rot=(0, 0, k * math.pi / 2 + .78))
        sp.parent = pv; sp.matrix_parent_inverse = Matrix()
    j = cyl(name + '_jewel', (0, 0, -thick / 2 - .02), .07, .04, RUBY, verts=24); j.parent = pv; j.matrix_parent_inverse = Matrix()
    return pv
ZG = -.2
G = [gear('wheel1', (.95, .45, ZG), .42, 30, .06, BRASS), gear('wheel2', (.45, 1.05, ZG - .03), .3, 24, .06, BRASS),
     gear('wheel3', (-.15, .95, ZG), .25, 20, .06, BRASS)]
BARREL = gear('barrel', (-.7, .35, ZG - .02), .62, 40, .12, BRASS)
lid = cyl('lid', (-.7, .35, ZG - .1), .6, .02, LID, verts=96); wpart(lid)
RATCHET = gear('ratchet', (-.7, .35, ZG - .13), .4, 20, .04, POLISH)
CLICK = bpy.data.objects.new('click_pv', None); sc.collection.objects.link(CLICK); CLICK.location = (-.7 + .62, .35 - .3, ZG - .14); wpart(CLICK)
cl = box('click', (-.14, .02, 0), (.3, .08, .04), BLUE, .01, 0, rot=(0, 0, .5)); cl.parent = CLICK; cl.matrix_parent_inverse = Matrix()
BAL = gear('balance', (.6, -.75, ZG - .05), .42, 0, .05, GOLD)
for k in range(3):
    s = box('bal_spoke%d' % k, (0, 0, 0), (.8, .04, .04), GOLD, .005, 0, rot=(0, 0, k * math.pi / 3)); s.parent = BAL; s.matrix_parent_inverse = Matrix()
for (x, y) in ((1.3, -.3), (-1.2, -.6), (.1, -1.3), (-.2, .3)):
    wpart(cyl('screw', (x, y, ZG + .05), .09, .05, BLUE, verts=24))
# the mainspring inside the barrel (a spiral rebuilt each frame as it winds)
mcv = bpy.data.curves.new('mainspring', 'CURVE'); mcv.dimensions = '3D'; mcv.bevel_depth = .012; mcv.bevel_resolution = 2
msp = mcv.splines.new('POLY'); NMS = 600; msp.points.add(NMS - 1)
MSPR = bpy.data.objects.new('mainspring', mcv); sc.collection.objects.link(MSPR); MSPR.data.materials.append(SPRINGM); wpart(MSPR)
def set_mainspring(w, ang):
    turns = 5 + 5 * w; r_out = .55 - .22 * w
    for i in range(NMS):
        f = i / (NMS - 1); a = f * 2 * math.pi * turns + ang * (1 - f); r = .12 + (r_out - .12) * f
        msp.points[i].co = (-.7 + r * math.cos(a), .35 + r * math.sin(a), ZG - .06, 1)
# the rotor: a half-moon of gold on the centre post
ROTOR = bpy.data.objects.new('rotor_pv', None); sc.collection.objects.link(ROTOR); ROTOR.location = (0, 0, -.42); wpart(ROTOR)
rot = cyl('rotor', (0, 0, 0), 1.62, .08, GOLD, verts=128); rot.parent = ROTOR; rot.matrix_parent_inverse = Matrix()
cut = box('rotorcut', (0, 1.0, 0), (4, 2, 1), None, 0, 0); cut.parent = ROTOR; cut.matrix_parent_inverse = Matrix(); cut.hide_render = True; cut.display_type = 'WIRE'
rm = rot.modifiers.new('half', 'BOOLEAN'); rm.operation = 'DIFFERENCE'; rm.object = cut; rm.solver = 'EXACT'
rim = prim('torus', 'rotor_rim', (0, 0, 0), (1, 1, 1), GOLD, major_radius=1.5, minor_radius=.11, major_segments=128, minor_segments=16)
rim.parent = ROTOR; rim.matrix_parent_inverse = Matrix(); rm2 = rim.modifiers.new('half', 'BOOLEAN'); rm2.operation = 'DIFFERENCE'; rm2.object = cut; rm2.solver = 'EXACT'
hub = cyl('rotor_hub', (0, 0, -.02), .22, .12, POLISH, verts=48); hub.parent = ROTOR; hub.matrix_parent_inverse = Matrix()

# ---------- lights ----------
bpy.ops.object.light_add(type='AREA', location=(-18, 12, 26)); lamp = bpy.context.object; lamp.data.energy = 9000; lamp.data.size = 14; lamp.data.color = (1., .82, .6)
lamp.rotation_euler = (math.radians(35), 0, math.radians(-125))
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(50), 0, math.radians(30))); sun = bpy.context.object; sun.data.energy = 1.5; sun.data.color = (.8, .88, 1.)
bpy.ops.object.light_add(type='AREA', location=(0, 0, 0)); key = bpy.context.object; key.data.size = 3; key.data.color = (1., .95, .88)
kt = key.constraints.new('TRACK_TO'); kt.target = WATCH
cam, tgt = camera(sc, 9.)

# ---------- motion (all from time t) ----------
def rotor_speed(t):   # radians per second; swings back and forth, then spins, then stops
    swing = 4.5 * math.sin(2.6 * t) * span(t, at('xray', .7), at('rotor', .2))
    spin = 5.5 * span(t, at('rotor', .6), at('gears', .1)) * (1 - span(t, at('secret', .2), at('secret', .45)))
    return (swing + spin) * (1 - span(t, at('power', .0), at('power', .2)))
_PHI, _ABS = [0.], [0.]
for i in range(1, int((END + 2) * FPS) + 2):
    v = rotor_speed((i - 1) / FPS) / FPS; _PHI.append(_PHI[-1] + v); _ABS.append(_ABS[-1] + abs(v))
def idx(t): return max(0, min(int(t * FPS), len(_PHI) - 1))
WMAX = _ABS[idx(at('secret', .5))] or 1.
def wind(t):   # 0 relaxed .. 1 wound; it unwinds a little through the day (power beat)
    return min(_ABS[idx(t)] / WMAX, 1.) - .25 * span(t, at('power', .1), at('power', .95)) + .25 * span(t, at('loop', .5), at('loop', .9))
def pose(t):
    """Watch position and rotation: tumbles onto the desk (frame 1 is mid-air), floats up and flips to show its back,
    rocks like a wrist while the rotor swings, flips back, and lifts off again at the end (the loop)."""
    land = span(t, 0, at('problem', .1)); bounce = .6 * math.sin(math.pi * span(t, at('problem', .1), at('problem', .18)))
    up = span(t, at('xray', .05), at('xray', .35)) * (1 - span(t, at('power', 0), at('power', .25)))
    lift_end = span(t, at('loop', .6), at('loop', .98))
    z = 1.2 + 4.5 * (1 - land) + bounce + 3.5 * up + 4.5 * lift_end
    flip = math.pi * span(t, at('xray', .2), at('xray', .6)) * (1 - span(t, at('power', .0), at('power', .25)))
    tumble = (1 - land) + lift_end                     # frame 1 and the last frame match: mid-air, tilted, spinning
    rock = math.radians(22) * math.sin(2.6 * t) * span(t, at('xray', .7), at('rotor', .2)) * (1 - span(t, at('gears', .05), at('gears', .3)))
    q = Quaternion((0, 0, 1), .6 * tumble + .2) @ Quaternion((1, 0, 0), flip + .7 * tumble) @ Quaternion((0, 1, 0), rock + .4 * tumble)
    return Vector((0, 0, z)), q
def world(o, v=(0, 0, 0)): return o.matrix_world @ Vector(v)
SHOTS = {
    'wide': lambda t: (Vector((15, -24, 15)), world(WATCH) + Vector((0, 2, 0)), 50),
    'dial': lambda t: (world(WATCH) + Vector((1.5, -4.5, 7.5)), world(WATCH), 60),
    'back': lambda t: (world(WATCH) + Vector((1.5, -5, 8)), world(WATCH), 55),
    'gears': lambda t: (world(G[1]) + Vector((.6, -1.6, 3.2)), world(G[1]), 70),
    'barrel': lambda t: (world(BARREL) + Vector((.5, -1.5, 2.8)), world(BARREL), 72),
    'click': lambda t: (world(CLICK) + Vector((.4, -1.1, 1.9)), world(CLICK) + Vector((-.15, .05, 0)), 85),
}
PLAN = [
    (0, 'wide'), (at('problem', .5), 'wide'), (at('problem', 1), 'dial'),
    (at('xray', .1), 'dial'), (at('xray', .7), 'back'),
    (at('gears', 0), 'back'), (at('gears', .35), 'gears'),
    (at('spring', 0), 'gears'), (at('spring', .3), 'barrel'),
    (at('secret', .1), 'barrel'), (at('secret', .45), 'click'),
    (at('power', 0), 'click'), (at('power', .35), 'dial'),
    (at('loop', .2), 'dial'), (at('loop', .85), 'wide'), (END + 1, 'wide'),
]
def update(t):
    pos, q = pose(t); WATCH.location = pos; WATCH.rotation_quaternion = q
    phi = _PHI[idx(t)]; ROTOR.rotation_euler = (0, 0, phi)
    drive = _ABS[idx(t)]                                    # the reverser: any swing turns the train the same way
    for k, (g, ratio) in enumerate(zip(G, (.5, -1.1, 2.2))): g.rotation_euler = (0, 0, drive * ratio)
    w = max(0., wind(t)); ra = w * 2 * math.pi * 1.2; RATCHET.rotation_euler = (0, 0, ra); BARREL.rotation_euler = (0, 0, -t * .05)
    pitch = 2 * math.pi / 20; ph = (ra % pitch) / pitch; CLICK.rotation_euler = (0, 0, math.radians(14) * ph)   # rides up each tooth, snaps down
    set_mainspring(w, ra)
    BAL.rotation_euler = (0, 0, math.radians(200) * math.sin(2 * math.pi * 1.5 * t))
    sec = -2 * math.pi * (t / 60.) - .9; HANDS['second'].rotation_euler = (0, 0, sec)
    HANDS['minute'].rotation_euler = (0, 0, -1.2 + sec / 60); HANDS['hour'].rotation_euler = (0, 0, -3.9 + sec / 720)
    bpy.context.view_layer.update()
    micro = span(t, at('xray', .5), at('xray', .9)) * (1 - span(t, at('power', .1), at('power', .4)))
    key.location = world(WATCH) + Vector((3, -4, 8)); key.data.energy = 30 + 150 * micro
    # 2026-12-14 key-frame check: the sapphire back (full glass) blurred and washed out every close-up, and the rotor hid the
    # gears and spring. Cut the back away in the close-ups, and lift the rotor away while the gears, spring and click are shown.
    bpy.data.objects['back'].hide_render = micro > .3
    away = span(t, at('gears', .1), at('gears', .3)) * (1 - span(t, at('power', .1), at('power', .3))) > .5
    for o in ROTOR.children: o.hide_render = away if o.name != 'rotorcut' else True
    p, look, lens = plan_camera(PLAN, SHOTS, t)
    cam.location = p + Vector((math.sin(t * .6), math.cos(t * .45), math.sin(t * .35) * .5)) * .012 * (p - look).length
    tgt.location = look; cam.data.lens = lens; cam.data.dof.aperture_fstop = 9 + 9 * micro

render(sc, TL, update)
