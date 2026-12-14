"""How It Ticks 3D: why a deadbolt can't be pushed back (2026-12-14, second 3D batch). Big object first: a front door and
its frame; the key turns and a steel bolt shoots into the frame. Then the wood turns see-through: the cylinder turns a flat
tail, the tail turns a cam, the cam drives the bolt into the strike box, and at the end of its turn the cam lies flat behind
the bolt like a doorstop, so a blade pushing from outside meets solid steel. Units are metres. Script: scripts/ht3d/deadbolt.json"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_common import *  # noqa: F401,F403

sc, TL = setup(); at = timeline_at(TL); FPS = TL.get('fps', 24); END = TL['seconds']
studio(sc, floor=(.3, .25, .2), back=(.12, .14, .17), size=1.2, power=1.2)
sc.view_settings.exposure = -.25

WOOD = mat('wood', (.42, .2, .08), .45, coat=.5); wn = WOOD.node_tree
wv = wn.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 2.5; wv.inputs['Distortion'].default_value = 2.5; wv.bands_direction = 'Z'
cr = wn.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (.32, .15, .06, 1); cr.color_ramp.elements[1].color = (.42, .21, .09, 1)
wn.links.new(wv.outputs['Fac'], cr.inputs['Fac']); wn.links.new(cr.outputs['Color'], wn.nodes['Principled BSDF'].inputs['Base Color'])
WB = wn.nodes['Principled BSDF']; WOOD.use_backface_culling = False
try: WOOD.surface_render_method = 'BLENDED'
except Exception: pass
JAMBM = mat('jamb', (.92, .9, .85), .4, coat=.3); JB = JAMBM.node_tree.nodes['Principled BSDF']; JAMBM.use_backface_culling = False
try: JAMBM.surface_render_method = 'BLENDED'
except Exception: pass
BRASS = mat('brass', (.85, .62, .25), .22, 1.); STEEL = brushed('steel', (.75, .76, .78), .18); DARK = plastic('dark', (.03, .03, .03), .4)
KEYM = mat('keym', (.8, .78, .7), .25, 1.); RED = plastic('red', (.75, .06, .04), .3); BLADE = brushed('blade', (.6, .62, .65), .2)

LZ = 1.0
# ---------- the big object: door (x<0) and frame (x>0), outside is -y ----------
box('door', (-.42, 0, 1.0), (.84, .045, 2.0), WOOD, .004, 0)
for z in (.55, 1.45):
    box('panel%.2f' % z, (-.42, -.025, z), (.6, .006, .6), WOOD, .01, 1)
box('jamb', (.06, 0, 1.0), (.12, .09, 2.1), JAMBM, .004, 0)
box('stop_bead', (.015, .03, 1.0), (.02, .03, 2.1), JAMBM, .003, 0)
box('wall', (.52, 0, 1.0), (.8, .09, 2.2), mat('wall', (.55, .57, .6), .8), .01, 0)
cyl('knob_rose', (-.06, -.026, .9), .03, .006, BRASS, rot=(math.radians(90), 0, 0), verts=48)
ball('knob', BRASS, 32, .03).location = (-.06, -.05, .9)
# lock: outside cylinder, inside thumb turn, bolt in its housing, strike box in the frame
cyl('cyl_rose', (-.06, -.0245, LZ), .028, .005, BRASS, rot=(math.radians(90), 0, 0), verts=48)
cyl('cyl_face', (-.06, -.027, LZ), .016, .004, BRASS, rot=(math.radians(90), 0, 0), verts=48)
box('keyway', (-.06, -.0292, LZ), (.003, .001, .012), DARK, 0, 0)
cyl('thumb_rose', (-.06, .0245, LZ), .03, .005, BRASS, rot=(math.radians(90), 0, 0), verts=48)
TURN = bpy.data.objects.new('turn_knob', None); sc.collection.objects.link(TURN); TURN.location = (-.06, .03, LZ)
tk = box('thumbturn', (0, .004, 0), (.012, .01, .04), BRASS, .004, 1); tk.parent = TURN; tk.matrix_parent_inverse = Matrix()
KEY = bpy.data.objects.new('key_turn', None); sc.collection.objects.link(KEY); KEY.location = (-.06, -.029, LZ)
kb = box('keyblade', (0, -.002, 0), (.003, .01, .011), KEYM, .0005, 0); kb.parent = KEY; kb.matrix_parent_inverse = Matrix()
kh = box('keybow', (0, -.022, 0), (.004, .03, .03), KEYM, .006, 1); kh.parent = KEY; kh.matrix_parent_inverse = Matrix()
kr = prim('torus', 'keyring', (0, -.035, .0), (1, 1, 1), KEYM, (0, 0, 0), major_radius=.008, minor_radius=.0018); kr.parent = KEY; kr.matrix_parent_inverse = Matrix()
CAMP = bpy.data.objects.new('cam_arm', None); sc.collection.objects.link(CAMP); CAMP.location = (-.06, 0, LZ)
tail = box('tailpiece', (0, 0, 0), (.003, .04, .008), STEEL, 0, 0); tail.parent = CAMP; tail.matrix_parent_inverse = Matrix()
cm = box('camlobe', (0, 0, -.009), (.006, .012, .018), BRASS, .002, 0); cm.parent = CAMP; cm.matrix_parent_inverse = Matrix()
box('bolt_housing', (-.03, 0, LZ), (.065, .03, .03), xray('housing', (.85, .9, 1.), .25), .002, 0)
BOLT = bpy.data.objects.new('bolt', None); sc.collection.objects.link(BOLT)
bb = box('boltbar', (0, 0, 0), (.06, .022, .022), brushed('boltsteel', (.75, .82, .95), .15), .003, 1); bb.parent = BOLT; bb.matrix_parent_inverse = Matrix()
bn = box('boltnotch', (-.022, 0, -.012), (.01, .012, .006), DARK, .001, 0); bn.parent = BOLT; bn.matrix_parent_inverse = Matrix()
box('face_plate', (-.0005, 0, LZ), (.003, .03, .065), BRASS, .002, 0)
box('strike_plate', (.0045, 0, LZ), (.003, .035, .08), BRASS, .002, 0)
box('strike_box', (.025, 0, LZ), (.04, .03, .03), xray('sbox', (1., .85, .5), .3), .002, 0)
PRY = box('pry_blade', (0, 0, 0), (.004, .07, .05), BLADE, .001, 0)
cam, tgt = camera(sc, 9.)

# ---------- motion: the cam angle (0 = unlocked, 1 = locked, flat behind the bolt) ----------
def lin(t, a, b): return max(0., min(1., (t - a) / max(b - a, 1e-6)))
T_L1 = at('hook', .25); T_L2 = at('key', .35)
def lock(t):
    v = ss(lin(t, T_L1, T_L1 + .7)) * (1 - ss(lin(t, at('door', .1), at('door', .45))))
    v += ss(lin(t, T_L2, at('strike', .4)))
    v -= ss(lin(t, at('unlock', .35), at('unlock', .85)))
    return max(0., min(1., v))
def bolt_x(t):
    c = lock(t)
    return -.035 + .028 * ss(min(c / .8, 1))        # fully thrown at 80% of the turn; the last 20% is the "deadlock"
def push(t):                                           # the blade tries to push the bolt back from outside
    return span(t, at('secret', .45), at('secret', .6)) * (1 - span(t, at('secret', .85), at('secret', .95)))
def wood_alpha(t):
    a = span(t, at('hook', .42), at('hook', .55)) * (1 - span(t, at('hook', .95), at('door', .1)))
    a += span(t, at('door', .45), at('door', .8)) * (1 - span(t, at('loop', .25), at('loop', .7)))
    return 1 - .82 * min(a, 1)
C = Vector((0, 0, LZ))
SHOTS = {
    'hero': lambda t: (Vector((.4 - .1 * span(t, 0, 2.2), -.85 + .25 * span(t, 0, 2.2), 1.12)), Vector((-.04, 0, LZ)), 32),
    'edge': lambda t: (Vector((.16, -.3, LZ + .14)), Vector((-.01, 0, LZ)), 45),
    'door': orbit(C, 1.6, .3, -20, 25, at('door', 0), at('door', 1), 28),
    'key': lambda t: (Vector((-.15, -.28, LZ + .06)), Vector((-.06, -.03, LZ)), 50),
    'top': dolly((-.03, -.15, LZ + .3), (-.02, -.1, LZ + .22), (-.03, 0, LZ), at('cam', 0), at('cam', 1), 40, 45),
    'strike': lambda t: (Vector((.15, -.22, LZ + .12)), Vector((.01, 0, LZ)), 45),
    'secret': orbit(Vector((-.02, 0, LZ)), .3, .22, 0, -30, at('secret', 0), at('secret', 1), 40),
    'unlock': lambda t: (Vector((-.1, -.18, LZ + .2)), Vector((-.03, 0, LZ)), 42),
    'wide': orbit(C, 1.5, .25, 20, -10, at('loop', 0), at('loop', .6), 30),
    'start': lambda t: SHOTS['hero'](0),
}
PLAN = [
    (0, 'hero'), (at('hook', .2), 'hero'), (at('hook', .2), 'key'), (at('hook', .45), 'key'), (at('hook', .45), 'edge'), (at('hook', 1), 'edge'),
    (at('door', 0), 'door'), (at('door', 1), 'door'),
    (at('key', 0), 'key'), (at('key', 1), 'key'),
    (at('cam', 0), 'top'), (at('cam', 1), 'top'),
    (at('strike', 0), 'strike'), (at('strike', 1), 'strike'),
    (at('secret', 0), 'secret'), (at('secret', 1), 'secret'),
    (at('unlock', 0), 'unlock'), (at('unlock', 1), 'unlock'),
    (at('loop', 0), 'wide'), (at('loop', .6), 'wide'), (END - .15, 'start'), (END + 1, 'start'),
]

def update(t):
    c = lock(t); a = math.radians(-180) * c
    KEY.rotation_euler = (0, a, 0); TURN.rotation_euler = (0, a, 0); CAMP.rotation_euler = (0, a, 0)
    BOLT.location = (bolt_x(t), 0, LZ)
    p = push(t); PRY.location = (.0016, -.075 + .04 * p, LZ + .03)
    PRY.hide_render = not (at('secret', .3) < t < at('secret', 1))
    WB.inputs['Alpha'].default_value = wood_alpha(t); JB.inputs['Alpha'].default_value = .1 + .9 * (wood_alpha(t) - .18) / .82
    pos, look, lens = plan_camera(PLAN, SHOTS, t)
    d = (pos - look).length; hit = at('secret', .58) < t < at('secret', .66)
    cam.location = pos + breathe(t, d) + shake(t, .004 * d) * hit; tgt.location = look; cam.data.lens = lens

render(sc, TL, update)
