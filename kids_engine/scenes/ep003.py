"""Geary Town ep003: Bea's Shape Stops (shapes). Runs inside Blender (bpy), driven by timeline.json.
Research 2026-12-15 (docs/KIDS-CHANNEL-PLAN.md section 19): the main character is on screen in frame 1 and names the lesson
in the first line; the best friend arrives within 5 seconds; one short chant repeats before every reveal; the viewer is
asked to draw each shape in the air (call and response + a gesture); a kind twist at the end (a heart for a friend).
Story: Bea has a new bus route; every stop has a shape sign hidden behind a "?". Geary rides on her roof rack. At each stop
the chant asks "What shape is found?", the "?" turns into the shape (circle, square, triangle, star) with its name above,
then a glowing dot draws the shape so kids can trace it with a finger. Last stop: a heart, from Geary to Bea. Recap,
question, party, goodbye. Camera rule (ep002 lessons): nothing between the camera and a face, no extreme close-ups."""
import bpy  # noqa: F401
import math, os, sys
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geary_common as G  # noqa: E402
from geary_common import ss  # noqa: E402

sc, tl = G.setup()
G.world(sc); G.town()
# look check 2026-12-15: the two front trees stood between the camera and Bea at the far stops
for n in ('trk2', 'lf2', 'trk3', 'lf3'): bpy.data.objects[n].hide_render = True
# GPU review: Bea drove in over the grass from the left; the road (and its walk) now go on past the town's left edge
_rm = bpy.data.objects['road'].data.materials[0]; _lm = bpy.data.objects['dash0'].data.materials[0]; _wm = bpy.data.objects['walk'].data.materials[0]
G.box('road_w', (-40, -3, .01), (40, 2.6, .04), _rm, .01, 0); G.box('walk_w', (-40, -1.45, .04), (40, .5, .08), _wm, .02, 0)
for _x in range(-57, -19, 3): G.box(f'dashw{_x}', (_x, -3, .035), (1.3, .14, .02), _lm, .01, 0)
# GPU review 2026-12-15: the party orbit showed the road ending on the right; it goes on past that edge as well
G.box('road_e', (40, -3, .01), (40, 2.6, .04), _rm, .01, 0); G.box('walk_e', (40, -1.45, .04), (40, .5, .08), _wm, .02, 0)
for _x in range(21, 60, 3): G.box(f'dashe{_x}', (_x, -3, .035), (1.3, .14, .02), _lm, .01, 0)
B = {b['action']: b for b in tl['beats']}
def T(a, f=0.): b = B[a]; return b['start'] + (b['end'] - b['start']) * f

gear = G.Geary(); bea = G.Bea()
cam, tgt = G.camera(sc, fstop=11.)

ROAD_Y = -3.0; SIGN_Y = -1.0; BOARD_Z = 3.25
SX = [-6.0, 0.0, 6.0, 12.0, 17.5]   # circle, square, triangle, star, heart
NAMES = ['CIRCLE', 'SQUARE', 'TRIANGLE', 'STAR', 'HEART']
COLS = [(.95, .2, .2), (.15, .42, .95), (.2, .72, .3), G.SUN, (1., .3, .55)]
STOP0 = -13.0; G_GROUND = Vector((-10.1, -1.75))


def outline(i, n=64):
    """Closed outline of shape i in the sign plane (x across, z up), about 1.1 m wide, centred on 0."""
    pts = []
    for k in range(n):
        u = k / n
        if i == 0: a = 2 * math.pi * u; pts.append((.55 * math.cos(a), .55 * math.sin(a)))
        elif i == 1:
            s = .5; e = (u * 4) % 1; side = int(u * 4)
            c = [(-s, -s), (s, -s), (s, s), (-s, s), (-s, -s)]; a, b = c[side], c[side + 1]
            pts.append((a[0] + (b[0] - a[0]) * e, a[1] + (b[1] - a[1]) * e))
        elif i == 2:
            c = [(-.6, -.45), (.6, -.45), (0, .6), (-.6, -.45)]; side = int(u * 3); e = (u * 3) % 1; a, b = c[side], c[side + 1]
            pts.append((a[0] + (b[0] - a[0]) * e, a[1] + (b[1] - a[1]) * e))
        elif i == 3:
            star = [((.62 if j % 2 == 0 else .26) * math.cos(math.pi / 2 + j * math.pi / 5), (.62 if j % 2 == 0 else .26) * math.sin(math.pi / 2 + j * math.pi / 5)) for j in range(11)]
            side = int(u * 10); e = (u * 10) % 1; a, b = star[side], star[side + 1]
            pts.append((a[0] + (b[0] - a[0]) * e, a[1] + (b[1] - a[1]) * e - .04))
        else:
            a = 2 * math.pi * u
            x = 16 * math.sin(a) ** 3; z = 13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)
            pts.append((x * .036, z * .036 + .08))
    return pts


