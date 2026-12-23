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
    # 2026-12-23: a picture is now drawn once per video, so 7 repeats of a thing already drawn (an anchor in three rooms,
    # test build 51070117501) became words: 70 right + 5 books on the recorded answers, was 77 + 5 (counted this day).
    assert tot['right'] + tot['book'] >= 75, tot                               # and it still draws: not a board of words only


def test_replay_without_any_model_draws_no_wrong_picture():
    tot, _ = sm_see_replay.run('recorded', answers={}, show=False)
    assert tot['WRONG'] == 0 and tot['note'] == 0, tot


# ---- coverage (2026-12-22, test build 51065809519: 9 of 12 lines of the James Short were words, with 0 wrong pictures) ----

JAMES = ['Can a simple vision give James proof of real knowledge?',
         'Picture standing in a quiet, dark room right now.',
         'You suddenly feel the surprising warmth of a heater.',
         'William James wrote about these hidden inner experiences.']


def _james():
    s = script('James: Are Visions Real Knowledge? ⚡', JAMES)
    return see.apply(s, model([(None, None, None, 'real knowledge'), ('dark room', 'room', 'place', 'dark room'),
                               ('heater', 'heater', 'device', 'warmth of a heater'), (None, None, None, 'inner experiences')]))


def test_a_place_or_material_word_in_front_is_still_the_thing():
    assert see.lookup('kitchen table') == ('hand:table', 'table')
    assert see.lookup('a small pocket notebook')[0] == 'line:notebook'
    assert see.lookup('trash bag') == (None, None) and see.lookup('light switch')[0] == 'hand:light_switch'


def test_the_menu_is_drawable_one_word_names_and_the_same_for_the_same_seed():
    m = see.menu(90, 'seed-a')
    assert m == see.menu(90, 'seed-a') and m != see.menu(90, 'seed-b') and 60 <= len(m) <= 90
    for name in m:
        pic, _n = see.lookup(name)
        assert pic and ' ' not in name and name not in see.MENU_SKIP and name not in see.AMBIG, name
    assert not {'bald', 'foggy', 'gust', 'khanda', 'friends'} & set(see.menu(400, 'x'))


def test_a_room_under_its_floor_gets_its_words_lines_rewritten_around_a_drawable_object():
    s = _james()
    assert sum(1 for it in items(s) if not it.get('_plain')) == 1            # only the opening book
    asked = {}
    def writer(system, user):
        asked.setdefault('user', user)        # the first call is the rewrite; a later one is the sense check
        return {'lines': [{'i': 2, 'say': 'Picture a single candle burning in a quiet room.', 'word': 'candle', 'ok': True},
                          {'i': 3, 'say': 'A sudden warmth reaches you like an open window.', 'word': 'window', 'ok': True}]}
    s = see.repair(s, writer, seed='t')
    it = items(s)
    assert it[1]['name'] == 'emoji:🕯️' and it[1]['label'] == 'Candle' and it[2]['name'] == 'emoji:🪟'
    assert s['panels'][0]['sentences'][1]['say'].startswith('Picture a single candle')
    assert s['panels'][0]['sentences'][1]['say_before_pictures'] == JAMES[1]
    cov = s['quality']['pictures']['coverage']
    assert cov['asked'] == [2, 3] and len(cov['rewritten']) == 2 and cov['after'][0]['pictures'] == 3
    assert 'Rewrite ONLY these sentence numbers: 2, 3' in asked['user'] and 'Objects you may use: ' in asked['user']
    assert 'book' not in asked['user'].split('Objects you may use: ')[1].split(', ')      # already drawn in this video


def test_the_hook_and_the_last_line_are_never_rewritten_and_a_bad_rewrite_changes_nothing():
    s = _james()
    def writer(system, user):
        return {'lines': [{'i': 1, 'say': 'A lamp shows James the truth.', 'word': 'lamp'},                 # the hook: not asked, ignored
                          {'i': 2, 'say': 'Sit in a room and hammer out what you feel today.', 'word': 'hammer'},   # used as a verb
                          {'i': 3, 'say': 'Warmth is like a heater.', 'word': 'heater'},                            # too short, and no picture
                          {'i': 4, 'say': 'James kept a small lamp beside his private notes.', 'word': 'lamp'}]}    # the last line: not asked
    before = [x['say'] for x in s['panels'][0]['sentences']]
    s = see.repair(s, writer, seed='t')
    assert [x['say'] for x in s['panels'][0]['sentences']] == before
    cov = s['quality']['pictures']['coverage']
    assert cov['asked'] == [2, 3] and cov['rewritten'] == [] and len(cov['refused']) == 2


def test_a_picture_already_in_the_video_is_not_used_twice_by_a_rewrite_and_no_writer_means_no_change():
    s = _james()
    s = see.repair(s, lambda a, b: {'lines': [{'i': 2, 'say': 'Picture one candle burning in a quiet room tonight.', 'word': 'candle', 'ok': True},
                                              {'i': 3, 'say': 'Another candle warms your cold hands right now.', 'word': 'candle', 'ok': True}]}, seed='t')
    cov = s['quality']['pictures']['coverage']
    assert len(cov['rewritten']) == 1 and 'already used' in cov['refused'][0]
    s2 = _james(); before = json.dumps(s2['panels'])
    assert json.dumps(see.repair(s2, None)['panels']) == before
    def broken(a, b): raise RuntimeError('429')
    assert json.dumps(see.repair(s2, broken)['panels']) == before


