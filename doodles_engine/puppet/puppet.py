"""2D cut-out puppets for Eritrean Doodles (2026-12-15, owner: "the mouth should move and match the words, and they
should act"). Clean vector characters drawn with cairo every frame, so mouths are part of the face (no pasted mouths),
edges stay sharp and motion is smooth. Characters: Tobi the donkey (beanie, salmon polo, navy apron) and Kidu the goat
kid (grey jacket, checked shirt, jeans), matching the test-1 designs.

A pose is a dict; missing keys use DEFAULTS. Angles in degrees. Arms: (shoulder, elbow), 0 = hanging down, positive =
swing forward (toward the side the character faces). Legs: (hip, knee). 'lean' bends the upper body forward at the hip.
"""
import math
import cairocffi as cairo

DEFAULTS = dict(x=540, y=1600, s=1.0, face=1, lean=0., tilt=0., fa=(5, 10), ba=(-5, 10), fl=(0, 0), bl=(0, 0),
                sit=0., brow=0., brow2=None, wide=1.0, squint=0., look=(0.3, 0.), blink=0., mouth=0., mshape=0.,
                hold_f=None, hold_b=None, bounce=0., talk=0., turn=0.)


def lerp(a, b, u):
    if isinstance(a, tuple):
        return tuple(lerp(x, y, u) for x, y in zip(a, b))
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a + (b - a) * u
    return b if u >= .5 else a


def ease(u):
    u = max(0., min(1., u))
    return u * u * (3 - 2 * u)


def keyed(keys, t):
    """keys: list of (time, pose-dict). Smoothly eased between keys; values not in a key carry over."""
    cur = dict(keys[0][1])
    acc = [dict(cur)]
    for _, k in keys[1:]:
        cur = {**cur, **k}; acc.append(dict(cur))
    if t <= keys[0][0]:
        return acc[0]
    for i in range(len(keys) - 1):
        t0, t1 = keys[i][0], keys[i + 1][0]
        if t0 <= t < t1:
            u = ease((t - t0) / max(t1 - t0, 1e-6))
            a, b = acc[i], acc[i + 1]
            return {k: lerp(a.get(k, DEFAULTS.get(k)), b.get(k, DEFAULTS.get(k)), u) for k in set(a) | set(b)}
    return acc[-1]


def rgb(h):
    h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


INK = rgb('#2A2220')


def fill_stroke(ctx, col, lw=5, ink=INK):
    ctx.set_source_rgb(*rgb(col) if isinstance(col, str) else col); ctx.fill_preserve()
    ctx.set_source_rgb(*ink); ctx.set_line_width(lw); ctx.stroke()


def rrect(ctx, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    ctx.new_sub_path(); ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0); ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi); ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); ctx.close_path()


def ellipse(ctx, cx, cy, rx, ry, rot=0.):
    ctx.save(); ctx.translate(cx, cy); ctx.rotate(math.radians(rot)); ctx.scale(rx, ry)
    ctx.new_sub_path(); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore()


def limb(ctx, x, y, a1, a2, l1, l2, w1, w2, c1, c2, end=None, face=1, split=None):
    """Two-segment limb from (x,y) hanging down. Returns end point. split=(len, col) colours the first part of seg 1."""
    r1 = math.radians(a1); ex, ey = x + math.sin(r1) * l1, y + math.cos(r1) * l1
    r2 = math.radians(a1 + a2); hx, hy = ex + math.sin(r2) * l2, ey + math.cos(r2) * l2
    for (sx, sy, tx, ty, w, c) in ((x, y, ex, ey, w1, c1), (ex, ey, hx, hy, w2, c2)):
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(sx, sy); ctx.line_to(tx, ty); ctx.set_source_rgb(*INK); ctx.set_line_width(w + 10); ctx.stroke()
    for (sx, sy, tx, ty, w, c) in ((x, y, ex, ey, w1, c1), (ex, ey, hx, hy, w2, c2)):
        ctx.move_to(sx, sy); ctx.line_to(tx, ty); ctx.set_source_rgb(*rgb(c)); ctx.set_line_width(w); ctx.stroke()
    if split:
        L, col = split; px, py = x + math.sin(r1) * L, y + math.cos(r1) * L
        ctx.move_to(x, y); ctx.line_to(px, py); ctx.set_source_rgb(*INK); ctx.set_line_width(w1 + 24); ctx.stroke()
        ctx.move_to(x, y); ctx.line_to(px, py); ctx.set_source_rgb(*rgb(col)); ctx.set_line_width(w1 + 14); ctx.stroke()
    return (ex, ey), (hx, hy), r2


