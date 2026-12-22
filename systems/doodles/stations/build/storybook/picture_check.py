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
           one that passes over the old still; a still that still fails falls back to the nearest EARLIER picture that
           passed (never a picture that contradicts its line, and never a picture that itself failed).
  python picture_check.py reset STORY.json -> puts every shot back on its own still (undoes earlier fallbacks), so an
           existing build can be checked and remade again (doodles-sb-fix.yml)."""
import base64, json, os, re, shutil, sys, time, urllib.error, urllib.request
from pathlib import Path

ASK = ("You check pictures for a short cartoon story. Narrator line at this moment: {say!r}. The picture was meant to show: "
       "{act!r}. Look at the picture. Does it clearly show the KEY point of the narrator line and of the intended picture: who "
       "does what, WHO HOLDS the important prop, the KIND and colour of the important object (for example a plain glazed donut "
       "versus a pink sprinkle one, a pink box versus a brown one), and the emotion? Ignore background details. "
       "{cast}"
       "Fail if the key point is missing, if the prop is in the wrong person's hands, or if the object is the wrong kind or "
       "colour (for example the line says he picked the plain one but he holds a chocolate or pink one). "
       "Fail if the narrator line names a specific object to look at (for example 'the pink one', 'the spider') and that "
       "object cannot be seen anywhere in the picture. Fail if words, letters, a caption, subtitles or a speech bubble are "
       "drawn into the picture (scribbles on a notepad, a list or a sign that the intended picture asks for are fine). "
       "Answer JSON only: {{\"ok\": true or false, \"missing\": \"short: what is missing or wrong, empty if ok\"}}")
# 2026-12-21 (donut video 20261221-9ba6): the old question said "ignore clothes colours" and only asked for the key point;
# the punchline picture showed Leo with a PINK donut on "Plain. The same one as always." and Leo holding the box on
# "Mia's arms started to shake", and every still was passed. Prop holder, kind and colour are now part of the check.
# 2026-12-22 (donut remake test, doodles-sb-fix run 51052919363, my frame review 6.5 of 10): two more gaps. (1) The remade
# a23p_1 came back with the garbled words "Next Sprinkime." DRAWN INTO the picture and the check passed it; the remake
# prompt had quoted the narrator's line, speech marks included, so the image model drew it as text (see remake_prompt).
# (2) "Leo looked at the pink one." passed with no donut anywhere in the frame. Both are now reasons to fail.


def remake_prompt(prompt, act, missing):
    """The prompt for a remade picture. It repeats the INTENDED PICTURE (the act), never the narrator's line: a quoted
    line ('"Next time," he said. "Sprinkles."') was drawn into the picture as garbled text on Dec 22. Speech marks are
    stripped from the judge's reason for the same cause."""
    clean = lambda t: re.sub(r'[\u201c\u201d"]', '', str(t or '')).strip().rstrip('.')
    return (prompt + ' MOST IMPORTANT, it must be clearly visible: %s. (Last try was wrong: %s.) Do not swap what Leo and '
            'Mia each do or hold. No written words, letters, captions, subtitles or speech bubbles anywhere in the picture.'
            % (clean(act), clean(missing)))


# 2026-12-22 (spider Short 20261222-f9cf, run 51150929232, my frame review): "Mia climbed the sofa." passed with LEO standing on
# the sofa in MIA's green sweater, because the question said to ignore clothes. The checker is now told who is who.
CAST = ['']


def set_cast(story):
    leo, mia = str(story.get('leo') or '').strip(), str(story.get('mia') or '').strip()
    CAST[0] = '' if not (leo and mia) else (
        'Leo is the man with curly hair and wears %s. Mia is the woman with a straight dark bob and wears %s. Fail if the WRONG one '
        'of them does the action in the narrator line, if either wears the other one\'s clothes, or if there is an extra person, head or '
        'limb. A close-up with nobody in it is fine. ' % (leo, mia))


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
                                                                  {'text': ASK.format(say=say, act=act, cast=CAST[0])}]}],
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
    story = json.loads(Path(story_p).read_text()); rep = {}; set_cast(story)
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


