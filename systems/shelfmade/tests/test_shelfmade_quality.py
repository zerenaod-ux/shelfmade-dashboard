import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'stations' / 'script'))
import quality as q


def _s():
    return {'title': 'Marcus Aurelius: The Mind Is Yours', 'panels': [
        {'title': 'The Secret Garden', 'sentences': [{'say': 'Marcus wrote that you choose your reaction to every insult.'},
                                                     {'say': 'Think about that.'}, {'say': 'Pain comes from your judgment, not the event.'},
                                                     {'say': 'Your reaction belongs to you.'}]},
        {'title': 'The Inner Citadel', 'sentences': [{'say': 'He called the calm mind an inner citadel no one can enter.'},
                                                     {'say': 'Build that citadel today.'}]}]}


def test_metaphor_title_rewritten_real_title_kept():
    s = q.check(_s())
    assert s['panels'][0]['title'] == 'The Reaction'
    assert s['panels'][1]['title'] == 'The Inner Citadel'


def test_filler_cut_but_hook_and_last_kept():
    s = q.check(_s())
    says = [x['say'] for x in s['panels'][0]['sentences']]
    assert 'Think about that.' not in says and says[0].startswith('Marcus') and says[-1] == 'Your reaction belongs to you.'


def test_room_keeps_two_lines():
    s = {'title': 'A: B', 'panels': [{'title': 'The Habit', 'sentences': [{'say': 'Habits shape days.'}, {'say': 'Wow.'}, {'say': 'Right?'}]}]}
    q.check(s)
    assert len(s['panels'][0]['sentences']) >= 2


def test_local_grammar_series_slip():
    assert q.local_grammar('It turns every little bad news into a obstacle.') == 'It turns every piece of little bad news into an obstacle.'
    assert q.local_grammar('a useful one') == 'a useful one'


def test_model_fix_accepted_only_when_small():
    s = {'title': 'A: B', 'panels': [{'title': 'The Mind', 'sentences': [{'say': 'He write 12 letters to his mind.'}, {'say': 'The mind obey you.'}]}]}
    ask = lambda sys_, p: {'lines': ['He wrote 12 letters to his mind.', 'Something completely different and much longer than before.']}
    q.check(s, ask)
    says = [x['say'] for x in s['panels'][0]['sentences']]
    assert says[0] == 'He wrote 12 letters to his mind.' and says[1] == 'The mind obey you.'


def test_model_failure_logs_local_rules():
    def boom(a, b): raise RuntimeError('429')
    s = q.check(_s(), boom)
    assert 'GRAMMAR RAN ON LOCAL RULES ONLY' in s['quality']['log']


def test_label_kept_whole_and_possessive_matches():
    s = {'title': 'Marcus Aurelius: Power', 'panels': [
        {'title': "The Captain's Deck", 'sentences': [{'say': 'Picture a captain steering a wooden ship.', 'item': {'label': 'Wooden Ship'}},
                                                     {'say': 'Waves crash every night.', 'item': {'label': 'Big Storm'}}]},
        {'title': 'The Engine Room', 'sentences': [{'say': 'Only your thoughts belong to you.', 'item': {'label': 'Wooden Ship'}},
                                                   {'say': 'Your mind is yours.', 'item': {'label': 'Your Mind'}}]}]}
    q.check(s)
    assert s['panels'][0]['title'] == "The Captain's Deck"
    assert s['panels'][1]['title'] in ('The Wooden Ship', 'The Mind')
    assert s['panels'][1]['title'] != 'The Wooden'


def test_title_case():
    assert q.title_case('Aurelius: Master your thoughts instead of the world 🛡️') == 'Aurelius: Master Your Thoughts Instead of the World 🛡️'
    assert q.title_case('Seneca: Time Is Life') == 'Seneca: Time Is Life'


