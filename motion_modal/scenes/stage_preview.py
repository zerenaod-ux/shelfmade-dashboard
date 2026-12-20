"""Look check for the STAGE LIBRARY (ht3d_stages.py, idea D1, 2026-12-20). Not a film for posting: it builds one stage
with a shiny stand-in machine (a polished steel ball on a brass stand with a turning ring) on the hero spot and walks the
stage's three camera shots, so the real renderer (Blender 4.2 on the runners) can measure the stage's brightness and the
vision check can confirm no person is in it. Started by stage_workshop.py, stage_kitchen.py, stage_garage.py."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_common import *  # noqa: F401,F403
from ht3d_stages import stage
from mathutils import Vector


def run(name):
    sc, TL = setup(); END = TL['seconds']
    S = stage(sc, name); hx, hy, hz = S['hero']
    BRASS = mat('pv_brass', (.85, .62, .22), .25, 1.); CHROME = mat('pv_chrome', (.9, .9, .92), .08, 1.)
    cyl('pv_base', (hx, hy, hz + 1), 9, 2, BRASS, verts=64, bevel=.4)
    cyl('pv_post', (hx, hy, hz + 7), .8, 10, BRASS, verts=24)
    o = ball('pv_ball', CHROME, 64, 5.5); o.location = (hx, hy, hz + 17)
    ring = prim('torus', 'pv_ring', (hx, hy, hz + 17), (1, 1, 1), BRASS, major_radius=8.5, minor_radius=.5)
    cam, tgt = camera(sc, 9.)
    sh = S['shots']; names = ['wide', 'low', 'close']
    def update(t):
        ring.rotation_euler = (math.radians(70), 0, t * 1.4)
        k = min(int(t / END * 3), 2); p, l, lens = sh[names[k]]
        u = (t / END * 3) - k; p = Vector(p) + Vector((6 * u, 0, 0))
        cam.location = p; tgt.location = Vector(l); cam.data.lens = lens
    render(sc, TL, update)
