"""Idea D2 'render only what moves', MEASUREMENT ONLY (2026-12-20). Run inside Blender's Python (bpy) on a stage look
check scene with the camera held still: renders N frames the normal way, then the same N frames as one background frame
plus the moving parts alone over a transparent film (static parts hidden from the camera but still lighting and
reflecting), composites them, and prints the time of both and the pixel difference. D2 is enabled only if the result
looks identical on the real renderer; this script only measures.
Env: STAGE (workshop|kitchen|garage), N (frames), SCALE, SAMPLES, OUT."""
import os, sys, time, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'motion_modal', 'scenes'))
import json
os.environ.setdefault('TIMELINE', '/tmp/d2_tl.json'); json.dump({'seconds': 4, 'fps': 24, 'beats': []}, open(os.environ['TIMELINE'], 'w'))
import bpy
from ht3d_common import setup, mat, cyl, ball, prim, camera
from ht3d_stages import stage
from mathutils import Vector
import numpy as np

sc, TL = setup(); S = stage(sc, os.environ.get('STAGE', 'workshop'))
BRASS = mat('d2_brass', (.85, .62, .22), .25, 1.); CHROME = mat('d2_chrome', (.9, .9, .92), .08, 1.)
static_before = set(o.name for o in bpy.data.objects)
cyl('d2_base', (0, 0, 1), 9, 2, BRASS, verts=64); cyl('d2_post', (0, 0, 7), .8, 10, BRASS, verts=24)
o = ball('d2_ball', CHROME, 64, 5.5); o.location = (0, 0, 17)
ring = prim('torus', 'd2_ring', (0, 0, 17), (1, 1, 1), BRASS, major_radius=8.5, minor_radius=.5)
moving = {'d2_ring'}
cam, tgt = camera(sc, 9.); p, l, lens = S['shots']['low']; cam.location = Vector(p); tgt.location = Vector(l); cam.data.lens = lens
N = int(os.environ.get('N', '8')); out = os.environ.get('OUT', '/tmp/d2'); os.makedirs(out, exist_ok=True)

def frames(tag):
    for f in range(N):
        ring.rotation_euler = (math.radians(70), 0, f * .25); sc.frame_set(f + 1)
        sc.render.filepath = os.path.join(out, '%s_%02d.png' % (tag, f)); bpy.ops.render.render(write_still=True)

t0 = time.time(); frames('full'); t_full = time.time() - t0
# pass 1: the background once, without the moving part
t0 = time.time()
ring.hide_render = True; sc.render.filepath = os.path.join(out, 'bg.png'); bpy.ops.render.render(write_still=True); ring.hide_render = False
# pass 2: only the moving part, everything else invisible to the camera but still in the light
for ob in bpy.data.objects:
    if ob.type == 'MESH' and ob.name not in moving: ob.visible_camera = False
sc.render.film_transparent = True
frames('mov'); t_split = time.time() - t0

def load(p):
    im = bpy.data.images.load(p); a = np.array(im.pixels[:], dtype=np.float32).reshape(im.size[1], im.size[0], 4); bpy.data.images.remove(im); return a
bg = load(os.path.join(out, 'bg.png')); diffs = []
for f in range(N):
    full = load(os.path.join(out, 'full_%02d.png' % f)); mv = load(os.path.join(out, 'mov_%02d.png' % f))
    comp = mv[..., :3] * mv[..., 3:4] + bg[..., :3] * (1 - mv[..., 3:4])
    diffs.append(float(np.abs(comp - full[..., :3]).mean() * 255)); worst = float(np.abs(comp - full[..., :3]).max() * 255)
print('D2_RESULT frames %d  normal %.1f s  split %.1f s  saved %.0f%%  mean pixel difference %.2f of 255 (worst pixel %.0f)'
      % (N, t_full, t_split, 100 * (1 - t_split / t_full), sum(diffs) / N, worst), flush=True)
