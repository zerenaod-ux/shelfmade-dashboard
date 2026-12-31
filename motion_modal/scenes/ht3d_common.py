"""How It Ticks 3D shared parts (2026-12-14): every topic's scene module imports these, so a new topic is only its
objects, its motion and its camera plan. Rules learned on the seatbelt film are built in:
- transform_apply never bakes location or rotation (spinning parts would orbit the world origin);
- parent inverses are set only after view_layer.update();
- every value is a function of time, so any frame range renders on its own (the film is split across GPUs);
- no subtitles or title text here (the owner's rule); the motion carries the story.
Env: TIMELINE, OUT, F0, F1, FRAMES (comma list, for quick checks), SAMPLES, SCALE (%), DEVICE (GPU or CPU),
EXPOSURE (stops, set by the look check), HT3D_LOOK=v1 (the look and camera before 2026-12-22),
HT3D_RECOLOR / HT3D_RECOLOR_JSON (colour override from the look job's self-repair, 2026-12-26; HT3D_RECOLOR=off = the
scene exactly as its file says), HT3D_ID_PASS=1 (draw every material as one flat colour, to count pixels; ht3d_recolor.py)."""
import bpy, json, math, os, sys, time
from mathutils import Vector, Quaternion, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ht3d_recolor


LOOK_V2 = os.environ.get('HT3D_LOOK', 'v2') != 'v1'
# 2026-12-28 LOOK v3 "sunny world" (owner by voice 10:38 PM CT, after skipping the desk lamp film in his app: "very ugly ... a small
# space with different color backgrounds ... the roller coaster was amazing: the brightness, the color, the background ... the pencil
# was good: how big the pencil was ... the zoom shows the full screen ... from now on the system should follow those, and the
# videos in process too"). Cause found: the Dec 14 films (coaster_clack, escalator, water_tower...) open on the big object in a REAL
# sunny place (sky(), a park); the Dec 16 "build style" batch (desk lamp, fountain pen, roller blind, scissors...) puts one object in
# studio() on a backdrop, and LOOK v2 (Dec 22) only coloured that backdrop. The views study of Dec 19 (studio-private HT3D.md) said
# the same: the 4 Shorts with 1000+ views opened on a living everyday moment, the 5 under 160 views on a lone object in a studio.
# v3: studio() builds a bright daylight world instead (blue sky, sun, a light wooden table, a green lawn and trees beyond), and the
# camera's close shots zoom in further so the part fills the screen (ht3d_camplan.py BIG_CLOSE). HT3D_LOOK=v2 or v1 = the old looks.
LOOK_V3 = os.environ.get('HT3D_LOOK', 'v3') == 'v3'
TOPIC, SCRIPT = '', {}
TIME_WARP = None       # set by ht3d_build.beat_plan for the slow_motion visual idea; render() and record_motion() both use it
# one backdrop colour per film, picked by the topic's name, so no two films in a row sit in the same room
ACCENTS = ((.03, .17, .24), (.24, .09, .04), (.10, .07, .24), (.03, .18, .11), (.25, .17, .03), (.20, .04, .13), (.04, .11, .26), (.22, .06, .05))


def _load_script():
    """The scene file is named after its topic; its script sits in scripts/ht3d/<topic>.json. Never fails."""
    try:
        scene = next((a for a in sys.argv if a.endswith('.py') and os.path.basename(a) != 'ht3d_common.py'), '')
        topic = os.environ.get('HT3D_TOPIC') or os.path.splitext(os.path.basename(scene))[0]
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'scripts', 'ht3d', topic + '.json')
        return topic, (json.load(open(path)) if os.path.isfile(path) else {})
    except Exception as e:
        print('script not read:', e); return '', {}


def scene_time(t):
    return TIME_WARP(t) if TIME_WARP else t


