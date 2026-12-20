"""FIRST VIEWER for MindLore (studio idea A3; built for Doodles 2026-12-19, for MindLore 2026-12-20).

Before a video reaches review, a free vision model looks at the first three seconds the way a stranger scrolling
Shorts would, and answers: keep watching or swipe away, and why.

Usage: python systems/mindlore/stations/check/first_viewer.py final.mp4 story-shorts/mindlore/<id>.json [out.json]
Needs ffmpeg and GEMINI_API_KEY (already a secret of the build job). Without the key, or when the model cannot be
reached, it reports "skipped" and never blocks a build.
REPORT ONLY today: it writes its score and reasons into the job summary and the release. It does not stop a video.
rules.yml first_viewer_min_score is the line a video will have to reach once the scores have been compared with the
real "stayed to watch" numbers of the same videos (not done yet: no MindLore video has both numbers on 2026-12-20).
This file is MindLore's own copy on purpose: each system runs alone (studio road plan, rule 1)."""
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
    nar = ' '.join(str(x.get('narration', '')) for x in (story.get('sections') or [])) or str(story.get('narration', ''))
    return ' '.join(nar.split()[:n])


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
    res = verdict(ask(frames(video), story.get('public_title', ''), first_words(story)), R.load())
    res['title'] = story.get('public_title', ''); res['first_words'] = first_words(story)
    res['id'] = story.get('book_id', ''); res['lane'] = story.get('lane', ''); res['opening'] = story.get('opening', ''); res['look'] = os.environ.get('ML_LOOK', '') or 'creative'
    print('FIRST VIEWER', json.dumps(res, ensure_ascii=False))
    if out: Path(out).write_text(json.dumps(res, indent=1, ensure_ascii=False) + '\n')
    return res


if __name__ == '__main__':
    main(*sys.argv[1:4])
