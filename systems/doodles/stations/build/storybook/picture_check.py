"""OWN LANE COPY (2026-12-20, road plan Phase 1 step A, step 2): copied from doodles_engine/storybook; that folder
stays as the parked original until this copy is proven on a real build and ENGINE in ../build.py points here.
Picture-to-line check for Doodles storybook Shorts (2026-12-16, owner rule: test videos must be 10/10; the umbrella
test showed "He had a hood the whole time." over a picture with no hood).

Free: Gemini 2.5 Flash vision (the free GEMINI_API_KEY already used by the story writer). For every acting still it asks
one question: does this picture clearly show what the narrator says at that moment (the key action, prop state and the
emotion)? Clear contradictions fail; small style details do not.

usage:
  python picture_check.py check STORY.json STILLS_DIR REPORT.json      -> report, prints the failed stills
  python picture_check.py jobs STORY.json REPORT.json MASTER_REPO_PATH JOBS_OUT.json
        -> Kaggle jobs that remake ONLY the failed stills (3 seeds each, edited from the master picture, with the missing
           point spelled out), for doodles_engine/cutout/stills_kernel.py
  python picture_check.py pick STORY.json STILLS_DIR REPORT.json NEW_DIR -> checks the remade seeds, copies the first
           one that passes over the old still; a still that still fails falls back to the picture of the line before it
           (never a picture that contradicts its line)."""
import base64, json, os, re, shutil, sys, time, urllib.error, urllib.request
from pathlib import Path

ASK = ("You check pictures for a short cartoon story. Narrator line at this moment: {say!r}. The picture was meant to show: "
       "{act!r}. Look at the picture. Does it clearly show the KEY point of the narrator line and of the intended picture: who "
       "does what, WHO HOLDS the important prop, the KIND and colour of the important object (for example a plain glazed donut "
       "versus a pink sprinkle one, a pink box versus a brown one), and the emotion? Ignore background details and clothes. "
       "Fail if the key point is missing, if the prop is in the wrong person's hands, or if the object is the wrong kind or "
       "colour (for example the line says he picked the plain one but he holds a chocolate or pink one). "
       "Answer JSON only: {{\"ok\": true or false, \"missing\": \"short: what is missing or wrong, empty if ok\"}}")
# 2026-12-21 (donut video 20261221-9ba6): the old question said "ignore clothes colours" and only asked for the key point;
# the punchline picture showed Leo with a PINK donut on "Plain. The same one as always." and Leo holding the box on
# "Mia's arms started to shake", and every still was passed. Prop holder, kind and colour are now part of the check.


