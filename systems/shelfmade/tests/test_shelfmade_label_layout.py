"""A label never touches another picture of its room (2026-12-22, ShelfMade drawings round 3).

Runs 51025544329 and 51030126610: in a room of 4 pictures the lower right picture sat on the label of the picture before it
("Subscriptio" cut by the house, "Few Week" by the list, "Distractio" by the next picture)."""
import importlib.util, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

# 2026-12-22: without this the status job (which had no drawing libraries) ended red for 7 hours. Same rule as
# test_shelfmade_strong_open: skip here, run in test-all and in the status job where the libraries are installed.
HAVE_DRAW = all(importlib.util.find_spec(m) for m in ('numpy', 'cv2', 'PIL'))


@unittest.skipUnless(HAVE_DRAW, 'drawing libraries (numpy, cv2, Pillow) not installed here')
class LabelLayout(unittest.TestCase):
    def setUp(self):
        import canvas_whiteboard as cw
        self.cw = cw
        cw.configure(vertical=True, max_items=5, hook=True, creative=True)

    def _boxes(self, n):
        cw = self.cw
        cw.CR_COUNT.clear(); cw.CR_COUNT[0] = n
        S = cw.ICON_S * (1.2 if n <= 3 else 1.0)
        out = []
        for s in range(n):
            cx, cy = cw.slot_center(0, s)
            w = cw.label_room(0, s, S)
            out.append({'icon': (cx - 50 * S, cy - 50 * S, cx + 50 * S, cy + 55 * S),
                        'label': (cx - w / 2, cy + 55 * S + 6, cx + w / 2, cy + 55 * S + 6 + 50), 'w': w})
        return out

    def test_no_label_reaches_another_picture(self):
        for n in (2, 3, 4, 5):
            b = self._boxes(n)
            for i, a in enumerate(b):
                for j, o in enumerate(b):
                    if i == j: continue
                    lx0, ly0, lx1, ly1 = a['label']; ix0, iy0, ix1, iy1 = o['icon']
                    hit = lx0 < ix1 and ix0 < lx1 and ly0 < iy1 and iy0 < ly1
                    self.assertFalse(hit, 'room of %d: label %d reaches picture %d' % (n, i, j))

    def test_labels_stay_readable_and_pictures_stay_on_the_page(self):
        for n in (4, 5):
            for b in self._boxes(n):
                self.assertGreaterEqual(b['w'], 200)                 # a 12-letter word is drawn at two thirds size or more
                self.assertGreaterEqual(b['icon'][0], 30)
                self.assertLessEqual(b['icon'][2], self.cw.W - 20)

    def test_the_lowest_right_picture_clears_pip(self):
        cx, cy = self.cw.slot_center(0, 3) if (self._boxes(4) or True) else (0, 0)
        self.assertLessEqual(cx + 50 * self.cw.ICON_S, 545)       # Pip stands from about x 555 at the bottom right


if __name__ == '__main__':
    unittest.main()
