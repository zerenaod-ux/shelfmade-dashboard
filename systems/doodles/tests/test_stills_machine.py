"""Which machine draws the stills (2026-12-26): Kaggle first, the runner's CPU second, in the same run. All offline:
Kaggle is a scripted stand-in, the clock is a counter, nothing is drawn and nothing outside tmp_path is written."""
import json, sys
from pathlib import Path
# no 'import pytest' here: sys-doodles-status loads this folder with unittest, on a runner without pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'stations' / 'build' / 'storybook'))
import stills_machine as M

QUOTA = ("resource  used   remaining  total   refreshAt\n--------  -----  ---------  ------  -----\n"
         "GPU       5.50h  24.50h     30.00h  2027-01-02T00:00:00+00:00\nTPU       0.00h  20.00h     20.00h  2027-01-02T00:00:00+00:00\n")
PUSHED = 'Kernel version 63 successfully pushed.  Please check progress at https://www.kaggle.com/code/x/y'
FULL = 'Kernel push error: Maximum batch GPU session count of 2 reached.'
ST = 'x/y has status "kernelworkerstatus.%s"'


class Clock:
    def __init__(self): self.t = 1000.0
    def now(self): return self.t
    def sleep(self, s): self.t += s


class Kaggle:
    """Scripted Kaggle: statuses are given one per poll; the last one repeats. Records every call."""
    def __init__(self, statuses, quota=QUOTA, pushes=(PUSHED,), pngs=('master_0.png', 'a01_0.png'), delete_rc=0):
        self.statuses, self.quota, self.pushes, self.pngs, self.delete_rc = list(statuses), quota, list(pushes), pngs, delete_rc
        self.calls = []
    def __call__(self, *a, timeout=180):
        self.calls.append(a)
        if a[0] == 'quota': return (0, self.quota) if self.quota else (1, 'unknown command')
        if a[:2] == ('kernels', 'push'):
            out = self.pushes.pop(0) if len(self.pushes) > 1 else self.pushes[0]
            return (1 if 'error' in out else 0), out
        if a[:2] == ('kernels', 'status'):
            s = self.statuses.pop(0) if len(self.statuses) > 1 else self.statuses[0]
            return 0, ST % s
        if a[:2] == ('kernels', 'delete'): return self.delete_rc, 'deleted' if self.delete_rc == 0 else 'no'
        if a[:2] == ('kernels', 'output'):
            d = Path(a[a.index('-p') + 1]) / 'out'; d.mkdir(parents=True, exist_ok=True)
            for p in self.pngs: (d / p).write_bytes(b'png')
            return 0, 'ok'
        raise AssertionError(a)
    def did(self, *head): return [c for c in self.calls if c[:len(head)] == head]


def draw(k, tmp_path, n=22, wait_min=30, reserve=1.0):
    c = Clock()
    ok, why = M.kaggle_draw('sb/x.json', str(tmp_path / 'out'), 'x/y', n, wait_min, reserve, _kaggle=k, _sleep=c.sleep, _now=c.now)
    return ok, why, c


def stops(fn, *a):
    try: fn(*a)
    except SystemExit: return True
    return False


def setup(monkeypatch, tmp_path):
    """A stand-in cutout folder and machine record, so no test reads or writes the real ones."""
    cut = tmp_path / 'cutout'; (cut / 'sb').mkdir(parents=True)
    (cut / 'stills_kernel.py').write_text("import x\nJOBS = 'stills_jobs.json'   # note\n")
    (cut / 'sb' / 'x.json').write_text(json.dumps({'prefix': {}, 'jobs': [{'name': 'master'}, {'name': 'a01', 'seeds': 3}]}))
    monkeypatch.setattr(M, 'CUTOUT', cut)
    monkeypatch.setenv('DOODLES_MACHINE_FILE', str(tmp_path / 'work' / 'STILLS_MACHINE.txt'))
    monkeypatch.delenv('DOODLES_STILLS_MACHINE', raising=False); monkeypatch.delenv('DOODLES_STILLS_ROLE', raising=False)


# ---- the numbers and the small parts

def test_pictures_counts_seeds():
    assert M.pictures([{'name': 'master'}, {'name': 'a', 'seeds': 3}, {'name': 'b', 'seeds': 2}]) == 6


def test_run_limit_is_twice_the_measured_time():
    assert M.run_limit_min(22) == 59          # measured 25 to 28 minutes for 22 pictures on 2026-12-25
    assert M.run_limit_min(100) == 215


