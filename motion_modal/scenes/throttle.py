"""How It Ticks TOON test (owner 2026-12-14): the gas pedal is really an air pedal. Copies the LOOK of a flat cartoon
explainer: thick black outlines (Freestyle), flat cel colors, a warm beige tiled backdrop, side-on cutaways with hatched
cut faces, red arrows, snappy part motion and quick cuts (an orthographic camera). Big object first (the pedal), then the
micro secret (the throttle flap in the air pipe, the injector, the piston and crank, the wheel).
Part names steer tools/ht3d_parts_foley.py: airvalve = rushing air hiss, fueldrop = squirt, spark = the bang, lever = clacks,
crank/wheel = whir, mark/pulse/arrow = silent. Units: 1 = 10 cm. The picture plane is x (right) and z (up); the camera looks along +y. Script: scripts/ht3d/throttle.json"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ht3d_common import *  # noqa: F401,F403
import bmesh

sc, TL = setup(); at = timeline_at(TL); FPS = TL.get('fps', 24); END = TL['seconds']
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
sc.cycles.use_denoising = False; sc.cycles.samples = min(sc.cycles.samples, 16); sc.cycles.max_bounces = 0
sc.render.use_freestyle = True; sc.render.line_thickness_mode = 'ABSOLUTE'; sc.render.line_thickness = 3.2 * sc.render.resolution_percentage / 100 + .6
vl = sc.view_layers[0]; fs = vl.freestyle_settings; fs.crease_angle = math.radians(120)
ls = fs.linesets[0] if fs.linesets else fs.linesets.new('lines')
ls.select_by_collection = True; ls.collection_negation = 'EXCLUSIVE'
NOLINE = bpy.data.collections.new('noline'); sc.collection.children.link(NOLINE); ls.collection = NOLINE
ls.linestyle = ls.linestyle or bpy.data.linestyles.new('ink'); ls.linestyle.color = (0.04, 0.03, 0.03); ls.linestyle.thickness = 1.0
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (.91, .84, .7, 1)


def toon(name, col, shade=.72):
    """Flat cel color: lit side = col, shadow side = col * shade, decided by the face direction (no lights, no noise)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; n = nt.nodes
    for x in list(n): n.remove(x)
    out = n.new('ShaderNodeOutputMaterial'); em = n.new('ShaderNodeEmission'); geo = n.new('ShaderNodeNewGeometry')
    dot = n.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'; dot.inputs[1].default_value = (-.35, -.72, .6)
    ramp = n.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'CONSTANT'
    ramp.color_ramp.elements[0].color = (col[0] * shade, col[1] * shade, col[2] * shade, 1); ramp.color_ramp.elements[1].position = .25
    ramp.color_ramp.elements[1].color = (*col, 1)
    nt.links.new(geo.outputs['Normal'], dot.inputs[0]); nt.links.new(dot.outputs['Value'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], em.inputs['Color']); nt.links.new(em.outputs[0], out.inputs[0])
    return m


