"""VARIETY GUARD (owner 2026-12-20 2:49 to 2:52 PM CT, all six channels, Shorts and long videos alike):
"they look like only one video, all the hundreds of videos ... the first picture it shows without clicking and the title
should always be different ... make sure this is followed strictly from now on." How It Ticks was named as the good example.

Two checks, used by every brand's upload step (tools/yt_direct.py, tools/yt_ht.py, yt_publish.py, geary-town kids_yt):

COVER: the picture YouTube shows before anyone clicks. After each upload the step picks the frame of the video that is
  furthest from the channel's last `cover_last_n` covers (64-bit DCT pHash, Hamming distance 0 = same picture, ~32 = unrelated),
  changes its colour and crop when even the best frame is too close, sets it as the custom thumbnail, and records its hash.
  A long video's own designed thumbnail is checked the same way and replaced by a picked frame if it is too close.
TITLE: a title may not open with the same first `title_open_words` words as one of the channel's last `title_last_n`
  titles, nor share `title_like` or more of its topic words with one (emoji, capitals, #tags and "Author:" prefix ignored).
  The booking step holds such a video and books the next one; if holding would leave a slot within 24 h empty it books
  it anyway and says so, because the owner's first rule is that posting never stops.

Settings per brand in systems/<brand>/rules.yml (plain `key: value`):
  variety_guard: on   cover_min_distance: 14   cover_last_n: 20   title_last_n: 10   title_open_words: 3   title_like: 0.5
History per brand: data/variety/<brand>.json  {"covers": [{"id", "hash", "at"}], "titles": [{"id", "title", "at"}]}.
The guard never deletes, parks or edits anything already posted; a failure inside it is printed and posting goes on.
"""
import io, json, re, subprocess, tempfile, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULTS = {'variety_guard': 'on', 'cover_min_distance': 14, 'cover_last_n': 20, 'title_last_n': 10, 'title_open_words': 3,
            'title_like': 0.5}
STOP = set('how why what when the a an to of and in on for your you is it its at my our with by from up out over into get gets '
           'be are was were do does can makes make made feel feels that this than one so without leo mia'.split())


def settings(brand):
    s = dict(DEFAULTS)
    p = ROOT / 'systems' / brand / 'rules.yml'
    if p.is_file():
        for line in p.read_text().splitlines():
            m = re.match(r'\s*(variety_guard|cover_[a-z_]+|title_last_n|title_open_words|title_like)\s*:\s*([^#\s]+)', line)
            if m and m.group(1) in s:
                k, v = m.groups(); s[k] = v if k == 'variety_guard' else type(DEFAULTS[k])(v)
    return s


def on(cfg): return str(cfg['variety_guard']).lower() not in ('off', 'false', '0', 'no')


# ---------- history ----------
def hist_path(brand): return ROOT / 'data' / 'variety' / ('%s.json' % brand)


def load(brand):
    try: return json.loads(hist_path(brand).read_text())
    except (OSError, ValueError): return {'covers': [], 'titles': []}


def save(brand, h):
    p = hist_path(brand); p.parent.mkdir(parents=True, exist_ok=True)
    h['covers'] = h.get('covers', [])[-200:]; h['titles'] = h.get('titles', [])[-200:]
    p.write_text(json.dumps(h, indent=1) + '\n')


def record(brand, vid, title=None, cover_hash=None):
    h = load(brand); at = time.strftime('%Y-%m-%dT%H:%MZ', time.gmtime())
    if cover_hash is not None: h.setdefault('covers', []).append({'id': vid, 'hash': '%016x' % cover_hash, 'at': at})
    if title: h.setdefault('titles', []).append({'id': vid, 'title': title, 'at': at})
    save(brand, h)


def recent_hashes(brand, cfg=None):
    cfg = cfg or settings(brand)
    # seeds taken before 2026-12-20 9:30 PM UTC were hashed with YouTube's black bars: ignored (v2 = bars trimmed)
    cs = [c for c in load(brand).get('covers', []) if not c.get('seed') or c.get('v') == 2]
    return [int(c['hash'], 16) for c in cs[-cfg['cover_last_n']:]]


