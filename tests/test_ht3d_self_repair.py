"""How It Ticks self-repair (2026-12-26): tools/ht3d_repair.py, motion_modal/scenes/ht3d_recolor.py, the LOOK_JSON result of
tools/ht3d_gate.py and the wiring in ht3d-film-cpu.yml. Offline, no Blender, no ffmpeg: pictures are made-up bytes (and one set of real doorbell pictures, see the fixture) and the
renderer and the gate are stand-ins. Every number a test checks is written in the test."""
import json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools')); sys.path.insert(0, str(ROOT / 'motion_modal' / 'scenes'))
import ht3d_repair as H          # noqa: E402
import ht3d_recolor as R         # noqa: E402
import ht3d_gate as G            # noqa: E402

FIX = json.loads((ROOT / 'tests' / 'fixtures' / 'ht3d_self_repair.json').read_text())


def px(*cols):
    return bytes(v for c in cols for v in c)


def info(name, col, **kw):
    d = {'name': name, 'col': list(col), 'now': list(col), 'metal': 0., 'emit': 0., 'glass': 0., 'alpha': 1.}; d.update(kw); return d


def idmap(mats, on_floor=()):
    cols = R.id_colors(len(mats))
    return {'topic': 't', 'tolerance': R.id_tolerance(len(mats)), 'floor_z': 0., 'on_floor': list(on_floor),
            'materials': {m['name']: dict(m, id=list(c)) for m, c in zip(mats, cols)}}


def st(share, sat, luma, frames=8, most=None):
    return {'share': share, 'sat': sat, 'luma': luma, 'frames': frames, 'most': most or share}


# ---------- ID colours ----------
def test_id_colours_are_far_apart_and_never_black():
    for n in (1, 8, 27, 60, 125, 200):
        c = R.id_colors(n); tol = R.id_tolerance(n)
        assert len(c) == n and len(set(c)) == n
        assert all(min(x) >= 40 for x in c)                       # black is the empty background
        gap = min(max(abs(a[i] - b[i]) for i in range(3)) for k, a in enumerate(c) for b in c[k + 1:]) if n > 1 else 255
        assert gap > 2 * tol                                      # two materials can never be taken for each other


def test_id_colour_survives_the_trip_through_linear_light():
    for v in (40, 90, 140, 190, 240):
        assert abs(R.linear_to_srgb(R.srgb_to_linear(v)) - v) < .01


# ---------- counting pixels ----------
def test_count_frame_counts_pixels_per_material_and_measures_the_real_frame_under_them():
    table = {(240, 40, 40): 'wall', (40, 240, 40): 'part'}
    idb = px((240, 40, 40), (240, 40, 40), (240, 40, 40), (40, 240, 40), (0, 0, 0), (236, 44, 38), (128, 128, 128), (40, 240, 40))
    real = px((200, 200, 200), (200, 200, 200), (200, 200, 200), (255, 0, 0), (9, 9, 9), (200, 200, 200), (1, 2, 3), (255, 0, 0))
    out, n = H.count_frame(idb, real, table, 20)
    assert n == 8
    assert out['wall'][0] == 4          # three exact pixels and one within the tolerance
    assert out['part'][0] == 2
    assert out[''][0] == 1              # background
    assert out['?'][0] == 1             # a colour that is no material's: counted, never given to a material
    assert abs(out['wall'][2] / 4) < .01                          # a grey wall has saturation 0
    assert out['part'][2] / 2 > 100                               # pure red is strongly coloured


def test_count_frame_refuses_pictures_of_different_size():
    try: H.count_frame(px((1, 1, 1)), px((1, 1, 1), (2, 2, 2)), {}, 10)
    except ValueError: return
    assert False


def test_combine_gives_every_frame_the_same_weight():
    a = ({'wall': [90, 90 * 100., 90 * 4.], 'part': [10, 10 * 50., 10 * 60.]}, 100)
    b = ({'wall': [10, 10 * 100., 10 * 4.], 'part': [90, 90 * 50., 90 * 60.]}, 100)
    stats, (y, s) = H.combine([a, b])
    assert stats['wall']['share'] == .5 and stats['part']['share'] == .5
    assert stats['wall']['sat'] == 4. and stats['part']['luma'] == 50.
    assert stats['wall']['most'] == .9 and stats['wall']['frames'] == 2
    assert y == 75. and s == 32.


