import datetime, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'stations' / 'ideas'))
import demand_radar as R


def test_category():
    assert R.category('How Hidden Scissors Lift Your Car Window') == 'car and road'
    assert R.category("Why You Can't Push a Deadbolt Back In") == 'doors and locks'
    assert R.category('Why a Thermos Keeps Coffee Hot for Hours') == 'kitchen and home'


def test_rank_skips_young_and_compilations_and_keeps_rerenders_first():
    vh = {'a': {'published': '2026-12-10', 'titles': [{'t': 'Why the Wiper Sweeps'}], 'snaps': [['x', 1200]]},
          'b': {'published': '2026-12-10', 'titles': [{'t': 'Why a Deadbolt Holds'}], 'snaps': [['x', 100]]},
          'c': {'published': '2026-12-19', 'titles': [{'t': 'Why a Door Closes'}], 'snaps': [['x', 9000]]},
          'd': {'published': '2026-12-10', 'titles': [{'t': 'How 5 Everyday Machines Really Work'}], 'snaps': [['x', 9000]]}}
    rows = R.posted(vh, datetime.date(2026, 12, 20))
    assert [r['video'] for r in rows] == ['a', 'b']
    q = {'films': [{'topic': 'x', 'delivered': True}, {'topic': 'spin', 'title': 'top', 'rerender': 'z'},
                   {'topic': 'doorbell', 'title': 'Why a Doorbell Dings'}, {'topic': 'differential', 'title': "Why Car Wheels Differ"}]}
    R.rank_queue(q, rows)
    assert [f['topic'] for f in q['films']] == ['x', 'spin', 'differential', 'doorbell']
