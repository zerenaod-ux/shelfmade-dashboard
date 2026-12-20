"""Act scenes (2026-12-20): each middle sentence is drawn from its own objects; off unless asked, so the old look is unchanged."""
import sys, json, pathlib, os
ROOT = pathlib.Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT / 'mindlore_creative'))
import unittest
try:
    import numpy, cv2, cairocffi  # noqa: F401  (render.py draws with them)
except ImportError as e:   # 2026-12-20: the status job has no drawing libraries; this import turned it red before it read one card
    raise unittest.SkipTest('drawing libraries not installed here: %s' % e)
import plan, render

STORY = json.loads((ROOT / 'systems/mindlore/test-stories/st-261220-spotl.json').read_text())

def test_acts_give_each_sentence_its_own_scene():
    cfg = plan.plan(STORY)
    acts = cfg['acts']
    assert len(acts) >= 5
    assert not set(cfg['order']) & {'lab65', 'watched', 'gearup', 'scanner', 'alarm', 'storm'}   # no generic scene left
    assert [a['icons'][0][0] for a in acts] != [acts[0]['icons'][0][0]] * len(acts)               # not the same object every time

def test_daily_on_after_owner_approval():
    # 2026-12-20: was test_off_without_the_switch. The owner approved the v5 style card (issue 706, publish/style-approvals.json
    # mindlore_v5 approve), so a daily story with no switch now gets act scenes and look v4. If that approval is ever set to
    # skip, this test must change back.
    s = dict(STORY); s.pop('act'); s.pop('look', None); os.environ.pop('ML_ACT', None); os.environ.pop('ML_LOOK', None)
    appr = json.loads((ROOT / 'publish/style-approvals.json').read_text())
    on = appr.get('mindlore_v5', {}).get('decision') == 'approve'
    cfg = plan.plan(s)
    assert ('acts' in cfg) == on
    if on: assert cfg.get('look') == 'v4'

def test_fraction_words_and_percent():
    assert render.act_fraction('They guessed about half the room would notice.')[0] == 0.5
    assert render.act_fraction('Only about a quarter of the room could name it.')[2] == 'ABOUT A QUARTER'
    assert render.act_fraction('69 percent chose more pain.')[0] == 0.69
    assert render.act_fraction('The water turned warmer.') is None

def test_icons_follow_the_words():
    assert [x[0] for x in render.act_icons('Doctors saw it too: patients judged a colonoscopy.')][:2] == ['medic', 'scale']
