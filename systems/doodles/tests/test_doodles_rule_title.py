"""2026-12-22: the How/Why title is made at build time with the story in view (card 748 said 'How she takes forever to
choose' on Leo's story). No network."""
import sys
from pathlib import Path
R = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(R / 'systems' / 'doodles' / 'stations' / 'build' / 'storybook'))
import daily

LEO = {'shots': [{'say': s} for s in ('One donut. That was the plan.', 'Leo looked at the pink one.', 'He asked Mia for help.', 'He could not.',
                                      'He made a list.', 'She bought the whole tray.', 'Finally, he chose.', 'Leo stopped chewing.')]}
MIA = {'shots': [{'say': s} for s in ('Mia had a plan.', 'She hid the gift.', 'She smiled.', 'Mia waited.', 'Leo walked in.')]}


def test_who_and_fit():
    assert daily._who(LEO) == 'leo' and daily._who(MIA) == 'mia' and daily._who({'shots': [{'say': 'Leo ran.'}, {'say': 'Mia ran.'}]}) == ''
    assert not daily.title_fits_story('How she takes forever to choose 🍩 | Leo & Mia', LEO)          # lower case and the wrong person
    assert not daily.title_fits_story('How She Takes Forever to Choose 🍩 | Leo & Mia', LEO)          # Title Case, still the wrong person
    assert daily.title_fits_story('Why One Donut Took Him Ten Minutes 🍩 | Leo & Mia', LEO)
    assert daily.title_fits_story('How She Hid the Gift 🎁 | Leo & Mia', MIA) and not daily.title_fits_story('How He Hid the Gift 🎁 | Leo & Mia', MIA)
    assert daily.title_fits_story('Why They Both Lost the Bet 🎲 | Leo & Mia', LEO)


def test_good_title_is_kept_and_no_writer_changes_nothing():
    t = 'Why One Donut Took Him Ten Minutes 🍩 | Leo & Mia'
    assert daily.rule_title(t, LEO, ask=lambda s, p: 1 / 0) == t
    old = 'Ten Minutes to Choose One Donut 🍩 | Leo & Mia'
    assert daily.rule_title(old, LEO, ask=None) == old


def test_rewrite_sees_the_story_and_refuses_the_wrong_person():
    answers = iter([{'title': 'How she takes forever to choose 🍩'}, {'title': 'Why He Needs Ten Minutes for One Donut 🍩'}])
    seen = []
    def ask(system, prompt):
        seen.append(prompt); return next(answers)
    out = daily.rule_title('Ten Minutes to Choose One Donut 🍩 | Leo & Mia', LEO, ask)
    assert out == 'Why He Needs Ten Minutes for One Donut 🍩 | Leo & Mia'
    assert 'Leo looked at the pink one.' in seen[0] and 'Leo is a man' in seen[0] and len(seen) == 2


def test_two_bad_answers_keep_the_old_title():
    old = 'Ten Minutes to Choose One Donut 🍩 | Leo & Mia'
    assert daily.rule_title(old, LEO, ask=lambda s, p: {'title': 'How she takes forever to choose 🍩'}) == old


def test_bank_title_follows_the_rule():
    sys.path.insert(0, str(R)); sys.path.insert(0, str(R / 'systems' / 'doodles' / 'stations' / 'ideas'))
    import title_rule, viral_stories
    src = Path(viral_stories.__file__).read_text()
    assert 'Why One Donut Took Him Ten Minutes' in src and 'Ten Minutes to Choose One Donut \\U0001F369 |' not in src
    assert title_rule.ok('Why One Donut Took Him Ten Minutes 🍩 | Leo & Mia', 'doodles')
