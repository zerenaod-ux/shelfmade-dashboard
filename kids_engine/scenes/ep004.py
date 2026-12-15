"""Geary Town ep004: Big and Small with Dot (opposites: big and small). Runs inside Blender (bpy), driven by timeline.json.
Research rules (docs/KIDS-CHANNEL-PLAN.md section 19): Geary on screen in frame 1 and says the lesson in his first line;
Bea arrives within 5 seconds; one short chant ("Big or small? Look and call!") before every reveal; kids answer first
(question + pause), then see the answer; a gesture to copy (stretch up big, curl up small, make a big ball with your arms);
a kind twist (Geary gives Dot the small box); a recap of every pair; party; goodbye.
Story: Bea drives Geary (on her roof rack) to three stops. Stop 1: a big box and a small box. Stop 2: a big ball and a small
ball. Stop 3: someone hides behind a hedge: Dot, the small green bulldozer. Bea is big, Dot is small. Geary gives Dot the
small gift box, Dot carries it on his blade. Camera rules (ep002/ep003 lessons): low camera on the street side, faces
toward the viewer, nothing between the camera and a face, nothing tall standing behind Geary's head, no world edge in view,
no tiny characters in wide shots, no back-of-head shots."""
import bpy  # noqa: F401
import math, os, sys
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geary_common as G  # noqa: E402
from geary_common import ss  # noqa: E402

sc, tl = G.setup()
G.world(sc); G.town()
# foreground clutter (ep003 lessons): front trees, pond and reeds stand between a street-side camera and the characters
for n in ('trk2', 'lf2', 'trk3', 'lf3', 'pond') + tuple(f'reed{j}' for j in range(6)):
    o = bpy.data.objects.get(n)
    if o: o.hide_render = True
# the road and walk go on far past the town on both sides (no world edge in any shot)
_rm = bpy.data.objects['road'].data.materials[0]; _lm = bpy.data.objects['dash0'].data.materials[0]; _wm = bpy.data.objects['walk'].data.materials[0]
for nm, x0 in (('w', -40), ('e', 40)):
    G.box(f'road_{nm}', (x0, -3, .01), (40, 2.6, .04), _rm, .01, 0); G.box(f'walk_{nm}', (x0, -1.45, .04), (40, .5, .08), _wm, .02, 0)
for _x in list(range(-57, -19, 3)) + list(range(21, 60, 3)): G.box(f'dashx{_x}', (_x, -3, .035), (1.3, .14, .02), _lm, .01, 0)
B = {b['action']: b for b in tl['beats']}
def T(a, f=0.): b = B[a]; return b['start'] + (b['end'] - b['start']) * f

gear = G.Geary(); bea = G.Bea()
cam, tgt = G.camera(sc, fstop=11.)

ROAD_Y = -3.0; ITEM_Y = -.55
SX = [-5.0, 2.5, 10.0]          # stop 1 (boxes), stop 2 (balls), stop 3 (Dot)
STOP0 = -13.0; G_GROUND = Vector((-10.1, -1.75))
BIG_C, SMALL_C = (.95, .3, .25), (.2, .5, .95)


def text_word(name, s, col, size):
    w = G.text3d(name, s, G.toy(name + 'm', col, .3, .6), size=size, depth=.12); w.scale = (0, 0, 0); return w


def face_cam(o, camp): o.rotation_euler = (math.radians(90), 0, math.atan2(camp.y - o.location.y, camp.x - o.location.x) + math.pi / 2)


# ---- stop 1: two gift boxes (big and small) with ribbons
def gift(name, c, size, col, rib):
    b = G.box(name, (c[0], c[1], size / 2 + .02), (size, size, size), G.toy(name + 'm', col, .35, .5), size * .06, 2)
    r1 = G.box(name + 'r1', (c[0], c[1], size / 2 + .02), (size * 1.02, size * .16, size * 1.02), G.toy(name + 'rm', rib, .3, .6), .01, 0)
    r2 = G.box(name + 'r2', (c[0], c[1], size / 2 + .02), (size * .16, size * 1.02, size * 1.02), G.toy(name + 'rm2', rib, .3, .6), .01, 0)
    bow = G.ball(name + 'bow', G.toy(name + 'bm', rib, .3, .6)); bow.scale = (size * .2, size * .12, size * .14); bow.location = (c[0], c[1], size + .07)
    parts = [b, r1, r2, bow]
    return parts