# 2026-12-22 (donut remake 20261222-6f59, run 51018620872, self-review 6/10): 13 of 24 stills failed the first check and
# only 6 of the 13 remakes passed. Every remake was drawn from the OPENING picture, which has no box and no donut in
# anyone's hands, so "Mia holds the open pink box, Leo bites the plain donut" had to be invented from nothing each time.
# Now a failed still is ALSO drawn from the nearest earlier picture that passed (it already holds the box and the props),
# 2 extra seeds named a21p_0, a21p_1. The pictures drawn from the opening picture are still tried first.
PREV_SEEDS = 2


# 2026-12-22 1:36 PM CT (owner's yes by voice, 1:34 PM CT: "Start it"). The spider Short gh749 (story 20261222-f9cf, my frame
# review 4 of 10) never shows the spider, and seven lines in a row show ONE picture: every remake of "A spider. On his
# armrest." failed, so each failed line fell back to the same neighbour. The picture model is good at two people on a
# sofa and bad at the small prop that carries the joke. Film answer: when the picture WITH the characters fails, cut to
# an INSERT, a close-up of the one object the line is about, with nobody in it. That is an easy picture to draw, it shows
# the thing the line names, and it breaks the row of copies. Tried LAST, after every remake with the characters.
INSERT_SEEDS = 2
INSERT_PREFIX = ("An extreme close-up in the same Pixar-style 3D animated world, the same place, colours and soft warm light as the "
                 "reference picture. NO people at all: no Leo, no Mia, no faces, no hands, no arms. No logos, no brand marks, no "
                 "written words, letters, captions or speech bubbles. One object fills most of the picture, sharp, in the middle. "
                 "Show ONLY this: ")
INSERT_ASK = ("A short cartoon story has this narrator line: {say!r}. The picture was meant to show: {act!r}. If ONE physical object "
              "(or animal, or thing in the room) is what this line is about, describe a close-up picture of only that object, with "
              "no people, hands or faces in it, in one plain sentence of at most 22 words: what it is, its colour, and what it "
              "sits on or in. The object must be something a viewer needs to SEE to follow the line (the spider, the glass with "
              "the spider inside, the open window, the plain donut on a napkin). If the line is about what a person does or feels "
              "and no single object tells it, answer none. Answer JSON only: {{\"insert\": \"the sentence, or none\"}}")


def ask_text(prompt, timeout=25):
    """One short text answer from the free Gemini keys, or '' when none answers (the caller then simply has no insert)."""
    keys = [k for k in (os.environ.get(n, '').strip() for n in ('GEMINI_API_KEY', 'GEMINI_API_KEY2', 'GEMINI_API_KEY3')) if k]
    body = json.dumps({'contents': [{'role': 'user', 'parts': [{'text': prompt}]}],
                       'generationConfig': {'temperature': 0, 'responseMimeType': 'application/json'}}).encode()
    for model in MODELS:
        for ki, key in enumerate(keys):
            if (ki, model) in _dead or _cool.get((ki, model), 0) > time.time(): continue
            try:
                req = urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent' % model, body,
                                             {'Content-Type': 'application/json', 'x-goog-api-key': key})
                d = json.load(urllib.request.urlopen(req, timeout=timeout))
                return ''.join(x.get('text', '') for x in d['candidates'][0]['content']['parts'] if not x.get('thought'))
            except urllib.error.HTTPError as e:
                if e.code == 404: _dead.update((k, model) for k in range(len(keys))); break
                _cool[(ki, model)] = time.time() + (65 if e.code == 429 else 30)
            except Exception:
                _cool[(ki, model)] = time.time() + 30
    return ''


