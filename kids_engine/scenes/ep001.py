"""Geary Town ep001: Geary and the Five Balloons (count to five). Runs inside Blender (bpy), driven by timeline.json."""
import bpy  # noqa: F401  (also lets the scene run as a plain Python module with pip bpy)
import math, os, sys
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geary_common as G  # noqa: E402
from geary_common import ss, span  # noqa: E402

sc, tl = G.setup()
G.world(sc); G.town()
B = {b['action']: b for b in tl['beats']}
def T(a, f=0.): b = B[a]; return b['start'] + (b['end'] - b['start']) * f
def VE(a): return B[a]['voice_end']

gear = G.Geary(); bea = G.Bea()
cam, tgt = G.camera(sc, fstop=11.)

# ---- where things are (meters; the park is in the middle, the road runs along x at y = -3)
BEA_STOP = Vector((-0.5, -3.0)); G0 = Vector((-3.5, -2.3)); G1 = Vector((-3.4, -2.2))
TREE, HOUSE, LAMP, FLOW, POND = Vector((-5.4, 1.6)), Vector((-2.5, 5.9)), Vector((4.6, 3.4)), Vector((8.0, -0.5)), Vector((2.6, -5.4))
SPOT = [Vector((-5.75, 1.45, 2.85)), Vector((-2.5, 7.55, 3.45)), Vector((5.5, 4.2, 3.95)), Vector((9.15, -0.25, 1.05)), Vector((1.9, -6.35, 1.45))]
COLS = [(.95, .12, .12), (.15, .4, .95), (1., .82, .1), (.2, .75, .25), (1., .45, .05)]
SLOT = [Vector((-.45, .25, 2.05)), Vector((.45, .25, 2.1)), Vector((0, .55, 2.4)), Vector((-.35, -.1, 2.5)), Vector((.35, -.1, 2.45))]
GET = ['b1_get', 'b2_get', 'b3_get', 'b4_get', 'b5_get']

gpath = G.Path2([(0, G0), (T('go', .1), G0), (T('go', 1), TREE), (T('go2', .1), TREE), (T('go2', 1), HOUSE), (T('go3', .1), HOUSE),
                 (T('go3', 1), LAMP), (T('go4', .1), LAMP), (T('go4', 1), FLOW), (T('b5', .05), FLOW), (T('b5', .95), POND),
                 (T('back', .05), POND), (T('back', .3), Vector((2.6, -1.3))), (T('back', .7), Vector((-3.0, -1.3))), (T('back', .95), G1), (tl['seconds'] + 1, G1)])
bpath = G.Path2([(0, Vector((22, -3.0))), (T('bea_arrive', .05), Vector((22, -3.0))), (T('bea_arrive', .85), BEA_STOP), (tl['seconds'] + 1, BEA_STOP)])

balloons, strings = [], []
for i, c in enumerate(COLS):
    b, s = G.balloon(f'balloon{i}', c); balloons.append(b); strings.append(s)
NUMS = []
for i in range(5):
    n = G.text3d(f'num{i + 1}', str(i + 1), G.toy(f'numm{i}', COLS[i], .3, .5), size=1.05, depth=.16); n.scale = (0, 0, 0); NUMS.append(n)
BIG5 = G.text3d('big5', '5', G.toy('big5m', G.ORANGE, .3, .6), size=1.6, depth=.2); BIG5.scale = (0, 0, 0)
CONF = []
for k in range(70):
    o = G.box(f'conf{k}', (0, 0, -5), (.12, .04, .12), G.toy(f'cf{k % 6}', [G.ORANGE, G.SKY, G.SUN, G.GRASS, (1, .5, .7), (.7, .5, 1)][k % 6], .4), .01, 0)
    CONF.append(o)


def roof_slot(i, t):
    p = bpath.at(t)[0]; sway = .12 * math.sin(t * 1.7 + i)
    return Vector((p.x - .5 + i * .25, p.y + (i % 2 - .5) * .4, 3.0 + .25 * (i % 3))) + Vector((sway, 0, .05 * math.sin(t * 2 + i)))


def balloon_pos(i, t, gp):
    """Bea's roof -> blown to its spot by the wind -> picked up by Geary -> follows Geary -> back on Bea's roof for the count."""
    w0, w1 = T('wind', .08 + i * .04), T('wind', .7 + i * .05)
    home = roof_slot(i, t)
    if t < w0: return home
    spot = SPOT[i] + Vector((.05 * math.sin(t * 1.3 + i), 0, .06 * math.sin(t * 1.9 + i)))
    if t < w1:
        u = ss((t - w0) / (w1 - w0)); a = roof_slot(i, w0); p = a.lerp(spot, u); p.z += 4.0 * math.sin(math.pi * u); return p
    g0, g1 = T(GET[i], .02), T(GET[i], .02) + 1.2
    follow = Vector((gp.x, gp.y, 0)) + SLOT[i] + Vector((.06 * math.sin(t * 1.6 + i), .05 * math.cos(t * 1.3 + i), .05 * math.sin(t * 2.1 + i)))
    if t < g0: return spot
    if t < g1: return spot.lerp(follow, ss((t - g0) / (g1 - g0)))
    c0, c1 = T('count_all', .0), T('count_all', .0) + 1.5
    if t < c0: return follow
    if t < c1: return follow.lerp(home, ss((t - c0) / (c1 - c0)))
    p = home.copy()
    if t > T('party'): p.z += .25 * abs(math.sin((t - T('party')) * 3.2 + i * .7))
    return p


