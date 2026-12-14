"""LOOK TEST (owner 2026-12-13): can How It Ticks look like the real world in 3D instead of toy blocks?
Renders a 5-second clip in Blender (Cycles on a Modal GPU, owner's free credit): a real-looking car interior first (the big
object), then the camera flies down the door pillar into the seatbelt retractor and its secret steel ball (the micro thing).
Usage (GitHub workflow blender-look.yml): modal run motion_modal/blender_look.py --out look.mp4"""
import modal, pathlib

image = (modal.Image.debian_slim(python_version='3.11')
         .apt_install('wget', 'xz-utils', 'ffmpeg', 'libxi6', 'libxrender1', 'libxkbcommon0', 'libgl1', 'libegl1', 'libsm6', 'libxext6', 'libxxf86vm1', 'libxfixes3')
         .run_commands('mkdir -p /opt/bl && cd /opt/bl && wget -q https://download.blender.org/release/Blender4.2/blender-4.2.3-linux-x64.tar.xz '
                       '&& tar xf blender-4.2.3-linux-x64.tar.xz && rm blender-4.2.3-linux-x64.tar.xz',
                       'wget -q -O /opt/bl/studio.hdr https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/1k/studio_small_09_1k.hdr || true'))
app = modal.App('blender-look', image=image)