BIGBOX = gift('bigbox', (SX[0] + .3, ITEM_Y), 1.35, BIG_C, G.SUN)
SMALLBOX = gift('smallbox', (SX[0] + 1.9, ITEM_Y), .42, SMALL_C, G.SUN)
# ---- stop 2: a big ball and a small ball (beach-ball stripes: two colors)
def ballobj(name, c, r, col):
    o = G.ball(name, G.toy(name + 'm', col, .25, .7)); o.scale = (r, r, r); o.location = (c[0], c[1], r + .02)
    band = G.prim('torus', name + 'band', (c[0], c[1], r + .02), (1, 1, 1), G.toy(name + 'bd', (1, 1, 1), .3, .5), (math.radians(90), 0, 0), 0, 0,
                  major_radius=r * 1.0, minor_radius=r * .12)
    return o, band


BIGBALL = ballobj('bigball', (SX[1] + .3, ITEM_Y), .72, BIG_C)
SMALLBALL = ballobj('smallball', (SX[1] + 1.9, ITEM_Y), .22, SMALL_C)
# ---- stop 3: a low hedge Dot hides behind (low, so it never stands behind Geary's head)
HEDGE_M = G.toy('hedge', (.08, .3, .12), .75, .05)   # look check: darker than Dot so he stands out
for j in range(5):
    h = G.ball(f'hedge{j}', HEDGE_M); h.scale = (.55, .45, .5); h.location = (SX[2] + .3 + j * .62, .35, .45)
# the small gift Geary gives Dot (appears at "gift" on Bea's roof by Geary, then rides on Dot's blade)
GIFT2 = gift('gift2', (0, 0), .36, SMALL_C, (1, .5, .7))
GIFT2_HOME = [p.location.copy() for p in GIFT2]

# ---- Dot: small green bulldozer (face on the cab front, -y; turns to face the camera)
class Dot:
    def __init__(self):
        GR = G.toy('dotgreen', (.5, .88, .25), .32, .5); N = G.toy('dotnavy', G.NAVY, .4); W = G.mat('dotwhite', (1, 1, 1), .25, coat=.6)
        Y = G.toy('dotblade', G.SUN, .35, .5)
        self.root = bpy.data.objects.new('dot_root', None); bpy.context.scene.collection.objects.link(self.root)
        def add(o): G.parent_keep(o, self.root); return o
        for s in (-1, 1):
            add(G.box(f'dot_track{s}', (s * .38, 0, .17), (.18, .78, .3), N, .08, 2))
        add(G.box('dot_body', (0, .05, .5), (.62, .7, .4), GR, .1, 2))
        add(G.box('dot_cab', (0, .12, .9), (.52, .5, .5), GR, .12, 2))
        add(G.box('dot_roof', (0, .12, 1.18), (.58, .56, .06), N, .02, 0))
        self.blade = add(G.box('dot_blade', (0, -.5, .26), (.86, .08, .34), Y, .03, 1))
        for s in (-1, 1): add(G.box(f'dot_arm{s}', (s * .3, -.28, .3), (.06, .4, .06), N, .02, 0))
        self.lids = []
        for s in (-1, 1):
            e = add(G.ball(f'dot_eye{s}', W)); e.scale = (.09, .04, .1); e.location = (s * .12, -.14, .97)
            p = add(G.ball(f'dot_pupil{s}', N)); p.scale = (.045, .02, .052); p.location = (s * .12, -.178, .96)
            h = add(G.ball(f'dot_shine{s}', G.mat('dotshine', (1, 1, 1), .1, emit=2.))); h.scale = (.014, .008, .014); h.location = (s * .12 + .02, -.195, .99)
            c = add(G.ball(f'dot_cheek{s}', G.mat(f'dotcheek{s}', (1, .45, .55), .5, emit=.3))); c.scale = (.05, .02, .03); c.location = (s * .2, -.14, .82)
            l = add(G.ball(f'dot_lid{s}', GR)); l.scale = (.1, .045, .02); l.location = (s * .12, -.15, 1.06); self.lids.append(l)
        self.mouth = add(G.ball('dot_mouth', G.toy('dotmouth', (.3, .05, .1), .5, .1))); self.mouth.scale = (.045, .02, .01); self.mouth.location = (0, -.16, .8)
        self.smile = G.smile_curve('dot_smile', (0, -.168, .8), .06, N); G.parent_keep(self.smile, self.root)
        self.light = add(G.ball('dot_light', G.mat('dotlight', (1, .6, .2), .3, emit=1.2))); self.light.scale = (.06, .06, .06); self.light.location = (0, .12, 1.26)

    def pose(self, t, pos, yaw, mouth, blink, hop=0.):
        self.root.location = (pos.x, pos.y, .015 * math.sin(t * 6) + hop); self.root.rotation_euler = (0, 0, yaw)
        self.mouth.scale = (.04 + .03 * mouth, .02, .004 + .05 * mouth); self.mouth.hide_render = mouth < .04; self.smile.hide_render = mouth >= .04
        for l in self.lids: l.location.z = 1.02 - .05 * blink; l.scale.z = .02 + .08 * blink; l.hide_render = blink < .05
        self.blade.location.z = .26 + .03 * math.sin(t * 4)


