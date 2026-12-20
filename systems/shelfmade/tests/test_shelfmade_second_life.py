import datetime, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / 'systems' / 'shelfmade' / 'stations' / 'ideas')]
import second_life as sl

NOW = datetime.datetime(2026, 12, 20, 21, tzinfo=datetime.timezone.utc)
BOOKS = [{'title': 'Tao Te Ching', 'author': 'Lao Tzu'}, {'title': 'The Art of War', 'author': 'Sun Tzu'},
         {'title': 'Acres of Diamonds', 'author': 'Russell Conwell'}, {'title': 'Meditations', 'author': 'Marcus Aurelius'}]
SC = {'Lao Tzu': {'score': 15.6}, 'Sun Tzu': {'score': 6.6}, 'Russell Conwell': {'score': 20.7}, 'Marcus Aurelius': {'score': 10.3}}


def v(i, title, days, views, dur='PT45S'):
    return {'id': i, 'title': title, 'published': (NOW - datetime.timedelta(days=days)).strftime('%Y-%m-%dT%H:%M:%SZ'), 'views': views, 'duration': dur}


def test_surname_alone_needs_one_owner():
    assert sl.author_of('Lao Tzu would hate how you live.', BOOKS)[0] == 'Lao Tzu'
    assert sl.author_of('📚 Tao Te Ching — in 60 seconds', BOOKS) == ('Lao Tzu', 'Tao Te Ching')


def test_picks_good_author_with_few_views():
    vids = [v('a', '📚 Tao Te Ching — in 60 seconds', 190, 5), v('b', 'Meditations in 60 seconds', 190, 30),
            v('c', 'The Art of War in 60 seconds', 190, 2), v('d', 'Acres of Diamonds in 60 seconds', 190, 3), v('e', 'Conwell: Wealth Lies Nearby', 1, 14)]
    c = sl.candidates(vids, BOOKS, [], SC, 10, now=NOW, after_days=30)
    assert [x['of'] for x in c] == ['a']   # Meditations had many views, Sun Tzu scores low, Conwell posted 1 day ago


def test_long_videos_young_videos_and_reborn_are_skipped():
    vids = [v('a', 'Tao Te Ching explained', 190, 5, 'PT7M'), v('b', 'Tao Te Ching now', 10, 5)]
    assert sl.candidates(vids, BOOKS, [], SC, 10, now=NOW, after_days=30) == []
    vids = [v('a', 'Tao Te Ching in 60 seconds', 190, 5)]
    assert sl.candidates(vids, BOOKS, [{'second_life': {'of': 'a'}}], SC, 10, now=NOW, after_days=30) == []


def test_recent_build_of_author_blocks():
    vids = [v('a', 'Tao Te Ching in 60 seconds', 190, 5)]
    hist = [{'author': 'Lao Tzu', 'built_at': (NOW - datetime.timedelta(days=3)).strftime('%Y-%m-%dT%H:%MZ')}]
    assert sl.candidates(vids, BOOKS, hist, SC, 10, now=NOW, after_days=30) == []


def test_topic_keeps_writer_shape():
    c = {'book': 'Tao Te Ching', 'author': 'Lao Tzu', 'old_title': 'x', 'old_views': 5}
    t = sl.topic(c)
    assert '"Tao Te Ching" by Lao Tzu,' in t and 'SECOND LIFE:' in t


def test_retitle_when_too_close():
    s = {'title': 'Lao Tzu: The Tao Te Ching in 60 Seconds 📚', 'topic': 't'}
    out, note = sl.ensure_new_title(s, '📚 Tao Te Ching — in 60 seconds', lambda a, b: {'titles': ['Lao Tzu: Softness Beats Hard Force 🌊']})
    assert out['title'].startswith('Lao Tzu: Softness') and note.startswith('retitled')
    out, note = sl.ensure_new_title({'title': 'Lao Tzu: Water Wins By Yielding 🌊', 'topic': 't'}, '📚 Tao Te Ching — in 60 seconds', lambda a, b: {})
    assert note == 'title differs from the old one'
