"""How It Ticks 3D: the ballpoint pen (2026-12-14). Big object first (a real desk, a clear pen writing on lined paper),
then the micro secret: the tip is cut open to show the tiny steel ball in its socket, the ink behind it, and the ball
rolling ink onto the paper. Units are centimetres (the pen is about 14 long). Script: scripts/ht3d/ballpoint_pen.json"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_common import *  # noqa: F401,F403

sc, TL = setup(); at = timeline_at(TL); FPS = TL.get('fps', 24); END = TL['seconds']
sky(sc, .2, 30, 160); sc.view_settings.exposure = -1.0

# ---------- materials ----------
WOOD = mat('wood', (.32, .17, .08), .45, coat=.3)
wn = WOOD.node_tree; wv = wn.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'RINGS'; wv.inputs['Scale'].default_value = .02
wv.inputs['Distortion'].default_value = 6; wv.inputs['Detail'].default_value = 3
wr = wn.nodes.new('ShaderNodeValToRGB'); wr.color_ramp.elements[0].color = (.16, .07, .03, 1); wr.color_ramp.elements[1].color = (.42, .23, .11, 1)
wn.links.new(wv.outputs['Fac'], wr.inputs['Fac']); wn.links.new(wr.outputs['Color'], wn.nodes['Principled BSDF'].inputs['Base Color'])
PAPER = mat('paper', (.93, .92, .88), .9, bump=.05)
pn = PAPER.node_tree; pw = pn.nodes.new('ShaderNodeTexWave'); pw.bands_direction = 'Y'; pw.inputs['Scale'].default_value = .393
tc = pn.nodes.new('ShaderNodeTexCoord'); pn.links.new(tc.outputs['Object'], pw.inputs['Vector'])
pr = pn.nodes.new('ShaderNodeValToRGB'); pr.color_ramp.elements[0].position = .965; pr.color_ramp.elements[0].color = (.93, .92, .88, 1)
pr.color_ramp.elements[1].position = 1.0; pr.color_ramp.elements[1].color = (.45, .62, .85, 1)
pn.links.new(pw.outputs['Fac'], pr.inputs['Fac']); pn.links.new(pr.outputs['Color'], pn.nodes['Principled BSDF'].inputs['Base Color'])
BARREL = mat('barrel', (.9, .95, 1.), .03, glass=1.)
PLUG = mat('plug', (.02, .12, .6), .35, coat=.6); TIPM = mat('tip', (.85, .58, .25), .32, 1); COLLAR = mat('collar', (.95, .95, .95), .3)
TUBE = mat('tube', (.95, .97, 1.), .05, glass=.9); INK = mat('ink', (.01, .03, .35), .08, coat=1.); TRAIL = mat('trail', (.02, .05, .4), .25)
CUTFACE = mat('cutface', (.8, .76, .62), .3, .9)
MUG = mat('mug', (.9, .9, .88), .15, coat=.5); COFFEE = mat('coffee', (.06, .025, .01), .05); BOOK = mat('book', (.55, .1, .06), .6, bump=.1)
PAGES = mat('pages', (.9, .88, .82), .8)

# ---------- the desk: wood, lined paper (with earlier lines already written), a mug, a book ----------
prim('plane', 'desk', (0, 0, -.06), (90, 70, 1), WOOD)
paper = box('paper', (2, 4, -.03), (21, 29.7, .06), PAPER, .02, 0)
cyl('mug', (-19, 24, 4.5), 4, 9, MUG, verts=96, bevel=.2); cyl('coffee', (-19, 24, 8.6), 3.7, .1, COFFEE, verts=96)
prim('torus', 'handle', (-23.3, 24, 4.8), (1, 1, 1), MUG, (math.radians(90), 0, 0), major_radius=2, minor_radius=.45)
box('book', (17, 18, 1.2), (16, 22, 2.4), BOOK, .25, 2, rot=(0, 0, math.radians(12)))
box('pages', (17, 18, 1.2), (15.4, 21.4, 2.0), PAGES, .05, 0, rot=(0, 0, math.radians(12)))

# ---------- the writing path: cursive loops along one ruled line ----------
LINE_Y, X0 = 2.4, -6.0
def P(w):  # point on the paper for writing progress w
    return Vector((X0 + .5 * w - .3 * math.sin(2.8 * w), LINE_Y + .32 * (1 - math.cos(2.8 * w)), 0.))
def trail_curve(name, w0, w1, dy=0., n=900):
    cv = bpy.data.curves.new(name, 'CURVE'); cv.dimensions = '3D'; cv.bevel_depth = .028; cv.bevel_resolution = 2
    sp = cv.splines.new('POLY'); sp.points.add(n - 1)
    for i in range(n):
        p = P(w0 + (w1 - w0) * i / (n - 1)); sp.points[i].co = (p.x, p.y + dy, .004, 1)
    o = bpy.data.objects.new(name, cv); sc.collection.objects.link(o); o.data.materials.append(TRAIL); o.scale = (1, 1, .25); return o
for k, (w0, w1) in enumerate(((0, 22), (0, 25), (0, 19))):  # three lines already written above
    trail_curve('old%d' % k, w0, w1, dy=.8 * (k + 1) * 1.0 + 0.)
W_SPEED = 1.15
def writing(t):  # is the pen writing at time t (1) or lifted (0)
    on = (span(t, 0, .2) * (1 - span(t, at('problem', .8), at('problem', .95)))
          + span(t, at('roll', .05), at('roll', .2)) * (1 - span(t, at('stop', .12), at('stop', .3)))
          + span(t, at('loop', .1), at('loop', .25)))
    return min(1., on)
_W = [0.]
for i in range(1, int((END + 2) * FPS) + 2):
    _W.append(_W[-1] + W_SPEED / FPS * writing((i - 1) / FPS))
def w_at(t): return _W[min(int(t * FPS), len(_W) - 1)]
WMAX = _W[-1] + .01
NEW = trail_curve('trail', 0, WMAX)
NEW.data.bevel_factor_mapping_end = 'SPLINE'

# ---------- the pen (local +z runs from the ball up the barrel) ----------
R = .09  # the steel ball radius
PEN = bpy.data.objects.new('pen', None); sc.collection.objects.link(PEN); PEN.rotation_mode = 'QUATERNION'
U = Vector((-.35, -.45, .82)).normalized()
PEN_Q = Vector((0, 0, 1)).rotation_difference(U)
def part(o): o.parent = PEN; o.matrix_parent_inverse = Matrix(); return o
CUTTABLE = []
def cpart(o): CUTTABLE.append(o); return part(o)
cpart(cone('tipcone', (0, 0, .58), .075, .24, 1.0, TIPM))       # brass tip; its mouth (.075) is smaller than the ball, so the ball can't fall out
cpart(cone('collar', (0, 0, 1.4), .24, .34, .7, COLLAR))
cpart(cyl('channel', (0, 0, .55), .05, .9, INK, verts=32))      # ink in the narrow channel, touching the back of the ball
cpart(cyl('refill', (0, 0, 6.8), .17, 10.6, TUBE, verts=48))
cpart(cyl('inkcol', (0, 0, 5.6), .13, 8.0, INK, verts=48))
barrel = cpart(cyl('barrel', (0, 0, 7.2), .42, 11.6, BARREL, verts=6, bevel=.04))
part(cyl('endplug', (0, 0, 13.25), .36, .6, PLUG, verts=6, bevel=.04))
part(box('clipless_ridge', (0, .38, 12.0), (.05, .1, 1.6), PLUG, .02, 0))
BALL = ball('ball', None, 64, R)
bm = mat('ballmat', (.85, .85, .87), .08, 1.); nn = bm.node_tree.nodes; bsdf = nn['Principled BSDF']
# ink on the ball: the back half (toward the pen) is wet with ink (pen space), plus small ink spots that turn with the ball
tcp = nn.new('ShaderNodeTexCoord'); tcp.object = PEN; sep = nn.new('ShaderNodeSeparateXYZ'); bm.node_tree.links.new(tcp.outputs['Object'], sep.inputs['Vector'])
wet = nn.new('ShaderNodeMapRange'); wet.inputs['From Min'].default_value = -.01; wet.inputs['From Max'].default_value = .03
bm.node_tree.links.new(sep.outputs['Z'], wet.inputs['Value'])
tco = nn.new('ShaderNodeTexCoord'); noi = nn.new('ShaderNodeTexNoise'); noi.inputs['Scale'].default_value = 30; bm.node_tree.links.new(tco.outputs['Object'], noi.inputs['Vector'])
spot = nn.new('ShaderNodeValToRGB'); spot.color_ramp.elements[0].position = .55; spot.color_ramp.elements[1].position = .6
bm.node_tree.links.new(noi.outputs['Fac'], spot.inputs['Fac'])
mx = nn.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; bm.node_tree.links.new(wet.outputs['Result'], mx.inputs[0]); bm.node_tree.links.new(spot.outputs['Color'], mx.inputs[1])
mixc = nn.new('ShaderNodeMix'); mixc.data_type = 'RGBA'; mixc.inputs['A'].default_value = (.85, .85, .87, 1); mixc.inputs['B'].default_value = (.01, .03, .35, 1)
bm.node_tree.links.new(mx.outputs['Value'], mixc.inputs['Factor']); bm.node_tree.links.new(mixc.outputs['Result'], bsdf.inputs['Base Color'])
mixm = nn.new('ShaderNodeMath'); mixm.operation = 'SUBTRACT'; mixm.inputs[0].default_value = 1.; bm.node_tree.links.new(mx.outputs['Value'], mixm.inputs[1])
bm.node_tree.links.new(mixm.outputs['Value'], bsdf.inputs['Metallic'])
BALL.data.materials.append(bm); BALL.rotation_mode = 'QUATERNION'
# the cut: a hidden box that slides in from the side and slices the tip in half (the ball stays whole)
CUT = box('cutter', (0, 0, 0), (10, 10, 40), None, 0, 0); CUT.hide_render = True; CUT.display_type = 'WIRE'; part(CUT)
# the tip is hollow like a real one: a round socket for the ball and a thin bore for the ink (seen once it is cut open)
SOCK = ball('socket_hole', None, 48, R + .004); part(SOCK); SOCK.hide_render = True; SOCK.display_type = 'WIRE'
BORE = cyl('bore', (0, 0, .7), .058, 1.4, None, verts=32); part(BORE); BORE.hide_render = True; BORE.display_type = 'WIRE'
tipcone = bpy.data.objects['tipcone']
for hole in (SOCK, BORE):
    md = tipcone.modifiers.new('hole', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = hole; md.solver = 'EXACT'
for o in CUTTABLE:
    md = o.modifiers.new('cut', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = CUT; md.solver = 'EXACT'
    if o.modifiers.get('b'): o.modifiers.move(len(o.modifiers) - 1, 0)

# ---------- lights ----------
bpy.ops.object.light_add(type='AREA', location=(14, -18, 26)); win = bpy.context.object; win.data.energy = 2600; win.data.size = 22
win.rotation_euler = (math.radians(40), 0, math.radians(35))
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(55), 0, math.radians(150))); sun = bpy.context.object; sun.data.energy = 2.2; sun.data.angle = math.radians(3)
bpy.ops.object.light_add(type='AREA', location=(0, 0, 0)); key = bpy.context.object; key.data.size = 1.2
KT = key.constraints.new('TRACK_TO'); KT.target = BALL

cam, tgt = camera(sc, 8.)

# ---------- motion ----------
def lift(t): return 1.4 * (span(t, at('problem', .82), at('problem', .97)) * (1 - span(t, at('roll', .03), at('roll', .18)))
                           + span(t, at('stop', .1), at('stop', .3)) * (1 - span(t, at('loop', .05), at('loop', .2))))
_Q = [Quaternion()]
for i in range(1, len(_W)):
    a, b = P(_W[i - 1]), P(_W[i]); d = b - a
    if d.length > 1e-7: _Q.append(Quaternion(Vector((0, 0, 1)).cross(d).normalized(), d.length / R) @ _Q[-1])
    else: _Q.append(_Q[-1])
def tip(t):  # the ball centre
    return P(w_at(t)) + Vector((0, 0, R + lift(t)))
def local(t, v):  # a point given in the pen's own frame -> world
    return tip(t) + PEN_Q @ Vector(v)
SHOTS = {
    'wide': lambda t: (tip(t) + Vector((9.5, -15.5, 9.5)), tip(t) + Vector((-2.4, -2.8, 4.4)), 34),
    'mid': lambda t: (tip(t) + Vector((4, -7, 4.5)), tip(t) + Vector((-.6, .2, 1.6)), 40),
    'cut': lambda t: (local(t, (3.4, -.3, .9)), local(t, (0, 0, .75)), 50),
    'socket': lambda t: (local(t, (1.05, -.1, .12)), local(t, (0, 0, .07)), 60),
    'ink': lambda t: (local(t, (1.5, -.15, .55)), local(t, (0, 0, .4)), 55),
    'roll': lambda t: (tip(t) + Vector((1.3, -1.0, .42)), tip(t) + Vector((-.25, .05, .06)), 48),
    'line': lambda t: (tip(t) + Vector((2.3, -2.6, 1.7)), tip(t) + Vector((-.5, .15, .1)), 42),
}
PLAN = [
    (0, 'wide'), (at('problem', .55), 'mid'),
    (at('xray', 0), 'mid'), (at('xray', .45), 'cut'),
    (at('secret', 0), 'cut'), (at('secret', .3), 'socket'),
    (at('ink', 0), 'socket'), (at('ink', .3), 'ink'),
    (at('roll', 0), 'ink'), (at('roll', .3), 'roll'),
    (at('line', 0), 'roll'), (at('line', .35), 'line'),
    (at('stop', .05), 'line'), (at('stop', .4), 'mid'),
    (at('loop', 0), 'mid'), (at('loop', .6), 'wide'), (END + 1, 'wide'),
]

def update(t):
    PEN.location = tip(t); PEN.rotation_quaternion = PEN_Q
    BALL.location = tip(t); BALL.rotation_quaternion = _Q[min(int(t * FPS), len(_Q) - 1)]
    NEW.data.bevel_factor_end = max(w_at(t) / WMAX, 1e-4)
    open_cut = span(t, at('xray', .15), at('xray', .55)) * (1 - span(t, at('loop', .0), at('loop', .2)))
    CUT.location = (5 + 8 * (1 - open_cut), 0, 0)     # local +x: slides in to slice the +x half away
    key.location = local(t, (2.5, -1.5, 2.5)); key.data.energy = 6 + 40 * open_cut
    pos, look, lens = plan_camera(PLAN, SHOTS, t)
    cam.location = pos + Vector((math.sin(t * .7), math.cos(t * .5), math.sin(t * .4) * .6)) * .012 * (pos - look).length
    tgt.location = look; cam.data.lens = lens

render(sc, TL, update)
