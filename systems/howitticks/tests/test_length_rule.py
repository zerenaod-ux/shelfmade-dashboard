"""LENGTH RULE (2026-12-21): the voice step refuses a How It Ticks script over rules.yml script_words_max, and every
daily-film script in scripts/ht3d stays within it. Why: two hook rewrites (pocket knife 172, thermos 178) reached the
render queue over the limit when it was only a status-page warning."""
import json, re, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'tools'))
try:   # the status job has no numpy; the voice-step test runs where the voice step can run, the rest everywhere
    import ht3d_voice as V
except ImportError:
    V = None
MAX = int(re.search(r'^script_words_max:\s*(\d+)', (ROOT / 'systems/howitticks/rules.yml').read_text(), re.M).group(1))


def words(sc):
    return len(' '.join(str(b.get('say', '')) for b in sc.get('beats', [])).split())


class LengthRule(unittest.TestCase):
    @unittest.skipIf(V is None, 'numpy not installed in this job')
    def test_limit_is_read(self):
        self.assertEqual(V.script_words_max(), MAX)

    @unittest.skipIf(V is None, 'numpy not installed in this job')
    def test_voice_step_refuses_long_script(self):
        sc = {'topic': 'lengthtest', 'title': 't', 'beats': [{'action': 'a', 'say': 'This lock never slips. ' + 'word ' * 170}]}
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 's.json'; p.write_text(json.dumps(sc))
            with self.assertRaises(SystemExit) as e: V.main(str(p), d)
            self.assertIn('LENGTH RULE', str(e.exception.code))

    def test_every_daily_script_within_limit(self):
        over = []
        for f in sorted((ROOT / 'scripts' / 'ht3d').glob('*.json')):
            sc = json.loads(f.read_text())
            if sc.get('style_test') or sc.get('length_exempt') or str(sc.get('topic', '')).startswith('stage_'): continue
            if words(sc) > MAX: over.append('%s %d' % (f.name, words(sc)))
        self.assertEqual(over, [])


if __name__ == '__main__':
    unittest.main()
