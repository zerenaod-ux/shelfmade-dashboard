"""How It Ticks 3D STAGE LIBRARY (idea D1, built 2026-12-20). A new scene starts from a finished, lit, lived-in place
instead of an object alone on a dark studio floor.

Why (views study 2026-12-19, studio-private shelfmade-dashboard/docs/HT3D.md): the four Shorts with 1000+ views opened on
a living everyday moment; the five under 160 views opened on a lone object in a dark studio. The owner rated the tape
measure film in its richer workshop "much better than the others" (Dec 19-20).

Usage in a scene (units are CENTIMETRES, like tape_measure.py):
    from ht3d_stages import stage
    S = stage(sc, 'workshop')        # or 'kitchen', 'garage'
    S['hero']                        # (x, y, z): the clear spot on the work surface where the machine goes
    S['clear']                       # radius in cm kept free of props around the hero spot
    S['shots']                       # a few named camera positions (pos, look, lens) that show the place well

Rules kept in every stage: no people, no hands (owner 2026-12-15); realistic and shiny; colour in the background (owner
2026-12-20 on render 4: "more colour and things in the background, less plain brown"); brightness is set for the REAL
renderer (Blender 4.2 on the runners), never judged on a local preview (Blender 5 reads ~50 of 255 brighter).

The workshop is the tape measure film's set, copied, not moved: tape_measure.py still builds its own set so its queued
full render is unchanged. Brightness of each stage: measured by the stage look check (scripts/ht3d/stage_<name>.json),
see HT3D.md "Stage library"."""
import math, os
import bpy
from ht3d_common import mat, prim, box, cyl, cone, ball, plastic, brushed, sky


def _lamp(loc, energy, col=(1., .75, .45), name='stage_lamp'):
    bpy.ops.object.light_add(type='POINT', location=loc); L = bpy.context.object
    L.data.energy = energy; L.data.color = col; L.name = name; return L


def _area(loc, energy, size, col, target, name):
    bpy.ops.object.empty_add(location=target); t = bpy.context.object; t.name = name + '_aim'
    bpy.ops.object.light_add(type='AREA', location=loc); L = bpy.context.object
    L.data.energy = energy; L.data.size = size; L.data.color = col; L.name = name
    L.constraints.new('TRACK_TO').target = t; return L


def _walls(col, w=220, d=90, wall_h=160, right=175):
    W = mat('stage_wall', col, .85)
    prim('plane', 'backwall', (0, 60, 140), (w, wall_h, 1), W, rot=(math.radians(90), 0, 0))
    prim('plane', 'leftwall', (-120, 0, 140), (d, wall_h, 1), W, rot=(math.radians(90), 0, math.radians(90)))
    prim('plane', 'rightwall', (right, 0, 140), (d, wall_h, 1), W, rot=(math.radians(90), 0, math.radians(-90)))
    return W


