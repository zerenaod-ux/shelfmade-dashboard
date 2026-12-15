# Geary Town channel art: profile (Geary close-up) and banner (town with Geary + Bea). Usage: python stills.py profile|banner
import sys, os, math, json
sys.path.insert(0, '/home/claude/shelfmade-dashboard/kids_engine/scenes')
import bpy
from mathutils import Vector
import geary_common as gc
from ht3d_common import camera
which = sys.argv[-1]
tl = {'fps': 24}; json.dump(tl, open('/tmp/gt_tl.json', 'w')); os.environ['TIMELINE'] = '/tmp/gt_tl.json'
os.environ['RES'] = '1200x1200' if which == 'profile' else '2560x1440'
os.environ['SAMPLES'] = os.environ.get('SAMPLES', '48')
sc, tl = gc.setup(); gc.world(sc)
sc.render.film_transparent = True
if which != 'profile':
    gc.town()
    for o in bpy.data.objects:
        if o.name.startswith(('pond','reed','table','cake','icing')): o.hide_render = True
g = gc.Geary()
if which == 'profile':
    g.pose(1.0, Vector((0, -3.2, 0)), 0, 0, 0, 0, wave=1.15, look=0)
    for o in bpy.data.objects:   # keep the frame clean: sky + soft grass only behind Geary
        if o.name.startswith(('house', 'roof', 'door', 'win', 'flag', 'pole', 'table', 'cake', 'icing', 'lamp')): o.hide_render = True
    CAM = ((0, -6.6, 1.05), (0, -3.2, .74), 66)
else:
    b = gc.Bea()
    g.pose(1.0, Vector((-.35, -4.4, 0)), math.radians(-16), 0, 0, 0, wave=1.15)
    b.pose(1.0, Vector((3.5, -1.5, 0)), math.radians(196), 0, 0, 0)
    CAM = ((-.1, -12.8, 1.75), (-.1, -1.5, 1.05), 24)
cam, tgt = camera(sc, 11.)
cam.location = CAM[0]; tgt.location = CAM[1]; cam.data.lens = CAM[2]
if which == 'banner': cam.data.shift_x = -0.075; cam.data.shift_y = -0.01
sc.frame_set(1); sc.render.filepath = f'/home/claude/gt_brand/{which}_raw.png'
bpy.ops.render.render(write_still=True)
print('done', sc.render.filepath)