def test_a_room_at_its_floor_is_left_alone():
    s = script('T', ['A candle burns on the desk tonight.', 'A ladder leans on the old wall.', 'A key opens the small door.', 'Nothing here names a thing at all.'])
    s = see.apply(s, model([('candle', 'candle', 'object', 'candle'), ('ladder', 'ladder', 'object', 'ladder'), ('key', 'key', 'object', 'key'), (None, None, None, 'thing')]))
    called = []
    s = see.repair(s, lambda a, b: called.append(1) or {'lines': []})
    assert not called and s['quality']['pictures']['coverage']['asked'] == []


def test_words_never_repeat_a_thing_already_drawn_in_the_room():
    # test build 51062118564 short2: "Metal wheel" written beside the drawing of the wheel
    s = script('Schopenhauer: The Trap ⚠️', ['A hamster runs on a squeaky wheel inside.', 'You spin that metal wheel every single morning without rest.'])
    s = see.apply(s, model([('wheel', 'wheel', 'object', 'squeaky wheel'), ('wheel', 'wheel', 'object', 'metal wheel')]))
    a, b = items(s)
    assert a['kind'] == 'icon' and b.get('_plain') and 'wheel' not in b['text'].lower() and b['text'].strip()


def test_an_object_stuck_on_the_end_of_the_old_sentence_is_refused_and_the_sense_check_can_only_refuse():
    # test build 51070117501 (2026-12-22): "Treat every single person with deep respect using a shovel." was spoken.
    assert see._tacked('Treat every single person with deep respect and care.', 'Treat every single person with deep respect using a shovel.', 'shovel')
    assert not see._tacked('Would you want someone treating you with harsh disrespect?', 'Harsh disrespect is a heavy anchor pulling you right down.', 'anchor')
    s = _james(); before = [x['say'] for x in s['panels'][0]['sentences']]
    stuck = before[1].rstrip('.') + ' with a candle.'
    got = see.repair(s, lambda a, b: {'lines': [{'i': 2, 'say': stuck, 'word': 'candle', 'ok': True}]}, seed='t')
    assert [x['say'] for x in got['panels'][0]['sentences']] == before
    assert any('stuck on the end' in r for r in got['quality']['pictures']['coverage']['refused'])
    # the sense check says no, or does not answer: the line stays exactly as written
    for judge in ({'lines': [{'i': 2, 'ok': False}]}, {'lines': []}, None):
        s = _james()
        def writer(system, user, judge=judge):
            if system == see.SENSE_SYSTEM:
                if judge is None: raise RuntimeError('429')
                return judge
            return {'lines': [{'i': 2, 'say': 'Picture a single candle burning in a quiet room.', 'word': 'candle'}]}
        got = see.repair(s, writer, seed='t')
        assert [x['say'] for x in got['panels'][0]['sentences']] == before, judge
        assert got['quality']['pictures']['coverage']['rewritten'] == []


def test_a_refused_rewrite_gets_one_more_try_with_the_reason():
    s = _james(); calls = []
    def writer(system, user):
        calls.append(user)
        if system == see.SENSE_SYSTEM: return {'lines': [{'i': 2, 'ok': True}, {'i': 3, 'ok': True}]}
        if 'first try was refused' in user:
            return {'lines': [{'i': 3, 'say': 'A sudden warmth reaches you like an open window.', 'word': 'window'}]}
        return {'lines': [{'i': 2, 'say': 'Picture a single candle burning in a quiet room.', 'word': 'candle'},
                          {'i': 3, 'say': 'Sit in a room and hammer out what you feel today.', 'word': 'hammer'}]}
    got = see.repair(s, writer, seed='t')
    cov = got['quality']['pictures']['coverage']
    assert len(cov['rewritten']) == 2 and cov['refused'] == [] and len(calls) == 3
    assert '3: the word is used as a verb' in calls[1]


def test_a_picture_is_drawn_once_in_a_video_the_second_time_the_line_shows_words():
    s = {'title': 'T', 'panels': [{'title': 'A', 'sentences': [{'say': 'He wrote it in a small book.', 'item': {}}, {'say': 'Craving is a heavy anchor on your day.', 'item': {}}]},
                                  {'title': 'B', 'sentences': [{'say': 'You drop the heavy anchor at last.', 'item': {}}, {'say': 'Sit on a soft sofa tonight.', 'item': {}}]}]}
    ans = {'lines': [{'i': 1, 'thing': 'book', 'word': 'book', 'kind': 'object'}, {'i': 2, 'thing': 'anchor', 'word': 'anchor', 'kind': 'object'},
                     {'i': 3, 'thing': 'anchor', 'word': 'anchor', 'kind': 'object'}, {'i': 4, 'thing': 'sofa', 'word': 'sofa', 'kind': 'object'}]}
    got = see.apply(s, lambda a, b: ans)
    it = [x['item'] for p in got['panels'] for x in p['sentences']]
    assert it[1].get('name') == 'emoji:⚓' and it[2].get('_plain') and it[3].get('name') == 'emoji:🛋️'