def string_anchor(i, t, gp):
    g0 = T(GET[i], .02) + .3; c1 = T('count_all', .0) + 1.2; w0 = T('wind', .08 + i * .04)
    if t < w0 or t >= c1: p = bpath.at(t)[0]; return Vector((p.x - .3 + i * .15, p.y, 1.8))
    if t < g0: return None   # loose string while it flies or hangs in the tree
    return Vector((gp.x, gp.y, .85))


def num_pop(t, a, b, size=1.):
    if t < a or t > b: return 0.
    up = ss((t - a) / .35); down = 1 - ss((t - (b - .3)) / .3)
    return size * min(up, down) * (1 + .25 * math.sin(math.pi * min(1, (t - a) / .35)))


def count_times():
    b = B['count_all']; v0 = b['start'] + (b['voice_end'] - b['start']) * .38; v1 = b['voice_end']
    return [v0 + (v1 - v0) * k / 5 for k in range(5)]


CT = count_times()


def facing(pos, target, default):
    d = target - pos; return math.atan2(d.y, d.x) if d.length > 1e-3 else default


def update(t):
    gp, gdist = gpath.at(t); bp, bdist = bpath.at(t)
    camp, look, lens = shot(t, gp, bp)
    # Geary: faces where he rolls; when still he looks at the camera (questions to the viewer) or at Bea when she talks
    if gpath.moving(t): yaw = gpath.heading(t, 0) + math.pi / 2
    else:
        party = T('party') < t < T('bye')   # 2026-12-14: in the party Geary dances facing the viewers, not Bea
        target = Vector((bp.x - 1.6, bp.y)) if near_bea(t) and speaker(t) == 'bea' and not party else Vector((camp.x, camp.y))
        yaw = facing(gp, target, 0) + math.pi / 2
    wave = 0.
    for a in ('hello', 'bye'):
        if B[a]['start'] <= t < B[a]['end']: wave = .5 + .5 * math.sin((t - B[a]['start']) * 9)
    hop = spin = 0.
    if T('party') < t < T('bye'): k = t - T('party'); hop = .18 * abs(math.sin(k * 3.2)); spin = 2 * math.pi * ss(((k % 4) - 1) / 1.2) if (k % 4) > 1 else 0
    for a in GET:
        if B[a]['start'] <= t < B[a]['start'] + .6: hop = max(hop, .25 * math.sin(math.pi * (t - B[a]['start']) / .6))
    gear.pose(t, gp, yaw, gdist / .3, G.mouth_at(tl, 'geary', t), G.blink_at(t, 1), wave, hop, spin)
    byaw = math.pi if t > T('bea_arrive', .2) else math.pi
    bhop = .12 * abs(math.sin((t - T('party')) * 3.2 + 1)) if t > T('party') else 0.
    bea.pose(t, bp, byaw, bdist, G.mouth_at(tl, 'bea', t), G.blink_at(t, 4), bhop)
    for i, (b, s) in enumerate(zip(balloons, strings)):
        p = balloon_pos(i, t, gp); b.location = p; b.rotation_euler = (.12 * math.sin(t * 1.4 + i), .1 * math.cos(t * 1.1 + i), 0)
        a = string_anchor(i, t, gp); knot = p + Vector((0, 0, -.47))
        if a is None: a = knot + Vector((.05 * math.sin(t * 3 + i), 0, -1.1))
        G.place_between(s, a, knot)
    # numbers: each pickup pops its number; the count pops 1..5 over the balloons; lesson1 shows a big 5
    for i, n in enumerate(NUMS):
        s1 = num_pop(t, T(GET[i], .05), T(GET[i], .05) + 2.4)
        s2 = num_pop(t, CT[i], T('ans3', 1.0))
        if s1:
            n.location = Vector((gp.x, gp.y, 0)) + SLOT[i] + Vector((0, -.6, .8))
        elif s2:
            n.location = Vector((bp.x - 2.9 + i * 1.05, bp.y - 1.3, 3.75 + .1 * math.sin(t * 3 + i)))   # a row over Bea, easy to read
        sz = max(s1, s2); n.scale = (sz, sz, sz)
        n.rotation_euler = (math.radians(90), 0, math.atan2(camp.y - n.location.y, camp.x - n.location.x) + math.pi / 2)
    s5 = num_pop(t, T('lesson1', .1), T('lesson1', 1.0), 1.)
    BIG5.location = Vector((bp.x, bp.y, 4.6)); BIG5.scale = (s5, s5, s5)
    BIG5.rotation_euler = (math.radians(90), 0, math.atan2(camp.y - BIG5.location.y, camp.x - BIG5.location.x) + math.pi / 2)
    c0 = T('ans3', .05)
    for k, o in enumerate(CONF):
        if t < c0: o.location = (0, 0, -5); continue
        u = t - c0; ang = k * 2.39996; r = 1.0 + (k % 9) * .55
        fall = 6.5 + (k % 5) * .6 - u * (1.1 + (k % 3) * .25)
        o.location = (bp.x - 1.8 + r * math.cos(ang) + .3 * math.sin(u * 2 + k), bp.y + r * math.sin(ang) * .8, max(.03, fall))
        o.rotation_euler = (u * (2 + k % 4), u * (3 + k % 3), k)
    cam.location = camp; tgt.location = look; cam.data.lens = lens


