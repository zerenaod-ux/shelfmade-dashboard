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


    def test_long_caption_shrinks_to_fit(self):
        from PIL import ImageFont, ImageDraw, Image
        import wb_cover, os
        path = next((f for f in wb_cover.FONTS if os.path.exists(f)), None)
        if not path: self.skipTest('no caption font here')
        sized = lambda n: ImageFont.truetype(path, n)
        words = ['expecting', 'anything', 'back']
        f = cw.fit_font(words, sized, 680)
        d = ImageDraw.Draw(Image.new('RGBA', (8, 8)))
        self.assertLessEqual(sum(d.textlength(w + ' ', font=f) for w in words), 680)
        self.assertEqual(cw.fit_font(['hi'], sized, 680).size, 54)


if __name__ == '__main__':
    unittest.main()
