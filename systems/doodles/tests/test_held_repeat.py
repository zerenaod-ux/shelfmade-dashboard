"""2026-12-27: a video held by the repeat guard is not counted as on its way to a slot (cards.py state 'held')."""
import importlib.util, json, sys, tempfile, unittest
from pathlib import Path

D = Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location('dd_' + name, D / (name + '.py')); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


class HeldRepeat(unittest.TestCase):
    def root(self, held):
        r = Path(tempfile.mkdtemp()); (r / 'publish').mkdir(); (r / 'data' / 'doodles').mkdir(parents=True)
        (r / 'publish' / 'approved-doodles.json').write_text(json.dumps({'items': [
            {'id': 'gh1-dd-youtube', 'title': 'Why He Checked His Pocket Again'}, {'id': 'gh2-dd-youtube', 'title': 'Why The Kite Flew Away'}]}))
        (r / 'data' / 'doodles' / 'yt-api-state.json').write_text(json.dumps({'done': {}, 'held_repeat': held}))
        return r

    def test_held_is_not_waiting(self):
        cards = load('cards').build(self.root({'gh1-dd-youtube': {'why': 'same topic as gh0'}}))
        self.assertEqual(cards['gh1']['publish']['youtube']['state'], 'held')
        self.assertEqual(cards['gh1']['publish']['youtube']['why'], 'same topic as gh0')
        self.assertEqual(cards['gh2']['publish']['youtube']['state'], 'waiting')

    def test_let_go_is_waiting_again(self):
        cards = load('cards').build(self.root({}))
        self.assertEqual(cards['gh1']['publish']['youtube']['state'], 'waiting')


if __name__ == '__main__':
    unittest.main()
