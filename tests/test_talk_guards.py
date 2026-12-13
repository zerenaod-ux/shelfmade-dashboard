"""Guards for the Doodles TALK engine (2026-12-12): a slow run must never burn an hour, and the free monthly credit must last."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'doodles_engine'))
import talk_make as t


def test_charge_adds_to_this_month_and_learns_the_rate(tmp_path, monkeypatch):
    monkeypatch.setattr(t, 'LEDGER', tmp_path / 'spend.json'); monkeypatch.setenv('DOODLES_GPU', 'L40S')
    L = {'months': {}, 'runs': []}
    assert t.gpu_rate(L) == 50.0                      # cautious until one run is measured
    t.charge(L, 600, 30, True)                        # 10 GPU minutes for a 30 s video
    assert round(t.month_spent(L), 2) == round(600 * 0.000553 + 0.02, 2)
    assert t.gpu_rate(L) == 20.0
    t.charge(L, 1500, 30, False, 'timed out')        # a failed run is paid for but does not change the rate
    assert t.gpu_rate(L) == 20.0 and json.loads((tmp_path / 'spend.json').read_text())['runs'][-1]['note'] == 'timed out'


def test_month_cap_blocks_before_any_gpu_use(tmp_path, monkeypatch):
    L = {'months': {__import__('time').strftime('%Y-%m'): 24.9}, 'runs': [{'ok': True, 'gpu_s': 600, 'video_s': 30}]}
    est = t.gpu_rate(L) * 30 * t.PRICE['L40S']
    assert t.month_spent(L) + est > t.MONTH_CAP
