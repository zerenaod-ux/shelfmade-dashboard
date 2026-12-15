"""Geary Town ep002: Bea's Muddy Day (colors). Runs inside Blender (bpy), driven by timeline.json.
Research 2026-12-15 (docs/KIDS-CHANNEL-PLAN.md section 18): the car wash that changes a vehicle's color is a proven
toddler format; a short repeated chant ("Splish, splash, what color now?") gives kids something to join in on.
Bea comes muddy (brown with mud spots) -> brushes scrub the mud off (she is yellow again) -> each button Geary presses
sprays a color and Bea turns red, blue, yellow, green (the color word pops up in that color) -> the rainbow button
paints four rainbow stripes on her sides -> party -> goodbye."""
import bpy  # noqa: F401
import math, os, sys
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geary_common as G  # noqa: E402
from geary_common import ss  # noqa: E402

sc, tl = G.setup()
G.world(sc); G.town()
B = {b['action']: b for b in tl['beats']}
def T(a, f=0.): b = B[a]; return b['start'] + (b['end'] - b['start']) * f

gear = G.Geary(); bea = G.Bea()
cam, tgt = G.camera(sc, fstop=11.)

# ---- layout: the car wash arch stands over the road (y = -3) at x = 0; the button panel is on the walk, left of it
WASH = Vector((0.0, -3.0)); PANEL = Vector((-3.3, -0.75)); G_AT = Vector((-3.3, -1.55)); G0 = Vector((-5.5, -1.6))
BEA_IN = Vector((0.15, -3.0)); BEA_WAIT = Vector((4.6, -3.0))
RED, BLUE, YEL, GRN = (.95, .12, .12), (.12, .38, .95), G.SUN, (.18, .72, .22)
MUD = (.24, .14, .07)
COLS = [RED, BLUE, YEL, GRN]; NAMES = ['RED', 'BLUE', 'YELLOW', 'GREEN']
PRESS = ['press1', 'press2', 'press3', 'press4']; CHANT = ['chant1', 'chant2', 'chant3', 'chant4']; ANS = ['ans1', 'ans2', 'ans3', 'ans4']

# car wash arch: two posts, a top beam with nozzles, two round brushes, a sign with a water drop
WHITE = G.toy('washwhite', (.95, .96, 1.), .35, .4); BLUEM = G.toy('washblue', G.SKY, .35, .4)
# 2026-12-15 look check: a front post hid Bea from the camera, so the arch is a gantry with one post at the back
G.box('washpost1', (WASH.x, WASH.y + 1.75, 1.75), (.45, .3, 3.5), WHITE, .08, 1)
G.box('washbeam', (WASH.x, WASH.y + .1, 3.6), (.6, 3.7, .45), BLUEM, .1, 1)
DROP = G.ball('washdrop', G.mat('dropm', G.SKY, .2, coat=.8)); DROP.location = (WASH.x - .32, WASH.y, 4.25); DROP.scale = (.32, .32, .42)
NOZ = [Vector((WASH.x - .1, WASH.y + y, 3.33)) for y in (-1.2, -.6, 0, .6, 1.2)]
for k, p in enumerate(NOZ): G.cyl(f'noz{k}', tuple(p), .07, .14, G.toy('nozm', G.NAVY, .4))
BRUSH = []
for s in (-1, 1):
    b = G.cyl(f'brush{s}', (WASH.x + .2, WASH.y + s * 1.25, 1.55), .42, 2.6, G.toy(f'brushm{s}', (1., .45, .7) if s < 0 else (.55, .45, 1.), .8, 0), verts=24)
    BRUSH.append(b)
# button panel: a stand with five big round buttons facing the camera (-y)
G.box('panelpost', (PANEL.x, PANEL.y, .55), (.18, .18, 1.1), WHITE, .04, 0)
G.box('panelbox', (PANEL.x, PANEL.y, 1.3), (1.9, .3, .7), G.toy('panelm', G.NAVY, .4), .08, 1)
BTN = []
for i, c in enumerate(COLS + [(1, 1, 1)]):
    m = G.mat(f'btn{i}', c, .25, coat=.8, emit=.15)
    b = G.ball(f'btn{i}', m); b.scale = (.15, .09, .15); b.location = (PANEL.x - .72 + i * .36, PANEL.y - .17, 1.3); BTN.append(b)
