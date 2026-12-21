"""Hold beat (2026-12-20): switch values and that it draws only inside its windows."""
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'stations' / 'build'))
import hold


def _shots():
    return [{'t0': a, 't1': b} for a, b in [(0, 2), (2, 5), (5, 8), (8, 12), (12, 20), (20, 30)]]


def test_force_and_parity(monkeypatch):
    monkeypatch.setenv('DOODLES_HOLD_BEAT', '1'); assert hold.on()
    monkeypatch.setenv('DOODLES_HOLD_BEAT', '0'); assert not hold.on()
    monkeypatch.setenv('DOODLES_HOLD_BEAT', '')
    monkeypatch.setenv('GITHUB_RUN_ID', '101'); assert hold.on()        # rules.yml: run_parity, odd = on
    monkeypatch.setenv('GITHUB_RUN_ID', '102'); assert not hold.on()


def test_draws_only_in_windows():
    import numpy as np
    b = hold.Beat(_shots())
    base = np.full((1920, 1080, 3), 120, np.uint8)
    assert (b.draw(base.copy(), 2.0) == base).all()                      # before 4.8 s: untouched
    assert (b.draw(base.copy(), 7.0) != base).any()                      # wait tag
    assert (b.draw(base.copy(), 15.0) == base).all()                     # between: untouched
    assert (b.draw(base.copy(), 20.5) != base).any()                     # pay-off at the punchline shot (t0 = 20)
    assert b.pay_t == 20


def test_engine_switch(monkeypatch):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'stations' / 'build'))
    import importlib, build
    monkeypatch.setenv('DOODLES_ENGINE', 'lane'); importlib.reload(build)
    assert build.command('render', ['s', 'st', 'o'])[1] == 'systems/doodles/stations/build/storybook/make.py'
    assert (build.ROOT / build.ENGINE / 'make.py').is_file() and (build.ROOT / build.ENGINE / 'daily.py').is_file()
    monkeypatch.setenv('DOODLES_ENGINE', ''); importlib.reload(build)
    assert build.ENGINE == 'systems/doodles/stations/build/storybook'   # lane is the default since 2026-12-20
    monkeypatch.setenv('DOODLES_ENGINE', 'old'); importlib.reload(build)
    assert build.ENGINE == 'doodles_engine/storybook'