# ---------- titles ----------
def _clean(t):
    t = re.sub(r'\|.*$', '', t or ''); t = re.sub(r'#\w+', '', t)
    return re.sub(r"^[A-Z][\w.' -]{1,30}:\s*", '', t)


def words(t): return {w for w in re.findall(r"[a-z']+", _clean(t).lower()) if w not in STOP and len(w) > 2}


def opening(t, n): return ' '.join(re.findall(r"[a-z0-9']+", _clean(t).lower())[:n])


def _same_series(t1, t2):
    import re as _re
    P = _re.compile(r'\(Part \d+/\d+\)')
    a1, a2 = str(t1 or '').split(':', 1)[0].strip().lower(), str(t2 or '').split(':', 1)[0].strip().lower()
    return bool(P.search(t1 or '') and P.search(t2 or '') and ':' in str(t1) and a1 and a1 == a2)


def title_check(brand, title, recent, cfg=None):
    """recent: the channel's titles, newest last. Returns None when the title is different enough, else the reason."""
    cfg = cfg or settings(brand)
    if not on(cfg): return None
    last = [r for r in recent if r][-cfg['title_last_n']:]
    op = opening(title, cfg['title_open_words']); w = words(title)
    for r in reversed(last):
        if _same_series(title, r): continue   # 2026-12-20: parts of one marked series ('Name: ... (Part k/3)') may share words
        if op and len(op.split()) >= cfg['title_open_words'] and opening(r, cfg['title_open_words']) == op:
            return 'opens like "%s" (same first %d words)' % (r, cfg['title_open_words'])
        rw = words(r)
        if w and rw and len(w & rw) / len(w | rw) >= cfg['title_like']:
            return 'same topic words as "%s"' % r
    return None


# ---------- covers ----------
def trim(im):
    """Cut the black bars YouTube adds round a vertical Short in its 16:9 cover, so a Short's frame and its YouTube cover
    hash alike (found 2026-12-20: without this every read-back differed by 18 to 34)."""
    g = im.convert('L'); box = g.point(lambda v: 255 if v > 18 else 0).getbbox()
    if box and (box[2] - box[0]) * (box[3] - box[1]) > 0.2 * im.width * im.height: return im.crop(box)
    return im


def phash_img(im):
    """64-bit DCT pHash of a PIL image, black bars trimmed first."""
    import numpy as np
    from PIL import Image
    im = trim(im)
    a = np.asarray(im.convert('L').resize((32, 32), Image.LANCZOS), dtype=float)
    k = np.arange(32); C = np.cos(np.pi * (2 * k[None, :] + 1) * k[:, None] / 64)
    low = (C @ a @ C.T)[:8, :8].flatten(); med = np.median(low[1:])
    return int(''.join('1' if v > med else '0' for v in low), 2)


def phash(data):
    from PIL import Image
    return phash_img(Image.open(io.BytesIO(data)))


def ham(a, b): return bin(a ^ b).count('1')


def distance(h, recent): return min((ham(h, r) for r in recent), default=64)


def _frames(video, n):
    """n stills spread from 8% to 92% of the video, as PIL images."""
    from PIL import Image
    d = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(video)],
                             capture_output=True, text=True).stdout.strip() or 0)
    out = []
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(n):
            t = d * (0.08 + 0.84 * i / max(1, n - 1)); f = Path(tmp) / ('f%02d.jpg' % i)
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', '%.2f' % t, '-i', str(video), '-frames:v', '1', '-q:v', '2', str(f)])
            if f.is_file(): out.append((t, Image.open(f).convert('RGB')))
    return out