dot = Dot()

WBIG = [text_word(f'wbig{i}', 'BIG', BIG_C, .62) for i in range(3)]
WSMALL = [text_word(f'wsmall{i}', 'small', (.03, .12, .55), .4) for i in range(3)]   # deep blue: readable on the sky
CONF = []
for k in range(70):
    o = G.box(f'conf{k}', (0, 0, -5), (.12, .04, .12), G.toy(f'cf{k % 6}', [G.ORANGE, G.SKY, G.SUN, G.GRASS, (1, .5, .7), (.7, .5, 1)][k % 6], .4), .01, 0)
    CONF.append(o)

STOP = {}
for i, ac in enumerate((('drive1', 'chant1', 'ans1', 'say1', 'do1'), ('drive2', 'chant2', 'ans2', 'do2', 'sing', 'song2'),
                        ('drive3', 'chant3', 'ans3', 'bigbea', 'gift', 'thanks', 'carry', 'friends', 'recap', 'ask_end', 'party', 'bye'))):
    for a in ac: STOP[a] = i

# Bea: drives in from the left, stops at the start, then from stop to stop; her face (+x) ends just before the items
keys = [(0, Vector((-30, ROAD_Y))), (T('bea_arrive', .02), Vector((-30, ROAD_Y))), (T('bea_arrive', .8), Vector((STOP0, ROAD_Y))),
        (T('song', .9), Vector((STOP0, ROAD_Y)))]
prev = STOP0
for i, d in enumerate(['drive1', 'drive2', 'drive3']):
    c = SX[i] - 2.9   # look check: Bea's face ends 1.2 m before the stop, close to the two things
    keys += [(T(d, .12), Vector((prev, ROAD_Y))), (T(d, .85), Vector((c, ROAD_Y)))]; prev = c
keys.append((tl['seconds'] + 1, Vector((prev, ROAD_Y))))
bpath = G.Path2(keys)
# Dot: behind the hedge until "ans3", then rolls out onto the walk in front of the hedge, facing the camera
DOT_HIDE = Vector((SX[2] + 1.6, 1.3)); DOT_OUT = Vector((SX[2] + .9, -1.55))


def dot_pos(t):
    a, b = T('ans3', 0), T('ans3', .35)
    if t <= a: return DOT_HIDE.copy()
    if t >= b: return DOT_OUT.copy()
    return DOT_HIDE.lerp(DOT_OUT, ss((t - a) / (b - a)))


def geary_pos(t, bp):
    roof = Vector((bp.x + .85, bp.y, 1.81))   # look check: rides on the front of the roof, close to Bea's face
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


