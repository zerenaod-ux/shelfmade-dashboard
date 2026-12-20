"""MindLore demand radar (2026-12-20): families, shrunk scores, weighted pick keeps variety."""
import datetime, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'stations/ideas'))
import demand_radar as dr

TODAY = datetime.date(2026, 12, 20)


def v(title, views, pub='2026-12-01', dur='PT40S', privacy='public'):
    return {'title': title, 'views': views, 'published': pub + 'T03:00:00Z', 'duration': dur, 'privacy': privacy}


def test_family_keywords():
    assert dr.family('Why Old Scents Unlock Deep Memories') == 'memory and senses'
    assert dr.family('Why You Stare Inside The Fridge') == 'food and eating'
    assert dr.family('why you get goosebumps from music') == 'music and sound'   # first match wins
    assert dr.family('Zebra stripes') == 'other'


def test_scores_shrink_and_filters():
    vids = [v('Why sad songs feel good', 1000), v('Why you hum', 10), v('Why you forget names', 100),
            v('new one', 5000, pub='2026-12-19'),                      # too young
            v('old long video', 9000, dur='PT8M10S'),                  # not a Short
            v('private', 9000, privacy='private')]
    sc, med, n = dr.scores(vids, TODAY)
    assert n == 3 and med == 100
    # music: median 505 over 2 Shorts, pulled toward 100 with K=2 -> (505*2+100*2)/4 = 302.5
    assert abs(sc['music and sound']['score'] - 302.5) < 1e-6


def test_weights_floor_and_unknown():
    sc = {'a': {'score': 100.0, 'n': 3, 'median': 100}, 'b': {'score': 1.0, 'n': 3, 'median': 1}}
    w = dr.weights(sc, 50)
    assert w['a'] == 1.0 and w['b'] == dr.FLOOR and abs(w['_unknown'] - 0.5) < 1e-9
    assert dr.weight_of('zzz', w) == w['_unknown']


def test_weighted_pick_keeps_variety():
    w = {'memory and senses': 1.0, 'sleep and energy': dr.FLOOR, '_unknown': 0.5}
    cand = ['why you forget why you walked into a room', 'why you crave a nap at 3 pm']
    random.seed(1)
    picks = [random.choices(cand, weights=[dr.weight_of(t, w) for t in cand])[0] for _ in range(400)]
    a = picks.count(cand[0])
    assert 250 < a < 350          # favoured about 1.0/(1.0+0.35) = 74 percent, never always
    assert picks.count(cand[1]) > 0
