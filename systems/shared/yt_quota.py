"""YouTube Data API daily budget, shared by every job that writes to YouTube (2026-12-21 9:10 PM CT).

WHY: on 2026-12-21 the project's daily YouTube quota ran out between 22:26 and 22:34 UTC (first failure: playlists run
50915721310). Counted from the run logs of that quota day, the AI disclosure labelling (tools/yt_rules_audit.py, new that
day) made 133 videos.update calls = 6,650 units of the 7,616 units the logs show. Its "15 per channel" cap was PER RUN and
the job was started three times. Nothing counted units across jobs. Full numbers: studio-private PLATFORM.md, "Quota failures".

WHAT THIS DOES
  * One ledger per YouTube quota day (midnight Pacific to midnight Pacific): data/quota/<day>/, one small file per run, so
    two jobs never edit the same file. The file NAME carries the units (<kind>.<job>.<units>.<run>.json), so the status
    page reads the whole day with one directory listing.
  * POSTING (uploads, covers, parking, swaps, title fixes of booked videos) is only recorded. It is NEVER refused:
    owner rule "we always need to post".
  * BULK jobs (AI labels, playlists, playlist flywheel, first comments) ask allow() before each paid call. They get a daily
    share each, a daily cap together, and may never eat the share kept back for posting. When refused they print
    QUOTA WAIT and stop politely; they continue on the next quota day.

Unit costs: developers.google.com/youtube/data/determine_quota_cost (page last updated 2026-12-03, stored copy read
2026-12-21 11:46 UTC): list calls 1; videos.update, thumbnails.set, playlistItems.insert, playlists.insert,
commentThreads.insert 50; captions.insert 400. The same page lists search.list and videos.insert at 1 unit with their own
limit of 100 calls a day each. Default allocation 10,000 units a day; whether this project has the default was NOT
checked (the Google Cloud console is the owner's login).

READS (2026-12-21 9:50 PM CT). On 2026-12-21 about 2,400 units were spent that no log shows; UNLOGGED keeps that much
aside. It is an allowance, not a measurement. Since 9:50 PM CT the main callers also record their list calls (1 unit each)
through seen(): files named read.<job>.<units>.<run>.json. Recorded reads are taken OUT of the allowance, down to
UNLOGGED_FLOOR, so the estimate never drops below the old one; it only rises when reads pass UNLOGGED - UNLOGGED_FLOOR.
Still not recorded: search calls (own limit), the stats and research jobs, and calls that FAILED (YouTube may charge those).

GEARY TOWN keeps a COPY of this file and its own ledger in its own repo (owner rule: no system depends on another at run
time). The status page adds both ledgers. Bulk jobs here do not see Geary's spend at run time; it sits inside UNLOGGED.
"""
import datetime, json, os, re, secrets
from pathlib import Path

try:
    from zoneinfo import ZoneInfo
    _PT = ZoneInfo('America/Los_Angeles')
except Exception:   # no tz data on the machine: Pacific standard time, an hour off in summer, still one ledger per day
    _PT = datetime.timezone(datetime.timedelta(hours=-8))

ROOT = Path(os.environ.get('YT_QUOTA_DIR') or Path(__file__).resolve().parents[2] / 'data' / 'quota')
LIMIT = int(os.environ.get('YT_QUOTA_LIMIT', '10000'))
UNLOGGED = int(os.environ.get('YT_QUOTA_UNLOGGED', '2500'))          # reads and anything no job records
UNLOGGED_FLOOR = int(os.environ.get('YT_QUOTA_UNLOGGED_FLOOR', '500'))   # never assume less than this is unrecorded
POSTING_RESERVE = int(os.environ.get('YT_QUOTA_POSTING', '2500'))    # kept for posting until posting has used it
BULK_CAP = int(os.environ.get('YT_QUOTA_BULK', '4000'))              # all bulk jobs together, per quota day
FLAG_AT = 0.80

