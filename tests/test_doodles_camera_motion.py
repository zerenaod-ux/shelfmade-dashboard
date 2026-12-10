"""2026-12-10: Doodles kept one locked wide shot for the whole Short. The performance camera now moves but keeps both faces in frame."""
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'doodles_engine'))


class CameraMotion(unittest.TestCase):
    def setUp(self):
        import importlib
        self.r = importlib.import_module('render')

    def test_shots_cut_to_different_framings(self):
        cam = {}
        z0, _, _ = self.r.performance_camera(cam, 0, 0.0, None)
        z1, _, _ = self.r.performance_camera(cam, 1, 5.0, None)
        self.assertNotAlmostEqual(z0, z1, places=2)

    def test_leans_toward_speaker_and_punches_in(self):
        cam = {}
        line = {'who': 'mia', 'start': 1.0}
        self.r.performance_camera(cam, 0, 0.9, None)
        z, x, _ = self.r.performance_camera(cam, 0, 1.0, line)
        for k in range(30):
            z2, x2, _ = self.r.performance_camera(cam, 0, 1.0 + k / 25, line)
        self.assertGreater(x2, 0.5)
        self.assertGreater(z, z2 - 0.001)   # the punch-in fades after the line starts

    def test_both_faces_always_fit(self):
        cam = {}
        for si in range(6):
            for who in ('leo', 'mia', None):
                line = {'who': who, 'start': 0.0} if who else None
                for k in range(40):
                    z, x, _ = self.r.performance_camera(cam, si, k / 25, line)
                    half = 0.5 / z
                    self.assertLessEqual(z, 1.20)
                    self.assertLess(x - half, 0.18)   # Leo's face starts about 0.18 of the image width
                    self.assertGreater(x + half, 0.86)   # Mia's face ends about 0.86 of the image width


if __name__ == '__main__':
    unittest.main()
