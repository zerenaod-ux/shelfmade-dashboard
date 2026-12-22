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
        if _round3(prompt): return {}   # 2026-12-22: the round-3 questions are tested on their own below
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
        if _round3(prompt): return {}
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


# ---------------------------------------------------------------- round 3 (2026-12-22) ------------------------------------
def _round3(prompt):
    return '"fit"' in prompt or 'label now' in prompt or 'sticky note with a word' in prompt


def _emerson():
    """Test run 50888876495 (Dec 21): labels 'Sizes', 'Lists', 'Step', 'Build'; a memo for 'the book lists quiet reflection'."""
    return {'title': 'Emerson: Imitation', 'panels': [{'title': 'The Big Wardrobe', 'sentences': [
        {'say': "You're wearing ideas that are three sizes too big for your real life.", 'item': {'kind': 'icon', 'name': 'emoji:🧥', 'label': 'Sizes', 'anchor': 'sizes'}},
        {'say': 'The book lists quiet reflection as the antidote to daily stress.', 'item': {'kind': 'icon', 'name': 'emoji:📝', 'label': 'Lists', 'anchor': 'lists'}},
        {'say': 'Step outside without that giant borrowed weight pulling down your tired shoulders.', 'item': {'kind': 'icon', 'name': 'emoji:👣', 'label': 'Step', 'anchor': 'step'}},
        {'say': 'He keeps his letters in a wooden box by the door.', 'item': {'kind': 'icon', 'name': 'emoji:🪵', 'label': 'Wooden', 'anchor': 'wooden'}}]}]}


def test_with_no_model_a_label_changes_only_to_the_word_that_names_its_picture():
    """A local rule cannot rank 'Breathe' against 'Pixels', so without a model a usable label stays; a label that names
    nothing in its line, or the picture's own name in the line, is fixed."""
    sh = {'title': 'T', 'panels': [{'title': 'The Air', 'sentences': [
        {'say': 'Breathe fresh air instead of staring at tiny blue pixels.', 'item': {'kind': 'icon', 'name': 'emoji:💨', 'label': 'Breathe', 'anchor': 'breathe'}},
        {'say': 'Your own mind holds the only map worth following.', 'item': {'kind': 'icon', 'name': 'emoji:🗺️', 'label': 'Holds', 'anchor': 'holds'}},
        {'say': 'He keeps a small candle on the desk.', 'item': {'kind': 'icon', 'name': 'emoji:🕯️', 'label': 'Hope', 'anchor': 'candle'}}]}]}
    s = P.apply(sh, ask=None)
    labs = [i.get('label') for i in _items(s)]
    assert labs[0] == 'Breathe' and labs[1] == 'Map' and labs[2] == 'Candle'


def test_the_models_label_is_used_only_when_it_names_a_thing_of_the_line():
    def ask(system, prompt):
        if 'label now' in prompt:
            rows = [l for l in prompt.split('LINES:')[1].strip().splitlines()]
            out = []
            for r in rows:
                n = int(r.split('.')[0])
                if 'three sizes' in r: out.append({'n': n, 'label': 'Too Big'})
                elif 'quiet reflection' in r: out.append({'n': n, 'label': 'Quiet Reflection'})
                elif 'borrowed weight' in r: out.append({'n': n, 'label': 'Calm Mind'})
            return {'items': out}
        return {}
    s = P.apply(_emerson(), ask=ask)
    labs = [i.get('label') for i in _items(s)]
    assert 'Too Big' not in labs and 'Sizes' in labs # 'big' alone says nothing: refused, the old label stays
    assert 'Calm Mind' not in labs                   # not in the line: refused


def test_wood_for_a_wooden_box_becomes_the_box_with_no_model():
    s = P.apply(_emerson(), ask=None)
    it = _items(s)[3]
    assert it['name'].replace('\ufe0f', '') == 'emoji:📦' and it['label'] == 'Box'


