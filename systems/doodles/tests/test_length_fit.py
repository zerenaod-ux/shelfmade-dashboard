"""2026-12-27: a video a little over the 59 s stop is played a little faster so it fits (daily.pack). Run 52087308435 lost a five hour
build to 0.2 s. A video far over the stop must still be refused."""
import importlib.util, json, shutil, subprocess, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1] / 'stations' / 'build' / 'storybook' / 'daily.py'


def load():
    spec = importlib.util.spec_from_file_location('doodles_daily_fit', HERE); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def clip(path, seconds):
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc=size=90x160:rate=12', '-f', 'lavfi', '-i', 'sine=frequency=440',
                    '-t', str(seconds), '-c:v', 'libx264', '-preset', 'ultrafast', '-c:a', 'aac', str(path)], check=True)


@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'needs ffmpeg')
class LengthFit(unittest.TestCase):
    def run_pack(self, seconds):
        m = load(); d = Path(tempfile.mkdtemp()); (d / 'out').mkdir(); v = d / 'final.mp4'; clip(v, seconds)
        (d / 'out' / 'story.json').write_text(json.dumps({'title': 'Test | Leo & Mia', 'shots': []}))
        try: m.pack(str(d / 'out'), str(v))
        except SystemExit as e: return m.probe_seconds(v), str(e)
        except Exception: pass          # the story stand-in has nothing after the length step; only the length step is under test
        return m.probe_seconds(v), ''

    def test_a_little_over_is_fitted(self):
        dur, stop = self.run_pack(59.2); self.assertEqual(stop, ''); self.assertLessEqual(dur, 59.0); self.assertGreater(dur, 58.0)

    def test_far_over_is_still_refused(self):
        dur, stop = self.run_pack(64.0); self.assertIn('bad length', stop); self.assertGreater(dur, 63.0)

    def test_a_good_length_is_left_alone(self):
        dur, stop = self.run_pack(50.0); self.assertEqual(stop, ''); self.assertAlmostEqual(dur, 50.0, delta=0.3)


if __name__ == '__main__':
    unittest.main()
