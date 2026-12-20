"""Build station seam (2026-12-20): the job's old engine commands and the station's commands are the same."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'stations' / 'build'))
import build as B


def test_engine_files_exist():
    for how, f, n in B.STEPS.values():
        assert (B.ROOT / B.ENGINE / f).exists(), f


def test_same_commands_as_before():
    py = sys.executable
    assert B.command('write', ['work']) == [py, 'doodles_engine/storybook/daily.py', 'write', 'work']
    assert B.command('pack', ['work', 'work/final.mp4']) == [py, 'doodles_engine/storybook/daily.py', 'pack', 'work', 'work/final.mp4']
    assert B.command('render', ['work/story.json', 'stills', 'work/final.mp4']) == [py, 'doodles_engine/storybook/make.py', 'work/story.json', 'stills', 'work/final.mp4']
    assert B.command('stills', ['sb/x.json', 'stills', 'minddoodles/doodles-storybook', '90']) == ['bash', 'doodles_engine/storybook/kaggle_stills.sh', 'sb/x.json', 'stills', 'minddoodles/doodles-storybook', '90']
    assert B.command('fix', ['work', 'stills', 'x', '90']) == ['bash', 'doodles_engine/storybook/picture_fix.sh', 'work', 'stills', 'x', '90']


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