def test_yuv_matches_the_gate_scale():
    assert [round(v) for v in H.yuv(255, 255, 255)] == [235, 0]
    assert [round(v) for v in H.yuv(0, 0, 0)] == [16, 0]
    assert 100 < H.yuv(255, 0, 0)[1] < 140


# ---------- what may be repainted ----------
def test_protected_materials_keep_their_colour():
    words = H.script_words({'title': 'Why a Doorbell Goes Ding Dong', 'beats': [{'say': 'Press the button and the plunger hits two bars on the wall.'}],
                            'keywords': [{'word': 'solenoid'}], 'description': 'A coil pulls a plunger.\n\nSources:\nWikipedia, Felt'})
    assert H.protected('steel', info('steel', (.7, .7, .7), metal=1.), words) == 'metal'
    assert H.protected('current', info('current', (.3, .7, 1.), emit=2.5), words) == 'glows'
    assert H.protected('roller', info('roller', (.9, .9, .95), alpha=.25), words) == 'see-through'
    assert H.protected('lens', info('lens', (.9, .9, .95), glass=1.), words) == 'glass'
    assert 'substance' in H.protected('felt', info('felt', (.08, .08, .09)), words)
    assert 'substance' in H.protected('cardboard', info('cardboard', (.6, .42, .24)), words)
    assert 'script talks about it' in H.protected('button', info('button', (.9, .9, .88)), words)
    assert 'script talks about it' in H.protected('tone_bar', info('tone_bar', (.9, .9, .88)), words)      # "bars" in the script
    assert H.protected('wall', info('wall', (.8, .8, .8)), words) == ''        # the set may be repainted even when mentioned
    assert H.protected('backplate', info('backplate', (.15, .15, .16)), words) == ''
    assert H.protected('former', info('former', (.15, .15, .16)), words) == ''
    assert H.protected('thing', {'name': 'thing', 'unknown': True}, words) == 'not made by mat()'
    assert 'felt' not in words                                                  # the sources are not the film's words


def test_scene_code_never_recolours_a_protected_material_even_if_a_file_asks():
    ov = {'materials': {'steel': [.1, .2, .9], 'glow': [.1, .2, .9], 'shell': [.1, .2, .9], 'wall': [.1, .2, .9]}}
    assert R.colour_for('steel', (.7, .7, .7), ov, metal=1.) == ((.7, .7, .7), False)
    assert R.colour_for('glow', (.3, .7, 1.), ov, emit=2.) == ((.3, .7, 1.), False)
    assert R.colour_for('shell', (.7, .8, 1.), ov, alpha=.2) == ((.7, .8, 1.), False)
    assert R.colour_for('shell', (.7, .8, 1.), ov, glass=1.) == ((.7, .8, 1.), False)
    assert R.colour_for('wall', (.8, .8, .8), ov) == ((.1, .2, .9), True)
    assert R.colour_for('floor', (.8, .8, .8), ov) == ((.8, .8, .8), False)
    assert R.colour_for('wall', (.8, .8, .8), None) == ((.8, .8, .8), False)


# ---------- the override file ----------
def test_clean_drops_everything_that_is_not_well_formed():
    c = R.clean({'materials': {'wall': [.1, .2, .3], 'bad': [1, 2], 'neg': [-.1, 0, 0], 'big': [2, 0, 0], 'txt': 'blue', '': [.1, .1, .1]}, 'floor_z': -.011, 'why': ['x']})
    assert c == {'materials': {'wall': [.1, .2, .3]}, 'floor_z': -.011}
    assert R.clean({'floor_z': .5}) == {'materials': {}}            # the floor is only ever lowered
    assert R.clean({'floor_z': 'low'}) == {'materials': {}}
    assert R.clean(None) == {'materials': {}} and R.clean({'materials': [1]}) == {'materials': {}}