def draw_mouth(ctx, mx, my, w, o, shape, lip='#3B1B1C', inner='#5A1E22', tongue='#E0707A', teeth=True):
    """o: 0 closed .. 1 wide open. shape: 0 normal, 1 'O' (round), -1 smile/wide. Clean drawn mouth, no pasting."""
    ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    o = max(0., min(1., o))
    if o < .06:   # closed: a soft smile line
        ctx.move_to(mx - w * .5, my - w * .05); ctx.curve_to(mx - w * .2, my + w * .18, mx + w * .2, my + w * .18, mx + w * .5, my - w * .05)
        ctx.set_source_rgb(*rgb(lip)); ctx.set_line_width(max(4, w * .09)); ctx.stroke(); return
    ww = w * (1 - .42 * max(shape, 0) + .12 * max(-shape, 0)) * (.75 + .25 * o)
    hh = w * (.12 + .62 * o) * (1 + .25 * max(shape, 0))
    ctx.save()
    ctx.move_to(mx - ww / 2, my)
    ctx.curve_to(mx - ww / 2, my - hh * .35, mx + ww / 2, my - hh * .35, mx + ww / 2, my)
    ctx.curve_to(mx + ww / 2, my + hh * 1.0, mx - ww / 2, my + hh * 1.0, mx - ww / 2, my)
    ctx.close_path()
    path = ctx.copy_path()
    ctx.set_source_rgb(*rgb(inner)); ctx.fill_preserve(); ctx.clip()
    if teeth and o > .25:
        rrect(ctx, mx - ww * .35, my - hh * .3, ww * .7, hh * .28, 6); ctx.set_source_rgb(.97, .96, .93); ctx.fill()
    ellipse(ctx, mx, my + hh * .78, ww * .32, hh * .32); ctx.set_source_rgb(*rgb(tongue)); ctx.fill()
    ctx.restore()
    ctx.new_path(); ctx.append_path(path); ctx.set_source_rgb(*rgb(lip)); ctx.set_line_width(max(4, w * .08)); ctx.stroke()


def draw_eye(ctx, ex, ey, rx, ry, look, blink, wide, squint, fur, iris='#6B3E1E'):
    rx *= (.9 + .1 * wide); ry *= wide * (1 - .35 * squint)
    ellipse(ctx, ex, ey, rx, ry); fill_stroke(ctx, (.99, .99, .98), 4)
    ctx.save(); ellipse(ctx, ex, ey, rx, ry); ctx.clip()
    ix, iy = ex + look[0] * rx * .4, ey + look[1] * ry * .35
    ellipse(ctx, ix, iy, rx * .62, rx * .66); ctx.set_source_rgb(*rgb(iris)); ctx.fill()
    ellipse(ctx, ix, iy, rx * .32, rx * .34); ctx.set_source_rgb(.08, .06, .05); ctx.fill()
    ellipse(ctx, ix - rx * .18, iy - rx * .2, rx * .13, rx * .13); ctx.set_source_rgb(1, 1, 1); ctx.fill()
    lid = max(blink, squint * .45)
    if lid > 0.01:
        ctx.rectangle(ex - rx - 4, ey - ry - 4, rx * 2 + 8, (ry * 2 + 8) * lid); ctx.set_source_rgb(*rgb(fur)); ctx.fill()
        ctx.move_to(ex - rx, ey - ry + (ry * 2) * lid); ctx.line_to(ex + rx, ey - ry + (ry * 2) * lid)
        ctx.set_source_rgb(*INK); ctx.set_line_width(4); ctx.stroke()
    ctx.restore()
    ellipse(ctx, ex, ey, rx, ry); ctx.set_source_rgb(*INK); ctx.set_line_width(4); ctx.stroke()


