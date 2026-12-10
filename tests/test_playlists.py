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


if __name__ == '__main__':
    unittest.main()
