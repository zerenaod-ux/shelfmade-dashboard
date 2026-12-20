"""FIRST VIEWER for How It Ticks (studio idea A3; Doodles had it 2026-12-19, How It Ticks 2026-12-20).
A vision model looks at the first three seconds the way a stranger scrolling Shorts would: keep watching or swipe, why.

Usage: python systems/howitticks/stations/check/first_viewer.py film.mp4 scripts/ht3d/<topic>.json [out.json]
Needs ffmpeg and GEMINI_API_KEY (free key already in the repo secrets). Without the key, or when the model cannot be
reached, it reports "skipped" and never blocks anything.
REPORT ONLY. rules.yml first_viewer_min_score is the line a film will have to reach once the scores have been compared
with real "stayed to watch" numbers from YouTube Studio (see studio-private howitticks/HANDBOOK.md)."""
import base64, json, os, re, subprocess, sys, tempfile, time, urllib.request, urllib.error
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import rules as R

TIMES = (0.1, 1.0, 2.0, 3.0)
ASK = ("You are a stranger scrolling YouTube Shorts on a phone with no idea what this channel is. These four pictures are "
       "the video at 0.1, 1, 2 and 3 seconds, in order. Title: {title!r}. The narrator's first words: {words!r}. "
       "Judge ONLY the first three seconds. Would you keep watching or swipe away? Be strict and honest; most Shorts are "
       "swiped. Answer JSON only: {{\"score\": 1 to 10 (10 = cannot look away), \"sees\": \"what is on screen in the very "
       "first picture, one short line\", \"moves\": true or false (does the picture clearly change between the four frames), "
       "\"why\": \"the main reason for the score, one line\", \"fix\": \"one concrete change to the first two seconds\"}}")


def frames(video):
    d = Path(tempfile.mkdtemp()); out = []
    for k, t in enumerate(TIMES):
        f = d / ('f%d.jpg' % k)
        subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t), '-i', str(video), '-frames:v', '1', '-vf', 'scale=360:-2', '-q:v', '5', str(f), '-y'], check=False)
        if f.exists(): out.append(base64.b64encode(f.read_bytes()).decode())
    return out


def first_words(story, n=22):
    """How It Ticks scripts are a list of beats, each with a 'say' line."""
    return ' '.join(' '.join(str(b.get('say', '')) for b in (story.get('beats') or [])).split()[:n])


def ask(imgs, title, words):
    key = os.environ.get('GEMINI_API_KEY', '').strip()
    if not key: return {'skipped': 'no GEMINI_API_KEY'}
    if len(imgs) < 3: return {'skipped': 'could not read frames from the video'}
    parts = [{'inline_data': {'mime_type': 'image/jpeg', 'data': b}} for b in imgs] + [{'text': ASK.format(title=title, words=words)}]
    body = json.dumps({'contents': [{'role': 'user', 'parts': parts}],
                       'generationConfig': {'temperature': 0, 'responseMimeType': 'application/json'}}).encode()
    errs = []
    for model in models(key):
        for attempt in range(2):
            try:
                req = urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent' % model, body,
                                             {'Content-Type': 'application/json', 'x-goog-api-key': key})
                d = json.load(urllib.request.urlopen(req, timeout=90))
                t = ''.join(p.get('text', '') for p in d['candidates'][0]['content']['parts'])
                j = json.loads(re.search(r'\{.*\}', t, re.S).group(0))
                return {'score': int(j.get('score', 0)), 'sees': str(j.get('sees', ''))[:160], 'moves': bool(j.get('moves')),
                        'why': str(j.get('why', ''))[:220], 'fix': str(j.get('fix', ''))[:220], 'model': model}
            except urllib.error.HTTPError as e:
                errs.append('%s HTTP %s %s' % (model, e.code, e.read()[:120].decode('utf8', 'ignore').replace('\n', ' ')))
                if e.code in (400, 403, 404): break                      # this model will not work; try the next one
                time.sleep(6 * (attempt + 1))
            except Exception as e:
                errs.append('%s %s' % (model, str(e)[:80])); time.sleep(4)
    print('FIRST VIEWER model errors:', ' || '.join(errs)[:1500])
    return {'skipped': 'vision model unavailable (%d tries); see the job log' % len(errs)}


