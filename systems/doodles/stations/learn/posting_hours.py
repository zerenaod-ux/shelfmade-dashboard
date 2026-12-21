"""POSTING HOURS for Doodles (studio idea C3, 2026-12-20 11:15 PM CT): which Chicago publish hour Doodles' own viewers reward.

Same method as systems/shelfmade/stations/learn/posting_hours.py (imported, unchanged): data/analytics/doodles.json, videos
at least 3 days old, median YouTube VIEWS per video by Chicago publish hour, compared with the YouTube slots tools/yt_direct.py
books for Doodles (12:00 and 21:00 CT). REPORT ONLY: it never moves a slot. A slot is "weaker" only when another hour has at
least 8 videos and a median at least 1.5 x the slot hour's. The verdict and its first-read numbers are in doodles/HANDBOOK.md.
  python systems/doodles/stations/learn/posting_hours.py [out.json]"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from systems.shelfmade.stations.learn.posting_hours import hours, verdict

SLOTS = ['12:00', '21:00']   # tools/yt_direct.py BRANDS['doodles']['slots']


def main(out=None):
    a = json.loads((ROOT / 'data' / 'analytics' / 'doodles.json').read_text())
    t = hours(a.get('videos', []))
    r = {'read_at': a.get('collected'), 'metric': 'median YouTube views per video by Chicago publish hour', 'hours': t, 'slots': verdict(t, SLOTS)}
    if out: Path(out).write_text(json.dumps(r, indent=1))
    print('DOODLES POSTING HOURS', json.dumps(r['hours']), json.dumps(r['slots']))
    return r


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else None)
