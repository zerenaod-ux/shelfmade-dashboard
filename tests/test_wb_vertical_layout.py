"""2026-12-10 visual upgrade: a ShelfMade Short with 3 items per panel uses one big column that fills the phone screen."""
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import canvas_whiteboard as cw


class VerticalLayout(unittest.TestCase):
    def tearDown(self):
        cw.configure(False)

    def test_three_items_get_one_big_column_clear_of_captions(self):
        cw.configure(True, 3)
        self.assertEqual((cw.SC, cw.ICON_S), (1, 2.6))
        ys = [cw.slot_center(0, s)[1] for s in range(3)]
        self.assertTrue(all(abs(cw.slot_center(0, s)[0] - 360) < 1 for s in range(3)))
        self.assertLess(ys[-1] + 55 * cw.ICON_S + 40, 1180)   # label stays above the caption band

    def test_more_items_keep_the_grid(self):
        cw.configure(True, 5)
        self.assertEqual((cw.SC, cw.ICON_S), (2, 1.9))

    def test_long_videos_unchanged(self):
        cw.configure(False)
        self.assertEqual((cw.SC, cw.ICON_S, cw.W), (3, 1.9, 1280))


if __name__ == '__main__':
    unittest.main()