def setup():
    tl = json.load(open(os.environ.get('TIMELINE', 'timeline.json')))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = 720, 1280; sc.render.resolution_percentage = int(os.environ.get('SCALE') or 100)
    sc.render.fps = tl.get('fps', 24); sc.render.engine = 'CYCLES'; sc.cycles.samples = int(os.environ.get('SAMPLES', '40'))
    sc.cycles.use_denoising = True; sc.cycles.max_bounces = 8; sc.render.use_persistent_data = True
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    # 2026-12-22 LOOK v2 (owner, after garage door, differential and pull starter: "the quality of the brightness, the
    # visualization are not impressive"). Measured on those three real films (ffmpeg signalstats, 0 to 255): average
    # brightness 141, 103 and 90 against a target of 115 that was only reported, never enforced, and average colour
    # saturation 9, 4 and 23: grey machines on a near-black backdrop. v2: a punchier tone curve here, a coloured and lit
    # backdrop plus reflection lights in studio(), and an exposure the look check sets from MEASURED frames (EXPOSURE,
    # in stops). HT3D_LOOK=v1 gives the old look back; nothing was deleted.
    global TOPIC, SCRIPT
    TOPIC, SCRIPT = _load_script()
    if LOOK_V2:
        try: sc.view_settings.look = 'AgX - Punchy'
        except TypeError: pass
        try: sc.view_settings.exposure = float(os.environ.get('EXPOSURE') or SCRIPT.get('exposure') or 0)
        except (TypeError, ValueError): pass
        print('LOOK v2 topic', TOPIC, 'exposure', round(sc.view_settings.exposure, 2), 'look', sc.view_settings.look, flush=True)
    if os.environ.get('DEVICE', 'GPU') == 'GPU':
        prefs = bpy.context.preferences.addons['cycles'].preferences
        for kind in ('OPTIX', 'CUDA'):
            try:
                prefs.compute_device_type = kind; prefs.get_devices(); [setattr(d, 'use', True) for d in prefs.devices]
                sc.cycles.device = 'GPU'; print('DEVICE', kind, flush=True); break
            except Exception as e: print('no', kind, e)
    return sc, tl


def sky(sc, strength=.3, elevation=35, rotation=140):
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree
    s = nt.nodes.new('ShaderNodeTexSky')
    try: s.sky_type = 'NISHITA'                 # Blender 4.2, the version the films render on
    except TypeError: s.sky_type = 'MULTIPLE_SCATTERING'   # Blender 5 renamed it; only used for quick local look checks (2026-12-19)
    s.sun_elevation = math.radians(elevation); s.sun_rotation = math.radians(rotation)
    nt.links.new(s.outputs['Color'], nt.nodes['Background'].inputs['Color']); nt.nodes['Background'].inputs['Strength'].default_value = strength


SEE_THROUGH = []     # 2026-12-23: (alpha input, the alpha the scene asked for, name) of every see-through COVER; see ht3d_camplan.clear_factor


# 2026-12-26 SELF-REPAIR (ht3d_recolor.py has the why). MATS: what every material was asked to be, so the ID pass can say
# which material fills the picture. _RECOLOR: the colour override, read once, after setup() knows the topic.
MATS = []
_RECOLOR = None
FLOOR_Z = 0.


def recolor():
    global _RECOLOR
    if _RECOLOR is None:
        try:
            # TOPIC is set by setup(); a scene that made a material before setup() would otherwise never find its saved override
            _RECOLOR, where = ht3d_recolor.load(TOPIC or _load_script()[0], os.path.dirname(os.path.abspath(__file__)))
        except Exception as e:
            _RECOLOR, where = {'materials': {}}, 'not read: %s' % e
        if where: print('RECOLOR source', where, '| materials', sorted(_RECOLOR.get('materials', {})), '| floor_z', _RECOLOR.get('floor_z'), flush=True)
    return _RECOLOR