def test_state():
    for text, want in [
            ('x has status "kernelworkerstatus.queued"', 'queued'), ('x has status "KernelWorkerStatus.RUNNING"', 'running'),
            ('x has status "KernelWorkerStatus.COMPLETE"', 'complete'), ('x has status "kernelworkerstatus.error"', 'failed'),
            ('x has status "kernelworkerstatus.cancelacknowledged"', 'failed'), ('502 Bad Gateway', 'unknown'), ('', 'unknown')]:
        assert M.state(text) == want, text


def test_verdict():
    W, R = 30 * 60, 59 * 60
    assert M.verdict('queued', 29 * 60, 0, W, R) == 'wait'
    assert M.verdict('queued', 30 * 60 + 1, 0, W, R) == 'queue-timeout'
    assert M.verdict('unknown', 30 * 60 + 1, 0, W, R) == 'queue-timeout'      # a status that never answers is not waited on for ever
    assert M.verdict('running', 0, 58 * 60, W, R) == 'wait'
    assert M.verdict('running', 0, 59 * 60 + 1, W, R) == 'run-timeout'
    assert M.verdict('complete', 99999, 99999, W, R) == 'done'
    assert M.verdict('failed', 0, 0, W, R) == 'failed'


def test_parse_quota_reads_the_gpu_row():
    assert M.parse_quota(QUOTA) == {'used': 5.5, 'remaining': 24.5, 'total': 30.0}
    assert M.parse_quota('GPU,5.50h,24.50h,30.00h,2027') == {'used': 5.5, 'remaining': 24.5, 'total': 30.0}
    assert M.parse_quota('No quota information available') is None and M.parse_quota('') is None


def test_allowance():
    assert M.allowance_ok(None, 22, 1.0)                                        # unknown = try Kaggle
    assert M.allowance_ok({'used': 5.5, 'remaining': 24.5, 'total': 30}, 22, 1.0)
    assert not M.allowance_ok({'used': 29.2, 'remaining': 0.8, 'total': 30}, 22, 1.0)
    assert not M.allowance_ok({'used': 28.6, 'remaining': 1.4, 'total': 30}, 22, 1.0)   # 22 pictures need about half an hour


def test_push_refused():
    assert not M.push_refused(0, PUSHED)
    assert M.push_refused(1, FULL) and M.push_refused(0, FULL) and M.slots_full(FULL)
    assert M.push_refused(0, '') and not M.slots_full('some other error')


def test_kernel_source_points_at_the_jobs_file():
    assert "JOBS = 'sb/x.json'   # note" in M.kernel_source("JOBS = 'stills_jobs.json'   # note\n", 'sb/x.json')
    assert stops(M.kernel_source, 'nothing here', 'sb/x.json')


def test_metadata_is_what_the_old_script_sent():
    m = M.metadata('minddoodles/doodles-storybook')
    assert m['id'] == 'minddoodles/doodles-storybook' and m['title'] == 'doodles-storybook' and m['code_file'] == 'stills_kernel.py'
    assert m['enable_gpu'] is True and m['enable_internet'] is True and m['is_private'] is True and m['kernel_type'] == 'script'


def test_choose():
    assert M.choose('', 'cpu') == ['kaggle', 'cpu'] and M.choose(None, 'cpu') == ['kaggle', 'cpu'] and M.choose('auto', 'cpu') == ['kaggle', 'cpu']
    assert M.choose('auto', 'off') == ['kaggle']
    assert M.choose('auto', 'farm') == ['kaggle', 'cpu'] and M.choose('', 'farm') == ['kaggle', 'cpu']   # farm = the live second machine
    assert M.choose('cpu', 'cpu') == ['cpu'] and M.choose('kaggle', 'cpu') == ['kaggle'] and M.choose('old', 'cpu') == ['old']
    assert stops(M.choose, 'modal', 'cpu')


def test_safe():
    assert M.safe('sb/20261226-c51d.json', 'minddoodles/doodles-storybook') and M.safe('sb/fix/x/jobs.json', 'a/b')
    assert not M.safe('sb/x.json; rm -rf', 'a/b') and not M.safe('../x.json', 'a/b') and not M.safe('sb/x.json', 'a/b$(id)')


def test_rules_file_carries_the_numbers():
    r = M.rules()
    assert r['stills_kaggle_wait_min'] > 0 and r['stills_second_machine'] in ('farm', 'cpu', 'off') and r['stills_kaggle_reserve_hours'] >= 0


# ---- the Kaggle wait, with a scripted Kaggle and a counted clock

