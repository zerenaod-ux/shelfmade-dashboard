"""E4 channel factory tests (2026-12-20): new, park and activate in a TEMPORARY checkout, never the real repo."""
import json, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / 'tools'))
import channel_factory as F


class Factory(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        shutil.copytree(REPO / 'systems' / 'shared', self.root / 'systems' / 'shared')
        (self.root / 'systems' / '__init__.py').write_text('')
        (self.root / 'tools').mkdir(); (self.root / 'tools' / 'yt_direct.py').write_text("BRANDS = {\n    'doodles': {},\n}\n")
        (self.root / 'docs').mkdir(); (self.root / 'docs' / 'NEXT-QUEUE.json').write_text('{"doodles": [["x", "done"]]}')

    def run_cli(self, *a):
        return F.main(['--root', str(self.root)] + list(a))

    def test_refuses_live_and_bad_names(self):
        for slug in ('doodles', 'shared', 'Bad', 'a', '_x'):
            self.assertIsNotNone(F.refuse_reason(self.root, slug), slug)
        self.assertIsNone(F.refuse_reason(self.root, 'newlane'))

    def test_new_parked_lane_passes_its_tests_then_activates(self):
        self.run_cli('new', '--slug', 'testlane', '--name', 'Test Lane', '--niche', 'n', '--style', 'storybook', '--park',
                     '--docs', str(self.root / 'docs'))
        d = self.root / 'systems' / '_parked' / 'testlane'
        for f in ('rules.yml', 'cards.py', 'status.py', 'keys.json', 'lane.json', 'stations/publish/book.py',
                  'stations/check/check.py', 'tests/test_testlane_lane.py', 'workflows/sys-testlane-status.yml'):
            self.assertTrue((d / f).is_file(), f)
        self.assertFalse((self.root / '.github').exists())                       # parked: nothing active
        q = json.loads((self.root / 'docs/NEXT-QUEUE.json').read_text())
        self.assertEqual(q['doodles'], [['x', 'done']]); self.assertTrue(all(s == 'parked' for _, s in q['_parked:testlane']))
        r = subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', str(d / 'tests'), '-p', 'test_*.py'], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])
        with self.assertRaises(SystemExit): self.run_cli('activate', '--slug', 'testlane')   # owner steps first
        self.run_cli('activate', '--slug', 'testlane', '--owner-done')
        live = self.root / 'systems' / 'testlane'
        self.assertTrue((self.root / '.github/workflows/yt-testlane-shorts.yml').is_file())
        self.assertIn('systems/testlane/stations/publish/book.py', (self.root / '.github/workflows/yt-testlane-shorts.yml').read_text())
        r = subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', str(live / 'tests'), '-p', 'test_*.py'], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])                     # live: the shared variety guard reads its rules
        self.run_cli('park', '--slug', 'testlane')
        self.assertFalse((self.root / '.github/workflows/yt-testlane-shorts.yml').exists())
        self.assertTrue((self.root / 'systems/_parked/testlane/workflows/yt-testlane-shorts.yml').is_file())
        self.assertEqual(json.loads((self.root / 'systems/_parked/testlane/lane.json').read_text())['state'], 'parked')

    def test_never_overwrites(self):
        self.run_cli('new', '--slug', 'twice', '--name', 'T', '--niche', 'n', '--style', '3d')
        with self.assertRaises(SystemExit): self.run_cli('new', '--slug', 'twice', '--name', 'T', '--niche', 'n', '--style', '3d')


if __name__ == '__main__':
    unittest.main()
