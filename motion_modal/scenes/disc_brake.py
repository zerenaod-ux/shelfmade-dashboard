"""How It Ticks 3D: how a bike disc brake stops the wheel (2026-12-14, second 3D batch). Big object first: a spinning
front wheel that one finger stops dead. Then: the steel rotor on the hub, the caliper around it turns see-through, the lever
pushes a small piston, a pulse of oil runs down the hose to the bigger pistons, the pads clamp the rotor (slow motion), it
glows with heat and the wheel stops; let go and it spins free. Units are metres. Script: scripts/ht3d/disc_brake.json"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_common import *  # noqa: F401,F403

sc, TL = setup(); at = timeline_at(TL); FPS = TL.get('fps', 24); END = TL['seconds']
studio(sc, floor=(.12, .12, .13), back=(.03, .035, .05), size=1.4, power=1.3)
sc.view_settings.exposure = -.2

TIRE = mat('tire', (.02, .02, .02), .75, bump=.4); RIMM = brushed('rim', (.6, .62, .65), .25); SPOKE = brushed('spoke', (.75, .76, .78), .2)
ROTM = brushed('rotor', (.72, .73, .75), .18, .8); RTB = ROTM.node_tree.nodes['Principled BSDF']; RTB.inputs['Emission Color'].default_value = (1., .3, .05, 1)
FORK = plastic('fork', (.05, .07, .09), .3); CAL = plastic('caliper', (.65, .08, .05), .25); CB = CAL.node_tree.nodes['Principled BSDF']; CAL.use_backface_culling = False
try: CAL.surface_render_method = 'BLENDED'
except Exception: pass
PAD = mat('pad', (.25, .2, .17), .8, bump=.6); PIST = brushed('piston', (.85, .86, .88), .15); HOSE = plastic('hose', (.03, .03, .03), .4)
OIL = mat('oil', (1., .6, .1), .3, emit=6.); GRIPM = mat('gripm', (.05, .05, .05), .8, bump=.6); BAR = brushed('bar', (.15, .15, .16), .3)

# ---------- the big object: the front wheel (axis along x) ----------
R = .34; HUBZ = R + .002
WHEEL = bpy.data.objects.new('wheel', None); sc.collection.objects.link(WHEEL); WHEEL.location = (0, 0, HUBZ)
def on_w(o): o.parent = WHEEL; o.matrix_parent_inverse = Matrix(); return o
XA = (0, math.radians(90), 0)
on_w(prim('torus', 'tire', (0, 0, 0), (1, 1, 1), TIRE, XA, major_radius=R - .017, minor_radius=.017, major_segments=96, minor_segments=16))
on_w(prim('torus', 'rimring', (0, 0, 0), (1, 1, 1), RIMM, XA, major_radius=R - .04, minor_radius=.01, major_segments=96, minor_segments=12))
on_w(cyl('hubshell', (0, 0, 0), .025, .1, RIMM, XA, 32))
for k in range(24):
    a = k * 2 * math.pi / 24; x = .035 if k % 2 else -.035
    s = on_w(cyl('spoke%d' % k, (x / 2, (R - .04) / 2 * math.sin(a), (R - .04) / 2 * math.cos(a)), .0015, R - .05, SPOKE, verts=6))
    s.rotation_euler = (-a, math.atan2(-x, R - .04) * .6, 0)
ROT = on_w(bpy.data.objects.new('rotor', None)); sc.collection.objects.link(ROT); ROT.location = (-.06, 0, 0)
rr = cyl('rotordisc', (0, 0, 0), .08, .002, ROTM, XA, 96); rr.parent = ROT; rr.matrix_parent_inverse = Matrix()
for k in range(18):
    a = k * 2 * math.pi / 18; h = cyl('rotorhole%d' % k, (0, .06 * math.sin(a), .06 * math.cos(a)), .005, .004, FORK, XA, 12); h.parent = ROT; h.matrix_parent_inverse = Matrix()
for k in range(6):
    a = k * math.pi / 3; sp = box('rotorspider%d' % k, (0, .03 * math.sin(a), .03 * math.cos(a)), (.003, .012, .04), ROTM, .002, 0); sp.rotation_euler = (-a, 0, 0); sp.parent = ROT; sp.matrix_parent_inverse = Matrix()
for s in (1, -1):                       # fork legs and the steerer up to the bar
    box('forkleg%d' % s, (.075 * s, -.04, HUBZ + .25), (.03, .035, .55), FORK, .012, 1).rotation_euler = (math.radians(-8), 0, 0)
box('crown', (0, -.075, HUBZ + .52), (.2, .05, .05), FORK, .015, 1)
cyl('steerer', (0, -.08, HUBZ + .64), .016, .22, FORK, verts=24)
cyl('handlebar', (0, -.08, HUBZ + .76), .012, .7, BAR, rot=XA, verts=24)
cyl('gripL', (-.3, -.08, HUBZ + .76), .017, .12, GRIPM, rot=XA, verts=24)
# the caliper (behind the rotor, top-back), pads and pistons
CAP = Vector((-.06, .05, HUBZ + .062))
CALB = box('caliper_body', tuple(CAP), (.06, .07, .04), CAL, .01, 1)
PADS, PISTS = [], []
for s in (1, -1):
    p = box('brake_pad%d' % s, (CAP.x + .006 * s, CAP.y, CAP.z - .012), (.004, .04, .02), PAD, .002, 0); PADS.append((p, s))
    q = cyl('caliper_piston%d' % s, (CAP.x + .016 * s, CAP.y, CAP.z - .012), .011, .012, PIST, XA, 32); PISTS.append((q, s))
# the lever on the bar and the master piston
LV = bpy.data.objects.new('lever_pivot', None); sc.collection.objects.link(LV); LV.location = (-.2, -.1, HUBZ + .77)
lv = box('brakelever', (-.05, -.045, -.01), (.11, .012, .018), BAR, .005, 1); lv.rotation_euler = (0, 0, math.radians(-25)); lv.parent = LV; lv.matrix_parent_inverse = Matrix()
box('master_body', (-.2, -.1, HUBZ + .79), (.05, .035, .03), plastic('mc', (.1, .1, .11), .3), .008, 1)
MP = cyl('master_piston', (-.2, -.11, HUBZ + .79), .005, .02, PIST, XA, 16)
HP = [(-.18, -.1, HUBZ + .79), (-.12, -.06, HUBZ + .72), (-.1, -.04, HUBZ + .55), (-.095, -.02, HUBZ + .35), (-.085, .0, HUBZ + .2), (-.075, .03, HUBZ + .1), (CAP.x - .02, CAP.y, CAP.z + .02)]
tube('hose', HP, .0045, HOSE)
PULSE = tube('oilpulse', HP, .0055, OIL)
cam, tgt = camera(sc, 9.)

# ---------- motion ----------
def lin(t, a, b): return max(0., min(1., (t - a) / max(b - a, 1e-6)))
T_SQ1, T_HALT1 = at('hook', .42), at('hook', .72)
T_SQ2 = at('lever', .45); T_CLAMP = at('clamp', .2); T_CLAMP1 = at('clamp', .85); T_HALT2 = at('stop', .85)
def squeeze(t):
    a = lin(t, T_SQ1, T_SQ1 + .25) * (1 - lin(t, at('hook', .9), at('hook', 1)))
    a += lin(t, T_SQ2 - .3, T_SQ2) * (1 - lin(t, at('loop', .05), at('loop', .25)))
    return min(a, 1)
def clamp(t):
    a = lin(t, T_SQ1 + .1, T_SQ1 + .25) * (1 - lin(t, at('hook', .9), at('hook', 1)))
    a += ss(lin(t, T_CLAMP, T_CLAMP1)) * (1 - lin(t, at('loop', .05), at('loop', .25)))
    return min(a, 1)
V0 = 28.
def vel(t):
    if t < T_SQ1 + .2: return V0
    if t < at('wheel', 0): return V0 * (1 - ss(lin(t, T_SQ1 + .2, T_HALT1))) if t < T_HALT1 else 0.
    if t < T_CLAMP: return V0 * .7 * ss(lin(t, at('wheel', 0), at('wheel', .4)))
    if t < at('loop', .15): return V0 * .7 * (1 - ss(lin(t, T_CLAMP1, T_HALT2)))
    return V0 * ss(lin(t, at('loop', .2), at('loop', .7)))
N = int((END + 1) * FPS) + 2; _A = [0.]
for i in range(1, N): _A.append(_A[-1] + vel((i - 1) / FPS) / FPS)
def ang(t): return _A[min(int(t * FPS), N - 1)]
def heat(t): return span(t, T_CLAMP1, T_HALT2) * (1 - span(t, at('loop', .1), at('loop', .5)))
def pulse(t):                         # the push running down the hose (0..1 along it)
    if at('lever', 0) < t < at('clamp', .3): return lin(t, T_SQ2, at('secret', .8))
    if T_SQ1 <= t < T_SQ1 + .4: return lin(t, T_SQ1, T_SQ1 + .15)
    return -1
def cal_alpha(t): return 1 - .82 * span(t, at('caliper', .25), at('caliper', .55)) * (1 - span(t, at('loop', .3), at('loop', .7)))

C = Vector((0, 0, HUBZ))
SHOTS = {
    'hero': lambda t: (Vector((-.95 + .1 * span(t, 0, 2), -.7, .75)), Vector((0, -.02, HUBZ + .2)), 32),
    'finger': lambda t: (Vector((-.5, -.42, HUBZ + .9)), Vector((-.22, -.1, HUBZ + .77)), 42),
    'wheel': orbit(C, 1.25, .2, -110, -40, at('wheel', 0), at('wheel', 1), 32),
    'caliper': dolly((-.42, .3, HUBZ + .25), (-.28, .2, HUBZ + .15), tuple(CAP), at('caliper', 0), at('caliper', 1), 45, 55),
    'lever': lambda t: (Vector((-.45, -.35, HUBZ + .9)), Vector((-.2, -.1, HUBZ + .78)), 48),
    'hose': lambda t: (Vector((-.75, -.55, HUBZ + .55)), Vector((-.09, -.03, HUBZ + .4)), 30),
    'clamp': orbit(CAP + Vector((0, 0, -.012)), .25, .06, -60, -100, at('clamp', 0), at('clamp', 1), 60),
    'stop': lambda t: (Vector((-.55, .35, HUBZ + .18)), Vector((-.06, .02, HUBZ + .04)), 45),
    'wide': orbit(C + Vector((0, 0, .2)), 1.4, .25, -90, -40, at('loop', 0), at('loop', .6), 30),
    'start': lambda t: SHOTS['hero'](0),
}
PLAN = [
    (0, 'hero'), (at('hook', .35), 'hero'), (at('hook', .35), 'finger'), (at('hook', .62), 'finger'), (at('hook', .62), 'hero'), (at('hook', 1), 'hero'),
    (at('wheel', 0), 'wheel'), (at('wheel', 1), 'wheel'),
    (at('caliper', 0), 'caliper'), (at('caliper', 1), 'caliper'),
    (at('lever', 0), 'lever'), (at('lever', 1), 'lever'),
    (at('secret', 0), 'hose'), (at('secret', 1), 'hose'),
    (at('clamp', 0), 'clamp'), (at('clamp', 1), 'clamp'),
    (at('stop', 0), 'stop'), (at('stop', 1), 'stop'),
    (at('loop', 0), 'wide'), (at('loop', .6), 'wide'), (END - .15, 'start'), (END + 1, 'start'),
]

def update(t):
    WHEEL.rotation_euler = (-ang(t), 0, 0)
    LV.rotation_euler = (0, 0, math.radians(22) * squeeze(t)); MP.location = (-.2 + .008 * squeeze(t), -.11, HUBZ + .79)
    c = clamp(t)
    for p, s in PADS: p.location = (CAP.x + (.006 - .0035 * c) * s, CAP.y, CAP.z - .012)
    for q, s in PISTS: q.location = (CAP.x + (.016 - .0035 * c) * s, CAP.y, CAP.z - .012)
    RTB.inputs['Emission Strength'].default_value = 3. * heat(t)
    CB.inputs['Alpha'].default_value = cal_alpha(t)
    u = pulse(t)
    if u < 0: PULSE.hide_render = True
    else: PULSE.hide_render = False; PULSE.data.bevel_factor_start = max(0, u - .12); PULSE.data.bevel_factor_end = min(1, max(u, .02))
    pos, look, lens = plan_camera(PLAN, SHOTS, t)
    d = (pos - look).length; jolt = T_HALT1 - .1 < t < T_HALT1 + .1
    cam.location = pos + breathe(t, d) + shake(t, .004 * d) * jolt; tgt.location = look; cam.data.lens = lens

render(sc, TL, update)
