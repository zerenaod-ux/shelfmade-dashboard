"""Kids channel 3D toolkit (2026-12-14). Copied from the How It Ticks 3D toolkit (motion_modal/scenes/ht3d_common.py) and
made for toddlers: a bright toy world, soft plastic materials, calm camera moves and the channel mascot, Tikka the little
tow truck (an original character: round teal tow truck, big friendly eyes on the cab front, orange hook, beacon light).

Rules kept from How It Ticks: every value is a function of time, so any frame range renders on its own (the film is split
across free GitHub CPU runners); transform_apply never bakes location or rotation; no subtitles or text in the picture.
Env: TIMELINE, OUT, F0, F1, FRAMES, SAMPLES, SCALE (%), ASPECT (wide = 1280x720 long video, tall = 720x1280 Shorts),
T0 (Shorts: seconds into the episode where frame 1 starts), DEVICE (CPU default)."""
import bpy, json, math, os, time
from mathutils import Vector, Matrix

TALL = os.environ.get('ASPECT', 'wide') == 'tall'


def setup():
    tl = json.load(open(os.environ.get('TIMELINE', 'timeline.json')))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = (720, 1280) if TALL else (1280, 720)
    sc.render.resolution_percentage = int(os.environ.get('SCALE', '100'))
    sc.render.fps = tl.get('fps', 24); sc.render.engine = 'CYCLES'; sc.cycles.samples = int(os.environ.get('SAMPLES', '24'))
    sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6; sc.render.use_persistent_data = True
    sc.cycles.device = 'CPU'
    try:
        sc.view_settings.view_transform = 'Khronos PBR Neutral'   # keeps toy colors bright and true (kids content)
    except TypeError:
        sc.view_settings.view_transform = 'Standard'
    return sc, tl


def mat(name, col, rough=.45, metal=0., coat=0., emit=0., alpha=1.):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if coat: b.inputs['Coat Weight'].default_value = coat
    if emit: b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = emit
    if alpha < 1: b.inputs['Alpha'].default_value = alpha; m.blend_method = 'BLEND'
    return m


def toy(name, col, rough=.32): return mat(name, col, rough, coat=.5)       # soft shiny toy plastic


def set_emit(m, strength):
    m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = strength


def prim(kind, name, loc, scale, m, rot=(0, 0, 0), bevel=0., sub=0, smooth=True, **kw):
    getattr(bpy.ops.mesh, 'primitive_%s_add' % kind)(location=loc, rotation=rot, **kw); o = bpy.context.object; o.name = name
    o.scale = scale; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 5; b.limit_method = 'ANGLE'
    if sub: s = o.modifiers.new('s', 'SUBSURF'); s.levels = s.render_levels = sub
    if m: o.data.materials.append(m)
    if smooth: bpy.ops.object.shade_smooth()
    return o
