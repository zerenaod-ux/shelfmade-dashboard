"""2026-12-18: a Short booked straight on YouTube (tools/yt_direct.py) must never also go to YouTube through Buffer."""
import datetime, importlib.util, json, os, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import publisher


class NoDoubleYouTube(unittest.TestCase):
    def test_direct_bookings_are_read_per_brand(self):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / 'data' / 'mindlore' / 'yt-api-state.json'; f.parent.mkdir(parents=True)
            f.write_text(json.dumps({'done': {'gh1-ml-youtube': {'due': '2026-12-19T03:00:00.000Z'}, 'x': {'public': 'now'}}}))
            with mock.patch.object(publisher, 'B', Path(t)), mock.patch.object(publisher, 'BRAND', 'mindlore'):
                self.assertEqual(publisher.direct_youtube(), ({'gh1-ml-youtube', 'x'}, ['2026-12-19T03:00:00.000Z']))
            with mock.patch.object(publisher, 'B', Path(t)), mock.patch.object(publisher, 'BRAND', 'doodles'):
                self.assertEqual(publisher.direct_youtube(), (set(), []))

    def test_dry_run_never_plans_a_directly_booked_short(self):
        """The whole planner, offline (no Buffer key, not live): only the Short that is not booked yet is planned."""
        now = datetime.datetime.now(datetime.timezone.utc)
        due = [(now + datetime.timedelta(days=d)).strftime('%Y-%m-%dT18:00:00.000Z') for d in range(0, 4)]
        with tempfile.TemporaryDirectory() as t:
            b = Path(t); (b / 'publish').mkdir(); (b / 'data' / 'shelfmade').mkdir(parents=True)
            items = [{'id': i, 'platform': 'youtube', 'title': i, 'text': i, 'url': 'u'} for i in ('booked', 'fresh')]
            (b / 'publish' / 'approved.json').write_text(json.dumps({'items': items}))
            (b / 'data/shelfmade/yt-api-state.json').write_text(json.dumps({'done': {'booked': {'due': due[1]}, **{'o%d' % n: {'due': d} for n, d in enumerate(due)}}}))
            out = []
            # 2026-12-21 about 10:20 PM CT: this test read the LIVE posting-slots.json. On Dec 20 that file got
            # "youtube_direct_only" and "new_style_only" for ShelfMade, so the planner (rightly) planned no YouTube row at
            # all and the test went red without any code being wrong. It now carries its own settings, so it tests the
            # Buffer path it was written for, whatever the live config says. The direct-only case has its own test below.
            cfg = dict(publisher.CFG, youtube_direct_only=False, new_style_only=False)
            with mock.patch.multiple(publisher, B=b, BRAND='shelfmade', SUF='', LIVE=False, TOKEN='', STATE=b / 'publish/state.json', CFG=cfg), \
                    mock.patch('builtins.print', lambda *a, **k: out.append(' '.join(map(str, a)))):
                publisher.main()
            rows = [l.split() for l in out if l.strip().startswith('youtube')]
            self.assertEqual([r[-1] for r in rows], ['fresh'])
            self.assertNotIn(rows[0][1][:10], [d[:10] for d in due])   # and not on a day that already has a direct booking

    def test_direct_only_brand_plans_no_youtube_through_buffer(self):
        """With "youtube_direct_only" (ShelfMade and Doodles since 2026-12-20) Buffer plans no YouTube post at all."""
        with tempfile.TemporaryDirectory() as t:
            b = Path(t); (b / 'publish').mkdir(); (b / 'data' / 'shelfmade').mkdir(parents=True)
            items = [{'id': i, 'platform': 'youtube', 'title': i, 'text': i, 'url': 'u'} for i in ('booked', 'fresh')]
            (b / 'publish' / 'approved.json').write_text(json.dumps({'items': items}))
            (b / 'data/shelfmade/yt-api-state.json').write_text(json.dumps({'done': {'booked': {'due': '2026-12-19T18:00:00.000Z'}}}))
            out = []
            cfg = dict(publisher.CFG, youtube_direct_only=True)
            with mock.patch.multiple(publisher, B=b, BRAND='shelfmade', SUF='', LIVE=False, TOKEN='', STATE=b / 'publish/state.json', CFG=cfg), \
                    mock.patch('builtins.print', lambda *a, **k: out.append(' '.join(map(str, a)))):
                publisher.main()
            self.assertEqual([l for l in out if l.strip().startswith('youtube')], [])
            self.assertTrue(any('booked by tools/yt_direct.py, not Buffer: 1 left' in l for l in out), out)

    def test_direct_poster_skips_times_buffer_holds(self):
        spec = importlib.util.spec_from_file_location('yt_direct', ROOT / 'tools' / 'yt_direct.py')
        m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
        now = datetime.datetime(2026, 12, 18, 12, tzinfo=datetime.timezone.utc)
        first = m.free_slots({}, now, 1)
        with tempfile.TemporaryDirectory() as t:
            s = Path(t) / 's.json'; m.BUFFER_STATE = Path(t) / 'none.json'
            first = m.free_slots({}, now, 1)[0]
            s.write_text(json.dumps({'done': {'gh9-ml-youtube': {'due': first}, 'gh9-ml-tiktok': {'due': 'z'}}})); m.BUFFER_STATE = s
            self.assertNotIn(first, m.free_slots({}, now, 3))


if __name__ == '__main__':
    unittest.main()
