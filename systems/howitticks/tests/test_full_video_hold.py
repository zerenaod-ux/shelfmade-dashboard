"""2026-12-21: a full video is HELD (never uploaded) unless it is in the Andrew voice and its title opening differs from
every full video already booked. Found on ce-long-20261220-1405 (approved in Bella, same title as the Dec 20 full video)."""
import datetime, json, os, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'tools')); sys.path.insert(0, str(ROOT))
import yt_ht as Y


class FullVideoHold(unittest.TestCase):
    def test_hold_rules(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / 'ce/data/scenes/review').mkdir(parents=True)
            (Path(d) / 'ce/data/scenes/review/index.json').write_text(json.dumps({'items': [{'tag': t, 'folder': 'saved'} for t in ('ce-long-a', 'ce-long-b', 'ce-long-c')]}))
            (Path(d) / 'ce/data/scenes/videos.json').write_text(json.dumps([
                {'tag': 'ce-long-a', 'video': 'x', 'title': 'How a Fan Works', 'voice': 'bella'},
                {'tag': 'ce-long-b', 'video': 'x', 'title': 'How 5 Everyday Machines Really Work', 'voice': 'andrew'},
                {'tag': 'ce-long-c', 'video': 'x', 'title': 'How a Toilet and a Watch Really Work', 'voice': 'andrew'}]))
            up = []; old = (Y.upload, Y.set_thumbnail, Y.STATE, Y.LONG_AHEAD, os.getcwd())
            Y.upload = lambda a, v, t, due, desc: (up.append(t), {'id': 'n'})[1]; Y.set_thumbnail = lambda *a: None
            Y.STATE = Path(d) / 'state.json'; Y.LONG_AHEAD = 5; os.chdir(d)
            try:
                st = {'done': {'ce-long-old': {'title': 'How 5 Everyday Machines Really Work \u2699\ufe0f', 'due': '2026-12-20T16:00:00.000Z'}}}
                Y.schedule_long(None, st, datetime.datetime(2026, 12, 21, 6, tzinfo=datetime.timezone.utc))
            finally:
                Y.upload, Y.set_thumbnail, Y.STATE, Y.LONG_AHEAD, cwd = old; os.chdir(cwd)
            self.assertEqual(up, ['How a Toilet and a Watch Really Work'])


if __name__ == '__main__':
    unittest.main()
