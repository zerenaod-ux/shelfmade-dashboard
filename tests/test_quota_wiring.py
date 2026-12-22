"""The four scripts wired to the quota budget on 2026-12-21 9:40 PM CT (systems/shared/yt_quota.py). No network.
Run: python -m pytest tests/test_quota_wiring.py -q"""
import importlib, io, json, os, sys, types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def _q(tmp_path):
    os.environ['YT_QUOTA_DIR'] = str(tmp_path)
    from systems.shared import yt_quota
    return importlib.reload(yt_quota)


class _Resp(io.BytesIO):
    status = 200
    def __enter__(self): return self
    def __exit__(self, *a): return False


def test_title_apply_is_posting_and_records_the_read_and_the_change(tmp_path, monkeypatch):
    q = _q(tmp_path)
    import title_apply as ta
    importlib.reload(ta)
    sent = []
    def fake(req, timeout=0):
        sent.append(req.get_method())
        return _Resp(json.dumps({'items': [{'snippet': {'title': 'old', 'description': 'd', 'categoryId': '27'}}]}).encode())
    monkeypatch.setattr(ta.urllib.request, 'urlopen', fake)
    assert ta.set_title('tok', 'vid', 'new') == 'old' and sent == ['GET', 'PUT']
    t = q.totals()
    assert t['jobs']['post'] == {'title-apply': 50} and t['reads'] == 1 and t['bulk'] == 0


def test_a_failed_title_change_is_not_recorded(tmp_path, monkeypatch):
    q = _q(tmp_path)
    import title_apply as ta
    importlib.reload(ta)
    def boom(req, timeout=0):
        raise ta.urllib.error.HTTPError(req.full_url, 403, 'no', {}, io.BytesIO(b'quotaExceeded'))
    monkeypatch.setattr(ta.urllib.request, 'urlopen', boom)
    try: ta.call('tok', 'https://www.googleapis.com/youtube/v3/videos?part=snippet', {'id': 'x'}, 'PUT'); assert False
    except RuntimeError as e: assert 'quotaExceeded' in str(e)
    assert q.totals()['recorded'] == 0


def test_retitle_campaign_is_bulk_and_reverts_are_posting(tmp_path):
    _q(tmp_path)
    src = (ROOT / 'retitle.py').read_text()
    assert "ta.QJOB, ta.QBULK = 'retitle', True" in src and "ta.QJOB, ta.QBULK = 'retitle-revert', False" in src
    ask, change = src.index("Q.bulk('retitle', 'videos.update')"), src.index("old = ta.set_title(tok, it['id'], t)")
    assert ask < change                                            # it asks BEFORE the paid call


def test_schedule_and_audit_record_as_posting_and_never_ask(tmp_path):
    for name, job in (('mindlore_private_schedule.py', 'mindlore-schedule'), ('yt_audit.py', 'yt-audit')):
        src = (ROOT / name).read_text()
        assert "Y.quota('%s'" % job in src and 'Q.bulk' not in src and '.allow(' not in src


def test_yt_publish_http_records_reads_only(tmp_path, monkeypatch):
    q = _q(tmp_path)
    monkeypatch.setenv('YT_KIND', 'mlfull')
    import yt_publish as Y
    monkeypatch.setattr(Y.urllib.request, 'urlopen', lambda req, timeout=0: _Resp(b'{}'))
    Y.http('https://www.googleapis.com/youtube/v3/videos?part=status&id=x', headers={})
    Y.http('https://www.googleapis.com/youtube/v3/videos?part=status', b'{}', {}, 'PUT')     # its caller records this one
    Y.http('https://oauth2.googleapis.com/token', b'x')
    Y.quota('mindlore-schedule', 'videos.update')
    t = q.totals()
    assert t['reads'] == 1 and t['jobs']['post'] == {'mindlore-schedule': 50}
