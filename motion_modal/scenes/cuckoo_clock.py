"""How It Ticks 3D: how a cuckoo clock makes its bird sing (2026-12-14, second 3D batch, rendered free on CPU).
A carved wooden clock on a wall: on the hour the little door snaps open, the bird pops out and the bellows sing. Then the house
turns see-through: two pine-cone weights sink on chains, the pendulum lets the gears move one tick at a time, a pin on a wheel
lifts a long lever, and when it drops the door opens, the bird tips out and two tiny bellows with whistles fall one after the
other (slow motion). Units are metres. Script: scripts/ht3d/cuckoo_clock.json"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_common import *  # noqa: F401,F403

sc, TL = setup(); at = timeline_at(TL); FPS = TL.get('fps', 24); END = TL['seconds']
studio(sc, floor=(.3, .24, .18), back=(.5, .42, .32), size=.9, power=1.)
sc.view_settings.exposure = -.3
# 2026-12-20: the delivered film (render 50627815321, card #174) read 110 of 255 average brightness (target 115). Measured
# per frame on the delivered mp4: frames 1 and 24 (hero) 134 and 130, frames 48 and 72 (the DOOR close-up, 2 to 3 s into
# the hook) 98 and 99, the rest 105 to 134. Cause: studio()'s three lights all aim at the floor origin, so the dark walnut
# door, which fills the frame in the door shot, is lit only at a grazing angle. Fix: a soft front light aimed at the house
# front, ON ONLY during the door shot (the cut in and out of it are hard cuts, so it never pops on screen).
# First try (look check 50672677848, light on for the whole film) lifted EVERY frame 15 to 30 (average about 135 against
# 115), too bright, so it is limited to the door shot. Checked again on the real renderer.
bpy.ops.object.empty_add(location=(0, -.03, .6)); _FT = bpy.context.object; _FT.name = 'front_target'
bpy.ops.object.light_add(type='AREA', location=(.15, -1.05, .78)); _FL = bpy.context.object; _FL.name = 'front_soft'
_FL.data.energy = 0.; _FL.data.size = .6; _FL.data.color = (1., .93, .84); _FL.constraints.new('TRACK_TO').target = _FT

WOOD = mat('walnut', (.28, .14, .06), .5, bump=.35); WB = WOOD.node_tree.nodes['Principled BSDF']; WOOD.use_backface_culling = False
try: WOOD.surface_render_method = 'BLENDED'
except Exception: pass
DARKW = mat('darkwood', (.12, .06, .03), .55, bump=.3); LEAF = mat('leafwood', (.36, .2, .09), .5, bump=.4)
CREAM = plastic('dialface', (.93, .88, .74), .4); BLACK = plastic('black', (.03, .03, .03), .4)
BRASS = mat('brass', (.85, .62, .22), .28, 1.); STEEL = brushed('steel', (.7, .71, .73), .25)
BIRDM = plastic('bird', (.55, .32, .1), .4); BEAK = plastic('beak', (.95, .65, .1), .3); EYE = plastic('eye', (0, 0, 0), .1)
LEATHER = mat('bellowcloth', (.7, .55, .35), .7, bump=.4); CHAIN = mat('chain', (.6, .45, .2), .3, 1.)
CONE = mat('pinecone', (.35, .2, .08), .4, .8, bump=.5); WALL = mat('wall', (.62, .55, .45), .85, bump=.1)

box('wall', (0, .2, .45), (1.6, .02, 1.2), WALL, 0, 0)
# ---------- the clock house (front shell turns see-through) ----------
FRONT = box('house_front', (0, -.035, .55), (.26, .012, .3), WOOD, .004, 0)
box('house_back', (0, .09, .55), (.26, .01, .3), DARKW, .004, 0)
for s in (1, -1): box('house_side%d' % s, (s * .125, .028, .55), (.01, .125, .3), WOOD, .003, 0)
for s in (1, -1):
    r = box('roof%d' % s, (s * .075, .028, .74), (.18, .17, .012), DARKW, .004, 0); r.rotation_euler = (0, s * math.radians(-35), 0)
for k in range(6):
    l = prim('uv_sphere', 'carved_leaf%d' % k, ((k - 2.5) * .045, -.045, .79 - abs(k - 2.5) * .012), (.022, .006, .013), LEAF, segments=24, ring_count=12, radius=1.)
DIAL = cyl('dial', (0, -.045, .5), .085, .008, CREAM, rot=(math.radians(90), 0, 0), verts=64, bevel=.002)
for k in range(12):
    a = k * math.pi / 6
    box('numeral%d' % k, (.07 * math.sin(a), -.05, .5 + .07 * math.cos(a)), (.004, .002, .014), BLACK, 0, 0).rotation_euler = (0, a, 0)
HOUR = bpy.data.objects.new('hand_hour', None); sc.collection.objects.link(HOUR); HOUR.location = (0, -.052, .5)
h = box('hourblade', (0, 0, .025), (.008, .002, .05), BLACK, .001, 0); h.parent = HOUR; h.matrix_parent_inverse = Matrix()
MIN = bpy.data.objects.new('hand_minute', None); sc.collection.objects.link(MIN); MIN.location = (0, -.054, .5)
m = box('minblade', (0, 0, .035), (.005, .002, .07), BLACK, .001, 0); m.parent = MIN; m.matrix_parent_inverse = Matrix()
# the little door and the bird
DOOR = bpy.data.objects.new('door_hinge', None); sc.collection.objects.link(DOOR); DOOR.location = (-.028, -.043, .66)
d = box('doorpanel', (.028, 0, 0), (.056, .006, .05), DARKW, .002, 0); d.parent = DOOR; d.matrix_parent_inverse = Matrix()
BIRD = bpy.data.objects.new('bird_slide', None); sc.collection.objects.link(BIRD); BIRD.location = (0, .0, .66)
def on_b(o): o.parent = BIRD; o.matrix_parent_inverse = Matrix(); return o
bb = on_b(ball('birdbody', BIRDM, 32, 1.)); bb.scale = (.016, .022, .015)
on_b(ball('birdhead', BIRDM, 24, .011)).location = (0, -.022, .01)
on_b(cone('birdbeak', (0, -.035, .01), .004, 0, .012, BEAK, rot=(math.radians(90), 0, 0)))
for s in (1, -1): on_b(ball('birdeye', EYE, 12, .0022)).location = (s * .006, -.03, .014)
on_b(box('birdtail', (0, .025, .004), (.012, .02, .003), BIRDM, .001, 0)).rotation_euler = (math.radians(20), 0, 0)
WING = on_b(box('birdwing', (0, -.002, .002), (.034, .016, .003), BIRDM, .001, 0))
# inside: gears, pin wheel, lever, bellows with whistles
GEARS = []
def gear(name, loc, r, teeth, m):
    o = bpy.data.objects.new(name, None); sc.collection.objects.link(o); o.location = loc
    d = cyl(name + '_disc', (0, 0, 0), r, .003, m, rot=(math.radians(90), 0, 0), verts=48); d.parent = o; d.matrix_parent_inverse = Matrix()
    for k in range(teeth):
        a = k * 2 * math.pi / teeth
        t = box(name + '_tooth%d' % k, (r * math.cos(a), 0, r * math.sin(a)), (.004, .003, .003), m, 0, 0); t.rotation_euler = (0, -a, 0)
        t.parent = o; t.matrix_parent_inverse = Matrix()
    GEARS.append(o); return o
G1 = gear('gear_main', (0, .02, .5), .045, 40, BRASS); G2 = gear('gear_second', (.055, .03, .46), .022, 20, BRASS)
ESC = gear('escape_wheel', (-.05, .03, .6), .018, 15, BRASS)
ANCH = bpy.data.objects.new('anchor_crutch', None); sc.collection.objects.link(ANCH); ANCH.location = (-.05, .045, .63)
a = box('anchorbar', (0, 0, -.01), (.04, .003, .004), STEEL, 0, 0); a.parent = ANCH; a.matrix_parent_inverse = Matrix()
PW = gear('pin_wheel', (.06, .03, .58), .026, 0, BRASS)
pin = cyl('lift_pin', (.026, -.006, 0), .003, .01, STEEL, rot=(math.radians(90), 0, 0)); pin.parent = PW; pin.matrix_parent_inverse = Matrix()
LEV = bpy.data.objects.new('long_lever', None); sc.collection.objects.link(LEV); LEV.location = (.1, .02, .615)
lv = box('leverbar', (-.08, 0, 0), (.16, .004, .006), STEEL, 0, 0); lv.parent = LEV; lv.matrix_parent_inverse = Matrix()
BELLOWS = []
for k, x in enumerate((-.07, .07)):
    base = box('bellows_base%d' % k, (x, .03, .68), (.04, .05, .006), DARKW, .001, 0)
    lid = bpy.data.objects.new('bellows_lid%d' % k, None); sc.collection.objects.link(lid); lid.location = (x, .055, .705)
    l = box('bellowslid%d' % k, (0, -.025, 0), (.04, .05, .006), DARKW, .001, 0); l.parent = lid; l.matrix_parent_inverse = Matrix()
    cloth = box('bellows_cloth%d' % k, (x, .03, .692), (.036, .046, .02), LEATHER, .003, 1)
    pipe = cyl('whistle%d' % k, (x, .03, .73 + k * .006), .008, .05 + k * .012, DARKW, verts=24)
    BELLOWS.append((lid, cloth))
# pendulum and weights on chains (below the house)
PEND = bpy.data.objects.new('pendulum', None); sc.collection.objects.link(PEND); PEND.location = (0, .07, .4)
r = box('pendrod', (0, 0, -.12), (.004, .002, .24), BRASS, 0, 0); r.parent = PEND; r.matrix_parent_inverse = Matrix()
lf = prim('uv_sphere', 'pendleaf', (0, -.004, -.25), (.03, .004, .035), LEAF, segments=24, ring_count=12, radius=1.); lf.parent = PEND; lf.matrix_parent_inverse = Matrix()
WEIGHTS = []
for k, x in enumerate((-.05, .05)):
    w = bpy.data.objects.new('weight%d' % k, None); sc.collection.objects.link(w); w.location = (x, .02, .25)
    c = prim('uv_sphere', 'cone_weight%d' % k, (0, 0, 0), (.016, .016, .045), CONE, segments=24, ring_count=12, radius=1.); c.parent = w; c.matrix_parent_inverse = Matrix()
    ch = cyl('chain%d' % k, (x, .02, .4), .0018, .3, CHAIN, verts=8)
    WEIGHTS.append((w, ch))
cam, tgt = camera(sc, 14.)

# ---------- timing ----------
CUCKOO1 = at('hook', .25)                          # the first cuckoo, full speed (the hook)
CUCKOO2 = at('cuckoo', .1)                         # the explained cuckoo, slow motion
def cuckoo_phase(t):
    for T, k in ((CUCKOO2, .45), (CUCKOO1, 1.)):
        if t >= T:
            e = (t - T) * k
            return e if e < 2.4 else None
    return None
def door_open(t):
    e = cuckoo_phase(t); return 0. if e is None else span(e, 0, .15) * (1 - span(e, 1.9, 2.3))
def bird_out(t):
    e = cuckoo_phase(t); return 0. if e is None else span(e, .1, .35) * (1 - span(e, 1.8, 2.25))
def bellow(t, k):
    e = cuckoo_phase(t)
    if e is None: return 0.
    a = .45 + k * .55; return span(e, a, a + .12) * (1 - span(e, a + .3, a + .5))
def lever_lift(t):
    if at('hour', 0) <= t < CUCKOO2: return span(t, at('hour', .1), at('hour', .9))
    if t < at('hook', .25) and t > at('hook', .05): return 1 - span(t, at('hook', .2), at('hook', .25))
    return 0.
def shell_alpha(t): return 1 - .82 * span(t, at('clock', .3), at('clock', .7)) * (1 - span(t, at('loop', .2), at('loop', .6)))

C = Vector((0, 0, .55))
SHOTS = {
    'hero': lambda t: (Vector((.32 - .05 * span(t, 0, 2), -.9, .62)), Vector((0, 0, .6)), 55),
    'door': lambda t: (Vector((.14, -.38, .7)), Vector((0, -.04, .66)), 70),
    'clock': orbit(Vector((0, .02, .5)), .85, .05, -30, 20, at('clock', 0), at('clock', 1), 45),
    'weights': dolly((.3, -.6, .25), (.22, -.45, .3), (0, .02, .3), at('clock', .6), at('clock', 1), 55, 60),
    'pend': dolly((-.3, -.6, .4), (-.2, -.45, .5), (-.03, .04, .56), at('pendulum', 0), at('pendulum', 1), 55, 70),
    'hour': orbit(Vector((.07, .03, .6)), .5, .05, 20, 50, at('hour', 0), at('hour', 1), 60),
    'secret': dolly((-.45, -.4, .85), (-.3, -.3, .8), (0, .03, .7), at('secret', 0), at('secret', 1), 50, 60),
    'cuckoo': lambda t: (Vector((.2, -.5, .72)), Vector((0, -.02, .67)), 65),
    'count': orbit(C, .8, .1, 40, -20, at('count', 0), at('count', 1), 42),
    'wide': orbit(C, 1.1, .1, -20, 10, at('loop', 0), at('loop', .6), 42),
    'start': lambda t: SHOTS['hero'](0),
}
PLAN = [
    (0, 'hero'), (at('hook', .2), 'hero'), (at('hook', .2), 'door'), (at('hook', 1), 'door'),
    (at('clock', 0), 'clock'), (at('clock', .6), 'clock'), (at('clock', .6), 'weights'), (at('clock', 1), 'weights'),
    (at('pendulum', 0), 'pend'), (at('pendulum', 1), 'pend'),
    (at('hour', 0), 'hour'), (at('hour', 1), 'hour'),
    (at('secret', 0), 'secret'), (at('secret', 1), 'secret'),
    (at('cuckoo', 0), 'cuckoo'), (at('cuckoo', 1), 'cuckoo'),
    (at('count', 0), 'count'), (at('count', 1), 'count'),
    (at('loop', 0), 'wide'), (at('loop', .6), 'wide'), (END - .15, 'start'), (END + 1, 'start'),
]

def update(t):
    sw = math.sin(t * 2 * math.pi * .9); PEND.rotation_euler = (0, math.radians(9) * sw, 0)
    tick = math.floor(t * 1.8) + span((t * 1.8) % 1, 0, .2)
    ESC.rotation_euler = (0, -tick * 2 * math.pi / 15, 0); ANCH.rotation_euler = (0, math.radians(8) * sw, 0)
    G1.rotation_euler = (0, tick * .02, 0); G2.rotation_euler = (0, -tick * .04, 0)
    MIN.rotation_euler = (0, t * .02 - .05, 0); HOUR.rotation_euler = (0, t * .002, 0)
    PW.rotation_euler = (0, -t * .12, 0)
    LEV.rotation_euler = (0, -math.radians(14) * lever_lift(t), 0)
    DOOR.rotation_euler = (0, 0, -math.radians(105) * door_open(t))
    o = bird_out(t); BIRD.location = (0, .02 - .085 * o, .66); BIRD.rotation_euler = (math.radians(-25) * o * (bellow(t, 0) + bellow(t, 1)), 0, 0)
    WING.scale = (1 + .4 * (bellow(t, 0) + bellow(t, 1)), 1, 1)
    for k, (lid, cloth) in enumerate(BELLOWS):
        b = bellow(t, k); lid.rotation_euler = (math.radians(-22) * (1 - b), 0, 0); cloth.scale = (1, 1, .35 + .65 * (1 - b))
    for k, (w, ch) in enumerate(WEIGHTS):
        z = .25 - .012 * t * (1 if k == 0 else .5) - .05 * (k == 1) * span(t, at('count', 0), at('count', 1))
        w.location.z = z; ch.location.z = (z + .55) / 2; ch.scale = (1, 1, (.55 - z) / .3)
    WB.inputs['Alpha'].default_value = shell_alpha(t)
    _FL.data.energy = 9. if at('hook', .2) <= t < at('clock', 0) else 0.   # front light for the dark door close-up only
    pos, look, lens = plan_camera(PLAN, SHOTS, t)
    dd = (pos - look).length; e = cuckoo_phase(t); hit = e is not None and e < .2
    cam.location = pos + breathe(t, dd) + shake(t, .003 * dd) * hit; tgt.location = look; cam.data.lens = lens

render(sc, TL, update)
