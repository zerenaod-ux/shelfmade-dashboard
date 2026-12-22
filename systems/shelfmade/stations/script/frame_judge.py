"""FRAME JUDGE: a model LOOKS at the finished board of every room before the video is built (ShelfMade drawings round 4, 2026-12-22).

Why: the picture step (see.py) decides from names. A name can still be a poor drawing: a converted emoji that reads as
something else, a line drawing a viewer cannot place. So after see.py the build renders the still frame of each room
(tools/wb_stills.py, seconds, fake voice timings, the real renderer) and one vision call answers, for every labelled
drawing: what does it look like, and is it plainly the thing it is meant to be? A drawing that fails becomes the line's own
words (the same underlined words a line with no picture gets). The first picture of the Short falls back to the author's
book instead, so the opening is still a picture.

It can only REMOVE a picture. It never picks a new one, so it cannot add a wrong picture. When no vision model answers it
changes nothing and says so in script['quality']['frame_judge'] (the build never waits on it).
Free: the Gemini keys the build already has (GEMINI_API_KEY, GEMINI_API_KEY2, GEMINI_API_KEY3). One call per Short."""
import base64, copy, json, os, re, sys, tempfile, time, urllib.error, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
KEYS = ('GEMINI_API_KEY', 'GEMINI_API_KEY2', 'GEMINI_API_KEY3')
ASK = ('These are %d still frames of a whiteboard video, one per room, in order. Each frame shows hand-drawn pictures, most with a short label under them. '
       'For every picture listed below, look at the drawing above that label in that frame and answer: "looks_like" = what the drawing shows in 1 to 4 plain words '
       '(describe the DRAWING, do not repeat the label), and "ok" = true only if a viewer would plainly see the drawing as the thing named. '
       'Be strict about the drawing itself and ignore the label text when you judge.\nPictures:\n%s\n'
       'Answer with JSON only: {"pictures":[{"n":1,"looks_like":"...","ok":true}]}')


def _models(key):
    try:
        req = urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/models?pageSize=200', headers={'x-goog-api-key': key})
        ms = [m['name'].split('/')[-1] for m in json.load(urllib.request.urlopen(req, timeout=60)).get('models', []) if 'generateContent' in m.get('supportedGenerationMethods', [])]
        fl = [m for m in ms if 'flash' in m and not any(x in m for x in ('image', 'tts', 'audio', 'live', 'embedding', 'thinking', 'omni'))]
        fl.sort(key=lambda m: ('lite' in m, 'latest' not in m, [-int(x) for x in re.findall(r'\d+', m)[:2]] or [0]))
        if fl: return fl[:5]
    except Exception:
        pass
    return ['gemini-flash-latest', 'gemini-3-flash-preview', 'gemini-flash-lite-latest']


def look(images, prompt, log):
    """One vision call. images: list of jpeg bytes. Returns the parsed dict, or None when nothing answered."""
    parts = [{'inline_data': {'mime_type': 'image/jpeg', 'data': base64.b64encode(b).decode()}} for b in images] + [{'text': prompt}]
    body = json.dumps({'contents': [{'role': 'user', 'parts': parts}], 'generationConfig': {'temperature': 0, 'responseMimeType': 'application/json'}}).encode()
    for env in KEYS:
        key = os.environ.get(env, '').strip()
        if not key: continue
        for model in _models(key):
            try:
                req = urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent' % model, body, {'Content-Type': 'application/json', 'x-goog-api-key': key})
                d = json.load(urllib.request.urlopen(req, timeout=90))
                t = ''.join(p.get('text', '') for p in d['candidates'][0]['content']['parts'])
                j = json.loads(re.search(r'\{.*\}', t, re.S).group(0))
                log.append('frame judge answered by %s %s' % (env, model))
                return j
            except urllib.error.HTTPError as e:
                log.append('%s %s HTTP %s' % (env, model, e.code))
                if e.code == 429: break                    # this key is out for now: the next key
            except Exception as e:
                log.append('%s %s %s' % (env, model, str(e)[:60]))
            time.sleep(2)
    return None


def render(script, outdir):
    """The still frame of every room, from a COPY of the script (the renderer changes the items it draws)."""
    sys.path.insert(0, str(ROOT / 'tools'))
    import wb_stills
    return wb_stills.stills(copy.deepcopy(script), outdir)


def apply(script, looker=look, renderer=render):
    """Judge every picture see.py locked. looker and renderer are replaceable so the tests need no model and no font."""
    log, checked, dropped = [], [], []
    rep = {'checked': 0, 'dropped': dropped, 'log': log}
    script.setdefault('quality', {})['frame_judge'] = rep
    rows = []
    for i, p in enumerate(script.get('panels') or []):
        for j, s in enumerate(p.get('sentences') or []):
            it = s.get('item')
            if isinstance(it, dict) and it.get('kind') == 'icon' and it.get('_locked'):
                rows.append((i, j, s, it))
    if not rows:
        return script
    try:
        with tempfile.TemporaryDirectory() as d:
            files = renderer(script, d)
            rooms = [f for f in files if Path(f).name.startswith('room')]
            images = [Path(f).read_bytes() for f in rooms]
    except Exception as e:
        rep['skipped'] = 'could not render the stills: ' + str(e)[:120]
        return script
    if len(images) != len(script.get('panels') or []):
        rep['skipped'] = 'stills did not match the rooms'
        return script
    listing = '\n'.join('%d. frame %d, label "%s": meant to be %s' % (n + 1, i + 1, it.get('label', ''), it.get('_thing') or it.get('label', '')) for n, (i, j, s, it) in enumerate(rows))
    got = looker(images, ASK % (len(images), listing), log)
    if not isinstance(got, dict) or not isinstance(got.get('pictures'), list):
        rep['skipped'] = 'no vision model answered'
        return script
    ans = {int(e['n']): e for e in got['pictures'] if isinstance(e, dict) and str(e.get('n', '')).isdigit()}
    import see
    author = see._author(script)
    for n, (i, j, s, it) in enumerate(rows):
        e = ans.get(n + 1)
        if e is None: continue
        rep['checked'] += 1
        if e.get('ok') is False:
            was = {'room': i + 1, 'label': it.get('label'), 'meant': it.get('_thing') or it.get('label'), 'looks_like': str(e.get('looks_like', ''))[:60]}
            if i == 0 and j == 0:                       # the opening stays a picture: the author's book
                if it.get('name') != 'emoji:📖' and author:
                    see._picture(it, 'emoji:📖', 'book', author.split()[-1]); was['now'] = 'the book'; dropped.append(was)
                continue
            # 2026-12-22 test build 51062118564 (Plato): the crowd picture was dropped and the line became the words "Glowing
            # magnifying glass" although a magnifying glass has a picture. Now the line's next honest picture is drawn
            # (it passed the same local checks; it is not judged again), and only then the words.
            _in_room = {x['item'].get('name') for x in script['panels'][i]['sentences'] if isinstance(x.get('item'), dict)}
            alt = next(((p_, w_) for p_, w_ in (it.get('_alts') or []) if (p_.split(':', 1)[1] if p_.startswith('hand:') else p_) not in _in_room), None)
            if alt:
                see._picture(it, alt[0], alt[1], thing=alt[1], key=it.get('_key'))
                was['now'] = 'next picture %s "%s"' % (alt[0], alt[1]); dropped.append(was); continue
            see._words_item(it, it.get('_key') or see.local_key(s.get('say', ''), author))
            was['now'] = 'words "%s"' % it.get('text'); dropped.append(was)
    return script
