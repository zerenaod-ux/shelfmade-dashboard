"""ShelfMade drawings round 4 (2026-12-22): the picture comes from the MEANING of the line, by name, or the line shows its words.

Each test names the round-3 run that showed the fault it keeps out. No model, no font and no network are needed:
the model is a stand-in that returns a fixed answer."""
import copy, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / 'systems' / 'shelfmade' / 'stations' / 'script'), str(ROOT / 'tools')]
import see, frame_judge, sm_see_replay

FIX = Path(__file__).resolve().parent / 'fixtures'


def script(title, lines, items=None):
    return {'title': title, 'panels': [{'title': 'The Room', 'sentences': [{'say': s, 'item': dict((items or {}).get(k, {'kind': 'icon', 'name': 'emoji:📦', 'label': 'x', 'anchor': s.split()[0]}))} for k, s in enumerate(lines)]}]}


def model(lines, title=(None, None)):
    return lambda system, user: {'title_thing': title[0], 'title_word': title[1],
                                 'lines': [{'i': k + 1, 'thing': t, 'word': w, 'kind': kd, 'key': key} for k, (t, w, kd, key) in enumerate(lines)]}


def items(s):
    return [x['item'] for p in s['panels'] for x in p['sentences']]


# ---- the picture set is looked up by NAME, never by a part of a longer name ----

def test_a_part_of_a_longer_name_is_not_a_picture():
    assert see.lookup('board') == (None, 'board')          # run 51025544329: a film CLAPPER BOARD for 'moves on the board'
    assert see.lookup('open')[0] is None                   # runs 51041233435, 51050044824: an OPEN LOCK for 'open tabs', 'open your hands'
    assert see.lookup('glass') == (None, 'glass')          # run 51041233435: a GLASS OF MILK for a glass lens
    assert see.lookup('floor') == (None, 'floor')          # run 51050044824: a broom for 'on the floor'
    assert see.lookup('control')[0] is None                # run 51030126610: CONTROL KNOBS for 'strict control'
    assert see.lookup('off')[0] is None                    # run 51044865104: MOBILE PHONE OFF for 'pay off'
    assert see.lookup('cross')[0] is None                  # run 51044865104: an ORTHODOX CROSS for 'can ever cross'
    assert see.lookup('check')[0] is None                  # run 51041233435: a CHECK MARK for 'check in with yourself'


def test_everyday_things_have_their_own_picture():
    assert see.lookup('table')[0] == 'hand:table'          # run 51037569285: a table became wood, then a computer
    assert see.lookup('light switch')[0] == 'hand:light_switch'
    assert see.lookup('lens')[0] == 'emoji:🔍' and see.lookup('magnifying glass')[0] == 'emoji:🔍'
    assert see.lookup('browser tabs')[0] == 'line:tabs' and see.lookup('fence')[0] == 'line:fence'
    assert see.lookup('flashlight')[0] == 'emoji:🔦'       # run 51037569285: a RUNNER stood under 'a small, dim flashlight'
    assert see.lookup('backpack')[0] == 'emoji:🎒' and see.lookup('shelves')[0] == 'hand:shelves'


def test_describing_words_may_be_dropped_but_a_noun_in_front_may_not():
    assert see.lookup('a heavy wooden hammer')[0] == 'emoji:🔨'
    assert see.lookup('cold granite rocks')[0] == 'emoji:🪨'
    assert see.lookup('trash bag')[0] is None              # run 51041233435: a school backpack for 'one bag of clutter'
    assert see.lookup('stadium noise')[0] is None
    assert see.lookup('bank account')[0] is None


def test_every_line_picture_is_a_file_the_build_can_draw():
    cat = see.catalogue()
    import wb_icons
    line = json.loads((ROOT / 'systems' / 'shelfmade' / 'picture_set' / 'line_icons.json').read_text())['icons']
    for name, pic in cat.items():
        if not pic: continue
        if pic.startswith('hand:'): assert pic[5:] in wb_icons.ICONS, name
        if pic.startswith('line:'): assert pic[5:] in line and line[pic[5:]]['strokes'], name


# ---- the model's choice is only used when the line really names the thing ----

