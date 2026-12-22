"""Daily playlist keeper (GitHub, no Mac). Per channel keeps two playlists up to date: '<Channel> | Full videos' and '<Channel> | Shorts'.
Idempotent: creates a playlist when missing, adds only videos not in it yet (cap per run keeps the daily YouTube quota safe)."""
import json, os, re, sys, urllib.request, urllib.parse, urllib.error
CID, SEC = os.environ.get('YT_CLIENT_ID', ''), os.environ.get('YT_CLIENT_SECRET', '')
CAP = int(os.environ.get('PLAYLIST_ADDS', '60'))
API = 'https://www.googleapis.com/youtube/v3/'
# 2026-12-21 QUOTA BUDGET (systems/shared/yt_quota.py): every add (50 units) asks the shared daily budget first. CAP=60 adds
# was 3,000 units in one run with nothing counted across jobs. A refused add waits for the next quota day.
try:
    from systems.shared import yt_quota as Q
except Exception:   # the budget must never stop the job from starting
    Q = None


def _may(method='playlistItems.insert'):
    return Q is None or Q.bulk('playlists', method)


def _spent(method='playlistItems.insert'):
    if Q is not None: Q.spend('playlists', method, bulk=True)


# 2026-12-21 8:52 PM CT: YouTube's own "reason" is read from the error, in full. Before, the error was cut at 150 characters,
# so run 50915721310 (all three channels HTTP 403) showed only "The request cannot be comp" and nobody could tell a used-up
# daily quota from a lost permission. A used-up quota is not a fault of this job: it waits for the next quota day (midnight
# Pacific) and says so, without an alert. Every other 403 still fails loudly.
QUOTA_REASONS = {'quotaExceeded', 'dailyLimitExceeded', 'rateLimitExceeded', 'userRateLimitExceeded'}


class QuotaOut(Exception):
    pass


def reason(raw):
    """(reason, message) from a YouTube error body; ('', '') when it is not the usual JSON."""
    try:
        e = json.loads(raw).get('error', {})
        errs = e.get('errors') or [{}]
        return str(errs[0].get('reason') or ''), re.sub(r'<[^>]+>', '', str(e.get('message') or ''))
    except (ValueError, AttributeError, IndexError):
        return '', ''


def call(tok, path, body=None):
    req = urllib.request.Request(API + path, json.dumps(body).encode() if body is not None else None,
                                 {'Authorization': 'Bearer ' + tok, 'Content-Type': 'application/json'})
    for n in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                out = json.load(r)
            if body is None and Q: Q.spend('playlists', 'list')   # 2026-12-21 9:50 PM CT: list calls (1 unit) go in the quota ledger as reads; paid calls are recorded where they are made
            return out
        except urllib.error.HTTPError as e:
            if e.code == 404 and n < 3 and 'playlistId' in path or e.code in (500, 503) and n < 3:
                import time; time.sleep(5); continue   # a just-created playlist needs a moment before YouTube finds it
            raw = e.read().decode('utf8', 'ignore')
            why, msg = reason(raw)
            if e.code == 403 and why in QUOTA_REASONS:
                raise QuotaOut('%s -> HTTP 403 %s: %s' % (path.split('&')[0][:60], why, msg[:160]))
            raise RuntimeError('%s -> HTTP %s %s: %s' % (path.split('&')[0][:60], e.code, why or 'no reason given', (msg or raw)[:200]))


def pages(tok, path):
    out, tk = [], ''
    while True:
        r = call(tok, path + tk)
        out += r.get('items', [])
        if not r.get('nextPageToken'):
            return out
        tk = '&pageToken=' + r['nextPageToken']


def secs(d):
    """ISO 8601 length in seconds, or None when YouTube has no length yet.
    2026-12-10: 'P0D' (a scheduled or still processing upload) and day lengths like 'P1DT2H' crashed the whole channel run every day since 2026-12-04."""
    m = re.fullmatch(r'P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?', d or '')
    if not m:
        return None
    total = int(m.group(1) or 0) * 86400 + int(m.group(2) or 0) * 3600 + int(m.group(3) or 0) * 60 + int(m.group(4) or 0)
    return total or None


