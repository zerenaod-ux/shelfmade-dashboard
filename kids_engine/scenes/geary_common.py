"""Geary Town 3D set and characters (2026-12-15). Built on the How It Ticks rules (motion_modal/scenes/ht3d_common.py):
every value is a function of time, so any frame range renders on its own and the film splits across free CPU runners.

Look: toy-like 3D, rounded shapes, soft sun and sky, glossy plastic and painted wood, a small cozy town (plan section 4).
Characters: Geary (orange gear robot, big eyes, tool belt, wheels) and Bea the Bus (yellow, rosy round headlight eyes).
Mouths follow the voice loudness in timeline.json (beat "mouth" curves), so they open wide on loud words and close
between words. Eyes blink on their own. Nothing scary: no sharp shapes, warm light, happy faces.
Env (same as How It Ticks): TIMELINE, OUT, F0, F1, FRAMES, SAMPLES, SCALE, DEVICE, plus STEP (render every Nth frame;
2 = animation on twos, the mux holds each picture for 2 frames) and RES (e.g. 1280x720)."""
import bpy, json, math, os, sys, time
from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'motion_modal', 'scenes'))
from ht3d_common import mat, prim, box, cyl, ball, camera, span, ss, parent_keep, place_between  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
FONT = os.path.join(ROOT, 'tools', 'fonts', 'FredokaOne-Regular.ttf')


def hexcol(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)   # sRGB -> linear


ORANGE, SKY, GRASS, SUN, CREAM, NAVY = (hexcol(x) for x in ('#FF8A1F', '#4FC3F7', '#7ED957', '#FFD93D', '#FFF6E6', '#1E2A4A'))


def toy(name, col, rough=.38, coat=.35): return mat(name, col, rough, coat=coat)


def setup():
    tl = json.load(open(os.environ.get('TIMELINE', 'timeline.json')))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; rx, ry = (int(v) for v in os.environ.get('RES', '1280x720').split('x'))
    sc.render.resolution_x, sc.render.resolution_y = rx, ry; sc.render.resolution_percentage = int(os.environ.get('SCALE', '100'))
    sc.render.fps = tl.get('fps', 24); sc.render.engine = 'CYCLES'; sc.cycles.samples = int(os.environ.get('SAMPLES', '12'))
    sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 2; sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False
    sc.render.use_persistent_data = True; sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    sc.view_settings.exposure = float(os.environ.get('EXPOSURE', '-2.0'))   # bright, saturated toy colors for kids (AgX washed them out)
    sc.cycles.device = 'CPU'
    if os.environ.get('DEVICE', 'CPU') == 'GPU':   # Modal L4 (kids_engine/modal_film.py); CPU stays the default for GitHub runners
        prefs = bpy.context.preferences.addons['cycles'].preferences
        for kind in ('OPTIX', 'CUDA'):
            try:
                prefs.compute_device_type = kind; prefs.get_devices()
                # 2026-12-15 cost fix: 'use' on every device also switched on the CPU, so the CPU rendered beside the GPU and
                # Modal billed it ($9.09 CPU vs $10.74 GPU this month). GPU only, and the denoiser on the GPU too.
                [setattr(d, 'use', d.type != 'CPU') for d in prefs.devices]
                if not any(d.use for d in prefs.devices): raise RuntimeError('no ' + kind + ' GPU')
                sc.cycles.device = 'GPU'
                try: sc.cycles.denoising_use_gpu = True
                except Exception: pass
                print('DEVICE', kind, [d.name for d in prefs.devices if d.use], flush=True); break
            except Exception as e: print('no', kind, e)
    return sc, tl


