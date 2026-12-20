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


sys.path.insert(0, str(S / 'stations' / 'build')); sys.path.insert(0, str(S / 'stations' / 'script'))
import stock as SK, opening_lab as OL


class Stock(unittest.TestCase):
    now = datetime.datetime(2026, 12, 20, 13, 30, tzinfo=datetime.timezone.utc)   # 7:30 AM Chicago

    def cards(self, dues):
        return {str(k): {'publish': {'youtube': {'state': 'booked', 'slot': d}}} for k, d in enumerate(dues)}

    def test_builds_when_days_ahead_are_empty(self):
        # the real state of 2026-12-20 7:30 AM CT: today 2 booked, Dec 21 noon booked, nothing after
        c = self.cards(['2026-12-20T18:00:00Z', '2026-12-21T03:00:00Z', '2026-12-21T18:00:00Z'])
        b, lines, why = SK.decide(c, R.load(), self.now)
        self.assertTrue(b); self.assertIn('empty slots through day +3: 5', why)

    def test_counts_what_is_on_the_way(self):
        c = self.cards(['2026-12-20T18:00:00Z', '2026-12-21T03:00:00Z', '2026-12-21T18:00:00Z'])
        self.assertFalse(SK.decide(c, R.load(), self.now, open_cards=3, active=2)[0])
        self.assertTrue(SK.decide(c, R.load(), self.now, open_cards=3, active=1)[0])

    def test_day_limit_and_gpu_limit_stop_it(self):
        c = self.cards([])
        self.assertFalse(SK.decide(c, R.load(), self.now, builds_today=5)[0])
        self.assertFalse(SK.decide(c, R.load(), self.now, hours_7d=25)[0])

    def test_full_stock_builds_nothing(self):
        d = ['2026-12-%02dT%s:00:00Z' % (x, h) for x in (20, 21, 22, 23, 24) for h in ('03', '18')]
        self.assertFalse(SK.decide(self.cards(d), R.load(), self.now)[0])


class OpeningLab(unittest.TestCase):
    story = {'hook': 'Wait for the ending.', 'shots': [{'say': 'Leo wanted the last cookie.'}, {'say': 'Mia guarded the plate.'},
                                                       {'say': 'She shared. Just not equally.', 'act': 'Mia holds a big half, Leo a crumb'}]}

    def test_local_score_prefers_a_real_tease(self):
        self.assertGreater(OL.local_score('Why is Leo holding a crumb?', self.story), OL.local_score('Wait for the ending.', self.story))
        self.assertEqual(OL.local_score('', self.story), 0.0)

    def test_picks_the_best_scored_line(self):
        def ask(system, prompt):
            if 'openings' in prompt: return {'openings': ['Why is Leo holding a crumb?', 'Mia guarded one cookie. Badly.']}
            return {'scores': [2, 9, 6]}
        best, rec = OL.run(self.story, ask, 5)
        self.assertEqual(best, 'Why is Leo holding a crumb?'); self.assertEqual(rec['by'], 'judge+local'); self.assertEqual(len(rec['candidates']), 3)
        self.assertEqual(rec['candidates'][0]['from'], 'writer')

    def test_no_service_keeps_the_writers_line(self):
        def ask(system, prompt): raise RuntimeError('down')
        best, rec = OL.run(self.story, ask, 5)
        self.assertEqual(best, 'Wait for the ending.'); self.assertEqual(rec['by'], 'local only')

    def test_judge_failure_falls_back_to_local(self):
        def ask(system, prompt):
            if 'openings' in prompt: return {'openings': ['Why is Leo holding a crumb?']}
            return {'scores': [1]}
        best, rec = OL.run(self.story, ask, 5)
        self.assertEqual(best, 'Why is Leo holding a crumb?'); self.assertEqual(rec['by'], 'local only')