def bump(t, a, size=.25, dur=.5):
    return size * math.sin(math.pi * (t - a) / dur) if a <= t < a + dur else 0.


def scale_parts(parts, homes, s, pivot):
    for p, h in zip(parts, homes):
        p.location = pivot + (h - pivot) * s; p.scale = tuple(x * s for x in p['s0'])


for parts in (BIGBOX, SMALLBOX, GIFT2):
    for p in parts: p['s0'] = tuple(p.scale)
BIGBOX_H = [p.location.copy() for p in BIGBOX]; SMALLBOX_H = [p.location.copy() for p in SMALLBOX]
for o in BIGBALL + SMALLBALL: o['s0'] = tuple(o.scale)
BIGBALL_H = [o.location.copy() for o in BIGBALL]; SMALLBALL_H = [o.location.copy() for o in SMALLBALL]


def update(t):
    bp, bdist = bpath.at(t)
    gp3, on_roof = geary_pos(t, bp)
    dp = dot_pos(t)
    camp, look, lens = shot(t, gp3, bp, dp)
    party = T('party') < t < T('bye')
    # Geary: always faces the camera (look checks: turning away showed the back of his head)
    d = Vector((camp.x, camp.y)) - Vector((gp3.x, gp3.y)); yaw = math.atan2(d.y, d.x) + math.pi / 2
    wave = 0.
    for a in ('open', 'bye', 'say1'):
        if B[a]['start'] <= t < B[a]['end']: wave = .5 + .5 * math.sin((t - B[a]['start']) * 9)
    hop = 0.
    if party: hop = .14 * abs(math.sin((t - T('party')) * 3.2))
    for a in ('ans1', 'ans2', 'ans3', 'thanks'):
        hop = max(hop, bump(t, B[a]['start'], .2, .6))
    gear.pose(t, Vector((gp3.x, gp3.y)), yaw, bdist / .3 if on_roof else 0., G.mouth_at(tl, 'geary', t), G.blink_at(t, 1), wave, hop, 0.)
    # do-along: "Stretch up big!" (Geary grows, both arms up) then "Now curl up small!" (Geary shrinks)
    gs = 1.
    a0, a1, a2 = T('do1', .05), T('do1', .45), T('do1', .9)
    if a0 <= t < a1: gs = 1 + .45 * ss((t - a0) / .5) * (1 - ss((t - (a1 - .4)) / .4))
    elif a1 <= t < a2: gs = 1 - .35 * ss((t - a1) / .5) * (1 - ss((t - (a2 - .4)) / .4))
    gear.root.scale = (gs, gs, gs)
    if a0 <= t < a1:
        up = ss((t - a0) / .5) * (1 - ss((t - (a1 - .4)) / .4))
        gear.arms[1].rotation_euler = (0, -2.6 * up, 0); gear.arms[0].rotation_euler = (0, 2.6 * up, 0)
    # "Make a big ball with your arms!": both arms out wide and round
    if T('do2', .15) <= t < T('do2', .95):
        w = ss((t - T('do2', .15)) / .5) * (1 - ss((t - (T('do2', .95) - .4)) / .4))
        gear.arms[1].rotation_euler = (0, -1.9 * w, 0); gear.arms[0].rotation_euler = (0, 1.9 * w, 0)
    gear.root.location.z += gp3.z
    bhop = .1 * abs(math.sin((t - T('party')) * 3.2 + 1)) if party else 0.
    for a in ('ans2', 'bigbea', 'friends'): bhop = max(bhop, bump(t, B[a]['start'], .14, .7))
    bea.pose(t, bp, 0., bdist, G.mouth_at(tl, 'bea', t), G.blink_at(t, 4), bhop)
    if on_roof: gear.root.location.z += bhop
    # Dot faces the camera; little hops on his lines and in the party
    dd = Vector((camp.x, camp.y)) - dp; dyaw = math.atan2(dd.y, dd.x) + math.pi / 2
    dhop = .1 * abs(math.sin((t - T('party')) * 3.2 + 2)) if party else 0.
    for a in ('ans3', 'thanks', 'carry'): dhop = max(dhop, bump(t, B[a]['start'], .15, .6))
    dot.pose(t, dp, dyaw, G.mouth_at(tl, 'dot', t), G.blink_at(t, 7), dhop)
    # stop 1 and 2 items: bump when named, again in the recap
    rc = {k: T('recap', f) for k, f in (('bb', .02), ('sb', .14), ('bl', .3), ('sl', .42))}
    s = 1 + bump(t, T('ans1', .05), .2) + bump(t, T('say1', .3), .15) + bump(t, rc['bb'], .15)
    scale_parts(BIGBOX, BIGBOX_H, s, Vector((BIGBOX_H[0].x, BIGBOX_H[0].y, 0)))
    s = 1 + bump(t, T('ans1', .4), .3) + bump(t, T('say1', .6), .25) + bump(t, rc['sb'], .25)
    scale_parts(SMALLBOX, SMALLBOX_H, s, Vector((SMALLBOX_H[0].x, SMALLBOX_H[0].y, 0)))
    s = 1 + bump(t, T('ans2', .05), .2) + bump(t, rc['bl'], .15)
    scale_parts(BIGBALL, BIGBALL_H, s, Vector((BIGBALL_H[0].x, BIGBALL_H[0].y, 0)))
    s = 1 + bump(t, T('ans2', .4), .3) + bump(t, rc['sl'], .25)
    scale_parts(SMALLBALL, SMALLBALL_H, s, Vector((SMALLBALL_H[0].x, SMALLBALL_H[0].y, 0)))
    # the small gift: hidden until "gift", then held up by Geary on the roof, then rides on Dot's blade
    g0, g1 = T('gift', .1), T('gift', .75)
    gift_s = 0. if t < g0 else 1.
    if t < g0: gc = Vector((0, 0, -5))
    elif t < g1:
        u = ss((t - g0) / (g1 - g0)); a = Vector((gp3.x + .55, gp3.y - .35, gp3.z + 1.05)); b2 = Vector((dp.x, dp.y + .12, 1.22))
        gc = a.lerp(b2, ss(max(0., (u - .35) / .65))); gc.z += .6 * math.sin(math.pi * max(0., (u - .35) / .65))
        gift_s = ss(min(1., u / .3))
    else: gc = Vector((dp.x, dp.y + .12, 1.22))   # look check: on the blade it hid Dot's face; he carries it on his cab roof
    if t >= g1:
        gc.z += dhop
    for p, h in zip(GIFT2, GIFT2_HOME):
        p.location = gc + h * max(gift_s, 1e-4); p.scale = tuple(x * max(gift_s, 1e-4) for x in p['s0'])
    # BIG / small words: over the big and small thing at each stop while it is named (and the do-along)
    spots = [((BIGBOX_H[0].x, 2.0), (SMALLBOX_H[0].x, .95), T('ans1', .02), T('ans1', .4), T('do1', 1.)),
             ((BIGBALL_H[0].x, 2.0), (SMALLBALL_H[0].x, .95), T('ans2', .02), T('ans2', .4), T('do2', 1.))]
    for i, ((bx, bz), (sx2, sz), tb, ts, te) in enumerate(spots):
        w = pop(t, tb, te); WBIG[i].scale = (w,) * 3; WBIG[i].location = Vector((bx, ITEM_Y - .2, bz + .06 * math.sin(t * 3)))
        w = pop(t, ts, te); WSMALL[i].scale = (w,) * 3; WSMALL[i].location = Vector((sx2, ITEM_Y - .2, sz + .05 * math.sin(t * 3 + 1)))
        face_cam(WBIG[i], camp); face_cam(WSMALL[i], camp)
    # stop 3: BIG over Bea at "bigbea", small over Dot at "ans3"; both again in the recap line about them
    w = max(pop(t, T('bigbea', .05), T('bigbea', 1.)), pop(t, T('recap', .62), T('recap', .95)))
    WBIG[2].scale = (w,) * 3; WBIG[2].location = Vector((bp.x + .45, bp.y - .95, 1.25 + .05 * math.sin(t * 3)))   # on Bea's side, clear of Geary and her face; face_cam(WBIG[2], camp)
    w = max(pop(t, T('ans3', .3), T('ans3', 1.)), pop(t, T('recap', .75), T('recap', .97)))
    WSMALL[2].scale = (w,) * 3; WSMALL[2].location = Vector((dp.x + .1, dp.y, 1.95 + .05 * math.sin(t * 3))); face_cam(WSMALL[2], camp)
    c0 = T('party', 0)
    for k, o in enumerate(CONF):
        if t < c0 or t > T('bye', .5): o.location = (0, 0, -5); continue
        u = t - c0; ang = k * 2.39996; rr = 1.0 + (k % 9) * .55
        o.location = (bp.x + 1.5 + rr * math.cos(ang), bp.y + 1 + rr * math.sin(ang) * .8, max(.03, 6.5 + (k % 5) * .6 - u * (1.1 + (k % 3) * .25)))
        o.rotation_euler = (u * (2 + k % 4), u * (3 + k % 3), k)
    cam.location = camp; tgt.location = look; cam.data.lens = lens