def plaque(name, pts, depth, m):
    """A flat shape (front faces the camera, -y) from a 2D outline, with soft bevelled edges."""
    n = len(pts); verts = [(x, -depth / 2, z) for x, z in pts] + [(x, depth / 2, z) for x, z in pts]
    faces = [list(range(n))[::-1], list(range(n, 2 * n))] + [[k, (k + 1) % n, n + (k + 1) % n, n + k] for k in range(n)]
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update(); me.materials.append(m)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    b = o.modifiers.new('b', 'BEVEL'); b.width = .03; b.segments = 3
    return o


# ---- the five shape signs on the walk: a pole, a white round board, a "?" cover, the shape, its name above
WHITE = G.toy('signwhite', (.97, .97, 1.), .35, .4); POLE = G.toy('signpole', G.NAVY, .4)
SHAPES, QS, WORDS, BOARDS = [], [], [], []
for i, x in enumerate(SX):
    G.cyl(f'spole{i}', (x, SIGN_Y + .08, 1.3), .07, 2.6, POLE)
    bd = G.cyl(f'sboard{i}', (x, SIGN_Y, BOARD_Z), .88, .1, WHITE, (math.radians(90), 0, 0)); BOARDS.append(bd)
    rim = G.prim('torus', f'srim{i}', (x, SIGN_Y, BOARD_Z), (1, 1, 1), G.toy(f'srimm{i}', COLS[i], .35, .5), (math.radians(90), 0, 0), 0, 0,
                 major_radius=.88, minor_radius=.05)
    s = plaque(f'shape{i}', outline(i), .12, G.mat(f'shapem{i}', COLS[i], .25, coat=.8, emit=.12))
    s.location = (x, SIGN_Y - .1, BOARD_Z); s.scale = (0, 0, 0); SHAPES.append(s)
    q = G.text3d(f'q{i}', '?', G.toy(f'qm{i}', G.NAVY, .35, .4), size=1.25, depth=.08); q.location = (x, SIGN_Y - .1, BOARD_Z - .05); QS.append(q)
    w = G.text3d(f'w{i}', NAMES[i], G.toy(f'wm{i}', COLS[i], .3, .6), size=.62, depth=.12); w.scale = (0, 0, 0); WORDS.append(w)
# the glowing tracing dot and its trail (kids draw the shape in the air with it)
DOTM = G.mat('dotm', (1, .95, .6), .2, emit=4.); TRAILM = G.mat('trailm', (1, .85, .4), .3, emit=1.6)
DOT = G.ball('dot', DOTM); DOT.scale = (.09, .09, .09); DOT.location = (0, 0, -5)
TRAIL = []
for k in range(48):
    o = G.ball(f'trail{k}', TRAILM, 16); o.scale = (.06, .06, .06); o.location = (0, 0, -5); TRAIL.append(o)
CONF = []
for k in range(70):
    o = G.box(f'conf{k}', (0, 0, -5), (.12, .04, .12), G.toy(f'cf{k % 6}', [G.ORANGE, G.SKY, G.SUN, G.GRASS, (1, .5, .7), (.7, .5, 1)][k % 6], .4), .01, 0)
    CONF.append(o)

STOP = {'chant%d' % (i + 1): i for i in range(4)}
for i in range(4):
    for a in ('drive', 'chant', 'ans', 'draw'): STOP[f'{a}{i + 1}'] = i
for a in ('twist', 'heart', 'draw5', 'love', 'ask_end', 'bye'): STOP[a] = 4
REVEAL = [T(f'ans{i + 1}', 0) for i in range(4)] + [T('heart', 0)]
DRAW = ['draw1', 'draw2', 'draw3', 'draw4', 'draw5']

# Bea: drives in from the left, stops at the start, then from stop to stop (her face, at +x, ends just past each sign)
keys = [(0, Vector((-30, ROAD_Y))), (T('bea_arrive', .02), Vector((-30, ROAD_Y))), (T('bea_arrive', .8), Vector((STOP0, ROAD_Y))),
        (T('song', .9), Vector((STOP0, ROAD_Y)))]
prev = STOP0
for i, d in enumerate(['drive1', 'drive2', 'drive3', 'drive4', 'twist']):
    c = SX[i] - 2.4   # Bea stops just before the sign, so the sign stands clear, ahead of her face
    keys += [(T(d, .12 if d != 'twist' else .35), Vector((prev, ROAD_Y))), (T(d, .88), Vector((c, ROAD_Y)))]; prev = c
keys.append((tl['seconds'] + 1, Vector((prev, ROAD_Y))))
bpath = G.Path2(keys)


