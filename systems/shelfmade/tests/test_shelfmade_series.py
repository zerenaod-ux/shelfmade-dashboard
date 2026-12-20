import datetime, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'stations' / 'ideas'))
import series as s

UTC = datetime.timezone.utc
BOOK = lambda h: {'title': 'Tao Te Ching', 'author': 'Lao Tzu'}


def test_three_parts_one_a_day_then_closed():
    h, now = [], datetime.datetime(2026, 12, 21, 14, tzinfo=UTC)
    e1 = s.next_entry(h, BOOK, now); assert e1['series']['part'] == 1; e1['series_claim'] = 'Lao Tzu: Water Beats Stone (Part 1/3)'; h.append(e1)
    assert s.next_entry(h, BOOK, now + datetime.timedelta(hours=5)) is None               # one part a build day
    e2 = s.next_entry(h, BOOK, now + datetime.timedelta(days=1)); assert e2['series']['part'] == 2
    assert 'Water Beats Stone' in e2['topic'] and 'Part 1/3' not in e2['topic']           # earlier idea named, mark stripped
    h.append(e2); e3 = s.next_entry(h, BOOK, now + datetime.timedelta(days=2)); assert e3['series']['part'] == 3; h.append(e3)
    assert s.next_entry(h, BOOK, now + datetime.timedelta(days=3)) is None                # new series waits SERIES_GAP_DAYS
    assert s.next_entry(h, BOOK, now + datetime.timedelta(days=8))['series']['part'] == 1


def test_finish_marks_title_and_end_line():
    sc = {'topic': s.topic('Tao Te Ching', 'Lao Tzu', 2, []), 'title': 'Lao Tzu: Yield Like Water 🌊', 'panels': [{'sentences': [{'say': 'a'}]}]}
    s.finish(sc)
    assert sc['title'] == 'Lao Tzu: Yield Like Water (Part 2/3) 🌊'
    assert sc['panels'][-1]['sentences'][-1]['say'].startswith('Part 3 is next on ShelfMade')
    sc3 = {'topic': s.topic('B', 'A', 3, []), 'title': 'A: x', 'panels': [{'sentences': []}]}
    assert 'playlist' in s.finish(sc3)['panels'][-1]['sentences'][-1]['say']
