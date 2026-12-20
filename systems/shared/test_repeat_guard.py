import datetime, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from systems.shared.repeat_guard import check, DEFAULTS

Z = lambda s: datetime.datetime.fromisoformat(s + 'T18:00:00+00:00')


def test_flagged_pairs_of_2026_12_20_are_caught():
    # the real titles STATUS-NOW flagged on 2026-12-20
    assert check('shelfmade', 'Allen: Thought Shapes Reality 🌱', Z('2026-12-22'),
                 [(Z('2026-12-18'), 'Allen: Your Thoughts Shape Destiny 🌟', 'gh557')], DEFAULTS)
    assert check('mindlore', 'Why Old Smells Bring Back Childhood 🕯️', Z('2026-12-22'),
                 [(Z('2026-12-13'), 'Why Old Scents Unlock Deep Memories', 'gh528')], DEFAULTS)


def test_different_topics_pass():
    assert check('shelfmade', 'Seneca: Time Is Your Only Wealth', Z('2026-12-22'),
                 [(Z('2026-12-18'), 'Allen: Your Thoughts Shape Destiny 🌟', 'gh557')], DEFAULTS) is None


def test_old_repeat_is_allowed_after_the_window():
    assert check('shelfmade', 'Allen: Thought Shapes Reality', Z('2027-02-01'),
                 [(Z('2026-12-18'), 'Allen: Your Thoughts Shape Destiny', 'gh557')], DEFAULTS) is None


def test_author_crowd():
    h = [(Z('2026-12-18'), 'Allen: Calm Mind Wins', 'a'), (Z('2026-12-20'), 'Allen: Habits Build Character', 'b')]
    assert 'Allen' in check('shelfmade', 'Allen: Poverty Starts Inside', Z('2026-12-21'), h, DEFAULTS)
    assert check('shelfmade', 'Allen: Poverty Starts Inside', Z('2026-12-30'), h, DEFAULTS) is None


def test_off_switch():
    cfg = dict(DEFAULTS, repeat_guard='off')
    assert check('shelfmade', 'Allen: Thought Shapes Reality', Z('2026-12-22'),
                 [(Z('2026-12-18'), 'Allen: Your Thoughts Shape Destiny', 'gh557')], cfg) is None


def test_series_parts_are_not_repeats():
    """2026-12-20 idea B2: parts of one series may sit together; a third Short by the author outside the series still counts."""
    import datetime
    from systems.shared.repeat_guard import check
    cfg = {'repeat_guard': 'on', 'repeat_days': 30, 'repeat_like': 0.3, 'repeat_author_days': 7, 'repeat_author_max': 2}
    d = datetime.datetime(2026, 12, 22, 18, tzinfo=datetime.timezone.utc)
    hist = [(d - datetime.timedelta(days=1), 'Lao Tzu: Water Beats Stone (Part 1/3) 🌊', 'a'),
            (d - datetime.timedelta(hours=6), 'Lao Tzu: Water Wins By Yielding (Part 2/3) 🌊', 'b')]
    assert check('shelfmade', 'Lao Tzu: Water Teaches Patience (Part 3/3) 🌊', d, hist, cfg) is None
    assert check('shelfmade', 'Lao Tzu: Water Wins Again 🌊', d, hist, cfg) is not None
