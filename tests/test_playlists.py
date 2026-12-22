import unittest

import playlists


class DurationTests(unittest.TestCase):
    def test_normal_lengths(self):
        self.assertEqual(playlists.secs('PT59S'), 59)
        self.assertEqual(playlists.secs('PT3M'), 180)
        self.assertEqual(playlists.secs('PT1H2M3S'), 3723)

    def test_day_length(self):
        self.assertEqual(playlists.secs('P1DT1S'), 86401)

    def test_no_length_yet_is_none_not_a_crash(self):
        for d in ('P0D', '', None, 'garbage'):
            self.assertIsNone(playlists.secs(d))


class QuotaTests(unittest.TestCase):
    """2026-12-21: run 50915721310 failed on all three channels with HTTP 403 and the reason was cut off."""
    BODY = '{"error": {"code": 403, "message": "The request cannot be completed because you have exceeded your <a href=\\"/youtube/v3/getting-started#quota\\">quota</a>.", "errors": [{"message": "x", "domain": "youtube.quota", "reason": "quotaExceeded"}]}}'

    def test_reason_is_read_in_full(self):
        why, msg = playlists.reason(self.BODY)
        self.assertEqual(why, 'quotaExceeded')
        self.assertEqual(msg, 'The request cannot be completed because you have exceeded your quota.')

    def test_other_bodies_do_not_crash(self):
        for raw in ('', 'not json', '[]', '{"error": "x"}', '{"error": {"errors": []}}'):
            self.assertEqual(playlists.reason(raw)[0], '')

    def test_forbidden_is_not_a_quota_wait(self):
        why, _ = playlists.reason('{"error": {"code": 403, "message": "Forbidden", "errors": [{"reason": "forbidden"}]}}')
        self.assertNotIn(why, playlists.QUOTA_REASONS)

    def test_quota_raises_quota_out_and_other_403_raises_runtime(self):
        import io, urllib.error
        real = playlists.urllib.request.urlopen

        def fake(body):
            def f(req, timeout=0):
                raise urllib.error.HTTPError('u', 403, 'Forbidden', {}, io.BytesIO(body.encode()))
            return f
        try:
            playlists.urllib.request.urlopen = fake(self.BODY)
            with self.assertRaises(playlists.QuotaOut):
                playlists.call('t', 'channels?part=snippet&mine=true')
            playlists.urllib.request.urlopen = fake('{"error": {"code": 403, "message": "Forbidden", "errors": [{"reason": "forbidden"}]}}')
            with self.assertRaises(RuntimeError) as c:
                playlists.call('t', 'channels?part=snippet&mine=true')
            self.assertIn('forbidden', str(c.exception))
        finally:
            playlists.urllib.request.urlopen = real


if __name__ == '__main__':
    unittest.main()
