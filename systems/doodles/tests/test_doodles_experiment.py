import sys, datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'stations' / 'learn'))
import experiment as ex


def test_join_by_title_ignores_tail():
    arms = ex.arms_by_title({'days': [{'title': 'How He Lost the Kite', 'hold': True, 'run': 5}, {'title': 'Old one'}]})
    assert arms == {('how', 'he', 'lost', 'the', 'kite'): 'hold beat'}
    old = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=3)).strftime('%Y-%m-%dT%H:%M:%S.000Z')
    state = {'done': {'gh1-dd-youtube': {'video': 'v1', 'due': old, 'title': 'How He Lost the Kite 🪁 | Leo & Mia'}}}
    rows = ex.collect(state, {'v1': {'views': 40, 'avgPercent': 51.0}}, arms)
    assert rows[0]['arm'] == 'hold beat' and rows[0]['ripe']
    assert ex.summary(rows)['verdict'].startswith('NOT YET')
