"""How It Ticks 3D, build-from-zero kit (2026-12-16): shared helpers for the build-style films (the style the owner picked
on the vacuum film: realistic shiny studio look, no people or hands, one set, parts pop in as the story builds them, two
funny fails, a camera shot per beat, no subtitles, a loop ending). A film module = its objects + update(t) + one SHOTS dict
keyed by beat name. Every value is a function of time, so any frame range renders on its own."""
import os
import math
import ht3d_common                 # 2026-12-22: read TOPIC and SCRIPT where setup() put them (a star import copies them too early)
import ht3d_camplan as camplan     # 2026-12-22: the camera plan's numbers, kept apart so they can be tested without Blender
from ht3d_common import *  # noqa: F401,F403


def pop(t, t0, d=.4):
    """0 before t0, then a springy 0 -> 1 (ease-out-back) over d seconds."""
    # 2026-12-22: a part that pops in during the film's first second is already arriving on frame 1. Before this the
    # differential opened on an empty floor for its first frames (look check 51054098222), against the rule
    # "motion from frame 1, a big real object first".
    if LOOK_V2 and t0 < .8: t0 = min(t0, -.15)
    if t < t0: return 0.
    u = min((t - t0) / d, 1.); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (u - 1) ** 3 + c1 * (u - 1) ** 2


def show(o, s, base=(1, 1, 1)):
    o.hide_render = s <= 1e-3
    o.scale = tuple(max(s, 1e-3) * b for b in base)


def rnd(i, k=0):
    s = math.sin(i * 12.9898 + k * 78.233) * 43758.5453; return s - math.floor(s)


def empty(name, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e); e.location = loc
    if parent: e.parent = parent; e.matrix_parent_inverse = Matrix()
    return e


def group(name, loc, objs, parent=None):
    """An empty at loc holding objs (built in world space, unrotated parents only): pop or move the whole part at once."""
    g = empty(name, loc, parent)
    for o in objs:
        o.location = Vector(o.location) - Vector(loc); o.parent = g; o.matrix_parent_inverse = Matrix()
    return g


def adopt(o, parent, loc=None):
    o.parent = parent; o.matrix_parent_inverse = Matrix()
    if loc is not None: o.location = loc
    return o


def gear(name, loc, r, teeth, th, m, axis='y', tooth=None):
    """A spur gear as an empty (spin it about its local z). axis: which world axis the gear's shaft points along."""
    rot = {'x': (0, math.radians(90), 0), 'y': (math.radians(90), 0, 0), 'z': (0, 0, 0)}[axis]
    g = empty(name, loc); g.rotation_mode = 'XYZ'; g.rotation_euler = rot
    spin = empty(name + '_spin', (0, 0, 0), g)
    adopt(cyl(name + '_disc', (0, 0, 0), r * .86, th, m, verts=64, bevel=th * .15), spin)
    adopt(cyl(name + '_hub', (0, 0, 0), r * .22, th * 1.4, m, verts=32), spin)
    tw = tooth or (2 * math.pi * r / teeth * .5)
    for k in range(teeth):
        a = 2 * math.pi * k / teeth
        t = box(name + '_tooth%d' % k, (r * .93 * math.cos(a), r * .93 * math.sin(a), 0), (r * .16, tw, th), m, th * .1, 0, rot=(0, 0, a))
        adopt(t, spin, (r * .93 * math.cos(a), r * .93 * math.sin(a), 0))
    return g, spin


def coil(name, r, length, turns, wire, m, axis='z'):
    """A coil spring along local +z from 0 to length (scale z to squash it). Returns the curve object."""
    pts = []
    n = int(turns * 24)
    for i in range(n + 1):
        a = 2 * math.pi * turns * i / n; pts.append((r * math.cos(a), r * math.sin(a), length * i / n))
    o = tube(name, pts, wire, m)
    if axis == 'x': o.rotation_euler = (0, math.radians(90), 0)
    if axis == 'y': o.rotation_euler = (math.radians(-90), 0, 0)
    return o


def poly(pts):
    pts = [Vector(p) for p in pts]; L = [0.]
    for a, b in zip(pts, pts[1:]): L.append(L[-1] + (b - a).length)
    return pts, L


def along(path, u):
    pts, L = path; s = max(0., min(1., u)) * L[-1]
    for i in range(len(pts) - 1):
        if s <= L[i + 1] or i == len(pts) - 2:
            k = (s - L[i]) / max(L[i + 1] - L[i], 1e-9); return pts[i].lerp(pts[i + 1], min(k, 1.)), (pts[i + 1] - pts[i]).normalized()


def dots(name, n, m, r=1., segs=10):
    return [ball('%s%d' % (name, i), m, segs, r) for i in range(n)]


def stream(objs, t, path, rate, size, on=1., spread=.0, k=30):
    """Air, water or ink particles flowing along a path; on (0..1) fades the whole stream."""
    for i, o in enumerate(objs):
        if on < .03: show(o, 0); continue
        u = (t * rate + rnd(i, k)) % 1.
        p, d = along(path, u)
        o.location = p + Vector(((rnd(i, k + 1) - .5) * spread, (rnd(i, k + 2) - .5) * spread, (rnd(i, k + 3) - .5) * spread))
        o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d.to_track_quat('X', 'Z')
        f = ss(u / .08) * ss((1 - u) / .12) * on
        show(o, f, size)