def _variants(im):
    """The same frame with a different colour and crop, for when every frame is too close to a recent cover."""
    from PIL import ImageEnhance, ImageOps
    w, h = im.size
    yield 'warm', ImageEnhance.Color(im).enhance(1.6)
    yield 'zoom', im.crop((w // 6, h // 6, w - w // 6, h - h // 6)).resize((w, h))
    yield 'mirror', ImageOps.mirror(im)
    yield 'zoom-top', im.crop((0, 0, w, int(h * 0.62))).resize((w, h))
    yield 'contrast', ImageEnhance.Contrast(ImageOps.mirror(im)).enhance(1.5)


def pick_cover(brand, video, cfg=None, n=12):
    """Returns (jpeg bytes, hash, distance to recent covers, note). Always returns the most different picture found."""
    cfg = cfg or settings(brand); rec = recent_hashes(brand, cfg)
    best = None
    for t, im in _frames(video, n):
        h = phash_img(im); d = distance(h, rec)
        if best is None or d > best[2]: best = (im, h, d, 'frame at %.1f s' % t)
    if best is None: raise RuntimeError('no frame could be read')
    if best[2] < cfg['cover_min_distance']:
        base = best[0]
        for name, im in _variants(base):
            h = phash_img(im); d = distance(h, rec)
            if d > best[2]: best = (im, h, d, best[3] + ', ' + name)
            if best[2] >= cfg['cover_min_distance']: break
    im = best[0]
    if im.width < 1280:   # YouTube wants at least 640 wide; 1280 keeps it sharp
        im = im.resize((1280, int(im.height * 1280 / im.width)))
    buf = io.BytesIO(); q = 90
    while True:
        buf.seek(0); buf.truncate(); im.save(buf, 'JPEG', quality=q)
        if buf.tell() < 1900 * 1024 or q <= 50: break
        q -= 10
    return buf.getvalue(), best[1], best[2], best[3]


def seed_from_youtube(brand, access, http, cfg=None):
    """First run on a channel: the history starts with the covers YouTube already shows for its last uploads, so the very
    first new cover is compared with what viewers see today, not with nothing."""
    cfg = cfg or settings(brand); h = load(brand)
    if any(c.get('seed') and c.get('v') == 2 for c in h.get('covers', [])) or len([c for c in h.get('covers', []) if not c.get('seed')]) >= cfg['cover_last_n']: return 0
    with http('https://www.googleapis.com/youtube/v3/channels?part=contentDetails&mine=true', None, {'Authorization': 'Bearer ' + access}) as r:
        up = json.load(r)['items'][0]['contentDetails']['relatedPlaylists']['uploads']
    with http('https://www.googleapis.com/youtube/v3/playlistItems?part=snippet&maxResults=%d&playlistId=%s' % (cfg['cover_last_n'], up), None,
              {'Authorization': 'Bearer ' + access}) as r:
        items = json.load(r).get('items', [])
    n = 0
    for it in reversed(items):
        th = it['snippet'].get('thumbnails', {}); u = (th.get('shortsAspectRatio') or th.get('high') or th.get('medium') or th.get('default') or {}).get('url')
        try:
            with http(u) as r: hh = phash(r.read())
        except Exception: continue
        h.setdefault('covers', []).append({'id': it['snippet']['resourceId']['videoId'], 'hash': '%016x' % hh, 'at': it['snippet'].get('publishedAt'), 'seed': True, 'v': 2})
        h.setdefault('titles', []).append({'id': it['snippet']['resourceId']['videoId'], 'title': it['snippet'].get('title'), 'at': it['snippet'].get('publishedAt'), 'seed': True})
        n += 1
    save(brand, h); print('   variety history seeded from YouTube: %d covers' % n); return n


def set_cover(brand, access, video_id, video_path, http, cfg=None):
    """Pick and set a different cover for one uploaded video; record it. Never raises: posting must go on."""
    cfg = cfg or settings(brand)
    if not on(cfg): return None
    try:
        try: seed_from_youtube(brand, access, http, cfg)
        except Exception as e: print('   variety seed skipped:', str(e)[:120])
        img, h, d, note = pick_cover(brand, video_path, cfg)
        r = http('https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId=%s&uploadType=media' % video_id, img,
                 {'Authorization': 'Bearer ' + access, 'Content-Type': 'image/jpeg'}, 'POST')
        try: r.close()
        except Exception: pass
        try:   # 2026-12-21 quota ledger: a cover is 50 units; recorded as posting, never refused
            from systems.shared import yt_quota; yt_quota.spend('covers-' + brand, 'thumbnails.set')
        except Exception: pass
        record(brand, video_id, cover_hash=h); _owner_action(brand, None)
        print('   cover: %s, distance %d to the last %d covers (needs %d)%s' % (note, d, cfg['cover_last_n'], cfg['cover_min_distance'],
                                                                              '' if d >= cfg['cover_min_distance'] else ' - BEST FOUND, STILL CLOSE'))
        return {'hash': '%016x' % h, 'distance': d, 'note': note}
    except Exception as e:
        print('   cover not set:', str(e)[:200])
        if 'thumbnail' in str(e).lower() or 'HTTP Error 403' in str(e) or ' 403' in str(e):
            _owner_action(brand, 'YouTube refused a custom cover for this channel: open youtube.com/verify signed in as this '
                                 'channel and verify it once (phone), so every video can get its own cover')
        return None


def _owner_action(brand, what):
    """data/variety/owner-actions.json: what only the owner can do for covers (read by tools/needs_you.py). None clears it."""
    p = ROOT / 'data' / 'variety' / 'owner-actions.json'
    try: d = json.loads(p.read_text())
    except (OSError, ValueError): d = {}
    if what is None:
        if brand not in d: return
        d.pop(brand)
    else:
        if brand in d: return
        d[brand] = {'what': what, 'since': time.strftime('%Y-%m-%dT%H:%MZ', time.gmtime())}
    p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(d, indent=1) + '\n')


if __name__ == '__main__':
    import sys
    if sys.argv[1:2] == ['title']:
        print(title_check(sys.argv[2], sys.argv[3], [l.strip() for l in open(sys.argv[4])]) or 'OK')


# ---------- Buffer posts (Instagram, TikTok, and YouTube posts booked through Buffer) ----------
# 2026-12-20 4:10 PM CT: Buffer posts used a fixed thumbnailOffset of 1000 ms, so every Reel/TikTok/Buffer Short showed the
# frame at 1 s, which in one look is the same title card every time. Buffer takes no uploaded cover, only a frame time, so
# the guard picks the frame time whose picture is furthest from the brand's recent social covers (own history
# data/variety/<brand>-social.json, kept apart from the YouTube one). Any failure returns 1000 and posting goes on.
def social_offset(brand, video, cfg=None, n=12):
    """video: a local path or an https URL. Returns (offset in ms, distance, note)."""
    cfg = cfg or settings(brand)
    if not on(cfg): return 1000, None, 'guard off'
    tmpdir = None
    try:
        src = str(video)
        if src.startswith('http'):
            import urllib.request
            tmpdir = tempfile.mkdtemp(); local = Path(tmpdir) / 'v.mp4'
            with urllib.request.urlopen(urllib.request.Request(src, headers={'User-Agent': 'variety-guard'}), timeout=120) as r:
                local.write_bytes(r.read())
            src = str(local)
        key = brand + '-social'; rec = recent_hashes(key, cfg)
        best = None
        for t, im in _frames(src, n):
            h = phash_img(im); d = distance(h, rec)
            if best is None or d > best[2]: best = (t, h, d)
        if best is None: return 1000, None, 'no frame read'
        record(key, Path(src).name if not str(video).startswith('http') else str(video).rsplit('/', 1)[-1], cover_hash=best[1])
        return max(0, int(best[0] * 1000)), best[2], 'frame at %.1f s' % best[0]
    except Exception as e:
        print('variety guard (social): kept 1000 ms:', str(e)[:160], flush=True)
        return 1000, None, 'error'
    finally:
        if tmpdir:
            import shutil; shutil.rmtree(tmpdir, ignore_errors=True)