def workshop(sc):
    """Dark walnut bench, cool blue wall, pegboard with coloured tools, shelves of paint cans, a plant, a warm lamp, a window."""
    sky(sc, float(os.environ.get('SKY', '.026')), 38, 150)
    sc.view_settings.exposure = float(os.environ.get('EXPO', '-1.0'))
    BENCH = mat('bench', (.27, .15, .08), .45, coat=.3, bump=.15); PLANK = mat('plank', (.78, .6, .38), .55, coat=.15, bump=.2)
    WORK = mat('workpiece', (.86, .7, .48), .5, coat=.2, bump=.2); STEEL = brushed('st_steel', (.72, .73, .75), .22)
    DARK = mat('st_dark', (.02, .02, .02), .5); REDP = plastic('st_red', (.75, .08, .05), .35); YEL = plastic('st_yellow', (.95, .62, .02), .3)
    prim('plane', 'benchtop', (0, 0, 0), (220, 90, 1), BENCH)
    _walls((.36, .6, .68))
    box('shelf', (10, 56, 34), (120, 8, 1.6), PLANK, .2, 1)
    box('toolbox', (58, 40, 6), (26, 13, 12), REDP, .8, 2); box('toolbox_lid', (58, 40, 12.6), (27, 14, 1.6), DARK, .5, 2)
    cyl('mug', (-46, 36, 4.5), 4, 9, mat('mug', (.92, .92, .9), .2, coat=.5), verts=64, bevel=.3)
    box('offcut_a', (82, 22, 1.5), (26, 8, 3), WORK, .2, 1, rot=(0, 0, math.radians(14)))
    for k, (x, h, m) in enumerate(((-34, 9, REDP), (-22, 6, PLANK), (-10, 11, mat('jar', (.3, .55, .5), .2, coat=.6)), (30, 7, YEL), (44, 10, REDP))):
        cyl('shelf_thing%d' % k, (x, 56, 34.8 + h / 2), 2.6, h, m, verts=32, bevel=.3)
    box('pegboard', (-22, 59, 72), (96, 1.2, 56), mat('pegboard', (.88, .86, .8), .8, bump=.2), .1, 1)
    for k, (x, c) in enumerate(((-62, (.8, .1, .06)), (-56, (.06, .25, .8)), (-50, (.95, .7, .05)), (-44, (.1, .55, .2)))):
        cyl('driver_grip%d' % k, (x, 57.6, 80), 1.3, 8, plastic('drv%d' % k, c), verts=24, bevel=.2)
        cyl('driver_shaft%d' % k, (x, 57.6, 72), .35, 9, STEEL, verts=12)
    cyl('hammer_shaft', (-30, 57.6, 72), 1.1, 26, PLANK, verts=24, bevel=.2); box('hammer_top', (-30, 57.4, 86), (11, 2.6, 3.2), DARK, .3, 1)
    for k, (x, h) in enumerate(((-18, 18), (-13, 22), (-8, 26))):
        box('wrench%d' % k, (x, 57.8, 78 - h / 2 + 8), (2.2, .8, h), STEEL, .3, 1)
    box('shelf_b', (78, 56, 62), (60, 8, 1.6), PLANK, .2, 1)
    for k, (x, c) in enumerate(((58, (.08, .3, .85)), (68, (.95, .45, .05)), (78, (.92, .92, .9)), (88, (.15, .6, .35)))):
        cyl('paint_can%d' % k, (x, 56, 67.6), 4, 9.6, brushed('can%d' % k, (.75, .76, .78), .3), verts=48)
        cyl('paint_label%d' % k, (x, 56, 67), 4.06, 5, plastic('lab%d' % k, c), verts=48)
    cyl('plant_pot', (100, 56, 39), 3.4, 7, mat('terracotta', (.7, .3, .15), .7), verts=32, bevel=.3)
    LEAF = mat('leaf', (.12, .5, .12), .5, coat=.3)
    for k, (dx, dz, r) in enumerate(((0, 6, 4), (-2.6, 8.5, 3), (2.8, 8, 3.2), (0, 10.5, 2.6))):
        o = ball('plant_leaf%d' % k, LEAF, 24, r); o.location = (100 + dx, 56, 39 + dz)
    cyl('lamp_base', (-78, 34, 1), 6, 2, DARK, verts=48, bevel=.3); cyl('lamp_stem', (-78, 34, 15), .8, 28, DARK, verts=16)
    cone('lamp_shade', (-72, 30, 29), 6, 2.5, 8, mat('lamp_metal', (.05, .35, .3), .35, coat=.5), rot=(math.radians(-35), math.radians(30), 0))
    o = ball('lamp_bulb', mat('lamp_glow', (1., .75, .4), .3, emit=6.), 24, 2.2); o.location = (-71, 29, 26.5)
    _lamp((-70, 27, 24), 9000)
    prim('plane', 'window_glow', (-119, 10, 78), (28, 22, 1), mat('window', (.75, .88, 1.), .5, emit=2.5), rot=(math.radians(90), 0, math.radians(90)))
    box('rag', (-66, -12, .4), (16, 11, .8), mat('rag', (.75, .1, .12), .95, bump=.4), .3, 2, rot=(0, 0, math.radians(20)))
    return {'hero': (0, 0, 0), 'clear': 30,
            'shots': {'wide': ((10, -78, 30), (0, 10, 14), 30), 'low': ((-28, -40, 9), (0, 4, 6), 40), 'close': ((16, -44, 20), (0, 0, 12), 55)}}