def geary_pos(t, bp):
    """On the walk at first; hops up onto Bea's roof rack during 'yes'; then rides at the back of the roof."""
    roof = Vector((bp.x - .95, bp.y, 1.81))
    a, b = T('yes', .15), T('yes', .7)
    if t <= a: return Vector((G_GROUND.x, G_GROUND.y, 0)), False
    if t >= b: return roof, True
    u = ss((t - a) / (b - a)); p = Vector((G_GROUND.x, G_GROUND.y, 0)).lerp(roof, u); p.z += 1.3 * math.sin(math.pi * u)
    return p, False


def pop(t, a, b, size=1.):
    if t < a or t > b: return 0.
    up = ss((t - a) / .35); down = 1 - ss((t - (b - .3)) / .3)
    return size * min(up, down) * (1 + .25 * math.sin(math.pi * min(1, (t - a) / .35)))


def beat(t):
    if t < tl['beats'][0]['start']: return tl['beats'][0]
    for b in tl['beats']:
        if b['start'] <= t < b['end']: return b
    return tl['beats'][-1]


def face_cam(o, camp): o.rotation_euler = (math.radians(90), 0, math.atan2(camp.y - o.location.y, camp.x - o.location.x) + math.pi / 2)


def update(t):
    bp, bdist = bpath.at(t)
    gp3, on_roof = geary_pos(t, bp)
    camp, look, lens = shot(t, gp3, bp)
    # GPU review 2026-12-15: at a stop the last stop's sign stood right behind Geary's head (same line of sight from any
    # street-side camera); in those shots it is left out of the picture, everywhere else all signs show
    near = min(range(len(SX)), key=lambda i: abs(SX[i] + 4.25 - camp.x)) if abs(camp.z - 1.25) < .01 else -1
    for i in range(len(SX)):
        off = near > 0 and i == near - 1
        for n in (f'spole{i}', f'sboard{i}', f'srim{i}', f'shape{i}', f'q{i}', f'w{i}'):
            ob = bpy.data.objects.get(n)
            if ob: ob.hide_render = off
    party = T('party') < t < T('bye')
    # Geary: faces the camera (or Bea when she talks and he is on the ground)
    d = Vector((camp.x, camp.y)) - Vector((gp3.x, gp3.y))
    # (look check: turning to Bea showed the back of his head, so he keeps his face to the viewer)
    yaw = math.atan2(d.y, d.x) + math.pi / 2
    wave = 0.
    for a in ('open', 'bye'):
        if B[a]['start'] <= t < B[a]['end']: wave = .5 + .5 * math.sin((t - B[a]['start']) * 9)
    for a in DRAW:   # Geary "draws" in the air with his arm while the dot traces
        if T(a, .12) <= t < T(a, .9): wave = max(wave, .55 + .35 * math.sin((t - T(a)) * 6))
    hop = spin = 0.
    if party:
        k = t - T('party'); hop = .14 * abs(math.sin(k * 3.2))   # no spin: a full turn showed the back of his head
    for a in ['ans1', 'ans2', 'ans3', 'ans4', 'heart']:
        if B[a]['start'] <= t < B[a]['start'] + .6: hop = max(hop, .2 * math.sin(math.pi * (t - B[a]['start']) / .6))
    rolling = (not on_roof and t < T('yes', .15)) and False
    gear.pose(t, Vector((gp3.x, gp3.y)), yaw, bdist / .3 if on_roof else 0., G.mouth_at(tl, 'geary', t), G.blink_at(t, 1), wave, hop, spin)
    gear.root.location.z += gp3.z
    # Bea: drives +x (front at +x), little happy hops
    bhop = .1 * abs(math.sin((t - T('party')) * 3.2 + 1)) if party else 0.
    for a in ['ans1', 'ans2', 'ans3', 'ans4', 'love']:
        if B[a]['start'] <= t < B[a]['start'] + .7: bhop = max(bhop, .14 * math.sin(math.pi * (t - B[a]['start']) / .7))
    bea.pose(t, bp, 0., bdist, G.mouth_at(tl, 'bea', t), G.blink_at(t, 4), bhop)
    if on_roof: gear.root.location.z += bhop
    # signs: the "?" until the reveal, then the shape pops in and stays; the name pops above during ans + draw
    for i in range(5):
        r = ss((t - REVEAL[i]) / .35)
        bump = 1 + .25 * math.sin(math.pi * min(1, max(0, t - REVEAL[i]) / .35))
        rc = T('recap', .08 + i * .15)   # recap: each shape bumps as it is named
        if rc <= t < rc + .5: bump += .3 * math.sin(math.pi * (t - rc) / .5)
        s = r * bump; SHAPES[i].scale = (s + 1e-4, 1, s + 1e-4)
        QS[i].scale = ((1 - r) + 1e-4,) * 3
        end = T(DRAW[i], 1.)
        w = pop(t, REVEAL[i], end)
        WORDS[i].scale = (w, w, w); WORDS[i].location = Vector((SX[i], SIGN_Y - .15, BOARD_Z + 1.2 + .06 * math.sin(t * 3 + i))); face_cam(WORDS[i], camp)
    # tracing dot: goes round the shape twice during its draw beat, leaving a glowing trail
    DOT.location = (0, 0, -5)
    for o in TRAIL: o.location = (0, 0, -5)
    for i, a in enumerate(DRAW):
        a0, a1 = T(a, .15), T(a, .9)
        if a0 <= t < a1 + .4:
            u = min(1., (t - a0) / (a1 - a0)) * 2; pts = outline(i, 48)
            lap = u % 1 if u < 2 else 1.; k = min(47, int(lap * 48))
            px, pz = pts[k]; DOT.location = (SX[i] + px, SIGN_Y - .3, BOARD_Z + pz)
            DOT.scale = (.09 * (1 + .2 * math.sin(t * 12)),) * 3
            n = 48 if u >= 1 else k
            for j in range(n): TRAIL[j].location = (SX[i] + pts[j][0], SIGN_Y - .26, BOARD_Z + pts[j][1])
    c0 = T('party', 0)
    for k, o in enumerate(CONF):
        if t < c0 or t > T('bye', .5): o.location = (0, 0, -5); continue
        u = t - c0; ang = k * 2.39996; rr = 1.0 + (k % 9) * .55
        o.location = (bp.x + rr * math.cos(ang), bp.y + rr * math.sin(ang) * .8, max(.03, 6.5 + (k % 5) * .6 - u * (1.1 + (k % 3) * .25)))
        o.rotation_euler = (u * (2 + k % 4), u * (3 + k % 3), k)
    cam.location = camp; tgt.location = look; cam.data.lens = lens


