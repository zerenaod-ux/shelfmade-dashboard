import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'stations' / 'script'))
import opening_lab as ol


def test_judge_never_sees_current_first_and_cancels_position():
    cands = [{'type': 'current', 'line': 'A old line'}, {'type': 'q', 'line': 'B new line'}, {'type': 'm', 'line': 'C other'}]
    seen = []
    def fake(prompt, key, temp):
        lines = eval(prompt.split('Lines: ')[1].split('. Answer')[0])
        seen.append(lines)
        # a judge with pure position bias: line 1 gets 9, others 3
        return {'scores': [{'n': k + 1, 'score': 9 if k == 0 else 3} for k in range(len(lines))]}, 'fake'
    assert ol.judge_blind(cands, 't', 'k', ask_fn=fake, seed=1) == 'fake'
    assert len(seen) == 2 and seen[0] == seen[1][::-1]
    assert 'current' not in str(seen)
    # with pure position bias, first and last of the shuffle each get one 9: no line wins only by being shown first
    assert sorted(c['score'] for c in cands) == [3.0, 6.0, 6.0]


def test_judge_none_when_no_answer():
    cands = [{'type': 'current', 'line': 'x'}]
    assert ol.judge_blind(cands, 't', 'k', ask_fn=lambda *a: (None, None)) is None