def test_normal_day_draws_on_kaggle(tmp_path, monkeypatch):
    setup(monkeypatch, tmp_path)
    k = Kaggle(['queued', 'queued'] + ['running'] * 30 + ['complete'])
    ok, why, c = draw(k, tmp_path)
    assert ok and why == '' and sorted(p.name for p in (tmp_path / 'out').iterdir()) == ['a01_0.png', 'master_0.png']
    assert not k.did('kernels', 'delete')                 # a finished session is not cancelled
    assert 'sb/x.json' in next(Path(a[3]) for a in k.calls if a[:2] == ('kernels', 'push')).joinpath('stills_kernel.py').read_text()


def test_queue_over_the_limit_is_cancelled_and_reported(tmp_path, monkeypatch):
    setup(monkeypatch, tmp_path)
    """2026-12-26, six builds: 119 polls 'queued', then 'queued too long' and the session stayed alive on Kaggle."""
    k = Kaggle(['queued'])
    ok, why, c = draw(k, tmp_path, wait_min=30)
    assert not ok and 'no graphics card after 30 minutes' in why
    assert len(k.did('kernels', 'delete')) == 1           # the session is ended, not left behind
    assert 30 * 60 < c.t - 1000 <= 30 * 60 + 2 * M.POLL_S  # gave up at the limit, not at 90 minutes
    assert not (tmp_path / 'out').exists()


def test_slow_queue_inside_the_limit_still_uses_kaggle(tmp_path, monkeypatch):
    setup(monkeypatch, tmp_path)
    k = Kaggle(['queued'] * 35 + ['running'] * 5 + ['complete'])   # 26 minutes queued
    ok, why, c = draw(k, tmp_path, wait_min=30)
    assert ok and not k.did('kernels', 'delete')


def test_queue_time_does_not_count_against_the_running_limit(tmp_path, monkeypatch):
    setup(monkeypatch, tmp_path)
    k = Kaggle(['queued'] * 39 + ['running'] * 70 + ['complete'])  # 29 min queued, then 52 min drawing: both inside their limits
    ok, why, c = draw(k, tmp_path, n=22, wait_min=30)
    assert ok


def test_hung_session_is_cancelled(tmp_path, monkeypatch):
    setup(monkeypatch, tmp_path)
    k = Kaggle(['queued', 'running'])
    ok, why, c = draw(k, tmp_path, n=22)
    assert not ok and 'ran over 59 minutes' in why and len(k.did('kernels', 'delete')) == 1


def test_status_that_never_answers_is_not_waited_on_for_ever(tmp_path, monkeypatch):
    setup(monkeypatch, tmp_path)
    k = Kaggle(['weird'])
    ok, why, c = draw(k, tmp_path, wait_min=30)
    assert not ok and len(k.did('kernels', 'delete')) == 1


def test_kernel_error_is_a_failure_without_a_cancel(tmp_path, monkeypatch):
    setup(monkeypatch, tmp_path)
    k = Kaggle(['queued', 'running', 'error'])
    ok, why, c = draw(k, tmp_path)
    assert not ok and 'ended in an error' in why and not k.did('kernels', 'delete')


def test_full_session_places_are_freed_and_the_push_is_tried_once_more(tmp_path, monkeypatch):
    setup(monkeypatch, tmp_path)
    """2026-12-26 17:02, 17:06 and 20:44 UTC: 'Maximum batch GPU session count of 2 reached', the build died in 2 seconds."""
    k = Kaggle(['running', 'complete'], pushes=[FULL, PUSHED])
    ok, why, c = draw(k, tmp_path)
    assert ok and len(k.did('kernels', 'delete')) == 1 and len(k.did('kernels', 'push')) == 2


def test_push_refused_twice_goes_to_the_caller(tmp_path, monkeypatch):
    setup(monkeypatch, tmp_path)
    k = Kaggle(['running'], pushes=[FULL, FULL])
    ok, why, c = draw(k, tmp_path)
    assert not ok and 'refused the push' in why and len(k.did('kernels', 'push')) == 2 and not k.did('kernels', 'status')


def test_low_allowance_skips_kaggle_without_a_push(tmp_path, monkeypatch):
    setup(monkeypatch, tmp_path)
    k = Kaggle(['running'], quota=QUOTA.replace('24.50h', '0.90h'))
    ok, why, c = draw(k, tmp_path)
    assert not ok and 'allowance too low' in why and not k.did('kernels', 'push')