def test_load_order_file_then_inline_then_saved_and_off_parks_all(tmp_path):
    scenes = tmp_path / 'motion_modal' / 'scenes'; scenes.mkdir(parents=True)
    saved = tmp_path / 'data' / 'howitticks' / 'recolor'; saved.mkdir(parents=True)
    (saved / 'topicx.json').write_text(json.dumps({'materials': {'wall': [.1, .1, .1]}}))
    f = tmp_path / 'o.json'; f.write_text(json.dumps({'materials': {'wall': [.2, .2, .2]}, 'floor_z': -.01}))
    inline = json.dumps({'materials': {'wall': [.3, .3, .3]}})
    assert R.load('topicx', str(scenes), {})[0]['materials']['wall'] == [.1, .1, .1]
    assert R.load('topicx', str(scenes), {'HT3D_RECOLOR_JSON': inline})[0]['materials']['wall'] == [.3, .3, .3]
    got, where = R.load('topicx', str(scenes), {'HT3D_RECOLOR': str(f), 'HT3D_RECOLOR_JSON': inline})
    assert got == {'materials': {'wall': [.2, .2, .2]}, 'floor_z': -.01} and where.endswith('o.json')
    assert R.load('topicx', str(scenes), {'HT3D_RECOLOR': 'off', 'HT3D_RECOLOR_JSON': inline}) == ({'materials': {}}, 'off')
    assert R.load('other', str(scenes), {}) == ({'materials': {}}, '')
    assert R.load('topicx', str(scenes), {'HT3D_RECOLOR_JSON': '{broken'})[0]['materials']['wall'] == [.1, .1, .1]   # a broken source never stops a render
    assert R.load('topicx', str(scenes), {'HT3D_RECOLOR': str(tmp_path / 'missing.json')})[0]['materials']['wall'] == [.1, .1, .1]


# ---------- the plan ----------
def test_the_doorbell_lesson_the_surface_that_fills_the_pixels_is_repainted_not_the_biggest_object():
    """Numbers measured on the doorbell scene as it was at commit 19a7a3b5 (teal wall, wood floor, cream backplate; the
    gate said 'saturation 12 under 12' on 2026-12-26), rendered with Blender 4.2 and counted by the ID pass."""
    d = FIX['doorbell']
    plan = H.make_plan(d['stats'], d['id_map'], d['script'], {'broken': ['colour'], 'saturation': d['saturation']}, d['exposure'], 1, None, 'doorbell')
    assert plan['changed'] and 'floor_z' not in plan
    first = next(iter(plan['materials']))
    assert first == d['fills_most'] == 'backplate'
    top_share = max(v['share'] for k, v in d['stats'].items() if k not in ('', '?'))
    assert d['stats'][first]['share'] == top_share
    for name in plan['materials']:
        assert not H.protected(name, {v['name']: v for v in d['id_map']['materials'].values()}[name], H.script_words(d['script']))
    assert plan['predicted_saturation'] >= G.SAT_LINE


def test_plan_repaints_by_pixel_share_and_never_a_protected_surface():
    mats = [info('floor', (.5, .5, .5)), info('backdrop', (.03, .17, .24)), info('wall', (.8, .8, .8)), info('steel', (.7, .7, .72), metal=1.),
            info('cardboard', (.6, .42, .24)), info('glow', (1., .2, .1), emit=2.), info('bolt', (.5, .5, .5))]
    stats = {'wall': st(.45, 4, 150), 'steel': st(.30, 5, 120), 'floor': st(.10, 6, 110), 'cardboard': st(.08, 9, 140), 'glow': st(.04, 30, 200), 'bolt': st(.02, 3, 100), '': st(.01, 0, 16)}
    plan = H.make_plan(stats, idmap(mats), {'topic': 't', 'beats': [{'say': 'A bolt holds it.'}]}, {'broken': ['colour'], 'saturation': 6.}, 0., 1, None, 't')
    assert list(plan['materials'])[0] == 'wall'                    # the most pixels first
    assert set(plan['materials']) <= {'wall', 'floor'}             # steel 30% is metal, cardboard is a substance, glow glows, bolt is under 3% and talked about
    assert plan['changed'] and plan['predicted_saturation'] > 6.
    assert any(line.startswith('KEPT') for line in plan['why'])


def test_plan_does_nothing_when_colour_and_brightness_are_fine_or_nothing_may_change():
    mats = [info('steel', (.7, .7, .72), metal=1.), info('glow', (1., .2, .1), emit=2.)]
    stats = {'steel': st(.8, 4, 120), 'glow': st(.2, 30, 200)}
    assert not H.make_plan(stats, idmap(mats), {'beats': []}, {'broken': ['colour'], 'saturation': 6.}, 0., 1)['changed']
    mats = [info('wall', (.8, .8, .8))]
    assert not H.make_plan({'wall': st(1., 4, 150)}, idmap(mats), {'beats': []}, {'broken': ['camera']}, 0., 1)['changed']


