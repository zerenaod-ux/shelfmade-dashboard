import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'stations' / 'learn'))
import leaving_map as L


class LeavingMap(unittest.TestCase):
    def curve(self):   # 45 s Short: 30 % gone by 3 s, a fall of 0.15 at about 20 s
        pts = []
        for k in range(101):
            x = k / 100; s = x * 45
            r = 1.0 - 0.3 * min(1, s / 3) - (0.15 if s >= 20 else 0) - 0.1 * x
            pts.append((x, r))
        return pts

    def test_analyse(self):
        m = L.analyse(self.curve(), 45)
        self.assertAlmostEqual(m['kept_3s'], 0.69, delta=0.02)
        self.assertAlmostEqual(m['drops'][0]['second'], 20.2, delta=0.5)
        self.assertGreater(m['drops'][0]['left'], 0.14)
        self.assertLess(m['kept_end'], m['kept_3s'])

    def test_too_short_curve(self):
        self.assertIsNone(L.analyse([(0, 1), (1, 0.5)], 45))

    def test_summary_and_zones(self):
        m = L.analyse(self.curve(), 45)
        s = L.summary([{'map': m, 'duration': 45}, {'map': None, 'duration': 40}])
        self.assertEqual(s['shorts'], 1)
        self.assertEqual(L.zone(20, 45), 'middle')
        self.assertEqual(L.zone(4, 45), 'opening')

    def test_iso(self):
        self.assertEqual(L.iso_seconds('PT47S'), 47); self.assertEqual(L.iso_seconds('PT1M5S'), 65)


if __name__ == '__main__':
    unittest.main()