def world(sc):
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree
    s = nt.nodes.new('ShaderNodeTexSky'); s.sky_type = 'NISHITA'; s.sun_elevation = math.radians(38); s.sun_rotation = math.radians(210)
    s.air_density = .6; s.dust_density = .4
    nt.links.new(s.outputs['Color'], nt.nodes['Background'].inputs['Color']); nt.nodes['Background'].inputs['Strength'].default_value = .22
    # 2026-12-14 look fix: the camera sees the brand sky (deep blue at the top to pale blue at the horizon, same as the
    # channel banner); the lighting still comes from the sun sky above, so shadows and colours do not change.
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); ramp = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])
    ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = (*hexcol('#C4ECFF'), 1)
    ramp.color_ramp.elements[1].position = 0.55; ramp.color_ramp.elements[1].color = (*hexcol('#38AAEB'), 1)
    cbg = nt.nodes.new('ShaderNodeBackground'); cbg.inputs['Strength'].default_value = 2 ** -float(os.environ.get('EXPOSURE', '-2.0'))
    nt.links.new(ramp.outputs['Color'], cbg.inputs['Color'])
    lp = nt.nodes.new('ShaderNodeLightPath'); mix = nt.nodes.new('ShaderNodeMixShader'); out = nt.nodes['World Output']
    nt.links.new(lp.outputs['Is Camera Ray'], mix.inputs['Fac']); nt.links.new(nt.nodes['Background'].outputs[0], mix.inputs[1])
    nt.links.new(cbg.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs['Surface'])
    bpy.ops.object.light_add(type='SUN', rotation=(math.radians(48), math.radians(12), math.radians(30))); sun = bpy.context.object
    sun.name = 'sun'; sun.data.energy = 2.4; sun.data.angle = math.radians(9); sun.data.color = (1, .95, .86)


def text3d(name, s, m, size=1., depth=.12):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = s; cu.size = size; cu.extrude = depth; cu.bevel_depth = .025; cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    try: cu.font = bpy.data.fonts.load(FONT, check_existing=True)
    except Exception: pass
    o = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(o); o.data.materials.append(m); o.rotation_euler = (math.radians(90), 0, 0)
    return o