def test_a_surface_in_the_floor_plane_gets_the_floor_lowered_first_and_alone():
    """Scissors, measured 2026-12-26 with Blender 4.2: table 'mat' and the floor share 74% of the pixels as black speckle."""
    d = FIX['scissors']
    plan = H.make_plan(d['stats'], d['id_map'], d['script'], {'broken': ['brightness', 'colour'], 'saturation': d['saturation']}, d['exposure'], 1, None, 'scissors')
    assert plan['changed'] and plan['materials'] == {}             # one thing at a time: nothing is repainted in the same round
    assert plan['floor_z'] == -.011                                # 1 mm under the table's underside at -0.010
    assert plan['restart_exposure'] is True
    assert 'DEAD SURFACE mat' in plan['why'][0]
    # round 2 builds on it and does not lower the floor again
    again = H.make_plan(d['stats'], d['id_map'], d['script'], {'broken': ['colour'], 'saturation': 8.}, 0., 2, plan, 'scissors')
    assert again['floor_z'] == -.011 and not any('DEAD SURFACE' in w for w in again['why'])


def test_a_hidden_sliver_or_a_part_standing_on_the_floor_is_not_a_dead_surface():
    mats = [info('floor', (.5, .5, .5)), info('mat', (.1, .3, .2)), info('leg', (.4, .2, .1))]
    stats = {'floor': st(.5, 5, 100), 'mat': st(.3, 5, 20), 'leg': st(.2, 20, 90)}
    sliver = {'object': 'strip', 'material': 'mat', 'zmin': 0., 'zmax': 0., 'area': 0., 'top_in_floor': True}
    standing = {'object': 'leg', 'material': 'leg', 'zmin': 0., 'zmax': .4, 'area': .01, 'top_in_floor': False}
    assert H.dead_surfaces(stats, idmap(mats, [sliver, standing])) == []
    small = {'object': 'tab', 'material': 'mat', 'zmin': -.01, 'zmax': 0., 'area': .01, 'top_in_floor': True}
    assert H.dead_surfaces({'mat': st(.01, 5, 20), 'floor': st(.02, 5, 100)}, idmap(mats, [small])) == []      # under 5% of the pixels


def test_paints_contrast_with_the_parts_differ_from_each_other_and_are_stable():
    kept = [30.]                                                    # an orange part
    a, na = H.paint_for((.8, .8, .8), None, kept, [], 200., 7)
    assert H.hue_gap(H.hue(a)[0], 30.) >= 35
    b, nb = H.paint_for((.5, .5, .5), None, kept, [H.hue(a)[0]], 200., 8)
    assert H.hue_gap(H.hue(b)[0], H.hue(a)[0]) >= 40 and H.hue_gap(H.hue(b)[0], 30.) >= 35
    assert H.paint_for((.8, .8, .8), None, kept, [], 200., 7) == (a, na)       # the same film gets the same paint every time
    names = {H.paint_for((.8, .8, .8), None, kept, [], 200., s)[1] for s in range(12)}
    assert len(names) >= 2                                          # films with different seeds do not all get one colour
    assert 'plum' not in names and 'mustard' not in names           # the calm paints win (see PAINTS)
    for c in (a, b): assert max(c) <= .78 and max(c) - min(c) >= .25    # a colour, not a pastel and not white


def test_a_loud_paint_is_never_chosen_while_a_calm_one_is_left():
    """The roller blind's floor in a real round 2 (2026-12-26, Blender 4.2 here): wall already forest green (hue 148), the
    tan blind (32) and the glowing sky (213) keep their colour, the backdrop is violet (251). Plum was the only paint that
    kept every distance, and the floor came out magenta. Now a calm paint is taken with the distances relaxed."""
    loud = {n for n, _, t in H.PAINTS if t < H.MIN_TASTE}
    assert loud == {'plum', 'mustard', 'violet'}
    for seed in range(12):
        c, name = H.paint_for((.40, .36, .30), None, [32., 213.], [148.], 251., seed, strong=True, is_ground=True, set_hues=[251.])
        assert not any(name.startswith(n) for n in loud) and 'none kept the full 35 degrees' in name
        assert H.hue_gap(H.hue(c)[0], 148.) >= 25                    # still not the colour of the wall beside it
    # with the full distance available nothing changes: the strict choice, no note
    assert 'none kept' not in H.paint_for((.8, .8, .8), None, [30.], [], 200., 7)[1]
    # every calm paint is taken by another surface: only then a loud one, and it never fails
    calm = [H.hue(c)[0] for n, c, t in H.PAINTS if t >= H.MIN_TASTE]
    c, name = H.paint_for((.5, .5, .5), None, [], calm, 0., 3)
    assert any(name.startswith(n) for n in loud) or name == 'teal'


