"""VARIETY AUDIT (owner 2026-12-20 2:49 PM CT: "all the hundreds of videos look like one video").
Reads each channel's last N uploads from YouTube (titles, length, the cover YouTube shows), splits Shorts from long videos,
and measures how alike the covers are (perceptual hash, 64-bit DCT pHash: Hamming distance 0 = same picture, about 32 =
unrelated) and how alike the titles are (shared topic words; same first two words). Report only. Writes one JSON.
  python tools/variety_audit.py out.json   (env YT_CLIENT_ID, YT_CLIENT_SECRET and YT_REFRESH_TOKEN_<BRAND>)"""
import io, itertools, json, os, re, sys, time, urllib.parse, urllib.request
CHANNELS = {'shelfmade': 'UCI4dLh_Uz4HrNq7NOetzbxQ', 'howitticks': 'UCXjX-Qu_SeFJN-oV4C2JjSQ', 'geary': 'UCj9nEDXYrXoy4jGYrs9PRNA',
            'mindlore': None, 'doodles': None}
N = int(os.environ.get('VARIETY_N', '15'))


def access(env):
    tok = os.environ.get(env)
    if not tok: return None
    body = urllib.parse.urlencode({'client_id': os.environ['YT_CLIENT_ID'], 'client_secret': os.environ['YT_CLIENT_SECRET'],
                                   'refresh_token': tok, 'grant_type': 'refresh_token'}).encode()
    return json.load(urllib.request.urlopen('https://oauth2.googleapis.com/token', body, timeout=60))['access_token']


def api(path, tok):
    req = urllib.request.Request('https://www.googleapis.com/youtube/v3/' + path, headers={'Authorization': 'Bearer ' + tok})
    return json.load(urllib.request.urlopen(req, timeout=60))


def seconds(iso):
    m = re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', iso or '')
    return sum(int(x or 0) * k for x, k in zip(m.groups(), (3600, 60, 1))) if m else 0


def phash(img_bytes):
    """64-bit DCT perceptual hash of the picture (the standard pHash): resize to 32x32 grey, DCT, top-left 8x8 above median."""
    from PIL import Image
    import numpy as np
    im = Image.open(io.BytesIO(img_bytes)).convert('L').resize((32, 32), Image.LANCZOS)
    a = np.asarray(im, dtype=float)
    n = 32; k = np.arange(n)
    C = np.cos(np.pi * (2 * k[None, :] + 1) * k[:, None] / (2 * n))
    d = C @ a @ C.T
    low = d[:8, :8].flatten(); med = np.median(low[1:])
    return int(''.join('1' if v > med else '0' for v in low), 2)


def ham(a, b): return bin(a ^ b).count('1')


STOP = set('how why what when the a an to of and in on for your you is it its at my our with by from up out over into get gets be are '
           'was were do does can makes make made feel that this than one so without leo mia'.split())


def words(t):
    t = re.sub(r'\|.*$', '', t or ''); t = re.sub(r'#\w+', '', t)
    t = re.sub(r"^[A-Z][\w.' -]{1,30}:\s*", '', t)
    return [w for w in re.findall(r"[a-z']+", t.lower()) if w not in STOP and len(w) > 2]


def opening(t):
    t = re.sub(r'[^\w\s]', ' ', re.sub(r"^[A-Z][\w.' -]{1,30}:\s*", '', t or '')).lower().split()
    return ' '.join(t[:2])


def stats(vids):
    hs = [v['phash'] for v in vids if v.get('phash') is not None]
    pairs = [ham(a, b) for a, b in itertools.combinations(hs, 2)]
    tw = [set(words(v['title'])) for v in vids]
    jac = [len(a & b) / max(1, len(a | b)) for a, b in itertools.combinations(tw, 2)]
    ops = [opening(v['title']) for v in vids]
    top = max(set(ops), key=ops.count) if ops else ''
    return {'n': len(vids),
            'cover_hamming_median': sorted(pairs)[len(pairs) // 2] if pairs else None,
            'cover_hamming_min': min(pairs) if pairs else None,
            'cover_pairs_under_10': sum(1 for p in pairs if p < 10), 'cover_pairs': len(pairs),
            'title_word_overlap_mean': round(sum(jac) / len(jac), 3) if jac else None,
            'most_common_opening': top, 'most_common_opening_count': ops.count(top) if ops else 0,
            'videos': [{k: v[k] for k in ('id', 'title', 'seconds', 'cover', 'published')} for v in vids]}


def main(out):
    keys = {b: access('YT_REFRESH_TOKEN_' + b.upper()) for b in ('shelfmade', 'mindlore', 'doodles', 'howitticks')}
    any_tok = next(t for t in keys.values() if t)
    res = {'read_at': time.strftime('%Y-%m-%dT%H:%MZ', time.gmtime()), 'metric': 'cover: pHash Hamming distance 0-64 (lower = more alike); titles: shared topic words (Jaccard 0-1)', 'channels': {}}
    for brand in ('shelfmade', 'mindlore', 'howitticks', 'doodles', 'geary'):
        tok = keys.get(brand) or any_tok
        try:
            q = 'channels?part=contentDetails,snippet&' + ('id=' + CHANNELS[brand] if CHANNELS.get(brand) and not keys.get(brand) else 'mine=true')
            ch = api(q, tok)['items'][0]
            up = ch['contentDetails']['relatedPlaylists']['uploads']
            items = api('playlistItems?part=contentDetails&maxResults=50&playlistId=' + up, tok)['items']
            ids = [i['contentDetails']['videoId'] for i in items]
            vids = []
            for k in range(0, len(ids), 50):
                for v in api('videos?part=snippet,contentDetails,status&id=' + ','.join(ids[k:k + 50]), tok)['items']:
                    th = v['snippet'].get('thumbnails', {}); best = (th.get('shortsAspectRatio') or th.get('maxres') or th.get('high') or th.get('medium') or {}).get('url')
                    vids.append({'id': v['id'], 'title': v['snippet']['title'], 'seconds': seconds(v['contentDetails'].get('duration')),
                                 'cover': best, 'published': v['snippet'].get('publishedAt'), 'privacy': v['status'].get('privacyStatus'),
                                 'publishAt': v['status'].get('publishAt')})
            vids = [v for v in vids if v['privacy'] == 'public' or v.get('publishAt')]
            vids.sort(key=lambda v: v.get('publishAt') or v['published'] or '', reverse=True)
            for v in vids:
                try: v['phash'] = phash(urllib.request.urlopen(v['cover'], timeout=60).read()) if v['cover'] else None
                except Exception: v['phash'] = None
            shorts = [v for v in vids if v['seconds'] <= 180][:N]; longs = [v for v in vids if v['seconds'] > 180][:N]
            res['channels'][brand] = {'channel': ch['snippet']['title'], 'key': bool(keys.get(brand)), 'shorts': stats(shorts), 'long': stats(longs)}
        except Exception as e:
            res['channels'][brand] = {'error': str(e)[:200]}
    json.dump(res, open(out, 'w'), indent=1)
    for b, c in res['channels'].items():
        if 'error' in c: print(b, 'ERROR', c['error']); continue
        for kind in ('shorts', 'long'):
            s = c[kind]; print('%-10s %-6s n=%2d cover median %s min %s pairs<10: %s/%s | title overlap %s | top opening "%s" x%s' % (
                b, kind, s['n'], s['cover_hamming_median'], s['cover_hamming_min'], s['cover_pairs_under_10'], s['cover_pairs'],
                s['title_word_overlap_mean'], s['most_common_opening'], s['most_common_opening_count']))


if __name__ == '__main__':
    main(sys.argv[1])
