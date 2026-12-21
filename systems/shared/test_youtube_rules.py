"""Tests for the YouTube rules gate (2026-12-21). Good cases are REAL titles and lines booked on the channels in Dec 2026;
368 real titles and descriptions from publish/approved.json and the YouTube state files were checked with 0 refusals."""
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from systems.shared import youtube_rules as R

OK = {'selfDeclaredMadeForKids': False, 'containsSyntheticMedia': True}


class RealVideosPass(unittest.TestCase):
    def test_real_titles(self):
        for brand, t in [('shelfmade', 'Nietzsche: Break Free From Endless Cycles 🚀'), ('shelfmade', 'Emerson: Inner Wealth Over Money 💰'),
                         ('mindlore', 'Why You Copy People Around You 👥'), ('mindlore', 'Why Strangers Look Away In Elevators'),
                         ('howitticks', 'How a Sewing Machine Ties Every Stitch ⚙'), ('howitticks', 'How a Toilet and a Watch Really Work ⚙️'),
                         ('doodles', 'Why His Sunset Selfie Went Wrong 📸 | Leo & Mia'), ('doodles', 'Ten Minutes to Choose One Donut 🍩 | Leo & Mia')]:
            self.assertEqual(R.check(brand, t, status=OK), [], t)

    def test_real_mindlore_line_with_a_source(self):
        self.assertEqual(R.check('mindlore', 'Why Your Mind Races In Silence 🤐',
                                 script='Wilson reported this at UVA in 2014. People chose a mild shock over sitting alone with their thoughts.', status=OK), [])

    def test_geary_is_made_for_kids(self):
        self.assertEqual(R.check('geary', 'Big and Small with Dot', status={'selfDeclaredMadeForKids': True, 'containsSyntheticMedia': True}), [])


class Refusals(unittest.TestCase):
    def test_settings(self):
        self.assertTrue(R.check('mindlore', 'Why We Blink', status={'selfDeclaredMadeForKids': False, 'containsSyntheticMedia': False}))
        self.assertTrue(R.check('geary', 'Big and Small with Dot', status=OK))          # kids channel marked not-for-kids
        self.assertTrue(R.check('doodles', 'Why He Misses When Bowling', status={'selfDeclaredMadeForKids': True, 'containsSyntheticMedia': True}))

    def test_clickbait(self):
        self.assertTrue(R.check('mindlore', "You Won't Believe Why You Blink", status=OK))
        self.assertTrue(R.check('howitticks', 'How a Lock REALLY WORKS', status=OK))

    def test_health_claims(self):
        self.assertTrue(R.check('mindlore', 'Why Walking Helps', script='This habit cures depression in a week.', status=OK))
        self.assertTrue(R.check('mindlore', 'Why Pills Fail', script='Stop taking your meds and try this.', status=OK))

    def test_long_quote(self):
        q = '"' + ' '.join(['word'] * 30) + '"'
        self.assertTrue(R.check('shelfmade', 'Seneca: Time Is Short', script=q, status=OK))
        self.assertEqual(R.check('shelfmade', 'Seneca: Time Is Short', script='"Luck is what happens when preparation meets opportunity."', status=OK), [])

    def test_brands_and_kids_stuffing(self):
        self.assertTrue(R.check('doodles', 'Leo Meets Spider-Man | Leo & Mia', status=OK))
        self.assertTrue(R.check('geary', 'Colors Colors Colors for Kids', status={'selfDeclaredMadeForKids': True, 'containsSyntheticMedia': True}))

    def test_enforce_raises(self):
        with self.assertRaises(R.RulesRefused):
            R.enforce('mindlore', "You Won't Believe This", status=OK)


class FixFirst(unittest.TestCase):
    # owner 2026-12-21 12:42 PM CT: fix and re-follow the rules first; hold only when the content itself is wrong
    def test_metadata_and_settings_are_fixed_not_blocked(self):
        t, d, tags, st, ch, bad = R.review('mindlore', "You Won't Believe Why You BLINK!!!", 'x',
                                           status={'selfDeclaredMadeForKids': True, 'containsSyntheticMedia': False})
        self.assertEqual(bad, []); self.assertEqual(st, OK); self.assertNotIn('Believe', t); self.assertTrue(ch)

    def test_long_quote_in_description_is_cut(self):
        t, d, tags, st, ch, bad = R.review('shelfmade', 'Seneca: Time Is Short', '"' + ' '.join(['w'] * 40) + '"', status=OK)
        self.assertEqual(bad, []); self.assertTrue(d.count('w') <= 25)

    def test_kids_tags_trimmed(self):
        k = {'selfDeclaredMadeForKids': True, 'containsSyntheticMedia': True}
        t, d, tags, st, ch, bad = R.review('geary', 'Big and Small with Dot', '', tags=['kids'] * 3 + ['t%d' % i for i in range(20)], status=k)
        self.assertEqual(bad, []); self.assertLessEqual(len(tags), 15)

    def test_content_problem_goes_to_remake(self):
        bad = R.review('doodles', 'Leo Meets Spider-Man | Leo & Mia', status=OK)[5]
        self.assertTrue(bad and bad[0].startswith('R5'))


if __name__ == '__main__':
    unittest.main()
