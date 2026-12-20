"""2026-12-20: First Viewer RANK mode, the rank correlation used to check it against real stayed-to-watch numbers."""
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'stations' / 'check')); sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import first_viewer as F


class T(unittest.TestCase):
    def test_spearman(self):
        self.assertEqual(F.spearman([1, 2, 3, 4], [10, 20, 30, 40]), 1.0)
        self.assertEqual(F.spearman([1, 2, 3, 4], [40, 30, 20, 10]), -1.0)
        self.assertIsNone(F.spearman([1, 2], [1, 2]))
        self.assertIsNone(F.spearman([1, 1, 1], [1, 2, 3]))

    def test_rank_without_key_is_skipped(self):
        self.assertIn('skipped', F.rank([], key=''))


if __name__ == '__main__':
    unittest.main()