def prop(ctx, name, x, y, ang):
    ctx.save(); ctx.translate(x, y); ctx.rotate(ang)
    if name == 'bottle':
        rrect(ctx, -22, -10, 44, 120, 14); fill_stroke(ctx, '#6A3A1C', 4)
        rrect(ctx, -9, -58, 18, 52, 6); fill_stroke(ctx, '#6A3A1C', 4)
        rrect(ctx, -14, 20, 28, 40, 4); ctx.set_source_rgb(*rgb('#E9D8A6')); ctx.fill()
    elif name == 'money':
        ctx.rotate(-.5); rrect(ctx, -10, -40, 70, 44, 5); fill_stroke(ctx, '#7DB36A', 4)
        rrect(ctx, 0, -32, 50, 28, 4); ctx.set_source_rgb(*rgb('#A9D394')); ctx.fill()
    ctx.restore()


def hand(ctx, x, y, r, col):
    ellipse(ctx, x, y, r, r * .92); fill_stroke(ctx, col, 4)


# ---------------------------------------------------------------- Tobi the donkey
def donkey(ctx, p):
    S, f = p['s'], p['face']
    ctx.save(); ctx.translate(p['x'], p['y'] - p.get('bounce', 0)); ctx.scale(S * f, S)
    FUR, MUZ, POLO, APRON, PANTS, SHOE = '#8D8A92', '#CEC8C4', '#F2937A', '#2D3549', '#232328', '#6E4A2E'
    sit = p['sit']; hipy = -425 + 190 * sit
    # legs (back then front); sitting bends knees forward
    for side, lg in ((-1, p['bl']), (1, p['fl'])):
        hx = side * 50
        a1 = lg[0] + 82 * sit; a2 = lg[1] - 82 * sit
        k, ft, r2 = limb(ctx, hx, hipy, a1, a2, 205, 200, 82, 74, PANTS, PANTS)
        ellipse(ctx, ft[0] + 30, ft[1] + 12, 58, 28); fill_stroke(ctx, SHOE, 4)
    if sit > .5:
        rrect(ctx, -150, hipy - 10, 300, 40, 12); fill_stroke(ctx, PANTS, 5)
    # upper body rotates at the hip
    ctx.save(); ctx.translate(0, hipy); ctx.rotate(math.radians(p['lean'])); ctx.translate(0, -hipy)
    top = hipy - 330
    def back_arm():
        sh = (-95, top + 35); a = p['ba']
        e, hnd, r2 = limb(ctx, sh[0], sh[1], a[0], a[1], 165, 160, 56, 50, FUR, FUR, split=(70, POLO))
        if p['hold_b']: prop(ctx, p['hold_b'], hnd[0], hnd[1], r2 + math.pi)
        hand(ctx, hnd[0], hnd[1], 34, '#77747C')
    back_arm()
    # torso: polo
    ctx.move_to(-130, top + 20); ctx.curve_to(-140, top - 10, 140, top - 10, 130, top + 20)
    ctx.line_to(115, hipy + 10); ctx.curve_to(60, hipy + 30, -60, hipy + 30, -115, hipy + 10); ctx.close_path()
    fill_stroke(ctx, POLO, 6)
    # collar
    ctx.move_to(-45, top - 2); ctx.line_to(0, top + 45); ctx.line_to(45, top - 2); fill_stroke(ctx, '#E57E66', 4)
    # apron with strap
    ctx.move_to(-95, top + 140); ctx.line_to(95, top + 140); ctx.line_to(108, hipy + 120); ctx.line_to(-108, hipy + 120); ctx.close_path()
    fill_stroke(ctx, APRON, 5)
    ctx.move_to(-85, top + 140); ctx.line_to(60, top + 5); ctx.set_source_rgb(*INK); ctx.set_line_width(32); ctx.stroke()
    ctx.move_to(-85, top + 140); ctx.line_to(60, top + 5); ctx.set_source_rgb(*rgb(APRON)); ctx.set_line_width(22); ctx.stroke()
    rrect(ctx, -40, hipy - 60, 80, 55, 8); fill_stroke(ctx, '#3A4560', 4)   # pocket
    # head (tilts about the neck)
    ctx.save(); nx, ny = 10, top - 5
    ctx.translate(nx, ny); ctx.rotate(math.radians(p['tilt'] + p.get('talk', 0))); ctx.translate(-nx, -ny)
    ctx.move_to(-38, top + 10); ctx.line_to(-30, top - 90); ctx.line_to(50, top - 90); ctx.line_to(55, top + 10); fill_stroke(ctx, FUR, 5)
    hcx, hcy = 25, top - 190
    for ex_, rot in ((-45, -14), (70, 16)):   # ears behind the beanie
        ellipse(ctx, hcx + ex_, hcy - 205, 38, 115, rot); fill_stroke(ctx, FUR, 5)
        ellipse(ctx, hcx + ex_, hcy - 198, 20, 85, rot); ctx.set_source_rgb(*rgb('#D8A2A2')); ctx.fill()
    ellipse(ctx, hcx, hcy, 118, 150, -8); fill_stroke(ctx, FUR, 6)                                   # head
    tw = 24 * p['turn']   # 2026-12-15 test 3: the face turns toward the other character
    ellipse(ctx, hcx + 40 + tw, hcy + 95, 95, 74, -10); fill_stroke(ctx, MUZ, 5)                      # muzzle
    for nx_ in (10, 78):
        ellipse(ctx, hcx + nx_ + tw * 1.2, hcy + 78, 13, 9, -10); ctx.set_source_rgb(*rgb('#3A2B2A')); ctx.fill()
    # beanie
    ctx.move_to(hcx - 122, hcy - 95); ctx.curve_to(hcx - 115, hcy - 245, hcx + 120, hcy - 255, hcx + 122, hcy - 105)
    ctx.close_path(); fill_stroke(ctx, '#4C4F58', 6)
    rrect(ctx, hcx - 126, hcy - 130, 252, 48, 18); fill_stroke(ctx, '#565A64', 5)
    ctx.set_source_rgb(*rgb('#3E4148')); ctx.set_line_width(4)
    for i in range(-5, 6):
        ctx.move_to(hcx + i * 21, hcy - 125); ctx.line_to(hcx + i * 21, hcy - 87); ctx.stroke()
    # eyes and brows
    for ex_, br in ((-25, p['brow']), (65, p['brow2'] if p['brow2'] is not None else p['brow'])):
        draw_eye(ctx, hcx + ex_ + tw * .8, hcy - 2, 30 * (1 - .12 * p['turn'] * (ex_ < 0)), 36, p['look'], p['blink'], p['wide'], p['squint'], FUR)
        ctx.move_to(hcx + ex_ + tw * .8 - 28, hcy - 52 - 14 * br + 4 * (ex_ < 0)); ctx.line_to(hcx + ex_ + tw * .8 + 26, hcy - 56 - 14 * br - 6 * (ex_ < 0))
        ctx.set_source_rgb(*rgb('#3D3940')); ctx.set_line_width(11); ctx.stroke()
    draw_mouth(ctx, hcx + 44 + tw * 1.2, hcy + 135, 82, p['mouth'], p['mshape'])
    ctx.restore()
    # front arm on top
    sh = (100, top + 35); a = p['fa']
    e, hnd, r2 = limb(ctx, sh[0], sh[1], a[0], a[1], 165, 160, 56, 50, FUR, FUR, split=(70, POLO))
    if p['hold_f']: prop(ctx, p['hold_f'], hnd[0], hnd[1], r2 + math.pi)
    hand(ctx, hnd[0], hnd[1], 34, '#77747C')
    ctx.restore(); ctx.restore()