# ---------------------------------------------------------------- the town
def town():
    G = toy('grass', GRASS, .8, 0); ROAD = toy('road', (.11, .12, .15), .7, 0); LINE = toy('line', SUN, .5, .1)
    bpy.ops.mesh.primitive_plane_add(size=800, location=(0, 0, 0)); g = bpy.context.object; g.name = 'ground'; g.data.materials.append(G)
    g.visible_diffuse = False   # 2026-12-14: no green bounce on faces (the grass still gets shadows)
    box('road', (0, -3, .01), (40, 2.6, .04), ROAD, .01, 0)
    for x in range(-18, 19, 3): box(f'dash{x}', (x, -3, .035), (1.3, .14, .02), LINE, .01, 0)
    box('walk', (0, -1.45, .04), (40, .5, .08), toy('walk', CREAM, .6, .1), .02, 0)
    # hills far away
    for i, (x, y, r, c) in enumerate(((-22, 34, 14, (.35, .72, .3)), (6, 40, 18, (.3, .62, .28)), (28, 32, 13, (.4, .75, .33)))):
        h = ball(f'hill{i}', toy(f'hill{i}', c, .9, 0)); h.location = (x, y, -r * .55); h.scale = (1.4, 1, .75)
    # houses along the back
    cols = [(.98, .52, .55), SKY, (.72, .55, .95), SUN, (.55, .85, .75), (1., .7, .45)]
    for i, x in enumerate((-11, -6.5, -2.5, 2, 6.5, 11)):
        c = cols[i % len(cols)]; y = 8.5 + (i % 2) * .8
        box(f'house{i}', (x, y, 1.3), (2.8, 2.4, 2.6), toy(f'wall{i}', c), .08, 1)
        r = prim('cone', f'roof{i}', (x, y, 3.25), (2.15, 1.75, 1.), toy(f'roofm{i}', (.85, .3, .25) if i % 2 else NAVY, .45), (0, 0, math.radians(45)), 0, 0,
                 radius1=1.0, radius2=0, depth=1.3, vertices=4)
        box(f'door{i}', (x, y - 1.21, .55), (.6, .06, 1.1), toy(f'door{i}', (.55, .33, .2), .5), .04, 0)
        for dx in (-.75, .75):
            box(f'win{i}{dx}', (x + dx, y - 1.21, 1.75), (.5, .06, .5), mat(f'winm{i}{dx}', (.85, .95, 1.), .1, coat=.5, emit=.4), .03, 0)
    # tree (balloon 1), lamp post (3), flower bed (4), pond (5), party park
    TR = toy('trunk', (.5, .32, .18), .7, 0); LF = toy('leaf', (.28, .7, .3), .6, .1)
    cyl('trunk', (-6.6, 3.0, 1.2), .28, 2.4, TR)
    for j, (dx, dy, dz, r) in enumerate(((0, 0, 3.0, 1.35), (.8, .2, 2.6, .95), (-.8, .1, 2.6, .95), (0, -.5, 3.6, .9))):
        b = ball(f'leaf{j}', LF); b.location = (-6.6 + dx, 3.0 + dy, dz); b.scale = (r, r, r * .9)
    for j, (x, y) in enumerate(((-12, 4), (12, 3.5), (-15, -7), (14, -8))):
        cyl(f'trk{j}', (x, y, .9), .22, 1.8, TR); b = ball(f'lf{j}', LF); b.location = (x, y, 2.3); b.scale = (1.1, 1.1, 1.)
    LP = toy('lamp', NAVY, .4); cyl('lamppole', (5.5, 4.2, 1.6), .09, 3.2, LP)
    b = ball('lampglobe', mat('lampglow', (1, .93, .7), .2, emit=1.5)); b.location = (5.5, 4.2, 3.35); b.scale = (.32, .32, .32)
    for j in range(14):
        a = j * 2.4; r = .5 + (j % 3) * .35
        f = ball(f'flower{j}', toy(f'fl{j}', [(1, .45, .6), SUN, (.75, .5, 1.), (1, .6, .3)][j % 4], .5)); f.location = (9.2 + r * math.cos(a), -.2 + r * math.sin(a), .25)
        f.scale = (.18, .18, .15)
    bpy.ops.mesh.primitive_circle_add(vertices=64, radius=2.2, fill_type='NGON', location=(2.8, -7.6, .03)); p = bpy.context.object; p.name = 'pond'
    p.data.materials.append(mat('water', (.25, .6, .9), .05, coat=1.)); p.scale = (1.4, 1, 1)
    for j in range(6):
        cyl(f'reed{j}', (1.2 + j * .35, -6.3 - (j % 2) * .2, .45), .03, .9, toy('reed', (.3, .55, .25), .6))
    # party park: bunting poles, a table with a cake
    cyl('poleA', (-3.6, 1.6, 1.3), .07, 2.6, toy('pole', CREAM, .5)); cyl('poleB', (3.6, 1.6, 1.3), .07, 2.6, toy('pole2', CREAM, .5))
    for j in range(9):
        x = -3.2 + j * .8; sag = -.35 * math.sin(math.pi * (j + .5) / 9)
        f = prim('cone', f'flag{j}', (x, 1.6, 2.3 + sag), (1, 1, 1), toy(f'flag{j}', [ORANGE, SKY, SUN, GRASS, (1, .5, .7)][j % 5], .5),
                 (math.radians(90), math.radians(180), 0), 0, 0, radius1=.22, radius2=0, depth=.42, vertices=3)
    box('table', (2.4, .9, .45), (1.4, .9, .9), toy('tablem', (1, .97, .9), .5), .05, 1)
    cyl('cake', (2.4, .9, 1.05), .32, .32, toy('cake', (1, .7, .8), .45)); cyl('icing', (2.4, .9, 1.23), .33, .06, toy('icing', CREAM, .4))


