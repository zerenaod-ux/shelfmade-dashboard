import json
from systems.shared import trust


def test_start_levels_keep_todays_behaviour(tmp_path):
    p = tmp_path / 't.json'
    assert trust.auto_ok('mindlore', '', p) and trust.auto_ok('mindlore', 'mlfull', p)
    assert trust.auto_ok('doodles', 'ddfull', p)
    assert not trust.auto_ok('howitticks', '', p) and not trust.auto_ok('geary', '', p)


def test_level_2_holds_long_videos(tmp_path):
    p = tmp_path / 't.json'; p.write_text(json.dumps({'levels': {'shelfmade': 2}}))
    assert trust.auto_ok('shelfmade', '', p)
    assert not trust.auto_ok('shelfmade', 'shfull', p)


def test_level_1_holds_everything_and_set_level(tmp_path):
    p = tmp_path / 't.json'; trust.set_level('doodles', 1, 'now', p)
    assert not trust.auto_ok('doodles', '', p)
    assert json.loads(p.read_text())['log'][0]['level'] == 1
    try: trust.set_level('geary', 3, 'now', p); assert False
    except ValueError: pass
