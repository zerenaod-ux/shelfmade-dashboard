"""ShelfMade drawing station (2026-12-21): pictures match their room, at most one sticky note per Short.
Built from the Dec 21 read-back of run 50817151780: Fog, Targets, Hall and Loop were sticky notes; Rules got a ruler."""
import sys
from pathlib import Path
_root = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(_root), str(Path(__file__).resolve().parents[1] / 'stations' / 'script')]
import pictures as P


def _short():
    return {'title': 'Hawkins: Success Is Built', 'panels': [
        {'title': 'The Sales Floor', 'sentences': [
            {'say': 'Hawkins said every sale follows the same rules.', 'item': {'kind': 'icon', 'name': 'emoji:📏', 'label': 'Rules', 'anchor': 'rules'}},
            {'say': 'Most people walk through a fog of doubt.', 'item': {'kind': 'text', 'text': 'Fog', 'anchor': 'fog'}}]},
        {'title': 'The Long Hall', 'sentences': [
            {'say': 'He set clear targets every single morning.', 'item': {'kind': 'text', 'text': 'Targets', 'anchor': 'targets'}},
            {'say': 'The loop of habit builds the result.', 'item': {'kind': 'text', 'text': 'Loop', 'anchor': 'loop'}}]},
        {'title': 'The Workshop', 'sentences': [
            {'say': 'Repeat the work until it feels easy.', 'item': {'kind': 'icon', 'name': 'emoji:🏋️', 'label': 'Repeats', 'anchor': 'repeat'}}]}]}


def _items(s):
    return [x['item'] for p in s['panels'] for x in p['sentences']]


def test_pun_drawings_are_swapped_without_any_model():
    s = P.apply(_short(), ask=None)
    it = _items(s)
    assert it[0]['name'] == 'emoji:📜'          # rules -> scroll, not a ruler
    assert it[4]['name'] == 'emoji:🔁'          # repeats -> repeat arrows, not a weightlifter


def test_at_most_one_sticky_note_without_any_model():
    s = P.apply(_short(), ask=None)
    notes = [i for i in _items(s) if i.get('kind') == 'text']
    assert len(notes) <= P.MAX_STICKY
    assert s['quality']['pictures']['sticky_notes'] <= 1


def test_named_first_then_judge_with_refusal_reasons():
    # Fog, Targets and Loop name drawable things, so they become a fog, a target and a loop with no model.
    # "Hall" names nothing we can draw: the judge is asked, its abstract and repeated proposals are refused with the reason.
    sh = _short()
    sh['panels'][1]['title'] = 'The Long Hall'
    sh['panels'][1]['sentences'].append({'say': 'Walk down the long hall of doubt.', 'item': {'kind': 'text', 'text': 'Hall', 'anchor': 'hall'}})
    calls = []

    def ask(system, prompt):
        if 'INSTANTLY' in prompt:   # the verify question (2026-12-21): a door for a hall is accepted
            return {'items': [{'n': 1, 'yes': True, 'reason': ''}]}
        calls.append(prompt)
        if len(calls) == 1:
            return {'items': [{'n': 5, 'ok': False, 'reason': 'note', 'object': 'idea', 'label': 'hall'}]}
        return {'items': [{'n': 5, 'ok': False, 'reason': 'note', 'object': 'door', 'label': 'hall'}]}
    s = P.apply(sh, ask=ask)
    it = _items(s)
    assert it[2]['name'] == 'emoji:🎯' and it[3]['name'] == 'emoji:➰'
    assert sum(1 for i in it if i['kind'] == 'text') <= 1   # fog draws as plain text (text-default emoji), so it may stay the one note
    assert len(calls) == 2 and 'REFUSED' in calls[1] and 'abstract' in calls[1]
    assert it[4]['name'] == 'emoji:🚪' and it[4]['label'] == 'Hall'
    pics = [i['name'] for i in it if i['kind'] == 'icon']
    assert len(pics) == len(set(pics))           # never the same picture twice


