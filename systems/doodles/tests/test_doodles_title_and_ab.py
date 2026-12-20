import sys, datetime, importlib
from pathlib import Path
R = Path(__file__).resolve().parents[3]
for p in ('doodles_engine/storybook', 'systems/doodles/stations/script', 'systems/doodles/stations/learn'):
    sys.path.insert(0, str(R / p))


def test_title_words_and_fit_cuts_to_8():
    import daily
    t = 'He Said He Could Carry All Nine Bags Alone 🛍 | Leo & Mia'
    assert daily.title_words(t) == 9
    out = daily.fit_title(t, {'shots': []}, ask=None)
    assert 4 <= daily.title_words(out) <= 8 and out.endswith('| Leo & Mia') and '🛍' in out


def test_fit_title_uses_model_answer():
    import daily
    out = daily.fit_title('One Two Three Four Five Six Seven Eight Nine 🎳 | Leo & Mia', {'shots': []},
                          ask=lambda s, p: {'title': 'He Bowled Nine Times Then 🎳'})
    assert out == 'He Bowled Nine Times Then 🎳 | Leo & Mia'


def test_fit_title_keeps_good_title():
    import daily
    t = 'Why He Misses When Bowling 🎳 | Leo & Mia'
    assert daily.fit_title(t, {'shots': []}) == t


def test_valid_flags_long_title():
    import daily
    assert any(w.startswith('title 9') for w in daily.valid({'title': 'a b c d e f g h i', 'shots': []}))


def test_judge_is_blind_and_maps_back():
    import opening_lab
    seen = {}
    def ask(system, prompt):
        if 'Score EVERY' in prompt:
            lines = [l.split('. ', 1)[1] for l in prompt.split('\n') if l[:1].isdigit() and '. ' in l]
            seen['order'] = lines
            return {'scores': [10.0 if l == 'B line' else 1.0 for l in lines]}
        return {'openings': ['B line', 'C line', 'D line']}
    best, rec = opening_lab.run({'id': 'x1', 'hook': 'A line', 'shots': [{'say': 'one'}]}, ask, 3)
    assert rec['picked'] == 'B line'
    cand = {c['line']: c['judge'] for c in rec['candidates']}
    assert cand['B line'] == 10.0 and cand['A line'] == 1.0
    assert rec['arm'] in ('lab', 'writer') and best == ('B line' if rec['arm'] == 'lab' else 'A line')


def test_arm_split_is_about_half():
    import opening_lab
    arms = []
    for i in range(200):
        def ask(system, prompt):
            if 'Score EVERY' in prompt:
                lines = [l for l in prompt.split('\n') if l[:1].isdigit()]
                return {'scores': [9.0 if 'new' in l else 1.0 for l in lines]}
            return {'openings': ['new line']}
        arms.append(opening_lab.run({'id': 's%d' % i, 'hook': 'old', 'shots': [{'say': 'x'}]}, ask, 1)[1]['arm'])
    assert 70 < arms.count('lab') < 130


def test_reader_counts_only_old_enough_and_decides():
    import opening_ab
    now = datetime.datetime(2026, 12, 30, tzinfo=datetime.timezone.utc)
    done = {'gh%d-dd-youtube' % i: {'video': 'v%d' % i} for i in range(12)}
    vids = [{'id': 'v%d' % i, 'published': '2026-12-2%dT00:00:00Z' % (i % 6), 'avgPercent': 50 + i, 'views': 10, 'title': 't'} for i in range(12)]
    rows = opening_ab.collect(done, vids, tag_of=lambda n: 'doodles-sb-%d' % n, arm_of=lambda t: 'lab' if int(t.split('-')[-1]) % 2 else 'writer', now=now)
    assert len(rows) == 12
    v = opening_ab.verdict(rows)
    assert v['lab']['n'] == 6 and v['decision'] == 'lab line wins'


def test_cards_carry_youtube_results(tmp_path):
    import json
    sys.path.insert(0, str(R / 'systems/doodles')); import cards
    (tmp_path / 'publish').mkdir(); (tmp_path / 'data/doodles').mkdir(parents=True); (tmp_path / 'data/analytics').mkdir()
    (tmp_path / 'publish/approved-doodles.json').write_text(json.dumps({'items': [{'id': 'gh1-dd-youtube', 'title': 't'}]}))
    (tmp_path / 'data/doodles/yt-api-state.json').write_text(json.dumps({'done': {'gh1-dd-youtube': {'video': 'abc', 'due': '2026-12-01T00:00:00Z'}}}))
    (tmp_path / 'data/analytics/doodles.json').write_text(json.dumps({'videos': [{'id': 'abc', 'views': 9, 'avgPercent': 41.5}]}))
    c = cards.build(tmp_path)
    assert c['gh1']['results']['avgPercent'] == 41.5
