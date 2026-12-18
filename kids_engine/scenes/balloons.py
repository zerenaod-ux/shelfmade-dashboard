"""Kids pilot episode "Tikka Saves the Balloons" (colors, counting to 4, matching). Every pose is a function of time t and
the beat times in timeline.json, so any frame range renders on its own. Calm camera: slow blends, few cuts (YouTube's
best practices for made-for-kids content ask for calm visuals and repetition)."""
import math, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
import bpy
from mathutils import Vector, Matrix
from kids_engine import common as K

sc, tl = K.setup(); B = K.beats(tl); FPS = tl.get('fps', 24); MOUTH = tl.get('mouth', [])
K.toy_world(sc)
T = K.build_tikka()

COLORS = [('red', (.95, .1, .1)), ('yellow', (1., .8, .06)), ('blue', (.08, .38, .95)), ('green', (.12, .72, .22))]
PARK, HEAD = Vector((0, -1.6, 0)), math.radians(-35)

# the tree
bark, leaf = K.toy('bark', (.55, .33, .16), .8), K.toy('leaf', (.2, .62, .22), .7)
K.cyl('trunk', (-3.4, 1.8, 1.6), .38, 3.2, bark, bevel=.05)
for i, (x, y, z, r) in enumerate(((-3.4, 1.8, 4.4, 1.7), (-2.3, 1.7, 3.7, 1.15), (-4.5, 2.0, 3.8, 1.25), (-3.3, 2.3, 5.3, 1.2))):
    K.ball('canopy%d' % i, (x, y, z), r, leaf)
TREE = [Vector(p) for p in ((-2.25, .35, 4.95), (-3.05, .1, 3.75), (-4.3, .3, 4.6), (-3.55, .15, 5.75))]
rot = Matrix.Rotation(HEAD, 3, 'Z')
SPOT = [PARK + rot @ Vector((-.35, (k - 1.5) * .5, 2.55 + .18 * (k % 2))) for k in range(4)]
BOX = [Vector((2.6 + 1.15 * k, -.15, 0)) for k in range(4)]
if K.TALL:   # Shorts are tall: the four boxes stand in a 2 x 2 group so they fill the frame
    BOX = [Vector(p) for p in ((3.45, -1.15, 0), (4.95, -1.15, 0), (3.45, .95, 0), (4.95, .95, 0))]
BOXTOP = [b + Vector((0, 0, 1.55)) for b in BOX]
BALL, BMAT, BOXES, RINGS, RMAT = [], [], [], [], []
for k, (name, col) in enumerate(COLORS):
    e, m = K.balloon('bal_' + name, col, tuple(TREE[k])); BALL.append(e); BMAT.append(m)
    bm = K.toy('box_' + name, col, .4)
    bx = K.empty('boxroot_' + name, tuple(BOX[k]))
    for o in (K.box('box_' + name, tuple(BOX[k] + Vector((0, 0, .42))), (.9, .9, .84), bm, bevel=.08),
              K.box('boxin_' + name, tuple(BOX[k] + Vector((0, 0, .84))), (.72, .72, .04), K.toy('boxin_' + name, tuple(c * .45 for c in col), .6), bevel=.02, sub=0)):
        K.parent_keep(o, bx)
    BOXES.append(bx)
    rm = K.mat('ring_' + name, (1., .78, .25), emit=0.)
    ring = K.prim('torus', 'ring_' + name, tuple(BOX[k] + Vector((0, 0, .04))), (1, 1, 1), rm, major_radius=.72, minor_radius=.06)
    RINGS.append(ring); RMAT.append(rm)
SPARK = [K.sparkles('spark%d' % k, 10)[0] for k in range(4)]
CONF = []
rnd = random.Random(7)
for i in range(70):
    m = K.toy('conf%d' % i, COLORS[i % 4][1], .4)
    c = K.box('conf%d' % i, (0, 0, -50), (.12, .12, .03), m, bevel=0, sub=0)
    CONF.append((c, rnd.uniform(-3.5, 7.5), rnd.uniform(-2.5, 1.5), rnd.uniform(0, 1.2), rnd.uniform(1.5, 3.5)))