# ---------------------------------------------------------------- Kidu the goat kid
def goat(ctx, p):
    S, f = p['s'], p['face']
    ctx.save(); ctx.translate(p['x'], p['y'] - p.get('bounce', 0)); ctx.scale(S * f, S)
    FUR, JACKET, SHIRT, JEANS, SHOE = '#F4F0EA', '#A29E99', '#6F737A', '#4C6F98', '#B8834C'
    sit = p['sit']; hipy = -300 + 130 * sit
    for side, lg in ((-1, p['bl']), (1, p['fl'])):
        k, ft, r2 = limb(ctx, side * 34, hipy, lg[0] + 80 * sit, lg[1] - 80 * sit, 150, 145, 58, 52, JEANS, JEANS)
        ellipse(ctx, ft[0] + 18, ft[1] + 8, 40, 20); fill_stroke(ctx, SHOE, 4)
    ctx.save(); ctx.translate(0, hipy); ctx.rotate(math.radians(p['lean'])); ctx.translate(0, -hipy)
    top = hipy - 215
    a = p['ba']
    e, hnd, r2 = limb(ctx, -68, top + 25, a[0], a[1], 115, 105, 44, 40, JACKET, JACKET)
    if p['hold_b']: prop(ctx, p['hold_b'], hnd[0], hnd[1], r2 + math.pi)
    hand(ctx, hnd[0], hnd[1], 24, FUR)
    # shirt then open jacket
    rrect(ctx, -82, top - 5, 164, 235, 40); fill_stroke(ctx, SHIRT, 5)
    ctx.set_source_rgb(*rgb('#9DA2A8')); ctx.set_line_width(5)
    for i in range(4):
        y = top + 40 + i * 45; ctx.move_to(-30, y); ctx.line_to(-5, y); ctx.line_to(-5, y + 20); ctx.move_to(10, y + 10); ctx.line_to(35, y + 10); ctx.stroke()
    for side in (-1, 1):
        ctx.move_to(side * 30, top - 5); ctx.line_to(side * 92, top + 10); ctx.line_to(side * 98, hipy + 20)
        ctx.line_to(side * 22, hipy + 22); ctx.line_to(side * 14, top + 60); ctx.close_path(); fill_stroke(ctx, JACKET, 5)
    ctx.save(); nx, ny = 5, top
    ctx.translate(nx, ny); ctx.rotate(math.radians(p['tilt'] + p.get('talk', 0))); ctx.translate(-nx, -ny)
    hcx, hcy = 10, top - 115
    for side, rot in ((-1, -20), (1, 20)):   # floppy ears
        ellipse(ctx, hcx + side * 108, hcy - 20, 62, 26, rot * side); fill_stroke(ctx, FUR, 5)
        ellipse(ctx, hcx + side * 112, hcy - 20, 42, 14, rot * side); ctx.set_source_rgb(*rgb('#E6B38C')); ctx.fill()
    for side in (-1, 1):   # little horns
        ctx.move_to(hcx + side * 38, hcy - 88); ctx.curve_to(hcx + side * 45, hcy - 140, hcx + side * 70, hcy - 150, hcx + side * 82, hcy - 142)
        ctx.curve_to(hcx + side * 66, hcy - 128, hcx + side * 60, hcy - 108, hcx + side * 58, hcy - 82); ctx.close_path(); fill_stroke(ctx, '#C9A06C', 4)
    ellipse(ctx, hcx, hcy, 100, 104); fill_stroke(ctx, FUR, 6)
    ellipse(ctx, hcx - 50, hcy - 52, 30, 22, -20); ctx.set_source_rgb(*rgb('#D9B48E')); ctx.fill()   # patch
    tw = 22 * p['turn']
    ellipse(ctx, hcx + 8 + tw, hcy + 52, 58, 42); fill_stroke(ctx, '#F8E6DC', 4)                     # muzzle
    ellipse(ctx, hcx + 8 + tw * 1.2, hcy + 30, 14, 9); ctx.set_source_rgb(*rgb('#C98A8A')); ctx.fill()   # nose
    for ex_, br in ((-40, p['brow']), (50, p['brow2'] if p['brow2'] is not None else p['brow'])):
        draw_eye(ctx, hcx + ex_ + tw * .8, hcy - 12, 27 * (1 - .12 * p['turn'] * (ex_ < 0)), 32, p['look'], p['blink'], p['wide'], p['squint'], FUR)
        ctx.move_to(hcx + ex_ + tw * .8 - 22, hcy - 56 - 14 * br); ctx.line_to(hcx + ex_ + tw * .8 + 22, hcy - 60 - 14 * br)
        ctx.set_source_rgb(*rgb('#9C8A78')); ctx.set_line_width(8); ctx.stroke()
    draw_mouth(ctx, hcx + 8 + tw * 1.2, hcy + 62, 56, p['mouth'], p['mshape'])
    ctx.restore()
    a = p['fa']
    e, hnd, r2 = limb(ctx, 70, top + 25, a[0], a[1], 115, 105, 44, 40, JACKET, JACKET)
    if p['hold_f']: prop(ctx, p['hold_f'], hnd[0], hnd[1], r2 + math.pi)
    hand(ctx, hnd[0], hnd[1], 24, FUR)
    ctx.restore(); ctx.restore()