def angle(t, f, step=48):
    """Integral of an angular speed function f(t) (rad/s) from 0 to t: smooth spin that speeds up and slows down."""
    n = int(t * step); return sum(f(i / step) for i in range(n)) / step + f(t) * (t - n / step)


def wobble(t, t0, dur=1.2, amt=.06, f=9.):
    """A short shake after a fail (decays to 0)."""
    if t < t0 or t > t0 + dur: return 0.
    e = t - t0; return amt * math.sin(e * f * 2 * math.pi) * (1 - e / dur)


_CAM = {}; _CHECKED = False


def film_camera(sc, fstop=6.):
    return camera(sc, fstop)


def beat_plan(at, order, end):
    """Camera plan: one shot per beat (named like the beat), hard cut at each beat start, the last beat holds to the end."""
    plan = []
    for b in order:
        plan += [(at(b, 0), b), (at(b, 1), b)]
    plan.append((end + 1, order[-1]))
    # 2026-12-22: remember the beats for the camera plan (cam_v2) and pick this film's key beat and visual idea.
    # Key beat = the beat that names the part (the script's keyword beat), else the middle beat.
    try:
        kw = [k.get('beat') for k in (ht3d_common.SCRIPT.get('keywords') or []) if k.get('beat') in order]
        key = order.index(kw[0]) if kw else len(order) // 2
        idea = os.environ.get('VISUAL_IDEA') or ht3d_common.SCRIPT.get('visual_idea') or None
        _CAM.update(at=at, order=list(order), end=end, key=key, idea=idea, seed=camplan.seed_of(ht3d_common.TOPIC))
        if idea == 'slow_motion':
            ht3d_common.TIME_WARP = lambda t, a=at(order[key], 0), b=at(order[key], 1): camplan.warp(t, a, b, 'slow_motion')
        print('CAMERA PLAN v2: key beat %s, visual idea %s, seed %d' % (order[key], idea, _CAM['seed']), flush=True)
    except Exception as e:
        print('CAMERA PLAN v2 not set (old camera is used):', e, flush=True); _CAM.clear()
    # 2026-12-17. Print the beat and sub-shot table into the render log. The timeline only exists inside the
    # render, so checking a specific cut meant guessing which frame numbers to render - and I guessed wrong,
    # spending two CPU renders on a window that straddled a beat boundary instead of a sub-shot one. With this
    # table in the log, the exact frame either side of any cut is readable instead of guessable.
    fps = 24
    print(f"BEAT TABLE (fps {fps}, {CUTS_PER_BEAT} cuts per beat, film {end:.2f}s):", flush=True)
    for b in order:
        t0, t1 = at(b, 0), at(b, 1)
        subs = [t0 + (t1 - t0) * (i / CUTS_PER_BEAT) for i in range(CUTS_PER_BEAT)]
        print(f"  {b:12s} {t0:6.2f}-{t1:5.2f}s  frames {int(t0*fps):4d}-{int(t1*fps):4d}  "
              f"sub-shot cuts at frames {[int(x*fps) for x in subs]}", flush=True)
    return plan


def _beat_of(t):
    """(beat number, how far through the beat, shot number in the beat, how far through that shot) at time t."""
    at, order, end = _CAM['at'], _CAM['order'], _CAM['end']
    bi = len(order) - 1
    for i, b in enumerate(order):
        if t < at(b, 1): bi = i; break
    t0 = at(order[bi], 0); t1 = at(order[bi], 1)
    u = max(0., min(1., (t - t0) / max(t1 - t0, 1e-6)))
    si = min(int(u * CUTS_PER_BEAT), CUTS_PER_BEAT - 1)
    return bi, u, si, u * CUTS_PER_BEAT - si


def cam_v2(plan, shots, t):
    """The scene's own shot, then the 2026-12-22 camera plan on top (ht3d_camplan.py): a real push-in and pull-back
    on the key beat, a pull-back to the whole machine at the end, and this film's visual idea."""
    pos, look, lens = plan_camera(plan, shots, t)
    if not (LOOK_V2 and _CAM): return pos, look, lens, None
    bi, u, si, v = _beat_of(t)
    f = camplan.factors(bi, len(_CAM['order']), si, CUTS_PER_BEAT, v, u, _CAM['key'], _CAM['idea'], _CAM['seed'])
    d = pos - look; D = d.length
    if f['top']:                                   # look straight down on the machine, then tilt back to the shot
        d = d.lerp(Vector((0, -.12 * D, D)), f['top'])
    if f['orbit']: d = Matrix.Rotation(math.radians(f['orbit']), 3, 'Z') @ d
    d = d * f['dist']
    if f['side']:                                  # slide sideways along the part
        right = d.cross(Vector((0, 0, 1)))
        if right.length > 1e-6: d = d + right.normalized() * (f['side'] * d.length)
    if look.z + d.z < .02: d.z = .02 - look.z      # never under the floor
    return look + d, look, lens * f['lens'], f['fstop']