def run(b, budget):
    d = urllib.parse.urlencode({'client_id': CID, 'client_secret': SEC, 'refresh_token': os.environ['YT_REFRESH_TOKEN_' + b.upper()], 'grant_type': 'refresh_token'}).encode()
    tok = json.load(urllib.request.urlopen(urllib.request.Request('https://oauth2.googleapis.com/token', d), timeout=60))['access_token']
    ch = call(tok, 'channels?part=contentDetails,snippet&mine=true')['items'][0]
    name = ch['snippet']['title']
    ids = [i['contentDetails']['videoId'] for i in pages(tok, 'playlistItems?part=contentDetails&maxResults=50&playlistId=' + ch['contentDetails']['relatedPlaylists']['uploads'])]
    vids = {}
    for i in range(0, len(ids), 50):
        for v in call(tok, 'videos?part=contentDetails&id=' + ','.join(ids[i:i + 50]))['items']:
            n = secs(v.get('contentDetails', {}).get('duration'))
            if n is None:
                continue   # no length yet: it is sorted on a later day
            vids[v['id']] = 'Shorts' if n <= 180 else 'Full videos'
    # 2026-12-20 SERIES (studio idea B2): Shorts titled "<Author>: ... (Part k/n)" get one playlist per author series,
    # "<Author> in <n> parts | <Channel>", in part order. Titles are read with snippet (scheduled ones included).
    series = {}
    for i in range(0, len(ids), 50):
        for v in call(tok, 'videos?part=snippet&id=' + ','.join(ids[i:i + 50]))['items']:
            m = re.search(r'\(Part (\d+)/(\d+)\)', v['snippet'].get('title', ''))
            if m:
                who = v['snippet']['title'].split(':', 1)[0].strip()
                series.setdefault((who, int(m.group(2))), []).append((int(m.group(1)), v['id']))
    have = {p['snippet']['title']: p['id'] for p in pages(tok, 'playlists?part=snippet&mine=true&maxResults=50')}
    added = 0
    for kind in ('Full videos', 'Shorts'):
        title = '%s | %s' % (name, kind)
        want = [v for v in ids if vids.get(v) == kind]
        if not want:
            continue
        fresh = title not in have
        if fresh:
            if not _may('playlists.insert'): budget = 0; continue
            have[title] = call(tok, 'playlists?part=snippet,status', {'snippet': {'title': title, 'description': '%s: %s' % (name, kind)}, 'status': {'privacyStatus': 'public'}})['id']; _spent('playlists.insert')
            print(b, 'created playlist', title)
        pid = have[title]
        inpl = set() if fresh else {i['contentDetails']['videoId'] for i in pages(tok, 'playlistItems?part=contentDetails&maxResults=50&playlistId=' + pid)}
        for v in want:
            if v in inpl or budget <= 0:
                continue
            if not _may(): budget = 0; continue
            try:
                call(tok, 'playlistItems?part=snippet', {'snippet': {'playlistId': pid, 'resourceId': {'kind': 'youtube#video', 'videoId': v}}})
                added += 1; budget -= 1; _spent()
            except QuotaOut:
                raise
            except Exception as e:
                print(b, 'skip', v, str(e)[:100])
    for (who, n), parts in series.items():
        title = '%s in %d parts | %s' % (who, n, name)
        try:
            fresh = title not in have
            if fresh:
                have[title] = call(tok, 'playlists?part=snippet,status', {'snippet': {'title': title, 'description': '%s: %d ideas from one book, in order.' % (who, n)}, 'status': {'privacyStatus': 'public'}})['id']
                print(b, 'created series playlist', title)
            pid = have[title]
            inpl = set() if fresh else {i['contentDetails']['videoId'] for i in pages(tok, 'playlistItems?part=contentDetails&maxResults=50&playlistId=' + pid)}
            for k, v in sorted(parts):
                if v in inpl or budget <= 0: continue
                if not _may(): budget = 0; continue
                call(tok, 'playlistItems?part=snippet', {'snippet': {'playlistId': pid, 'resourceId': {'kind': 'youtube#video', 'videoId': v}}})
                added += 1; budget -= 1; _spent()
        except QuotaOut:
            raise
        except Exception as e:
            print(b, 'series playlist skip', title, str(e)[:100])
    print(b, 'added', added, 'videos')
    return budget


if __name__ == '__main__':
    bad, waits, budget = [], [], CAP
    for b in ('mindlore', 'shelfmade', 'doodles'):
        try:
            budget = run(b, budget)
        except QuotaOut as e:
            waits.append('%s: %s' % (b, e))
        except Exception as e:
            bad.append('%s: %s' % (b, str(e)[:300]))
    open('alert.md', 'w').write('\n'.join('- ' + x for x in bad))
    open('wait.md', 'w').write('\n'.join('- ' + x for x in waits))   # the workflow keeps an open alert open while this is not empty
    for w in waits:
        print('QUOTA WAIT', w, flush=True)
    if waits:
        print('::notice::YouTube daily quota is used up for %d channel(s). Playlists catch up on the next run after midnight Pacific. Nothing is lost: the job only adds what is missing.' % len(waits))
    if bad:
        print('PROBLEMS', bad); sys.exit(1)
