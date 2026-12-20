"""E6 GOAL TRACKER (2026-12-20 3:4x PM CT): per channel, how far from YouTube's earning thresholds, from real API numbers.

Thresholds read on 2026-12-20 from Google's YPP page (support.google.com/youtube/answer/72851): 1,000 subscribers AND either
4,000 public watch hours in the last 12 months OR 10 million Shorts views in the last 90 days. YouTube's blog of Dec 2026 says new
channels need 8,000 watch hours in 365 days or 20 million Shorts views in 90 days from 2027-02-01 (the subscriber line not named there).
Numbers here are the Analytics API's views and minutes by content type (creatorContentType). YouTube's "qualified" counts in Studio
are a little lower (they drop some views), so Studio is the exact figure; this is the trend.
Needs each channel's key with yt-analytics.readonly; a key without it shows subscribers only and says so.
  python tools/goal_tracker.py docs/app/status/goals.json"""
import datetime, json, os, sys, urllib.parse, urllib.request

CH = [('ShelfMade', 'YT_REFRESH_TOKEN_SHELFMADE'), ('MindLore', 'YT_REFRESH_TOKEN_MINDLORE'), ('Doodles', 'YT_REFRESH_TOKEN_DOODLES'),
      ('How It Ticks', 'YT_REFRESH_TOKEN_HOWITTICKS'), ('Geary Town', 'YT_REFRESH_TOKEN_GEARY')]
SUBS, HOURS, SHORTS = 1000, 4000, 10_000_000
RULE = ('Goal now: 1,000 subscribers and either 4,000 long-video watch hours in 12 months or 10 million Shorts views in 90 days. '
        'From Feb 1 2027 new channels need 8,000 hours or 20 million Shorts views. Studio\'s qualified counts are a little lower.')


def call(url, data=None, tok=None):
    h = {'Authorization': 'Bearer ' + tok} if tok else {'Content-Type': 'application/x-www-form-urlencoded'}
    with urllib.request.urlopen(urllib.request.Request(url, data, h), timeout=30) as r: return json.load(r)


def access(env):
    body = urllib.parse.urlencode({'client_id': os.environ['YT_CLIENT_ID'], 'client_secret': os.environ['YT_CLIENT_SECRET'],
                                   'refresh_token': os.environ[env], 'grant_type': 'refresh_token'}).encode()
    return call('https://oauth2.googleapis.com/token', body)['access_token']


def by_type(tok, days):
    end = datetime.date.today(); start = end - datetime.timedelta(days=days)
    q = urllib.parse.urlencode({'ids': 'channel==MINE', 'startDate': start.isoformat(), 'endDate': end.isoformat(),
                                'metrics': 'views,estimatedMinutesWatched', 'dimensions': 'creatorContentType'})
    out = {}
    rep = call('https://youtubeanalytics.googleapis.com/v2/reports?' + q, tok=tok)
    print('RAW', days, 'days', json.dumps(rep.get('rows'))[:300])   # 2026-12-20: first run read 0 everywhere; show what YouTube sent
    for row in rep.get('rows') or []:
        k = ''.join(ch for ch in str(row[0]).upper() if ch.isalpha())   # SHORTS / shorts, VIDEO_ON_DEMAND / videoOnDemand
        out[{'VIDEOONDEMAND': 'VIDEO_ON_DEMAND'}.get(k, k)] = {'views': int(row[1]), 'minutes': int(row[2])}
    return out


def nf(n): return '{:,}'.format(int(n))


def one(name, env):
    if not os.environ.get(env): return {'name': name, 'line': 'no key in this repo', 'ok': False}
    try:
        tok = access(env)
        st = call('https://www.googleapis.com/youtube/v3/channels?part=statistics&mine=true', tok=tok)['items'][0]['statistics']
        subs = int(st.get('subscriberCount', 0))
    except Exception as e:
        return {'name': name, 'line': 'could not read: ' + str(e)[:80], 'ok': False}
    c = {'name': name, 'subscribers': subs, 'ok': True}
    try:
        y, q = by_type(tok, 365), by_type(tok, 90)
    except Exception as e:
        c['line'] = '%s of %s subscribers. Watch hours and Shorts views need the Analytics permission on this key (%s).' % (nf(subs), nf(SUBS), str(e)[:40])
        c['lever'] = 'sign in again with Analytics allowed'; return c
    hours = y.get('VIDEO_ON_DEMAND', {}).get('minutes', 0) / 60.0
    shorts = q.get('SHORTS', {}).get('views', 0)
    c.update({'long_hours_365d': round(hours, 1), 'shorts_views_90d': shorts})
    ph, ps, pu = hours / HOURS, shorts / SHORTS, min(1.0, subs / SUBS)
    c['line'] = '%s of %s subscribers (%d%%). Path A: %s of %s long-video watch hours, 12 months (%d%%). Path B: %s of %s Shorts views, 90 days (%d%%).' % (
        nf(subs), nf(SUBS), pu * 100, nf(hours), nf(HOURS), ph * 100, nf(shorts), '10 million', ps * 100)
    path = 'long videos (watch hours)' if ph >= ps else 'Shorts (views)'
    c['lever'] = ('subscribers first (%s more), then ' % nf(SUBS - subs) if subs < SUBS else '') + path + ', the path furthest along'
    return c


def main(out):
    res = {'at': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'rule': RULE,
           'channels': [one(n, e) for n, e in CH] + [{'name': 'Eri-Doodles', 'line': 'no channel yet', 'ok': False}]}
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
    json.dump(res, open(out, 'w'), indent=1, ensure_ascii=False)
    for c in res['channels']: print('GOAL', c['name'], '|', c['line'], '|', c.get('lever', ''))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'docs/app/status/goals.json')