def insert_idea(say, act):
    """The close-up that could stand in for a failed picture, or '' when the line is not about one object."""
    try:
        t = ask_text(INSERT_ASK.format(say=say, act=act))
        v = str(json.loads(re.search(r'\{.*\}', t, re.S).group(0)).get('insert', '')).strip()
    except Exception:
        return ''
    v = re.sub(r'[\u201c\u201d"]', '', v).strip()
    if not v or v.lower().strip('. ') in ('none', 'no', 'null') or len(v.split()) < 3 or len(v.split()) > 40: return ''
    return v


def picture_order(story):
    """Stills in STORY order. The first shot is the flash-forward: it shows the LAST picture at the very start (daily.py
    PUNCH PACE), so it is left out when its still comes again later; otherwise the last picture would count as the first
    one and could only ever fall back to the opening picture."""
    shots = story['shots']; order = [x['still'] for x in shots]
    return order[1:] if len(order) > 1 and order[0] in order[1:] else order

PREV_REACH = 4      # a passing picture at most this many pictures back may be the source


def passing_before(order, rep, still, reach=PREV_REACH):
    """The nearest earlier acting still that passed its own check (ok, really looked at), at most `reach` pictures back."""
    seen = []
    for x in order:
        if x not in seen: seen.append(x)
    if still not in seen: return None
    i = seen.index(still)
    for k in range(i - 1, max(-1, i - 1 - reach), -1):
        r = rep.get(seen[k])
        if r and r.get('ok') and not r.get('skipped'): return seen[k]
    return None


def jobs(story_p, report_p, master_repo_path, out_p, src_base=''):
    """src_base: an https address (ending in /) under which the passing stills can be downloaded as <still>.png; empty =
    remakes are drawn from the opening picture only (the behaviour before 2026-12-22)."""
    story = json.loads(Path(story_p).read_text()); rep = json.loads(Path(report_p).read_text())
    base = json.loads((Path(__file__).resolve().parents[5] / 'doodles_engine' / 'cutout' / 'sb' / ('%s.json' % story['id'])).read_text())
    by = {j['name']: j for j in base['jobs']}
    order = picture_order(story)
    js, sources = [], []
    for still, r in rep.items():
        if r['ok']: continue
        j = dict(by[still.rsplit('_', 1)[0]])
        j.pop('src_out', None); j['src'] = master_repo_path; j['seeds'] = 3; j['seed'] = int(j.get('seed', 31)) + 500
        j['prompt'] = remake_prompt(j['prompt'], r.get('act') or r['say'], r['missing'])
        js.append(j)
        prev = passing_before(order, rep, still) if src_base else None
        if prev:
            j2 = dict(j); j2['name'] = j['name'] + 'p'; j2['src'] = src_base + prev + '.png'; j2['seeds'] = PREV_SEEDS; j2['seed'] = int(j['seed']) + 250
            js.append(j2)
            if prev not in sources: sources.append(prev)
    inserts = []
    for still, r in rep.items():      # one close-up job for each failed picture whose line is about one object
        if r['ok']: continue
        idea = insert_idea(r['say'], r.get('act') or '')
        if not idea: continue
        j = by[still.rsplit('_', 1)[0]]
        js.append({'name': j['name'] + 'i', 'kind': 'insert', 'prompt': idea, 'src': master_repo_path, 'w': j['w'], 'h': j['h'],
                   'seed': int(j.get('seed', 31)) + 900, 'seeds': INSERT_SEEDS})
        r['insert'] = idea; inserts.append(still)
    if inserts:
        Path(report_p).write_text(json.dumps(rep, indent=1))
        print('insert close-ups (tried last):', '; '.join('%s = %s' % (k, rep[k]['insert']) for k in inserts))
    Path(out_p).write_text(json.dumps({'prefix': {**base['prefix'], 'insert': INSERT_PREFIX}, 'jobs': js}, indent=1))
    Path(str(out_p) + '.sources').write_text('\n'.join(sources) + ('\n' if sources else ''))
    print('remake jobs:', ' '.join(j['name'] for j in js))
    if sources: print('remake sources (earlier pictures that passed):', ' '.join(sources))
    return js