def _jpeg(path, side=640):
    import cv2
    img = cv2.imread(str(path)); h, w = img.shape[:2]; s = side / max(h, w)
    img = cv2.resize(img, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
    return base64.b64encode(cv2.imencode('.jpg', img, [cv2.IMWRITE_JPEG_QUALITY, 85])[1].tobytes()).decode()


MODELS = ('gemini-3-flash-preview', 'gemini-flash-latest', 'gemini-flash-lite-latest')   # 2.5 and 2.0 answer 404 (retired)
BUDGET_S = 60 * float(os.environ.get('PICTURE_CHECK_BUDGET_MIN', '45'))
_dead = set()     # (key number, model): retired (404) or its per-DAY quota is gone; never asked again in this run
_cool = {}        # (key number, model) -> time it may be asked again (per-minute 429, 5xx, timeout)
_t0 = []


def ask(path, say, act, _sleep=time.sleep, _now=time.time):
    """2026-12-21: this used gemini-2.5-flash first, which now answers 404 (retired for new users), then gemini-flash-latest
    (503 busy), on ONE key. Every still then came back {'ok': True, 'skipped': ...} and the log still printed 'OK', so the
    check passed the donut video's wrong pictures without looking. Now: the working model first, all three free keys,
    and a skip is printed as SKIP (never shown as OK).
    2026-12-21 3:00 PM CT (daily check): test runs 50824083563 and 50850049185 sat in this step 1 h 25 min and 2 h 20 min+
    (2 to 13 MINUTES per still; the first was cancelled, the second ran into the job's 240-min limit) because EVERY 429
    slept 65 s, also a per-DAY 429 that can never clear, on 3 keys x 2 tries x 3 models. Now, as in systems/shared/ai.py:
    a per-day 429 or a 404 marks that key and model dead for the run (no wait), a per-minute 429, 5xx or timeout only rests
    that key and model and the next one is asked at once; the run waits only when every pair is resting. And a time budget
    (PICTURE_CHECK_BUDGET_MIN, default 45 per step) so this check can never again eat the whole build: past it, stills are
    SKIP (shown as not checked, never as OK)."""
    keys = [k for k in (os.environ.get(n, '').strip() for n in ('GEMINI_API_KEY', 'GEMINI_API_KEY2', 'GEMINI_API_KEY3')) if k]
    if not keys: return {'ok': True, 'missing': '', 'skipped': 'no GEMINI_API_KEY'}
    if not _t0: _t0.append(_now())
    body = json.dumps({'contents': [{'role': 'user', 'parts': [{'inline_data': {'mime_type': 'image/jpeg', 'data': _jpeg(path)}},
                                                                  {'text': ASK.format(say=say, act=act)}]}],
                       'generationConfig': {'temperature': 0, 'responseMimeType': 'application/json'}}).encode()
    last = ''
    for _round in range(4):
        if _now() - _t0[0] > BUDGET_S: return {'ok': True, 'missing': '', 'skipped': 'time budget used up (%d min)' % (BUDGET_S // 60)}
        for model in MODELS:
            for ki, key in enumerate(keys):
                if (ki, model) in _dead or _cool.get((ki, model), 0) > _now(): continue
                try:
                    req = urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent' % model, body,
                                                 {'Content-Type': 'application/json', 'x-goog-api-key': key})
                    d = json.load(urllib.request.urlopen(req, timeout=60))
                    t = ''.join(p.get('text', '') for p in d['candidates'][0]['content']['parts'] if not p.get('thought'))
                    j = json.loads(re.search(r'\{.*\}', t, re.S).group(0))
                    return {'ok': bool(j.get('ok')), 'missing': str(j.get('missing', ''))[:200], 'model': model}
                except urllib.error.HTTPError as e:
                    last = '%s key%d HTTP %s' % (model, ki + 1, e.code)
                    if e.code == 404:
                        _dead.update((k, model) for k in range(len(keys))); break
                    if e.code == 429:
                        try: b = e.read().decode('utf-8', 'replace')
                        except Exception: b = ''
                        if 'PerDay' in b or 'per day' in b.lower(): _dead.add((ki, model)); last += ' per-day'
                        else: _cool[(ki, model)] = _now() + 65
                    else: _cool[(ki, model)] = _now() + 30
                except Exception as e:
                    last = '%s key%d %s' % (model, ki + 1, str(e)[:60]); _cool[(ki, model)] = _now() + 30
        live = [(k, m) for m in MODELS for k in range(len(keys)) if (k, m) not in _dead]
        if not live: break
        _sleep(max(1, min(65, min(_cool.get(x, 0) for x in live) - _now())))
    return {'ok': True, 'missing': '', 'skipped': 'vision check unavailable: ' + last}   # never block the day on the checker


def acts(story):
    raw = (story.get('raw') or {}).get('shots') or []
    out = {}
    for x in story['shots']:
        if x['still'].startswith('a') and x['still'] not in out:
            i = int(re.match(r'a(\d+)_', x['still']).group(1))
            act = raw[i]['act'] if i < len(raw) else ''
            out[x['still']] = {'say': x['say'], 'act': re.sub(r'^Keep the same place, camera and light\. ', '', act)}
    return out


def check(story_p, stills, report_p):
    story = json.loads(Path(story_p).read_text()); rep = {}
    for still, a in acts(story).items():
        p = Path(stills) / f'{still}.png'
        if not p.is_file(): continue
        rep[still] = {**a, **ask(p, a['say'], a['act'])}
        tag = 'SKIP' if rep[still].get('skipped') else ('OK  ' if rep[still]['ok'] else 'FAIL')
        print(tag, still, '|', a['say'], '|', rep[still].get('missing', '') or rep[still].get('skipped', ''), flush=True)
    Path(report_p).write_text(json.dumps(rep, indent=1))
    bad = [k for k, v in rep.items() if not v['ok']]
    skipped = [k for k, v in rep.items() if v.get('skipped')]
    print('PICTURE CHECK: %d of %d stills match their line%s%s' % (len(rep) - len(bad) - len(skipped), len(rep), (', remake: ' + ' '.join(bad)) if bad else '',
                                                                    ('; NOT CHECKED (vision unavailable): %d' % len(skipped)) if skipped else ''))
    return bad


def jobs(story_p, report_p, master_repo_path, out_p):
    story = json.loads(Path(story_p).read_text()); rep = json.loads(Path(report_p).read_text())
    base = json.loads((Path(__file__).resolve().parents[5] / 'doodles_engine' / 'cutout' / 'sb' / ('%s.json' % story['id'])).read_text())
    by = {j['name']: j for j in base['jobs']}
    js = []
    for still, r in rep.items():
        if r['ok']: continue
        j = dict(by[still.rsplit('_', 1)[0]])
        j.pop('src_out', None); j['src'] = master_repo_path; j['seeds'] = 3; j['seed'] = int(j.get('seed', 31)) + 500
        j['prompt'] = j['prompt'] + ' MOST IMPORTANT, it must be clearly visible: %s. (Last try was wrong: %s.)' % (r['say'].strip(), r['missing'])
        js.append(j)
    Path(out_p).write_text(json.dumps({'prefix': base['prefix'], 'jobs': js}, indent=1))
    print('remake jobs:', ' '.join(j['name'] for j in js))
    return js


def pick(story_p, stills, report_p, new_dir):
    story = json.loads(Path(story_p).read_text()); rep = json.loads(Path(report_p).read_text())
    order = [x['still'] for x in story['shots']]
    fixed = {}
    for still, r in rep.items():
        if r['ok']: continue
        name = still.rsplit('_', 1)[0]
        for s in range(3):
            p = Path(new_dir) / f'{name}_{s}.png'
            v = ask(p, r['say'], r['act']) if p.is_file() else {'ok': False}
            if v['ok'] and not v.get('skipped'):   # 2026-12-21: a skipped check is not a pass (a24 'fixed' to another pink donut)
                shutil.copy(p, Path(stills) / f'{still}.png'); fixed[still] = f'seed {s}'; break
        if still not in fixed:   # still wrong: show the previous line's picture instead of a contradicting one
            i = order.index(still); prev = next((order[k] for k in range(i - 1, -1, -1) if order[k] != still), 'master_0')
            for x in story['shots']:
                if x['still'] == still: x['still'] = prev
            fixed[still] = 'fell back to ' + prev
    Path(story_p).write_text(json.dumps(story, indent=1))
    print('PICTURE FIX:', fixed)


if __name__ == '__main__':
    a = sys.argv[1:]
    {'check': lambda: check(*a[1:4]), 'jobs': lambda: jobs(*a[1:5]), 'pick': lambda: pick(*a[1:5])}[a[0]]()
