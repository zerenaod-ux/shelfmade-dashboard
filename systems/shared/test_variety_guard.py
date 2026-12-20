"""Tests for the shared variety guard (2026-12-20)."""
import io, subprocess, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from systems.shared import variety_guard as vg

CFG = dict(vg.DEFAULTS)


class Titles(unittest.TestCase):
    def test_same_opening_is_held(self):
        self.assertIsNotNone(vg.title_check('mindlore', 'Why Your Brain Loves Lists 📋', ['Why Your Brain Loves Noise 🔊'], CFG))

    def test_emoji_and_case_ignored(self):
        self.assertIsNotNone(vg.title_check('mindlore', 'why your brain LOVES lists', ['Why Your Brain Loves Noise 🔊'], CFG))

    def test_same_topic_is_held(self):
        self.assertIsNotNone(vg.title_check('shelfmade', 'Allen: Thoughts Shape Your Destiny', ['Allen: Your Destiny Comes From Thoughts'], CFG))

    def test_different_passes(self):
        self.assertIsNone(vg.title_check('mindlore', 'The Strangers Who Look Away in Elevators', ['Why Your Brain Loves Noise 🔊'], CFG))

    def test_only_last_n_count(self):
        old = ['Why Your Brain Loves Noise'] + ['Topic number %d about birds' % i for i in range(12)]
        self.assertIsNone(vg.title_check('mindlore', 'Why Your Brain Loves Lists', old, CFG))

    def test_off(self):
        self.assertIsNone(vg.title_check('mindlore', 'Why Your Brain A', ['Why Your Brain A'], dict(CFG, variety_guard='off')))


class Covers(unittest.TestCase):
    def test_hash_and_distance(self):
        from PIL import Image, ImageDraw
        a = Image.new('RGB', (320, 180), (20, 20, 20)); ImageDraw.Draw(a).rectangle((0, 0, 160, 180), fill=(240, 240, 240))
        b = a.copy(); c = Image.new('RGB', (320, 180), (20, 20, 20)); ImageDraw.Draw(c).ellipse((100, 20, 300, 170), fill=(250, 200, 40))
        self.assertEqual(vg.ham(vg.phash_img(a), vg.phash_img(b)), 0)
        self.assertGreater(vg.ham(vg.phash_img(a), vg.phash_img(c)), 10)

    def test_black_bars_do_not_change_the_hash(self):
        from PIL import Image, ImageDraw
        v = Image.new('RGB', (180, 320), (200, 60, 60)); ImageDraw.Draw(v).ellipse((20, 40, 160, 200), fill=(40, 200, 220))
        bars = Image.new('RGB', (640, 360), (0, 0, 0)); bars.paste(v.resize((202, 360)), (219, 0))
        self.assertLessEqual(vg.ham(vg.phash_img(v), vg.phash_img(bars)), 8)

    def test_pick_cover_prefers_the_most_different_frame(self):
        if subprocess.run(['which', 'ffmpeg'], capture_output=True).returncode: self.skipTest('no ffmpeg')
        with tempfile.TemporaryDirectory() as tmp:
            v = Path(tmp) / 'v.mp4'
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'testsrc=size=320x180:rate=5:duration=4', str(v)], check=True)
            old = vg.hist_path; vg.hist_path = lambda b: Path(tmp) / 'h.json'
            try:
                img, h, d, note = vg.pick_cover('x', v, CFG, n=4)
                self.assertTrue(img[:2] == b'\xff\xd8'); self.assertEqual(d, 64)   # no history: maximally different
                vg.record('x', 'v1', cover_hash=h)
                img2, h2, d2, _ = vg.pick_cover('x', v, CFG, n=4)
                self.assertGreaterEqual(d2, 0); self.assertEqual(len(vg.load('x')['covers']), 1)
            finally:
                vg.hist_path = old


if __name__ == '__main__':
    unittest.main()


def test_social_offset_picks_a_different_frame_each_time(tmp_path, monkeypatch):
    """Buffer posts: the second post of the same video gets a frame far from the first one's cover (was 1000 ms always)."""
    import shutil, subprocess
    if not shutil.which('ffmpeg'): return
    from systems.shared import variety_guard as v
    monkeypatch.setattr(v, 'hist_path', lambda brand: tmp_path / ('%s.json' % brand))
    vid = tmp_path / 'v.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'testsrc2=s=320x568:d=6', '-pix_fmt', 'yuv420p', str(vid)], check=True)
    a = v.social_offset('testbrand', vid, n=6); b = v.social_offset('testbrand', vid, n=6)
    assert a[0] != b[0] and a[1] == 64