def kitchen(sc):
    """Pale stone counter, sage tiles, white cabinets, a steel kettle, a fruit bowl, a wooden board, herbs, a window, a pendant."""
    sky(sc, float(os.environ.get('SKY', '.03')), 40, 120)
    sc.view_settings.exposure = float(os.environ.get('EXPO', '-1.0'))
    STONE = mat('counter_stone', (.82, .8, .76), .25, coat=.6, bump=.05); WOOD = mat('board_wood', (.62, .4, .2), .5, coat=.2, bump=.2)
    STEEL = brushed('k_steel', (.8, .8, .82), .18); WHITE = plastic('cabinet_white', (.9, .9, .88), .45)
    prim('plane', 'countertop', (0, 0, 0), (220, 90, 1), STONE)
    _walls((.86, .78, .62))                                                  # warm cream walls
    TILE = mat('tile', (.45, .62, .5), .2, coat=.8, bump=.1)                 # sage tiles: colour behind a steel machine
    for i in range(12):
        for j in range(4):
            box('tile_%d_%d' % (i, j), (-110 + i * 18.5, 59, 6 + j * 12.5), (18, .8, 12), TILE, .2, 0)
    for k, x in enumerate((-70, -20, 30, 80)):
        box('cabinet%d' % k, (x, 50, 98), (48, 20, 46), WHITE, .3, 1)
        cyl('cabinet_knob%d' % k, (x + 18, 39.6, 82), .9, 1.6, STEEL, rot=(math.radians(90), 0, 0), verts=24)
    cyl('kettle_body', (-62, 32, 10), 9, 20, STEEL, verts=64, bevel=1.)
    cone('kettle_lid', (-62, 32, 21), 7, 2, 3, STEEL, verts=64); o = ball('kettle_knob', plastic('k_black', (.03, .03, .03)), 24, 1.6); o.location = (-62, 32, 23.5)
    cyl('bowl', (70, 28, 3), 13, 6, mat('bowl', (.15, .3, .7), .2, coat=.7), verts=64, bevel=.8)
    for k, (dx, dy, c, r) in enumerate(((-4, 0, (.95, .55, .05), 4), (4, 2, (.85, .1, .08), 4.2), (0, -4, (.5, .75, .1), 3.8), (6, -5, (.95, .8, .1), 3.6))):
        o = ball('fruit%d' % k, plastic('fruit%d' % k, c, .3), 32, r); o.location = (70 + dx, 28 + dy, 7 + r * .6)
    box('cutting_board', (40, -6, .9), (34, 22, 1.8), WOOD, .4, 1, rot=(0, 0, math.radians(-10)))
    cyl('utensil_jar', (-90, 40, 8), 5, 16, mat('jar_glaze', (.7, .25, .15), .3, coat=.6), verts=48, bevel=.4)
    for k, dx in enumerate((-2, 0, 2.2)):
        cyl('spoon%d' % k, (-90 + dx, 40, 19), .5, 16, WOOD if k != 1 else STEEL, verts=12)
    cyl('herb_pot', (96, 46, 5), 5, 10, mat('herb_pot', (.92, .92, .9), .3, coat=.5), verts=48, bevel=.3)
    LEAF = mat('herb_leaf', (.15, .55, .15), .5, coat=.3)
    for k, (dx, dz, r) in enumerate(((0, 12, 4.5), (-3, 15, 3.2), (3, 14.5, 3.4))):
        o = ball('herb_leaf%d' % k, LEAF, 24, r); o.location = (96 + dx, 46, dz)
    prim('plane', 'window_glow', (-119, 10, 70), (36, 26, 1), mat('k_window', (.8, .9, 1.), .5, emit=3.), rot=(math.radians(90), 0, math.radians(90)))
    cyl('pendant_cord', (0, -5, 130), .3, 60, plastic('cord', (.05, .05, .05)), verts=8)
    cone('pendant_shade', (0, -5, 96), 12, 3, 10, mat('pendant', (.9, .55, .15), .3, coat=.6), verts=64)
    o = ball('pendant_bulb', mat('pendant_glow', (1., .8, .5), .3, emit=6.), 24, 2.6); o.location = (0, -5, 92)
    _lamp((0, -5, 90), 14000, (1., .8, .55), 'pendant_light')
    return {'hero': (0, 0, 0), 'clear': 30,
            'shots': {'wide': ((5, -78, 30), (0, 15, 14), 30), 'low': ((30, -42, 10), (0, 4, 7), 40), 'close': ((16, -44, 20), (0, 0, 12), 55)}}