COST = {'videos.update': 50, 'thumbnails.set': 50, 'playlistItems.insert': 50, 'playlists.insert': 50,
        'commentThreads.insert': 50, 'captions.insert': 400, 'videos.insert': 1, 'list': 1}

# Bulk jobs and their daily share in units. A bulk job not named here gets OTHER_SHARE.
SHARE = {'ai-label': 3000,      # 60 label changes a day over all channels (was meant as 15 per channel a day)
         'playlists': 1000,     # 20 playlist adds a day; a normal day adds 9 to 12 new videos
         'flywheel': 250, 'first-comment': 250,
         'retitle': 400}        # 8 title changes a day (retitle.py campaign: old published videos, twice a day, 4 a run)
OTHER_SHARE = 250

_RUN = '%s-%s' % (os.environ.get('GITHUB_RUN_ID', 'local'), secrets.token_hex(3))
_mine = {}   # (kind, job) -> {'units': n, 'calls': {method: n}, 'path': Path}
_NAME = re.compile(r'(post|bulk|read)\.([a-z0-9-]+)\.(\d+)\.[A-Za-z0-9-]+\.json')


def day(now=None):
    """The YouTube quota day (Pacific date) as YYYY-MM-DD."""
    now = now or datetime.datetime.now(datetime.timezone.utc)
    return now.astimezone(_PT).strftime('%Y-%m-%d')


def _safe(job):
    return re.sub(r'[^a-z0-9-]+', '-', str(job).lower()).strip('-') or 'job'


def read(d=None):
    """{'post': {job: units}, 'bulk': {job: units}, 'read': {job: units}} for one quota day, from the file names."""
    out = {'post': {}, 'bulk': {}, 'read': {}}
    folder = ROOT / (d or day())
    if not folder.is_dir(): return out
    for p in folder.glob('*.json'):
        m = _NAME.fullmatch(p.name)
        if m: out[m.group(1)][m.group(2)] = out[m.group(1)].get(m.group(2), 0) + int(m.group(3))
    return out


def _sum(r):
    post, bulk, reads = sum(r['post'].values()), sum(r['bulk'].values()), sum(r.get('read', {}).values())
    kept = max(UNLOGGED - reads, UNLOGGED_FLOOR)   # what is still assumed unrecorded
    return {'post': post, 'bulk': bulk, 'reads': reads, 'unlogged': kept, 'recorded': post + bulk + reads,
            'estimate': post + bulk + reads + kept, 'limit': LIMIT, 'jobs': r}


def totals(d=None):
    return _sum(read(d))


def spend(job, method, n=1, bulk=False):
    """Record n successful calls. Never raises and never refuses: recording must not break a post.
    A list call ('list') is filed as a read, whoever made it: reads have their own allowance (see READS above)."""
    try:
        units = COST.get(method, 1) * int(n)
        if units <= 0: return 0
        key = ('read' if method == 'list' else 'bulk' if bulk else 'post', _safe(job))
        rec = _mine.setdefault(key, {'units': 0, 'calls': {}, 'path': None, 'day': day()})
        rec['units'] += units; rec['calls'][method] = rec['calls'].get(method, 0) + int(n)
        folder = ROOT / rec['day']; folder.mkdir(parents=True, exist_ok=True)
        new = folder / ('%s.%s.%d.%s.json' % (key[0], key[1], rec['units'], _RUN))
        new.write_text(json.dumps({'job': key[1], 'kind': key[0], 'units': rec['units'], 'calls': rec['calls'], 'run': _RUN,
                                   'at': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}, indent=1) + '\n')
        if rec['path'] and rec['path'] != new:
            try: rec['path'].unlink()
            except OSError: pass
        rec['path'] = new
        return units
    except Exception as e:
        print('   quota ledger skipped:', str(e)[:120]); return 0


