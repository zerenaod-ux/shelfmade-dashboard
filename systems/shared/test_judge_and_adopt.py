"""2026-12-21: quality judge calibration and weekly-test adoption (studio-private PLATFORM.md)."""
import json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from systems.shared import judge_calibration as J, adopt as A


class Judge(unittest.TestCase):
    def test_spearman(self):
        self.assertEqual(J.spearman([1, 2, 3, 4], [10, 20, 30, 40]), 1.0)
        self.assertEqual(J.spearman([1, 2, 3, 4], [40, 30, 20, 10]), -1.0)
        self.assertIsNone(J.spearman([1, 2, 3], [1, 2, 3]))
        self.assertIsNone(J.spearman([5, 5, 5, 5], [1, 2, 3, 4]))

    def test_gate_report_only_until_proven(self):
        d = Path(tempfile.mkdtemp()) / 'c.json'
        weak = {'recorded': {'n': 30, 'rho': 0.3}, 'before': {'answered': 30, 'rho': 0.45, 'scores': list(range(30))}}
        d.write_text(json.dumps({'channels': {'mindlore': {'verdict': J.verdict(weak)}}}))
        self.assertEqual(J.gate('mindlore', 1, d), 'report_only')
        few = {'after': {'answered': 12, 'rho': 0.9, 'scores': list(range(12))}}
        d.write_text(json.dumps({'channels': {'mindlore': {'verdict': J.verdict(few)}}}))
        self.assertEqual(J.gate('mindlore', 1, d), 'report_only')
        good = {'after': {'answered': 24, 'rho': 0.62, 'scores': [s % 10 + 1 for s in range(24)]}}
        v = J.verdict(good); d.write_text(json.dumps({'channels': {'mindlore': {'verdict': v}}}))
        self.assertTrue(v['qualified'])
        self.assertEqual(J.gate('mindlore', 1, d), 'remake')      # under the bottom-quarter line: remake, never stop
        self.assertEqual(J.gate('mindlore', 9, d), 'ok')
        self.assertEqual(J.gate('nochannel', 1, d), 'report_only')


class Adopt(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()); (self.root / 'systems/mindlore').mkdir(parents=True)
        (self.root / 'systems/mindlore/rules.yml').write_text('posts: 2\nhold_beat: run_parity        # turned on 2026-12-20\n')
        A.ROOT, A.LOG = self.root, self.root / 'data/experiments/adopted.jsonl'

    def rep(self, verdict):
        p = self.root / 'e.json'; p.write_text(json.dumps({'experiment': 'x', 'verdict': verdict, 'arms': {}})); return p

    def test_not_yet_changes_nothing(self):
        self.assertEqual(A.adopt('mindlore', self.rep('NOT YET: 2 and 3 ripe Shorts')), [])
        self.assertEqual(A.adopt('mindlore', self.rep('NO CLEAR DIFFERENCE (1.0 points): keep the simpler one')), [])
        self.assertIn('hold_beat: run_parity', (self.root / 'systems/mindlore/rules.yml').read_text())

    def test_winner_is_switched_on_loser_parked_and_logged(self):
        ch = A.adopt('mindlore', self.rep('hold beat WINS by 4.2 points of avgPercent'))
        txt = (self.root / 'systems/mindlore/rules.yml').read_text()
        self.assertEqual(ch[0]['new'], 'on'); self.assertEqual(ch[0]['parked'], 'run_parity')
        self.assertRegex(txt, r'hold_beat: on  # ADOPTED .* \(was run_parity, parked\)\. turned on 2026-12-20')
        self.assertIn('posts: 2', txt)
        self.assertEqual(len(A.LOG.read_text().splitlines()), 1)
        self.assertEqual(A.adopt('mindlore', self.rep('hold beat WINS by 5.0 points of avgPercent')), [])   # already on


if __name__ == '__main__':
    unittest.main()
