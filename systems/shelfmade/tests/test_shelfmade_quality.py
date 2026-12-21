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