def test_a_thing_the_line_does_not_name_is_refused():
    say = 'Leave your heavy backpack on the floor and rest today.'
    assert see.choose({'thing': 'broom', 'word': 'floor', 'kind': 'object'}, say, set()) == (None, None)     # run 51050044824
    assert see.choose({'thing': 'broom', 'word': 'broom', 'kind': 'object'}, say, set()) == (None, None)     # the word is not in the line
    assert see.choose({'thing': 'backpack', 'word': 'backpack', 'kind': 'object'}, say, set()) == ('emoji:🎒', 'backpack')


def test_a_verb_never_draws():
    assert see.choose({'thing': 'pick axe', 'word': 'pick', 'kind': 'tool'}, 'Pick the single belief that earns cash in hand.', set())[0] is None
    assert see.choose({'thing': 'cross', 'word': 'cross', 'kind': 'object'}, 'That sweat creates a boundary no neighbor can ever cross.', set())[0] is None
    assert see.choose({'thing': 'lock', 'word': 'lock', 'kind': 'object'}, 'Lock your personal boundaries tightly so you stay truly safe always.', set())[0] is None
    assert see.choose({'thing': 'watch', 'word': 'watch', 'kind': 'device'}, 'You watch the clock all day.', set())[0] is None
    # a noun after 'with' stays a noun ('stuffed with bricks you refuse'): the first replay of round 4 lost this picture
    assert see.choose({'thing': 'bricks', 'word': 'bricks', 'kind': 'object'}, 'This bag is stuffed with bricks you refuse to leave home.', set())[0] == 'emoji:🧱'


def test_a_word_with_two_meanings_needs_the_right_kind():
    say = 'The bat flew out of the old barn at night.'
    assert see.choose({'thing': 'bat', 'word': 'bat', 'kind': 'animal'}, say, set())[0] == 'emoji:🦇'
    assert see.choose({'thing': 'bat', 'word': 'bat', 'kind': 'tool'}, say, set())[0] is None
    assert see.choose({'thing': 'bank', 'word': 'bank', 'kind': 'place'}, 'We sat on the bank of the river.', set())[0] is None


# ---- the whole step ----

KEMPIS = ['Why does Kempis say grand plans make you go blind?', "You're hiking a steep hill while wearing a heavy backpack.",
          'This bag is stuffed with bricks you refuse to leave home.', 'Open your empty hands to receive daily grace without striving harder.',
          'Drop the heavy backpack right now and walk in true freedom.', 'Leave your heavy backpack on the floor and rest today.']
KEMPIS_ANS = [(None, None, None, 'go blind'), ('backpack', 'backpack', 'object', 'heavy backpack'), ('bricks', 'bricks', 'object', 'stuffed with bricks'),
              ('open padlock', 'open', 'object', 'empty hands'), ('backpack', 'backpack', 'object', 'true freedom'), ('broom', 'floor', 'object', 'rest today')]


def test_no_sticky_note_no_guess_and_the_opening_is_a_picture():
    s = see.apply(script('Kempis: Stop Chasing Greatness or Lose Your Sight 🕊', KEMPIS), model(KEMPIS_ANS))
    it = items(s)
    assert it[0]['kind'] == 'icon' and it[0]['name'] == 'emoji:📖' and it[0]['label'] == 'Kempis'      # runs 51044865104, 51050044824 opened on a sticky note
    assert it[1]['name'] == 'emoji:🎒' and it[2]['name'] == 'emoji:🧱'
    assert it[3] == {'kind': 'text', 'text': 'Empty hands', 'anchor': 'empty', 'color': 'k', '_plain': True}   # 'open' drew an open padlock twice
    assert it[4]['kind'] == 'text' and it[4]['_plain']                                                   # the backpack again in the same room: its words
    assert it[5]['kind'] == 'text' and it[5]['text'] == 'Rest today'                                     # not a broom
    assert all(not x.get('_card') for x in it) and all(x.get('_locked') or x.get('_plain') for x in it)
    q = s['quality']['pictures']
    assert q['mode'] == 'meaning' and q['by'] == 'model' and q['sticky_notes'] == 0 and q['pictures'] == 3 and q['words'] == 3


