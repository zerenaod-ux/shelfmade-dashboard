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


# ---- round 2c (2026-12-21 1:45 PM CT, test run 50873386038) ----
def _mk(rows):
    return {'title': 'T: x', 'panels': [{'title': 'The Room', 'sentences': [{'say': say, 'item': dict(item)} for say, item in rows]}]}


def test_face_on_a_person_line_becomes_the_person_with_its_own_label():
    import importlib.util, pathlib
    sp = importlib.util.spec_from_file_location('pics2c', pathlib.Path(__file__).resolve().parents[1] / 'stations' / 'script' / 'pictures.py')
    P = importlib.util.module_from_spec(sp); sp.loader.exec_module(P)
    s = _mk([('Imagine a tired stranger standing on a cold morning.', {'kind': 'icon', 'name': 'emoji:\U0001F976', 'label': 'Cold Morning', 'anchor': 'morning'})])
    done = []; P.body_fix(s, done)
    it = s['panels'][0]['sentences'][0]['item']
    assert it['name'] == 'emoji:' + P.PERSON and it['label'] == 'Stranger', it


def test_bare_circle_becomes_the_gift_the_line_names():
    import importlib.util, pathlib
    sp = importlib.util.spec_from_file_location('pics2c', pathlib.Path(__file__).resolve().parents[1] / 'stations' / 'script' / 'pictures.py')
    P = importlib.util.module_from_spec(sp); sp.loader.exec_module(P)
    s = _mk([('It costs you nothing, but it feels like a gift.', {'kind': 'icon', 'name': 'emoji:\u2B55', 'label': 'Costs nothing', 'anchor': 'nothing'})])
    done = []; P.body_fix(s, done)
    it = s['panels'][0]['sentences'][0]['item']
    assert it['name'] == 'emoji:\U0001F381' and it['label'] == 'Gift', it


def test_canvas_phone_and_phone_emoji_are_one_picture():
    import importlib.util, pathlib
    sp = importlib.util.spec_from_file_location('pics2c', pathlib.Path(__file__).resolve().parents[1] / 'stations' / 'script' / 'pictures.py')
    P = importlib.util.module_from_spec(sp); sp.loader.exec_module(P)
    s = _mk([('Picture turning off fifty blaring phone notifications to sit in silence.', {'kind': 'icon', 'name': 'phone', 'label': 'Phone', 'anchor': 'phone'}),
             ('Turn off your phone for ten whole minutes right this afternoon.', {'kind': 'icon', 'name': 'emoji:\U0001F4F1', 'label': 'Phone', 'anchor': 'phone'})])
    done = []; P.dedupe(s, done)
    ids = [P._pic_id(x['item']) for x in s['panels'][0]['sentences']]
    assert len(set(ids)) == 2, (ids, done)


def test_related_canvas_drawing_is_kept_and_no_face_is_picked():
    import importlib.util, pathlib
    sp = importlib.util.spec_from_file_location('q2c', pathlib.Path(__file__).resolve().parents[1] / 'stations' / 'script' / 'quality.py')
    Q = importlib.util.module_from_spec(sp); sp.loader.exec_module(Q)
    s = _mk([('Imagine a tired stranger standing on a cold morning.', {'kind': 'icon', 'name': 'snow', 'label': 'Cold morning', 'anchor': 'morning'}),
             ('The real power is found in this daily act.', {'kind': 'icon', 'name': 'calendar', 'label': 'Daily habit', 'anchor': 'daily'})])
    ch = []; Q.match_labels(s, ch)
    assert [x['item']['name'] for x in s['panels'][0]['sentences']] == ['snow', 'calendar'], ch


def test_room_titles_share_no_word():
    import importlib.util, pathlib
    sp = importlib.util.spec_from_file_location('q2c', pathlib.Path(__file__).resolve().parents[1] / 'stations' / 'script' / 'quality.py')
    Q = importlib.util.module_from_spec(sp); sp.loader.exec_module(Q)
    s = {'title': 'Kempis: x', 'panels': [
        {'title': 'The Inner Calm', 'sentences': [{'say': 'Inner calm beats outer noise.', 'item': None}]},
        {'title': 'The Vault Room', 'sentences': [{'say': 'Your inner calm grows when the phone rests in a drawer.', 'item': None}]}]}
    ch = []; Q.fix_room_titles(s, ch, ask=lambda a, b: {'title': 'The Inner Calm'})
    assert s['panels'][1]['title'].lower() != 'the inner calm', s['panels'][1]['title']


# ---- round 2d (2026-12-21 2:00 PM CT, test run 50881530470) ----
def _load(name):
    import importlib.util, pathlib
    sp = importlib.util.spec_from_file_location(name + '2d', pathlib.Path(__file__).resolve().parents[1] / 'stations' / 'script' / (name + '.py'))
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


def test_stock_bridges_are_empty_transitions_and_real_lines_are_not():
    Q = _load('quality')
    for bad in ("And that is where the secret power really begins.", "And that is where the frantic daily rush begins.",
                "But the deeper truth hides inside your own thoughts.", "The real power is found in this daily act."):
        assert Q.transition(bad), bad
    for good in ("Heavy rain beats down on his thin canvas tent outside.", "And that is where the Roman army lost three legions in the forest.",
                 "Write down three things you can actually fix right now.", "The real cause is a tired brain after ten hours of work."):
        assert not Q.transition(good), good


def test_warm_hands_is_one_open_hand_not_clapping():
    P = _load('pictures')
    s = _mk([('It feels solid and real under your warm hands.', {'kind': 'text', 'text': 'Hands', 'anchor': 'hands'})])
    done = []; P.named_first(s, done)
    it = s['panels'][0]['sentences'][0]['item']
    assert it.get('name') == 'emoji:\u270B', (it, done)