def move_cam(cam, tgt, plan, shots, t):
    global _CHECKED
    if LOOK_V2 and _CAM and not _CHECKED:          # once per render: say what the camera will do, for the gate and the log
        _CHECKED = True
        try:
            end = _CAM['end']; n = max(2, int(end * 8)); size = []
            for k in range(n + 1):
                tt = end * k / n; p, l, ln, _ = cam_v2(plan, shots, tt); size.append((tt, ln / max((p - l).length, 1e-6), _beat_of(tt)))
            kb = _CAM['key']; lb = len(_CAM['order']) - 1
            ks = [z for tt, z, b in size if b[0] == kb and b[2] == 1] or [1.]
            ls = [z for tt, z, b in size if b[0] == lb and b[2] == CUTS_PER_BEAT - 1] or [1.]
            print('CAMERA CHECK idea=%s key_beat=%s push_in=x%.2f pull_back=x%.2f widest_to_closest=x%.2f' % (
                _CAM['idea'], _CAM['order'][kb], max(ks) / min(ks), max(ls) / min(ls), max(z for _, z, _b in size) / min(z for _, z, _b in size)), flush=True)
        except Exception as e:
            print('CAMERA CHECK not computed:', e, flush=True)
    pos, look, lens, fstop = cam_v2(plan, shots, t)
    d = (pos - look).length; cam.location = pos + breathe(t, d); tgt.location = look; cam.data.lens = lens
    # CLEAR CLOSE-UPS (owner 2026-12-23 6:44 AM CT): when the camera is in on a part, every see-through cover is fully gone.
    if ht3d_common.SEE_THROUGH and os.environ.get('HT3D_CLEAR_CLOSEUPS', '1') != '0':
        try:
            if 'widest' not in _CAM:
                end = _CAM.get('end') or 0; n = max(2, int(end * 8)); zs = []
                for k in range(n + 1):
                    p_, l_, ln_, _f = cam_v2(plan, shots, end * k / n); zs.append(ln_ / max((p_ - l_).length, 1e-6))
                _CAM['widest'] = min(zs)
                print('CLEAR CHECK covers=%d (%s) gone from zoom x%.2f of the widest shot' % (
                    len(ht3d_common.SEE_THROUGH), ','.join(sorted({x[2] for x in ht3d_common.SEE_THROUGH})), camplan.CLEAR_FULL), flush=True)
            left = camplan.clear_factor(lens / max(d, 1e-6), _CAM['widest'])
            for inp, a0, _n in ht3d_common.SEE_THROUGH: inp.default_value = a0 * left
        except Exception as e:
            print('CLEAR CHECK not applied:', e, flush=True)
    if fstop:
        if 'fstop0' not in _CAM: _CAM['fstop0'] = cam.data.dof.aperture_fstop
        cam.data.dof.aperture_fstop = fstop
    elif 'fstop0' in _CAM: cam.data.dof.aperture_fstop = _CAM['fstop0']


# 2026-12-17. Overridable so the old and new pacing can be rendered from the same commit and compared
# frame by frame. Default stays 3. CUTS_PER_BEAT=1 reproduces the original one-dolly-per-beat film.
CUTS_PER_BEAT = max(1, int(os.environ.get('CUTS_PER_BEAT', '3')))   # measurements: studio-private/shelfmade-dashboard/docs/HT3D-PACING.md


def shot(at, b, p0, p1, look, lens0, lens1=None, cuts=CUTS_PER_BEAT):
    """The beat, cut into `cuts` shots instead of one slow drift.

    2026-12-17. Measured against a reference Short the owner sent (YouTube guSDI7_dIGc, a 47 s ratchet
    explainer): that film makes about 24 camera moves in 47 s, one every 1.9 s, and alternates a wide
    context shot with a macro push on the part being named. Our films had ONE slow dolly per beat: at a
    median of 8 beats over ~45 s that is one move every 5.6 s, three times slower. That is the "speed"
    difference, and it is the whole of it - the scripts and the 3D were already close.

    Each beat is now cut into three: wide, macro push, wide. Every sub-shot travels its own slice of the
    original dolly path, and the gap between slices is what makes the cut hard instead of a drift.
    8 beats x 3 = 24 shots, which is the reference's rate. No scene file needs changing.
    """
    t0, t1 = at(b, 0), at(b, 1)
    P0, P1, L = Vector(p0), Vector(p1), Vector(look)
    lens1 = lens0 if lens1 is None else lens1

    def f(t):
        u = span(t, t0, t1)
        i = min(int(u * cuts), cuts - 1)          # which sub-shot we are in
        v = u * cuts - i                          # how far through it
        a, c = (i + .15) / cuts, (i + .85) / cuts  # its slice of the path; the .15 gap IS the cut
        w = a + (c - a) * v
        pos, lens = P0.lerp(P1, w), lens0 + (lens1 - lens0) * w
        if i % 2:                                  # the middle shot pushes in on the part being named
            pos, lens = L.lerp(pos, .72), lens * 1.25
        return pos, L, lens
    return f
