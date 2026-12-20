import sys, unittest, datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'stations' / 'learn'))
import experiment as ex


class T(unittest.TestCase):
    def test_arms(self):
        self.assertEqual(ex.arm_of('shorts-wb-50637041715-short1'), 'strong (short1)')
        self.assertEqual(ex.arm_of('shorts-wb-50637041715-short2'), 'plain (short2)')
        self.assertIsNone(ex.arm_of('shorts-wb-50632003282-short1'))      # before the A/B code
        self.assertIsNone(ex.arm_of('wbtest-shorts-wb-50637041715-short1'))

    def test_verdict(self):
        now = datetime.datetime(2027, 1, 10, tzinfo=datetime.timezone.utc)
        state = {'done': {}}; vids = {}; tags = {}
        for i in range(12):
            state['done']['gh%d-youtube' % (800 + i)] = {'video': 'v%d' % i, 'due': '2027-01-0%dT18:00:00Z' % (1 + i // 2)}
            tags[800 + i] = 'shorts-wb-50640000000-short%d' % (1 + i % 2)
            vids['v%d' % i] = {'views': 100, 'avgPercent': 60 if i % 2 == 0 else 50, 'engagedPct': 40}
        rows = ex.collect(state, vids, tag_of=tags.get, now=now)
        s = ex.summary(rows)
        self.assertIn('strong open WINS', s['verdict'])
        self.assertEqual(s['arms']['strong (short1)']['ripe'], 6)

    def test_not_yet(self):
        s = ex.summary([])
        self.assertTrue(s['verdict'].startswith('NOT YET'))


if __name__ == '__main__':
    unittest.main()