cam, tgt = K.camera(sc)


def s(name): return B[name]['start']
def ve(name): return B[name]['voice_end']
def e(name): return B[name]['end']


def truck_x(t):
    arrive = s('hello') + 2.6
    if t < arrive: return -10 + 10 * K.ss(t / arrive)
    if t > ve('bye') - 1.2: return 13 * K.ss((t - (ve('bye') - 1.2)) / 3.0)
    return 0.


def balloon_pos(k, t):
    name = COLORS[k][0]; grab = s(name); land = grab + 1.5
    bob = Vector((0, 0, .06 * math.sin(t * 1.7 + k)))
    if t < grab + .15: return TREE[k] + bob * .5
    if t < land: return K.arc(TREE[k], SPOT[k], (t - grab - .15) / 1.35, .5)
    m = 'm' + name; fly0 = s(m) + .2; fly1 = fly0 + 1.6
    if t < fly0: return SPOT[k] + bob
    if t < fly1: return K.arc(SPOT[k], BOXTOP[k], (t - fly0) / 1.6, .9)
    return BOXTOP[k] + bob * .6


def bounce_amp(k, t):
    """Extra hop for counting, the quiz answers and the chant."""
    a = 0.
    n = 'n%d' % (k + 1); a += K.bump(t, s(n), .7) * .55
    for c in ('chant', 'chant2'):
        st, d = s(c), ve(c) - s(c); a += K.bump(t, st + k * d / 4, .45) * .4
    return a


QUIZ = {'q1': 1, 'q2': 3, 'q3': 0, 'q4': 2}
SHOTS = {
    'arrive': lambda t: ((truck_x(t) + 1.2, -9.5, 2.3), (truck_x(t), -1.6, 1.1), 32),
    'tikka': lambda t: ((2.7, -6.6, 1.75), (0, -1.6, 1.3), 42),
    'tree': lambda t: ((-1.0, -6.6, 1.9), (-3.2, .6, 4.4), 30),
    'wide': lambda t: ((-.9, -12.5, 3.4), (-1.2, -.3, 2.4), 30),
    'group': lambda t: (tuple(SPOT[1] * .5 + SPOT[2] * .5 + Vector((1.6, -7.6, -1.2))), tuple(SPOT[1] * .5 + SPOT[2] * .5 + Vector((0, 0, -.9))), 38),
    'boxes': lambda t: ((4.3, -8.8, 2.7), (4.3, -.2, 1.0), 36) if not K.TALL else ((4.2, -6.0, 7.0), (4.2, -.05, 1.0), 38),
    'boxes_close': lambda t: ((4.3, -6.0, 1.8), (4.3, -.2, 1.1), 40) if not K.TALL else ((4.2, -5.4, 6.4), (4.2, -.05, 1.1), 40),
    'cheer': lambda t: ((1.8, -13.5, 4.0), (1.8, 0, 2.2), 30),
    'bye': lambda t: ((min(truck_x(t), 8) + 1.5, -11, 2.6), (min(truck_x(t), 8), -1.2, 1.4), 32),
}
for k, (name, _) in enumerate(COLORS):
    SHOTS['bal%d' % k] = (lambda k: lambda t: (tuple(balloon_pos(k, t) + Vector((1.9, -5.8, -1.3))), tuple(balloon_pos(k, t) + Vector((0, 0, -.25))), 44))(k)


def plan():
    p = [(0, 'arrive'), (s('hello') + 2.8, 'arrive'), (s('hello') + 4.2, 'tikka'), (s('tree'), 'tikka'), (s('tree'), 'tree'),
         (s('hook'), 'tree'), (s('hook') + 1.8, 'wide')]
    for k, (name, _) in enumerate(COLORS):
        p += [(s(name) + .2, 'wide'), (s(name) + 1.9, 'bal%d' % k), (e(name + '2') - .6, 'bal%d' % k), (e(name + '2') + .2, 'wide')]
    p += [(s('count'), 'wide'), (s('count') + 1.2, 'group'), (e('n4'), 'group'), (s('boxes') + 1.6, 'boxes'),
          (e('mgreen'), 'boxes'), (s('quiz') + 1.6, 'boxes_close'), (e('a4'), 'boxes_close'), (s('chant') + 1.4, 'boxes'),
          (e('chant2'), 'boxes'), (s('cheer') + 1.2, 'cheer'), (s('bye') + 1.5, 'cheer'), (s('bye') + 3.2, 'bye'), (tl['seconds'] + 1, 'bye')]
    return p
