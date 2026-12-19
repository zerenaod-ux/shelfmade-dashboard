import sys, json, datetime, unittest, tempfile
from pathlib import Path
S = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(S)); sys.path.insert(0, str(S / 'stations' / 'check'))
import cards as C, rules as R, status as ST, check as K


class DoodlesSystem(unittest.TestCase):
    def root(self, approved, buf=None, api=None):
        d = Path(tempfile.mkdtemp()); (d / 'publish').mkdir(); (d / 'data/doodles').mkdir(parents=True)
        (d / 'publish/approved-doodles.json').write_text(json.dumps({'items': approved}))
        (d / 'publish/state-doodles.json').write_text(json.dumps({'done': buf or {}}))
        (d / 'data/doodles/yt-api-state.json').write_text(json.dumps(api or {'done': {}}))
        return d

    def test_rules_file_reads(self):
        r = R.load(); self.assertEqual((r['length_seconds_min'], r['length_seconds_max'], r['posts_per_day']), (40, 60, 2))
        self.assertEqual(r['youtube_slots_chicago'], ['12:00', '21:00'])

    def test_one_card_per_video_across_platforms(self):
        a = [{'id': 'gh1-dd-%s' % p, 'platform': p, 'title': 'T'} for p in ('youtube', 'instagram', 'tiktok')]
        c = C.build(self.root(a, {'gh1-dd-instagram': {'remote': 'r', 'due': '2099-01-01T00:00:00.000Z'}},
                              {'done': {'gh1-dd-youtube': {'video': 'v', 'due': '2000-01-01T00:00:00.000Z'}}}))
        self.assertEqual(list(c), ['gh1']); p = c['gh1']['publish']
        self.assertEqual((p['youtube']['state'], p['youtube']['by'], p['instagram']['state'], p['tiktok']['state']),
                         ('public', 'youtube-api', 'booked', 'waiting'))

    def test_double_booking_is_a_problem(self):
        a = [{'id': 'gh2-dd-youtube', 'platform': 'youtube', 'title': 'T'}]; r = {'due': '2099-01-01T00:00:00.000Z'}
        c = C.build(self.root(a, {'gh2-dd-youtube': dict(r, remote='b')}, {'done': {'gh2-dd-youtube': dict(r, video='v')}}))
        self.assertTrue(c['gh2']['problems'])

    def test_status_breaks_when_a_day_is_short(self):
        now = datetime.datetime(2026, 12, 19, 23, 0, tzinfo=datetime.timezone.utc)
        mk = lambda n, due: {'id': n, 'system': 'doodles', 'title': n, 'problems': [], 'publish': {'youtube': {'state': 'booked', 'slot': due}}}
        full = {k: mk(k, d) for k, d in (('a', '2026-12-19T18:00:00Z'), ('b', '2026-12-20T03:00:00Z'), ('c', '2026-12-20T18:00:00Z'), ('d', '2026-12-21T03:00:00Z'))}
        self.assertTrue(ST.report(full, R.load(), now)['ok'])
        del full['d']; rep = ST.report(full, R.load(), now)
        self.assertFalse(rep['ok']); self.assertIn('2026-12-20 has 1', rep['rule_breaks'][0])

    def test_check_station_length_and_title(self):
        r = R.load()
        self.assertFalse(K.judge(33.6, 'How Leo Made a Snowman | Leo & Mia', True, r)[0][2])
        self.assertTrue(all(ok for _, _, ok in K.judge(46.0, 'How Leo Made a Snowman | Leo & Mia', True, r)))


if __name__ == '__main__':
    unittest.main()


class FirstViewer(unittest.TestCase):
    def test_verdict_and_words(self):
        sys.path.insert(0, str(S / 'stations' / 'check')); import first_viewer as F
        r = R.load()
        self.assertTrue(F.verdict({'score': 8}, r)['passed']); self.assertFalse(F.verdict({'score': 4}, r)['passed'])
        self.assertIsNone(F.verdict({'skipped': 'no key'}, r)['passed'])      # never blocks when the model is away
        self.assertEqual(F.first_words({'hook': 'Leo said', 'shots': [{'say': 'he could cook.'}]}), 'Leo said he could cook.')