def sources(story_p, report_p):
    """Prints the passing stills the remake would draw from, one per line (picture_fix.sh uploads exactly these)."""
    story = json.loads(Path(story_p).read_text()); rep = json.loads(Path(report_p).read_text())
    order = picture_order(story); out = []
    for still, r in rep.items():
        if r['ok']: continue
        prev = passing_before(order, rep, still)
        if prev and prev not in out: out.append(prev)
    print('\n'.join(out))
    return out


def candidates(name, new_dir):
    """Remade pictures for one still, in the order they are tried: from the opening picture first, then from the earlier
    passing picture (the 'p' jobs, see jobs())."""
    return [Path(new_dir) / f'{name}_{s}.png' for s in range(3)] + [Path(new_dir) / f'{name}p_{s}.png' for s in range(PREV_SEEDS)]


def pick(story_p, stills, report_p, new_dir):
    story = json.loads(Path(story_p).read_text()); rep = json.loads(Path(report_p).read_text())
    order = picture_order(story); set_cast(story)
    fixed = {}
    for still, r in rep.items():
        if r['ok']: continue
        name = still.rsplit('_', 1)[0]
        for p in candidates(name, new_dir):
            v = ask(p, r['say'], r['act']) if p.is_file() else {'ok': False}
            if v['ok'] and not v.get('skipped'):   # 2026-12-21: a skipped check is not a pass (a24 'fixed' to another pink donut)
                shutil.copy(p, Path(stills) / f'{still}.png'); fixed[still] = 'remade (%s)' % p.stem; break
        if still not in fixed and r.get('insert'):     # 2026-12-22: the close-up of the object, with nobody in it
            for p in [Path(new_dir) / f'{name}i_{k}.png' for k in range(INSERT_SEEDS)]:
                v = ask(p, r['say'], 'A close-up with NO people in it, on purpose: ' + r['insert']) if p.is_file() else {'ok': False}
                if v['ok'] and not v.get('skipped'):
                    shutil.copy(p, Path(stills) / f'{still}.png'); fixed[still] = 'remade as a close-up (%s)' % p.stem; break
    # 2026-12-22: the fallback used to take the still of the line before it BY ITS OLD NAME, even when that still had
    # failed too. Run 51018620872: a22 "fell back to a21_0" and a23 "fell back to a22_0", both failed pictures, so
    # "Leo stopped chewing." showed Leo eating the PINK donut. A still may only fall back to a picture that passed the
    # check or was remade and passed; if there is none before it, the opening picture.
    good = {k for k, v in rep.items() if v['ok'] and not v.get('skipped')} | set(fixed)
    unchecked = {k for k, v in rep.items() if v.get('skipped')}
    reused = {}
    for still, r in rep.items():
        if r['ok'] or still in fixed: continue
        i = order.index(still)
        prev = next((order[k] for k in range(i - 1, -1, -1) if order[k] != still and (order[k] in good or order[k] in unchecked or not order[k].startswith('a'))), 'master_0')
        for x in story['shots']:
            if x['still'] == still: x['still'] = prev
        reused[still] = prev
    # 2026-12-22: a close-up has no faces, so the camera keeps the whole object in view (make.py FULL), also where a line reuses it
    for x in story['shots']:
        if fixed.get(x['still'], '').startswith('remade as a close-up'): x['frame'] = 'full'
    for k, v in rep.items():
        v['final'] = fixed.get(k) or (('reused ' + reused[k]) if k in reused else ('not checked' if v.get('skipped') else 'ok'))
    Path(story_p).write_text(json.dumps(story, indent=1))
    rewrite(story_p, stills, report_p, story, rep)
    Path(report_p).write_text(json.dumps(rep, indent=1))
    print('PICTURE FIX:', {**fixed, **{k: 'fell back to ' + v for k, v in reused.items()}})
    summary(story, rep)


