"""D6 motion kits (2026-12-20): which sentence calls which kit, each kit once per video, switch off by default."""
import os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'mindlore_creative'))


def test_kit_words():
    import render as r
    r.KITS.update(on=True, used=set())
    assert r.kit_for('A habit is a loop: a cue, a routine, a reward') == 'habit'
    assert r.kit_for('You copy the people around you') == 'mirror'
    assert r.kit_for('You forget why you walked in') == 'memory'
    assert r.kit_for('Your brain sends a signal') == 'brain'
    assert r.kit_for('The water turned warmer') is None
    r.KITS['used'].add('habit')
    assert r.kit_for('a habit again') is None          # each kit once per video
    assert r.kit_for('Your brain keeps the loop') == 'brain'   # 'loop' no longer calls habit once habit is used


def test_switch_daily_on(monkeypatch):   # 2026-12-20: on for daily builds after self-review 10/10 (rules.yml)
    import plan
    monkeypatch.delenv('ML_KITS', raising=False)
    assert plan.kits_on() is True                    # rules.yml motion_kits: on since 2026-12-20 6:50 PM CT
    monkeypatch.setenv('ML_KITS', '0'); assert plan.kits_on() is False
    monkeypatch.setenv('ML_KITS', '1'); assert plan.kits_on() is True