def test_a_surface_with_its_own_clear_hue_keeps_that_hue():
    c, name = H.paint_for((.12, .35, .25), None, [], [], 0., 3)
    assert name.startswith('own colour') and H.hue_gap(H.hue(c)[0], H.hue((.12, .35, .25))[0]) < 6
    assert H.hue(c)[1] >= .8


def test_round_two_goes_further_than_round_one():
    mats = [info('floor', (.5, .5, .5)), info('backdrop', (.03, .17, .24))] + [info('s%d' % i, (.6, .6, .6)) for i in range(5)]
    stats = {'s%d' % i: st(.15, 3, 120) for i in range(5)}; stats['floor'] = st(.25, 3, 120)
    one = H.make_plan(stats, idmap(mats), {'beats': []}, {'broken': ['colour'], 'saturation': 3.}, 0., 1)
    assert 1 <= len(one['materials']) <= H.MAX_PAINTED[0]
    two = H.make_plan(stats, idmap(mats), {'beats': []}, {'broken': ['colour'], 'saturation': 3.}, 0., 2, one)
    assert len(two['materials']) > len(one['materials']) and len(two['materials']) <= H.MAX_PAINTED[1]
    assert any(w.startswith('DEEPER') for w in two['why'])


def test_only_colour_and_brightness_are_repaired():
    assert H.repairable({'broken': ['colour']}) == (True, '')
    assert H.repairable({'broken': ['brightness', 'colour']})[0]
    assert not H.repairable({'broken': ['colour', 'camera']})[0]
    assert not H.repairable({'broken': ['people']})[0]
    assert not H.repairable({'broken': []})[0]


def test_accents_are_the_scene_codes_accents():
    src = (ROOT / 'motion_modal' / 'scenes' / 'ht3d_common.py').read_text()
    m = re.search(r'^ACCENTS = (\(\(.*\)\))$', src, re.M)
    assert m and eval(m.group(1)) == H.ACCENTS


def test_real_doorbell_pictures_the_backplate_fills_the_pixels_not_the_wall_and_floor():
    """REAL PICTURES, not made-up bytes: the eight ID pictures and the eight refused test frames of the doorbell (scene at
    commit 19a7a3b5, rendered with Blender 4.2 on 2026-12-26, shrunk to 45 x 80 so the fixture stays 38 KB). The gate
    measured saturation 11.9 on the full-size frames, under its line 12. That day the wall and the floor were recoloured
    three times blind; these pictures show why that could not work."""
    import gzip
    w, h = 45, 80; n = w * h * 3
    blob = gzip.decompress((ROOT / 'tests' / 'fixtures' / 'ht3d_doorbell_pixels_45x80.rgb.gz').read_bytes())
    assert len(blob) == 16 * n                                      # 8 ID pictures, then the 8 real frames
    d = FIX['doorbell']; table = H.id_table(d['id_map'])
    frames = [H.count_frame(blob[i * n:(i + 1) * n], blob[(8 + i) * n:(9 + i) * n], table, d['id_map']['tolerance']) for i in range(8)]
    stats, (luma, sat) = H.combine(frames)
    top = max((k for k in stats if k not in ('', '?')), key=lambda k: stats[k]['share'])
    assert top == 'backplate' and abs(stats['backplate']['share'] - .7054) < .01      # .7054 = the full-size count in the fixture
    assert stats['backplate']['frames'] == 8 and stats['backplate']['sat'] < G.SAT_LINE   # in every frame, and washed out
    assert stats['wall']['share'] + stats['floor']['share'] < .15                    # what was repainted blind: 11% of the pixels
    assert stats['wall']['sat'] > 20 and stats['floor']['sat'] > 20                  # ... and it already had colour
    assert stats.get('?', {'share': 0})['share'] < .01                               # the ID pass leaves under 1% of pixels unnamed, even this small
    assert abs(sum(s['share'] for s in stats.values()) - 1.) < .002                  # every pixel is counted once
    assert abs(sat - 11.9) < 1. and abs(luma - 131.7) < 3.                           # our scale is the gate's scale (it said 11.9 and 131.7)
    plan = H.make_plan(stats, d['id_map'], d['script'], {'broken': ['colour'], 'saturation': 11.9}, d['exposure'], 1, None, 'doorbell')
    assert list(plan['materials']) == ['backplate']                                  # one surface is enough, and it is the right one
    assert not ({'copper', 'steel', 'felt'} & set(plan['materials']))
    new = plan['materials']['backplate']
    assert H.yuv(*H.display(new))[1] > 3 * stats['backplate']['sat']                 # the new paint is a real colour


