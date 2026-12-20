import sys, os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
os.environ['LAB_GAP_S'] = '0'
import lab_ask


def test_gemini_answers_first():
    lab_ask.GAP = 0
    ask = lab_ask.make('t', gemini=lambda *a: ({'x': 1}, 'gemini m'), fallback=lambda *a: (_ for _ in ()).throw(AssertionError('no fallback')))
    assert ask('s', 'p') == {'x': 1}


def test_falls_back_then_records():
    lab_ask.GAP = 0
    ask = lab_ask.make('t', gemini=lambda *a: (None, None), fallback=lambda *a: ({'y': 2}, 'llm.py'))
    assert ask('s', 'p') == {'y': 2}
    assert any('llm.py' in b for b in lab_ask.STATS['by'])


def test_local_only_raises_and_counts(capsys):
    lab_ask.GAP = 0
    before = lab_ask.STATS['local']
    ask = lab_ask.make('title lab', gemini=lambda *a: (None, None), fallback=lambda *a: (None, None))
    try:
        ask('s', 'p'); assert False
    except lab_ask.LabUnanswered:
        pass
    assert lab_ask.STATS['local'] == before + 1
    assert 'LAB RAN ON LOCAL RULES ONLY: title lab' in capsys.readouterr().out


def test_default_path_is_shared_ai(monkeypatch):
    """2026-12-20: labs use systems/shared/ai.py, the one AI path."""
    lab_ask.GAP = 0
    import importlib
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    ai = importlib.import_module('systems.shared.ai')
    seen = {}
    def fake(system, prompt, label='ai', **kw):
        seen['label'] = label; return {'ok': 1}
    monkeypatch.setattr(ai, 'ask_json', fake)
    assert lab_ask.make('title lab')('s', 'p') == {'ok': 1}
    assert seen['label'] == 'title lab'