# ---------------------------------------------------------------- characters
class Geary:
    """Small round orange robot: gear rim, cream face, big eyes, tool belt, two wheels, little arms, antenna."""
    def __init__(self):
        B = toy('geary', ORANGE, .32, .5); F = toy('face', CREAM, .35, .3); N = toy('navy', NAVY, .4, .3); W = mat('white', (1, 1, 1), .25, coat=.6)
        self.root = bpy.data.objects.new('geary_root', None); bpy.context.scene.collection.objects.link(self.root)
        self.body = ball('geary_body', B); self.body.scale = (.52, .48, .5); self.body.location = (0, 0, .72); parent_keep(self.body, self.root)
        self.rim = prim('torus', 'geary_rim', (0, 0, .72), (1, 1, 1), B, (math.radians(90), 0, 0), 0, 0, major_radius=.52, minor_radius=.07)
        parent_keep(self.rim, self.root)
        for k in range(12):
            a = k / 12 * 2 * math.pi
            t = box(f'geary_tooth{k}', (math.cos(a) * .6, 0, .72 + math.sin(a) * .6), (.12, .12, .1), B, .03, 0, (0, -a, 0)); parent_keep(t, self.rim)
        face = cyl('geary_face', (0, -.46, .76), .33, .05, F, (math.radians(90), 0, 0)); parent_keep(face, self.root)
        self.eyes, self.lids, self.pupils = [], [], []
        for s in (-1, 1):
            e = ball(f'geary_eye{s}', W); e.scale = (.11, .06, .13); e.location = (s * .13, -.5, .84); parent_keep(e, self.root); self.eyes.append(e)
            p = ball(f'geary_pupil{s}', N); p.scale = (.055, .03, .065); p.location = (s * .13, -.555, .83); parent_keep(p, self.root); self.pupils.append(p)
            h = ball(f'geary_shine{s}', mat('shine', (1, 1, 1), .1, emit=2.)); h.scale = (.018, .01, .018); h.location = (s * .13 + .02, -.585, .86)
            parent_keep(h, self.root); self.pupils.append(h)
            l = ball(f'geary_lid{s}', F); l.scale = (.125, .07, .02); l.location = (s * .13, -.51, .98); parent_keep(l, self.root); self.lids.append(l)
        self.mouth = ball('geary_mouth', toy('mouth', (.3, .05, .1), .5, .1)); self.mouth.scale = (.06, .03, .01); self.mouth.location = (0, -.505, .645)
        parent_keep(self.mouth, self.root)
        self.smile = smile_curve('geary_smile', (0, -.512, .655), .085, N); parent_keep(self.smile, self.root)
        belt = prim('torus', 'geary_belt', (0, 0, .48), (1, 1, .6), N, (0, 0, 0), 0, 0, major_radius=.47, minor_radius=.045); parent_keep(belt, self.root)
        for k, a in enumerate((-.6, 0, .6)):
            t = box(f'geary_tool{k}', (math.sin(a) * .5, -math.cos(a) * .5, .45), (.1, .06, .14), toy(f'tool{k}', SUN, .4), .02, 0); parent_keep(t, self.root)
        self.wheels = []
        for s in (-1, 1):
            w = cyl(f'geary_wheel{s}', (s * .28, 0, .16), .16, .1, N, (0, math.radians(90), 0)); parent_keep(w, self.root); self.wheels.append(w)
            hub = cyl(f'geary_hub{s}', (s * .34, 0, .16), .07, .02, toy('hub', SUN, .4), (0, math.radians(90), 0)); parent_keep(hub, w)
        self.arms = []
        for s in (-1, 1):
            pivot = bpy.data.objects.new(f'geary_shoulder{s}', None); bpy.context.scene.collection.objects.link(pivot); pivot.location = (s * .5, -.05, .72)
            parent_keep(pivot, self.root)
            a = cyl(f'geary_arm{s}', (s * .5, -.05, .52), .04, .4, N); parent_keep(a, pivot)
            hnd = ball(f'geary_hand{s}', B); hnd.scale = (.08, .08, .08); hnd.location = (s * .5, -.05, .3); parent_keep(hnd, pivot)
            self.arms.append(pivot)
        self.hand = hnd
        self.pbase = [p.location.x for p in self.pupils]
        ant = cyl('geary_antenna', (0, 0, 1.3), .02, .2, N); parent_keep(ant, self.root)
        self.ant = ball('geary_antball', mat('antglow', (1, .35, .3), .3, emit=1.)); self.ant.scale = (.06, .06, .06); self.ant.location = (0, 0, 1.42)
        parent_keep(self.ant, self.root)

    def pose(self, t, pos, yaw, speed, mouth, blink, wave=0., hop=0., spin=0., look=0.):
        bob = .02 * math.sin(t * 5) + hop
        self.root.location = (pos.x, pos.y, bob); self.root.rotation_euler = (0, 0, yaw + spin)
        self.rim.rotation_euler = (math.radians(90), t * .6 + speed * 3, 0)
        for w in self.wheels: w.rotation_euler = (speed * 9, math.radians(90), 0)
        self.mouth.scale = (.05 + .035 * mouth, .03, .004 + .065 * mouth); self.mouth.hide_render = mouth < .04
        self.smile.hide_render = mouth >= .04
        for l in self.lids: l.location.z = .9 - .055 * blink; l.scale.z = .02 + .1 * blink; l.hide_render = blink < .05
        for p, x0 in zip(self.pupils, self.pbase): p.location.x = x0 + look * .025
        self.arms[1].rotation_euler = (0, -wave * 2.2, 0); self.arms[0].rotation_euler = (0, .25 * math.sin(t * 2), 0)
        self.ant.location.z = 1.42 + .03 * math.sin(t * 7)