RBTN = BTN[4]; RBTN.scale = (0, 0, 0)   # the rainbow button appears at "twist"
RB_STRIPES = []   # little stripes on the rainbow button itself
for j, c in enumerate(COLS):
    s = G.box(f'rbs{j}', (0, 0, 0), (.06, .02, .2), G.mat(f'rbsm{j}', c, .3, emit=.2), .01, 0); RB_STRIPES.append(s)

# mud spots stuck on Bea (children of Bea's root so they ride along)
MUDM = G.toy('mudspot', MUD, .9, 0); SPOTS = []
for k in range(16):
    s = G.ball(f'mud{k}', MUDM); side = 1 if k % 2 else -1
    s.location = (-1.4 + (k // 2) * .38, side * .72, .55 + .5 * ((k * 7) % 5) / 5); s.scale = (.16, .04, .12)
    G.parent_keep(s, bea.root); SPOTS.append(s)
# rainbow stripes painted on Bea's sides
STRIPES = []
for j, c in enumerate(COLS):
    for side in (-1, 1):
        s = G.box(f'stripe{j}{side}', (0, side * .715, 1.04 - j * .1), (3.0, .02, .09), G.mat(f'stripem{j}', c, .3, coat=.5), .01, 0)
        G.parent_keep(s, bea.root); s.scale = (0, 1, 1); STRIPES.append((j, s))
# color words (3D text in their own color) and the spray drops
WORDS = []
for i, (n, c) in enumerate(zip(NAMES, COLS)):
    w = G.text3d(f'word{i}', n, G.toy(f'wordm{i}', c, .3, .6), size=.95, depth=.16); w.scale = (0, 0, 0); WORDS.append(w)
RAINBOW_W = G.text3d('wordr', 'RAINBOW!', G.toy('wordrm', G.ORANGE, .3, .6), size=.9, depth=.16); RAINBOW_W.scale = (0, 0, 0)
DROPM = [G.mat(f'spraym{i}', c, .15, coat=.8, emit=.25) for i, c in enumerate(COLS + [(.75, .9, 1.)])]
SPRAY = []
for k in range(60):
    d = G.ball(f'spray{k}', DROPM[0]); d.scale = (.07, .07, .09); d.location = (0, 0, -5); SPRAY.append(d)
CONF = []
for k in range(70):
    o = G.box(f'conf{k}', (0, 0, -5), (.12, .04, .12), G.toy(f'cf{k % 6}', [G.ORANGE, G.SKY, G.SUN, G.GRASS, (1, .5, .7), (.7, .5, 1)][k % 6], .4), .01, 0)
    CONF.append(o)
BEA_MAT = bpy.data.materials['bea'].node_tree.nodes['Principled BSDF'].inputs['Base Color']

gpath = G.Path2([(0, G0), (T('help2', .2), G0), (T('help2', .95), G_AT), (tl['seconds'] + 1, G_AT)])
bpath = G.Path2([(0, Vector((22, -3.0))), (T('bea_arrive', .05), Vector((22, -3.0))), (T('bea_arrive', .85), BEA_WAIT),
                 (T('go', .1), BEA_WAIT), (T('go', .8), BEA_IN), (T('thanks', .5), BEA_IN), (T('ask_end', .9), Vector((-1.5, -3.0))),
                 (tl['seconds'] + 1, Vector((-1.5, -3.0)))])


def mix(a, b, u): return tuple(x + (y - x) * u for x, y in zip(a, b))


def spray_window():
    """(start, end, color index) of every spray: the brushes, each color, the rainbow."""
    w = [(T('brush', .05), T('brush', .9), 4)]
    for i, c in enumerate(CHANT): w.append((T(c, .0), T(c, .75), i))
    w.append((T('rainbow', .0), T('rainbow', .8), 4))
    return w


SW = spray_window()


def bea_color(t):
    """Brown mud -> yellow after the scrub -> each color as its spray ends -> yellow under the rainbow stripes."""
    col = MUD
    col = mix(col, YEL, span01(t, T('brush', .3), T('brush', .9)))
    for i, c in enumerate(CHANT):
        col = mix(col, COLS[i], span01(t, T(c, .25), T(c, .75)))
    col = mix(col, YEL, span01(t, T('rainbow', .1), T('rainbow', .5)))
    return col


def span01(t, a, b): return ss((t - a) / max(b - a, 1e-6))


def pop(t, a, b, size=1.):
    if t < a or t > b: return 0.
    up = ss((t - a) / .35); down = 1 - ss((t - (b - .3)) / .3)
    return size * min(up, down) * (1 + .25 * math.sin(math.pi * min(1, (t - a) / .35)))


def beat(t):
    if t < tl['beats'][0]['start']: return tl['beats'][0]
    for b in tl['beats']:
        if b['start'] <= t < b['end']: return b
    return tl['beats'][-1]


def speaker(t): return beat(t)['speaker']


def face_cam(o, camp): o.rotation_euler = (math.radians(90), 0, math.atan2(camp.y - o.location.y, camp.x - o.location.x) + math.pi / 2)


def update(t):
    gp, gdist = gpath.at(t); bp, bdist = bpath.at(t)
    camp, look, lens = shot(t, gp, bp)
    # Geary
    if gpath.moving(t): yaw = gpath.heading(t, 0) + math.pi / 2
    else:
        party = T('party') < t < T('bye')
        tgt_p = Vector((bp.x, bp.y)) if speaker(t) == 'bea' and not party else Vector((camp.x, camp.y))
        d = tgt_p - gp; yaw = (math.atan2(d.y, d.x) if d.length > 1e-3 else 0) + math.pi / 2
    wave = 0.
    for a in ('hello', 'bye'):
        if B[a]['start'] <= t < B[a]['end']: wave = .5 + .5 * math.sin((t - B[a]['start']) * 9)
    for a in PRESS + ['count']:   # a press: the arm reaches out to the panel near the end of the line
        p0 = T(a, .55) if a != 'count' else T('count', .8)
        if p0 <= t < p0 + .7: wave = max(wave, math.sin(math.pi * (t - p0) / .7) * .8)
    hop = spin = 0.
    if T('party') < t < T('bye'):
        k = t - T('party'); hop = .18 * abs(math.sin(k * 3.2)); spin = 2 * math.pi * ss(((k % 4) - 1) / 1.2) if (k % 4) > 1 else 0
    for a in ANS + ['clean', 'thanks']:
        if B[a]['start'] <= t < B[a]['start'] + .6: hop = max(hop, .2 * math.sin(math.pi * (t - B[a]['start']) / .6))
    gear.pose(t, gp, yaw, gdist / .3, G.mouth_at(tl, 'geary', t), G.blink_at(t, 1), wave, hop, spin)
    # Bea: color, mud, stripes, little happy hops
    bhop = .12 * abs(math.sin((t - T('party')) * 3.2 + 1)) if t > T('party') else 0.
    for a in ANS + ['clean', 'thanks']:
        if B[a]['start'] <= t < B[a]['start'] + .7: bhop = max(bhop, .15 * math.sin(math.pi * (t - B[a]['start']) / .7))
    bea.pose(t, bp, math.pi, bdist, G.mouth_at(tl, 'bea', t), G.blink_at(t, 4), bhop)
    BEA_MAT.default_value = (*bea_color(t), 1)
    m = 1 - span01(t, T('brush', .25), T('brush', .85))
    for k, s in enumerate(SPOTS):
        f = max(0., min(1., m * 1.6 - (k % 5) * .12)); s.scale = (.16 * f + 1e-4, .04, .12 * f + 1e-4)
    for j, s in STRIPES:
        u = span01(t, T('rainbow', .12 + j * .14), T('rainbow', .3 + j * .14)); s.scale = (max(u, 1e-4), 1, 1)
    # car wash: brushes spin while scrubbing, nozzles spray drops in the current color
    for s, b in zip((-1, 1), BRUSH):
        on = span01(t, T('brush', 0), T('brush', .1)) * (1 - span01(t, T('brush', .85), T('brush', .95)))
        b.rotation_euler = (0, 0, s * t * 9 * on)
        b.location.y = WASH.y + s * (1.25 - .35 * on)
        b.location.z = 1.55 + 4.5 * (1 - on)   # the brushes come down for the scrub and go back up into the beam (never block the view)
        b.scale.z = max(on, .02)
    live = [(a, e, c) for a, e, c in SW if a <= t < e + 1.2]
    for k, d in enumerate(SPRAY):
        if not live: d.location = (0, 0, -5); continue
        a, e, c = live[-1]
        if t > e and ((t - e) * 2.5 > (k % 10) / 10 + .2): d.location = (0, 0, -5); continue
        d.data.materials[0] = DROPM[c] if c < 4 else DROPM[4]
        if c == 4 and a == T('rainbow', 0): d.data.materials[0] = DROPM[k % 4]
        n = NOZ[k % 5]; u = ((t - a) * 1.6 + (k * .137) % 1) % 1
        d.location = (n.x + .25 * math.sin(k * 1.7 + t * 3), n.y + .12 * math.cos(k * 2.3), n.z - u * 2.6)
    # buttons: each one sinks in when it is pressed; the rainbow button grows at "twist" and sinks at "count"
    for i, b in enumerate(BTN[:4]):
        p0 = T(PRESS[i], .62); b.location.y = PANEL.y - .17 + (.06 * math.sin(math.pi * (t - p0) / .5) if p0 <= t < p0 + .5 else 0)
    rs = span01(t, T('twist', .1), T('twist', .4)) * (1 + .15 * math.sin(t * 6) * (1 - span01(t, T('count', .8), T('count', .9))))
    RBTN.scale = (.17 * rs + 1e-4, .1 * rs + 1e-4, .17 * rs + 1e-4)
    RBTN.location = (PANEL.x + .72, PANEL.y - .17 + (.06 if T('count', .85) <= t < T('count', .85) + .5 else 0), 1.3)
    for j, s in enumerate(RB_STRIPES):
        s.location = (RBTN.location.x - .09 + j * .06, RBTN.location.y - .1 * rs, 1.3); s.scale = (rs + 1e-4, rs + 1e-4, rs + 1e-4)
    # color words over Bea
    for i, w in enumerate(WORDS):
        sz = pop(t, T(ANS[i], .0), T(ANS[i], 1.0)); sz = max(sz, pop(t, T('rainbow', .15 + i * .14), T('rainbow', 1.0), .8))
        if t < T('rainbow', 0): w.location = Vector((bp.x - .2, bp.y, 5.25 + .08 * math.sin(t * 3)))
        else: w.location = Vector((bp.x - 3.0 + i * 2.0, bp.y - .6, 4.5 + .08 * math.sin(t * 3 + i)))
        w.scale = (sz, sz, sz); face_cam(w, camp)
    r = pop(t, T('thanks', .0), T('thanks', 1.0)); RAINBOW_W.location = Vector((bp.x - .2, bp.y, 5.25)); RAINBOW_W.scale = (r, r, r); face_cam(RAINBOW_W, camp)
    c0 = T('rainbow', .3)
    for k, o in enumerate(CONF):
        if t < c0 or t > T('thanks', 1.0) + 4: o.location = (0, 0, -5); continue
        u = t - c0; ang = k * 2.39996; rr = 1.0 + (k % 9) * .55
        o.location = (bp.x + rr * math.cos(ang) + .3 * math.sin(u * 2 + k), bp.y + rr * math.sin(ang) * .8, max(.03, 6.5 + (k % 5) * .6 - u * (1.1 + (k % 3) * .25)))
        o.rotation_euler = (u * (2 + k % 4), u * (3 + k % 3), k)
    cam.location = camp; tgt.location = look; cam.data.lens = lens


def shot(t, gp, bp):
    b = beat(t); a = b['action']; u = max(0., (t - b['start']) / max(b['end'] - b['start'], 1e-6))
    g = Vector((gp.x, gp.y, 0)); bf = Vector((bp.x, bp.y, 1.1))
    def close():
        return g + Vector((.8, -3.1, 1.15)), g + Vector((0, 0, .85)), 42
    wide = Vector((-1.4, -12.5, 3.0)), Vector((-.6, -2.4, 1.5)), 30   # Geary, the panel, the wash and Bea all in shot
    if a == 'open':
        return Vector((-1.0, -14.5, 3.4)).lerp(G0.to_3d() + Vector((.9, -3.6, 1.2)), ss(u)), Vector((-.5, 0.5, 1.8)).lerp(G0.to_3d() + Vector((0, 0, .85)), ss(u)), 30
    if a in ('hello', 'hello2', 'help', 'help2', 'ready', 'together', 'twist'): return close()
    if a == 'bea_arrive': return Vector((-4.5, -11.5, 2.4)), Vector((bp.x, bp.y, 1.0)).lerp(Vector((3.0, -3.0, 1.0)), .35), 30
    if a in ('bea_hi', 'muddy', 'muddy2', 'clean', 'love', 'thanks'):
        side = Vector((bp.x - 4.8, bp.y - 4.4, 1.6)); return side.lerp(side + Vector((.5, .5, -.1)), ss(u) * .5), bf + Vector((-.8, 0, 0)), 36   # Bea's face side (she faces -x)
    if a == 'wash': return Vector((-3.6, -9.5, 2.2)).lerp(Vector((-2.0, -9.0, 2.6)), ss(u)), Vector((-4.0, -1.8, 1.2)).lerp(Vector((0, -3.0, 2.2)), ss(u)), 30
    if a == 'lesson1': return PANEL.to_3d() + Vector((.6, -3.6, 1.5)), PANEL.to_3d() + Vector((0, 0, 1.25)), 40
    if a == 'go': return Vector((1.5, -11.0, 2.6)), Vector((bp.x, bp.y, 1.4)), 32
    # 2026-12-15 self-review: from the right the front brush hid Bea and only her back showed; film the scrub from her face side
    if a == 'brush': return Vector((WASH.x - 7.0, WASH.y - 3.6, 2.0)), Vector((WASH.x - 1.2, WASH.y, 1.4)), 32
    # 2026-12-15 self-review: the goodbye close-up had Bea parked between the camera and Geary; wide keeps both in shot
    if a == 'bye':
        m = (g + Vector((bp.x, bp.y, 0))) * .5; d = Vector((bp.x - gp.x, bp.y - gp.y, 0))
        p = Vector((d.y, -d.x, 0)).normalized() if d.length > .1 else Vector((0, -1, 0))
        if p.y > 0: p = -p   # stay on the street side, Geary and Bea side by side
        return m + p * (9.5 - 1.2 * ss(u)) + Vector((0, 0, 2.6)), m + Vector((0, 0, 1.1)), 30
    if a in PRESS or a == 'count': return PANEL.to_3d() + Vector((1.2, -3.2, 1.4)), PANEL.to_3d() + Vector((-.3, 0, 1.1)), 38
    if a in CHANT or a == 'rainbow': return Vector((-4.2, -10.2, 2.6)).lerp(Vector((-3.6, -9.4, 2.4)), ss(u)), Vector((WASH.x - .4, WASH.y, 1.8)), 32
    if a in ANS: return Vector((bp.x - 4.0, bp.y - 7.4, 2.4)), Vector((bp.x - .4, bp.y, 2.2)), 32
    if a == 'look': return PANEL.to_3d() + Vector((1.0, -2.4, 1.4)), PANEL.to_3d() + Vector((.7, 0, 1.3)), 46
    if a == 'ask_end': return wide
    if a == 'party':
        ang = math.radians(-120 + 28 * u); c = Vector((-1.6, -2.4, 0))
        return c + Vector((7.6 * math.cos(ang), 7.6 * math.sin(ang), 2.3)), c + Vector((0.2, 0, 1.15)), 30
    return close()


G.render(sc, tl, update)