def speaker(t):
    for b in tl['beats']:
        if b['start'] <= t < b['end']: return b['speaker']
    return ''


def near_bea(t): return (gpath.at(t)[0] - G1).length < 1.0 and t > T('bea_arrive', .7)


def beat(t):
    if t < tl['beats'][0]['start']: return tl['beats'][0]   # 2026-12-14: frame 1 is the start of the opening glide, not the goodbye shot
    for b in tl['beats']:
        if b['start'] <= t < b['end']: return b
    return tl['beats'][-1]


def shot(t, gp, bp):
    b = beat(t); a = b['action']; u = max(0., (t - b['start']) / max(b['end'] - b['start'], 1e-6))
    g = Vector((gp.x, gp.y, 0)); bea_face = Vector((bp.x - 1.75, bp.y, 1.0))
    def close(push=.15, side=1.):
        c = g + Vector((.9 * side, -3.2, 1.15)); c = c.lerp(g + Vector((.7 * side, -2.6, 1.05)), push * u * 4)
        return c, g + Vector((0, 0, .85)), 42
    if a == 'open':
        # 2026-12-14: hook in the first seconds: start on the town, already low, and glide in to Geary waving hello
        return Vector((-1.0, -13.5, 3.2)).lerp(G0.to_3d() + Vector((.9, -3.6, 1.2)), ss(u)), Vector((-2.0, 0.5, 1.6)).lerp(G0.to_3d() + Vector((0, 0, .85)), ss(u)), 30
    if a in ('hello', 'hello2', 'help', 'help2', 'ask1', 'ans1', 'ask2', 'bye'): return close()
    if a == 'bea_arrive':
        return Vector((-7.5, -10.5, 2.4)), Vector((bp.x, bp.y, 1.0)).lerp(Vector((-1.5, -2.8, 1.0)), .3), 30
    if a in ('bea_hi', 'bea_party', 'bea_need', 'fly', 'thanks', 'mid'):
        c = Vector((-6.4, -6.2, 1.7)); return c.lerp(Vector((-5.6, -5.4, 1.55)), ss(u) * .5), bea_face, 38
    if a == 'lesson1': return Vector((-6.0, -10.5, 2.8)), Vector((-1.2, -2.8, 2.4)), 30
    if a == 'wind': return Vector((-1, -15.5, 3.6)).lerp(Vector((0, -17, 6.2)), ss(u)), Vector((-1, 0, 2.0)).lerp(Vector((0, 4, 3.4)), ss(u)), 24
    if a in ('go', 'go2', 'go3', 'go4', 'b5', 'back'):
        h = gpath.heading(t, 0); side = Vector((math.cos(h + 1.9), math.sin(h + 1.9), 0)) * 4.2
        return g + side + Vector((0, -1.6, 2.0)), g + Vector((0, 0, .8)), 30
    if a in ('b1', 'b2', 'b3', 'b4'):
        i = int(a[1]) - 1; s = SPOT[i]
        return g + Vector((1.6, -4.4, 1.5)), (g + Vector((0, 0, 1))).lerp(s, ss(min(1, u * 2))), 34
    if a in GET: return g + Vector((1.5, -4.6, 1.6)), g + Vector((0, 0, 1.2)), 32
    if a == 'look': return g + Vector((-2.5, -5.5, 2.4)), g + Vector((-2, -3, 1)), 28
    if a in ('count_all', 'ask3', 'ans3'): return Vector((-6.6, -8.8, 2.6)), Vector((-1.8, -2.7, 2.2)), 32
    if a == 'party':
        # 2026-12-14 fix: the old orbit swung behind Bea and hid Geary; now it stays in front, slowly gliding left to right
        ang = math.radians(-122 + 28 * u); c = Vector((-2.0, -2.6, 0))
        return c + Vector((7.6 * math.cos(ang), 7.6 * math.sin(ang), 2.3)), c + Vector((0.2, 0, 1.15)), 30
    return close()


G.render(sc, tl, update)
