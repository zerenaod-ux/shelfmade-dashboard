import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'tools'))
import ht3d_daily as D

def rel(tag, at, name='How It Ticks 3D (CPU) - x'): return {'tag_name': tag, 'created_at': at, 'name': name}

def test_three_renders_of_one_film_count_as_one_film():
    rels = [rel('ht3d-pull_starter-3', '2026-12-23T17:29:39Z'), rel('ht3d-pull_starter-2', '2026-12-23T10:27:19Z'),
            rel('ht3d-pull_starter-1', '2026-12-23T03:32:22Z'), rel('ht3d-cpucheck-pull_starter-cuts3-9', '2026-12-23T13:12:23Z'),
            rel('ht3d-thermos-1', '2026-12-22T01:00:00Z')]                      # before the 24 hours
    assert D.films_made(rels, '2026-12-23T00:00:00', {'pull_starter', 'thermos'}) == 1

def test_two_films_count_two_and_a_style_test_counts_nothing():
    rels = [rel('ht3d-thermos-1', '2026-12-23T03:00:00Z'), rel('ht3d-doorbell-1', '2026-12-23T09:00:00Z'), rel('ht3d-tape_measure-1', '2026-12-23T10:00:00Z')]
    assert D.films_made(rels, '2026-12-23T00:00:00', {'thermos', 'doorbell'}) == 2