# 2026-12-22 (owner, voice 4:25 PM CT: did you fix it by hand, or will the system handle the next ones?). When no picture could be
# made for a line, the line used to be spoken over its neighbour's picture. By hand I did what an editor does: pick a picture
# that exists and change the few words so they fit ("Mia climbed the sofa." became "Mia grabbed the pillow. For protection.").
# Now the system does the same, and the new line must pass the same picture check, or the old line and fallback stay.
REWRITE_ASK = ("You edit a short, funny cartoon story told by a narrator. There is no picture for line {n}: {say!r}. The whole story, line by "
               "line:\n{lines}\nPictures that exist (id = what it shows):\n{pics}\nChoose ONE picture and write a replacement for line {n} "
               "that is TRUE for that picture, keeps the story and the joke working with the lines before and after it, is at most 9 "
               "words, in the same simple style, and repeats no other line. Prefer a picture that is not used right before or after "
               "line {n}. If nothing works, answer none. Answer JSON only: {{\"still\": \"id or none\", \"say\": \"the new line\"}}")


def rewrite(story_p, stills, report_p, story=None, rep=None):
    """Give each line that reuses a neighbour's picture a picture of its own and words that fit it. Returns what changed.
    Never the first shot (the hook) and never the last line (the punchline)."""
    own = story is None
    if own: story = json.loads(Path(story_p).read_text()); rep = json.loads(Path(report_p).read_text()); set_cast(story)
    good = {k: v for k, v in rep.items() if (v.get('final') == 'ok' or str(v.get('final', '')).startswith('remade')) and not v.get('skipped')}
    shots = story['shots']; done = {}
    for k, r in rep.items():
        if not str(r.get('final', '')).startswith('reused'): continue
        i = next((n for n, x in enumerate(shots) if x['say'] == r['say']), 0)
        if i == 0 or i == len(shots) - 1: continue
        near = {shots[i - 1]['still'], shots[i + 1]['still']}; usable = {g: v for g, v in good.items() if g not in near}
        what = lambda v: v.get('insert') if 'close-up' in str(v['final']) else v.get('act')
        q = REWRITE_ASK.format(n=i + 1, say=r['say'], lines='\n'.join('%d. %s' % (n + 1, x['say']) for n, x in enumerate(shots)),
                               pics='\n'.join('%s = %s' % (g, what(v)) for g, v in usable.items()))
        st = say = why = ''
        for _try in range(3):        # a refused answer goes back with its reason (first live run, 51187792203: 0 of 3 rewritten and no word why)
            why = ''
            try:
                t = ask_text(q); j = json.loads(re.search(r'\{.*\}', t, re.S).group(0)); st, say = str(j.get('still', '')).strip(), str(j.get('say', '')).strip()
            except Exception: why = 'no answer from the free text model'; continue
            if st not in usable: why = 'picture %r is not one of the pictures' % st
            elif not 2 <= len(say.split()) <= 11: why = 'the line must be 2 to 9 words'
            elif say.lower() in [x['say'].lower() for x in shots]: why = 'that line is already in the story'
            else:
                v = ask(Path(stills) / (st + '.png'), say, what(good[st]))
                if v.get('skipped'): why = 'picture check not available'; break
                if not v['ok']: why = 'picture %s does not show it: %s' % (st, v.get('missing', ''))
            if not why: break
            q += '\nYour answer %s "%s" was refused: %s. Give a different one.' % (st, say, why)
        if why: print('LINE KEPT: %r, no rewrite (%s)' % (r['say'], why), flush=True); continue
        g = good[st]
        x = shots[i]; x['say_before'] = x['say']; x['say'] = say; x['still'] = st; x.pop('frame', None)
        if 'close-up' in str(g['final']): x['frame'] = 'full'
        r['final'] = 'rewritten to fit %s' % st; r['say_new'] = say; done[k] = (r['say'], say, st)
        print('LINE REWRITTEN: %r -> %r (picture %s)' % done[k], flush=True)
    if own:
        Path(story_p).write_text(json.dumps(story, indent=1)); Path(report_p).write_text(json.dumps(rep, indent=1)); summary(story, rep)
    return done