def test_the_label_is_the_word_of_the_line_that_names_the_picture():
    s = see.apply(script('Marden: Fix Your Mind 🎯', ['Marden says focus wins.', 'Picture sunlight passing clean through a clear glass magnifying lens.',
                                                     'You bounce between a dozen open tabs on your computer screen.']),
                  model([(None, None, None, 'focus wins'), ('magnifying glass', 'lens', 'tool', 'magnifying lens'), ('browser tabs', 'tabs', 'device', 'open tabs')]))
    it = items(s)
    assert (it[1]['name'], it[1]['label'], it[1]['anchor']) == ('emoji:🔍', 'Lens', 'lens')             # run 51041233435: a glass of milk labelled 'Glass'
    assert (it[2]['name'], it[2]['label']) == ('line:tabs', 'Tabs')                                     # run 51041233435: an open padlock labelled 'Open'


def test_the_title_thing_opens_when_the_hook_line_has_none():
    s = see.apply(script('Russell: You Have Never Seen a Real Table 🧐', ['Russell says nothing you see is what it seems.', 'You touch smooth brown wood.']),
                  model([(None, None, None, 'what it seems'), ('wood', 'wood', 'object', 'brown wood')], title=('table', 'Table')))
    assert items(s)[0]['name'] == 'table' and items(s)[0]['label'] == 'Table'


def test_a_number_stays_but_never_opens():
    num = {'kind': 'number', 'text': '$28', 'anchor': 'twenty-eight'}
    s = see.apply(script('Thoreau: Live On Nothing 🪵', ['Thoreau bought freedom for 28 dollars.', 'He spent just 28 dollars on his shelter.'], {0: num, 1: num}),
                  model([('dollars', 'dollars', 'object', '28 dollars'), ('dollars', 'dollars', 'object', '28 dollars')]))
    it = items(s)
    assert it[0]['kind'] == 'icon' and it[0]['name'] == 'emoji:💵'
    assert it[1]['kind'] == 'number' and it[1]['text'] == '$28' and it[1]['_locked']


def test_a_symbol_only_for_a_line_with_no_thing_and_only_when_switched_on():
    lines = ['Emerson says trust yourself.', 'Your daily peace gets crushed by your own ambitions.']
    ans = [(None, None, None, 'trust yourself'), (None, None, None, 'daily peace')]
    assert items(see.apply(script('Emerson: Trust 🌱', lines), model(ans)))[1]['name'] == 'emoji:🕊️'
    assert items(see.apply(script('Emerson: Trust 🌱', lines), model(ans), symbols=False))[1]['kind'] == 'text'


def test_without_a_model_only_an_exactly_named_picture_stays():
    its = {0: {'kind': 'icon', 'name': 'emoji:🔨', 'label': 'hammer', 'anchor': 'hammer'}, 1: {'kind': 'icon', 'name': 'emoji:🔓', 'label': 'Open', 'anchor': 'open'},
           2: {'kind': 'text', 'text': 'Hammer', 'anchor': 'truth'}}
    s = see.apply(script('James: The Only Truth Is What Works 💡', ['Picture holding a heavy wooden hammer for a nail.', 'You bounce between a dozen open tabs.',
                                                                'James proves that truth is nothing more than a useful idea.'], its), None)
    it = items(s)
    assert it[0]['kind'] == 'icon' and it[0]['name'] == 'emoji:🔨'          # the line names a hammer; opening is a picture
    assert it[1]['kind'] == 'text' and it[1]['_plain']                      # 'open' names nothing
    assert it[2].get('_plain') or it[2]['kind'] == 'icon'
    assert s['quality']['pictures']['by'] == 'local rules'
    bad = see.apply(script('James: Truth 💡', ['x'], {}), lambda a, b: (_ for _ in ()).throw(RuntimeError('no free model answered')))
    assert bad['quality']['pictures']['by'] == 'local rules' and 'no model answer' in bad['quality']['pictures']['log'][0]


def test_key_words_come_from_the_line():
    say = 'Follow Christ closely to avoid the blindness of selfish ambition.'
    assert see.key_of({'key': 'selfish ambition'}, say) == 'selfish ambition'
    assert see.key_of({'key': 'be humble'}, say) == 'selfish ambition'       # not words of the line: the local pick
    assert see.key_of({'key': 'Kempis'}, 'Kempis says grand plans make you go blind.', 'Kempis') != 'Kempis'


# ---- the frame judge can only remove ----