def stop_shot(i, u, push=0.):
    """Bea's face, Geary on her roof and the two items of the stop in one picture; low camera on the street side."""
    x = SX[i]
    # look check 2026-12-15: the first camera was 9 m away and everyone looked tiny; 6 m, framed on Bea's face + items
    # second look check: Geary on the roof was cut at the top; camera a little higher, wider lens, centred lower-left
    c = Vector((x + 1.3, -7.6, 2.0)).lerp(Vector((x + 1.15, -7.0, 2.0)), ss(u) * push)
    return c, Vector((x - .8, -2.0, 1.9)), 27


def group_shot(u, dp, bp, push=0.):
    """Stop 3: Bea, Geary on her roof and Dot on the walk ahead of her, all facing the camera."""
    x = SX[2]
    c = Vector((x + 1.2, -7.4, 1.95)).lerp(Vector((x + 1.1, -6.9, 1.95)), ss(u) * push)
    return c, Vector((x - .7, -2.0, 1.85)), 27


def shot(t, gp3, bp, dp):
    b = beat(t); a = b['action']; u = max(0., (t - b['start']) / max(b['end'] - b['start'], 1e-6))
    g = Vector((gp3.x, gp3.y, gp3.z))
    if a == 'open':   # frame 1: Geary close and friendly
        return g + Vector((.9, -3.2, 1.2)), g + Vector((0, 0, .9)), 40
    if a == 'bea_arrive':   # Geary stays in frame, Bea drives in to him
        return Vector((-4.2, -9.4, 1.9)), Vector((max(bp.x + 1.7, -13.0), -2.4, 1.1)).lerp(Vector((-10.6, -2.2, 1.1)), .6), 30
    if a in ('bea_hi', 'plan', 'hopup', 'yes', 'song'):   # two-shot from in front of Bea: her face and Geary side by side
        return Vector((-6.0, -8.2, 2.0)), Vector((-10.9, -2.4, 1.25 + (.5 if a in ('yes', 'song') else 0))), 38
    if a.startswith('drive'):   # tracking ahead of Bea, her face toward the camera
        return Vector((bp.x + 6.8, -8.6, 2.2)), Vector((bp.x + .9, -2.6, 1.6)), 32
    if a in ('do1', 'do2'):   # do-along: closer on Geary on the roof, Bea's face in the corner
        return Vector((bp.x + 3.6, -7.0, 2.6)), Vector((bp.x + 1.0, -3.0, 2.5)), 34
    if a == 'party':   # slow arc on the face side of Bea and Dot
        ang = math.radians(-80 + 20 * u); c = Vector((SX[2] - .5, -2.0, 0))
        return c + Vector((6.0 * math.cos(ang), 6.0 * math.sin(ang), 2.0)), c + Vector((0, 0, 1.85)), 27
    i = STOP.get(a, 2)
    if i == 2 and a not in ('drive3',): return group_shot(u, dp, bp, .5 if a in ('chant3', 'recap') else 0.)
    return stop_shot(i, u, .5 if a.startswith('chant') else 0.)


G.render(sc, tl, update)
