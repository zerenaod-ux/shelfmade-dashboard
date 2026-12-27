"""2026-12-26: the status line for a failed Doodles build (build_health.py). Offline, made-up run lists."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'stations' / 'build'))
import build_health as H

def run(i, concl, at, status='completed'): return {'id': i, 'status': status, 'conclusion': concl, 'created_at': at}
JOBS = {'jobs': [{'name': 'once', 'conclusion': 'success', 'steps': []},
                 {'name': 'make', 'conclusion': 'failure', 'steps': [{'name': 'Write today\'s story', 'conclusion': 'success'},
                  {'name': "Stills (Kaggle's free GPU first, then the second machine)", 'conclusion': 'failure'}, {'name': 'Render', 'conclusion': 'skipped'}]}]}


def test_no_line_when_the_newest_finished_build_passed():
    runs = {'workflow_runs': [run(3, 'success', '2026-12-27T08:00:00Z'), run(2, 'failure', '2026-12-27T05:00:00Z')]}
    assert H.line(runs) == '' and H.streak(runs) == (0, None)
    assert H.line({'workflow_runs': []}) == '' and H.line(None) == ''


def test_cancelled_skipped_and_running_builds_are_passed_over():
    runs = {'workflow_runs': [run(5, None, '2026-12-27T09:00:00Z', 'in_progress'), run(4, 'cancelled', '2026-12-27T08:30:00Z'),
                              run(3, 'skipped', '2026-12-27T08:10:00Z'), run(2, 'success', '2026-12-27T05:00:00Z'), run(1, 'failure', '2026-12-26T05:00:00Z')]}
    assert H.line(runs) == ''


def test_a_build_that_failed_on_both_machines_is_a_broken_line():
    runs = {'workflow_runs': [run(1, 'success', '2026-12-25T08:00:00Z'), run(7, 'failure', '2026-12-27T08:17:00Z'), run(6, 'failure', '2026-12-27T02:17:00Z')]}
    l = H.line(runs, JOBS)
    assert l.startswith('  BUILD BROKEN: the last 2 Doodles builds in a row failed; newest run 7 (12-27 08:17 UTC)')
    assert 'failed at step "Stills (' in l and 'NO MACHINE COULD DRAW THE PICTURES' in l
    assert 'BROKEN' in l                          # the word studio-private tools/status_now.py turns into a flag


def test_one_failed_build_other_step_and_time_limit():
    runs = {'workflow_runs': [run(9, 'failure', '2026-12-27T08:17:00Z')]}
    jobs = {'jobs': [{'name': 'make', 'conclusion': 'failure', 'steps': [{'name': 'Render', 'conclusion': 'failure'}]}]}
    l = H.line(runs, jobs)
    assert 'the last 1 Doodles build failed' in l and 'step "Render"' in l and 'NO MACHINE' not in l
    assert 'time limit' in H.line({'workflow_runs': [run(9, 'timed_out', '2026-12-27T08:17:00Z')]})
    assert H.line(runs).endswith('(12-27 08:17 UTC)')            # without the jobs list the line is still there


def test_failed_step():
    assert H.failed_step(JOBS).startswith('Stills (') and H.failed_step(None) == '' and H.failed_step({'jobs': [{'name': 'make', 'conclusion': 'failure'}]}) == 'job make'


def test_the_status_job_writes_the_line():
    wf = (Path(__file__).resolve().parents[3] / '.github/workflows/sys-doodles-status.yml').read_text()
    assert 'build_health.py last-failed' in wf and 'build_health.py line' in wf and '>> out/status.txt' in wf