def test_unreadable_allowance_still_tries_kaggle(tmp_path, monkeypatch):
    setup(monkeypatch, tmp_path)
    k = Kaggle(['running', 'complete'], quota=None)
    ok, why, c = draw(k, tmp_path)
    assert ok


def test_finished_without_pictures_is_a_failure(tmp_path, monkeypatch):
    setup(monkeypatch, tmp_path)
    k = Kaggle(['running', 'complete'], pngs=())
    ok, why, c = draw(k, tmp_path)
    assert not ok and 'no pictures' in why


def test_cancel_reports_when_it_is_not_confirmed(capsys):
    k = Kaggle(['queued'], delete_rc=1)
    assert M.cancel('x/y', 'queue-timeout', k) is False and 'NOT confirmed' in capsys.readouterr().out
    assert len(k.did('kernels', 'delete')) == 2           # with -y first, then the older form


def test_kaggle_command_never_raises():
    def boom(*a, **k): raise OSError('no kaggle here')
    rc, out = M.kaggle('quota', _run=boom)
    assert rc == 99 and 'did not answer' in out


# ---- the chooser: Kaggle first, then the second machine, in the same run

ARGS = ['sb/x.json', 'OUT', 'x/y', '90']
KD = []    # (role, remake budget) of every Kaggle call the chooser made


def run_main(tmp_path, kaggle_result, cpu_result=None, env=None, monkeypatch=None):
    seen = []
    def kd(jobs_path, out, slug, n, wait_min, reserve, role='stills', remake_budget_min=0):
        seen.append(('kaggle', n, wait_min)); KD.append((role, remake_budget_min)); return kaggle_result
    def cd(J, out, role): seen.append(('cpu', len(J['jobs']), role)); return cpu_result
    rc = M.main([ARGS[0], str(tmp_path / 'OUT'), ARGS[2], ARGS[3]], _kaggle_draw=kd, _cpu_draw=cd)
    rec = tmp_path / 'work' / 'STILLS_MACHINE.txt'
    return rc, seen, (rec.read_text() if rec.exists() else '')


def test_kaggle_draws_and_is_recorded(tmp_path, monkeypatch):
    setup(monkeypatch, tmp_path)
    rc, seen, rec = run_main(tmp_path, (True, ''), (True, ''))
    assert rc == 0 and seen == [('kaggle', 4, 30)] and rec == 'stills: kaggle\n'


def test_switches_to_the_second_machine_in_the_same_run(tmp_path, capsys, monkeypatch):
    setup(monkeypatch, tmp_path)
    rc, seen, rec = run_main(tmp_path, (False, 'no graphics card after 30 minutes in the queue'), (True, '22 pictures'))
    out = capsys.readouterr().out
    assert rc == 0 and [s[0] for s in seen] == ['kaggle', 'cpu']
    assert rec == 'stills: second machine (runner CPU) (22 pictures)\n'
    assert 'KAGGLE COULD NOT DRAW' in out and 'STILLS MACHINE: second machine (runner CPU) drew the stills' in out


def test_both_machines_failing_leaves_one_clear_line(tmp_path, capsys, monkeypatch):
    setup(monkeypatch, tmp_path)
    rc, seen, rec = run_main(tmp_path, (False, 'no graphics card after 30 minutes in the queue'), (False, 'the master picture was not drawn'))
    out = capsys.readouterr().out
    assert rc == 1 and rec == ''
    assert '::error::DOODLES STILLS FAILED ON BOTH MACHINES: Kaggle: no graphics card after 30 minutes in the queue | second machine: the master picture was not drawn' in out


def test_forced_second_machine_never_touches_kaggle(tmp_path, monkeypatch):
    setup(monkeypatch, tmp_path)
    monkeypatch.setenv('DOODLES_STILLS_MACHINE', 'cpu')
    rc, seen, rec = run_main(tmp_path, (True, ''), (True, ''))
    assert rc == 0 and [s[0] for s in seen] == ['cpu'] and rec.startswith('stills: second machine')


def test_kaggle_only_does_not_fall_back(tmp_path, monkeypatch, capsys):
    setup(monkeypatch, tmp_path)
    monkeypatch.setenv('DOODLES_STILLS_MACHINE', 'kaggle')
    rc, seen, rec = run_main(tmp_path, (False, 'x'), (True, ''))
    assert rc == 1 and [s[0] for s in seen] == ['kaggle'] and 'FAILED ON KAGGLE' in capsys.readouterr().out


