"""2026-12-21: the picture check must never sit for minutes on a dead quota (runs 50824083563, 50850049185). No network."""
import io, json, sys, urllib.error
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'stations' / 'build' / 'storybook'))
import picture_check as pc


def _fresh(monkeypatch, answers):
    pc._dead.clear(); pc._cool.clear(); pc._t0.clear()
    for i, n in enumerate(('GEMINI_API_KEY', 'GEMINI_API_KEY2', 'GEMINI_API_KEY3')): monkeypatch.setenv(n, 'k%d' % (i + 1))
    monkeypatch.setattr(pc, '_jpeg', lambda p: 'x')
    calls = []
    def fake(req, timeout=0):
        model = req.full_url.split('/models/')[1].split(':')[0]; key = req.headers.get('X-goog-api-key')
        calls.append((model, key)); r = answers(model, key)
        if isinstance(r, Exception): raise r
        return io.BytesIO(json.dumps({'candidates': [{'content': {'parts': [{'text': r}]}}]}).encode())
    monkeypatch.setattr(pc.urllib.request, 'urlopen', fake)
    return calls


def _err(code, msg):
    return urllib.error.HTTPError('u', code, 'x', {}, io.BytesIO(msg.encode()))


def test_day_quota_moves_on_without_waiting(monkeypatch):
    calls = _fresh(monkeypatch, lambda m, k: _err(429, 'GenerateRequestsPerDayPerProjectPerModel') if k == 'k1' else '{"ok": false, "missing": "no hood"}')
    slept = []
    r = pc.ask('p.png', 'He wore his hood.', 'hood up', _sleep=slept.append)
    assert r == {'ok': False, 'missing': 'no hood', 'model': 'gemini-3-flash-preview'} and slept == []
    pc.ask('p.png', 'x', 'y', _sleep=slept.append)          # second still: the dead key is not asked again
    assert calls.count(('gemini-3-flash-preview', 'k1')) == 1 and slept == []


def test_retired_model_skipped_on_every_key(monkeypatch):
    calls = _fresh(monkeypatch, lambda m, k: _err(404, 'gone') if m == 'gemini-3-flash-preview' else '{"ok": true}')
    assert pc.ask('p.png', 'a', 'b', _sleep=lambda s: None)['model'] == 'gemini-flash-latest'
    assert sum(1 for m, k in calls if m == 'gemini-3-flash-preview') == 1


def test_minute_limit_waits_once_then_answers(monkeypatch):
    t = [1000.0]; n = [0]
    def ans(m, k):
        n[0] += 1
        return _err(429, 'PerMinute') if n[0] <= 9 else '{"ok": true}'
    _fresh(monkeypatch, ans)
    r = pc.ask('p.png', 'a', 'b', _sleep=lambda s: t.__setitem__(0, t[0] + s), _now=lambda: t[0])
    assert r['ok'] and not r.get('skipped') and t[0] - 1000 <= 66


def test_budget_stops_the_check(monkeypatch):
    t = [0.0]
    _fresh(monkeypatch, lambda m, k: '{"ok": true}')
    pc._t0.append(-10 ** 6)
    r = pc.ask('p.png', 'a', 'b', _now=lambda: t[0])
    assert r['ok'] and 'time budget' in r['skipped']