ENDING_SHOTS = 5     # the last pictures carry the twist, the punchline and the opening flash-forward


def summary(story, rep):
    """One plain line for the build log and the release: how many pictures show their line, and which lines got a
    reused picture. A reused picture in the ending is named apart, because the joke lives there."""
    order = picture_order(story)
    raw_n = len((story.get('raw') or {}).get('shots') or [])
    ok = [k for k, v in rep.items() if v.get('final') == 'ok']; rem = [k for k, v in rep.items() if str(v.get('final', '')).startswith('remade')]
    reu = [k for k, v in rep.items() if str(v.get('final', '')).startswith('reused')]; unc = [k for k, v in rep.items() if v.get('final') == 'not checked']
    end = [k for k in reu if raw_n and int(re.match(r'a(\d+)_', k).group(1)) >= raw_n - ENDING_SHOTS]
    line = 'PICTURES: %d of %d show their line (%d first try, %d remade); %d lines reuse an earlier picture%s%s%s' % (
        len(ok) + len(rem), len(rep), len(ok), len(rem), len(reu), (': ' + ' '.join(reu)) if reu else '',
        ('; ENDING reused: ' + ' '.join(end)) if end else '', ('; not checked: %d' % len(unc)) if unc else '')
    ins = [k for k in rem if 'close-up' in str(rep[k].get('final'))]
    if ins: line += '; %d of the remade are close-ups of the object with nobody in it: %s' % (len(ins), ' '.join(ins))
    rew = [k for k, v in rep.items() if str(v.get('final', '')).startswith('rewritten')]
    if rew: line += '; %d lines rewritten to fit a picture that exists: %s' % (len(rew), ' '.join(rew))
    print(line, flush=True)
    return {'line': line, 'ok': len(ok), 'remade': len(rem), 'reused': reu, 'ending_reused': end, 'not_checked': len(unc)}


def reset(story_p):
    """Every shot back on its own still (a<NN>_0 for an acting line, the opening picture otherwise), undoing earlier
    fallbacks, so the whole story can be checked again. The opening flash-forward and an 'extra' beat follow the shot they
    were built from (daily.py: the hook shows the last picture; the extra beat shows the picture before the last)."""
    story = json.loads(Path(story_p).read_text()); raw = (story.get('raw') or {})
    rs = raw.get('shots') or []
    own = ['a%02d_0' % i if (x.get('pic') == 'act' and x.get('act')) else 'master_0' for i, x in enumerate(rs)]
    says = [str(x.get('say', '')).strip() for x in rs]
    n = 0
    for x in story['shots']:
        x.pop('frame', None) if x.get('frame') == 'full' else None
        if x.get('say_before'): x['say'] = x.pop('say_before')       # undo a rewritten line, it is judged again
        if x['say'] in says:
            w = own[says.index(x['say'])]
            if x['still'] != w: x['still'] = w; n += 1
    if own:
        hook = story['shots'][0]
        if hook['say'] not in says and hook['still'] != own[-1]: hook['still'] = own[-1]; n += 1
        extra = str(raw.get('extra') or '').strip()
        for x in story['shots']:
            if extra and x['say'] == extra and len(own) > 1 and x['still'] != own[-2]: x['still'] = own[-2]; n += 1
    Path(story_p).write_text(json.dumps(story, indent=1))
    print('RESET: %d shots put back on their own still' % n)
    return n


if __name__ == '__main__':
    a = sys.argv[1:]
    {'check': lambda: check(*a[1:4]), 'jobs': lambda: jobs(*a[1:6]), 'pick': lambda: pick(*a[1:5]), 'sources': lambda: sources(*a[1:3]),
     'reset': lambda: reset(a[1]), 'rewrite': lambda: rewrite(*a[1:4])}[a[0]]()
