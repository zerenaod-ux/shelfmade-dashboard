"""Geary Town kids pipeline (2026-12-15): script rules, originality, timing, mouth curve, Shorts windows, chapters,
sound effects and the publish gate. No Blender, Kokoro or network needed."""
import copy, json, sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from kids_engine import writer, voice, shorts, compile as comp, publish, sound  # noqa: E402

EP = json.loads((ROOT / 'kids_engine' / 'episodes' / 'ep001.json').read_text())


def test_pilot_script_passes():
    assert writer.check(EP, []) == []


def test_long_sentence_and_banned_word_fail():
    ep = copy.deepcopy(EP); ep['beats'][1]['say'] = 'This is a very long sentence that keeps on going and going.'
    assert writer.check(ep, [])
    ep = copy.deepcopy(EP); ep['beats'][1]['say'] = 'A scary storm!'
    assert writer.check(ep, [])


def test_same_story_is_not_original():
    assert writer.unique_problems(EP, [EP])


def test_plan_times_adds_gap_hold_and_ask_pause():
    beats = [{'hold': 1}, {'hold': 0, 'ask': True}]
    t, total = voice.plan_times([2.0, 1.0], beats)
    assert t[0]['start'] == voice.LEAD and t[0]['end'] == pytest.approx(voice.LEAD + 2 + voice.GAP + 1)
    assert t[1]['end'] - t[1]['voice_end'] == pytest.approx(voice.GAP + 2.0 + voice.TAIL)
    assert total == t[-1]['end']


def test_mouth_curve_opens_on_sound_and_closes_in_silence():
    sr = 24000; a = np.concatenate([np.sin(np.arange(sr) * .2) * .8, np.zeros(sr)]).astype(np.float32)
    m = voice.mouth_curve(a, sr)
    assert len(m) == 48 and max(m[:20]) > .5 and m[-1] == 0


def tl_from(ep):
    t, total = voice.plan_times([1.5] * len(ep['beats']), ep['beats'])
    return {'seconds': total, 'shorts': ep['shorts'], 'beats': [{**b, **x} for b, x in zip(ep['beats'], t)]}


def test_shorts_cover_the_whole_episode_one_per_minute():
    tl = tl_from(EP); w = shorts.windows(tl)
    assert len(w) == max(1, round(tl['seconds'] / 60))
    assert w[0][1] == 0 and abs(w[-1][2] - tl['seconds']) < 1e-3
    assert all(w[i][2] == w[i + 1][1] for i in range(len(w) - 1))
    assert all(b - a <= 179 for _, a, b in w)


def test_every_sound_effect_name_exists():
    tl = tl_from(EP); ev = sound.events(tl); c = sound.clips()
    assert ev and all(n in c for _, n, _ in ev)


def test_chapters_start_at_zero():
    assert comp.chapters([('A', 190), ('B', 200)]) == ['0:00 A', '3:10 B']
    with pytest.raises(ValueError): comp.chapters([('A', 5), ('B', 20)])


def test_publish_stays_off_until_owner_turns_it_on():
    assert publish.gate({'publishing': 'off'}, {})[0] is False
    assert publish.gate({'publishing': 'on'}, {})[0] is False
    assert publish.gate({'publishing': 'on'}, {'GEARY_BUFFER_CHANNEL': 'x'})[0] is True
    assert publish.post('v.mp4', 't', 'd', {'publishing': 'off'}, {})['posted'] is False
    st = json.loads((ROOT / 'kids_engine' / 'status.json').read_text())   # 2026-12-14: live; posting moved to content-engine
    assert st['publishing'] == 'on' and 'content-engine' in st['publisher'] and st['buffer_channel_id']
