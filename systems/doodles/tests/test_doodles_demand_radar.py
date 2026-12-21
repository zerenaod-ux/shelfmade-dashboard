import datetime, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from systems.doodles.stations.ideas import demand_radar as dr

NOW = datetime.datetime(2026, 12, 20, tzinfo=datetime.timezone.utc)
def vid(t, views, days=10): return {'title': t + ' | Leo & Mia', 'views': views, 'published': (NOW - datetime.timedelta(days=days)).isoformat(), 'privacy': 'public', 'avgPercent': 40}

def test_family_and_scores():
    a = {'videos': [vid('Pancakes Without Recipe', 100), vid('Cookie Disaster', 80), vid('Bowling Miss', 2), vid('Too new snowman', 999, days=1)]}
    r = dr.build(a, NOW)
    assert dr.family('a small home kitchen') == 'food' and dr.family('a busy gym') == 'sports'
    assert r['videos'] == 3 and r['families']['food']['score'] > r['families']['sports']['score']

def test_weighted_pick_prefers_demand_but_explores():
    r = {'channel_median_views': 5, 'families': {'food': {'score': 100}, 'sports': {'score': 1}}}
    rnd = random.Random(1); picks = [dr.weighted_pick(['a cozy cafe counter', 'a busy gym'], set(), rnd, r) for _ in range(200)]
    assert picks.count('a cozy cafe counter') > 150 and 'a busy gym' in picks

def test_used_places_are_skipped():
    r = {'channel_median_views': 5, 'families': {'food': {'score': 100}}}
    assert dr.weighted_pick(['a cozy cafe counter', 'a busy gym'], {'a cozy cafe counter'}, random.Random(2), r) == 'a busy gym'
