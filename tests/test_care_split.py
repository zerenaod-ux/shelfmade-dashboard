"""2026-12-22: care's whole-run stuck rule and split jobs. Replays ht3d-film-cpu run 50961154453 (Dec 22) with its real
job times: a slow, healthy render that reached 282 min against a whole-run limit of 316 min."""
import datetime, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'tools'))
import care

D = '2026-12-22T'
# the 12 parts of attempt 1, as GitHub recorded them (start, end); part 7 failed in its apt install, part 9 was the slow one
PARTS = {0: ('03:28:29', '05:13:50'), 1: ('03:28:29', '04:51:55'), 2: ('03:28:30', '05:39:16'), 3: ('03:28:31', '06:36:00'),
         4: ('03:28:28', '06:02:37'), 5: ('03:28:29', '05:23:00'), 6: ('03:28:29', '06:01:07'), 7: ('03:28:29', '03:42:16'),
         8: ('03:28:33', '06:30:35'), 9: ('03:28:30', '07:55:28'), 10: ('03:28:32', '06:10:03'), 11: ('03:28:29', '05:15:20')}
HISTORY = {'render': [51, 96, 120, 169], 'join': [6, 9], 'voice': [3]}   # parts of the last 5 good runs: 51 to 169 min
WF_LIMIT = 210 * 1.5   # longest of the last 10 good runs was 210 min


def at(hms):
    return datetime.datetime.fromisoformat(D + hms + '+00:00')


def jobs(now):
    out = [{'name': 'voice', 'status': 'completed', 'conclusion': 'success', 'started_at': D + '03:13:56Z', 'completed_at': D + '03:16:43Z'}]
    for n, (a, b) in PARTS.items():
        done = at(b) <= now
        out.append({'name': 'render (%d)' % n, 'status': 'completed' if done else 'in_progress',
                    'conclusion': ('failure' if n == 7 else 'success') if done else None,
                    'started_at': D + a + 'Z', 'completed_at': D + b + 'Z' if done else None})
    return out


class Pure(unittest.TestCase):
    def test_base_name(self):
        self.assertEqual(care.base_name('render (9)'), ('render', True))
        self.assertEqual(care.base_name('upload'), ('upload', False))
        self.assertEqual(care.base_name(None), ('', False))

    def test_dec22_part9_is_slow_not_stuck(self):
        for hms in ('06:40:00', '07:30:00', '07:52:00'):   # part 9 alone, at 191, 241 and 263 min
            self.assertEqual(care.slow_job(jobs(at(hms)), HISTORY, at(hms)), (True, None))

    def test_a_part_past_twice_the_longest_is_stuck(self):
        now = at('09:10:00')   # 341 min, limit 2 x 169 = 338
        j = [x for x in jobs(at('07:00:00'))]
        split, why = care.slow_job(j, HISTORY, now)
        self.assertTrue(split); self.assertIn('render (9)', why); self.assertIn('338', why)

    def test_a_hung_join_is_stuck(self):
        j = jobs(at('08:00:00')) + [{'name': 'join', 'status': 'in_progress', 'started_at': D + '08:00:00Z'}]
        self.assertEqual(care.slow_job(j, HISTORY, at('08:30:00')), (True, None))   # 30 min: under the 45 min floor
        self.assertIn('join', care.slow_job(j, HISTORY, at('08:50:00'))[1])        # 50 min, limit max(45, 2 x 9)

    def test_no_history_gets_six_hours(self):
        j = [{'name': 'render (0)', 'status': 'in_progress', 'started_at': D + '03:00:00Z'}]
        self.assertEqual(care.slow_job(j, {}, at('08:30:00')), (True, None))
        self.assertIsNotNone(care.slow_job(j, {}, at('09:01:00'))[1])

    def test_a_run_with_no_split_is_not_ours(self):
        j = [{'name': 'upload', 'status': 'in_progress', 'started_at': D + '03:00:00Z'}]
        self.assertEqual(care.slow_job(j, HISTORY, at('09:00:00')), (False, None))


