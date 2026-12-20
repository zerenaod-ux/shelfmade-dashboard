"""Tests of the ShelfMade Opening Lab and First Viewer helpers (no network)."""
import sys, unittest, tempfile
from pathlib import Path
S = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(S), str(S / 'stations' / 'script'), str(S / 'stations' / 'check')]
import opening_lab as OL, first_viewer as FV


def script():
    return {'title': 'Plato: Love Is Divine Madness', 'panels': [{'sentences': [
        {'say': 'Plato said love is a kind of divine madness.', 'item': {'kind': 'icon', 'anchor': 'madness'}}, {'say': 'It pulls you past reason.'}]}]}


class Lab(unittest.TestCase):
    def test_author(self):
        self.assertEqual(OL.author_of('Plato: Love Is Divine Madness'), 'plato')
        self.assertEqual(OL.author_of('No author here'), '')

    def test_best_is_used_and_anchor_follows(self):
        def ask(s, p):
            if 'openings' in p: return {'openings': ['Why did Plato call your crush a gift from the gods?', 'Love is boring.']}
            return {'scores': [4, 9]}
        s = OL.apply(script(), ask)
        self.assertEqual(s['panels'][0]['sentences'][0]['say'], 'Why did Plato call your crush a gift from the gods?')
        self.assertIn(s['panels'][0]['sentences'][0]['item']['anchor'].lower(), s['panels'][0]['sentences'][0]['say'].lower())
        self.assertEqual(len(s['opening_lab']['candidates']), 2)          # the one without the author was thrown away

    def test_failure_keeps_the_writers_sentence(self):
        s = OL.apply(script(), lambda a, b: 1 / 0)
        self.assertEqual(s['panels'][0]['sentences'][0]['say'], 'Plato said love is a kind of divine madness.')
        self.assertEqual(s['opening_lab']['by'], 'local only')

    def test_title_read_aloud_scores_low(self):
        sc = script()
        self.assertLess(OL.local_score('Plato says: Love Is Divine Madness \U0001F496', sc), OL.local_score('Why did Plato call your love a madness?', sc))


class Viewer(unittest.TestCase):
    def test_read_post(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / 'POST_THIS.txt'; f.write_text('Plato: Love Is Divine Madness\n\nPlato said love is madness. It pulls you.\n\nSend this.\n')
            self.assertEqual(FV.read_post(f), ('Plato: Love Is Divine Madness', 'Plato said love is madness. It pulls you.'))

    def test_verdict(self):
        self.assertTrue(FV.verdict({'score': 8}, {'first_viewer_min_score': 7})['passed'])
        self.assertIsNone(FV.verdict({'skipped': 'x'}, {})['passed'])


if __name__ == '__main__':
    unittest.main()
