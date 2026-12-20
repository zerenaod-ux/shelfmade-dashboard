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