def test_a_label_not_in_the_line_is_replaced_by_a_word_of_the_line():
    sh = _short(); sh['panels'][0]['sentences'][1]['item'] = {'kind': 'text', 'text': 'Haze', 'anchor': 'doubt'}
    def ask(system, prompt):
        return {'items': [{'n': 2, 'ok': False, 'reason': 'note', 'object': 'umbrella', 'label': 'Weather'}]}
    s = P.apply(sh, ask=ask)
    assert _items(s)[1]['label'] in ('Doubt', 'Fog')


def test_model_failure_keeps_the_local_rules():
    def ask(system, prompt): raise RuntimeError('no model')
    s = P.apply(_short(), ask=ask)
    assert s['quality']['pictures']['sticky_notes'] <= 1
    assert any('judge' in l for l in s['quality']['pictures']['log'])


def test_every_item_keeps_an_anchor_said_in_its_line():
    """wb_build.make_spec needs item['anchor'] (run 50831299970 failed on KeyError 'anchor')."""
    def ask(system, prompt):
        return {'items': [{'n': 2, 'ok': False, 'reason': 'note', 'object': 'umbrella', 'label': 'doubt'},
                          {'n': 4, 'ok': False, 'reason': 'note', 'object': 'gear', 'label': 'habit'}]}
    s = P.apply(_short(), ask=ask)
    for p in s['panels']:
        for x in p['sentences']:
            a = x['item'].get('anchor')
            assert a is not None


def test_a_picture_the_line_names_is_never_replaced_and_no_faces():
    """Test run 50840256586: an APPLE under 'red apple' became a tree, a WOLF under 'lonely wolf' became a scared face."""
    sh = {'title': 'Hobbes: Life', 'panels': [{'title': 'The Wolf Pit', 'sentences': [
        {'say': 'Every man is a lonely wolf.', 'item': {'kind': 'icon', 'name': 'emoji:🐺', 'label': 'Lonely Wolf', 'anchor': 'wolf'}},
        {'say': 'He holds a red apple.', 'item': {'kind': 'icon', 'name': 'emoji:🍎', 'label': 'Red Apple', 'anchor': 'apple'}},
        {'say': 'Nobody keeps watch at night.', 'item': {'kind': 'text', 'text': 'Watch', 'anchor': 'watch'}}]}]}
    def ask(system, prompt):
        return {'items': [{'n': 1, 'ok': False, 'reason': 'x', 'object': 'fear', 'label': 'wolf'},
                          {'n': 2, 'ok': False, 'reason': 'x', 'object': 'tree', 'label': 'apple'},
                          {'n': 3, 'ok': False, 'reason': 'x', 'object': 'fear', 'label': 'watch'}]}
    s = P.apply(sh, ask=ask)
    it = [x['item'] for x in s['panels'][0]['sentences']]
    assert it[0]['name'] == 'emoji:🐺' and it[1]['name'] == 'emoji:🍎'
    assert not (it[2].get('kind') == 'icon' and it[2]['name'][6:7] in P.FACES)


def _plato():
    """Test run 50847311973 (Dec 21): a BRIDGE for 'death's just a doorway', a MOON for 'a warm glowing lightbulb', a BOX
    for 'your body is a jail cell'."""
    return {'title': 'Plato: Your Body Is a Prison', 'panels': [
        {'title': 'The Physical Body', 'sentences': [
            {'say': 'Plato insists your physical body is actually a jail cell.', 'item': {'kind': 'icon', 'name': 'emoji:🧍', 'label': 'Body', 'anchor': 'body'}},
            {'say': 'A warm glowing lightbulb turns on in your dark room.', 'item': {'kind': 'icon', 'name': 'emoji:🌑', 'label': 'Dark', 'anchor': 'dark'}}]},
        {'title': 'The Doorway', 'sentences': [
            {'say': "Truth: death's just a doorway, not a void.", 'item': {'kind': 'text', 'text': 'Doorway', 'anchor': 'doorway'}}]}]}


