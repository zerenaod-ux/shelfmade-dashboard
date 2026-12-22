import json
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
    # 2026-12-22: an upload is 1 call of its OWN bucket of 100 a day, not 1 unit of the 10,000 (until then this test
    # expected post.shorts-shelfmade.51 and a recorded total of 201)
    assert len(names) == 3                                   # one file per (kind, job) of this run, rewritten, never two
    assert names[0].startswith('bulk.ai-label.150.') and names[1].startswith('post.shorts-shelfmade.50.') and names[2].startswith('up.shorts-shelfmade.1.')
    t = q.totals()
    assert (t['post'], t['bulk'], t['recorded'], t['uploads']) == (50, 150, 200, 1)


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
    assert '3400 units recorded (posting 400, bulk jobs 3000, reads 0)' in line and 'about 59% of 10000' in line and not flag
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


# ---- 2026-12-21 9:40 PM CT: reads, URL classification, the remaining callers ----

def test_reads_are_filed_apart_and_come_out_of_the_allowance(tmp_path):
    q = fresh(tmp_path)
    q.spend('shorts-shelfmade', 'list', 300); q.spend('ai-label', 'list', 100, bulk=True)   # a read is a read, whoever makes it
    t = q.totals()
    assert t['reads'] == 400 and t['post'] == 0 and t['bulk'] == 0
    assert t['unlogged'] == 2100 and t['estimate'] == 2500        # same estimate as before reads were recorded
    q.spend('shorts-shelfmade', 'list', 2500)
    t = q.totals()
    assert t['unlogged'] == 500 and t['estimate'] == 2900 + 500   # past the allowance the estimate RISES, it never falls
    assert 'reads 2900' in q.status_line()[0]


def test_reads_do_not_eat_the_posting_reserve_or_a_bulk_share(tmp_path):
    q = fresh(tmp_path)
    q.spend('playlists', 'list', 900, bulk=True)
    assert q.allow('playlists', 'playlistItems.insert')[0]        # 900 reads are not 900 units of the playlists share
    assert q.totals()['jobs']['bulk'] == {}


def test_method_of_knows_what_each_call_costs():
    from systems.shared import yt_quota as q
    V = 'https://www.googleapis.com/youtube/v3/'
    U = 'https://www.googleapis.com/upload/youtube/v3/'
    assert q.method_of(V + 'videos?part=status&id=x') == 'list'
    assert q.method_of(V + 'videos?part=status', 'PUT', True) == 'videos.update'
    assert q.method_of(U + 'videos?uploadType=resumable&part=snippet,status', None, True) == 'videos.insert'
    assert q.method_of(U + 'videos?uploadType=resumable&upload_id=abc', 'PUT', True) is None      # the file bytes of an upload
    assert q.method_of(U + 'thumbnails/set?videoId=x&uploadType=media', None, True) == 'thumbnails.set'
    assert q.method_of(U + 'captions?uploadType=multipart&part=snippet', None, True) == 'captions.insert'
    assert q.method_of(V + 'playlistItems?part=snippet', None, True) == 'playlistItems.insert'
    assert q.method_of('https://oauth2.googleapis.com/token', None, True) is None
    assert q.method_of('https://example.github.io/a.mp4') is None
    assert q.method_of(V + 'videos?id=x', 'DELETE') is None


def test_seen_records_and_reads_only_skips_paid_calls(tmp_path):
    q = fresh(tmp_path)
    V = 'https://www.googleapis.com/youtube/v3/'
    q.seen('geary', V + 'videos?part=status', 'PUT', True)
    q.seen('geary', V + 'channels?part=id&mine=true')
    q.seen('reads-x', V + 'videos?part=status', 'PUT', True, reads_only=True)    # already recorded by hand elsewhere
    t = q.totals()
    assert t['post'] == 50 and t['reads'] == 1 and t['jobs']['post'] == {'geary': 50}


def test_retitle_is_a_bulk_job_with_its_own_share(tmp_path):
    q = fresh(tmp_path)
    for _ in range(8):
        assert q.bulk('retitle', 'videos.update'); q.spend('retitle', 'videos.update', bulk=True)
    assert not q.bulk('retitle', 'videos.update')                 # 8 a day, then QUOTA WAIT
    q.spend('retitle-revert', 'videos.update')                    # a revert is posting: recorded, never asked
    assert q.totals()['post'] == 50


# ---- 2026-12-22: own buckets and refused calls (HT run 51017878876: 2 uploads, 2 thumbnails.set refused with 403) ----
UP = 'https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status'
THUMB = 'https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId=We1EwF7hoFk'


def test_dec_22_ht_replace_run_is_counted_truthfully(tmp_path):
    q = fresh(tmp_path)
    for _ in range(2):
        q.spend('howitticks', 'videos.insert')                      # the upload went through
        assert q.failed('howitticks', THUMB, 'POST', True) == 1     # the cover was refused: at least 1 unit
    names = sorted(p.name for p in (tmp_path / q.day()).glob('*.json'))
    assert [n.rsplit('.', 2)[0] for n in names] == ['post.howitticks.2', 'up.howitticks.2']
    body = json.loads((tmp_path / q.day() / names[0]).read_text())
    assert body['calls'] == {'refused:thumbnails.set': 2} and body['refused_at_most'] == 100
    t = q.totals()
    assert (t['post'], t['uploads'], t['recorded']) == (2, 2, 2)    # uploads are not part of the 10,000


def test_failed_counts_only_youtube_data_api_calls(tmp_path):
    q = fresh(tmp_path)
    assert q.failed('x', 'https://oauth2.googleapis.com/token', 'POST', True) == 0
    assert q.failed('x', UP + '&upload_id=abc', 'PUT', True) == 0                      # the bytes of an upload session
    assert q.failed('x', 'https://github.com/a/b/releases/download/t/f.mp4') == 0
    assert q.failed('x', 'https://www.googleapis.com/youtube/v3/videos?part=status', 'PUT', True) == 1
    assert q.failed('x', 'https://www.googleapis.com/youtube/v3/videos?part=id&id=a') == 1   # a refused read is charged too
    assert q.failed('ai-label', 'https://www.googleapis.com/youtube/v3/videos?part=status', 'PUT', True, bulk=True) == 1
    t = q.totals()
    assert (t['post'], t['bulk'], t['reads']) == (2, 1, 0)


def test_methods_with_their_own_price_or_bucket(tmp_path):
    q = fresh(tmp_path)
    assert q.method_of('https://www.googleapis.com/youtube/v3/search?part=id&q=x') == 'search.list'
    assert q.method_of('https://www.googleapis.com/youtube/v3/captions?videoId=a') == 'captions.list' and q.COST['captions.list'] == 50
    assert q.method_of(UP, 'POST', True) == 'videos.insert'
    q.seen('radar', 'https://www.googleapis.com/youtube/v3/search?part=id&q=x'); q.seen('x', UP, 'POST', True)
    t = q.totals()
    assert (t['searches'], t['uploads'], t['recorded']) == (1, 1, 0)


def test_status_line_shows_uploads_and_flags_a_full_upload_bucket(tmp_path):
    q = fresh(tmp_path)
    line, flag = q.status_line(['up.howitticks.2.r-a.json', 'post.howitticks.100.r-b.json', 'post.howitticks.2.r-c.json'], '2026-12-22')
    assert 'posting 102' in line and 'Uploads 2 of 100 (own bucket)' in line and not flag
    assert q.status_line(['up.a.80.r-a.json'], '2026-12-22')[1]
    q.spend('a', 'videos.insert', 5)
    assert q.allow('ai-label', 'videos.update')[0]      # uploads never use up the bulk jobs' room
