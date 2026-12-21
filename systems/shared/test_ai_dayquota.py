"""2026-12-21 9:00 AM CT: a per-day 429 on ONE Gemini model must not mark the whole key used up (ShelfMade run 50817151780)."""
import io, sys, urllib.error
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ai


def _err(code, body):
    return urllib.error.HTTPError('u', code, 'x', {}, io.BytesIO(body.encode()))


def _run(monkeypatch, answers):
    ai.STATE.clear(); ai._dayout.clear(); ai._busy.clear(); ai._cool.clear()
    ai._models['GEMINI_API_KEY'] = list(answers)
    monkeypatch.setenv('GEMINI_API_KEY', 'k')
    def fake(req, timeout=0):
        m = req.full_url.split('/models/')[1].split(':')[0]
        raise answers[m]
    monkeypatch.setattr(ai.urllib.request, 'urlopen', fake)
    monkeypatch.setattr(ai.time, 'sleep', lambda s: None)
    return ai._gemini('GEMINI_API_KEY', '', 'p', False, 0.5, 100)


def test_one_model_out_for_the_day_keeps_the_key(monkeypatch):
    _run(monkeypatch, {'gemini-3-flash-preview': _err(429, 'GenerateRequestsPerDayPerProjectPerModel'), 'gemini-flash-latest': _err(503, 'busy')})
    assert ai.STATE['GEMINI_API_KEY'] != 'exhausted'


def test_every_model_out_for_the_day_marks_the_key_used_up(monkeypatch):
    _run(monkeypatch, {'gemini-3-flash-preview': _err(429, 'PerDay'), 'gemini-flash-lite-latest': _err(429, 'PerDay')})
    assert ai.STATE['GEMINI_API_KEY'] == 'exhausted'
