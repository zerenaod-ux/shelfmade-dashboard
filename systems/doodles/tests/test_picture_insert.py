"""2026-12-22: when every remake WITH the characters fails, the picture fix cuts to a close-up of the one object the line
is about (the spider Short gh749 showed one picture for seven lines and never showed the spider). No network, no Kaggle."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'stations' / 'build' / 'storybook'))
import picture_check as pc
from test_picture_fallback import _story, _report


def test_insert_idea_reads_the_answer_and_knows_none(monkeypatch):
    monkeypatch.setattr(pc, 'ask_text', lambda p, timeout=25: '{"insert": "A small black spider sitting on a grey sofa armrest."}')
    assert pc.insert_idea('A spider. On his armrest.', 'Leo stares at the spider') == 'A small black spider sitting on a grey sofa armrest.'
    for ans in ('{"insert": "none"}', '{"insert": ""}', 'not json', '', '{"insert": "None."}', '{"insert": "spider"}'):
        monkeypatch.setattr(pc, 'ask_text', lambda p, timeout=25, a=ans: a)
        assert pc.insert_idea('He climbed the sofa instead.', 'Leo stands on the sofa') == ''
    monkeypatch.setattr(pc, 'ask_text', lambda p, timeout=25: '{"insert": "A glass with \\"words\\" and a spider inside it."}')
    assert '"' not in pc.insert_idea('x', 'y')                       # speech marks would be drawn as text


def test_the_close_up_is_tried_last_and_only_when_the_line_has_one(tmp_path, monkeypatch):
    sp, st, new = _story(tmp_path)
    rp = _report(tmp_path, {'a03_0', 'a04_0'})
    rep = json.loads(rp.read_text()); rep['a03_0']['insert'] = 'A plain glazed donut on a white napkin.'; rp.write_text(json.dumps(rep))
    for n in ('a03_0', 'a03p_0', 'a03i_0', 'a03i_1', 'a04_0', 'a04i_0'): (new / (n + '.png')).write_bytes(n.encode())
    asked = []
    def ask(p, say, act):
        asked.append((Path(p).name, act)); return {'ok': Path(p).name == 'a03i_1.png'}
    monkeypatch.setattr(pc, 'ask', ask)
    pc.pick(str(sp), str(st), str(rp), str(new))
    names = [n for n, _ in asked]
    assert names.index('a03_0.png') < names.index('a03p_0.png') < names.index('a03i_0.png') < names.index('a03i_1.png')
    assert 'a04i_0.png' not in names                                   # a04 has no insert idea, so its stray file is never used
    assert [a for n, a in asked if n == 'a03i_1.png'][0].startswith('A close-up with NO people in it, on purpose: A plain glazed donut')
    story = json.loads(sp.read_text()); by = {x['say']: x['still'] for x in story['shots']}
    assert by['Plain.'] == 'a03_0' and (st / 'a03_0.png').read_bytes() == b'a03i_1'      # the close-up took the line's own still
    assert by['Mia took sprinkles.'] == 'a03_0'                        # a04 failed: falls back to the nearest picture that passed
    assert {x['still']: x.get('frame') for x in story['shots']}['a03_0'] == 'full' and all(x.get('frame') == 'full' for x in story['shots'] if x['still'] == 'a03_0')
    out = json.loads(rp.read_text())
    assert out['a03_0']['final'] == 'remade as a close-up (a03i_1)' and out['a04_0']['final'] == 'reused a03_0'


def test_summary_names_the_close_ups():
    story = {'shots': [{'still': 'a01_0', 'say': 'a'}, {'still': 'a02_0', 'say': 'b'}], 'raw': {'shots': [{}, {}, {}]}}
    rep = {'a01_0': {'final': 'ok'}, 'a02_0': {'final': 'remade as a close-up (a02i_0)'}}
    line = pc.summary(story, rep)['line']
    assert 'PICTURES: 2 of 2 show their line (1 first try, 1 remade)' in line and '1 of the remade are close-ups' in line and 'a02_0' in line


def test_jobs_adds_one_close_up_job_per_failed_line_that_has_an_object(tmp_path, monkeypatch):
    sid = '20261222-f9cf'
    base = json.loads((Path(pc.__file__).resolve().parents[5] / 'doodles_engine' / 'cutout' / 'sb' / (sid + '.json')).read_text())
    names = [j['name'] for j in base['jobs'] if j['name'].startswith('a')][:3]
    story = {'id': sid, 'shots': [{'still': n + '_0', 'say': 'line ' + n} for n in names]}
    sp = tmp_path / 'story.json'; sp.write_text(json.dumps(story))
    rep = {names[0] + '_0': {'say': 'A spider. On his armrest.', 'act': 'spider', 'ok': False, 'missing': 'no spider'},
           names[1] + '_0': {'say': 'He climbed the sofa instead.', 'act': 'climb', 'ok': False, 'missing': 'sits'},
           names[2] + '_0': {'say': 'fine', 'act': 'fine', 'ok': True, 'missing': ''}}
    rp = tmp_path / 'pics.json'; rp.write_text(json.dumps(rep))
    monkeypatch.setattr(pc, 'insert_idea', lambda say, act: 'A small black spider on a grey sofa armrest.' if 'spider' in say else '')
    out = tmp_path / 'jobs.json'
    pc.jobs(str(sp), str(rp), 'sb/fix/x/master_0.png', str(out))
    made = json.loads(out.read_text())
    ins = [j for j in made['jobs'] if j['kind'] == 'insert']
    assert [j['name'] for j in ins] == [names[0] + 'i'] and ins[0]['seeds'] == pc.INSERT_SEEDS and ins[0]['src'] == 'sb/fix/x/master_0.png'
    assert 'NO people at all' in made['prefix']['insert'] and 'variant' in made['prefix']
    assert json.loads(rp.read_text())[names[0] + '_0']['insert'].startswith('A small black spider')
    assert 'insert' not in json.loads(rp.read_text())[names[1] + '_0']


def test_the_camera_keeps_a_close_up_whole_and_never_aims_at_a_face():
    import make
    shots = [{'still': 'x', 'cam': 'pushleo', 'frame': 'full', 't0': 0, 't1': 4}, {'still': 'x', 'cam': 'push', 'frame': [2.0, .2, .7], 't0': 4, 't1': 5},
             {'still': 'x', 'cam': 'push', 'frame': [[1.9, .25, .66], 'leo'], 't0': 5, 't1': 7}, {'still': 'y', 'cam': 'push', 't0': 7, 't1': 8}]
    b = make.beats(shots, {'x': (None, None), 'y': (None, None)})
    assert [x['kind'] for x in b[:3]] == ['full'] * 3 and all((x['z'], x['cx'], x['cy']) == (1.05, make.W / 2, make.H / 2) for x in b[:3])
    assert (b[3]['z'], b[3]['cx'], b[3]['cy']) == (2.0, .2 * make.W, .7 * make.H)
    assert b[4]['z'] == 1.9 and b[5]['kind'] == 'leo' and b[6]['kind'] == 'both'      # shots without 'frame' are unchanged


def test_the_checker_is_told_who_is_who():
    pc.set_cast({'leo': 'blue pajamas', 'mia': 'teal sweater and jeans'})
    q = pc.ASK.format(say='Mia climbed the sofa.', act='x', cast=pc.CAST[0])
    assert 'Leo is the man' in q and 'blue pajamas' in q and 'teal sweater' in q and 'WRONG one' in q and 'details and clothes' not in q
    pc.set_cast({}); assert pc.CAST[0] == ''


def _rw(tmp_path, answer, passes, monkeypatch):
    shots = [{'still': 'a03_0', 'say': 'Hook.'}, {'still': 'a01_0', 'say': 'One.'}, {'still': 'a01_0', 'say': 'Mia climbed the sofa.'},
             {'still': 'a02_0', 'say': 'Two.'}, {'still': 'a03_0', 'say': 'End.'}]
    rep = {'a01_0': {'say': 'One.', 'act': 'one', 'final': 'ok'}, 'a09_0': {'say': 'Mia climbed the sofa.', 'act': 'c', 'final': 'reused a01_0'},
           'a02_0': {'say': 'Two.', 'act': 'two', 'final': 'remade as a close-up (a02i_0)', 'insert': 'a bug'}, 'a03_0': {'say': 'End.', 'act': 'hugs pillow', 'final': 'ok'}}
    sp, rp = tmp_path / 's.json', tmp_path / 'r.json'; sp.write_text(json.dumps({'shots': shots})); rp.write_text(json.dumps(rep))
    monkeypatch.setattr(pc, 'ask_text', lambda p, timeout=25: answer); monkeypatch.setattr(pc, 'ask', lambda p, say, act: {'ok': passes})
    pc.rewrite(str(sp), str(tmp_path), str(rp)); return json.loads(sp.read_text())['shots'][2], json.loads(rp.read_text())['a09_0']


def test_a_line_without_a_picture_is_rewritten_to_fit_one_that_exists(tmp_path, monkeypatch):
    good = '{"still": "a03_0", "say": "Mia grabbed the pillow."}'
    x, r = _rw(tmp_path, good, True, monkeypatch)
    assert (x['say'], x['still'], x['say_before']) == ('Mia grabbed the pillow.', 'a03_0', 'Mia climbed the sofa.') and r['final'] == 'rewritten to fit a03_0'
    for ans, ok in ((good, False), ('{"still": "none", "say": ""}', True), ('', True), ('{"still": "a99_0", "say": "Mia ran away."}', True),
                    ('{"still": "a02_0", "say": "A tiny bug."}', True), ('{"still": "a03_0", "say": "Two."}', True)):
        x, r = _rw(tmp_path, ans, ok, monkeypatch)
        assert x['say'] == 'Mia climbed the sofa.' and x['still'] == 'a01_0' and r['final'] == 'reused a01_0'
