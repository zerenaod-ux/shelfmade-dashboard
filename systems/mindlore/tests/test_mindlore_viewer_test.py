"""VIEWER TEST opener (2026-12-21): every bank script passes the daily script rules; the plan carries the test; the arm reads right."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'systems/mindlore/stations/script')); sys.path.insert(0, str(ROOT / 'systems/mindlore/stations/learn'))
import viewer_test as V


def test_every_effect_passes_the_same_script_rules():
    for key in V.BANK:
        assert V.rule_problems(key) == [], (key, V.rule_problems(key))
        d = V.story(key)
        assert d['narration'].startswith(d['hook']) and len(d['claims']) == 2 and all(c.get('paper') for c in d['claims'])


def test_pick_needs_the_switch_a_verified_effect_and_skips_used_ones(monkeypatch, tmp_path):
    monkeypatch.delenv('ML_VTEST', raising=False)
    monkeypatch.setattr(V, 'mode', lambda: 'off'); assert V.pick([]) is None
    monkeypatch.setattr(V, 'mode', lambda: 'ab_first_of_run')
    monkeypatch.setattr(V, 'verified', lambda: set()); assert V.pick([]) is None            # nothing source-checked: nothing built
    monkeypatch.setattr(V, 'verified', lambda: {'stroop', 'ponzo'})
    assert V.pick([]) == 'stroop' and V.pick([{'vtest': 'stroop'}]) == 'ponzo' and V.pick([{'vtest': 'stroop'}, {'vtest': 'ponzo'}]) is None
    monkeypatch.setenv('ML_VTEST', '0'); assert V.pick([]) is None


def test_experiment_two_reads_the_arms_and_adopt_knows_the_rule():
    import experiment as E
    log = {'items': [{'title': 'Why This One Word Tricks Your Brain', 'vtest': 'stroop', 'run': '11'}, {'title': 'Why You Yawn', 'vtest': '', 'run': '11'},
                     {'title': 'Old one before the arm', 'run': '9'}]}
    arms = E.vtest_arms_by_title(log)
    assert sorted(arms.values()) == ['plain', 'viewer test']
    rows = [{'arm': 'viewer test', 'ripe': True, 'avgPercent': 60.0}] * 5 + [{'arm': 'plain', 'ripe': True, 'avgPercent': 50.0}] * 5
    assert E.vtest_summary(rows)['verdict'].startswith('viewer test WINS')
    rows = [{'arm': 'viewer test', 'ripe': True, 'avgPercent': 40.0}] * 5 + [{'arm': 'plain', 'ripe': True, 'avgPercent': 50.0}] * 5
    assert E.vtest_summary(rows)['verdict'].startswith('no viewer test WINS')
    assert E.vtest_summary(rows[:6])['verdict'].startswith('NOT YET')
    sys.path.insert(0, str(ROOT / 'systems/shared')); import adopt
    assert any(key == 'viewer_test' for _, key, _ in adopt.TABLE['mindlore'])


def test_plan_puts_the_test_card_on_the_reveal_sentence(monkeypatch):
    import pytest
    for m in ('numpy', 'cv2', 'cairocffi'): pytest.importorskip(m)   # the status job has no drawing libraries (doctor #727)
    sys.path.insert(0, str(ROOT / 'mindlore_creative')); import plan as P
    s = json.loads((ROOT / 'systems/mindlore/test-stories/st-261221-vtstroo.json').read_text())
    cfg = P.plan(s)
    assert cfg['vtest']['key'] == 'stroop' and cfg['hook']['form'] == 'test'
    text = {l['id']: l['text'] for l in cfg['lines']}
    assert text[cfg['vtest']['reveal']].startswith('You read the words first')


def test_bank_counts_what_is_left_and_every_effect_has_a_drawing(monkeypatch):
    # 2026-12-21: the bank grew from 8 to 22 and watches itself; status.py flags fewer than 4 unused.
    assert len(V.BANK) >= 22
    monkeypatch.setattr(V, 'verified', lambda: set(V.BANK))
    assert V.left([])['unused'] == len(V.BANK) and V.left([{'vtest': 'stroop'}, {'vtest': 'phi'}])['unused'] == len(V.BANK) - 2
    monkeypatch.setattr(V, 'verified', lambda: {'stroop'})
    lf = V.left([{'vtest': 'stroop'}]); assert lf['unused'] == 0 and 'phi' in lf['not_checked_yet']
    src = (ROOT / 'mindlore_creative/render.py').read_text()
    for key in V.BANK: assert "key == '%s'" % key in src, key          # an effect without a drawing would show an empty card
    said = set(); import re
    for key, e in V.BANK.items():                                       # every number said aloud is in a claim (the strict check's rule)
        claims = ' '.join('%s %s' % (c['claim'], c['year']) for c in e['claims'])
        for n in re.findall(r'(?<![\d.])(\d+(?:\.\d+)?)(?![\d.])', e['narration']): assert n in re.findall(r'\d+(?:\.\d+)?', claims), (key, n)
