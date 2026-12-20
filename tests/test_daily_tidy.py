"""Tests for tools/repeat_watch.py and tools/tidy_alerts.py. No network, nothing posted or closed."""
import datetime, json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import repeat_watch as rw, tidy_alerts as ta
NOW = datetime.datetime(2026, 12, 20, 20, tzinfo=datetime.timezone.utc)


def card(i, title, slot, state='booked', **k):
    return dict({'id': i, 'kind': 'short', 'title': title, 'publish': {'youtube': {'state': state, 'slot': slot}}}, **k)


class Repeats(unittest.TestCase):
    old = card('a', 'Why Old Scents Unlock Deep Memories 🌸', '2026-12-13T03:00:00Z', 'public')

    def test_synonym_repeat_found(self):
        r = rw.find([self.old, card('b', 'Why Old Smells Bring Back Childhood 🕯️', '2026-12-22T03:00:00Z')], NOW)
        self.assertEqual([(x['id'], x['earlier_id']) for x in r], [('b', 'a')])

    def test_one_shared_word_is_not_a_repeat(self):
        self.assertEqual(rw.find([self.old, card('b', 'Why Old Doors Creak', '2026-12-22T03:00:00Z')], NOW), [])

    def test_parked_posted_and_month_old_are_left_out(self):
        same = 'Why Old Scents Unlock Deep Memories'
        self.assertEqual(rw.find([self.old, card('b', same, '2026-12-22T03:00:00Z', 'parked')], NOW), [])
        self.assertEqual(rw.find([self.old, card('b', same, '2026-12-19T03:00:00Z', 'public')], NOW), [])
        self.assertEqual(rw.find([self.old, card('b', same, '2027-01-20T03:00:00Z')], NOW), [])

    def test_how_it_ticks_card_shape(self):
        c = {'id': 'h', 'kind': 'short', 'title': 'x', 'publish': {'youtube': {'booked': True, 'slot': '2026-12-22T03:00:00Z'}}}
        self.assertEqual(rw.youtube(c)[0], 'booked')
        c['publish']['youtube']['parked'] = True
        self.assertIsNone(rw.youtube(c)[0])

    def test_author_crowd(self):
        t = ['2026-12-18', '2026-12-19', '2026-12-22']
        cs = [card(str(i), 'Allen: Title %d' % i, d + 'T03:00:00Z') for i, d in enumerate(t)]
        self.assertEqual(rw.crowds(cs, NOW)[0]['count'], 3)
        self.assertEqual(rw.crowds(cs[:2], NOW), [])

    def test_missing_cards_are_not_called_clean(self):
        with tempfile.TemporaryDirectory() as d:
            r = rw.main(d, d + '/o.json', NOW)
        self.assertTrue(all(s['repeats'] is None for s in r['systems']))


def run(c, at): return {'conclusion': c, 'created_at': at}


class Tidy(unittest.TestCase):
    c = {'number': 1, 'title': 'Doctor: x', 'created_at': '2026-12-19T00:00:00Z'}

    def test_closes_only_after_a_later_pass(self):
        self.assertIn('Healthy', ta.doctor_reason(self.c, [run('success', '2026-12-20T00:00:00Z')], NOW))
        self.assertIsNone(ta.doctor_reason(self.c, [run('failure', '2026-12-20T00:00:00Z'), run('success', '2026-12-19T05:00:00Z')], NOW))
        self.assertIsNone(ta.doctor_reason(self.c, [run('success', '2026-12-18T00:00:00Z')], NOW))

    def test_idle_job(self):
        c = dict(self.c, created_at='2026-12-01T00:00:00Z')
        self.assertIn('not run for', ta.doctor_reason(c, [], NOW))
        self.assertIsNone(ta.doctor_reason(self.c, [], NOW))

    def test_newest_report_stays(self):
        cs = [{'number': n, 'title': t} for n, t in [(1, 'Weekly report 2026-12-01'), (3, 'Weekly report 2026-12-17'), (2, 'Monthly report 2026-12'), (4, 'Weekly report notes by a person')]]
        self.assertEqual([c['number'] for c, _ in ta.old_reports(cs)], [1])

    def test_people_and_pull_requests_are_never_touched(self):
        self.assertFalse(ta.is_ours({'user': {'login': 'someone'}}))
        self.assertFalse(ta.is_ours({'user': {'login': ta.BOT}, 'pull_request': {}}))


if __name__ == '__main__': unittest.main()
