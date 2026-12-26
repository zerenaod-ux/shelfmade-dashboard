"""How It Ticks: endings and pictures must differ from film to film (owner 2026-12-22). tools/ht3d_variety.py,
motion_modal/scenes/ht3d_camplan.py, tools/ht3d_gate.py. No Blender and no network needed."""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools')); sys.path.insert(0, str(ROOT / 'motion_modal' / 'scenes'))
import ht3d_variety as V
import ht3d_camplan as C
import ht3d_gate as G


def script(last, etype='consequence', idea='hero_orbit', before="It turns. That part has a name."):
    return {'topic': 't', 'beats': [{'action': 'a', 'say': 'A door weighs more than two people.'}, {'action': 'b', 'say': before}, {'action': 'c', 'say': last}],
            'ending_type': etype, 'visual_idea': idea}


def row(key, etype='payoff_image', idea='top_down', names=False, topic='old'):
    return {'topic': topic, 'key': key, 'ending_type': etype, 'visual_idea': idea, 'names_it': names}


def test_the_old_loop_ending_is_refused():
    bad = V.problems('t', script("You're not lifting the door. The spring is. Which is why"), [])
    assert any('RULE 1' in b for b in bad) and any('RULE 2' in b for b in bad)


def test_thats_why_and_near_copies_are_refused_anywhere_in_the_last_two_sentences():
    for line in ("That's why the door feels light.", "This is why it stays put. It never moves.", "And that's how a spring wins.", "Here’s why it works."):
        assert any('RULE 2' in b for b in V.problems('t', script(line), [])), line


def test_a_good_ending_passes():
    assert V.problems('t', script("Take it away, and no one hand moves this door again."), [row('so every')]) == []


def test_same_first_two_words_as_one_of_the_last_ten_is_refused_but_the_eleventh_is_forgotten():
    led = [row('take it')] + [row('k%d x' % i, etype=('number', 'contrast')[i % 2], idea=C.IDEAS[i % 6]) for i in range(9)]
    assert any('RULE 3' in b for b in V.problems('t', script("Take it away, and it falls."), led))
    assert not any('RULE 3' in b for b in V.problems('t', script("Take it away, and it falls."), led + [row('zz y', etype='number', idea='xray')]))


def test_ending_type_must_be_named_must_change_and_is_capped():
    assert any('RULE 4' in b for b in V.problems('t', script("It holds.", etype=None), []))
    assert any('film before' in b for b in V.problems('t', script("It holds.", etype='number'), [row('a b', etype='number')]))
    led = [row('k%d x' % i, etype='consequence') for i in range(4)] + [row('q q', etype='number')]
    assert any('4 times' in b for b in V.problems('t', script("It holds.", etype='consequence'), led))


def test_thats_a_naming_line_is_capped_at_three_in_ten():
    led = [row('k%d x' % i, names=True, etype=('number', 'contrast')[i % 2], idea=None) for i in range(3)]
    assert any('RULE 5' in b for b in V.problems('t', script("It holds on.", before="It turns. That's a torsion spring."), led))
    assert not any('RULE 5' in b for b in V.problems('t', script("It holds on.", before="It turns. Engineers call it a torsion spring."), led))


def test_visual_idea_must_be_named_and_not_one_of_the_last_five():
    assert any('RULE 6' in b for b in V.problems('t', script("It holds.", idea=None), []))
    led = [row('k%d x' % i, etype=('number', 'contrast')[i % 2], idea=C.IDEAS[i]) for i in range(6)]
    assert any('RULE 6' in b for b in V.problems('t', script("It holds.", idea=C.IDEAS[1]), led))        # used 5 films ago
    assert not any('RULE 6' in b for b in V.problems('t', script("It holds.", idea=C.IDEAS[0]), led))    # used 6 films ago


def test_a_remake_is_not_compared_with_its_own_old_row_and_style_tests_are_exempt():
    assert V.problems('t', script("Take it away, and it falls."), [row('take it', topic='t')]) == []
    s = script("Which is why"); s['style_test'] = 'x'
    assert V.problems('t', s, []) == []


def test_every_film_still_to_render_passes_in_queue_order_today():
    """The queued films, in the order content-engine's queue renders them (read 2026-12-22; order re-read 2026-12-24).
    2026-12-24: the three remakes left this list. Garage door and pull starter are made, and the differential remake is
    not in the render queue (data/scenes/ht3d-cpu-queue.json holds it as delivered). With differential (macro_flyby)
    still counted here, clothespin (macro_flyby) went red on Dec 24 once pocket_knife was in the ledger, although the
    real queue has no such clash."""
    # 2026-12-26: order re-read. roller_blind joined scissors at the end (both refused by the look gate, their scenes need
    # colour), mech_pencil moved before phone_buzz, and doorbell's camera idea is hero_orbit: on Dec 26 all five films
    # left were passed over at once (ht3d-daily run 51964427215) and the render queue stood still.
    order = ['pocket_knife', 'thermos', 'bottle_opener', 'clothespin', 'wheelbarrow', 'doorbell', 'mech_pencil', 'phone_buzz',
             'fountain_pen', 'desk_lamp', 'scissors', 'roller_blind']
    led = V.load_ledger(); rendered = {r['topic'] for r in led if r.get('visual_idea')}
    for t in order:
        if t in rendered: continue                    # already made under the new rules; the ledger holds it
        sc = V.load_script(t); bad = V.problems(t, sc, led)
        assert bad == [], (t, bad)
        assert len(' '.join(b['say'] for b in sc['beats']).split()) <= 170, t
        led = [r for r in led if r.get('topic') != t] + [V.facts(t, sc)]