def garage(sc):
    """Steel-top bench, grey block wall, a red tool chest, orange tools on a rack, a tyre, oil cans, a strip light, a window."""
    sky(sc, float(os.environ.get('SKY', '.026')), 30, 200)
    sc.view_settings.exposure = float(os.environ.get('EXPO', '-1.0'))
    TOP = brushed('bench_steel', (.55, .57, .6), .3); BLOCK = mat('blockwall', (.62, .64, .66), .9, bump=.3)
    RED = plastic('chest_red', (.75, .06, .04), .3); ORANGE = plastic('tool_orange', (1., .42, .03), .35); STEEL = brushed('g_steel', (.75, .76, .78), .22)
    RUB = mat('tyre_rubber', (.02, .02, .02), .8, bump=.3)
    prim('plane', 'benchtop', (0, 0, 0), (220, 90, 1), TOP)
    _walls((.62, .64, .66))
    for j in range(6):
        box('block_course%d' % j, (0, 59.5, 4 + j * 20), (220, .6, .6), mat('mortar%d' % j, (.5, .5, .5), .9), 0, 0)   # mortar lines
    box('rack', (-30, 58.5, 70), (90, 1, 40), mat('rack', (.2, .25, .3), .5, coat=.3), .1, 0)
    for k, x in enumerate((-66, -54, -42, -28, -14, 0)):
        h = (20, 24, 18, 26, 22, 16)[k]
        box('rack_tool%d' % k, (x, 57.5, 80 - h / 2), (3, 1, h), STEEL, .3, 1)
        box('rack_grip%d' % k, (x, 57.2, 80 + 3), (3.6, 1.8, 7), ORANGE, .4, 1)
    box('chest', (70, 38, 12), (40, 22, 24), RED, .6, 1)
    for j in range(3):
        box('chest_drawer%d' % j, (70, 26.8, 5 + j * 7.4), (36, .6, 6), mat('drawer_line%d' % j, (.45, .03, .02), .3), .2, 0)
        box('chest_pull%d' % j, (70, 26.2, 7.4 + j * 7.4), (12, 1, 1), STEEL, .3, 0)
    o = prim('torus', 'tyre', (104, 48, 22), (1, 1, 1), RUB, rot=(math.radians(90), 0, math.radians(20)), major_radius=18, minor_radius=6)
    for k, (x, c) in enumerate(((-80, (.1, .3, .75)), (-72, (.9, .75, .05)))):
        cyl('oil_can%d' % k, (x, 40, 8), 4, 16, brushed('oilcan%d' % k, c, .35), verts=48, bevel=.4)
    box('shelf', (60, 56, 60), (70, 8, 1.6), mat('g_shelf', (.3, .32, .35), .4), .2, 1)
    for k, (x, c) in enumerate(((40, (.85, .6, .3)), (56, (.2, .45, .75)), (72, (.75, .75, .7)), (86, (.3, .6, .3)))):
        box('shelf_box%d' % k, (x, 56, 66), (12, 8, 11), plastic('shelfbox%d' % k, c, .6), .4, 1)
    box('strip_light', (0, 20, 150), (120, 8, 2), mat('strip_glow', (.85, .92, 1.), .3, emit=8.), .1, 0)
    _area((0, -10, 140), 26000, 120, (.9, .95, 1.), (0, 10, 0), 'strip_area')
    prim('plane', 'window_glow', (-119, 10, 80), (30, 20, 1), mat('g_window', (.75, .85, 1.), .5, emit=2.5), rot=(math.radians(90), 0, math.radians(90)))
    box('shop_rag', (-50, -14, .4), (14, 10, .8), mat('shop_rag', (.2, .35, .75), .95, bump=.4), .3, 2, rot=(0, 0, math.radians(-15)))
    return {'hero': (0, 0, 0), 'clear': 30,
            'shots': {'wide': ((-10, -78, 30), (0, 12, 14), 30), 'low': ((26, -40, 9), (0, 4, 6), 40), 'close': ((16, -44, 20), (0, 0, 12), 55)}}


STAGES = {'workshop': workshop, 'kitchen': kitchen, 'garage': garage}


def stage(sc, name):
    return STAGES[name](sc)