def test_doorway_becomes_a_door_with_no_model():
    s = P.apply(_plato(), ask=None)
    assert _items(s)[2]['name'].replace('\ufe0f', '') == 'emoji:🚪'


def test_a_thing_the_line_names_beats_the_judges_pick():
    def ask(system, prompt):
        if 'INSTANTLY' in prompt: return {'items': [{'n': 1, 'yes': True}]}
        return {'items': [{'n': 2, 'ok': False, 'reason': 'moon is not a lightbulb', 'object': 'moon', 'label': 'dark'}]}
    s = P.apply(_plato(), ask=ask)
    assert _items(s)[1]['name'].replace('\ufe0f', '') == 'emoji:💡'


def test_jail_cell_draws_a_named_jail_thing_not_a_box():
    def ask(system, prompt):
        if 'INSTANTLY' in prompt: return {'items': [{'n': 1, 'yes': True}]}
        return {'items': [{'n': 1, 'ok': False, 'reason': 'a person is not a jail', 'object': 'box', 'label': 'body'}]}
    s = P.apply(_plato(), ask=ask)
    assert _items(s)[0]['name'].replace('\ufe0f', '') == 'emoji:⛓'


def _plain():
    return {'title': 'T', 'panels': [{'title': 'The Hold', 'sentences': [
        {'say': 'Your worries hold you back every morning.', 'item': {'kind': 'icon', 'name': 'emoji:🧍', 'label': 'Worries', 'anchor': 'worries'}}]}]}


def test_a_refused_pick_goes_back_to_the_judge_with_the_reason():
    calls = []
    def ask(system, prompt):
        if 'INSTANTLY' in prompt:
            return {'items': [{'n': 1, 'yes': 'box' not in prompt, 'reason': 'a box says nothing about worries'}]}
        calls.append(prompt)
        obj = 'box' if len(calls) == 1 else 'backpack'
        return {'items': [{'n': 1, 'ok': False, 'reason': 'x', 'object': obj, 'label': 'worries'}]}
    s = P.apply(_plain(), ask=ask)
    assert len(calls) == 2 and 'would not link' in calls[1] and 'says nothing about worries' in calls[1]
    assert _items(s)[0]['name'].replace('\ufe0f', '') == 'emoji:🎒'


def test_a_refused_pick_twice_keeps_the_old_picture():
    def ask(system, prompt):
        if 'INSTANTLY' in prompt: return {'items': [{'n': 1, 'yes': False, 'reason': 'no'}]}
        return {'items': [{'n': 1, 'ok': False, 'reason': 'x', 'object': 'box', 'label': 'worries'}]}
    s = P.apply(_plain(), ask=ask)
    assert _items(s)[0]['name'] == 'emoji:🧍'


def test_no_picture_twice_and_no_weightlifter_for_a_burden():
    """Test run 50850750868: two anchors, two stars, a weightlifter for 'drop the extra weight', a note saying 'Entirely'."""
    sh = {'title': 'Emerson', 'panels': [
        {'title': 'The Heavy Anchor', 'sentences': [
            {'say': 'Your daily grind feels like dragging a heavy anchor.', 'item': {'kind': 'icon', 'name': 'emoji:⚓', 'label': 'anchor', 'anchor': 'anchor'}},
            {'say': 'Thoreau proved you can start fresh by leaving town entirely.', 'item': {'kind': 'text', 'text': 'Entirely', 'anchor': 'entirely'}}]},
        {'title': 'The Changing Fortune', 'sentences': [
            {'say': "Break the anchor's grip; shift your wagon's direction.", 'item': {'kind': 'text', 'text': 'Direction', 'anchor': 'direction'}},
            {'say': 'Drop the extra weight and step inside.', 'item': {'kind': 'icon', 'name': 'emoji:🏋️', 'label': 'Weight', 'anchor': 'weight'}}]}]}
    def ask(system, prompt):
        if 'INSTANTLY' in prompt: return {'items': [{'n': 1, 'yes': True}]}
        return {'items': [{'n': 3, 'ok': False, 'reason': 'note', 'object': 'compass', 'label': 'direction'}]}
    s = P.apply(sh, ask=ask)
    it = _items(s)
    pics = [i['name'].replace('\ufe0f', '') for i in it if i['kind'] == 'icon']
    assert len(pics) == len(set(pics))
    assert it[3]['name'].replace('\ufe0f', '') != 'emoji:🏋'
    assert not (it[1].get('kind') == 'text' and it[1].get('text') == 'Entirely' and not any(d.get('why', '').startswith('sticky kept') for d in s['quality']['pictures']['changed']))


