import importlib.util, sys, unittest
from pathlib import Path
SYS = Path(__file__).resolve().parents[1]


def load(rel, name):
    spec = importlib.util.spec_from_file_location(name, SYS / rel); m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m); return m


class Lab(unittest.TestCase):
    def test_opening_rules(self):
        lab = load('stations/script/opening_lab.py', 'opening_lab')
        self.assertTrue(lab.keep('Why does this pen click twice and still remember where it was', 12))
        self.assertFalse(lab.keep('Your finger pushes the button', 5))          # hand word
        self.assertFalse(lab.keep('Too short', 14))                             # length would change the film
        self.assertEqual(lab.lab({'beats': []}, '').get('skipped'), 'script has no beats')
        self.assertEqual(lab.lab({'beats': [{'say': 'a b c'}]}, '').get('skipped'), 'no GEMINI_API_KEY')

    def test_first_viewer_reads_beats(self):
        fv = load('stations/check/first_viewer.py', 'first_viewer_ht')
        self.assertEqual(fv.first_words({'beats': [{'say': 'one two'}, {'say': 'three'}]}, 2), 'one two')
        self.assertIsNone(fv.verdict({'skipped': 'x'}, {})['passed'])


if __name__ == '__main__':
    unittest.main()
