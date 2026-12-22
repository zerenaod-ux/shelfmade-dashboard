"""2026-12-22 (donut remake 20261222-6f59, run 51018620872): the picture fix let "Leo stopped chewing." show a picture
that had itself FAILED the check (a22 fell back to a21_0, a failed still). No network, no Kaggle."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'stations' / 'build' / 'storybook'))
import picture_check as pc

SAYS = ['One donut.', 'He looked.', 'He chose.', 'Plain.', 'Mia took sprinkles.', 'Leo stopped chewing.', 'Next time.', 'Six years.']


def _story(tmp_path):
    raw = [{'say': SAYS[0], 'pic': 'master', 'act': '', 'cam': 'push'}] + [{'say': s, 'pic': 'act', 'act': 'Keep the same place, camera and light. act %d' % i, 'cam': 'still'}
                                                                         for i, s in enumerate(SAYS[1:], 1)]
    shots = [{'still': 'master_0', 'say': SAYS[0]}] + [{'still': 'a%02d_0' % i, 'say': s} for i, s in enumerate(SAYS[1:], 1)]
    shots.insert(0, {'still': shots[-1]['still'], 'say': 'Guess which.'})          # the flash-forward shows the last picture
    story = {'id': 'x', 'shots': shots, 'raw': {'shots': raw}}
    p = tmp_path / 'story.json'; p.write_text(json.dumps(story))
    st = tmp_path / 'stills'; st.mkdir(); new = tmp_path / 'fix'; new.mkdir()
    for s in ['master_0'] + ['a%02d_0' % i for i in range(1, 8)]: (st / (s + '.png')).write_bytes(s.encode())
    return p, st, new


def _report(tmp_path, bad):
    rep = {'a%02d_0' % i: {'say': SAYS[i], 'act': 'act %d' % i, 'ok': ('a%02d_0' % i) not in bad, 'missing': 'x'} for i in range(1, 8)}
    p = tmp_path / 'pics.json'; p.write_text(json.dumps(rep)); return p


def test_fallback_never_lands_on_a_failed_still(tmp_path, monkeypatch):
    sp, st, new = _story(tmp_path)
    rp = _report(tmp_path, {'a03_0', 'a04_0', 'a05_0', 'a06_0'})          # four failed pictures in a row, the ending
    (new / 'a03_0.png').write_bytes(b'remade a03')
    monkeypatch.setattr(pc, 'ask', lambda p, say, act: {'ok': Path(p).name == 'a03_0.png', 'missing': ''})
    pc.pick(str(sp), str(st), str(rp), str(new))
    story = json.loads(sp.read_text()); by = {x['say']: x['still'] for x in story['shots']}
    assert by['Plain.'] == 'a03_0' and (st / 'a03_0.png').read_bytes() == b'remade a03'          # remade, keeps its own still
    # a04, a05, a06 all failed and were not remade: each shows a03 (the nearest picture that passed), never a04 or a05
    assert by['Mia took sprinkles.'] == by['Leo stopped chewing.'] == by['Next time.'] == 'a03_0'
    used = {x['still'] for x in story['shots']}
    assert not used & {'a04_0', 'a05_0', 'a06_0'}
    rep = json.loads(rp.read_text())
    assert rep['a03_0']['final'].startswith('remade') and rep['a05_0']['final'] == 'reused a03_0' and rep['a01_0']['final'] == 'ok'


def test_first_picture_failing_falls_back_to_the_opening_picture(tmp_path, monkeypatch):
    sp, st, new = _story(tmp_path)
    rp = _report(tmp_path, {'a01_0'})
    monkeypatch.setattr(pc, 'ask', lambda p, say, act: {'ok': False})
    pc.pick(str(sp), str(st), str(rp), str(new))
    assert {x['say']: x['still'] for x in json.loads(sp.read_text())['shots']}['He looked.'] == 'master_0'


def test_remake_from_the_earlier_passing_picture_is_tried_after_the_master_ones(tmp_path, monkeypatch):
    sp, st, new = _story(tmp_path)
    rp = _report(tmp_path, {'a04_0'})
    for n in ('a04_0', 'a04_1', 'a04p_0'): (new / (n + '.png')).write_bytes(n.encode())
    asked = []
    def ask(p, say, act):
        asked.append(Path(p).name); return {'ok': Path(p).name == 'a04p_0.png'}
    monkeypatch.setattr(pc, 'ask', ask)
    pc.pick(str(sp), str(st), str(rp), str(new))
    assert asked == ['a04_0.png', 'a04_1.png', 'a04p_0.png'] and (st / 'a04_0.png').read_bytes() == b'a04p_0'
    assert json.loads(rp.read_text())['a04_0']['final'] == 'remade (a04p_0)'


def test_passing_before_and_sources(tmp_path, capsys):
    sp, st, new = _story(tmp_path)
    order = pc.picture_order(json.loads(sp.read_text()))
    rep = json.loads(_report(tmp_path, {'a02_0', 'a03_0', 'a07_0'}).read_text())
    assert pc.passing_before(order, rep, 'a02_0') == 'a01_0' and pc.passing_before(order, rep, 'a03_0') == 'a01_0'
    assert pc.passing_before(order, rep, 'a07_0') == 'a06_0'
    rep['a01_0']['skipped'] = 'vision unavailable'                       # a picture nobody looked at is not a source
    assert pc.passing_before(order, rep, 'a02_0') is None
    rep2 = {k: {**v, 'ok': False} for k, v in rep.items()}
    assert pc.passing_before(order, rep2, 'a07_0') is None                # nothing passed: the opening picture only
    assert pc.passing_before(order, json.loads(_report(tmp_path, {'a07_0', 'a06_0', 'a05_0', 'a04_0', 'a03_0'}).read_text()), 'a07_0') is None   # too far back
    assert pc.sources(str(sp), str(_report(tmp_path, {'a02_0', 'a03_0', 'a07_0'}))) == ['a01_0', 'a06_0']


def test_jobs_add_a_second_source_only_with_a_base_address(tmp_path, monkeypatch):
    sp, st, new = _story(tmp_path)
    rp = _report(tmp_path, {'a04_0'})
    base = {'prefix': {'variant': 'p '}, 'jobs': [{'name': 'a%02d' % i, 'kind': 'variant', 'prompt': 'act %d' % i, 'src_out': 'master_0', 'w': 8, 'h': 8, 'seed': 31 + i, 'seeds': 1} for i in range(1, 8)]}
    real = Path.read_text
    monkeypatch.setattr(Path, 'read_text', lambda self, *a, **k: json.dumps(base) if self.name == 'x.json' and 'cutout' in str(self) else real(self, *a, **k))
    js = pc.jobs(str(sp), str(rp), 'sb/fix/x/master_0.png', str(tmp_path / 'jobs.json'))
    assert [j['name'] for j in js] == ['a04'] and js[0]['seeds'] == 3 and js[0]['src'] == 'sb/fix/x/master_0.png'
    js = pc.jobs(str(sp), str(rp), 'sb/fix/x/master_0.png', str(tmp_path / 'jobs.json'), 'https://example.test/rel/')
    assert [j['name'] for j in js] == ['a04', 'a04p'] and js[1]['src'] == 'https://example.test/rel/a03_0.png' and js[1]['seeds'] == pc.PREV_SEEDS
    assert 'src_out' not in js[1] and 'Last try was wrong' in js[1]['prompt']
    assert (tmp_path / 'jobs.json.sources').read_text() == 'a03_0\n'


def test_reset_undoes_fallbacks(tmp_path):
    sp, st, new = _story(tmp_path)
    s = json.loads(sp.read_text())
    for x in s['shots']:
        if x['still'] in ('a05_0', 'a06_0', 'a07_0'): x['still'] = 'a04_0'
    sp.write_text(json.dumps(s))
    assert pc.reset(str(sp)) == 4                                        # three lines and the flash-forward
    s = json.loads(sp.read_text())
    assert [x['still'] for x in s['shots']] == ['a07_0', 'master_0'] + ['a%02d_0' % i for i in range(1, 8)]
    assert pc.reset(str(sp)) == 0


def test_summary_names_a_reused_ending(tmp_path, capsys):
    sp, st, new = _story(tmp_path)
    story = json.loads(sp.read_text())
    rep = {'a%02d_0' % i: {'final': 'ok'} for i in range(1, 8)}
    rep['a02_0']['final'] = 'remade (a02_1)'; rep['a06_0']['final'] = 'reused a05_0'
    out = pc.summary(story, rep)
    assert out['ok'] == 5 and out['remade'] == 1 and out['reused'] == ['a06_0'] and out['ending_reused'] == ['a06_0']
    assert 'PICTURES: 6 of 7 show their line' in out['line'] and 'ENDING reused: a06_0' in out['line']
    rep['a06_0']['final'] = 'ok'
    assert 'ENDING' not in pc.summary(story, rep)['line']


def test_last_picture_failing_reuses_the_one_before_it_not_the_opening_picture(tmp_path, monkeypatch):
    """The flash-forward puts the last still first in the shot list; it must still count as the LAST picture."""
    sp, st, new = _story(tmp_path)
    rp = _report(tmp_path, {'a07_0'})
    monkeypatch.setattr(pc, 'ask', lambda p, say, act: {'ok': False})
    pc.pick(str(sp), str(st), str(rp), str(new))
    shots = json.loads(sp.read_text())['shots']
    assert shots[-1]['still'] == 'a06_0' and shots[0]['still'] == 'a06_0'          # the ending and the flash-forward stay the same picture


# 2026-12-22 (doodles-sb-fix run 51052919363): the remade a23p_1 had the garbled words "Next Sprinkime." drawn into it.
def test_remake_prompt_never_quotes_the_narrator_line():
    import importlib.util, pathlib
    p = pathlib.Path(__file__).resolve().parents[1] / 'stations' / 'build' / 'storybook' / 'picture_check.py'
    spec = importlib.util.spec_from_file_location('pc_remake', p); pc = importlib.util.module_from_spec(spec); spec.loader.exec_module(pc)
    out = pc.remake_prompt('Keep the same place.', 'Leo raises one finger, holding his plain donut. Mia rolls her eyes.',
                           'the donut "hangs" on his hoodie string')
    assert 'Sprinkles' not in out and '"' not in out and '\u201c' not in out
    assert 'Leo raises one finger, holding his plain donut' in out
    assert 'No written words' in out and 'Do not swap' in out


def test_judge_question_fails_drawn_text_and_a_missing_named_object():
    import importlib.util, pathlib
    p = pathlib.Path(__file__).resolve().parents[1] / 'stations' / 'build' / 'storybook' / 'picture_check.py'
    spec = importlib.util.spec_from_file_location('pc_ask', p); pc = importlib.util.module_from_spec(spec); spec.loader.exec_module(pc)
    q = pc.ASK.format(say='Leo looked at the pink one.', act='Leo leans over the case.', cast='')
    assert 'speech bubble' in q and 'cannot be seen anywhere' in q