def test_canvas_drawings_never_twice_and_weak_labels_fixed():
    """Run 50853257157: a SWITCH twice (canvas drawings were not counted), a label 'Completely'."""
    sh = {'title': 'Marden', 'panels': [
        {'title': 'The Mind', 'sentences': [
            {'say': 'Try flipping that switch to focus on one goal.', 'item': {'kind': 'icon', 'name': 'switch', 'label': 'Switch', 'anchor': 'switch'}}]},
        {'title': 'The Garden', 'sentences': [
            {'say': 'Flip the switch and water your main idea.', 'item': {'kind': 'icon', 'name': 'switch', 'label': 'Switch', 'anchor': 'switch'}},
            {'say': 'This weakens your mental roots completely.', 'item': {'kind': 'text', 'text': 'Completely', 'anchor': 'completely'}}]}]}
    s = P.apply(sh, ask=None)
    it = _items(s)
    ids = [P._pic_id(i) for i in it if i['kind'] == 'icon']
    assert len(ids) == len(set(ids))
    assert all(not str(i.get('label') or '').lower().endswith('ly') for i in it if i['kind'] == 'icon')


def test_verbs_and_text_glyphs_are_not_drawn_and_one_round_never_repeats():
    """Run 50856926586: a TRAIN for 'Train your mind', a TAPE DRIVE glyph for 'Drives', three horses in one judge round."""
    v = P._vocab()
    assert P._line_things('Train your rational mind to become a steady guide.', v, P._Q().ABSTRACT) == []
    assert v.get('drive') is None and v.get('drives') is None
    sh = {'title': 'Plato', 'panels': [{'title': 'The Chariot', 'sentences': [
        {'say': 'Your mind pulls like a wild horse.', 'item': {'kind': 'text', 'text': 'Horses', 'anchor': 'horse'}},
        {'say': 'One wild horse pulls toward wisdom.', 'item': {'kind': 'text', 'text': 'Wisdom', 'anchor': 'wisdom'}},
        {'say': 'The other horse craves a sweet treat.', 'item': {'kind': 'icon', 'name': 'emoji:🍩', 'label': 'Craving', 'anchor': 'craves'}}]}]}
    def ask(system, prompt):
        if 'INSTANTLY' in prompt: return {'items': [{'n': k, 'yes': True} for k in (1, 2, 3)]}
        return {'items': [{'n': k, 'ok': False, 'reason': 'x', 'object': 'horse', 'label': 'horse'} for k in (1, 2, 3)]}
    s = P.apply(sh, ask=ask)
    pics = [P._pic_id(i) for i in _items(s) if i['kind'] == 'icon']
    assert pics.count('🐎') <= 1 and len(pics) == len(set(pics))


def test_everyday_words_get_everyday_pictures():
    """Run 50859131362: 'a hot cup of tea' drew a sake bottle; 'tea' drew bubble tea."""
    v = P._vocab()
    assert v['cup'] == '☕' and v['tea'] == '☕'