def test_over_cap_note_never_takes_a_shape_or_another_lines_word():
    P = _load('pictures')
    s = _mk([('Russell proves the table is an illusion.', {'kind': 'text', 'text': 'Illusion', 'anchor': 'illusion'}),
             ('Your mind builds the whole room from sensory signals.', {'kind': 'icon', 'name': 'emoji:\U0001F9E0', 'label': 'Mind', 'anchor': 'mind'}),
             ("Isn't it odd how perception shapes reality daily?", {'kind': 'text', 'text': 'Daily', 'anchor': 'daily'})])
    done = []; P.cap_sticky(s, done)
    for x in s['panels'][0]['sentences']:
        it = x['item']
        if it.get('kind') == 'icon': assert not P._weak_pic(P._emoji_of(it)), it


def _mk(rows):
    return {'panels': [{'title': 'Room', 'sentences': [{'say': say, 'item': dict(item)} for say, item in rows]}]}


def test_round2e_no_passport_control_and_one_book_one_bag():
    # run 50883669468: 'control your reactions' drew PASSPORT CONTROL; a canvas book plus the open-book emoji; a canvas bag plus a backpack
    v = P._vocab()
    assert '\U0001F6C2' not in {str(c).replace('\ufe0f', '') for c in v.values()}
    assert v.get('control', '').replace('\ufe0f', '') == '\U0001F39B'
    assert P._pic_id({'kind': 'icon', 'name': 'emoji:📖'}) == P._pic_id({'kind': 'icon', 'name': 'emoji:📕'})
    assert P._pic_id({'kind': 'icon', 'name': 'emoji:🎒'}) == P._pic_id({'kind': 'icon', 'name': 'emoji:👜'})
    s = _mk([('Aurelius wrote these thoughts in his private journal every night.', {'kind': 'icon', 'name': 'emoji:📕', 'label': 'journal'}),
             ('Do this today by reading the classic book Meditations at your desk.', {'kind': 'icon', 'name': 'emoji:📖', 'label': 'Book'})])
    done = []; P.dedupe(s, done)
    ids = [P._pic_id(x['item']) for x in s['panels'][0]['sentences']]
    assert ids[0] != ids[1] or any('repeat kept' in d.get('why', '') for d in done)


def test_round2f_notes_over_the_cap_are_drawn_without_a_model():
    # run 50885571450: no model answered and six notes stayed (Information, Around, View, Tricks, Problem, Insight)
    rows = [('Pure intellect only processes surface level information.', {'kind': 'text', 'text': 'Information'}),
            ('Deep understanding totally transforms how you view your life.', {'kind': 'text', 'text': 'View'}),
            ('Stop relying purely on surface level mental tricks.', {'kind': 'text', 'text': 'Tricks'}),
            ('Shine your bright attention on one tough problem.', {'kind': 'text', 'text': 'Problem'}),
            ('Write down your deepest moral insight right now.', {'kind': 'text', 'text': 'Insight'})]
    s = P.apply(_mk(rows), ask=None)
    notes = [x['item'] for x in s['panels'][0]['sentences'] if x['item'].get('kind') == 'text']
    assert len(notes) <= P.MAX_STICKY, notes
    pics = [P._pic_id(x['item']) for x in s['panels'][0]['sentences'] if x['item'].get('kind') != 'text']
    assert len(pics) == len(set(pics)), pics


def test_round2f_patient_ask_retries_when_no_model_answers(monkeypatch):
    import time
    monkeypatch.setattr(time, 'sleep', lambda s: None)
    calls = []
    def ask(system, user):
        calls.append(1)
        if len(calls) < 3: raise RuntimeError('pictures: no model answered (busy)')
        return {'items': []}
    log = []
    assert P._patient(ask, log)('s', 'u') == {'items': []} and len(calls) == 3 and len(log) == 2


def test_round2g_second_heart_takes_a_scene_word_and_siblings_split_authors(monkeypatch):
    s = _mk([('Machiavelli warns that choosing love over fear costs you your crown.', {'kind': 'icon', 'name': 'emoji:❤', 'label': 'Love'}),
             ('Their loyalty vanished because love is a very fickle bond.', {'kind': 'icon', 'name': 'heart', 'label': 'love'})])
    done = []; P.dedupe(s, done)
    ids = [P._pic_id(x['item']) for x in s['panels'][0]['sentences']]
    assert ids[0] != ids[1], (ids, done)
    import importlib, os
    sys.path.insert(0, str(_root)); A = importlib.import_module('wb_auto')
    books = [{'title': 'T%d' % i, 'author': a} for i, a in enumerate(['Aurelius', 'Machiavelli', 'Seneca', 'Wagner'])]
    monkeypatch.setattr(A.random, 'random', lambda: 0.99)
    got = {}
    for job in ('short1', 'short2'):
        monkeypatch.setenv('JOB', job)
        got[job] = {A.pick_book([], books)['author'] for _ in range(40)}
    assert not (got['short1'] & got['short2']), got


def test_round2h_weak_note_long_is_never_the_kept_note():
    s = P.apply(_mk([("Why try to fit inside someone else's borrowed beliefs all day long?", {'kind': 'text', 'text': 'Long'})]), ask=None)
    assert s['panels'][0]['sentences'][0]['item'].get('kind') != 'text'
    v = P._vocab(); assert v['tool'] == '\U0001F527' and v['map'].startswith('\U0001F5FA')