def mat(name, col, rough=.5, metal=0., coat=0., emit=0., bump=0., glass=0., alpha=1., clear=False):
    asked = tuple(col)
    col, changed = ht3d_recolor.colour_for(name, col, recolor(), emit, glass, alpha, metal)
    if changed: print('RECOLOR %s (%s) -> (%s)' % (name, ', '.join('%.2f' % x for x in asked), ', '.join('%.2f' % x for x in col)), flush=True)
    m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree.nodes; b = n['Principled BSDF']
    MATS.append({'name': name, 'real': m.name, 'col': [round(float(x), 4) for x in asked], 'now': [round(float(x), 4) for x in col], 'rough': rough,
                 'metal': metal, 'emit': emit, 'glass': glass, 'alpha': alpha, 'coat': coat})
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if coat: b.inputs['Coat Weight'].default_value = coat
    if emit: b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = emit
    if glass: b.inputs['Transmission Weight'].default_value = glass; b.inputs['IOR'].default_value = 1.45
    if alpha < 1: b.inputs['Alpha'].default_value = alpha; m.blend_method = 'BLEND'
    if alpha < 1 and clear: SEE_THROUGH.append((b.inputs['Alpha'], alpha, name))   # 2026-12-23: covers that step out of close-ups (ht3d_build.move_cam)
    if bump:
        tx = n.new('ShaderNodeTexNoise'); tx.inputs['Scale'].default_value = 900; bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump
        m.node_tree.links.new(tx.outputs['Fac'], bp.inputs['Height']); m.node_tree.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    elif LOOK_V2 and alpha >= 1 and not glass and not emit and not os.environ.get('HT3D_PLAIN_SURFACES'):
        # 2026-12-22 (owner: "I miss the details of the 3D"). Every solid surface was one flat value, so a close-up showed
        # nothing new. Now each has a fine grain: its shine varies a little across the surface and it has a very light
        # texture, which is what a close shot of real paint, plastic or metal shows.
        try:
            tx = n.new('ShaderNodeTexNoise'); tx.inputs['Scale'].default_value = 70; tx.inputs['Detail'].default_value = 8
            mr = n.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = max(.02, rough - .09); mr.inputs['To Max'].default_value = min(1., rough + .09)
            m.node_tree.links.new(tx.outputs['Fac'], mr.inputs['Value']); m.node_tree.links.new(mr.outputs['Result'], b.inputs['Roughness'])
            t2 = n.new('ShaderNodeTexNoise'); t2.inputs['Scale'].default_value = 420; bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .035
            m.node_tree.links.new(t2.outputs['Fac'], bp.inputs['Height']); m.node_tree.links.new(bp.outputs['Normal'], b.inputs['Normal'])
        except Exception as e:
            print('surface grain not added to', name, e)
    return m


def prim(kind, name, loc, scale, m, rot=(0, 0, 0), bevel=0., sub=0, smooth=True, **kw):
    getattr(bpy.ops.mesh, 'primitive_%s_add' % kind)(location=loc, rotation=rot, **kw); o = bpy.context.object; o.name = name
    o.scale = scale; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 4; b.limit_method = 'ANGLE'
    if sub: s = o.modifiers.new('s', 'SUBSURF'); s.levels = s.render_levels = sub
    if m: o.data.materials.append(m)
    if smooth: bpy.ops.object.shade_smooth()
    return o
