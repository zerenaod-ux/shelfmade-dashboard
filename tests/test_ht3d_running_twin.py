"""2026-12-24: pocket_knife was fully rendered twice (runs 51480301819 and 51486148820, 38 minutes apart). The second
full render of a topic must stop while an older one is still running. No network, no real files."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'tools'))
import ht3d_gate as g

RUNS = [{'id': 1, 'display_title': 'ht3d-film-cpu pocket_knife', 'created_at': '2026-12-24T01:13:08Z'},
        {'id': 2, 'display_title': 'ht3d-film-cpu pocket_knife', 'created_at': '2026-12-24T01:51:23Z'},
        {'id': 3, 'display_title': 'ht3d-film-cpu thermos (look check)', 'created_at': '2026-12-24T01:00:00Z'},
        {'id': 4, 'display_title': 'ht3d-film-cpu thermos', 'created_at': '2026-12-24T02:00:00Z'}]


def test_second_run_sees_the_older_one():
    assert g.running_twin('pocket_knife', RUNS, me=2) == 1


def test_first_run_is_not_stopped_by_the_newer_one():
    assert g.running_twin('pocket_knife', RUNS, me=1) is None


def test_a_look_check_and_another_topic_do_not_count():
    assert g.running_twin('thermos', RUNS, me=4) is None