def models(key):
    """The models this key can really use, asked from the service itself (2026-12-19: a fixed list ended on a model
    name that no longer exists, HTTP 404). Flash models first, newest first; a short fixed list if the listing fails."""
    try:
        req = urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/models?pageSize=200', headers={'x-goog-api-key': key})
        ms = [m['name'].split('/')[-1] for m in json.load(urllib.request.urlopen(req, timeout=60)).get('models', [])
              if 'generateContent' in m.get('supportedGenerationMethods', [])]
        fl = [m for m in ms if 'flash' in m and not any(x in m for x in ('image', 'tts', 'audio', 'live', 'embedding', 'thinking'))]
        fl.sort(key=lambda m: ('latest' not in m, 'lite' in m, 'preview' in m or 'exp' in m, [-int(x) for x in re.findall(r'\d+', m)[:2]] or [0]))
        print('FIRST VIEWER models offered:', ', '.join(fl[:12]))
        if fl: return fl[:6]
    except Exception as e:
        print('FIRST VIEWER could not list models:', str(e)[:100])
    return ['gemini-flash-latest', 'gemini-2.5-flash', 'gemini-2.5-flash-lite']


def verdict(res, rules):
    if 'skipped' in res: return dict(res, passed=None)
    return dict(res, min_score=rules.get('first_viewer_min_score', 7), passed=res['score'] >= rules.get('first_viewer_min_score', 7))


def main(video, story_json, out=None):
    story = json.loads(Path(story_json).read_text())
    res = verdict(ask(frames(video), story.get('title', ''), first_words(story)), R.load())
    res['title'] = story.get('title', ''); res['first_words'] = first_words(story)
    print('FIRST VIEWER', json.dumps(res, ensure_ascii=False))
    if out: Path(out).write_text(json.dumps(res, indent=1, ensure_ascii=False) + '\n')
    return res


# ---------------- 2026-12-20: RANK mode (pairwise), because the single score did not predict ----------------
# First lab run (job 50631219215): every film scored 3 or 4 alone, the best film (ballpoint pen, 52.9% stayed to watch)
# and the worst (toaster, 6.8%) both 4. A judge that rates one film at a time has nothing to compare against and lands
# in the middle. RANK shows TWO films' first three seconds side by side and asks which one more strangers keep
# watching; each film's rank is its number of wins. It is checked against the real "stayed to watch" percent (YouTube
# Studio) with a rank correlation (Spearman, -1 to 1). REPORT ONLY, like the single score.
PAIR = ("You are a stranger scrolling YouTube Shorts on a phone. Below are the first three seconds of TWO Shorts from the "
        "same channel, four pictures each (0.1, 1, 2, 3 s). Video A: title {ta!r}, first words {wa!r}. Video B: title {tb!r}, "
        "first words {wb!r}. The first four pictures are A, the last four are B. Which one would MORE strangers keep "
        "watching past three seconds? Judge the pictures and the words, not the topic's importance. Answer JSON only: "
        "{{\"winner\": \"A\" or \"B\", \"why\": \"one line\"}}")


def _call(key, parts, model):
    body = json.dumps({'contents': [{'role': 'user', 'parts': parts}],
                       'generationConfig': {'temperature': 0, 'responseMimeType': 'application/json'}}).encode()
    req = urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent' % model, body,
                                 {'Content-Type': 'application/json', 'x-goog-api-key': key})
    d = json.load(urllib.request.urlopen(req, timeout=120))
    return json.loads(re.search(r'\{.*\}', ''.join(p.get('text', '') for p in d['candidates'][0]['content']['parts']), re.S).group(0))