def test_a_related_only_picture_gets_the_thing_and_is_verified():
    seen = []
    def ask(system, prompt):
        if '"fit"' in prompt:
            seen.append('related')
            return {'items': [{'n': 2, 'fit': 'related', 'object': 'candle', 'label': 'quiet reflection', 'reason': 'a memo is the act of listing'},
                              {'n': 3, 'fit': 'related', 'object': 'backpack', 'label': 'borrowed weight', 'reason': 'feet are not the weight'}]}
        if 'INSTANTLY' in prompt:
            seen.append('verify')
            if 'candle' in prompt and 'backpack' in prompt:
                return {'items': [{'n': 1, 'yes': False, 'reason': 'a candle is not reflection'}, {'n': 2, 'yes': True}]}
            return {'items': [{'n': 1, 'yes': False, 'reason': 'still no'}]}
        return {}
    s = P.apply(_emerson(), ask=ask)
    it = _items(s)
    assert it[1]['name'] == 'emoji:📝'                         # refused by the second question: the old picture stays
    assert it[2]['name'].replace('\ufe0f', '') == 'emoji:🎒'   # verified: drawn
    assert seen[:2] == ['related', 'verify']


def test_an_unverified_related_pick_is_never_drawn():
    def ask(system, prompt):
        if '"fit"' in prompt: return {'items': [{'n': 3, 'fit': 'related', 'object': 'backpack', 'label': 'weight'}]}
        if 'INSTANTLY' in prompt: raise RuntimeError('boom')
        return {}
    s = P.apply(_emerson(), ask=ask)
    assert _items(s)[2]['name'] == 'emoji:👣'


def test_the_last_note_is_drawn_only_when_the_check_says_yes():
    sh = {'title': 'T', 'panels': [{'title': 'The Quiet Room', 'sentences': [
        {'say': 'Silence gives your crowded mind some room.', 'item': {'kind': 'text', 'text': 'Silence', 'anchor': 'silence'}}]}]}
    def yes(system, prompt):
        if 'sticky note with a word' in prompt: return {'items': [{'n': 1, 'object': 'bell', 'label': 'silence'}]}
        if 'INSTANTLY' in prompt: return {'items': [{'n': 1, 'yes': True}]}
        return {}
    def no(system, prompt):
        if 'sticky note with a word' in prompt: return {'items': [{'n': 1, 'object': 'bell', 'label': 'silence'}]}
        if 'INSTANTLY' in prompt: return {'items': [{'n': 1, 'yes': False, 'reason': 'a bell is noise'}]}
        return {}
    import copy
    a = P.apply(copy.deepcopy(sh), ask=yes); b = P.apply(copy.deepcopy(sh), ask=no)
    assert _items(a)[0]['kind'] == 'icon'
    assert _items(b)[0]['kind'] == 'text' or _items(b)[0]['name'] != 'emoji:🔔'


def test_a_pun_on_a_word_of_the_line_is_replaced_but_a_real_thing_stays():
    """Run 51030126610 (Dec 22): a PICK for 'picking between', an APPLE for 'rent eats your whole life'. A real apple under
    'red apple' is 'same' and stays even if the model calls it related."""
    sh = {'title': 'T', 'panels': [{'title': 'The Boss', 'sentences': [
        {'say': 'He is always picking a fight over the iron key.', 'item': {'kind': 'icon', 'name': 'emoji:⛏', 'label': 'Picking', 'anchor': 'picking'}},
        {'say': 'She holds a red apple.', 'item': {'kind': 'icon', 'name': 'emoji:🍎', 'label': 'Red Apple', 'anchor': 'apple'}}]}]}
    def ask(system, prompt):
        if '"fit"' in prompt:
            return {'items': [{'n': 1, 'fit': 'pun', 'object': 'key', 'label': 'iron key', 'reason': 'a pick axe is not picking a fight'},
                              {'n': 2, 'fit': 'related', 'object': 'tree', 'label': 'apple', 'reason': 'x'}]}
        if 'INSTANTLY' in prompt: return {'items': [{'n': 1, 'yes': True}, {'n': 2, 'yes': True}]}
        return {}
    s = P.apply(sh, ask=ask)
    it = _items(s)
    assert it[0]['name'].replace('\ufe0f', '') == 'emoji:🔑' and it[1]['name'] == 'emoji:🍎'