def box(name, loc, size, m, bevel=.02, sub=1, rot=(0, 0, 0)): return prim('cube', name, loc, (size[0] / 2, size[1] / 2, size[2] / 2), m, rot, bevel, sub)
def cyl(name, loc, r, depth, m, rot=(0, 0, 0), verts=48, bevel=0.): return prim('cylinder', name, loc, (1, 1, 1), m, rot, bevel, 0, radius=r, depth=depth, vertices=verts)
def cone(name, loc, r1, r2, depth, m, rot=(0, 0, 0), verts=64): return prim('cone', name, loc, (1, 1, 1), m, rot, 0, 0, radius1=r1, radius2=r2, depth=depth, vertices=verts)
def ball(name, m, segs=48, r=1.): return prim('uv_sphere', name, (0, 0, 0), (1, 1, 1), m, segments=segs, ring_count=segs // 2, radius=r)


def parent_keep(child, parent):
    bpy.context.view_layer.update(); child.parent = parent; child.matrix_parent_inverse = parent.matrix_world.inverted()


def ss(x): x = max(0., min(1., x)); return x * x * (3 - 2 * x)
def span(t, a, b): return ss((t - a) / max(b - a, 1e-6))
def timeline_at(tl):
    B = {b['action']: b for b in tl['beats']}
    def at(name, frac): b = B[name]; return b['start'] + (b['end'] - b['start']) * frac
    return at


def camera(sc, fstop=8.):
    bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam; cam.data.sensor_width = 36; cam.data.clip_start = .005
    tgt = bpy.data.objects.new('target', None); sc.collection.objects.link(tgt)
    # SHARP v1 (owner, by voice, 2026-12-27 11:39 to 11:40 AM CT, on the doorbell film): "why it's blurred ... when I see the
    # string or anything, it's kind of blurred ... it should be high quality." The lens blur (depth of field) was ON for every
    # film. On parts a few centimetres big it keeps one thin slice sharp and smears the rest: in the doorbell film (run
    # 52045721424) the spring, the far end of the coil and the tone bars in front of the camera were all soft. Now it is OFF
    # for every film, so everything in the picture is sharp. The old look is parked behind HT3D_DOF=on, not deleted.
    dof = os.environ.get('HT3D_DOF', 'off') == 'on'
    print('SHARP CHECK lens blur (depth of field): %s' % ('ON (HT3D_DOF=on, old look)' if dof else 'off, the whole picture is in focus'), flush=True)
    cam.constraints.new('TRACK_TO').target = tgt; cam.data.dof.use_dof = dof; cam.data.dof.focus_object = tgt; cam.data.dof.aperture_fstop = fstop
    return cam, tgt


def plan_camera(plan, shots, t):
    """plan: [(time, shot name)], two entries with the same time = a cut. shots[name](t) -> (pos, look, lens)."""
    for (t0, a), (t1, b) in zip(plan, plan[1:]):
        if t <= t1:
            u = span(t, t0, t1); A, B = shots[a](t), shots[b](t)
            return A[0].lerp(B[0], u), A[1].lerp(B[1], u), A[2] + (B[2] - A[2]) * u
    return shots[plan[-1][1]](t)


def render(sc, tl, update):
    fps = tl.get('fps', 24); end = tl['seconds']; out = os.environ.get('OUT', '/tmp/frames'); os.makedirs(out, exist_ok=True)
    f0, f1 = int(os.environ.get('F0', '1')), int(os.environ.get('F1', str(int(end * fps))))
    frames = [int(x) for x in os.environ.get('FRAMES', '').split(',') if x] or range(f0, f1 + 1)
    t0 = time.time()
    if os.environ.get('MOTION_ONLY'):   # 2026-12-14 owner: each part makes ITS OWN sound. No pictures: record how every part moves.
        return record_motion(sc, tl, update, fps, end, out)
    ids = id_pass(sc) if os.environ.get('HT3D_ID_PASS') else None
    flat = {}
    for f in frames:
        update(scene_time((f - 1) / fps)); sc.frame_set(f); sc.render.filepath = os.path.join(out, 'f_%05d.png' % f)
        if ids is not None: _flat_on_floor(sc, flat)
        bpy.ops.render.render(write_still=True)
    if ids is not None:
        json.dump({'topic': TOPIC, 'frames': list(frames), 'tolerance': ht3d_recolor.id_tolerance(len(ids)), 'floor_z': FLOOR_Z, 'materials': ids,
                   'on_floor': sorted(flat.values(), key=lambda x: -x['area'])}, open(os.path.join(out, 'id_map.json'), 'w'), indent=1)
        print('ID PASS materials', len(ids), 'surfaces in the floor plane', len(flat), flush=True)
    print('RENDER_SECONDS', round(time.time() - t0, 1), 'FRAMES', len(frames), flush=True)


def id_pass(sc):
    """2026-12-26: turn the scene into a MATERIAL ID picture. Every material becomes one flat colour of its own (no light,
    no shading, one sample), see-through covers become invisible (what is behind them is what the viewer looks at), the
    lights are hidden and the background is black. Returns {material: facts + its colour}; render() writes it to
    OUT/id_map.json beside the pictures. tools/ht3d_repair.py counts the colours. The film is never rendered like this."""
    sc.cycles.samples = 1; sc.cycles.use_denoising = False; sc.render.dither_intensity = 0
    for k, v in (('use_adaptive_sampling', False), ('filter_width', .01)):
        try: setattr(sc.cycles, k, v)
        except Exception: pass
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = 0; sc.view_settings.gamma = 1
    try: sc.view_settings.look = 'None'
    except TypeError: pass
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'; sc.render.image_settings.color_depth = '8'
    if sc.world and sc.world.use_nodes:
        bg = sc.world.node_tree.nodes.get('Background')
        if bg:
            for l in list(bg.inputs['Color'].links): sc.world.node_tree.links.remove(l)
            bg.inputs['Color'].default_value = (0, 0, 0, 1); bg.inputs['Strength'].default_value = 0
    for o in sc.objects:
        if o.type == 'LIGHT': o.hide_render = True
    known = {x['real']: x for x in MATS}
    mats = [m for m in bpy.data.materials if m.use_nodes and m.node_tree]
    out = {}
    for m, c in zip(mats, ht3d_recolor.id_colors(len(mats))):
        info = dict(known.get(m.name) or {'name': m.name, 'unknown': True}); nt = m.node_tree
        o = next((x for x in nt.nodes if x.type == 'OUTPUT_MATERIAL'), None)
        if o is None: continue
        if info.get('alpha', 1.) < 1.:
            sh = nt.nodes.new('ShaderNodeBsdfTransparent'); info['hidden'] = True
        else:
            sh = nt.nodes.new('ShaderNodeEmission'); sh.inputs['Strength'].default_value = 1.
            sh.inputs['Color'].default_value = (*(ht3d_recolor.srgb_to_linear(v) for v in c), 1)
        nt.links.new(sh.outputs[0], o.inputs['Surface'])
        info['id'] = list(c); out[m.name] = info
    return out


def _flat_on_floor(sc, found):
    """Remember every visible mesh whose top or bottom lies in the studio floor's plane (two surfaces in one plane
    render black). Read from the bounding box in world space, at each test frame."""
    bpy.context.view_layer.update()
    for o in sc.objects:
        if o.type != 'MESH' or o.name in ('floor', 'backdrop') or o.hide_render: continue
        p = [o.matrix_world @ Vector(c) for c in o.bound_box]
        zs = [v.z for v in p]; area = (max(v.x for v in p) - min(v.x for v in p)) * (max(v.y for v in p) - min(v.y for v in p))
        top, bot = abs(max(zs) - FLOOR_Z) < 3e-4, abs(min(zs) - FLOOR_Z) < 3e-4
        if not (top or bot) or area <= 0: continue
        m = o.data.materials[0].name if o.data.materials else ''
        old = found.get(o.name)
        if old is None or area > old['area']:
            found[o.name] = {'object': o.name, 'material': m, 'zmin': round(min(zs), 5), 'zmax': round(max(zs), 5), 'area': round(area, 6), 'top_in_floor': top}


# 2026-12-20: sound EVENTS a scene can place by time, for sounds no part's own motion can make (the tape measure's hook
# clicking on its rivets, the blade snapping when it flops). tools/ht3d_parts_foley.py plays them. QUIET names part
# groups that must make no sound of their own (the tape's hook matched 'hook' -> a velcro rip, wrong for a tape).
SFX = []; QUIET = []


def sfx(t, kind, level=1., dur=0.):
    SFX.append({'t': round(float(t), 3), 'kind': kind, 'level': float(level), 'dur': float(dur)})


def quiet(*names):
    QUIET.extend(names)


def record_motion(sc, tl, update, fps, end, out):
    """Write OUT/motion.json: for every part that moves on its own (not the camera, lights or people; a child that only rides
    on its parent stays still in its own local transform), its local position and rotation each frame, plus its name, so the
    sound tool can give each part its own sound (ratchet, gear, spring, hiss, water ...)."""
    import json
    skip = ('cam', 'target', 'light', 'sun', 'key', 'dome', 'fill', 'rim', 'person', 'torso', 'head', 'hair', 'eye', 'arm', 'hand',
            'leg', 'thigh', 'shin', 'shoe', 'neck', 'pelvis', 'body', 'rider', 'driver')
    objs = [o for o in sc.objects if o.type in ('MESH', 'EMPTY', 'CURVE') and not any(w in o.name.lower() for w in skip)]
    n = int(end * fps); rec = {o.name: [] for o in objs}
    for f in range(1, n + 1):
        update(scene_time((f - 1) / fps)); sc.frame_set(f); bpy.context.view_layer.update()
        for o in objs:
            m = o.matrix_basis; e = m.to_euler()   # its OWN motion: a tooth riding on a gear stays still here
            rec[o.name].append([round(v, 5) for v in (*m.translation, e.x, e.y, e.z)])
    def moves(a): return max(max(r[i] for r in a) - min(r[i] for r in a) for i in range(6)) > 1e-4
    moving = {k for k, v in rec.items() if v and moves(v)}
    own = {k: v for k, v in rec.items() if k in moving}
    path = os.path.join(out, 'motion.json')
    json.dump({'fps': fps, 'seconds': end, 'parts': own, 'events': SFX, 'quiet': QUIET}, open(path, 'w'))
    print('MOTION parts', len(own), 'of', len(objs), 'events', len(SFX), 'quiet', QUIET, '->', path, flush=True)


# ---------- 2026-12-14 second batch: softer studio, see-through parts, slow motion, moving cameras ----------
def sunny_world(sc, size=6., power=1.):
    """LOOK v3 (2026-12-28, see LOOK_V3): the machine stands on a light wooden table outdoors on a sunny day. Blue sky (Nishita, like
    coaster_clack), a warm sun, a green lawn and round trees beyond the table, plus the strip lights that put bright lines on metal.
    Units follow the scene (size = the old studio size). The floor plane is the table top, so scenes and the self-repair's floor_z work
    unchanged; the lawn lies lower (a table's height), never in the same plane (two surfaces in one plane render black, Dec 24)."""
    global FLOOR_Z
    sky(sc, .32, 42, 150)
    # 2026-12-30 SKY SEEN BY THE CAMERA: at strength .32 (right for the light it gives) the sky itself came out dark grey above the
    # lawn in soap_pump's look frames (runs 52556923091, 52569077641) and in the light switch film, not blue. The camera now sees the
    # same sky 3.4x brighter; the light on the scene does not change. HT3D_SKY_CAM=off parks it.
    if os.environ.get('HT3D_SKY_CAM', 'on') != 'off':
        try:
            nt = sc.world.node_tree; bg = nt.nodes['Background']; outn = next(n for n in nt.nodes if n.type == 'OUTPUT_WORLD')
            tex = next(n for n in nt.nodes if n.type == 'TEX_SKY')
            # 2026-12-30, second step: the brighter sky texture came out pale grey-white at the horizon (look runs 52786242550,
            # 52787313234), still not blue. The camera now sees one clear sky blue instead of the texture.
            bg2 = nt.nodes.new('ShaderNodeBackground'); bg2.inputs['Strength'].default_value = 4.0   # 2026-12-31: at 1.0 the float valve film (run 52797421700) showed a dark navy sky; the film's exposure is set low for the sunlit table
            bg2.inputs['Color'].default_value = (.30, .58, 1., 1.)
            lp = nt.nodes.new('ShaderNodeLightPath'); mix = nt.nodes.new('ShaderNodeMixShader')
            nt.links.new(lp.outputs['Is Camera Ray'], mix.inputs[0]); nt.links.new(bg.outputs[0], mix.inputs[1]); nt.links.new(bg2.outputs[0], mix.inputs[2])
            nt.links.new(mix.outputs[0], outn.inputs['Surface'])
            print('SKY CHECK camera sees a clear blue sky (light stays the sky texture at .32)', flush=True)
        except Exception as e: print('SKY CHECK skipped:', str(e)[:120], flush=True)
    FLOOR_Z = float(recolor().get('floor_z') or 0.)
    TABLE = mat('floor', (.70, .40, .16), .45, coat=.3, bump=.2)   # warmer wood: the fountain pen check read saturation 10-11.7 against the line 12
    # 2026-12-29 first look check (fountain pen, run 52450601694): a 3x table showed its edge as a brown cliff with the lawn right
    # behind it, which read as a box again. The table is now 9x, so the close shots see wood and the wide shots see the garden beyond.
    bpy.ops.mesh.primitive_plane_add(size=size * 9, location=(0, 0, FLOOR_Z)); fl = bpy.context.object; fl.name = 'floor'; fl.data.materials.append(TABLE)
    low = FLOOR_Z - size * .45
    LAWN = mat('lawn', (.16, .42, .09), .9, bump=.4); LEAF = mat('leaf', (.12, .38, .08), .8, bump=.3); BARK = mat('bark', (.25, .15, .07), .9)
    bpy.ops.mesh.primitive_plane_add(size=size * 60, location=(0, 0, low)); g = bpy.context.object; g.name = 'lawn'; g.data.materials.append(LAWN)
    for i, (x, y, r) in enumerate(((-2.6, 7, 1.), (1.8, 9, 1.3), (5., 6.5, .9), (-6., 10, 1.4), (8., 11, 1.2), (-1., 13, 1.6))):
        cx, cy, rr = x * size * 1.6, y * size * 1.6, r * size * 1.4   # beyond the bigger table
        cyl('trunk%d' % i, (cx, cy, low + rr * .9), rr * .12, rr * 1.8, BARK)
        prim('ico_sphere', 'crown%d' % i, (cx, cy, low + rr * 2.3), (rr, rr, rr * 1.1), LEAF, subdivisions=2)
    out = []
    bpy.ops.object.light_add(type='SUN', rotation=(math.radians(48), 0, math.radians(150))); sun = bpy.context.object
    sun.name = 'sun'; sun.data.energy = 3.2 * power; sun.data.color = (1., .93, .82); sun.data.angle = math.radians(3); out.append(sun)
    bpy.ops.object.light_add(type='AREA', location=(-size * .8, -size * .9, size * 1.1)); k = bpy.context.object; k.name = 'key'
    k.data.energy = 500 * power * (size / 6) ** 2; k.data.size = size * .7; k.data.color = (1., .9, .78)
    k.constraints.new('TRACK_TO').target = fl; out.append(k)
    aim = bpy.data.objects.new('strip_aim', None); sc.collection.objects.link(aim); aim.location = (0, 0, FLOOR_Z + size * .22)
    for nm, x in (('strip_l', -size * .75), ('strip_r', size * .75)):
        bpy.ops.object.light_add(type='AREA', location=(x, -size * .55, size * .45)); L = bpy.context.object; L.name = nm
        L.data.shape = 'RECTANGLE'; L.data.size = size * .12; L.data.size_y = size * 1.1
        L.data.energy = 220 * power * (size / 6) ** 2; L.data.color = (1., .97, .94)
        L.constraints.new('TRACK_TO').target = aim; out.append(L)
    print('LOOK v3 sunny world: table, lawn, trees, sun, sky (size %.2f)' % size, flush=True)
    return out


def studio(sc, floor=(.16, .15, .14), back=(.05, .055, .07), key=(1., .9, .8), rim=(.55, .7, 1.), size=6., power=1.):
    """Soft product-film studio: a seamless floor and backdrop, a big soft key, a cool rim and a low fill."""
    if LOOK_V3 and not SCRIPT.get('look_v1') and not SCRIPT.get('look_v2'):
        return sunny_world(sc, size, power)
    v2 = LOOK_V2 and not SCRIPT.get('look_v1')
    if v2 and max(back) < .12:      # a near-black backdrop: give this film its own colour instead
        from ht3d_camplan import seed_of
        back = ACCENTS[seed_of(TOPIC) % len(ACCENTS)]
    if v2:
        # coloured light is what puts colour on a white or grey machine: a warm key from the front, and a rim in this
        # film's own colour from behind (first look check 2026-12-22, garage door: white door, grey wall, saturation 11)
        hi = tuple(min(1., .25 + c * 3.2) for c in back)
        key, rim, power = (1., .86, .70), hi, power * 1.25
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = ((*(min(1., .06 + c * 1.5) for c in back), 1) if v2 else (*back, 1))
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = (.7 if v2 else .6)   # .7, not 1.0: at 1.0 the pull starter check (2026-12-22) lost its shadows and read hazy
    F = mat('floor', floor, .55, coat=.15)
    # 2026-12-26: the floor can be lowered by the look job's self-repair (floor_z). Scissors was refused on Dec 24 (run
    # 51477168578: brightness 56 against 115 at +2 stops) because its table top lay in the SAME plane as this floor, and two
    # surfaces in one plane render black. Nothing here guesses: the repair measures a dead surface first (tools/ht3d_repair.py).
    global FLOOR_Z
    FLOOR_Z = float(recolor().get('floor_z') or 0.)
    if FLOOR_Z: print('RECOLOR floor lowered to z=%.4f' % FLOOR_Z, flush=True)
    bpy.ops.mesh.primitive_plane_add(size=size * 6, location=(0, 0, FLOOR_Z)); fl = bpy.context.object; fl.name = 'floor'; fl.data.materials.append(F)
    bpy.ops.mesh.primitive_plane_add(size=size * 6, location=(0, size * 1.6, size * 1.5), rotation=(math.radians(90), 0, 0))
    bk = bpy.context.object; bk.name = 'backdrop'; bk.data.materials.append(mat('backdrop', back, .8))
    out = []
    for nm, loc, e, col, sz in (('key', (-size * .8, -size * .9, size * 1.1), 900, key, size * .7),
                                ('rim', (size * .9, size * .8, size * .9), 700 * (1.7 if v2 else 1.), rim, size * .5),
                                ('fill', (size * .9, -size, size * .3), 160, (1, 1, 1), size)):
        bpy.ops.object.light_add(type='AREA', location=loc); L = bpy.context.object; L.name = nm
        L.data.energy = e * power * (size / 6) ** 2; L.data.color = col; L.data.size = sz
        c = L.constraints.new('TRACK_TO'); c.target = fl; out.append(L)
    if v2:
        # a pool of light on the backdrop, so the machine stands in front of a glow, not a flat dark wall
        bpy.ops.object.light_add(type='AREA', location=(0, size * 1.05, size * .55), rotation=(math.radians(90), 0, 0)); g = bpy.context.object
        g.name = 'glow'; g.data.energy = 1500 * power * (size / 6) ** 2; g.data.size = size * 1.6
        g.data.color = tuple(min(1., .35 + c * 2.6) for c in back); out.append(g)
        # two tall strip lights, left and right in front: they are what shows up as the bright lines on metal and glass
        aim = bpy.data.objects.new('strip_aim', None); sc.collection.objects.link(aim); aim.location = (0, 0, size * .22)
        for nm, x in (('strip_l', -size * .75), ('strip_r', size * .75)):
            bpy.ops.object.light_add(type='AREA', location=(x, -size * .55, size * .45)); L = bpy.context.object; L.name = nm
            L.data.shape = 'RECTANGLE'; L.data.size = size * .12; L.data.size_y = size * 1.1
            L.data.energy = 260 * power * (size / 6) ** 2; L.data.color = (1., .97, .94)
            L.constraints.new('TRACK_TO').target = aim; out.append(L)
    return out


def xray(name='xray', col=(.75, .85, 1.), alpha=.16, clear=True):
    """See-through shell for cutaways: you see the hidden parts move inside, and the shell still reads as a solid object."""
    # clear=True (2026-12-23, owner): an xray shell is a cover, so it is fully gone whenever the camera is in close on a part.
    m = mat(name, col, .08, coat=.6, alpha=alpha, clear=clear); m.use_backface_culling = False
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    return m


def brushed(name, col, rough=.3, aniso=.6):
    m = mat(name, col, rough, 1.); m.node_tree.nodes['Principled BSDF'].inputs['Anisotropic'].default_value = aniso; return m


def plastic(name, col, rough=.35): return mat(name, col, rough, coat=.4)


def slow(t, a, b, k=.25):
    """Machine time with a slow-motion window: between a and b the machine runs k times as fast (the key moment)."""
    return t - (1 - k) * max(0., min(t, b) - a)


def orbit(center, r, z, d0, d1, t0, t1, lens):
    c = Vector(center)
    def f(t):
        a = math.radians(d0 + (d1 - d0) * span(t, t0, t1))
        return (c + Vector((r * math.sin(a), -r * math.cos(a), z)), c, lens)
    return f


def dolly(p0, p1, look, t0, t1, lens0, lens1=None):
    P0, P1, L = Vector(p0), Vector(p1), Vector(look); lens1 = lens0 if lens1 is None else lens1
    def f(t):
        u = span(t, t0, t1); return (P0.lerp(P1, u), L, lens0 + (lens1 - lens0) * u)
    return f


def place_between(o, a, b):
    """Stretch a unit-height (z) object from point a to point b (ropes, rods, hoses)."""
    d = b - a; o.location = (a + b) / 2; o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized() if d.length > 1e-6 else Vector((0, 0, 1)))
    o.scale = (1, 1, max(d.length, 1e-3))


def tube(name, pts, r, m, fill=1.):
    """A bevelled curve through points (hoses, pipes, water in a pipe). obj.data.bevel_factor_end fills it along its length."""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 6; cu.use_fill_caps = True
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts): p.co = (*q, 1)
    o = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(o); o.data.materials.append(m)
    cu.bevel_factor_end = fill
    return o


def shake(t, amt, f=1.): return Vector((math.sin(t * 59 * f), math.sin(t * 43 * f), math.sin(t * 51 * f))) * amt


def breathe(t, d, amt=.004): return Vector((math.sin(t * .7), math.cos(t * .5), math.sin(t * .4) * .6)) * amt * d
