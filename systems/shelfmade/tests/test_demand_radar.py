import datetime, importlib.util, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location('dr', ROOT / 'systems/shelfmade/stations/ideas/demand_radar.py'); dr = importlib.util.module_from_spec(spec); spec.loader.exec_module(dr)
NOW = datetime.datetime(2026, 12, 20, tzinfo=datetime.timezone.utc)
BOOKS = [{'title': 'Meditations', 'author': 'Marcus Aurelius'}, {'title': 'The Art of War', 'author': 'Sun Tzu'}, {'title': 'Walden', 'author': 'Henry David Thoreau'}]
def v(title, views, days=5): return {'title': title, 'views': views, 'published': (NOW - datetime.timedelta(days=days)).isoformat().replace('+00:00', 'Z')}

def test_better_author_scores_higher():
    s, _ = dr.scores([v('Aurelius: x', 50), v('Aurelius: y', 40), v('Sun Tzu: z', 3), v('Sun Tzu: w', 4)], BOOKS, NOW)
    assert s['Marcus Aurelius']['score'] > s['Sun Tzu']['score']

def test_young_shorts_ignored():
    s, _ = dr.scores([v('Sun Tzu: z', 900, days=1)], BOOKS, NOW)
    assert s['Sun Tzu']['shorts'] == 0

def test_untried_author_gets_channel_median():
    s, base = dr.scores([v('Aurelius: x', 10), v('Sun Tzu: z', 30)], BOOKS, NOW)
    assert s['Henry David Thoreau']['score'] == base

def test_one_big_hit_is_pulled_toward_median():
    s, base = dr.scores([v('Aurelius: x', 400)] + [v('Sun Tzu: %d' % i, 10) for i in range(5)], BOOKS, NOW)
    assert s['Marcus Aurelius']['score'] < 400

def test_live_files_load():
    s, base = dr.load_scores(ROOT, NOW)
    assert base > 0 and len(s) > 10