class Pass(unittest.TestCase):
    """One care pass over the run, with the GitHub calls replaced."""

    def _pass(self, now, run_jobs, name='ht3d-film-cpu', started='03:13:48'):
        run = {'id': 50961154453, 'name': name, 'status': 'in_progress', 'workflow_id': 7, 'event': 'workflow_dispatch',
               'triggering_actor': {'login': 'github-actions[bot]'}, 'run_started_at': D + started + 'Z', 'created_at': D + started + 'Z'}
        calls, real = [], (care.api, care.sh, care.normal_minutes, care.job_history)

        def api(path):
            if path.startswith('actions/runs?'): return {'workflow_runs': [run]}
            if path.endswith('/jobs?per_page=100'): return {'jobs': run_jobs}
            return {}
        care.api, care.sh = api, lambda *a, **k: (calls.append(a), (0, ''))[1]
        care.normal_minutes, care.job_history = lambda wf: 210, lambda wf: HISTORY
        try:
            s = {k: {} for k in ('cancelled', 'reran', 'doctored', 'booked', 'slow')}; acts = []
            care.stuck_and_failed(s, acts, now, set())
            return [a['kind'] for a in acts], calls, s
        finally:
            care.api, care.sh, care.normal_minutes, care.job_history = real

    def test_dec22_as_it_happened_nothing_is_cancelled(self):
        kinds, calls, _ = self._pass(at('07:52:00'), jobs(at('07:52:00')))   # 278 min, under 316: the old rule kept it too
        self.assertEqual((kinds, calls), ([], []))

    def test_same_film_40_minutes_slower_is_left_alone(self):
        now = at('08:35:00')   # 321 min: past the whole-run limit; part 9 at 306 min, under its 338
        kinds, calls, s = self._pass(now, jobs(at('07:00:00')))
        self.assertEqual(kinds, ['slow-not-stuck']); self.assertEqual(calls, [])
        self.assertIn('50961154453', s['slow'])

    def test_a_real_stall_is_cancelled(self):
        now = at('09:15:00')   # part 9 at 346 min, past 338
        kinds, calls, s = self._pass(now, jobs(at('07:00:00')))
        self.assertEqual(kinds, ['stuck']); self.assertEqual(calls[0][:3], ('gh', 'run', 'cancel'))
        self.assertIn('50961154453', s['cancelled'])

    def test_a_posting_run_keeps_the_old_rule_exactly(self):
        j = [{'name': 'upload', 'status': 'in_progress', 'started_at': D + '03:14:00Z'}]
        self.assertEqual(self._pass(at('08:25:00'), j, name='ht-yt')[0], [])          # 311 min, under 315
        kinds, calls, _ = self._pass(at('08:35:00'), j, name='ht-yt')                 # 321 min: cancelled as before
        self.assertEqual(kinds, ['stuck']); self.assertEqual(calls[0][:3], ('gh', 'run', 'cancel'))

    def test_the_rerun_after_a_stuck_cancel_keeps_finished_parts(self):
        calls, real = [], (care.api, care.sh)
        care.api = lambda path: {'status': 'completed'} if path == 'actions/runs/50961154453' else {}
        care.sh = lambda *a, **k: (calls.append(a), (0, ''))[1]
        try:
            s = {k: {} for k in ('cancelled', 'reran', 'doctored', 'booked', 'slow')}
            s['cancelled']['50961154453'] = {'wf': 'ht3d-film-cpu', 'at': D + '09:15:00+00:00', 'rerun': False}
            care.stuck_and_failed(s, [], at('09:35:00'), set())
        finally:
            care.api, care.sh = real
        self.assertEqual(calls[0][:5], ('gh', 'run', 'rerun', '50961154453', '--failed'))


if __name__ == '__main__':
    unittest.main()
