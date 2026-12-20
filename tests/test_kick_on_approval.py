import datetime, json, unittest
from unittest import mock
import kick

class R:  # fake subprocess result
    def __init__(self, out): self.stdout = out

def fake(index_time, runs):
    def sh(*a):
        if 'api' in a: return R(json.dumps([{'commit': {'committer': {'date': index_time}}}]))
        return R(json.dumps(runs))
    return sh

class KickOnApproval(unittest.TestCase):
    now = datetime.datetime(2026, 12, 20, 20, 0, tzinfo=datetime.timezone.utc)
    def go(self, index_time, runs):
        with mock.patch.object(kick, 'sh', fake(index_time, runs)), mock.patch.object(kick, 'start') as st:
            kick.kick_on_approval(self.now); return st.called
    def test_approval_after_last_run_starts_booking(self):
        self.assertTrue(self.go('2026-12-20T19:50:00Z', [{'createdAt': '2026-12-20T18:00:00Z', 'status': 'completed'}]))
    def test_no_new_approval_no_start(self):
        self.assertFalse(self.go('2026-12-20T17:00:00Z', [{'createdAt': '2026-12-20T18:00:00Z', 'status': 'completed'}]))
    def test_running_booking_no_second_start(self):
        self.assertFalse(self.go('2026-12-20T19:50:00Z', [{'createdAt': '2026-12-20T19:55:00Z', 'status': 'in_progress'}]))

if __name__ == '__main__': unittest.main()
