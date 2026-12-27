"""Build station seam (2026-12-20): the job's old engine commands and the station's commands are the same."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'stations' / 'build'))
import build as B


def test_engine_files_exist():
    for how, f, n in B.STEPS.values():
        assert (B.ROOT / B.ENGINE / f).exists(), f


def test_same_commands_as_before():
    """Same steps and arguments; since 2026-12-20 8:55 PM CT the folder is the own-lane copy (E)."""
    py = sys.executable
    E = B.ENGINE
    assert B.command('write', ['work']) == [py, E + '/daily.py', 'write', 'work']
    assert B.command('pack', ['work', 'work/final.mp4']) == [py, E + '/daily.py', 'pack', 'work', 'work/final.mp4']
    assert B.command('render', ['work/story.json', 'stills', 'work/final.mp4']) == [py, E + '/make.py', 'work/story.json', 'stills', 'work/final.mp4']
    # 2026-12-26: 'stills' is the machine chooser (Kaggle first, then the runner's CPU); the old Kaggle-only command is kept as 'stills_old'
    assert B.command('stills', ['sb/x.json', 'stills', 'minddoodles/doodles-storybook', '90']) == [py, E + '/stills_machine.py', 'sb/x.json', 'stills', 'minddoodles/doodles-storybook', '90']
    assert B.command('stills_old', ['sb/x.json', 'stills', 'minddoodles/doodles-storybook', '90']) == ['bash', E + '/kaggle_stills.sh', 'sb/x.json', 'stills', 'minddoodles/doodles-storybook', '90']
    assert B.command('fix', ['work', 'stills', 'x', '90']) == ['bash', E + '/picture_fix.sh', 'work', 'stills', 'x', '90']


def test_wrong_argument_count_stops():
    try:
        B.command('render', ['only-one'])
    except SystemExit:
        return
    raise AssertionError('should stop')


def test_exit_code_passes_through(tmp_path, monkeypatch):
    calls = []
    class R: returncode = 7
    monkeypatch.setattr(B.subprocess, 'run', lambda c, cwd: calls.append((c, cwd)) or R())
    assert B.main(['pack', 'w', 'v.mp4']) == 7 and calls[0][1] == B.ROOT
