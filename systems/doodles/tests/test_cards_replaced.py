"""A replaced booking keeps its slot: the old upload's parked record must not mark the post parked (2026-12-23)."""
import json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cards as C


def make(done, parked):
    d = Path(tempfile.mkdtemp())
    (d / 'publish').mkdir(); (d / 'data/doodles').mkdir(parents=True)
    (d / 'publish/approved-doodles.json').write_text(json.dumps({'items': [{'id': 'gh1-dd-youtube', 'platform': 'youtube', 'title': 'T', 'url': 'u'}]}))
    (d / 'data/doodles/yt-api-state.json').write_text(json.dumps({'done': done, 'parked': parked}))
    return C.build(d, now='2026-01-01T00:00:00')['gh1']['publish']['youtube']


class T(unittest.TestCase):
    def test_replaced_booking_is_still_booked(self):
        y = make({'gh1-dd-youtube': {'video': 'NEW', 'due': '2026-02-01T03:00:00.000Z'}}, {'gh1-dd-youtube@OLD': {'video': 'OLD', 'why': 'replaced'}})
        self.assertEqual(y['state'], 'booked')

    def test_parked_post_with_nothing_booked_is_parked(self):
        y = make({}, {'gh1-dd-youtube@OLD': {'video': 'OLD', 'why': 'taken off'}})
        self.assertEqual(y['state'], 'parked')

    def test_the_booked_video_itself_parked_is_parked(self):
        y = make({'gh1-dd-youtube': {'video': 'OLD', 'due': '2026-02-01T03:00:00.000Z'}}, {'gh1-dd-youtube@OLD': {'video': 'OLD', 'why': 'taken off'}})
        self.assertEqual(y['state'], 'parked')


if __name__ == '__main__':
    unittest.main()
