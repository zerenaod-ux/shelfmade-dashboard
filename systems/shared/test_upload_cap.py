import os, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from systems.shared import upload_cap as uc


class T(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(); uc.DIR = Path(self.d)

    def test_counts_to_cap(self):
        for _ in range(uc.CAP): uc.check('x'); uc.count('x')
        self.assertEqual(uc.left('x'), 0)
        with self.assertRaises(uc.CapReached): uc.check('x')

    def test_full_from_youtube(self):
        uc.full('y'); self.assertEqual(uc.left('y'), 0)
        with self.assertRaises(uc.CapReached): uc.check('y')

    def test_new_day_resets(self):
        (uc.DIR / 'z.json').write_text('{"day": "2000-01-01", "n": 9, "full": true}')
        self.assertEqual(uc.left('z'), uc.CAP)

    def test_cap_error_text(self):
        self.assertTrue(uc.is_cap_error(RuntimeError('HTTP 400 {"reason": "uploadLimitExceeded"}')))
        self.assertFalse(uc.is_cap_error(RuntimeError('HTTP 500')))


if __name__ == '__main__':
    unittest.main()
