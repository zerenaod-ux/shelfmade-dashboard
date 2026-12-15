"""Public YouTube numbers with no API key (owner request 2026-12-14, 8:26 PM CT).

Why: How It Ticks has no YouTube API token in this repo, so the Studio app showed it differently from the other systems.
YouTube's public channel feed (feeds/videos.xml) gives each of the newest 15 videos with exact views, likes
(starRating count) and publish time. The public channel page gives the subscriber count. Older videos keep their last
known numbers; if a watch page is reachable their views and likes are refreshed too. No Buffer calls (rate limited).

Writes:
  data/analytics/howitticks.json   same shape as the other systems' analytics files (Home card, Best this week)
  data/scorecard/samples.json      every reading per video, so the 24 hour number can be taken
  docs/app/scorecard.json          the Studio "First 24 hours" card: views and likes at 24 hours per new video

Numbers a public page does not give are left out and said so, never guessed. TikTok and Instagram do not publish
per video numbers without sign-in, so the scorecard is YouTube only and says that.
"""
import datetime as dt
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

B = Path(__file__).resolve().parent
CHANNELS = {  # system key -> YouTube channel id (public, from the channel page on 2026-12-14)
    'howitticks': 'UCXjX-Qu_SeFJN-oV4C2JjSQ',
    'shelfmade': 'UCI4dLh_Uz4HrNq7NOetzbxQ',
    'mindlore': 'UC0HKWwSPFOSG12--0dtp5Zw',
    'doodles': 'UCETrxRe0L8j8_fWRERAP-7w',
    'gearytown': 'UCj9nEDXYrXoy4jGYrs9PRNA',   # kids channel, 2026-12-14
}
HANDLES = {'howitticks': '@HowItTicks-p2v', 'shelfmade': '@shelfmadedaily', 'mindlore': '@mindloredaily', 'doodles': '@AnimationDoodles-h8e', 'gearytown': '@GearyTown'}
NAMES = {'howitticks': 'How It Ticks', 'shelfmade': 'ShelfMade', 'mindlore': 'MindLore', 'doodles': 'AnimationDoodles', 'gearytown': 'Geary Town'}
UA = {'User-Agent': 'Mozilla/5.0 (Studio stats; +https://github.com/zerenaod-ux/shelfmade-dashboard)', 'Accept-Language': 'en-US,en;q=0.9'}
CE_RAW = 'https://raw.githubusercontent.com/zerenaod-ux/content-engine/main/'


def get(url, timeout=20):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode('utf-8', 'replace')


def load(p, d):
    try:
        return json.loads(Path(p).read_text())
    except Exception:
        return d


def parse_feed(xml):
    """Videos in a YouTube channel feed: id, title, published, views, likes."""
    out = []
    for e in re.findall(r'<entry>(.*?)</entry>', xml, re.S):
        vid = re.search(r'<yt:videoId>([\w-]{11})</yt:videoId>', e)
        if not vid:
            continue
        title = re.search(r'<title>(.*?)</title>', e, re.S)
        pub = re.search(r'<published>([^<]+)</published>', e)
        views = re.search(r'<media:statistics views="(\d+)"', e)
        likes = re.search(r'<media:starRating count="(\d+)"', e)
        t = (title.group(1) if title else '').replace('&amp;', '&').replace('&quot;', '"').replace('&#39;', "'")
        out.append({'id': vid.group(1), 'title': t, 'published': pub.group(1) if pub else None,
                    'views': int(views.group(1)) if views else None, 'likes': int(likes.group(1)) if likes else None})
    return out


def parse_subs(html):
    m = re.search(r'"subscriberCountText":\{"accessibility":\{"accessibilityData":\{"label":"([\d.,]+[KM]?) subscribers?"', html) or \
        re.search(r'([\d.,]+[KM]?) subscribers?"', html)
    if not m:
        return None
    s = m.group(1).replace(',', '')
    mult = 1000 if s.endswith('K') else 1000000 if s.endswith('M') else 1
    try:
        return str(int(float(s.rstrip('KM')) * mult))
    except ValueError:
        return None


def parse_watch(html):
    v = re.search(r'"viewCount":"(\d+)"', html)
    lk = re.search(r'along with ([\d,]+) other', html)
    return (int(v.group(1)) if v else None, int(lk.group(1).replace(',', '')) if lk else None)


def shorts_ids(html):
    return list(dict.fromkeys(re.findall(r'"videoId":"([\w-]{11})"', html)))


