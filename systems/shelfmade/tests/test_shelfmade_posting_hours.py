import sys, datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'stations' / 'learn'))
import posting_hours as ph

NOW = datetime.datetime(2026, 12, 20, tzinfo=datetime.timezone.utc)


def vid(day, hour_utc, views):
    return {'published': '2026-11-%02dT%02d:00:00Z' % (day, hour_utc), 'views': views}


def test_keep_when_no_hour_clearly_better():
    vids = [vid(d, 18, 20) for d in range(1, 11)] + [vid(d, 3, 18) for d in range(1, 11)]   # 12:00 and 21:00 CT
    t = ph.hours(vids, NOW)
    assert [s['say'] for s in ph.verdict(t, ['12:00', '21:00'])] == ['keep', 'keep']


def test_names_a_clearly_stronger_hour():
    vids = [vid(d, 18, 10) for d in range(1, 11)] + [vid(d, 1, 40) for d in range(1, 11)]   # noon 10, 7 PM CT 40
    v = ph.verdict(ph.hours(vids, NOW), ['12:00'])[0]
    assert v['say'].startswith('weaker than 19:00')