def test_saving_to_master_survives_a_changed_tracked_file():
    """The two steps that commit from a run (the saved override, refused.json) pull with --autostash: Python rewrites
    tracked .pyc files under tools/__pycache__ on some runners, and a plain `git pull --rebase` stops on that."""
    y = (ROOT / '.github' / 'workflows' / 'ht3d-film-cpu.yml').read_text()
    for what in ('override not saved', 'refused.json not saved'):
        line = next(l for l in y.splitlines() if what in l)
        assert 'git pull -q --rebase --autostash origin master && git push -q origin HEAD:master' in line


# ---------- the run, with a stand-in renderer and a stand-in gate ----------
class Fake:
    """Stands in for Blender, ffmpeg and the gate. `looks` = what the gate says after each repair render."""
    def __init__(self, mp, tmp, looks, id_map, stats, burnt=0.):
        self.calls, self.looks, self.tmp = [], list(looks), tmp
        def blender(cmd, scene, env, log):
            self.calls.append(dict(env))
            if env.get('HT3D_ID_PASS'):
                pathlib.Path(env['OUT']).mkdir(parents=True, exist_ok=True); (pathlib.Path(env['OUT']) / 'id_map.json').write_text(json.dumps(id_map))
            pathlib.Path(log).write_text('log'); return 'log'
        def look(frames_dir, script, log=''):
            r = self.looks.pop(0); pathlib.Path(__import__('os').environ['LOOK_JSON']).write_text(json.dumps(r)); return r['ok']
        mp.setattr(H, 'blender', blender); mp.setattr(H.G, 'look', look)
        mp.setattr(H, 'measure', lambda a, b, c: (stats, (100., 5.))); mp.setattr(H, 'sheet', lambda a, b: None)
        mp.setattr(H, 'burnt', lambda d: burnt); mp.setattr(H.G, 'luma', lambda f: 130.)
        mp.setattr(H, 'ROOT', tmp); mp.delenv('GITHUB_RUN_ID', raising=False)
        (tmp / 'scripts' / 'ht3d').mkdir(parents=True); (tmp / 'scripts' / 'ht3d' / 't.json').write_text(json.dumps({'topic': 't', 'beats': [{'say': 'A bolt.'}]}))
        (tmp / 'motion_modal' / 'scenes').mkdir(parents=True); (tmp / 'fr').mkdir(); (tmp / 'fr' / 'f_00003.png').write_bytes(b'x')

    def run(self, look, exposure=.5, rounds=2):
        self.said = []
        return H.run('t', str(self.tmp / 'fr'), exposure, '3,10', 'blender', str(self.tmp / 'repair'), rounds, look=look, say=self.said.append)


WALL = [info('floor', (.5, .5, .5)), info('backdrop', (.03, .17, .24)), info('wall', (.8, .8, .8)), info('panel', (.7, .7, .7))]
WALL_STATS = {'wall': st(.6, 4, 150), 'panel': st(.2, 4, 140), 'floor': st(.15, 5, 120)}
REFUSED = {'ok': False, 'broken': ['colour'], 'brightness': 130., 'brightness_line': 115., 'saturation': 6.}
PASSED = {'ok': True, 'broken': [], 'brightness': 128., 'brightness_line': 115., 'saturation': 19.}