def test_remake_role_is_passed_on_and_recorded(tmp_path, monkeypatch):
    setup(monkeypatch, tmp_path)
    monkeypatch.setenv('DOODLES_STILLS_ROLE', 'remake')
    rc, seen, rec = run_main(tmp_path, (False, 'x'), (True, '9 of 30 pictures'))
    assert seen[-1] == ('cpu', 2, 'remake') and rec == 'remake: second machine (runner CPU) (9 of 30 pictures)\n'


def test_old_path_is_parked_not_deleted(tmp_path, monkeypatch):
    setup(monkeypatch, tmp_path)
    monkeypatch.setenv('DOODLES_STILLS_MACHINE', 'old')
    assert (M.HERE / 'kaggle_stills.sh').is_file()
    assert M.main(ARGS, _old=lambda: 0) == 0 and M.main(ARGS, _old=lambda: 1) == 1


def test_bad_arguments_stop(tmp_path, monkeypatch):
    setup(monkeypatch, tmp_path)
    assert stops(M.main, ['sb/x.json']) and stops(M.main, ['sb/x.json;id', 'o', 'x/y', '90'])


# ---- the record on the card, and the wiring

def test_summary_and_owner_rule():
    rec = 'stills: second machine (runner CPU) (22 pictures, 5.1 min a picture, 118 min in all)\nremake: second machine (runner CPU) (9 of 30 pictures)\n'
    assert M.summary(rec).startswith('stills: second machine (runner CPU) (22 pictures') and '; remake: second machine' in M.summary(rec)
    assert M.summary('') == 'not recorded' and M.summary('stills: kaggle\n') == 'stills: kaggle'
    assert M.used_second(rec) and not M.used_second('stills: kaggle\nremake: kaggle\n')
    assert M.owner_must_look(rec, 'owner') and M.owner_must_look(rec, None) and not M.owner_must_look(rec, 'auto')
    assert not M.owner_must_look('stills: kaggle\n', 'owner')
    assert M.owner_must_look('stills: kaggle\nremake: second machine (runner CPU) (4 of 12 pictures)\n', 'owner')   # mixed counts too


def test_summary_command_prints_one_line(tmp_path, capsys, monkeypatch):
    setup(monkeypatch, tmp_path)
    f = tmp_path / 'rec.txt'; f.write_text('stills: kaggle\nremake: kaggle\n')
    assert M.main(['summary', str(f)]) == 0 and capsys.readouterr().out.strip() == 'stills: kaggle; remake: kaggle'
    assert M.main(['summary', str(tmp_path / 'none.txt')]) == 0 and capsys.readouterr().out.strip() == 'not recorded'


def test_pack_puts_the_machine_on_the_card_and_holds_second_machine_videos(tmp_path, monkeypatch):
    """daily.pack(): STILLS_MACHINE.txt always; SECOND_MACHINE_REVIEW.txt only for second-machine pictures (never auto-approved)."""
    setup(monkeypatch, tmp_path)
    import daily as D, subprocess, zipfile
    class R: stdout = '47.2'
    monkeypatch.setattr(subprocess, 'run', lambda *a, **k: R())
    for rec, held in (('stills: kaggle\n', False), ('stills: second machine (runner CPU) (22 pictures)\n', True)):
        w = tmp_path / ('w%d' % held); w.mkdir()
        (w / 'story.json').write_text(json.dumps({'id': 's1', 'title': 'Why He Ate The Candle', 'caption': 'c'}))
        (w / 'final.mp4').write_bytes(b'v'); (w / 'STILLS_MACHINE.txt').write_text(rec)
        monkeypatch.setenv('DOODLES_MACHINE_FILE', str(w / 'STILLS_MACHINE.txt'))
        D.pack(str(w), str(w / 'final.mp4'))
        names = set(zipfile.ZipFile(w / 'sb-s1.zip').namelist())
        assert 'STILLS_MACHINE.txt' in names and ('SECOND_MACHINE_REVIEW.txt' in names) == held, names


def test_workflow_and_fix_script_go_through_the_chooser():
    root = Path(__file__).resolve().parents[3]
    wf = (root / '.github/workflows/doodles-storybook.yml').read_text()
    assert 'machine:' in wf and 'DOODLES_STILLS_MACHINE: ${{ inputs.machine }}' in wf and 'DOODLES_MACHINE_FILE:' in wf
    assert 'timeout-minutes: 350' in wf and 'work/STILLS_MACHINE.txt' in wf and 'build.py stills ' in wf
    fx = (M.HERE / 'picture_fix.sh').read_text()
    live = [l for l in fx.splitlines() if not l.lstrip().startswith('#')]
    assert any('stills_machine.py' in l and 'DOODLES_STILLS_ROLE=remake' in l for l in live)
    assert not any('kaggle_stills.sh' in l for l in live)          # the fix step no longer waits on Kaggle by itself
    assert any("grep -q '^stills: second machine'" in l and 'DOODLES_STILLS_MACHINE=cpu' in l for l in live)
    st = (root / '.github/workflows/sys-doodles-status.yml').read_text()
    assert 'stills_machine.py quota' in st and 'RUN_HOURS_7D' in st


