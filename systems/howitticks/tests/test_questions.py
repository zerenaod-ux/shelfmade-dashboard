import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'stations' / 'ideas'))
import questions as q


def test_is_question():
    assert q.is_question('How does the escalator know when to stop?')
    assert q.is_question('why is the chain so loud')
    assert not q.is_question('Great video!')
    assert not q.is_question('nice?')


def test_group_orders_by_count():
    qs = [{'text': 'How does a microwave heat food?'}, {'text': 'Why does the microwave spin the plate?'},
          {'text': 'How do elevators stop safely?'}]
    g = q.group(qs)
    assert g[0]['topic_word'] == 'microwave' and g[0]['count'] == 2