def test_run_passes_in_round_one_and_hands_the_render_jobs_the_same_override(monkeypatch, tmp_path):
    f = Fake(monkeypatch, tmp_path, [PASSED], idmap(WALL), WALL_STATS)
    assert f.run(REFUSED) is True
    rep = tmp_path / 'repair'
    small = json.loads((rep / 'recolor-min.json').read_text()); full = json.loads((rep / 'look-repair.json').read_text())
    assert small == R.clean(full) and 'wall' in small['materials']
    assert full['before']['saturation'] == 6. and full['after']['saturation'] == 19. and full['rounds'] == 1
    assert (rep / 'exposure.txt').read_text() == '0.5'
    ids = [c for c in f.calls if c.get('HT3D_ID_PASS')]; renders = [c for c in f.calls if not c.get('HT3D_ID_PASS')]
    assert len(ids) == 1 and ids[0]['SCALE'] == '25' and ids[0]['SAMPLES'] == '1'
    assert renders and all(c['HT3D_RECOLOR'].endswith('look-repair.json') and c['FRAMES'] == '3,10' for c in renders)
    assert json.loads((rep / 'repair-report.json').read_text())['passed'] is True
    assert any(s.startswith('REPAIR PASSED') for s in f.said)


def test_run_stops_after_two_rounds_and_leaves_no_override_for_the_film(monkeypatch, tmp_path):
    f = Fake(monkeypatch, tmp_path, [REFUSED, REFUSED], idmap(WALL), WALL_STATS)
    assert f.run(REFUSED) is False
    assert not (tmp_path / 'repair' / 'recolor-min.json').exists() and not (tmp_path / 'repair' / 'exposure.txt').exists()
    rep = json.loads((tmp_path / 'repair' / 'repair-report.json').read_text())
    assert rep['passed'] is False and len(rep['rounds']) == 2 and 'still refused after 2 rounds' in rep['why']
    assert len([c for c in f.calls if c.get('HT3D_ID_PASS')]) == 2


def test_run_does_not_touch_a_look_refused_for_the_camera_or_for_people(monkeypatch, tmp_path):
    f = Fake(monkeypatch, tmp_path, [], idmap(WALL), WALL_STATS)
    assert f.run({'ok': False, 'broken': ['colour', 'camera'], 'saturation': 5.}) is False
    assert f.calls == [] and 'no automatic repair' in f.said[-1]


def test_run_does_not_accept_a_burnt_out_picture_the_gate_passed(monkeypatch, tmp_path):
    f = Fake(monkeypatch, tmp_path, [PASSED, PASSED], idmap(WALL), WALL_STATS, burnt=.135)
    assert f.run(REFUSED) is False
    assert not (tmp_path / 'repair' / 'recolor-min.json').exists()
    assert any('pure white' in s and 'not accepted' in s for s in f.said)


def test_run_says_so_when_nothing_may_be_changed(monkeypatch, tmp_path):
    mats = [info('steel', (.7, .7, .7), metal=1.)]
    f = Fake(monkeypatch, tmp_path, [], idmap(mats), {'steel': st(1., 4, 120)})
    assert f.run(REFUSED) is False
    assert 'found nothing it may change' in f.said[-1] and len(f.calls) == 1     # the ID pass only: no render was spent


def test_run_reports_a_failed_id_pass(monkeypatch, tmp_path):
    f = Fake(monkeypatch, tmp_path, [], idmap(WALL), WALL_STATS)
    monkeypatch.setattr(H, 'blender', lambda *a: 'Traceback')
    assert f.run(REFUSED) is False and 'id_map.json' in f.said[-1]


def test_steer_corrects_twice_at_most_and_never_past_the_cap(monkeypatch, tmp_path):
    (tmp_path / 'f.png').write_bytes(b'x'); seen = []
    monkeypatch.setattr(H.G, 'luma', lambda f: 20.)                 # stays dark whatever the exposure
    e = H.steer(seen.append, tmp_path, 3.5)
    assert e == H.EXPOSURE_MAX == 4.0 and seen == [3.5, 4.0]
    seen.clear(); monkeypatch.setattr(H.G, 'luma', lambda f: 130.)   # on target: one render, no correction
    assert H.steer(seen.append, tmp_path, .4) == .4 and seen == [.4]
    seen.clear(); vals = iter([60., 100., 126.]); monkeypatch.setattr(H.G, 'luma', lambda f: next(vals))
    assert len(seen) == 0 and H.steer(seen.append, tmp_path, 0.) == seen[-1] and len(seen) == 3


