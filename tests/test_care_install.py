import datetime, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'tools'))
import care

END = '\n##[error]Process completed with exit code 1.\n'


class InstallFailure(unittest.TestCase):
    """2026-12-22: a runner's apt install stalled twice (HT render part 7 in run 50961154453; ht-yt run 51013192036)."""

    def test_recognised(self):
        self.assertTrue(care.install_failure('apt try 3 failed or stalled\nAPT INSTALL FAILED' + END))
        self.assertTrue(care.install_failure('', ['Run sudo rm -f /var/lib/man-db/auto-update; for t in 1 2 3; do timeout 180 sudo apt-get update -qq']))

    def test_not_recognised(self):
        for text in ('', None, 'Traceback: KeyError' + END, 'apt try 1 failed or stalled\nffmpeg ok\nTraceback' + END,
                     'APT INSTALL FAILED\n' + 'x' * 900 + END):
            self.assertFalse(care.install_failure(text))
        # the install step was allowed to fail and another step broke: a real failure
        self.assertFalse(care.install_failure('Traceback' + END, ['Run python tools/yt_ht.py']))
        self.assertFalse(care.install_failure('', ['Run sudo apt-get install -y x', 'Run python build.py']))

    def _pass(self, run, log, steps, s):
        calls = []
        real = (care.api, care.sh, care.failed_log, care.failed_steps)
        care.api = lambda path: {'workflow_runs': [run]} if path.startswith('actions/runs?') else {}
        care.sh = lambda *a, **k: (calls.append(a), (0, ''))[1]
        care.failed_log = lambda rid: log
        care.failed_steps = lambda rid: steps
        try:
            acts = []
            care.stuck_and_failed(s, acts, datetime.datetime.now(care.UTC), set())
            return [a['kind'] for a in acts], calls
        finally:
            care.api, care.sh, care.failed_log, care.failed_steps = real

    def test_rerun_once_then_no_doctor_and_no_card(self):
        now = datetime.datetime.now(care.UTC).isoformat()
        run = {'id': 7, 'name': 'ht3d-film-cpu', 'status': 'completed', 'conclusion': 'failure', 'event': 'schedule',
               'updated_at': now, 'created_at': now, 'run_attempt': 1, 'workflow_id': 9}
        s = {'cancelled': {}, 'reran': {}, 'doctored': {}, 'booked': {}}
        kinds, calls = self._pass(run, 'APT INSTALL FAILED' + END, [], s)
        self.assertEqual(kinds, ['rerun'])
        self.assertEqual(calls[0][:3], ('gh', 'run', 'rerun'))
        run2 = dict(run, run_attempt=2)
        kinds, calls = self._pass(run2, 'APT INSTALL FAILED' + END, [], s)
        self.assertEqual(kinds, ['install-wait'])
        self.assertEqual(calls, [])                      # no doctor started, so no card
        kinds, calls = self._pass(run2, 'APT INSTALL FAILED' + END, [], s)
        self.assertEqual(kinds, [])                      # and it is not logged again

    def test_a_real_second_failure_still_gets_the_doctor(self):
        now = datetime.datetime.now(care.UTC).isoformat()
        run = {'id': 8, 'name': 'playlists', 'status': 'completed', 'conclusion': 'failure', 'event': 'schedule',
               'updated_at': now, 'created_at': now, 'run_attempt': 2, 'workflow_id': 9}
        s = {'cancelled': {}, 'reran': {'8': now}, 'doctored': {}, 'booked': {}}
        kinds, calls = self._pass(run, 'Traceback' + END, ['Run python playlists.py'], s)
        self.assertEqual(kinds, ['doctor'])

    def test_doctor_playbook_knows_it(self):
        import re
        src = (Path(__file__).resolve().parent.parent / 'doctor.py').read_text()
        self.assertIn('APT INSTALL FAILED', src)


if __name__ == '__main__':
    unittest.main()
