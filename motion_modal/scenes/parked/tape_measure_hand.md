# Parked: the hand of the tape measure showcase (2026-12-19)

Renders 1 to 3 of the tape measure showcase opened and ended on the tape held in a simple hand. That broke the
owner's How It Ticks rule of 2026-12-15 ("don't put a person"; no people, no hands). The hand was taken out of
`motion_modal/scenes/tape_measure.py` and is kept here, not deleted. The render gate (`tools/ht3d_gate.py scan`)
refuses a scene that builds a hand, so this code cannot go back into a How It Ticks scene unless the owner changes
the rule. To bring it back then: paste the block after the hook section of the scene, add the two materials, and in
`update()` call `show(HAND, 1. if held(t) else 0.)` with `HAND.location = CASE.location`.

Materials:

    SKIN = mat("skin", (.86, .6, .45), .55); SLEEVE = mat("sleeve", (.1, .25, .6), .8, bump=.3)

Geometry (quotes changed to double quotes so the gate does not read this file as a scene):

    # ---------------- a simple hand holding the case (opening and ending only) ----------------
    HAND = empty("hand"); HAND.rotation_mode = "XYZ"
    adopt(box("palm", (0, 0, 0), (5.2, 3.2, 6.2), SKIN, 1.2, 2), HAND, (-4.2, 0, .4))
    for k in range(4):                                             # four fingers wrapped over the top of the case
        adopt(cyl("finger%d" % k, (0, 0, 0), .78, 6.0, SKIN, rot=(0, math.radians(90 - 12 * k), 0), verts=24, bevel=.7), HAND, (-.8, -1.35 + .9 * k, 3.6 - .25 * k))
        adopt(cyl("fingertip%d" % k, (0, 0, 0), .74, 2.6, SKIN, rot=(0, math.radians(25), 0), verts=24, bevel=.7), HAND, (2.6, -1.35 + .9 * k, 2.9 - .25 * k))
    adopt(cyl("thumb", (0, 0, 0), .95, 5.2, SKIN, rot=(0, math.radians(70), 0), verts=24, bevel=.9), HAND, (-.6, -2.3, -1.2))
    adopt(cyl("forearm", (0, 0, 0), 2.7, 30, SLEEVE, rot=(0, math.radians(72), 0), verts=40, bevel=1.0), HAND, (-19.5, 0, 5.2))
    adopt(cyl("wrist", (0, 0, 0), 2.3, 4.5, SKIN, rot=(0, math.radians(72), 0), verts=40, bevel=.9), HAND, (-7.4, 0, 1.3))
