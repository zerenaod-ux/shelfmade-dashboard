"""MindLore daily creative look (owner yes 2026-12-14, 7:26 PM CT): plan from a daily story, render slots, creative-first publishing."""
import importlib, json, os, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'mindlore_creative')); sys.path.insert(0, str(ROOT))
import plan as cplan

STORY = {'book_id': 'st-test', 'public_title': 'Why Blushing Signals Social Anxiety \U0001F633', 'sections': [{'narration':
    'You think you only get nervous before a presentation. Actually, a similar flush once signaled truth in ancient courts. '
    'In 1871, Charles Darwin noted that people blush when embarrassed. The result? That blushing is not unique to us. '
    'Your brain reads the room faster than you think. Stress hormones flood your cheeks. So why do we think a blush is just shame? '
    'Because it signals that you care. That\'s it. So next time you feel that red flush, remember it.'}]}


def test_plan_uses_every_sentence_once_and_keeps_the_words():
    cfg = cplan.plan(STORY)
    joined = ' '.join(l['text'] for l in cfg['lines'])
    assert joined.split() == STORY['sections'][0]['narration'].split()        # narration word for word, no new facts
    assert cfg['order'][0] == 'stage' and cfg['order'][-1] == 'finale'
    assert len(set(cfg['order'])) == len(cfg['order'])                          # every scene at most once
    used = [lid for k, v in cfg['slots'].items() for lid in v]
    assert {l['id'] for l in cfg['lines']} <= set(used)                         # every line is acted out
    assert all(l['beat'] for l in cfg['lines']) and cfg['title'] == 'Blushing Signals Social Anxiety'
    assert cfg['voice']['name'] == 'en-US-JennyNeural' and len(cfg['gaps']) == len(cfg['lines'])


def test_year_stamp_only_when_the_line_says_a_year(tmp_path):
    import render
    cfg = cplan.plan(STORY); vd = tmp_path
    tm = {l['id']: [{'w': w, 's': i * .3, 'e': i * .3 + .25} for i, w in enumerate(l['text'].split())] for l in cfg['lines']}
    (vd / 'timings.json').write_text(json.dumps(tm))
    T = render.Timeline(vd, cfg['lines'], cfg['gaps'], cfg['slots'])
    lab = cfg['slots'].get('l03')
    if lab: assert T.year('l03') == '1871'
    assert T.year('l09') is None
    t = T.w('l02', 'crowd')                                                      # not said: falls at its usual place in the slot
    assert T.start['l02'] <= t <= T.end('l02')
    # 2026-12-21 about 10:20 PM CT: since 2026-12-20 the act scenes come from the plan (cfg['acts']) and render.main() hands
    # them to build_story through render.ACTS. This test called build_story without them, so 7 of 9 scenes were
    # dropped and it went red. It now does what main() does. The renderer was not wrong.
    old_acts = list(render.ACTS); render.ACTS[:] = cfg.get('acts') or []
    try: scenes = render.build_story(T, cfg['order'])
    finally: render.ACTS[:] = old_acts
    assert scenes[0][0] == 0.0 and scenes[-1][1] == 999 and len(scenes) == len(cfg['order'])


def test_short_stories_still_plan():
    s = {'public_title': 'Why You Yawn \U0001F971', 'sections': [{'narration': 'You think yawning means you are bored. It cools your brain. Research found it. Try it now.'}]}
    cfg = cplan.plan(s)
    assert cfg['order'][0] == 'stage' and cfg['order'][-1] == 'finale' and cfg['slots']['l10']


def test_creative_videos_post_first_without_moving_the_rest(monkeypatch):
    monkeypatch.setenv('PUBLISH_BRAND', 'mindlore')
    import publisher; importlib.reload(publisher)
    monkeypatch.setattr(publisher, 'load', lambda p, d: ['Creative By Title \U0001F633'] if 'creative-titles' in str(p) else d)
    items = [{'id': 'a', 'title': 'Old 1'}, {'id': 'b', 'title': 'Old 2'}, {'id': 'c', 'title': 'New', 'style': 'creative'},
             {'id': 'd', 'title': 'Creative By Title \U0001F633'}]
    assert [i['id'] for i in publisher.creative_first(items)] == ['c', 'd', 'a', 'b']


def test_topic_icon_and_short_stage():
    import importlib.util, pathlib
    root = pathlib.Path(__file__).resolve().parents[1] / 'mindlore_creative'
    spec = importlib.util.spec_from_file_location('ml_plan2', root / 'plan.py')
    pl = importlib.util.module_from_spec(spec); spec.loader.exec_module(pl)
    hook = 'Your brain keeps old smells locked away, and one sniff can bring back a whole summer.'
    story = {'title': 'Why Old Smells Make You Emotional', 'hook': hook,
             'narration': hook + ' Scientists found this in 1998. The twist is that smell skips the thalamus. So sniff on.'}
    cfg = pl.plan(story)
    assert cfg['icon'] == 'flower_jar'
    assert cfg['order'][:2] == ['stage', 'topic']
    first = cfg['lines'][0]['text']
    assert len(first.split()) <= 10          # stage holds one short shot only
    assert pl.split_hook(hook)[1]            # long hook is split into two shots


def test_icon_words_match_word_starts():
    import importlib.util, pathlib
    root = pathlib.Path(__file__).resolve().parents[1] / 'mindlore_creative'
    spec = importlib.util.spec_from_file_location('ml_render_icons', root / 'render.py')
    r = importlib.util.module_from_spec(spec); spec.loader.exec_module(r)
    assert r.pick_icon('Why Holding Your Breath Helps Focus') == 'lungs'   # "breath" must not hit "eat"
    assert r.pick_icon('Why Compliments Trigger Self-Doubt') == 'speech'
    assert r.pick_icon('Why Your Brain Loves Sugar') == 'apple'
    assert r.pick_icon('Why Old Smells Make You Emotional') == 'flower_jar'


def test_photo_and_mail_icons_v32():
    """v3.2 (2026-12-14): old photographs got a book; news got nothing. Both have their own object now."""
    from mindlore_creative import render as r
    assert r.pick_icon('Why Old Photographs Make You Sad') == 'photo'
    assert r.pick_icon('Why your inbox stresses you') == 'mail'
    assert r.icon_strokes('photo') and r.icon_strokes('mail')


def test_nature_and_yes_icons_v32():
    from mindlore_creative import render as r
    assert r.pick_icon('Why Nature Calms Your Racing Mind') == 'leaf'
    assert r.pick_icon('Why Saying Yes Feels Like Hidden Pressure') == 'check'


def test_short_title_keeps_the_topic_word():
    from mindlore_creative.plan import short_title as st
    assert st({'public_title': 'Why You Crave a 3 pm Nap'}).endswith('Nap')
    assert st({'public_title': 'Why Saying Yes Feels Like Hidden Pressure'}).endswith('Pressure')


def test_icon_priority_v32():
    from mindlore_creative import render as r
    assert r.pick_icon('Why Big Meals Make You Tired') == 'apple'
    assert r.pick_icon('Why You Crave a 3 pm Nap') == 'moon'
    assert r.pick_icon("How Fast You Read Someone's Expression") == 'eye'
