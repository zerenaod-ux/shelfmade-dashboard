import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'stations' / 'learn'))
import leave_map as L

SCRIPT = {'beats': [{'action': 'hook', 'say': 'Twist it and let go. It ticks.'}, {'action': 'wind', 'say': 'A spring hides inside the dial and waits.'}]}

class LeaveMap(unittest.TestCase):
    def test_sentences_cover_the_script(self):
        s = L.sentences(SCRIPT); self.assertEqual(s[0]['from'], 0); self.assertAlmostEqual(s[-1]['to'], 1.0)
    def test_steepest_drop_is_named(self):
        curve = [(0, 1.0), (.1, .95), (.2, .6), (.3, .55), (.5, .5), (.7, .45), (.9, .4)]
        r = L.report('t', 'v', SCRIPT, curve)
        self.assertEqual(r['steepest_drop']['at_ratio'], .1)
        self.assertEqual(r['steepest_drop']['beat'], 'hook')
    def test_too_few_points(self):
        self.assertIn('too few', L.report('t', 'v', SCRIPT, [(0, 1), (.5, .5)])['result'])

if __name__ == '__main__': unittest.main()