def hatch(name, base=(.86, .84, .8), line=(.42, .4, .38)):
    """Cut faces: diagonal hatch lines like a blueprint cutaway."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; n = nt.nodes
    for x in list(n): n.remove(x)
    out = n.new('ShaderNodeOutputMaterial'); em = n.new('ShaderNodeEmission'); tc = n.new('ShaderNodeTexCoord')
    wv = n.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'DIAGONAL'; wv.wave_profile = 'SAW'; wv.inputs['Scale'].default_value = 2.2
    ramp = n.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'CONSTANT'
    ramp.color_ramp.elements[0].color = (*base, 1); ramp.color_ramp.elements[1].position = .8; ramp.color_ramp.elements[1].color = (*line, 1)
    nt.links.new(tc.outputs['Object'], wv.inputs['Vector']); nt.links.new(wv.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], em.inputs['Color']); nt.links.new(em.outputs[0], out.inputs[0])
    return m


def tiles(name):
    """Warm beige tiles with darker grout (the backdrop)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; n = nt.nodes
    for x in list(n): n.remove(x)
    out = n.new('ShaderNodeOutputMaterial'); em = n.new('ShaderNodeEmission'); tc = n.new('ShaderNodeTexCoord'); mp = n.new('ShaderNodeMapping')
    mp.inputs['Rotation'].default_value = (math.radians(90), 0, 0)
    br = n.new('ShaderNodeTexBrick'); br.offset = 0; br.inputs['Scale'].default_value = .55; br.inputs['Mortar Size'].default_value = .018
    br.inputs['Color1'].default_value = (.93, .86, .72, 1); br.inputs['Color2'].default_value = (.9, .82, .67, 1); br.inputs['Mortar'].default_value = (.78, .68, .52, 1)
    br.inputs['Row Height'].default_value = 1.0; br.inputs['Brick Width'].default_value = 1.0
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], br.inputs['Vector'])
    nt.links.new(br.outputs['Color'], em.inputs['Color']); nt.links.new(em.outputs[0], out.inputs[0])
    return m


def shadow_mat():
    m = bpy.data.materials.new('shadow'); m.use_nodes = True; nt = m.node_tree; n = nt.nodes
    for x in list(n): n.remove(x)
    out = n.new('ShaderNodeOutputMaterial'); mix = n.new('ShaderNodeMixShader'); tr = n.new('ShaderNodeBsdfTransparent'); em = n.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (.35, .27, .18, 1); mix.inputs['Fac'].default_value = .45
    nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs[0])
    return m


BRASS = toon('brass', (.95, .66, .2)); RED = toon('red', (.88, .12, .1), .8); RUBBER = toon('rubber', (.17, .17, .19), .75); STEEL = toon('steel', (.66, .68, .72))
DARK = toon('dark', (.28, .29, .32)); ORANGE = toon('orange', (1., .55, .1), .85); AIRC = toon('air', (.6, .85, 1.), .9); AIRBG = toon('airbg', (.82, .92, .97), 1.)
GREEN = toon('green', (.2, .62, .35)); CHIP = toon('chip', (.12, .14, .16)); YEL = toon('yellow', (1., .86, .2), .9); TIRE = toon('tire', (.13, .13, .14), .8)
HATCH = hatch('hatch'); TILE = tiles('tile'); FLOORM = toon('floor', (.8, .66, .46), .9); SHADOW = shadow_mat(); LED = toon('led', (.2, 1., .4), 1.)