PLAN = plan()


def update(t, f=None):
    fi = int(round(t * FPS)); mo = MOUTH[fi] if 0 <= fi < len(MOUTH) else 0.
    x = truck_x(t); head = HEAD * K.span(t, s('hello') + 2.4, s('hello') + 3.6)
    if t > ve('bye') - 1.6: head = HEAD * (1 - K.span(t, ve('bye') - 1.6, ve('bye') - 1.0))
    boom = 0.
    for name, _ in COLORS:
        boom = max(boom, K.span(t, s(name) - .3, s(name) + .25) * (1 - K.span(t, s(name) + 1.1, s(name) + 1.9)))
    hop = .03 * mo + .5 * K.bump(t, s('cheer') + .4, .55) + .35 * K.bump(t, s('cheer') + 1.1, .5) + .25 * K.bump(t, s('hello') + 3.9, .4)
    squash = .06 * K.bump(t, s('hello') + 3.9, .4) + .06 * K.bump(t, ve('bye') - 1.9, .35)
    K.pose_tikka(T, t, (PARK.x + x, PARK.y, 0), head, mouth_open=mo, blink=K.blink_at(t), hop=hop, squash=squash,
                 boom_up=boom, wheel_dist=x)
    beep = max(K.bump(t, s('hello') + 3.5, .9), K.bump(t, ve('bye') - 2.2, .9))
    K.set_emit(T['beacon'], 8 * beep)
    for k, (name, _) in enumerate(COLORS):
        p = balloon_pos(k, t); amp = bounce_amp(k, t)
        reveal = max(s(name) + 1.45, s(name) + .3 * (ve(name) - s(name)))
        pulse = K.bump(t, reveal, .7) + .6 * K.bump(t, s(name + '2') + .2, .6)
        BALL[k].location = p + Vector((0, 0, amp)); sz = 1 + .22 * pulse + .08 * amp
        BALL[k].scale = (sz, sz, sz); BALL[k].rotation_euler = (0, .12 * math.sin(t * 1.3 + k), 0)
        K.set_emit(BMAT[k], .35 * pulse + .5 * K.bump(t, s('n%d' % (k + 1)), .7))
        K.burst(SPARK[k], p, t, reveal - .05)
        grow = K.span(t, s('boxes') + .3 + .25 * k, s('boxes') + .9 + .25 * k)
        jump = 0.
        for q, kk in QUIZ.items():
            if kk == k: jump = .45 * K.bump(t, s('a' + q[1]), .55)
        BOXES[k].scale = (max(grow, .001),) * 3; BOXES[k].location = BOX[k] + Vector((0, 0, jump))
        if t > s('mred'): BALL[k].location = BALL[k].location + Vector((0, 0, jump))
        ring_on = 0.
        for q, kk in QUIZ.items():
            if kk == k: ring_on = max(ring_on, K.span(t, s(q), s(q) + .4) * (1 - K.span(t, e('a' + q[1]) - .2, e('a' + q[1]) + .3)))
        RINGS[k].scale = (max(ring_on, .001) * (1 + .08 * math.sin(t * 6)),) * 3; K.set_emit(RMAT[k], 1.6 * ring_on)
    c0 = s('cheer') + .3
    for c, cx, cy, delay, spd in CONF:
        u = t - c0 - delay
        if 0 <= u <= 4.5:
            c.location = (cx + .3 * math.sin(u * 3 + cx), cy, 7.5 - spd * u); c.rotation_euler = (u * 4 + cx, u * 3, u * 5 + cy)
        else:
            c.location = (0, 0, -50)
    pos, look, lens = K.plan_camera(PLAN, SHOTS, t); K.aim(cam, tgt, pos, look, lens)


if __name__ == '__main__':
    K.render(sc, tl, update)
