"""Tests for the Demo Lane lane (made by tools/channel_factory.py on 2026-12-20 11:31 PM CT). They pass with the lane live
(systems/demo) or parked (systems/_parked/demo). Run: python -m unittest discover -s <lane>/tests -p 'test_*.py'"""
import sys, json, re, datetime, unittest, tempfile
from pathlib import Path
LANE = Path(__file__).resolve().parents[1]
ROOT = next(p for p in LANE.parents if (p / 'tools').is_dir())
for p in (LANE, LANE / 'stations' / 'check', LANE / 'stations' / 'publish', ROOT):
    sys.path.insert(0, str(p))
import cards as C, rules as R, status as ST, check as K, book as B


class Lane(unittest.TestCase):
    def root(self, approved, buf=None, api=None):
        d = Path(tempfile.mkdtemp()); (d / 'publish').mkdir(); (d / 'data/demo').mkdir(parents=True)
        (d / 'publish/approved-demo.json').write_text(json.dumps({'items': approved}))
        (d / 'publish/state-demo.json').write_text(json.dumps({'done': buf or {}}))
        (d / 'data/demo/yt-api-state.json').write_text(json.dumps(api or {'done': {}}))
        return d

    def test_rules_read(self):
        r = R.load()
        self.assertEqual((r['posts_per_day'], r['trust_level'], r['loudness_lufs']), (2, 1, -14))
        self.assertEqual(len(r['youtube_slots_chicago']), 2)

    def test_variety_guard_wired_on(self):
        r = R.load()
        self.assertEqual(r['variety_guard'], 'on'); self.assertGreaterEqual(r['cover_min_distance'], 14)
        from systems.shared import variety_guard as vg
        if LANE.parent.name == 'systems':          # live lane: the shared guard reads THIS rules file by brand name
            s = vg.settings('demo'); self.assertTrue(vg.on(s)); self.assertEqual(s['cover_min_distance'], r['cover_min_distance'])

    def test_upload_cap_counts_this_brand_only(self):
        from systems.shared import upload_cap as U
        self.assertEqual(R.load()['upload_cap_brand'], 'demo')
        old = U.DIR; U.DIR = Path(tempfile.mkdtemp())
        try:
            n = U.left('demo'); U.count('demo')
            self.assertEqual(U.left('demo'), n - 1); self.assertEqual(U.left('doodles'), n)
        finally:
            U.DIR = old

    def test_one_card_per_video(self):
        a = [{'id': 'v1-%s' % p, 'platform': p, 'title': 'T'} for p in ('youtube', 'instagram', 'tiktok')]
        c = C.build(self.root(a, {'v1-instagram': {'remote': 'r', 'due': '2099-01-01T00:00:00.000Z'}},
                              {'done': {'v1-youtube': {'video': 'x', 'due': '2000-01-01T00:00:00.000Z'}}}))
        self.assertEqual(list(c), ['v1']); p = c['v1']['publish']
        self.assertEqual((p['youtube']['state'], p['instagram']['state'], p['tiktok']['state']), ('public', 'booked', 'waiting'))

    def test_status_red_when_a_day_is_short(self):
        now = datetime.datetime(2026, 12, 19, 23, 0, tzinfo=datetime.timezone.utc)
        mk = lambda n, due: {'id': n, 'title': n, 'problems': [], 'publish': {'youtube': {'state': 'booked', 'slot': due}}}
        full = {k: mk(k, d) for k, d in (('a', '2026-12-19T18:00:00Z'), ('b', '2026-12-20T03:00:00Z'), ('c', '2026-12-20T18:00:00Z'), ('d', '2026-12-21T03:00:00Z'))}
        self.assertTrue(ST.report(full, R.load(), now)['ok'])
        del full['d']; self.assertFalse(ST.report(full, R.load(), now)['ok'])

    def test_check_station(self):
        ok = K.judge(50, 'A Clear Four Word Title', True, R.load())
        self.assertTrue(all(x[2] for x in ok))
        self.assertFalse(all(x[2] for x in K.judge(10, 'Too', False, R.load())))

    def test_publish_station_forces_brand(self):
        self.assertEqual(B.env({'BRAND': 'doodles'})['BRAND'], 'demo')
        self.assertTrue(B.command()[1].endswith('tools/yt_direct.py'))

    def test_jobs_use_only_lane_keys(self):
        k = json.loads((LANE / 'keys.json').read_text()); allowed = set(k['own']) | set(k['shared_accounts'])
        for job in k['lane_jobs']:
            for f in (LANE / 'workflows' / job, ROOT / '.github/workflows' / job):
                if f.is_file():
                    used = set(re.findall(r'secrets\.([A-Z0-9_]+)', f.read_text()))
                    self.assertLessEqual(used, allowed, '%s uses keys outside the lane: %s' % (job, sorted(used - allowed)))
        self.assertTrue(all(x.endswith('_DEMO') for x in k['own']))


if __name__ == '__main__':
    unittest.main()
