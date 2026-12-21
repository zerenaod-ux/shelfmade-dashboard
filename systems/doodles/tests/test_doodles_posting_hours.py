"""C3 for Doodles (2026-12-20): the report reads Doodles' own analytics and judges both YouTube slots."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from systems.doodles.stations.learn import posting_hours as P


def test_report_covers_both_slots():
    r = P.main()
    assert [s['slot'] for s in r['slots']] == ['12:00', '21:00']
    assert r['metric'].startswith('median YouTube views')
