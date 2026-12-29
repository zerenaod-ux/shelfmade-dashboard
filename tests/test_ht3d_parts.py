"""2026-12-27: How It Ticks scenes from ready parts. The plan half (motion_modal/scenes/ht3d_parts.py) is pure Python:
the dry run must pass the real film and must catch each fault it exists for."""
import copy, json, os, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'motion_modal', 'scenes'))
import ht3d_parts as P  # noqa: E402


def film():
    return P.load('light_switch'), json.load(open(P.script_path('light_switch')))


class Parts(unittest.TestCase):
    def test_the_real_film_has_no_problem(self):
        scene, script = film()
        self.assertEqual(P.check(scene, script, 'light_switch'), [])

    def test_every_beat_gets_a_shot_with_its_parts_inside(self):
        scene, script = film(); shots, report, problems = P.plan(scene, script, 'light_switch')
        self.assertEqual(sorted(shots), sorted(scene['order'])); self.assertEqual(len(report), 8)

    def test_a_hand_is_refused_and_a_handle_is_not(self):
        scene, script = film(); bad = copy.deepcopy(scene)
        bad['parts'].append({'name': 'left_hand', 'kind': 'ball', 'at': [0.2, 0, 0.1], 'r': 0.01, 'mat': 'red'})
        self.assertTrue(any('left_hand' in x and 'no people' in x for x in P.check(bad, script, 'light_switch')))
        self.assertFalse(any('lever_handle' in x for x in P.check(scene, script, 'light_switch')))
        ok = copy.deepcopy(scene); ok['parts'].append({'name': 'lever_arm', 'kind': 'ball', 'at': [0.2, 0, 0.1], 'r': 0.01, 'mat': 'red'})
        self.assertFalse(any('lever_arm' in x and 'no people' in x for x in P.check(ok, script, 'light_switch')))   # a machine has arms

    def test_a_part_inside_another_is_found(self):
        scene, script = film(); bad = copy.deepcopy(scene)
        bad['parts'].append({'name': 'stray_block', 'kind': 'box', 'at': [0, 0, 0.004], 'size': [0.01, 0.01, 0.004], 'mat': 'red'})
        self.assertTrue(any('stray_block' in x and 'inside base_plate' in x for x in P.check(bad, script, 'light_switch')))

    def test_a_wall_in_front_of_the_spring_is_found_or_avoided(self):
        scene, script = film(); bad = copy.deepcopy(scene)
        # a closed box round the spring: no side is free
        for i, (at, size) in enumerate([([0, -0.012, 0.03], [0.03, 0.002, 0.03]), ([0.012, 0, 0.03], [0.002, 0.03, 0.03]), ([-0.012, 0, 0.03], [0.002, 0.03, 0.03]),
                                        ([0, 0, 0.047], [0.03, 0.03, 0.002])]):
            bad['parts'].append({'name': 'shell_%d' % i, 'kind': 'box', 'at': at, 'size': size, 'mat': 'wall', 'touches': ['lever_handle', 'lever_axle', 'snap_spring', 'strip_bar']})
        self.assertTrue(any('beat spring' in x and 'stands between the camera' in x for x in P.check(bad, script, 'light_switch')))

    def test_grey_on_grey_is_refused(self):
        # the first film the writer made (stapler, look-only 52191771678) was grey blocks on a grey-blue floor
        scene, script = film(); bad = copy.deepcopy(scene); bad['studio']['floor'] = [0.25, 0.28, 0.35]
        for m in ('brass', 'red', 'wall'): bad['materials'][m]['col'] = [0.5, 0.5, 0.55]
        probs = P.check(bad, script, 'light_switch')
        self.assertTrue(any(x.startswith('colour: the studio "floor"') for x in probs)); self.assertTrue(any('strongly coloured' in x for x in probs))

    def test_the_whole_machine_is_big_in_the_opening(self):
        # first real frames (look-only 52191505473): the machine was a small thing on a big floor in the first beat
        scene, script = film(); shots, report, problems = P.plan(scene, script, 'light_switch')
        first = report[0]; self.assertIn('whole', first)
        low = int(first.split('fills')[1].split('%')[0]); self.assertGreaterEqual(low, 50)

    def test_a_script_beat_without_a_description_is_found(self):
        scene, script = film(); bad = copy.deepcopy(scene); del bad['beats']['snap']
        self.assertIn('beat snap is not described', P.check(bad, script, 'light_switch'))

    def test_moves(self):
        scene, _ = film(); order = scene['order']
        at = lambda b, f: order.index(b) * 5. + 5. * f          # every beat 5 seconds
        mid = lambda b: at(b, .5)
        self.assertEqual(P.state(scene, at, mid('contacts'))['spark_ball']['seen'], 0.)       # a spark only flashes
        self.assertEqual(P.state(scene, at, mid('fail_slow'))['spark_ball']['seen'], 1.)
        self.assertEqual(P.state(scene, at, mid('lever'))['spark_ball']['seen'], 0.)
        self.assertEqual(P.state(scene, at, mid('contacts'))['lever']['seen'], 0.)            # the lever arrives in its beat
        self.assertEqual(P.state(scene, at, mid('center'))['lever']['seen'], 1.)
        self.assertAlmostEqual(P.state(scene, at, at('snap', .5))['strip']['rot'][1], -20., places=3)   # thrown open, stays
        self.assertAlmostEqual(P.state(scene, at, at('loop', .5))['strip']['rot'][1], 0., places=3)      # closed again in the loop
        self.assertAlmostEqual(P.state(scene, at, at('fail_slow', .995))['strip']['rot'][1], 0., delta=.2)  # a move without "stay" goes back
        self.assertEqual(P.state(scene, at, at('snap', .5))['lamp_light']['seen'], 0.)        # the light is off while the strip is open
        self.assertEqual(P.state(scene, at, at('loop', .5))['lamp_light']['seen'], 1.)

    def test_camera_numbers_match_the_film_camera(self):
        # the key beat's push-in and the last pull-back, as ht3d_camplan.size_ratio gives them to the gate
        import ht3d_camplan as C
        scene, script = film(); order = scene['order']; key = order.index('center'); seed = C.seed_of('light_switch')
        shot = ((0, -1.06, .3), (0, -1., .3), (0, 0, .3), 50.)
        size = lambda bi, si, v: (lambda c: c[2] / P.length(P.sub(c[0], c[1])))(P.camera_at(shot, bi, len(order), si, v, key, script['visual_idea'], seed))
        push = [size(key, 1, k / 40.) for k in range(41)]
        self.assertGreaterEqual(max(push) / min(push), C.PUSH_MIN)


