"""ShelfMade drawings round 2 and door lines (2026-12-21 12:40 PM CT), from test run 50859131362: a TIRED FACE for a
person, CLAPPING HANDS for "practice reciprocity", a kept sticky note "Comfort", and door lines "Now it gets bold, open the
hidden door" / "Let us step inside this quiet room" that the quality step missed."""
import sys
from pathlib import Path
_root = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(_root), str(Path(__file__).resolve().parents[1] / 'stations' / 'script')]
import pictures as P
import importlib.util as _ilu
_spec = _ilu.spec_from_file_location('sm_quality', str(Path(__file__).resolve().parents[1] / 'stations' / 'script' / 'quality.py'))
Q = _ilu.module_from_spec(_spec); _spec.loader.exec_module(Q)


def _short():
    return {'title': 'Confucius: Treat Others', 'panels': [
        {'title': 'The Teahouse', 'sentences': [
            {'say': 'Confucius taught one simple rule for every friend.', 'item': {'kind': 'icon', 'name': 'emoji:😩', 'label': 'Teacher', 'anchor': 'rule'}},
            {'say': 'Practice reciprocity in every small deal.', 'item': {'kind': 'icon', 'name': 'emoji:👏', 'label': 'Reciprocity', 'anchor': 'reciprocity'}}]},
        {'title': 'The Quiet Room', 'sentences': [
            {'say': 'Real comfort comes after hard work.', 'item': {'kind': 'text', 'text': 'Comfort', 'anchor': 'comfort'}},
            {'say': 'She clapped when the work was done.', 'item': {'kind': 'icon', 'name': 'emoji:👏', 'label': 'Clap', 'anchor': 'clapped'}}]}]}


def _items(s):
    return [x['item'] for p in s['panels'] for x in p['sentences']]


def test_face_and_gesture_become_things_and_a_person():
    s = P.apply(_short(), ask=None)
    it = _items(s)
    assert it[0]['name'] != 'emoji:😩'                    # a person line gets a person, not a tired face
    assert it[1]['name'] == 'emoji:' + P.SCENE['reciprocity']   # reciprocity -> handshake, not clapping hands
    assert it[3]['name'] == 'emoji:👏'                    # "she clapped": the line names the gesture, so it stays


def test_sticky_word_with_a_plain_picture_is_drawn():
    s = P.apply(_short(), ask=None)
    assert _items(s)[2].get('kind') != 'text'
    assert _items(s)[2]['name'] == 'emoji:' + P.SCENE['comfort']


def test_no_picture_twice_after_round2():
    s = P.apply(_short(), ask=None)
    ids = [i['name'] for i in _items(s) if i.get('kind') != 'text' and i['name'] != 'emoji:👏']
    assert len(ids) == len(set(ids))


def test_door_lines_found_anywhere():
    for t in ['Now it gets bold, open the hidden door', 'Let us step inside this quiet room', "But why? Let's step inside.", 'Now it gets weird.']:
        assert Q.transition(t), t
    for t in ['Stay calm.', 'Read one page.', 'Look closer at your habits.', 'Treat others the way you want to be treated, then open your heart.',
              'Walk 20 minutes a day to clear your head.', 'Fear is a liar.']:
        assert not Q.transition(t), t


def test_short_room_trims_the_door_part():
    script = {'panels': [{'title': 'A', 'sentences': [{'say': 'Hook line here.'}]},
                         {'title': 'B', 'sentences': [{'say': 'Debt grows while you sleep.'}, {'say': "But why? Let's step inside."}]},
                         {'title': 'C', 'sentences': [{'say': 'End.'}]}]}
    ch = []
    Q.cut_transitions(script, ch)
    assert script['panels'][1]['sentences'][1]['say'] == 'But why?'
    assert any(c['check'] == 'transition trimmed' for c in ch)


def test_label_named_faces_are_still_replaced():
    # run 50870461250: PERSEVERING FACE 'Stress', SHUSHING FACE 'Silence', RUNNER for 'runs your whole life'
    sh = {'title': 'Kempis', 'panels': [{'title': 'The Dusty Mind', 'sentences': [
        {'say': 'Stress spikes when you chase every worldly desire.', 'item': {'kind': 'icon', 'name': 'emoji:😣', 'label': 'Stress', 'anchor': 'stress'}},
        {'say': 'Yet inner silence brings calm to a busy soul.', 'item': {'kind': 'icon', 'name': 'emoji:🤫', 'label': 'Silence', 'anchor': 'silence'}},
        {'say': 'Treating others well silently runs your whole life.', 'item': {'kind': 'icon', 'name': 'emoji:🏃', 'label': 'Runs', 'anchor': 'runs'}}]}]}
    it = _items(P.apply(sh, ask=None))
    assert it[0]['name'] != 'emoji:😣' and it[1]['name'] != 'emoji:🤫' and it[2]['name'] != 'emoji:🏃'


def test_next_room_line_is_a_door_line():
    assert Q.transition('And that core respect changes how the next room operates entirely.')