def pair(key, ms, a, b):
    parts = [{'inline_data': {'mime_type': 'image/jpeg', 'data': x}} for x in a['imgs'] + b['imgs']]
    parts.append({'text': PAIR.format(ta=a['title'], wa=a['words'], tb=b['title'], wb=b['words'])})
    for model in list(ms):
        for attempt in range(2):
            try:
                j = _call(key, parts, model); w = str(j.get('winner', '')).strip().upper()[:1]
                if w in 'AB' and w: return w, str(j.get('why', ''))[:160], model
            except urllib.error.HTTPError as e:
                if e.code in (400, 403, 404, 429): ms.remove(model) if e.code != 429 or attempt else None; break
                time.sleep(5 * (attempt + 1))
            except Exception:
                time.sleep(3)
    return None, 'no answer', None


def spearman(xs, ys):
    def rk(v):
        o = sorted(range(len(v)), key=lambda i: v[i]); r = [0.] * len(v); i = 0
        while i < len(o):
            j = i
            while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]: j += 1
            for k in range(i, j + 1): r[o[k]] = (i + j) / 2
            i = j + 1
        return r
    a, b = rk(xs), rk(ys); n = len(a)
    if n < 3: return None
    ma, mb = sum(a) / n, sum(b) / n
    cov = sum((x - ma) * (y - mb) for x, y in zip(a, b)); va = sum((x - ma) ** 2 for x in a); vb = sum((y - mb) ** 2 for y in b)
    return round(cov / (va * vb) ** .5, 3) if va and vb else None


def rank(films, key=None):
    """films: list of dicts {label, video, story_json, stayed (percent or None)}. Returns the report dict."""
    key = key or os.environ.get('GEMINI_API_KEY', '').strip()
    if not key: return {'skipped': 'no GEMINI_API_KEY'}
    F = []
    for f in films:
        s = json.loads(Path(f['story_json']).read_text())
        imgs = frames(f['video'])
        if len(imgs) >= 3: F.append(dict(f, imgs=imgs, title=s.get('title', ''), words=first_words(s), wins=0, games=0))
    ms = models(key); log = []
    for i in range(len(F)):
        for j in range(i + 1, len(F)):
            a, b = (F[i], F[j]) if (i + j) % 2 == 0 else (F[j], F[i])      # alternate sides: the judge leans to one side
            w, why, model = pair(key, ms, a, b)
            if not w: continue
            win = a if w == 'A' else b
            win['wins'] += 1; a['games'] += 1; b['games'] += 1
            log.append({'a': a['label'], 'b': b['label'], 'winner': win['label'], 'why': why, 'model': model})
            time.sleep(4)
    rows = sorted(({'label': f['label'], 'wins': f['wins'], 'games': f['games'], 'stayed': f.get('stayed')} for f in F), key=lambda r: -r['wins'])
    known = [r for r in rows if r['stayed'] is not None and r['games']]
    rho = spearman([r['wins'] / r['games'] for r in known], [r['stayed'] for r in known])
    rep = {'rows': rows, 'spearman_vs_stayed': rho, 'films_with_numbers': len(known), 'pairs_answered': len(log), 'pairs': log}
    print('FIRST VIEWER RANK', json.dumps({k: rep[k] for k in ('rows', 'spearman_vs_stayed', 'films_with_numbers', 'pairs_answered')}, ensure_ascii=False))
    return rep


if __name__ == '__main__':
    if sys.argv[1:2] == ['rank']:   # rank films.json out.json ; films.json = [{label, video, story_json, stayed}]
        r = rank(json.loads(Path(sys.argv[2]).read_text()))
        if len(sys.argv) > 3: Path(sys.argv[3]).write_text(json.dumps(r, indent=1, ensure_ascii=False) + '\n')
    else:
        main(*sys.argv[1:4])
