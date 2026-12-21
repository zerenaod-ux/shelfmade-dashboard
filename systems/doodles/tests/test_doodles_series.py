"""B2 series for Doodles (2026-12-20): pacing, continuation, pointer line, title mark, switch off by default."""
import datetime, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'stations' / 'script'))
import series as S

D = datetime.date(2026, 12, 21)


def test_off_by_default(monkeypatch):
    monkeypatch.delenv('DD_SERIES', raising=False)
    assert S.on() is False


def test_starts_then_continues_one_a_day():
    sp = S.next_part([], D, 'a laundromat')
    assert sp == {'id': 'a laundromat', 'part': 1, 'of': 3, 'problem': None}
    days = [{'id': '20261221-abcd', 'series': {**sp, 'problem': 'the dryer eats socks'}}]
    assert S.next_part(days, D, 'a gym') is None                     # one part a day
    p2 = S.next_part(days, D + datetime.timedelta(days=1), 'a gym')
    assert p2['part'] == 2 and p2['id'] == 'a laundromat' and p2['problem'] == 'the dryer eats socks'


def test_gap_after_a_finished_series():
    days = [{'id': '20261221-x', 'series': {'id': 'p', 'part': 3, 'of': 3, 'problem': 'q'}}]
    assert S.next_part(days, D + datetime.timedelta(days=3), 'a gym') is None
    assert S.next_part(days, D + datetime.timedelta(days=7), 'a gym')['part'] == 1


def test_pointer_and_mark():
    shots = [{'still': 'a01_0', 'say': 'punch'}]
    S.finish(shots, {'part': 1, 'of': 3})
    assert shots[-1]['say'] == 'Part 2 is next on Leo and Mia.' and shots[-1]['still'] == 'a01_0'
    last = [{'still': 'x', 'say': 'end'}]; S.finish(last, {'part': 3, 'of': 3}); assert len(last) == 1
    assert S.mark('Socks Vanish Again (Part 2/3)', {'part': 2, 'of': 3}) == 'Socks Vanish Again (Part 2/3)'
    assert 'invent ONE' in S.writer_note({'part': 1, 'of': 3, 'problem': None}).replace('Invent', 'invent')
