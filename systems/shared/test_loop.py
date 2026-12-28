"""Learning loop, second half (systems/shared/loop.py) and MindLore's micro share (stations/learn/micro.py). Offline, tmp files only."""
import datetime, importlib.util, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import loop  # noqa: E402

spec = importlib.util.spec_from_file_location('ml_micro', HERE.parent / 'mindlore/stations/learn/micro.py')
micro = importlib.util.module_from_spec(spec); spec.loader.exec_module(micro)

NOW = datetime.datetime(2026, 12, 28, 12, tzinfo=datetime.timezone.utc)


def vid(title, days_ago, pct, privacy='public'):
    return {'title': title, 'published': (NOW - datetime.timedelta(days=days_ago)).strftime('%Y-%m-%dT%H:%M:%SZ'), 'avgPercent': pct, 'privacy': privacy}


def lane(tmp, before, after, change_days_ago=8, rule_line='hold_beat: on  # note'):
    (tmp / 'systems/mindlore').mkdir(parents=True); (tmp / 'data/analytics').mkdir(parents=True); (tmp / 'data/experiments').mkdir(parents=True)
    (tmp / 'systems/mindlore/rules.yml').write_text('a: 1\n%s\n' % rule_line)
    vids = [vid('b%d' % i, 20 + i, p) for i, p in enumerate(before)] + [vid('a%d' % i, 3 + i * .5, p) for i, p in enumerate(after)]
    (tmp / 'data/analytics/mindlore.json').write_text(json.dumps({'videos': vids}))
    at = (NOW - datetime.timedelta(days=change_days_ago)).strftime('%Y-%m-%dT%H:%MZ')
    (tmp / 'data/experiments/adopted.jsonl').write_text(json.dumps({'at': at, 'lane': 'mindlore', 'rule': 'hold_beat', 'new': 'on', 'parked': 'off'}) + '\n')
    return tmp


def test_a_change_that_hurt_is_put_back_by_itself(tmp_path):
    t = lane(tmp_path, [40] * 6, [30] * 5)
    out = loop.follow_up('mindlore', root=t, now=NOW)
    assert out[0]['state'] == 'REVERTED' and out[0]['before'] == 40 and out[0]['after'] == 30
    rules = (t / 'systems/mindlore/rules.yml').read_text()
    assert 'hold_beat: off' in rules and 'PUT BACK' in rules and 'was on, parked' in rules   # the tried value stays written down
    assert 'did NOT help' in (t / 'data/experiments/learned-mindlore.md').read_text()
    assert loop.follow_up('mindlore', root=t, now=NOW) == []                                  # judged once, not twice


def test_a_change_that_did_not_hurt_is_kept(tmp_path):
    t = lane(tmp_path, [40] * 6, [39] * 5)
    assert loop.follow_up('mindlore', root=t, now=NOW)[0]['state'] == 'KEPT'
    assert 'hold_beat: on' in (t / 'systems/mindlore/rules.yml').read_text()


def test_too_early_or_too_few_changes_nothing(tmp_path):
    t = lane(tmp_path, [40] * 6, [10] * 5, change_days_ago=6)
    assert loop.follow_up('mindlore', root=t, now=NOW)[0]['state'] == 'WAITING'
    assert 'hold_beat: on' in (t / 'systems/mindlore/rules.yml').read_text() and not (t / 'data/experiments/followups.jsonl').exists()


def test_few_shorts_after_the_change_waits(tmp_path):
    t = lane(tmp_path, [40] * 6, [10] * 4)
    assert loop.follow_up('mindlore', root=t, now=NOW)[0]['state'] == 'WAITING'


def test_unripe_and_private_shorts_do_not_count():
    s = loop.ripe_shorts([vid('x', 1, 50), vid('y', 5, 50, 'private'), vid('z', 5, 61)], NOW)
    assert [a for _, a in s] == [61]


def micro_lane(tmp, micro_pcts, normal_pcts, share=3):
    (tmp / 'systems/mindlore').mkdir(parents=True); (tmp / 'data/analytics').mkdir(parents=True); (tmp / 'data/mindlore').mkdir(parents=True)
    (tmp / 'systems/mindlore/rules.yml').write_text('micro_per_14_days: %d  # note\n' % share)
    items = [{'title': 'M %d' % i, 'date': '2026-12-12', 'exp': 's12'} for i in range(len(micro_pcts))] + [{'title': 'N %d' % i, 'date': '2026-12-12'} for i in range(len(normal_pcts))]
    vids = [vid('M %d' % i, 5, p) for i, p in enumerate(micro_pcts)] + [vid('N %d' % i, 5, p) for i, p in enumerate(normal_pcts)]
    (tmp / 'data/mindlore/story-shorts.json').write_text(json.dumps({'items': items}))
    (tmp / 'data/analytics/mindlore.json').write_text(json.dumps({'videos': vids}))
    return tmp


def test_micro_two_shorts_is_not_yet(tmp_path):
    t = micro_lane(tmp_path, [60.6, 72.1], [40] * 14)
    r = micro.run(root=t, now=NOW)
    assert r['verdict'].startswith('NOT YET') and r['action'] == 'NO CHANGE' and micro.share(t) == 3


def test_micro_win_steps_up_once_and_waits_for_its_check(tmp_path):
    t = micro_lane(tmp_path, [66] * 5, [40] * 6)
    assert micro.run(root=t, now=NOW)['action'] == 'ADOPTED micro_per_14_days: 3 -> 5' and micro.share(t) == 5
    assert 'waits for its check' in micro.run(root=t, now=NOW)['action'] and micro.share(t) == 5
    rec = json.loads((t / 'data/experiments/adopted.jsonl').read_text().splitlines()[0])
    assert rec['parked'] == '3' and 'avgPercent' in rec['verdict']


def test_micro_never_leaves_its_limits(tmp_path):
    t = micro_lane(tmp_path, [66] * 5, [40] * 6, share=7)
    assert micro.run(root=t, now=NOW)['action'] == 'NO CHANGE' and micro.share(t) == 7
    t2 = micro_lane(tmp_path / 'b', [20] * 5, [40] * 6, share=1)
    assert micro.run(root=t2, now=NOW)['action'] == 'NO CHANGE' and micro.share(t2) == 1


def test_micro_small_gap_changes_nothing(tmp_path):
    t = micro_lane(tmp_path, [42] * 5, [40] * 6)
    assert micro.run(root=t, now=NOW)['verdict'] == 'NO CLEAR DIFFERENCE' and micro.share(t) == 3
