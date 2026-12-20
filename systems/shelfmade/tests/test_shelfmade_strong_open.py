"""STRONG OPEN (2026-12-20): frame 1 of a hook-open Short shows the first picture finished and the first sentence in big words."""
import os, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))


def spec(strong):
    return {'duration': 9.0, 'gap': 0.8, 'strong_open': strong, 'accent': [60, 160, 220],
            'headline': {'words': 'Seneca says we waste most of life'.split(), 'times': [0, .3, .6, .9, 1.2, 1.5, 1.8], 'end': 2.8},
            'panels': [{'title': 'Time', 'tag': 'Level 1', 'start': 0.0, 'items': [
                {'kind': 'icon', 'name': 'clock', 'label': 'time', 't': 0.0}, {'kind': 'icon', 'name': 'house', 'label': 'home', 't': 3.2}]}],
            'moods': [], 'punches': [], 'captions': []}


import importlib.util
HAVE_DRAW = all(importlib.util.find_spec(m) for m in ('numpy', 'cv2', 'PIL'))


# 2026-12-20: the status job (sys-shelfmade-status) runs these tests without the drawing libraries and went RED
# ("No module named 'numpy'", run of 8:50 AM CT). The build job has them and still runs these tests.
@unittest.skipUnless(HAVE_DRAW, 'drawing libraries (numpy, cv2, Pillow) not installed here')
class StrongOpen(unittest.TestCase):
    def frame0(self, strong):
        import canvas_whiteboard as cw
        cw.configure(True, 6, hook=True, creative=True); cw.configure(True, 2)
        r = cw.Renderer(spec(strong)); f = r.frame(0.0)
        first = next(b for b in r.items if b['kind'] == 'icon')
        yellow = int(((f[:, :, 0] < 40) & (f[:, :, 1] > 190) & (f[:, :, 2] > 230)).sum())   # BGR of the lit word (255, 214, 0)
        return first['done'], yellow, r

    def test_on_first_picture_is_finished_and_words_are_on_screen(self):
        done, yellow, r = self.frame0(True)
        self.assertTrue(done); self.assertGreater(yellow, 500)
        self.assertEqual(len(r._head['var']), 8)                 # one picture of the words per number of spoken words

    def test_off_is_the_old_open(self):
        done, yellow, r = self.frame0(False)
        self.assertFalse(done); self.assertEqual(yellow, 0); self.assertIsNone(r._head)

    def test_words_leave_after_the_first_sentence(self):
        import canvas_whiteboard as cw
        cw.configure(True, 6, hook=True, creative=True); cw.configure(True, 2)
        r = cw.Renderer(spec(True)); f = None
        for i in range(int(3.6 * 30)): f = r.frame(i / 30)
        self.assertEqual(int(((f[:, :, 0] < 40) & (f[:, :, 1] > 190) & (f[:, :, 2] > 230)).sum()), 0)

    def test_label_waits_until_the_words_leave(self):
        # 2026-12-20: gh704 showed the first picture's label faintly behind the big words. Label pixels in the label's
        # band must be blank on frame 1 and written once the words have gone.
        import canvas_whiteboard as cw
        import numpy as np
        cw.configure(True, 6, hook=True, creative=True); cw.configure(True, 2)
        r = cw.Renderer(spec(True))
        lab = next(b for b in r.items if b['kind'] == 'label')
        first = next(b for b in r.items if b['it'].get('_pre'))
        self.assertFalse(any(p[0] == 't' for p in first['parts']))
        self.assertGreater(lab['start'], r._head['end'])
        _, _, lay, x, y = lab['parts'][0]
        x, y = int(x), int(y); h, w = lay.shape
        before = r.world[y:y + h, x:x + w].copy(); r.frame(0.0)
        self.assertLess(np.abs(r.world[y:y + h, x:x + w].astype(int) - before.astype(int)).sum(), 1)   # nothing written yet
        for i in range(int((lab['start'] + 1.0) * 30)): r.frame(i / 30)
        self.assertGreater(np.abs(r.world[y:y + h, x:x + w].astype(int) - before.astype(int)).sum(), 1000)   # written now

    def test_switch(self):
        import wb_build
        os.environ['WB_HOOK_OPEN'] = '1'
        os.environ['WB_STRONG_OPEN'] = '1'; self.assertTrue(wb_build.strong_open('short')); self.assertFalse(wb_build.strong_open('long'))
        os.environ['WB_STRONG_OPEN'] = '0'; self.assertFalse(wb_build.strong_open('short'))
        os.environ.pop('WB_STRONG_OPEN'); os.environ.pop('WB_HOOK_OPEN')


if __name__ == '__main__':
    unittest.main()