class Bea:
    """Yellow school bus, rounded, with rosy round headlight eyes and a grille mouth (front faces +x)."""
    def __init__(self):
        Y = toy('bea', SUN, .3, .5); N = toy('navyb', NAVY, .4); G = mat('glass', (.6, .85, 1.), .08, coat=.8, emit=.15); W = mat('whiteb', (1, 1, 1), .25, coat=.6)
        self.root = bpy.data.objects.new('bea_root', None); bpy.context.scene.collection.objects.link(self.root)
        self.body = box('bea_body', (0, 0, 1.0), (3.4, 1.4, 1.5), Y, .22, 2); parent_keep(self.body, self.root)
        box('bea_stripe', (0, 0, .7), (3.42, 1.42, .1), N, .02, 0).parent = None
        parent_keep(bpy.data.objects['bea_stripe'], self.root)
        for i in range(4):
            for s in (-1, 1):
                w = box(f'bea_win{i}{s}', (-1.15 + i * .62, s * .71, 1.3), (.45, .04, .42), G, .05, 0); parent_keep(w, self.root)
        ws = box('bea_windshield', (1.71, 0, 1.32), (.04, 1.1, .45), G, .05, 0); parent_keep(ws, self.root)
        self.eyes, self.lids = [], []
        for s in (-1, 1):
            e = ball(f'bea_eye{s}', W); e.scale = (.05, .2, .2); e.location = (1.72, s * .42, .82); parent_keep(e, self.root)
            p = ball(f'bea_pupil{s}', N); p.scale = (.03, .1, .11); p.location = (1.76, s * .4, .8); parent_keep(p, self.root)
            c = ball(f'bea_cheek{s}', mat(f'cheek{s}', (1, .45, .55), .5, emit=.3)); c.scale = (.03, .1, .07); c.location = (1.73, s * .62, .58)
            parent_keep(c, self.root)
            l = ball(f'bea_lid{s}', Y); l.scale = (.055, .22, .03); l.location = (1.73, s * .42, 1.0); parent_keep(l, self.root); self.lids.append(l)
        self.mouth = box('bea_mouth', (1.72, 0, .5), (.05, .55, .08), toy('grille', (.35, .08, .12), .5), .03, 0); parent_keep(self.mouth, self.root)
        self.wheels = []
        for x in (-1.05, 1.05):
            for s in (-1, 1):
                w = cyl(f'bea_wheel{x}{s}', (x, s * .7, .32), .32, .22, N, (math.radians(90), 0, 0)); parent_keep(w, self.root); self.wheels.append(w)
        self.roof = box('bea_roofrack', (0, 0, 1.78), (1.4, .9, .06), N, .02, 0); parent_keep(self.roof, self.root)

    def pose(self, t, pos, yaw, speed, mouth, blink, hop=0.):
        squash = 1 + .04 * math.sin(t * 3) if not hop else 1 + hop * .5
        self.root.location = (pos.x, pos.y, max(0, hop)); self.root.rotation_euler = (0, 0, yaw)
        self.body.scale = (1, 1, 1); self.root.scale = (1, 1, squash)
        for w in self.wheels: w.rotation_euler = (math.radians(90), speed * 3.1, 0)
        self.mouth.scale = (1, 1 + .15 * mouth, 1 + 3.2 * mouth)
        for l in self.lids: l.location.z = .9 - .08 * blink; l.scale.z = .03 + .17 * blink; l.hide_render = blink < .05