# ---------- the gate says what is broken ----------
def test_gate_writes_what_is_broken_and_keeps_its_lines(monkeypatch, tmp_path):
    assert (G.BRIGHT_LINE, G.SAT_LINE, G.DARK_STOP, G.PUSH_MIN, G.PULL_MIN) == (115, 12, 50, 1.8, 1.4)     # no gate line was moved by the self-repair
    fr = tmp_path / 'fr'; fr.mkdir(); (fr / 'f_00003.png').write_bytes(b'x')
    sc = tmp_path / 's.json'; sc.write_text(json.dumps({'visual_idea': 'hero_orbit'}))
    log = tmp_path / 'l.log'; log.write_text('CAMERA CHECK idea=hero_orbit key_beat=tug push_in=x3.54 pull_back=x1.71 w')
    monkeypatch.setattr(G, 'people_in', lambda f: (False, '')); monkeypatch.setenv('LOOK_JSON', str(tmp_path / 'look.json'))
    monkeypatch.setattr(G, 'luma', lambda f: 141.); monkeypatch.setattr(G, 'sat', lambda f: 10.)
    assert G.look(str(fr), str(sc), str(log)) is False
    assert json.loads((tmp_path / 'look.json').read_text()) == {'ok': False, 'broken': ['colour'], 'brightness': 141., 'brightness_line': 115., 'saturation': 10., 'saturation_line': 12}
    monkeypatch.setattr(G, 'luma', lambda f: 56.); monkeypatch.setattr(G, 'sat', lambda f: 5.); log.write_text('nothing')
    monkeypatch.setattr(G, 'people_in', lambda f: (True, 'a hand'))
    assert G.look(str(fr), str(sc), str(log)) is False
    assert json.loads((tmp_path / 'look.json').read_text())['broken'] == ['brightness', 'colour', 'camera', 'people']
    monkeypatch.setattr(G, 'luma', lambda f: 120.); monkeypatch.setattr(G, 'sat', lambda f: 12.); monkeypatch.setattr(G, 'people_in', lambda f: (None, ''))
    log.write_text('CAMERA CHECK idea=hero_orbit key_beat=tug push_in=x1.80 pull_back=x1.40 w')
    assert G.look(str(fr), str(sc), str(log)) is True and json.loads((tmp_path / 'look.json').read_text())['ok'] is True


# ---------- the workflow carries it ----------
def test_workflow_wiring():
    y = (ROOT / '.github' / 'workflows' / 'ht3d-film-cpu.yml').read_text()
    look = y[y.index('\n  look:'):y.index('\n  bank:')]; render = y[y.index('\n  render:'):y.index('\n  motion:')]; nxt = y[y.index('\n  next:'):]
    assert "recolor: ${{ steps.repair.outputs.recolor }}" in look
    assert "exposure: ${{ steps.repair.outputs.exposure || steps.frames.outputs.exposure }}" in look
    assert "if: steps.gate.outcome == 'failure' && vars.HT3D_SELF_REPAIR != 'off'" in look      # the parked switch
    assert "if: steps.gate.outcome == 'failure' && vars.HT3D_SELF_REPAIR == 'off'" in look      # ... and with it off a refusal still fails the job
    assert 'tools/ht3d_repair.py run' in look and 'lookrepaired' in look and 'lookrefused' in look
    assert "HT3D_RECOLOR_JSON: '${{ needs.look.outputs.recolor }}'" in render                   # the film renders with the look's override
    assert 'needs: [voice, look, join]' in nxt and "!cancelled()" in nxt and "needs.join.result != 'success'" in nxt
    assert 'tools/ht3d_daily.py --after-refusal' in nxt and 'data/howitticks/refused.json' in nxt
    assert 'lookrepair/look-repair.json' in y                                                   # on the film's release


def test_scene_code_reads_the_override():
    src = (ROOT / 'motion_modal' / 'scenes' / 'ht3d_common.py').read_text()
    assert 'ht3d_recolor.colour_for(name, col, recolor(), emit, glass, alpha, metal)' in src
    assert "location=(0, 0, FLOOR_Z)" in src and "os.environ.get('HT3D_ID_PASS')" in src
    assert 'ht3d_recolor.load(TOPIC or _load_script()[0],' in src        # the saved override is found even before setup() named the topic