def test_no_script_still_to_render_ends_on_the_loop_line():
    led = {r['topic'] for r in V.load_ledger()}
    for p in sorted((ROOT / 'scripts' / 'ht3d').glob('*.json')):
        sc = json.loads(p.read_text())
        if p.stem in led and not sc.get('visual_idea'): continue      # films already posted keep the words they were posted with
        if V.exempt(sc) or p.stem.startswith('stage_') or not sc.get('visual_idea'): continue
        assert not V.sentences(sc)[-1].lower().startswith('which is'), p.stem


def test_camera_every_film_has_a_real_push_in_and_a_final_pull_back():
    for idea in C.IDEAS + C.SCENE_IDEAS + (None,):
        for seed in range(6):
            for n, key in ((8, 6), (7, 3), (8, 0), (6, 5), (8, 7)):
                push, pull = C.size_ratio(key, n, 3, idea, seed)
                assert push >= C.PUSH_MIN and pull >= C.PULL_MIN, (idea, seed, n, key, push, pull)
    assert (C.PUSH_MIN, C.PULL_MIN) == (G.PUSH_MIN, G.PULL_MIN)       # the gate and the camera plan use the same lines
    assert set(C.IDEAS) == set(V.CAM_IDEAS) and set(C.SCENE_IDEAS) == set(V.SCENE_IDEAS)


def test_camera_films_move_differently():
    a = [C.factors(6, 8, 1, 3, 1., .66, 6, None, s)['dist'] for s in range(3)]
    assert len(set(a)) == 3                                           # the push depth changes with the film
    o = {C.factors(7, 8, 2, 3, 1., 1., 6, 'hero_orbit', s)['orbit'] for s in (0, 1)}
    assert o == {60., -60.}                                           # and the orbit turns either way
    assert C.factors(0, 8, 0, 3, 0., 0., 6, 'start_macro')['dist'] < .5 < C.factors(0, 8, 0, 3, 1., .33, 6, 'start_macro')['dist']
    assert C.factors(6, 8, 1, 3, .5, .5, 6, 'rack_focus')['fstop'] == 2.0 and C.factors(6, 8, 1, 3, .5, .5, 6, None)['fstop'] is None


def test_slow_motion_slows_the_middle_and_ends_in_step():
    t = [C.warp(10 + k * .25, 10, 16, 'slow_motion') for k in range(25)]
    assert all(b >= a for a, b in zip(t, t[1:])) and abs(t[-1] - 16) < 1e-9
    assert abs((C.warp(13.5, 10, 16, 'slow_motion') - C.warp(12.5, 10, 16, 'slow_motion')) - .4) < 1e-9
    assert C.warp(12.9, 10, 16, None) == 12.9


def test_gate_exposure_and_camera_line(tmp_path):
    assert G.stops_for(130) == 0 and G.stops_for(125) == 0 and G.stops_for(90) > .9 and G.stops_for(160) < 0
    assert .6 < G.stops_for(104) < .85 and .8 < G.stops_for(98) < 1.0       # the two measured cases of 2026-12-22 land near 130
    log = tmp_path / 'b.log'
    log.write_text('x\nCAMERA CHECK idea=xray key_beat=spring push_in=x2.14 pull_back=x1.70 widest_to_closest=x4.1\n')
    assert G.camera_check(log)[0] is True
    log.write_text('CAMERA CHECK idea=None key_beat=spring push_in=x1.20 pull_back=x1.70 widest_to_closest=x2\n')
    assert G.camera_check(log)[0] is False
    log.write_text('nothing')
    assert G.camera_check(log)[0] is None and G.camera_check(tmp_path / 'none.log')[0] is None


def test_wide_shots_stand_closer_and_the_opening_travels_in():
    """2026-12-22 12:26 PM CT: wide shots were small parts on an empty floor (differential remake, first 10 seconds)."""
    old = C.factors(3, 7, 0, 3, .5, .1, 2, 'hero_orbit', wide=False)['dist']
    new = C.factors(3, 7, 0, 3, .5, .1, 2, 'hero_orbit', wide=True)['dist']
    assert abs(new / old - C.WIDE_TIGHT) < 1e-9
    first, settled = (C.factors(0, 7, 0, 3, v, v / 3, 2, 'hero_orbit', wide=True)['dist'] for v in (0., 1.))
    assert first > settled and abs(settled - C.WIDE_TIGHT) < 1e-9          # the first shot moves in from frame 1
    a = C.factors(2, 7, 1, 3, .5, .5, 2, 'hero_orbit', wide=True)['dist']   # the key push-in keeps its own numbers
    b = C.factors(2, 7, 1, 3, .5, .5, 2, 'hero_orbit', wide=False)['dist']
    assert a == b
    for idea in C.IDEAS:                                                    # and the gate's two camera lines still hold
        for seed in range(6):
            push, pull = C.size_ratio(2, 7, 3, idea, seed)
            assert push >= C.PUSH_MIN and pull >= C.PULL_MIN


def test_see_through_covers_are_gone_in_close_ups():
    """Owner 2026-12-23: in a close-up the cover is fully gone, in a wide shot it is as the scene made it."""
    w = 10.
    assert C.clear_factor(w, w) == 1.                          # the widest shot
    assert C.clear_factor(w * 1.2, w) == 1.                    # still a wide shot
    assert C.clear_factor(w * C.CLEAR_FULL, w) == 0.           # a close-up
    assert C.clear_factor(w * 3, w) == 0.                      # a macro shot
    mid = C.clear_factor(w * (C.CLEAR_FROM + C.CLEAR_FULL) / 2, w)
    assert 0. < mid < 1.                                       # it fades, it does not pop
    assert C.clear_factor(5., 0) == 1.                         # nothing measured: leave the scene alone