if __name__ == '__main__':
    unittest.main()


def test_a_part_hanging_in_the_air_is_refused_and_a_glow_is_let_off():
    """Check 10 (2026-12-29): soap_pump's first sunny-world look showed parts hanging over the table."""
    import sys, os
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'motion_modal', 'scenes'))
    import ht3d_parts as P
    sc = {'materials': {'a': {'kind': 'plastic', 'col': [1, 0, 0]}, 'g': {'kind': 'glow', 'col': [1, 1, 0]}, 'x': {'kind': 'xray', 'col': [1, 1, 1]}},
          'order': ['one'], 'beats': {'one': {'moves': []}},
          'parts': [{'name': 'base', 'kind': 'box', 'at': [0, 0, .01], 'size': [.1, .1, .02], 'mat': 'a'},
                    {'name': 'post', 'kind': 'box', 'at': [0, 0, .0505], 'size': [.01, .01, .06], 'mat': 'a'},
                    {'name': 'shell', 'kind': 'box', 'at': [0, 0, .10], 'size': [.02, .02, .03], 'mat': 'x', 'cover': True},
                    {'name': 'lost', 'kind': 'box', 'at': [0, 0, .13], 'size': [.02, .02, .02], 'mat': 'a'},
                    {'name': 'spark', 'kind': 'ball', 'at': [.2, 0, .2], 'r': .005, 'mat': 'g'}]}
    solid = [p for p in sc['parts'] if not P.is_cover(sc, p)]
    out = P.floating(sc, solid)
    assert len(out) == 1 and 'lost hangs in the air' in out[0]          # joined only by a see-through shell: that does not count
    sc['parts'][3]['at'] = [0, 0, .0915]                                # now it sits on the post
    assert P.floating(sc, [p for p in sc['parts'] if not P.is_cover(sc, p)]) == []
