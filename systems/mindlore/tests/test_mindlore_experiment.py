import datetime, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'stations' / 'learn'))
import experiment as ex

NOW = datetime.datetime(2026, 12, 30, tzinfo=datetime.timezone.utc)


def _state(n, title, due='2026-12-21T03:00:00Z'):
    return {'gh%d-ml-youtube' % n: {'video': 'v%d' % n, 'due': due, 'title': title}}


def test_arm_by_title_and_ripeness():
    log = {'items': [{'title': 'Why You Hesitate At Doors', 'hold': True, 'run': '51'}, {'title': 'Why Old Smells Return', 'hold': False, 'run': '52'},
                     {'title': 'Before The Switch', 'look': 'creative'}]}
    st = {'done': {}}; st['done'].update(_state(1, 'Why You Hesitate At Doors 🚪')); st['done'].update(_state(2, 'Why Old Smells Return 🌸'))
    st['done'].update(_state(3, 'Before The Switch 🎯')); st['done'].update(_state(4, 'Why Old Smells Return 🌸', due='2026-12-29T23:00:00Z'))
    rows = ex.collect(st, {'v1': {'avgPercent': 70}, 'v2': {'avgPercent': 60}, 'v4': {'avgPercent': 50}}, ex.arms_by_title(log), now=NOW)
    arm = {r['post']: (r['arm'], r['ripe']) for r in rows}
    assert arm['gh1-ml-youtube'] == ('hold beat', True)
    assert arm['gh2-ml-youtube'] == ('plain', True)
    assert 'gh3-ml-youtube' not in arm          # built before the switch: no arm
    assert arm['gh4-ml-youtube'][1] is False    # under 48 hours


def test_verdict_needs_five_each_and_three_points():
    rows = [{'arm': 'hold beat', 'ripe': True, 'avgPercent': 80} for _ in range(5)] + [{'arm': 'plain', 'ripe': True, 'avgPercent': 70} for _ in range(4)]
    assert ex.summary(rows)['verdict'].startswith('NOT YET')
    rows.append({'arm': 'plain', 'ripe': True, 'avgPercent': 70})
    assert ex.summary(rows)['verdict'].startswith('hold beat WINS by 10.0')
    rows = [{'arm': a, 'ripe': True, 'avgPercent': 71 if a == 'hold beat' else 70} for a in ('hold beat', 'plain') for _ in range(5)]
    assert ex.summary(rows)['verdict'].startswith('NO CLEAR DIFFERENCE')
