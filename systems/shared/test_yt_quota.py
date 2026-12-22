"""Tests for the shared YouTube quota budget (systems/shared/yt_quota.py, 2026-12-21).
Run: python -m pytest systems/shared/test_yt_quota.py -q"""
import datetime, importlib, os, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


def fresh(tmp_path, **env):
    os.environ['YT_QUOTA_DIR'] = str(tmp_path)
    for k in ('YT_QUOTA_LIMIT', 'YT_QUOTA_UNLOGGED', 'YT_QUOTA_POSTING', 'YT_QUOTA_BULK'):
        os.environ.pop(k, None)
    os.environ.update({k: str(v) for k, v in env.items()})
    from systems.shared import yt_quota
    return importlib.reload(yt_quota)


def test_quota_day_is_the_pacific_date(tmp_path):
    q = fresh(tmp_path)
    utc = datetime.timezone.utc
    assert q.day(datetime.datetime(2026, 12, 22, 7, 59, tzinfo=utc)) == '2026-12-21'   # 11:59 PM Pacific
    assert q.day(datetime.datetime(2026, 12, 22, 8, 0, tzinfo=utc)) == '2026-12-22'    # midnight Pacific: a new quota day


def test_spend_is_recorded_once_per_run_and_the_name_carries_the_units(tmp_path):
    q = fresh(tmp_path)
    q.spend('shorts-shelfmade', 'videos.insert'); q.spend('shorts-shelfmade', 'thumbnails.set'); q.spend('ai-label', 'videos.update', 3, bulk=True)
    names = sorted(p.name for p in (tmp_path / q.day()).glob('*.json'))
    assert len(names) == 2                                   # one file per (kind, job) of this run, rewritten, never two
    assert names[0].startswith('bulk.ai-label.150.') and names[1].startswith('post.shorts-shelfmade.51.')
    t = q.totals()
    assert (t['post'], t['bulk'], t['recorded']) == (51, 150, 201)


def test_the_day_of_dec_21_would_have_been_stopped(tmp_path):
    """Dec 21: three label runs made 133 changes = 6,650 units. With the budget the job stops at its 3,000 unit share."""
    q = fresh(tmp_path)
    done = 0
    for _ in range(133):
        if not q.bulk('ai-label', 'videos.update'): break
        q.spend('ai-label', 'videos.update', bulk=True); done += 1
    assert done == 60 and q.totals()['bulk'] == 3000
    ok, why = q.allow('ai-label', 'videos.update')
    assert not ok and 'ai-label has used 3000 of its 3000' in why


def test_bulk_jobs_together_cannot_pass_their_cap(tmp_path):
    q = fresh(tmp_path)
    q.spend('ai-label', 'videos.update', 60, bulk=True)      # 3,000
    q.spend('playlists', 'playlistItems.insert', 19, bulk=True)   # 950
    assert q.allow('playlists', 'playlistItems.insert')[0]   # 4,000 exactly
    q.spend('playlists', 'playlistItems.insert', bulk=True)
    ok, why = q.allow('flywheel', 'playlistItems.insert')
    assert not ok and 'bulk jobs have used 4000 of their 4000' in why


def test_bulk_never_eats_the_share_kept_for_posting(tmp_path):
    q = fresh(tmp_path, YT_QUOTA_LIMIT=6000)                 # a smaller project limit: 6,000 - 2,500 reads - 2,500 posting = 1,000 for bulk
    q.spend('ai-label', 'videos.update', 20, bulk=True)      # 1,000
    ok, why = q.allow('ai-label', 'videos.update')
    assert not ok and 'kept for posting' in why
    q.spend('shorts-doodles', 'thumbnails.set', 10)          # posting used 500 of its reserve: nothing more opens for bulk
    assert not q.allow('ai-label', 'videos.update')[0]


def test_posting_is_never_refused(tmp_path):
    q = fresh(tmp_path)
    q.spend('ai-label', 'videos.update', 200, bulk=True)     # far over everything
    assert q.spend('shorts-mindlore', 'videos.insert') == 1  # recording a post still works and never raises
    assert q.spend('covers-mindlore', 'thumbnails.set') == 50
    assert not hasattr(q, 'allow_post')                      # there is no gate for posting at all


def test_a_broken_ledger_folder_does_not_break_a_post(tmp_path):
    blocker = tmp_path / 'file'; blocker.write_text('x')
    q = fresh(blocker)                                       # the ledger "folder" is a file: writing must fail quietly
    assert q.spend('shorts-shelfmade', 'videos.insert') == 0


def test_other_runs_are_counted_from_their_file_names(tmp_path):
    q = fresh(tmp_path)
    d = tmp_path / q.day(); d.mkdir(parents=True)
    (d / 'bulk.ai-label.2950.50874111335-abc123.json').write_text('{}')
    (d / 'post.howitticks.400.50763156618-ffeeaa.json').write_text('{}')
    (d / 'notes.txt').write_text('ignored')
    assert q.totals()['recorded'] == 3350
    assert q.allow('ai-label', 'videos.update')[0] and not q.allow('ai-label', 'videos.update', 2)[0]


def test_status_line_and_the_80_percent_flag(tmp_path):
    q = fresh(tmp_path)
    line, flag = q.status_line(['post.shorts-shelfmade.400.1-a.json', 'bulk.ai-label.3000.2-b.json'], '2026-12-22')
    assert '3400 units recorded (posting 400, bulk jobs 3000)' in line and 'about 59% of 10000' in line and not flag
    line, flag = q.status_line(['post.shorts-shelfmade.2600.1-a.json', 'bulk.ai-label.3000.2-b.json'], '2026-12-22')
    assert 'about 81%' in line and flag


def test_a_new_quota_day_starts_empty(tmp_path):
    q = fresh(tmp_path)
    old = tmp_path / '2026-12-20'; old.mkdir()
    (old / 'bulk.ai-label.3000.1-a.json').write_text('{}')
    assert q.totals()['recorded'] == 0 and q.allow('ai-label', 'videos.update')[0]


def test_playlists_job_asks_the_budget_and_records(tmp_path, capsys):
    q = fresh(tmp_path)
    import playlists
    playlists.Q = q
    assert playlists._may(); playlists._spent()
    assert q.totals()['jobs']['bulk'] == {'playlists': 50}
    q.spend('playlists', 'playlistItems.insert', 19, bulk=True)          # the day's 1,000 unit share is used
    assert not playlists._may()
    assert 'QUOTA WAIT playlists' in capsys.readouterr().out             # the words care.py and the doctor treat as a wait, not a fault


def test_the_label_job_uses_the_budget_before_every_paid_call():
    src = (Path(__file__).resolve().parents[2] / 'tools' / 'yt_rules_audit.py').read_text()
    assert src.count("Q.bulk('ai-label', 'videos.update')") == 2         # scheduled pass and public backlog pass
    assert src.count("Q.spend('ai-label', 'videos.update', bulk=True)") == 3   # both passes and the probe