def test_verb_forms_and_filler_words_do_not_draw_pictures():
    v = P._vocab(); Q = P._Q()
    assert not [w for w, c in P._line_things("You're picking between pleasing your friends and enforcing a deadline.", v, Q.ABSTRACT) if w == 'picking']
    sh = {'title': 'T', 'panels': [{'title': 'The Simple Life', 'sentences': [
        {'say': 'Thoreau reminds us to strip our lives right down.', 'item': {'kind': 'text', 'text': 'Down', 'anchor': 'down'}}]}]}
    s = P.apply(sh, ask=None)
    assert _items(s)[0].get('name', '').replace('\ufe0f', '') != 'emoji:👎'
    assert P._body_named('😨', 'Would Machiavelli say that fear beats love every single time?')
    assert not P._body_named('👎', 'Thoreau reminds us to strip our lives right down.')


def test_a_long_label_keeps_its_noun_and_a_label_that_names_the_picture_keeps_that_word():
    """Run 51034215346: 'wooden shield' under a shield became 'Pride' (the last word of the line), 'quiet shelter' under a
    hut became 'Souls'. The word that names the picture stays, also when the line never says it."""
    sh = {'title': 'T', 'panels': [{'title': 'The Quiet Sanctuary', 'sentences': [
        {'say': 'Humility protects your character from foolish pride.', 'item': {'kind': 'icon', 'name': 'emoji:🛡️', 'label': 'wooden shield', 'anchor': 'pride'}},
        {'say': 'The book lists quiet reflection as the antidote to daily stress.', 'item': {'kind': 'icon', 'name': 'emoji:🕯️', 'label': 'Lists', 'anchor': 'lists'}}]}]}
    def ask(system, prompt):
        if 'label now' in prompt: return {'items': [{'n': 1, 'label': 'Quiet Reflection'}]}
        return {}
    s = P.apply(sh, ask=ask)
    labs = [i.get('label') for i in _items(s)]
    assert labs[0] == 'Shield' and labs[1] == 'Reflection'
    assert not [c for c in s['quality']['pictures']['log'] if 'label refused' in c]


def test_a_note_with_only_the_author_name_is_drawn():
    """Run 51037569285: the opening frame was a sticky note 'Coleridge'."""
    sh = {'title': 'Coleridge: Your Reason Is Deeper Than Simple Logic', 'panels': [{'title': 'The Simple Math', 'sentences': [
        {'say': 'Can simple math ever explain the deep feeling of a sunset, asks Coleridge?', 'item': {'kind': 'text', 'text': 'Coleridge', 'anchor': 'simple'}},
        {'say': 'Coleridge hated how cold numbers killed his inner joy.', 'item': {'kind': 'text', 'text': 'Coleridge', 'anchor': 'Coleridge'}},
        {'say': 'Our senses act like a small, dim flashlight.', 'item': {'kind': 'icon', 'name': 'emoji:🏃', 'label': 'Act', 'anchor': 'act'}}]}]}
    seen = {}
    def ask(system, prompt):
        if '"fit"' in prompt:
            seen['hint'] = 'the line names: flashlight' in prompt
            return {'items': [{'n': 3, 'fit': 'pun', 'object': 'flashlight', 'label': 'flashlight', 'reason': 'a runner is not a flashlight'}]}
        if 'INSTANTLY' in prompt: return {'items': [{'n': 1, 'yes': True}]}
        return {}
    s = P.apply(sh, ask=ask)
    it = _items(s)
    assert it[0]['kind'] == 'icon' and it[0]['name'].replace('\ufe0f', '') == 'emoji:🌇'
    assert it[1]['kind'] == 'icon' and it[1]['name'] == 'emoji:' + P.PERSON and it[1]['label'] == 'Coleridge'
    assert seen.get('hint') and it[2]['name'].replace('\ufe0f', '') == 'emoji:🔦'