def test_the_frame_judge_turns_a_failed_drawing_into_words_and_keeps_the_opening_a_picture():
    s = see.apply(script('Kempis: Stop Chasing Greatness 🕊', KEMPIS), model(KEMPIS_ANS))
    looker = lambda images, prompt, log: {'pictures': [{'n': 1, 'looks_like': 'an open book', 'ok': True}, {'n': 2, 'looks_like': 'a red blob', 'ok': False},
                                                       {'n': 3, 'looks_like': 'a brick wall', 'ok': True}]}
    out = frame_judge.apply(copy.deepcopy(s), looker=looker, renderer=lambda sc, d: _fake_rooms(sc, d))
    it = items(out)
    assert it[0]['name'] == 'emoji:📖' and it[2]['name'] == 'emoji:🧱'
    assert it[1]['kind'] == 'text' and it[1]['_plain'] and it[1]['text'] == 'Heavy backpack'
    rep = out['quality']['frame_judge']
    assert rep['checked'] == 3 and rep['dropped'][0]['looks_like'] == 'a red blob'
    quiet = frame_judge.apply(copy.deepcopy(s), looker=lambda *a: None, renderer=lambda sc, d: _fake_rooms(sc, d))
    assert items(quiet) == items(s) and quiet['quality']['frame_judge']['skipped'] == 'no vision model answered'


def test_a_dropped_picture_becomes_the_lines_next_picture_before_it_becomes_words():
    # test build 51062118564 (Plato, 2026-12-22): the judge dropped the crowd and the line showed the WORDS "Glowing
    # magnifying glass" although a magnifying glass has a picture
    lines = [['Would Plato show you why Socrates picked a cup over silence?'], ['An angry judge hands you a heavy gavel and a bright lamp today.']]
    ans = {'lines': [{'i': 1, 'things': [{'thing': 'cup', 'word': 'cup', 'kind': 'object'}], 'key': 'over silence'},
                     {'i': 2, 'things': [{'thing': 'gavel', 'word': 'gavel', 'kind': 'tool'}, {'thing': 'lamp', 'word': 'lamp', 'kind': 'object'}], 'key': 'angry judge'}]}
    s = see.apply({'title': 'Plato: The Cup', 'panels': [{'title': 'Room %d' % (k + 1), 'sentences': [{'say': x, 'item': {'kind': 'text', 'text': 'x', 'anchor': 'x'}} for x in p_]}
                                                         for k, p_ in enumerate(lines)]}, lambda a, b: ans)
    it = [x['item'] for p_ in s['panels'] for x in p_['sentences']]
    assert it[1]['name'] == 'line:gavel' and it[1]['_alts'] == [['line:lamp', 'lamp']], it[1]
    looker = lambda images, prompt, log: {'pictures': [{'n': 1, 'looks_like': 'a cup', 'ok': True}, {'n': 2, 'looks_like': 'a mallet', 'ok': False}]}
    out = frame_judge.apply(copy.deepcopy(s), looker=looker, renderer=lambda sc, d: _fake_rooms(sc, d))
    it = [x['item'] for p_ in out['panels'] for x in p_['sentences']]
    assert it[1]['kind'] == 'icon' and it[1]['name'] == 'line:lamp' and it[1]['label'] == 'Lamp', it[1]
    assert 'next picture' in out['quality']['frame_judge']['dropped'][0]['now']


def _fake_rooms(sc, d):
    out = []
    for k in range(len(sc['panels'])):
        f = Path(d) / ('room%d.jpg' % (k + 1)); f.write_bytes(b'jpg'); out.append(str(f))
    return out


# ---- the 14 round-3 Shorts ----

def test_round3_as_built_drew_many_pictures_that_are_not_the_thing():
    tot, _ = sm_see_replay.run('built', show=False)
    assert tot['WRONG'] == 97 and tot['note'] == 9 and tot['right'] == 56      # the measure round 4 started from (2026-12-22)


def test_replay_of_the_14_round3_shorts_draws_no_wrong_picture():
    f = FIX / 'round3_see_answers.json'
    if not f.exists():
        import pytest; pytest.skip('the model answers are recorded by the first sm-see-replay run')
    answers = json.loads(f.read_text())['answers']
    tot, _ = sm_see_replay.run('recorded', answers=answers, show=False)
    assert tot['WRONG'] == 0 and tot['note'] == 0, tot
    assert tot['right'] + tot['book'] >= 78, tot                               # and it still draws: not a board of words only


def test_replay_without_any_model_draws_no_wrong_picture():
    tot, _ = sm_see_replay.run('recorded', answers={}, show=False)
    assert tot['WRONG'] == 0 and tot['note'] == 0, tot