def stop_shot(i, u, push=0.):
    """Sign, Bea's face and Geary on her roof, all in one picture, camera low on the street side (nothing in between)."""
    x = SX[i]
    # GPU review 2026-12-15: from 2.2 m the last stop's sign sat right behind Geary's head; a low (toddler-eye) camera puts
    # the far sign below him in the picture, so his outline stays clear
    c = Vector((x + 4.5, -8.6, 1.25)).lerp(Vector((x + 4.0, -7.9, 1.25)), ss(u) * push)
    return c, Vector((x - 1.3, -2.3, 2.75)), 31


def shot(t, gp3, bp):
    b = beat(t); a = b['action']; u = max(0., (t - b['start']) / max(b['end'] - b['start'], 1e-6))
    g = Vector((gp3.x, gp3.y, gp3.z))
    if a == 'open':   # frame 1: Geary, close and friendly, a "?" sign behind him hints at the game
        return g + Vector((.9, -3.2, 1.2)), g + Vector((0, 0, .9)), 40
    if a == 'bea_arrive':
        # GPU review 2026-12-15: the old shot had Geary cut off at the edge and Bea tiny; keep Geary in frame, Bea drives in to him
        return Vector((-4.2, -9.4, 1.9)), Vector((max(bp.x + 1.7, -13.0), -2.4, 1.1)).lerp(Vector((-10.6, -2.2, 1.1)), .6), 30
    if a in ('bea_hi', 'route', 'hopup', 'yes', 'song'):   # two-shot from in front of Bea: her face and Geary side by side
        return Vector((-6.0, -8.2, 2.0)), Vector((-10.9, -2.4, 1.25 + (.5 if a in ('yes', 'song') else 0))), 38
    if a.startswith('drive') or a in ('song2', 'twist'):   # tracking ahead of Bea, her face toward the camera
        return Vector((bp.x + 6.8, -8.6, 2.2)), Vector((bp.x + .9, -2.6, 1.6)), 32
    if a in STOP: return stop_shot(STOP[a], u, .5 if a.startswith('chant') else 0.)
    if a == 'recap':   # wide: all five signs in a row
        return Vector((5.8, -18.5, 1.9)), Vector((5.8, -1.0, 2.1)), 25
    if a == 'party':
        # GPU review 2026-12-15: the old orbit filmed Bea's back; this one stays on her face side (+x)
        ang = math.radians(-75 + 30 * u); c = Vector((bp.x + .3, -2.6, 0))
        return c + Vector((8.6 * math.cos(ang), 8.6 * math.sin(ang), 2.6)), c + Vector((0, 0, 1.6)), 30
    return stop_shot(4, u)


G.render(sc, tl, update)
