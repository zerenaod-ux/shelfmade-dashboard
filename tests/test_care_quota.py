import sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'tools'))
import care


class QuotaWait(unittest.TestCase):
    """2026-12-21: playlists run 50915721310 failed on a used-up YouTube quota; care re-ran it and the doctor opened card 744."""

    def test_quota_logs_are_recognised(self):
        self.assertTrue(care.quota_failure('"reason": "quotaExceeded"'))
        self.assertTrue(care.quota_failure('The request cannot be completed because you have exceeded your quota.'))
        self.assertTrue(care.quota_failure('QUOTA WAIT doodles: channels -> HTTP 403'))

    def test_other_failures_are_not(self):
        for t in ('', None, 'Traceback: KeyError', 'HTTP 403 forbidden', 'The request cannot be comp'):
            self.assertFalse(care.quota_failure(t))

    def test_quota_failure_gets_no_rerun_and_no_doctor(self):
        import datetime
        now = datetime.datetime.now(care.UTC)
        run = {'id': 1, 'name': 'playlists', 'status': 'completed', 'conclusion': 'failure', 'event': 'schedule',
               'updated_at': now.isoformat(), 'created_at': now.isoformat(), 'run_attempt': 1, 'workflow_id': 9}
        calls = []
        real = (care.api, care.sh, care.failed_log)
        care.api = lambda path: {'workflow_runs': [run]} if path.startswith('actions/runs?') else {}
        care.sh = lambda *a, **k: (calls.append(a), (0, ''))[1]
        care.failed_log = lambda rid: '"reason": "quotaExceeded"'
        try:
            s = {'cancelled': {}, 'reran': {}, 'doctored': {}, 'booked': {}}; acts = []
            care.stuck_and_failed(s, acts, now, set())
            self.assertEqual([a['kind'] for a in acts], ['quota-wait'])
            self.assertEqual(calls, [])
            acts2 = []
            care.stuck_and_failed(s, acts2, now, set())
            self.assertEqual(acts2, [])
            care.failed_log = lambda rid: 'Traceback'
            s2 = {'cancelled': {}, 'reran': {}, 'doctored': {}, 'booked': {}}; acts3 = []
            care.stuck_and_failed(s2, acts3, now, set())
            self.assertEqual([a['kind'] for a in acts3], ['rerun'])
        finally:
            care.api, care.sh, care.failed_log = real


if __name__ == '__main__':
    unittest.main()