def allow(job, method, n=1):
    """(ok, why) for a BULK job about to make n paid calls. Posting never calls this."""
    job = _safe(job); units = COST.get(method, 1) * int(n)
    t = totals(); mine = t['jobs']['bulk'].get(job, 0); share = SHARE.get(job, OTHER_SHARE)
    if mine + units > share:
        return False, '%s has used %d of its %d units for quota day %s' % (job, mine, share, day())
    if t['bulk'] + units > BULK_CAP:
        return False, 'bulk jobs have used %d of their %d units for quota day %s' % (t['bulk'], BULK_CAP, day())
    kept = max(0, POSTING_RESERVE - t['post'])
    if t['recorded'] + units > LIMIT - t['unlogged'] - kept:
        return False, '%d units recorded; %d are kept for posting and %d for unrecorded reads (limit %d)' % (t['recorded'], kept, t['unlogged'], LIMIT)
    return True, ''


def bulk(job, method, n=1):
    """allow() and, when refused, print the QUOTA WAIT line the doctor and care.py know. Returns True when the call may go."""
    ok, why = allow(job, method, n)
    if not ok: print('QUOTA WAIT %s: %s. It continues on the next quota day (midnight Pacific).' % (_safe(job), why))
    return ok


def method_of(url, http_method=None, has_body=False):
    """Which paid YouTube method one HTTP call is, or None when it costs nothing we count (token calls, the bytes of a
    resumable upload, downloads, anything that is not the YouTube Data API)."""
    u = str(url); m = (http_method or ('POST' if has_body else 'GET')).upper()
    if 'googleapis.com' not in u or '/youtube/v3/' not in u: return None
    path = u.split('?', 1)[0]
    if '/upload/youtube/v3/videos' in path: return 'videos.insert' if m == 'POST' and 'upload_id=' not in u else None
    if path.endswith('/thumbnails/set'): return 'thumbnails.set'
    if path.endswith('/captions'): return 'captions.insert' if m == 'POST' else 'list' if m == 'GET' else None
    if m == 'GET': return 'list'
    if '/upload/' in path: return None
    last = path.rstrip('/').rsplit('/', 1)[-1]
    if m == 'PUT' and last == 'videos': return 'videos.update'
    if m == 'POST' and last in ('playlistItems', 'playlists', 'commentThreads'): return last + '.insert'
    return None


def seen(job, url, http_method=None, has_body=False, reads_only=False, bulk=False):
    """Record one SUCCESSFUL HTTP call, worked out from its URL. Put it in a script's own http helper.
    reads_only=True records list calls only: for scripts whose paid calls are already recorded by hand (no double count).
    Never raises."""
    try:
        m = method_of(url, http_method, has_body)
        if m and (m == 'list' or not reads_only): return spend(job, m, bulk=bulk)
    except Exception as e:
        print('   quota ledger skipped:', str(e)[:120])
    return 0


def status_line(names_and_units=None, d=None):
    """One line for STATUS-NOW.md, and whether it is a flag. names_and_units: file names of the day folder (the status page
    reads them with one directory listing); None reads the local folder."""
    d = d or day()
    if names_and_units is None:
        t = totals(d)
    else:
        r = {'post': {}, 'bulk': {}, 'read': {}}
        for name in names_and_units:
            m = _NAME.fullmatch(name)
            if m: r[m.group(1)][m.group(2)] = r[m.group(1)].get(m.group(2), 0) + int(m.group(3))
        t = _sum(r)
    pct = 100.0 * t['estimate'] / t['limit']
    top = sorted([(u, j) for k in ('post', 'bulk') for j, u in t['jobs'][k].items()], reverse=True)[:3]
    line = ('YouTube API quota, day %s (Pacific): %d units recorded (posting %d, bulk jobs %d, reads %d) + %d kept for unrecorded reads '
            '= about %.0f%% of %d.%s' % (d, t['recorded'], t['post'], t['bulk'], t['reads'], t['unlogged'], pct, t['limit'],
                                        ' Biggest: ' + ', '.join('%s %d' % (j, u) for u, j in top) + '.' if top else ''))
    return line, pct >= FLAG_AT * 100


if __name__ == '__main__':
    print(status_line()[0])