def box(name, loc, size, m, bevel=.06, sub=1, rot=(0, 0, 0)): return prim('cube', name, loc, (size[0] / 2, size[1] / 2, size[2] / 2), m, rot, bevel, sub)
def cyl(name, loc, r, depth, m, rot=(0, 0, 0), verts=48, bevel=0.): return prim('cylinder', name, loc, (1, 1, 1), m, rot, bevel, 0, radius=r, depth=depth, vertices=verts)
def ball(name, loc, r, m, scale=(1, 1, 1), segs=40): return prim('uv_sphere', name, loc, scale, m, segments=segs, ring_count=segs // 2, radius=r)


def empty(name, loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(o); o.location = loc; return o


def parent_keep(child, parent):
    bpy.context.view_layer.update(); child.parent = parent; child.matrix_parent_inverse = parent.matrix_world.inverted()


def ss(x): x = max(0., min(1., x)); return x * x * (3 - 2 * x)
def span(t, a, b): return ss((t - a) / max(b - a, 1e-6))
def bump(t, a, d):
    """0 -> 1 -> 0 over d seconds from a (a soft bounce)."""
    u = (t - a) / max(d, 1e-6)
    return math.sin(math.pi * u) if 0 <= u <= 1 else 0.
def arc(p0, p1, u, h):
    p = Vector(p0).lerp(Vector(p1), ss(u)); p.z += h * math.sin(math.pi * ss(u)); return p


def beats(tl):
    return {b['action']: b for b in tl['beats']}


def toy_world(sc):
    """Soft sunny day: pale blue sky, warm sun, a gentle fill, a grass floor, round hills and puffy clouds."""
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (.28, .58, 1., 1); bg.inputs['Strength'].default_value = .75
    bpy.ops.object.light_add(type='SUN', location=(0, 0, 10)); s = bpy.context.object; s.name = 'sun'
    s.data.energy = 3.2; s.data.angle = math.radians(12); s.data.color = (1., .95, .85); s.rotation_euler = (math.radians(50), math.radians(10), math.radians(-30))
    bpy.ops.object.light_add(type='AREA', location=(0, -12, 6)); f = bpy.context.object; f.name = 'fill'
    f.data.energy = 450; f.data.size = 12; f.data.color = (.9, .95, 1.); f.rotation_euler = (math.radians(60), 0, 0)
    grass = mat('grass', (.2, .62, .16), .9)
    bpy.ops.mesh.primitive_plane_add(size=120, location=(0, 0, 0)); g = bpy.context.object; g.name = 'ground'; g.data.materials.append(grass)
    road = mat('road', (.93, .86, .66), .9)
    box('path', (0, -1.6, .01), (60, 2.6, .02), road, bevel=0, sub=0)
    for i, (x, y, r, col) in enumerate(((-14, 22, 9, (.3, .7, .22)), (2, 26, 11, (.22, .58, .2)), (18, 22, 9, (.34, .74, .25)))):
        ball('hill%d' % i, (x, y, -r * .55), r, toy('hill%d' % i, col, .8), scale=(1.4, 1, 1))
    # flowers and bushes so the ground is not empty (simple, calm, cheerful)
    import random
    rnd = random.Random(3); stem = toy('stem', (.15, .5, .12), .7)
    petal = [toy('petal%d' % i, c, .4) for i, c in enumerate(((1, .35, .55), (1, .85, .2), (.6, .45, 1.), (1, 1, 1)))]
    for i in range(90):
        x, y = rnd.uniform(-14, 14), rnd.uniform(-8, 9)
        if -3.2 < y < 1.2 or (-5 < x < 8 and y < 1.2 and y > -3.2): continue
        cyl('stem%d' % i, (x, y, .15), .025, .3, stem, verts=8); ball('flower%d' % i, (x, y, .33), .09, petal[i % 4], segs=12)
    bush = toy('bush', (.16, .5, .18), .8)
    for i, (x, y) in enumerate(((-8, 3), (-6.5, 5), (9, 2.5), (11, 5), (-11, 6))):
        ball('bush%d' % i, (x, y, .3), .8, bush, scale=(1.3, 1, .8))
    cloud = toy('cloud', (1, 1, 1), .9)
    for i, (x, y, z) in enumerate(((-9, 18, 9), (6, 20, 11), (15, 16, 8))):
        for j, (dx, dz, r) in enumerate(((0, 0, 1.4), (1.3, -.2, 1.1), (-1.3, -.3, 1.), (.5, .6, 1.))):
            ball('cloud%d_%d' % (i, j), (x + dx, y, z + dz), r, cloud)


def build_tikka():
    """Tikka, the little tow truck. Front of the truck is +X. Returns the moving parts."""
    teal, teal2 = toy('teal', (.0, .62, .66)), toy('teal_dark', (.0, .42, .48))
    yellow, orange = toy('yellow', (1., .78, .1)), toy('orange', (1., .45, .08))
    tire, white, black = toy('tire', (.08, .08, .1), .7), toy('eyewhite', (1, 1, 1), .25), toy('pupil', (.03, .03, .05), .2)
    beacon_m = mat('beacon', (1., .55, .05), .3, emit=0.)
    root = empty('tikka')
    P = []
    P.append(box('chassis', (0, 0, .62), (2.5, 1.2, .36), teal2, bevel=.08))
    P.append(box('cab', (.52, 0, 1.28), (1.12, 1.18, 1.06), teal, bevel=.22, sub=2))
    P.append(box('bed', (-.62, 0, .98), (1.26, 1.18, .36), teal, bevel=.1))
    P.append(box('stripe', (0, 0, .82), (2.52, 1.22, .08), yellow, bevel=.03, sub=0))
    P.append(box('bumper', (1.28, 0, .5), (.16, 1.24, .22), yellow, bevel=.06))
    P.append(box('window_l', (.55, .6, 1.42), (.6, .02, .42), toy('glass', (.55, .85, 1.), .1), bevel=.05, sub=0))
    P.append(box('window_r', (.55, -.6, 1.42), (.6, .02, .42), toy('glass2', (.55, .85, 1.), .1), bevel=.05, sub=0))
    beacon = ball('beacon', (.5, 0, 1.92), .16, beacon_m, scale=(1, 1, .8)); P.append(beacon)
    for o in P: parent_keep(o, root)
    eyes = []
    for side, y in (('L', .27), ('R', -.27)):
        e = empty('eye' + side, (1.08, y, 1.4)); parent_keep(e, root)
        parts = [ball('eyew' + side, (1.08, y, 1.4), .2, white, scale=(.55, 1, 1.15)),
                 ball('pupil' + side, (1.18, y * .92, 1.38), .1, black, scale=(.5, 1, 1.15)),
                 ball('glint' + side, (1.22, y * .9 + .03, 1.45), .035, mat('glint' + side, (1, 1, 1), emit=4.))]
        for o in parts: parent_keep(o, e)
        eyes.append(e)
    mouth = ball('mouth', (1.1, 0, 1.02), .2, toy('mouth', (.45, .05, .08), .4), scale=(.25, 1, .25)); parent_keep(mouth, root)
    cheeks = [ball('cheek' + s, (1.07, y, 1.08), .09, mat('cheek' + s, (1., .45, .5), .5), scale=(.3, 1, .7)) for s, y in (('L', .45), ('R', -.45))]
    for c in cheeks: parent_keep(c, root)
    wheels = []
    for i, (x, y) in enumerate(((.78, .62), (.78, -.62), (-.75, .62), (-.75, -.62))):
        w = empty('wheel%d' % i, (x, y, .38)); parent_keep(w, root)
        for o in (cyl('tire%d' % i, (x, y, .38), .38, .3, tire, rot=(math.pi / 2, 0, 0), bevel=.06),
                  cyl('hub%d' % i, (x, y * 1.04, .38), .17, .3, yellow, rot=(math.pi / 2, 0, 0), bevel=.03),
                  box('spoke%d' % i, (x, y * 1.08, .38), (.3, .04, .06), orange, bevel=.01, sub=0)):
            parent_keep(o, w)
        wheels.append(w)
    boom = empty('boom', (-.9, 0, 1.18)); parent_keep(boom, root)
    arm = box('arm', (-.9 - .75, 0, 1.18), (1.5, .16, .16), orange, bevel=.05)
    hook = prim('torus', 'hook', (-.9 - 1.52, 0, 1.05), (1, 1, 1), toy('hookm', (.75, .78, .82), .25), rot=(math.pi / 2, 0, 0),
                major_radius=.13, minor_radius=.035)
    for o in (arm, hook): parent_keep(o, boom)
    return {'root': root, 'eyes': eyes, 'mouth': mouth, 'wheels': wheels, 'boom': boom, 'beacon': beacon_m, 'hook': hook}


def pose_tikka(T, t, pos, heading, mouth_open=0., blink=0., hop=0., squash=0., boom_up=0., wheel_dist=0.):
    r = T['root']; r.location = Vector(pos) + Vector((0, 0, hop)); r.rotation_euler = (0, 0, heading)
    r.scale = (1 + squash * .5, 1 + squash * .5, 1 - squash)
    T['mouth'].scale = (1, 1, .35 + 2.6 * mouth_open)
    for e in T['eyes']: e.scale = (1, 1, max(.08, 1 - blink))
    T['boom'].rotation_euler = (0, math.radians(18 + 55 * boom_up), 0)
    for w in T['wheels']: w.rotation_euler = (0, wheel_dist / .38, 0)


def blink_at(t, every=3.7, dur=.16):
    u = (t % every) / dur
    return math.sin(math.pi * u) if u <= 1 else 0.


def balloon(name, col, loc):
    """A shiny balloon on a string. The empty is the balloon center; the string hangs down 1.3."""
    e = empty(name, loc); m = toy(name + '_m', col, .18)
    b = ball(name + '_b', loc, .42, m, scale=(1, 1, 1.18)); knot = prim('cone', name + '_k', (loc[0], loc[1], loc[2] - .53), (1, 1, 1), m,
                                                                         radius1=.07, radius2=0, depth=.12, rot=(math.pi, 0, 0))
    s = cyl(name + '_s', (loc[0], loc[1], loc[2] - 1.2), .012, 1.3, toy(name + '_sm', (.95, .95, .95), .5), verts=8)
    for o in (b, knot, s): parent_keep(o, e)
    return e, m


def sparkles(name, n=10):
    m = mat(name + '_m', (1., .95, .55), emit=6.)
    return [prim('ico_sphere', '%s%d' % (name, i), (0, 0, -50), (1, 1, 1), m, subdivisions=1, radius=1.) for i in range(n)], m


def burst(objs, center, t, t0, dur=.9, reach=1.1, size=.07):
    for i, o in enumerate(objs):
        u = (t - t0) / dur
        if 0 <= u <= 1:
            a = 2 * math.pi * i / len(objs); d = Vector((math.cos(a), .35 * math.sin(a * 1.3), math.sin(a))) * reach * ss(u)
            o.location = Vector(center) + d; s = size * (1 - u) * (1 + .5 * math.sin(i)); o.scale = (s, s, s)
        else:
            o.location = (0, 0, -50)


def camera(sc, fstop=5.6):
    bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam; cam.data.sensor_width = 36; cam.data.clip_start = .05
    tgt = empty('target'); cam.constraints.new('TRACK_TO').target = tgt
    cam.data.dof.use_dof = True; cam.data.dof.focus_object = tgt; cam.data.dof.aperture_fstop = fstop
    return cam, tgt


def plan_camera(plan, shots, t):
    """plan: [(time, shot)], equal times = a cut. shots[name](t) -> (pos, look, lens). Calm blends between shots."""
    for (t0, a), (t1, b) in zip(plan, plan[1:]):
        if t <= t1:
            u = span(t, t0, t1); A, B = shots[a](t), shots[b](t)
            return Vector(A[0]).lerp(Vector(B[0]), u), Vector(A[1]).lerp(Vector(B[1]), u), A[2] + (B[2] - A[2]) * u
    return shots[plan[-1][1]](t)


def aim(cam, tgt, pos, look, lens):
    """Tall (Shorts) frames see less width: pull back and widen so the same action fits."""
    pos, look = Vector(pos), Vector(look)
    if TALL:
        # portrait: the 36 mm sensor spans the height. Come down closer to eye level (less empty ground) and widen a little.
        if pos.z - look.z < 2.5:   # (a shot that looks down on purpose keeps its height)
            pos = Vector((pos.x, pos.y, look.z + (pos.z - look.z) * .35))
        lens = lens * .95
    cam.location = pos; tgt.location = look; cam.data.lens = lens


def render(sc, tl, update):
    fps = tl.get('fps', 24); t_off = float(os.environ.get('T0', '0'))
    end = float(os.environ.get('T1', tl['seconds'])) - t_off
    out = os.environ.get('OUT', '/tmp/frames'); os.makedirs(out, exist_ok=True)
    f0, f1 = int(os.environ.get('F0', '1')), int(os.environ.get('F1', str(int(end * fps))))
    frames = [int(x) for x in os.environ.get('FRAMES', '').split(',') if x] or range(f0, f1 + 1)
    t0 = time.time()
    for f in frames:
        update(t_off + (f - 1) / fps, f); sc.frame_set(f); sc.render.filepath = os.path.join(out, 'f_%05d.png' % f)
        bpy.ops.render.render(write_still=True)
    print('RENDER_SECONDS', round(time.time() - t0, 1), 'FRAMES', len(frames), flush=True)
