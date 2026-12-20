import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'stations' / 'script'))
import room_titles as rt


def test_generic():
    assert rt.generic('The Room') and rt.generic('Next idea') and rt.generic('') and rt.generic('The Final Door')
    assert not rt.generic('The Garden') and not rt.generic('The Engine Room') and not rt.generic('The Vault')


def test_fix_rewrites_from_content_and_keeps_good():
    s = {'title': 'Lao Tzu: Quiet Power Wins', 'panels': [
        {'title': 'The River', 'sentences': [{'say': 'Water wins by yielding.', 'item': None}]},
        {'title': 'The Room', 'sentences': [{'say': 'Lao Tzu said the empty bowl is the useful part of the bowl.', 'item': {'label': 'Empty bowl'}}]}]}
    out = rt.fix(s)
    assert out['panels'][0]['title'] == 'The River'
    assert out['panels'][1]['title'] not in ('The Room',) and not rt.generic(out['panels'][1]['title'])
    assert 'tzu' not in out['panels'][1]['title'].lower()
    assert out['room_titles'][0]['was'] == 'The Room'


def test_never_room_number_uses_idea_then_objects():
    """2026-12-20: 'Room N' must never ship. With no word in the room, the book's idea gives the title; with nothing at all, a concrete object."""
    s = {'title': 'Seneca: Time Slips Away', 'panels': [{'title': 'The Room', 'sentences': [{'say': 'It is so.', 'item': None}]}]}
    t1 = rt.fix(s)['panels'][0]['title']
    assert not t1.startswith('Room') and not rt.generic(t1) and t1 in ('The Time', 'The Slips', 'The Away')
    s2 = {'title': 'X: y', 'panels': [{'title': 'The Room', 'sentences': [{'say': 'It is so.', 'item': None}]},
                                     {'title': 'Next idea', 'sentences': [{'say': 'So it is.', 'item': None}]}]}
    ts = [p['title'] for p in rt.fix(s2)['panels']]
    assert ts == ['The Lantern', 'The Compass']


def test_demand_radar_full_name_beats_shared_surname():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'stations' / 'ideas'))
    import demand_radar as dr
    books = [{'author': 'Sun Tzu', 'title': 'The Art of War'}, {'author': 'Lao Tzu', 'title': 'Tao Te Ching'},
             {'author': 'Seneca', 'title': 'Letters from a Stoic'}]
    assert dr.match('Lao Tzu would hate how you live.', books) == 'Lao Tzu'
    assert dr.match('Sun Tzu: Win Without Fighting', books) == 'Sun Tzu'
    assert dr.match('Tzu: something', books) is None          # ambiguous surname alone: no guess
    assert dr.match('Seneca: Time Is All You Own', books) == 'Seneca'