# ---- found in review, 2026-12-26 11:20 PM CT

def test_a_site_error_is_not_read_as_a_failed_session():
    for text in ('500 Server Error: Internal Server Error for url', 'kaggle kernels status did not answer: timed out', 'Connection error', '404 - Not Found'):
        assert M.state(text) == 'unknown', text
    assert M.state('x/y has status "KernelWorkerStatus.ERROR"') == 'failed'


def test_unreadable_status_after_the_start_counts_against_the_run_limit():
    W, R = 30 * 60, 59 * 60
    assert M.verdict('unknown', 0, 58 * 60, W, R) == 'wait'
    assert M.verdict('unknown', 0, 59 * 60 + 1, W, R) == 'run-timeout'
    assert M.verdict('queued', 0, 59 * 60 + 1, W, R) == 'run-timeout'


def test_started_session_that_stops_answering_is_cancelled(tmp_path):
    k = Kaggle(['running', 'queued'])          # seen running once, then never a running or complete line again
    ok, why, c = draw(k, tmp_path, n=22)
    assert not ok and 'ran over 59 minutes' in why and len(k.did('kernels', 'delete')) == 1
    assert c.t - 1000.0 < 62 * 60


def test_remake_limits_and_budget_line():
    assert M.limits('stills', 22, 30) == (0, 59)                 # stills: no budget, every picture is needed
    assert M.limits('remake', 117, 30) == (30, 45)               # run 52019587735's remake would have ended at 30 minutes
    assert M.limits('remake', 6, 30) == (30, 27)                 # a small remake keeps the tighter hung-session limit
    assert M.limits('remake', 117, 0) == (0, 249)                # budget 0 = the behaviour before
    src = "JOBS = 'stills_jobs.json'\nBUDGET_MIN = 0\n"
    assert "BUDGET_MIN = 30" in M.kernel_source(src, 'sb/fix/x/jobs.json', 30)
    assert "BUDGET_MIN = 0" in M.kernel_source(src, 'sb/x.json')
    assert stops(M.kernel_source, "JOBS = 'stills_jobs.json'\n", 'sb/x.json', 30)


def test_the_real_kernel_takes_the_budget():
    real = (Path(__file__).resolve().parents[3] / 'doodles_engine' / 'cutout' / 'stills_kernel.py').read_text()
    out = M.kernel_source(real, 'sb/fix/x/jobs.json', 30)
    assert "JOBS = 'sb/fix/x/jobs.json'" in out and '\nBUDGET_MIN = 30\n' in out and 'draw_order(J[\'jobs\'], BUDGET_MIN > 0)' in out


def test_kernel_draw_order_rounds():
    """The kernel's own draw_order (the file cannot be imported: it starts drawing), taken out and run alone."""
    import re
    real = (Path(__file__).resolve().parents[3] / 'doodles_engine' / 'cutout' / 'stills_kernel.py').read_text()
    ns = {}; exec(re.search(r"(?ms)^def draw_order\(.*?\n\n\n", real).group(0), ns)
    jobs = [{'name': 'a', 'seeds': 3}, {'name': 'b'}, {'name': 'c', 'seeds': 2}]
    names = lambda o: [(j['name'], s) for j, s in o]
    assert names(ns['draw_order'](jobs, False)) == [('a', 0), ('a', 1), ('a', 2), ('b', 0), ('c', 0), ('c', 1)]
    assert names(ns['draw_order'](jobs, True)) == [('a', 0), ('b', 0), ('c', 0), ('a', 1), ('c', 1), ('a', 2)]
    assert ns['draw_order']([], True) == []


def test_remake_on_kaggle_gets_the_budget_from_the_rules(tmp_path, monkeypatch):
    setup(monkeypatch, tmp_path); del KD[:]
    monkeypatch.setenv('DOODLES_STILLS_ROLE', 'remake')
    rc, seen, rec = run_main(tmp_path, (True, ''))
    assert rc == 0 and KD == [('remake', 30)] and rec == 'remake: kaggle\n'