def test_icon_follows_label():
    s = {'title': 'A: B', 'panels': [{'title': 'The Anchor', 'sentences': [
        {'say': 'Drop this steel anchor in your mind.', 'item': {'kind': 'icon', 'name': 'shield', 'label': 'Anchor', 'anchor': 'anchor'}},
        {'say': 'Storms crash while you stay calm.', 'item': {'kind': 'icon', 'name': 'storm', 'label': 'Storm', 'anchor': 'Storms'}}]}]}
    q.check(s)
    its = [x['item'] for x in s['panels'][0]['sentences']]
    assert its[0]['name'] == 'emoji:⚓' and its[1]['name'] == 'storm'


def test_model_room_title_and_last_word_icon():
    s = {'title': 'A: B', 'panels': [{'title': 'The Quiet Desk', 'sentences': [
        {'say': 'Open the door on one problem bothering you.', 'item': {'kind': 'icon', 'name': 'key', 'label': 'Open Door'}},   # 2026-12-20: the line now names the door (a label must be said or implied in its room)
        {'say': 'Cross out every problem you cannot fix.'}]}]}
    q.check(s, lambda a, b: {'title': 'The Fixable Problem'} if 'room' in a else {'lines': []})
    assert s['panels'][0]['title'] == 'The Fixable Problem'
    assert s['panels'][0]['sentences'][0]['item']['name'] == 'emoji:🚪'
    assert not any('room titles' in x for x in s['quality']['log'])


def test_circular_hook_rewritten_locally():
    import quality as q
    s = {'title': 'Aurelius: Control Your Mind, Not Events', 'panels': [{'title': 'A', 'sentences': [
        {'say': 'By mastering your thoughts like Aurelius, you finally control your mind, not events.'},
        {'say': 'He ruled a massive empire while sleeping on frozen ground.'}, {'say': 'Rome watched him write.'}]}]}
    out = q.check(s, None)
    first = out['panels'][0]['sentences'][0]['say']
    assert not q.circular(first) and 'Aurelius' in first


def test_transition_line_cut_but_not_teaching_line():
    import quality as q
    assert q.transition('Step through this secret door to see it work.')
    assert not q.transition('Drop your anger the second something goes totally wrong today.')
    assert not q.transition('Walk 20 minutes a day to clear your head.')


def test_label_unsupported_by_room_is_replaced():
    import quality as q
    s = {'title': 'X: Y', 'panels': [{'title': 'Room', 'sentences': [
        {'say': 'Anger burns hot when plans fail.', 'item': {'kind': 'icon', 'name': 'castle', 'label': 'Castle'}},
        {'say': 'Breathe slowly before you answer.'}, {'say': 'Then reply with care.'}]}]}
    out = q.check(s, None)
    it = out['panels'][0]['sentences'][0]['item']
    assert it['label'].lower() == 'anger' and it['name'].startswith('emoji:')


def test_wall_and_bin_get_their_own_icon():
    import quality as q
    assert q.EMOJI['wall'] == '🧱' and q.EMOJI['bin'] == '🗑️'


def test_hook_with_emoji_or_pasted_title_gets_writer_line_back():
    import quality as q
    s = {'title': 'More: Labor Six Hours and Gain Freedom ⏰', 'opening_lab': {'writer_line': 'More said work takes six hours.'},
         'panels': [{'title': 'A', 'sentences': [{'say': 'Stop for ten seconds and hear More: labor six hours and gain freedom ⏰.'},
                                                 {'say': 'Picture your office desk.'}, {'say': 'The clock crawls past nine.'}]}]}
    assert q.check(s, None)['panels'][0]['sentences'][0]['say'] == 'More said work takes six hours.'


def test_drawing_must_match_label_jar_for_stone_cold():
    import quality as q
    s = {'title': 'X: Y', 'panels': [{'title': 'Office', 'sentences': [
        {'say': 'Your coffee goes completely stone cold.', 'item': {'kind': 'icon', 'name': 'jar', 'label': 'stone cold'}},
        {'say': 'Watch the clock crawl.'}, {'say': 'Then leave at six.'}]}]}
    it = q.check(s, None)['panels'][0]['sentences'][0]['item']
    assert it['name'] != 'jar'


def test_short_door_line_is_a_transition():
    import quality as q
    assert q.transition('Open the heavy wooden door.')