def style_maps():
    """title -> style ('3D', 'Creative') for the new looks; everything else is the older style."""
    maps = {'howitticks': {}, 'mindlore': {}, 'shelfmade': {}, '@times': []}
    try:
        vids = json.loads(get(CE_RAW + 'data/scenes/videos.json'))
        rep = json.loads(get(CE_RAW + 'data/scenes/publishing-status.json'))
        three = {v['tag'] for v in vids if str(v.get('topic_key') or '').endswith('-3d')}
        for s in rep.get('saved') or []:
            if s.get('tag') in three and s.get('title'):
                maps['howitticks'][norm(s['title'])] = '3D'
        for v in vids:
            if v.get('tag') in three and v.get('title'):
                maps['howitticks'][norm(v['title'])] = '3D'
        # YouTube titles are often rewritten at publish time, so also match on the booked YouTube time.
        done = json.loads(get(CE_RAW + 'publish/state.json')).get('done') or {}
        for key, r in done.items():
            if key.endswith('/youtube') and key.split('/')[0] in three and (r or {}).get('due'):
                maps['@times'].append(('howitticks', ts(r['due']), '3D'))
    except Exception as e:  # noqa: BLE001
        print('style map for How It Ticks unavailable:', e)
    for brand, files, states in (('mindlore', ['approved-mindlore.json', 'approved-mlfull.json'], ['state-mindlore.json', 'state-mlfull.json']),
                                 ('shelfmade', ['approved.json', 'approved-shfull.json'], ['state.json', 'state-shfull.json'])):
        done = {}
        for f in states:
            done.update(load(B / 'publish' / f, {}).get('done') or {})
        for f in files:
            a = load(B / 'publish' / f, {})
            items = a.get('items') or []
            for i in (items if isinstance(items, list) else items.values()):
                if isinstance(i, dict) and i.get('style') == 'creative' and i.get('title'):
                    maps[brand][norm(i['title'])] = 'Creative'
                    r = done.get(i.get('id') or '') or {}
                    if 'youtube' in str(i.get('id')) and r.get('due'):
                        maps['@times'].append((brand, ts(r['due']), 'Creative'))
    for t in load(B / 'data' / 'mindlore' / 'creative-titles.json', []):
        maps['mindlore'][norm(t if isinstance(t, str) else t.get('title', ''))] = 'Creative'
    return maps


def ts(iso):
    return dt.datetime.fromisoformat(str(iso).replace('Z', '+00:00')).timestamp()


def style_by_time(styles, system, published):
    """Style of the booked YouTube slot within 20 minutes of the publish time, or ''."""
    try:
        t = ts(published)
    except Exception:  # noqa: BLE001
        return ''
    for sysk, due, style in styles.get('@times', []):
        if sysk == system and abs(due - t) <= 20 * 60:
            return style
    return ''


def norm(t):
    return re.sub(r'[^a-z0-9 ]', '', str(t).lower()).strip()


def value_at(samples, published, hours=24):
    """Views and likes at `hours` after publishing, from readings taken before and after that time (straight line between
    them). None when no reading exists after that time yet, or the first reading came more than 12 hours late."""
    if not published:
        return None
    t0 = dt.datetime.fromisoformat(published.replace('Z', '+00:00')).timestamp()
    target = t0 + hours * 3600
    pts = sorted((dt.datetime.fromisoformat(s[0]).timestamp(), s[1], s[2]) for s in samples if s[1] is not None)
    after = [p for p in pts if p[0] >= target]
    if not after:
        return None
    a = after[0]
    before = [p for p in pts if p[0] < target]
    b = before[-1] if before else (t0, 0, 0)
    if a[0] - target > 12 * 3600:
        return None
    span = max(a[0] - b[0], 1)
    f = (target - b[0]) / span
    views = round(b[1] + (a[1] - b[1]) * f)
    likes = None if a[2] is None or b[2] is None else round(b[2] + (a[2] - b[2]) * f)
    return {'views': views, 'likes': likes}


