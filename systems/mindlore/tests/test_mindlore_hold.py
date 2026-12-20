import json, os, sys
from pathlib import Path
B = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(B / 'mindlore_creative'))
import plan as P


def _story():
    return json.loads((B / 'systems/mindlore/test-stories/st-261220-icewt.json').read_text())


def test_hold_on_for_v4_when_forced(monkeypatch):
    monkeypatch.setenv('ML_HOLD', '1'); monkeypatch.setenv('ML_LOOK', 'v4')
    cfg = P.plan(_story())
    h = cfg['hold']; assert h['t0'] < h['t1'] and h['pay_line'] == [ln['id'] for ln in cfg['lines'] if ln['beat'] == 'finale'][0]
    assert h['ask'] in ("See why that's wrong", 'Stay for the answer', 'Stay for the twist')


def test_hold_off_switch(monkeypatch):
    monkeypatch.setenv('ML_HOLD', '0'); monkeypatch.setenv('ML_LOOK', 'v4')
    assert 'hold' not in P.plan(_story())


def test_run_parity(monkeypatch):
    monkeypatch.delenv('ML_HOLD', raising=False)
    monkeypatch.setenv('GITHUB_RUN_ID', '101'); assert P.hold_on() is True
    monkeypatch.setenv('GITHUB_RUN_ID', '100'); assert P.hold_on() is False