SCENE = r'''
import bpy, math, os, time
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = 720, 1280
sc.render.fps = 24; sc.frame_start, sc.frame_end = 1, int(os.environ.get('FRAMES', '120'))
sc.render.engine = 'CYCLES'; sc.cycles.samples = int(os.environ.get('SAMPLES', '48')); sc.cycles.use_denoising = True
prefs = bpy.context.preferences.addons['cycles'].preferences
for kind in ('OPTIX', 'CUDA'):
    try:
        prefs.compute_device_type = kind; prefs.get_devices(); [setattr(d, 'use', True) for d in prefs.devices]; sc.cycles.device = 'GPU'; print('DEVICE', kind, flush=True); break
    except Exception as e: print('no', kind, e)
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
# world light: studio HDRI if downloaded, else a soft sky colour
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree
if os.path.exists('/opt/bl/studio.hdr'):
    env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load('/opt/bl/studio.hdr')
    nt.links.new(env.outputs['Color'], nt.nodes['Background'].inputs['Color']); nt.nodes['Background'].inputs['Strength'].default_value = 1.2
else: nt.nodes['Background'].inputs['Color'].default_value = (.6, .7, .85, 1)

def mat(name, col, rough=.5, metal=0., coat=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if coat: b.inputs['Coat Weight'].default_value = coat
    return m
FABRIC = mat('fabric', (.05, .05, .06), .9); PLASTIC = mat('plastic', (.22, .22, .24), .55); PAINT = mat('paint', (.55, .03, .02), .25, 0, 1)
STEEL = mat('steel', (.8, .8, .82), .25, 1); CHROME = mat('chrome', (.95, .95, .96), .05, 1); WEB = mat('webbing', (.04, .04, .05), .75)
BRASS = mat('brass', (.85, .55, .2), .3, 1); RED = mat('lever', (.8, .15, .05), .35); DASH = mat('dash', (.08, .08, .09), .6); GLASS = mat('glass', (.8, .9, 1), 0)
GLASS.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value = 1

def box(name, loc, size, m, bevel=.03, sub=2):
    bpy.ops.mesh.primitive_cube_add(location=loc); o = bpy.context.object; o.name = name; o.scale = (size[0]/2, size[1]/2, size[2]/2)
    bpy.ops.object.transform_apply(scale=True)
    b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 4
    if sub: s = o.modifiers.new('s', 'SUBSURF'); s.levels = s.render_levels = 1
    o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o
def cyl(name, loc, r, depth, m, rot=(math.pi/2, 0, 0), verts=64):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts); o = bpy.context.object; o.name = name
    o.data.materials.append(m); bpy.ops.object.shade_smooth(); b = o.modifiers.new('b', 'BEVEL'); b.width = min(r, depth) * .08; b.segments = 3; return o

# THE BIG OBJECT: car cabin (floor, door sill, B-pillar, front seat with headrest, rear bench, dashboard, wheel, window)
box('floor', (0, 0, -.05), (3.2, 1.8, .1), DASH, .02, 0)
box('sill', (0, -.95, .15), (3.2, .15, .35), PAINT, .04)
box('pillar', (-.1, -.92, .95), (.16, .12, 1.6), PLASTIC, .04)
box('roof', (0, 0, 1.78), (3.2, 1.8, .08), PLASTIC, .02, 0)
box('seat', (.35, -.2, .35), (.6, .62, .22), FABRIC, .08); box('back', (.06, -.2, .85), (.16, .6, .85), FABRIC, .08)
box('headrest', (.07, -.2, 1.42), (.14, .34, .22), FABRIC, .06)
box('rear', (-.9, 0, .35), (.6, 1.6, .22), FABRIC, .08); box('rearback', (-1.18, 0, .8), (.14, 1.6, .75), FABRIC, .08)
box('dash', (1.35, 0, .85), (.5, 1.8, .35), DASH, .1)
bpy.ops.mesh.primitive_torus_add(location=(1.05, -.2, 1.0), rotation=(0, math.pi/2 - .4, 0), major_radius=.18, minor_radius=.025); o = bpy.context.object; o.data.materials.append(DASH)
box('window', (.5, -1.0, 1.3), (1.6, .02, .8), GLASS, .01, 0)
# seatbelt: webbing from the D-ring high on the pillar, across the chest line, down to the buckle
def strap(name, a, b, wdt=.05, th=.006):
    a, b = Vector(a), Vector(b); d = b - a; o = box(name, (a + b) / 2, (wdt, th, d.length), WEB, .002, 0)
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized()); return o
box('dring', (-.08, -.85, 1.48), (.06, .04, .1), STEEL, .01, 0)
strap('belt_pillar', (-.08, -.84, .52), (-.08, -.86, 1.45)); strap('belt_chest', (-.06, -.8, 1.45), (.25, .05, .55)); box('buckle', (.27, .1, .5), (.06, .1, .08), STEEL, .01, 0)
# THE MICRO THING: retractor at the foot of the pillar, opened up: spool with wound webbing, ratchet wheel, lever, steel ball in a cup
RX = (-.1, -.80, .45)  # on the pillar's inner face, above the sill, facing the cabin
box('housing', (RX[0], RX[1] - .02, RX[2]), (.16, .02, .2), STEEL, .005, 0)
cyl('webroll', (RX[0], RX[1] + .02, RX[2] + .03), .045, .055, WEB)
gear = cyl('ratchet', (RX[0], RX[1] + .055, RX[2] + .03), .052, .008, BRASS, verts=96)
for k in range(16):
    a = k * 2 * math.pi / 16; t = box('tooth%d' % k, (RX[0] + .056 * math.cos(a), RX[1] + .055, RX[2] + .03 + .056 * math.sin(a)), (.012, .008, .012), BRASS, .001, 0); t.rotation_euler = (0, -a, 0); t.parent = gear
cup = cyl('cup', (RX[0] - .03, RX[1] + .05, RX[2] - .055), .02, .01, STEEL, rot=(0, 0, 0))
ball = bpy.ops.mesh.primitive_uv_sphere_add(radius=.011, location=(RX[0] - .03, RX[1] + .05, RX[2] - .042), segments=48, ring_count=24); ball = bpy.context.object; ball.data.materials.append(CHROME); bpy.ops.object.shade_smooth()
lever = box('lever', (RX[0] - .01, RX[1] + .06, RX[2] - .028), (.05, .006, .008), RED, .002, 0)
# motion: the spool turns as the belt pulls out; near the end the ball rolls forward and the lever tips up into the teeth
gear.rotation_mode = 'XYZ'; N = sc.frame_end
for f, r, bx, lv in ((1, 0, 0, 0), (int(N * .6), 2.5, 0, 0), (int(N * .8), 3.0, .012, .5), (N, 3.0, .012, .5)):
    gear.rotation_euler = (0, r, 0); gear.keyframe_insert('rotation_euler', frame=f)
    ball.location.x = RX[0] - .03 + bx; ball.keyframe_insert('location', frame=f)
    lever.rotation_euler = (0, -lv, 0); lever.keyframe_insert('rotation_euler', frame=f)
# camera: big object first (the whole cabin), then a smooth fly-in to the secret ball
bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam; cam.data.lens = 28
cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 2.8
tgt = bpy.data.objects.new('target', None); sc.collection.objects.link(tgt)
tc = cam.constraints.new('TRACK_TO'); tc.target = tgt; cam.data.dof.focus_object = tgt
for f, pos, look, lens in ((1, (-.35, .85, 1.35), (.3, -.5, .8), 22), (int(N * .45), (-.35, -.25, .85), (-.1, -.8, .5), 32),
                            (N, (RX[0] - .01, RX[1] + .24, RX[2] - .01), (RX[0] - .03, RX[1] + .05, RX[2] - .035), 60)):
    cam.location = pos; cam.keyframe_insert('location', frame=f); tgt.location = look; tgt.keyframe_insert('location', frame=f); cam.data.lens = lens; cam.data.keyframe_insert('lens', frame=f)
for o in (cam, tgt):
    if o.animation_data and o.animation_data.action:
        for fc in o.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = 'BEZIER'
bpy.ops.object.light_add(type='AREA', location=(1.5, -2.5, 2.2)); L = bpy.context.object; L.data.energy = 400; L.data.size = 2; L.rotation_euler = (1.0, 0, .5)
# inside light: soft roof lamp for the cabin, and a small key light on the retractor for the close-up
bpy.ops.object.light_add(type='AREA', location=(0, -.2, 1.7)); L2 = bpy.context.object; L2.data.energy = 120; L2.data.size = 1.2
bpy.ops.object.light_add(type='AREA', location=(RX[0] + .1, RX[1] + .3, RX[2] + .15)); L3 = bpy.context.object; L3.data.energy = 6; L3.data.size = .15
tc3 = L3.constraints.new('TRACK_TO'); tc3.target = ball
sc.render.filepath = '/tmp/frames/f_'; sc.render.image_settings.file_format = 'PNG'
t = time.time(); bpy.ops.render.render(animation=True); print('RENDER_SECONDS', round(time.time() - t, 1), 'FRAMES', N, flush=True)
'''

@app.function(gpu='L4', timeout=1800)
def render(frames: int = 120, samples: int = 48) -> bytes:
    import os, subprocess, time
    pathlib.Path('/tmp/scene.py').write_text(SCENE); t = time.time()
    r = subprocess.run(['/opt/bl/blender-4.2.3-linux-x64/blender', '-b', '-P', '/tmp/scene.py'], capture_output=True, text=True,
                       env={**os.environ, 'FRAMES': str(frames), 'SAMPLES': str(samples)})
    print('\n'.join(l for l in (r.stdout + r.stderr).splitlines() if 'DEVICE' in l or 'RENDER_SECONDS' in l or 'Error' in l)[-3000:])
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-framerate', '24', '-i', '/tmp/frames/f_%04d.png', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '/tmp/look.mp4'], check=True)
    print('GPU job seconds:', int(time.time() - t)); return pathlib.Path('/tmp/look.mp4').read_bytes()

@app.local_entrypoint()
def main(out: str = 'look.mp4', frames: int = 120, samples: int = 48):
    pathlib.Path(out).write_bytes(render.remote(frames, samples)); print('saved', out)