def main():
    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    stamp = now.isoformat()
    samples = load(B / 'data' / 'scorecard' / 'samples.json', {})
    styles = style_maps()
    problems = []
    hit_store = load(B / 'data' / 'analytics' / 'howitticks.json', {})
    known = {v['id']: v for v in hit_store.get('videos', [])}
    for sysk, cid in CHANNELS.items():
        try:
            feed = parse_feed(get('https://www.youtube.com/feeds/videos.xml?channel_id=' + cid))
        except Exception as e:  # noqa: BLE001
            problems.append('%s feed unavailable (%s)' % (NAMES[sysk], e))
            continue
        for v in feed:
            rec = samples.setdefault(v['id'], {'system': sysk, 'title': v['title'], 'published': v['published'], 'samples': []})
            rec['title'], rec['published'] = v['title'], v['published']
            rec['style'] = styles.get(sysk, {}).get(norm(v['title'])) or style_by_time(styles, sysk, v['published']) or rec.get('style') or ''
            rec['samples'].append([stamp, v['views'], v['likes']])
            rec['samples'] = rec['samples'][-40:]
            if sysk == 'howitticks':
                k = known.setdefault(v['id'], {'id': v['id'], 'privacy': 'public', 'comments': 0})
                k.update(title=v['title'], published=v['published'], views=v['views'] or 0, likes=v['likes'] or 0)
        time.sleep(1)
    # How It Ticks: also the older Shorts (beyond the newest 15 in the feed) and the subscriber count
    try:
        page = get('https://www.youtube.com/%s/shorts' % HANDLES['howitticks'])
        subs = parse_subs(page)
        if subs:
            hit_store['subscribers'] = subs
        for vid in shorts_ids(page)[:60]:
            if vid in known and (known[vid].get('_checked') or '')[:10] == stamp[:10]:
                continue
            try:
                views, likes = parse_watch(get('https://www.youtube.com/watch?v=' + vid))
            except Exception:  # noqa: BLE001
                continue
            k = known.setdefault(vid, {'id': vid, 'privacy': 'public', 'comments': 0})
            if views is not None:
                k['views'] = views
            if likes is not None:
                k['likes'] = likes
            k['_checked'] = stamp
            if not k.get('title'):
                t = re.search(r'<title>(.*?) - YouTube</title>', get('https://www.youtube.com/watch?v=' + vid) or '')
                k['title'] = t.group(1) if t else vid
            time.sleep(0.7)
    except Exception as e:  # noqa: BLE001
        problems.append('How It Ticks channel page unavailable (%s)' % e)
    # Geary Town (2026-12-14): subscribers and the public feed numbers for its Studio card
    try:
        gt = {'brand': 'gearytown', 'channel': 'Geary Town', 'collected': stamp[:10], 'note': 'Public YouTube numbers (no API key).',
              'subscribers': parse_subs(get('https://www.youtube.com/%s' % HANDLES['gearytown'])),
              'videos': [{'id': v['id'], 'title': v['title'], 'published': v['published'], 'views': v['views'] or 0, 'likes': v['likes'] or 0}
                         for v in parse_feed(get('https://www.youtube.com/feeds/videos.xml?channel_id=' + CHANNELS['gearytown']))]}
        (B / 'data' / 'analytics').mkdir(parents=True, exist_ok=True)
        (B / 'data' / 'analytics' / 'gearytown.json').write_text(json.dumps(gt, indent=1))
    except Exception as e:  # noqa: BLE001
        problems.append('Geary Town channel page unavailable (%s)' % e)
    hit_store.update(brand='howitticks', channel='How It Ticks', collected=stamp[:10],
                     note='Public YouTube numbers (no API key): channel feed and public pages.', videos=list(known.values()))
    (B / 'data' / 'analytics').mkdir(parents=True, exist_ok=True)
    (B / 'data' / 'analytics' / 'howitticks.json').write_text(json.dumps(hit_store, indent=1))
    (B / 'data' / 'scorecard').mkdir(parents=True, exist_ok=True)
    cutoff = (now - dt.timedelta(days=21)).timestamp()
    samples = {k: v for k, v in samples.items() if not v.get('published') or
               dt.datetime.fromisoformat(v['published'].replace('Z', '+00:00')).timestamp() > cutoff}
    (B / 'data' / 'scorecard' / 'samples.json').write_text(json.dumps(samples, indent=1))
    rows = []
    for vid, r in samples.items():
        at = value_at(r['samples'], r.get('published'))
        age_h = (now.timestamp() - dt.datetime.fromisoformat(r['published'].replace('Z', '+00:00')).timestamp()) / 3600 if r.get('published') else None
        last = r['samples'][-1] if r['samples'] else None
        rows.append({'id': vid, 'system': r['system'], 'title': r['title'], 'published': r['published'], 'style': r.get('style') or '',
                     'views24': at['views'] if at else None, 'likes24': at['likes'] if at else None,
                     'views_now': last[1] if last else None, 'likes_now': last[2] if last else None, 'age_h': round(age_h, 1) if age_h is not None else None})
    rows.sort(key=lambda x: x['published'] or '', reverse=True)
    groups = {}
    for x in rows:
        if x['views24'] is None:
            continue
        g = groups.setdefault(x['system'], {})
        s = g.setdefault(x['style'] or 'Older style', {'videos': 0, 'views24': 0, 'likes24': 0})
        s['videos'] += 1
        s['views24'] += x['views24']
        s['likes24'] += x['likes24'] or 0
    for g in groups.values():
        for s in g.values():
            s['avg_views24'] = round(s['views24'] / s['videos'])
            s['avg_likes24'] = round(s['likes24'] / s['videos'], 1)
    out = {'updated': stamp, 'source': 'YouTube public channel feeds (no sign-in). Readings every 6 hours; the 24 hour value is taken between the readings before and after.',
           'not_available': 'TikTok and Instagram do not publish per-video numbers without sign-in, so this card is YouTube only. Geary Town is not set up yet.',
           'problems': problems, 'groups': groups, 'videos': rows[:60]}
    (B / 'docs' / 'app').mkdir(parents=True, exist_ok=True)
    (B / 'docs' / 'app' / 'scorecard.json').write_text(json.dumps(out, indent=1))
    print('videos', len(rows), 'with 24h value', sum(1 for x in rows if x['views24'] is not None), 'problems', problems)
    return 0


if __name__ == '__main__':
    sys.exit(main())
