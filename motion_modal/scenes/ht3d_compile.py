"""How It Ticks 3D: scenes from ready parts, the BUILD half (2026-12-27). Runs inside Blender.

A compiled film's scene file is three lines: `from ht3d_compile import film; film()`. The picture comes from
`<topic>.scene.json` (what the parts are, what each beat shows; the language is the docstring of ht3d_parts.py) and from
the same kit the hand-written scenes use (ht3d_build, ht3d_common), so LOOK v2, the camera plan, CLEAR CLOSE-UPS, the
gates and the self-repair all work unchanged. Never fix a picture by hand in the three-line file: fix the scene
description, and when the dry run did not catch the fault, add the check to ht3d_parts.check in the same change.
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_build import *  # noqa: F401,F403
import ht3d_common, ht3d_parts as P

ROT = {'x': (0, math.radians(90), 0), 'y': (math.radians(90), 0, 0), 'z': (0, 0, 0)}


def material(name, m):
    k = m.get('kind', 'mat'); col = tuple(m['col'])
    if k == 'brushed': return brushed(name, col, m.get('rough', .25))
    if k == 'plastic': return plastic(name, col, m.get('rough', .35))
    if k == 'xray': return xray(name, col, m.get('alpha', .16))
    if k == 'glow': return mat(name, col, .3, emit=m.get('emit', 3.), alpha=m.get('alpha', 1.))
    return mat(name, col, m.get('rough', .5), m.get('metal', 0.), coat=m.get('coat', 0.), bump=m.get('bump', 0.))


def build_part(p, m):
    k = p['kind']; at = tuple(p.get('at', (0, 0, 0))); ax = p.get('axis', 'z')
    if k == 'box': return box(p['name'], at, p['size'], m, p.get('bevel', min(p['size']) * .12), 0)
    if k == 'cyl': return cyl(p['name'], at, p['r'], p['len'], m, ROT[ax], bevel=p.get('bevel', 0.))
    if k == 'ball':
        o = ball(p['name'], m, 48, p['r']); o.location = at; return o
    if k == 'coil':
        o = coil(p['name'], p['r'], p['len'], p['turns'], p['wire'], m, ax); o.location = at; return o
    if k == 'tube': return tube(p['name'], [tuple(q) for q in p['pts']], p['r'], m)
    if k == 'gear':
        g, spin = gear(p['name'], at, p['r'], p['teeth'], p['th'], m, ax); return g
    raise ValueError(k)


def film():
    # setup() FIRST: it is what reads the topic and the script (ht3d_common.TOPIC is '' before it). The first Blender run
    # (look-only 52185708419, 2026-12-27) asked for the scene file before setup() and looked for '.scene.json'.
    sc, TL = setup(); at = timeline_at(TL); END = TL['seconds']
    topic = ht3d_common.TOPIC; scene = P.load(topic); script = ht3d_common.SCRIPT
    st = scene.get('studio', {})
    studio(sc, floor=tuple(st.get('floor', (.3, .3, .3))), back=tuple(st.get('back', (.2, .3, .5))), size=st.get('size', .6), power=st.get('power', 1.1))
    mats = {n: material(n, m) for n, m in scene['materials'].items()}
    groups = {g['name']: g for g in scene.get('groups', [])}
    world = {}; objs = {}

    def pivot(name):
        """The empty a group or a moved part hangs on; made once, parent first, placed at its world point."""
        if name in objs: return objs[name]
        if name in groups: g = groups[name]; loc = tuple(g['at']); par = g.get('in')
        else: p = next(q for q in scene['parts'] if q['name'] == name); loc = tuple(p.get('at', (0, 0, 0))); par = p.get('in')
        parent = pivot(par) if par else None
        rel = P.sub(loc, world[par]) if par else loc
        e = empty(name + '_pivot', rel, parent); e.rotation_mode = 'XYZ'
        world[name] = loc; objs[name] = e; return e

    names = P.movers(scene)
    for n in names: pivot(n)
    for p in scene['parts']:
        o = build_part(p, mats[p['mat']])
        holder = p['name'] if p['name'] in objs else p.get('in')
        if holder:
            wl = tuple(o.location); o.parent = objs[holder]; o.matrix_parent_inverse = Matrix(); o.location = P.sub(wl, world[holder])
    rest = {n: tuple(objs[n].location) for n in names}

    cam, tgt = film_camera(sc, 9.)
    ORDER = list(scene['order'])
    shots, report, problems = P.plan(scene, script, topic)
    print('SCENE FROM PARTS: %d parts, %d groups, %d beats' % (len(scene['parts']), len(groups), len(ORDER)), flush=True)
    for line in report: print('  SHOT ' + line, flush=True)
    for line in problems: print('  SCENE PROBLEM: ' + line, flush=True)
    SHOTS = {b: shot(at, b, shots[b][0], shots[b][1], shots[b][2], shots[b][3]) for b in ORDER}
    PLAN = beat_plan(at, ORDER, END)

    def update(t):
        s = P.state(scene, at, t)
        for n in names:
            v = s[n]; o = objs[n]
            o.location = P.add(rest[n], v['off']); o.rotation_euler = tuple(math.radians(d) for d in v['rot'])
            seen = v['seen'] * (pop(t, v['pop']) if v['pop'] is not None else 1.)
            show(o, seen, tuple(v['scale']))
        move_cam(cam, tgt, PLAN, SHOTS, t)

    render(sc, TL, update)