def test_a_verb_label_names_no_object_and_a_lens_is_not_a_glass_of_milk():
    """Run 51041233435: a clock labelled 'check' became a CHECK MARK; 'a clear glass magnifying lens' drew a glass of milk."""
    sh = {'title': 'Marden: One Goal', 'panels': [{'title': 'The Lens Room', 'sentences': [
        {'say': 'Check in with yourself every time your wandering mind drifts.', 'item': {'kind': 'icon', 'name': 'clock', 'label': 'check', 'anchor': 'drifts'}},
        {'say': 'Picture sunlight passing clean through a clear glass magnifying lens.', 'item': {'kind': 'text', 'text': 'Lens', 'anchor': 'lens'}}]}]}
    s = P.apply(sh, ask=None)
    it = _items(s)
    assert it[0]['name'] == 'clock'
    assert it[1]['kind'] == 'icon' and it[1]['name'].replace('\ufe0f', '') == 'emoji:🔍'


def test_a_second_bag_takes_another_bag_not_a_sticky_note():
    """Run 51041233435: two backpacks; the renderer drew the second as a sticky note 'Bag'."""
    sh = {'title': 'Thoreau: Less', 'panels': [{'title': 'The Overloaded Phone', 'sentences': [
        {'say': 'He found true freedom by dropping every extra weight.', 'item': {'kind': 'icon', 'name': 'emoji:🎒', 'label': 'Weight', 'anchor': 'weight'}},
        {'say': 'Throw away one bag of unused clutter right now.', 'item': {'kind': 'icon', 'name': 'emoji:🎒', 'label': 'Bag', 'anchor': 'bag'}}]}]}
    s = P.apply(sh, ask=None)
    a, b = [i['name'].replace('\ufe0f', '') for i in _items(s)]
    assert a != b and all(n.startswith('emoji:') for n in (a, b))


def test_a_usable_label_is_not_sent_to_the_model_and_off_draws_nothing():
    """Run 51044865104: 'Morning' under a sun became 'Harsh Reality'; a note 'True' under 'pay off' became MOBILE PHONE OFF."""
    sh = {'title': 'James: Truth', 'panels': [{'title': 'The Notes', 'sentences': [
        {'say': 'Test your beliefs against harsh reality every single morning.', 'item': {'kind': 'icon', 'name': 'emoji:☀️', 'label': 'Morning', 'anchor': 'morning'}},
        {'say': 'A glowing idea proves true ideas just pay off.', 'item': {'kind': 'text', 'text': 'True', 'anchor': 'true'}},
        {'say': 'It all just pays off.', 'item': {'kind': 'text', 'text': 'Truly', 'anchor': 'off'}}]}]}
    def ask(system, prompt):
        if 'label now' in prompt: return {'items': [{'n': 1, 'label': 'Harsh Reality'}]}
        return {}
    s = P.apply(sh, ask=ask)
    it = _items(s)
    assert it[0]['label'] == 'Morning'
    assert all(i.get('name', '').replace('\ufe0f', '') != 'emoji:📴' for i in it)


def test_cross_as_a_verb_and_wooden_as_a_describing_word_draw_nothing():
    """Run 51044865104: an ORTHODOX CROSS for 'no neighbor can ever cross', WOOD for 'one wooden apple'."""
    v = P._vocab(); Q = P._Q()
    assert P._verb_like('cross', 'That sweat creates a boundary no neighbor can ever cross.')
    assert not [w for w, c in P._line_things('Build your own future starting with one wooden apple today.', v, Q.ABSTRACT) if w == 'wooden']
    sh = {'title': 'Locke: Property', 'panels': [{'title': 'The Wood', 'sentences': [
        {'say': 'That sweat creates a boundary no neighbor can ever cross.', 'item': {'kind': 'text', 'text': 'Cross', 'anchor': 'cross'}}]}]}
    s = P.apply(sh, ask=None)
    assert _items(s)[0].get('name', '').replace('\ufe0f', '') != 'emoji:☦'