def smile_curve(name, loc, r, m):
    """A gentle smile: a short arc (bevelled curve) under the eyes, shown when the mouth is closed."""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .012; cu.bevel_resolution = 4; cu.use_fill_caps = True
    sp = cu.splines.new('POLY'); n = 9; sp.points.add(n - 1)
    for k, p in enumerate(sp.points):
        a = math.radians(-145 + 110 * k / (n - 1)); p.co = (loc[0] + r * math.cos(a), loc[1], loc[2] + .05 + r * math.sin(a) * .6, 1)
    o = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(o); o.data.materials.append(m)
    return o


def balloon(name, col):
    b = ball(name, mat(name + 'm', col, .18, coat=.8)); b.scale = (.32, .32, .4)
    knot = prim('cone', name + '_knot', (0, 0, 0), (1, 1, 1), mat(name + 'k', col, .3), (0, 0, 0), 0, 0, radius1=.06, radius2=0, depth=.1, vertices=12)
    knot.location = (0, 0, -.42); knot.rotation_euler = (math.radians(180), 0, 0); parent_keep(knot, b)
    s = cyl(name + '_string', (0, 0, 0), .006, 1., mat('string', (.95, .95, .95), .6), verts=8)
    return b, s


def blink_at(t, seed):
    """Natural blinks: about every 3 to 4 s, 0.15 s long."""
    period = 3.1 + (seed % 5) * .37; u = (t + seed * .77) % period
    return ss(1 - abs(u - .08) / .08) if u < .16 else 0.


def mouth_at(tl, speaker, t):
    for b in tl['beats']:
        if b['speaker'] == speaker and b['start'] <= t < b['voice_end'] + .05:
            m = b['mouth']; i = int((t - b['start']) * tl.get('fps', 24))
            return m[i] if 0 <= i < len(m) else 0.
    return 0.


class Path2:
    """Smooth travel through keyframes [(time, Vector)]: eased segments, plus heading (yaw) and distance (for wheels)."""
    def __init__(self, keys): self.k = sorted(keys, key=lambda x: x[0])
    def at(self, t):
        k = self.k
        if t <= k[0][0]: return k[0][1].copy(), 0.
        for (t0, a), (t1, b) in zip(k, k[1:]):
            if t <= t1:
                u = ss((t - t0) / max(t1 - t0, 1e-6)); return a.lerp(b, u), (b - a).length * u + self.dist_before(t0)
        return k[-1][1].copy(), self.dist_before(k[-1][0])
    def dist_before(self, tt):
        d = 0.
        for (t0, a), (t1, b) in zip(self.k, self.k[1:]):
            if t1 <= tt: d += (b - a).length
        return d
    def heading(self, t, default):
        a, _ = self.at(t - .15); b, _ = self.at(t + .15); d = b - a
        return math.atan2(d.y, d.x) if d.length > 1e-3 else default
    def moving(self, t):
        a, _ = self.at(t - .1); b, _ = self.at(t + .1); return (b - a).length > 1e-3


def render(sc, tl, update):
    fps = tl.get('fps', 24); end = tl['seconds']; out = os.environ.get('OUT', '/tmp/frames'); os.makedirs(out, exist_ok=True)
    n = int(end * fps); step = int(os.environ.get('STEP', '2'))
    f0, f1 = int(os.environ.get('F0', '1')), int(os.environ.get('F1', str(n)))
    frames = [int(x) for x in os.environ.get('FRAMES', '').split(',') if x] or [f for f in range(f0, f1 + 1) if (f - 1) % step == 0]
    t0 = time.time()
    for f in frames:
        update((f - 1) / fps); sc.frame_set(f); sc.render.filepath = os.path.join(out, 'f_%05d.png' % f)
        bpy.ops.render.render(write_still=True)
    print('RENDER_SECONDS', round(time.time() - t0, 1), 'FRAMES', len(frames), flush=True)
