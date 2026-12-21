"""2026-12-20 ~8:45 PM CT: three faults from series test 50714460351 (Marden Part 1, self-review 6.5/10)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', 'stations', 'script'), os.path.join(HERE, '..', '..', '..')]
import quality, opening_lab


def test_heavy_door_transition_is_cut():
    assert quality.transition('Step through this heavy metal door to see deeper.')
    assert not quality.transition('Your daily thoughts act just like water on seeds.')


def test_year_tag_dropped():
    s = {'panels': [{'title': 'The Seed', 'tag': '1916', 'sentences': []}, {'title': 'The Mind', 'tag': None, 'sentences': []}]}
    ch = []
    quality.unchecked_tags(s, ch)
    assert s['panels'][0]['tag'] is None and ch and ch[0]['was'] == '1916'


def test_dare_at_author_thrown_away():
    sc = {'title': 'Marden: Stop Letting Bad Thoughts Rule You (Part 1/3)'}
    assert opening_lab.misreads('Ignore Marden, and bad thoughts will ruin your life.', sc)
    assert not opening_lab.misreads('Ignore this, and bad thoughts will run your life.', sc)
    assert not opening_lab.misreads('Marden says your thoughts build your life.', sc)
