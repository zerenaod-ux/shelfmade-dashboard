"""2026-12-22: putting a better cut into a booked slot. No network."""
import datetime, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'stations' / 'publish'))
import replace as R

NOW = datetime.datetime(2026, 12, 22, 23, 0, tzinfo=datetime.timezone.utc)
ST = {'done': {'gh1-dd-youtube': {'video': 'old', 'due': '2026-12-25T03:00:00.000Z'}, 'gh2-dd-youtube': {'video': 'o', 'due': '2026-12-22T23:30:00.000Z'},
               'gh3-dd-youtube': {'video': 'n', 'due': '2026-12-25T03:00:00.000Z', 'from_release': 'rel'}}}


def test_plan_only_swaps_what_is_safely_ahead():
    assert R.plan(ST, 'gh1-dd', 'rel', 't', NOW, True)[0]['video'] == 'old'
    for tag, ok in (('gh1-dd', False), ('gh2-dd', True), ('gh3-dd', True), ('gh9-dd', True)):
        rec, why = R.plan(ST, tag, 'rel', 't', NOW, ok); assert rec is None and why


def test_point_changes_only_this_story():
    items = [{'id': 'gh1-dd-youtube', 'url': 'a'}, {'id': 'gh1-dd-tiktok', 'url': 'a'}, {'id': 'gh11-dd-tiktok', 'url': 'b'}]
    assert R.point(items, 'gh1-dd', 'new', 'txt') == 2 and items[0] == {'id': 'gh1-dd-youtube', 'url': 'new', 'url_before': 'a', 'text': 'txt'} and items[2]['url'] == 'b'
