"""2026-12-20: the Buffer side of a retitle rewrites approved entries (title + caption first line), offline part only."""
import json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from systems.shared import buffer_retitle as R


def test_first_line_only():
    assert R._first_line('Old\n\nbody', 'New') == 'New\n\nbody'


def test_approved_entries(tmp_path, monkeypatch):
    (tmp_path / 'publish').mkdir()
    ap = tmp_path / 'publish' / 'approved-doodles.json'
    ap.write_text(json.dumps({'items': [
        {'id': 'gh1-dd-youtube', 'platform': 'youtube', 'title': 'Bad', 'text': 'Bad\nx'},
        {'id': 'gh1-dd-tiktok', 'platform': 'tiktok', 'title': 'Bad', 'text': 'Cap\nx'},
        {'id': 'gh2-dd-tiktok', 'platform': 'tiktok', 'title': 'Other', 'text': 'Other\nx'}]}))
    monkeypatch.setattr(R, 'B', tmp_path); monkeypatch.delenv('BUFFER_TOKEN', raising=False)
    R.retitle_social('doodles', 'gh1-dd', 'Good | Leo & Mia')
    it = {i['id']: i for i in json.loads(ap.read_text())['items']}
    assert it['gh1-dd-tiktok']['title'] == 'Good | Leo & Mia' and it['gh1-dd-tiktok']['text'] == 'Good | Leo & Mia\nx'
    assert it['gh1-dd-youtube']['title'] == 'Good | Leo & Mia' and it['gh1-dd-youtube']['text'] == 'Bad\nx'
    assert it['gh2-dd-tiktok']['title'] == 'Other'