def flat(name, pts, depth, m, y=0., z_rot=0.):
    """A flat cartoon shape from a 2D outline in the x-z plane, extruded toward the camera."""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    vs = [bm.verts.new((x, y - depth / 2, z)) for x, z in pts]; f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, vec=(0, depth, 0), verts=[e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.data.materials.append(m); return o


def plate(name, x0, z0, x1, z1, m, depth=.6, y=0.):
    return box(name, ((x0 + x1) / 2, y, (z0 + z1) / 2), (x1 - x0, depth, z1 - z0), m, .0, 0)


def noline(o):
    for c in list(o.users_collection): c.objects.unlink(o)
    NOLINE.objects.link(o); return o


# ---------- backdrop and floor ----------
bd = plate('backdrop', -30, -10, 30, 30, TILE, .1, 3.); noline(bd)
plate('floor', -30, -6, 30, -1.95, FLOORM, 2.4, 1.)

# ---------- THE BIG OBJECT: the pedal (left) ----------
PIV = Vector((-6, 0, 3.2))
pedal = bpy.data.objects.new('pedal_lever', None); sc.collection.objects.link(pedal); pedal.location = PIV
arm = flat('pedal_arm', [(-.12, 0), (.12, 0), (.18, -2.5), (-.06, -2.5)], .35, DARK)
pad = flat('pedal_pad', [(-.6, -2.25), (.75, -2.4), (.8, -3.05), (-.55, -2.95)], .9, RUBBER)
for k in range(4):
    flat('pedal_rib%d' % k, [(-.45 + .3 * k, -2.42), (-.32 + .3 * k, -2.44), (-.29 + .3 * k, -2.9), (-.42 + .3 * k, -2.88)], .95, DARK)
hub = cyl('pedal_hub', (0, 0, 0), .32, .5, STEEL, (math.radians(90), 0, 0), 32)
for o in [arm, pad, hub] + [bpy.data.objects['pedal_rib%d' % k] for k in range(4)]:
    o.location = (o.location.x, o.location.y, o.location.z); o.parent = pedal
mount = plate('pedal_mount', -6.6, 3.2, -5.4, 4.0, HATCH, .5, .3)
cyl('pedal_shadow', (-5.8, 1.2, -1.95), 1.3, .05, SHADOW, (0, 0, 0), 48).scale = (1, .25, 1)
noline(bpy.data.objects['pedal_shadow'])

# ---------- THE SECRET: throttle body (air pipe with the flap) ----------
Z0 = 3.6; HW = .78   # channel centre and half height
plate('pipe_top', -3, Z0 + HW, 2.4, Z0 + HW + .3, HATCH); plate('pipe_bot', -3, Z0 - HW - .3, 2.4, Z0 - HW, HATCH)
noline(plate('pipe_air', -3, Z0 - HW, 2.4, Z0 + HW, AIRBG, .05, .5))
FLAPX = -.6
flap_piv = bpy.data.objects.new('flap_lever', None); sc.collection.objects.link(flap_piv); flap_piv.location = (FLAPX, 0, Z0)
flap = box('flap', (0, 0, 0), (.24, .5, HW * 2 - .06), BRASS, .0, 0); flap.parent = flap_piv
shaft = cyl('flap_shaft', (FLAPX, -.05, Z0), .12, .7, DARK, (math.radians(90), 0, 0), 24)
lever = box('lever', (0, .38, .55), (.14, .1, 1.1), RED, .0, 0); lever.parent = flap_piv
cv = bpy.data.curves.new('cable', 'CURVE'); cv.dimensions = '3D'; cv.bevel_depth = .045; sp = cv.splines.new('POLY'); sp.points.add(3)
CABLE = bpy.data.objects.new('cable', cv); sc.collection.objects.link(CABLE); CABLE.data.materials.append(DARK)
# injector and the little computer
plate('inj_body', .55, Z0 + HW + .3, 1.05, Z0 + HW + 1.1, STEEL, .5, -.1)
flat('inj_tip', [(.68, Z0 + HW + .32), (.92, Z0 + HW + .32), (.82, Z0 + HW - .2), (.78, Z0 + HW - .2)], .3, DARK)
plate('ecu', -.2, Z0 + 2.1, 1.8, Z0 + 3.1, GREEN, .5, -.1)
for k in range(3): plate('ecu_chip%d' % k, .05 + .55 * k, Z0 + 2.4, .45 + .55 * k, Z0 + 2.8, CHIP, .55, -.12)
led = cyl('ecu_led_pulse', (1.55, -.42, Z0 + 2.95), .09, .1, LED, (math.radians(90), 0, 0), 20)
cw = bpy.data.curves.new('wire', 'CURVE'); cw.dimensions = '3D'; cw.bevel_depth = .025; s2 = cw.splines.new('POLY'); s2.points.add(2)
for i, p in enumerate([(.8, -.1, Z0 + 2.1), (.8, -.1, Z0 + 1.6), (.8, -.1, Z0 + HW + 1.1)]): s2.points[i].co = (*p, 1)
wire = bpy.data.objects.new('wire', cw); sc.collection.objects.link(wire); wire.data.materials.append(RED)

# ---------- engine: cylinder, piston, rod, crank ----------
CX = 3.2; CL, CR = 2.4, 4.0
plate('cyl_left_lo', CL, .6, CL + .25, Z0 - HW, HATCH); plate('cyl_left_hi', CL, Z0 + HW, CL + .25, Z0 + HW + .9, HATCH)
plate('cyl_right', CR - .25, .6, CR, Z0 + HW + .9, HATCH); plate('cyl_head', CL, Z0 + HW + .9, CR, Z0 + HW + 1.25, HATCH)
noline(plate('cyl_air', CL + .25, .6, CR - .25, Z0 + HW + .9, AIRBG, .05, .5))
CRZ = -.4; CRR = .55; ROD = 3.6
piston = plate('piston', CL + .3, -.35, CR - .3, .35, STEEL, .55, 0)
crank = cyl('crank', (CX, -.1, CRZ), CRR + .2, .4, DARK, (math.radians(90), 0, 0), 48)
cpin = cyl('crank_pin', (0, -.35, 0), .12, .2, RED, (math.radians(90), 0, 0), 20)
rod = box('conrod_crank', (0, -.25, 0), (.22, .12, ROD), STEEL, .0, 0)
star = flat('spark_bang', [(math.cos(a) * (.55 if k % 2 == 0 else .22), math.sin(a) * (.55 if k % 2 == 0 else .22)) for k, a in enumerate([i * math.pi / 6 for i in range(12)])], .2, ORANGE, -.3)
starc = flat('spark_core', [(math.cos(a) * (.3 if k % 2 == 0 else .12), math.sin(a) * (.3 if k % 2 == 0 else .12)) for k, a in enumerate([i * math.pi / 6 + .26 for i in range(12)])], .25, YEL, -.4)

# ---------- the wheel ----------
WX, WZ, WR = 6.4, -.6, 1.3
wheel = bpy.data.objects.new('wheel', None); sc.collection.objects.link(wheel); wheel.location = (WX, 0, WZ)
tire = cyl('wheel_tire', (0, 0, 0), WR, .6, TIRE, (math.radians(90), 0, 0), 64); tire.parent = wheel
rim = cyl('wheel_rim', (0, -.1, 0), WR * .62, .6, STEEL, (math.radians(90), 0, 0), 48); rim.parent = wheel
for k in range(5):
    a = k * 2 * math.pi / 5; h = cyl('wheel_hole%d' % k, (math.cos(a) * WR * .38, -.2, math.sin(a) * WR * .38), .14, .4, DARK, (math.radians(90), 0, 0), 20); h.parent = wheel
cyl('wheel_shadow', (WX + .3, 1.2, -1.95), 1.8, .05, SHADOW, (0, 0, 0), 48).scale = (1, .25, 1); noline(bpy.data.objects['wheel_shadow'])
cb = bpy.data.curves.new('belt', 'CURVE'); cb.dimensions = '3D'; cb.bevel_depth = .05; s3 = cb.splines.new('POLY'); s3.points.add(1)
for i, p in enumerate([(CX, .1, CRZ - .1), (WX, .1, WZ - .1)]): s3.points[i].co = (*p, 1)
belt = bpy.data.objects.new('belt', cb); sc.collection.objects.link(belt); belt.data.materials.append(DARK)
SPEED = [plate('speedline_mark%d' % k, WX - WR - 1.9 + .3 * k, WZ + .7 - .7 * k, WX - WR - .35, WZ + .78 - .7 * k, DARK, .1, -.6) for k in range(3)]

# ---------- air particles and fuel drops ----------
N_AIR, N_FUEL = 34, 16
AIRP = []
for i in range(N_AIR):
    o = cyl('airvalve%d' % i, (0, -.2, 0), .075 + .04 * ((i * 7) % 3) / 2, .1, AIRC, (math.radians(90), 0, 0), 16); AIRP.append(o)
FUELP = [cyl('fueldrop%d' % i, (0, -.25, 0), .07, .1, ORANGE, (math.radians(90), 0, 0), 16) for i in range(N_FUEL)]

# ---------- red arrows ----------
def arrow(name, L=1.6):
    return flat(name, [(0, -.16), (L - .55, -.16), (L - .55, -.42), (L, 0), (L - .55, .42), (L - .55, .16), (0, .16)], .2, RED, -.8)
A_PRESS = arrow('arrow_press'); A_AIR = arrow('arrow_air'); A_FUEL = arrow('arrow_fuel', 1.2)

# ---------- motion: everything is a function of time ----------
def press(t):
    p = .45 * span(t, at('reveal', .3), at('reveal', .45)) * (1 - span(t, at('reveal', .8), at('reveal', .9)))
    p = max(p, span(t, at('press', .08), at('press', .25)) * (1 - span(t, at('release', .05), at('release', .14))))
    return p
def lag(fn, t, d):  # smooth follow, like air and engine catching up
    return sum(fn(t - d * k / 6) for k in range(7)) / 7
def air(t): return lag(press, t, .35)
def fuel(t): return lag(air, t, .25)
def power(t): return lag(fuel, t, .4)
NF = int(END * FPS) + 2
TRAV_A, TRAV_F, THETA = [0.], [0.], [0.]
for f in range(1, NF):
    t = f / FPS; TRAV_A.append(TRAV_A[-1] + (.25 + 6.5 * air(t)) / FPS); TRAV_F.append(TRAV_F[-1] + (.5 + 3.5 * fuel(t)) / FPS)
    THETA.append(THETA[-1] + 2 * math.pi * (.45 + 2.6 * power(t)) / FPS)
def idx(t): return max(0, min(NF - 1, int(round(t * FPS))))

def show(o, on, s=1.):
    k = max(0., min(1., on)) * s; o.scale = (k, k, k) if k > 0 else (1e-4, 1e-4, 1e-4)

SHOTS = {  # (centre x, centre z, view height)
    'pedal_close': (-5.8, .9, 4.6), 'pedal': (-6, 1.6, 7.2), 'cable': (-3.4, 2.4, 10.5), 'flap': (-.6, Z0, 4.2),
    'pipe': (.2, Z0 + .9, 7.6), 'fuel': (.8, Z0 + 1.2, 5.4), 'engine': (CX, 1.7, 8.6), 'wheel': (5.6, .3, 9.), 'drive': (4.6, 1.2, 11.5),
}
CUTS = [  # (beat, fraction, shot): each shot holds (with a slow push) until the next cut
    ('hook', 0, 'pedal_close'), ('hook', .55, 'pedal'), ('reveal', 0, 'cable'), ('flap', 0, 'flap'), ('flap', .55, 'pipe'),
    ('press', 0, 'cable'), ('press', .32, 'flap'), ('press', .7, 'pipe'), ('fuel', 0, 'fuel'), ('fuel', .6, 'pipe'),
    ('push', 0, 'engine'), ('speed', 0, 'wheel'), ('speed', .5, 'drive'), ('release', 0, 'cable'), ('release', .4, 'flap'),
    ('release', .72, 'pedal')]
PLAN = []
for k, (b, fr, name) in enumerate(CUTS):
    t0 = at(b, fr); t1 = at(*CUTS[k + 1][:2]) if k + 1 < len(CUTS) else END + 1
    PLAN += [(t0, name), (t1, name)]
cam_ob, tgt = camera(sc); cam_ob.data.type = 'ORTHO'; cam_ob.data.dof.use_dof = False; cam_ob.constraints.clear()
cam_ob.rotation_euler = (math.radians(90), 0, 0); bpy.data.objects.remove(tgt)

def cam_at(t):
    for (t0, a), (t1, b) in zip(PLAN, PLAN[1:]):
        if t <= t1:
            u = span(t, t0, t1) if a != b else (t - t0) / max(t1 - t0, 1e-6); A, B = SHOTS[a], SHOTS[b]
            c = [A[i] + (B[i] - A[i]) * u for i in range(3)]
            if a == b: c[2] *= 1 - .07 * u   # slow push in while a shot holds
            return c
    return SHOTS[PLAN[-1][1]]

def update(t):
    p = press(t); a, fu, pw = air(t), fuel(t), power(t)
    pedal.rotation_euler = (0, math.radians(-20 * p), 0)            # the pad swings forward and down
    ang = math.radians(90 - 78 * a); flap_piv.rotation_euler = (0, -(math.pi / 2 - ang), 0)
    ptop = pedal.matrix_world @ Vector((.0, -.2, -.7)); ltip = flap_piv.matrix_world @ Vector((0, .38, 1.08))
    for i, q in enumerate([ptop, ptop + Vector((1.2, 0, 1.4)), ltip + Vector((-1.4, 0, .9)), ltip]): sp.points[i].co = (*q, 1)
    # air dots: they only stream past the flap as far as it is open
    ta = TRAV_A[idx(t)]
    for i, o in enumerate(AIRP):
        u = ((ta * .9 + i * .37) % 5.6) / 5.6; x = -3 + 5.6 * u
        z = Z0 + (((i * 53) % 13) / 13 - .5) * HW * 1.6 + .08 * math.sin(t * 9 + i)
        visible = i / N_AIR < .18 + .82 * a if x > FLAPX else 1
        if x > CL + .25: x, z = CL + .25 + (x - CL - .25) * .6, z - (x - CL - .25) * .9
        o.location = (x, -.2, z); show(o, visible)
    tf = TRAV_F[idx(t)]
    for i, o in enumerate(FUELP):
        u = ((tf * .8 + i * .31) % 2.0) / 2.0
        o.location = (.8 + 1.4 * u, -.25, Z0 + HW - .2 - 1.1 * u * u); show(o, 1 if i / N_FUEL < fu * 1.05 else 0)
    led_on = fu > .15 and (math.sin(t * 2 * math.pi * 5) > 0); show(led, 1, 1.4 if led_on else .6)
    th = THETA[idx(t)]
    pin = Vector((CX + CRR * math.sin(th), -.35, CRZ + CRR * math.cos(th)))
    pz = CRZ + CRR * math.cos(th) + math.sqrt(ROD * ROD - (CRR * math.sin(th)) ** 2)
    piston.location = (CX, 0, pz + .35); cpin.location = pin
    mid = (pin + Vector((CX, -.35, pz))) / 2; rod.location = mid
    rod.rotation_euler = (0, math.atan2(CX - pin.x, pz - pin.z), 0)
    crank.rotation_euler = (math.radians(90), th, 0)
    ph = (th % (2 * math.pi)); bang = pw * max(0, 1 - ph / 1.1) if pw > .08 else 0
    for o, s in ((star, 1.), (starc, 1.)): o.location = (CX, -.3, pz + 1.35); show(o, bang, s * (1 + .4 * bang))
    wheel.rotation_euler = (0, th * .55, 0)
    for k, o in enumerate(SPEED): show(o, pw * span(t, at('speed', .05), at('speed', .2)) * (1 - span(t, at('release', .1), at('release', .3))))
    # red arrows point at the action
    A_PRESS.location = (-4.7, 0, .2); A_PRESS.rotation_euler = (0, math.radians(125), 0)
    show(A_PRESS, span(t, at('reveal', .25), at('reveal', .3)) * (1 - span(t, at('reveal', .6), at('reveal', .65))) + span(t, at('press', .02), at('press', .07)) * (1 - span(t, at('press', .3), at('press', .35))))
    A_AIR.location = (-2.9, 0, Z0); A_AIR.rotation_euler = (0, 0, 0)
    show(A_AIR, span(t, at('press', .35), at('press', .4)) * (1 - span(t, at('press', .95), at('fuel', .0))))
    A_FUEL.location = (1.9, 0, Z0 + 1.6); A_FUEL.rotation_euler = (0, math.radians(135), 0)
    show(A_FUEL, span(t, at('fuel', .2), at('fuel', .25)) * (1 - span(t, at('fuel', .7), at('fuel', .75))))
    cx, cz, hgt = cam_at(t)
    cam_ob.location = (cx, -20, cz); cam_ob.data.ortho_scale = hgt

render(sc, TL, update)
