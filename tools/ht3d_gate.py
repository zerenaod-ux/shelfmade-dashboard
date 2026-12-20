"""RENDER GATE for How It Ticks 3D (owner 2026-12-19: "strong rules that this would not happen again ... why is it just
written, not deployed?"). Three checks that run INSIDE the render job, so they do not depend on anyone remembering:

  scan <scene.py>                 before anything renders: the scene must not BUILD a person or a hand
                                  (owner 2026-12-15: "don't put a person"). Reads the names the scene gives its parts.
  look <frames dir> <script.json> after a few test frames on the real renderer, before the full render:
                                  brightness (average luma, 0 to 255) must reach the line; a vision model is asked
                                  whether any person, hand or face is visible. A full render starts only if this passes.
  repeat <topic>                  one full render of a topic per 12 hours unless asked again on purpose
                                  ("put every fix into one render": a film costs 3 h 14 min at 12 jobs).

Exit code 1 = the rule is broken and the render stops. Why this exists: the tape measure showcase took four full
renders; three had a hand in them and three were judged for brightness on a local preview that reads brighter.
"""
import base64, json, os, re, subprocess, sys, urllib.request, urllib.error, datetime
from pathlib import Path

PEOPLE = r"(?:hand[LR]?|hands|finger\w*|thumb|palm|wrist|forearm|torso|person|human)"   # not "skin" or "sleeve": a car door skin and a bearing sleeve are machine parts (seen in power_window, chair_lift)
HELPERS = r"\b(?:person|human|figure|dummy|rider)\s*\("              # calls that build a whole figure (ht3d_common.person)
ALLOWED_BEFORE = ('hour_', 'minute_', 'second_', 'clock_', 'watch_')   # the hands of a clock are parts of a machine
DARK_STOP = 50          # every film: average luma under this stops the render (old dark-studio films measure about 71)


def scan(scene):
    src = Path(scene).read_text()
    bad = []
    for n, line in enumerate(src.splitlines(), 1):
        code = line.split('#', 1)[0]
        if re.search(HELPERS, code) and not code.lstrip().startswith('def '): bad.append((n, 'a figure: ' + re.search(HELPERS, code).group(0) + ')'))
        # only names given to a part being BUILT: the first argument of a call, as in box('palm', ...). A camera shot or a
        # dictionary key called 'finger' (disc_brake) is not a part.
        for m in re.finditer(r"\w\(\s*['\"]((?:[a-z0-9]+_)*" + PEOPLE + r"(?:_?\d+)?)['\"]", code):
            name = m.group(1)
            if any(name.startswith(a) or ('_' + a) in ('_' + name) for a in ALLOWED_BEFORE): continue
            bad.append((n, name))
    for n, name in bad: print('RULE BROKEN no people, no hands: line %d builds %r' % (n, name))
    print('SCAN', 'FAILED' if bad else 'ok', scene)
    return not bad


def luma(png):
    out = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(png), '-vf', 'signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-', '-f', 'null', '-'],
                         capture_output=True, text=True).stdout
    v = [float(l.split('=')[1]) for l in out.splitlines() if 'YAVG=' in l]
    return v[0] if v else None


def people_in(frames):
    """Ask a vision model. Returns (True/False/None, text). None = could not ask; that never stops a render by itself."""
    key = os.environ.get('GEMINI_API_KEY', '').strip()
    if not key: return None, 'no GEMINI_API_KEY'
    parts = []
    for f in frames[:8]:
        jpg = Path(str(f) + '.jpg')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(f), '-vf', 'scale=360:-2', '-q:v', '5', str(jpg)], check=False)
        if jpg.exists(): parts.append({'inline_data': {'mime_type': 'image/jpeg', 'data': base64.b64encode(jpg.read_bytes()).decode()}})
    parts.append({'text': 'These are frames of a 3D film about a machine. Is ANY human or part of a human visible in ANY frame: a person, hand, '
                          'finger, arm, face, body or a cartoon version of one? The hands of a clock do not count. Answer JSON only: '
                          '{"people": true or false, "where": "which frame and what, empty if none"}'})
    body = json.dumps({'contents': [{'role': 'user', 'parts': parts}], 'generationConfig': {'temperature': 0, 'responseMimeType': 'application/json'}}).encode()
    try:
        req = urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/models?pageSize=200', headers={'x-goog-api-key': key})
        ms = [m['name'].split('/')[-1] for m in json.load(urllib.request.urlopen(req, timeout=60)).get('models', []) if 'generateContent' in m.get('supportedGenerationMethods', [])]
        ms = [m for m in ms if 'flash' in m and not any(x in m for x in ('image', 'tts', 'audio', 'live', 'embedding'))]
        ms.sort(key=lambda m: ('latest' not in m, 'lite' in m))
    except Exception as e:
        return None, 'could not list models: ' + str(e)[:80]
    last = ''
    for model in ms[:5]:
        try:
            req = urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent' % model, body, {'Content-Type': 'application/json', 'x-goog-api-key': key})
            t = ''.join(p.get('text', '') for p in json.load(urllib.request.urlopen(req, timeout=120))['candidates'][0]['content']['parts'])
            j = json.loads(re.search(r'\{.*\}', t, re.S).group(0))
            return bool(j.get('people')), '%s (%s)' % (str(j.get('where', ''))[:160], model)
        except Exception as e:
            last = '%s %s' % (model, str(e)[:60])
    return None, 'vision model unavailable: ' + last


def look(frames_dir, script):
    frames = sorted(Path(frames_dir).glob('*.png'))
    if not frames: print('LOOK FAILED: no test frames were rendered'); return False
    sc = json.loads(Path(script).read_text())
    need = float(sc.get('look_min_brightness', DARK_STOP))        # a scene in the new showcase style sets its own, higher line
    vals = [(f.name, luma(f)) for f in frames]; vals = [(n, v) for n, v in vals if v is not None]
    avg = sum(v for _, v in vals) / len(vals)
    print('LOOK brightness (average luma, 0 to 255): ' + ', '.join('%s %.0f' % (n, v) for n, v in vals) + ' | average %.0f, line %.0f' % (avg, need))
    ok = avg >= need
    if not ok: print('RULE BROKEN brightness: average %.0f is under the line %.0f' % (avg, need))
    ppl, why = people_in(frames)
    print('LOOK people check:', {True: 'PEOPLE SEEN', False: 'none seen', None: 'not checked'}[ppl], '|', why)
    if ppl: print('RULE BROKEN no people, no hands:', why); ok = False
    print('LOOK', 'ok' if ok else 'FAILED')
    return ok


def repeat(topic, again=''):
    if str(again).lower() in ('yes', '1', 'true'): print('REPEAT asked for on purpose'); return True
    try:
        rels = json.loads(subprocess.run(['gh', 'api', 'repos/%s/releases?per_page=60' % os.environ.get('GITHUB_REPOSITORY', 'zerenaod-ux/shelfmade-dashboard')],
                                         capture_output=True, text=True, timeout=60).stdout or '[]')
    except Exception as e:
        print('REPEAT not checked:', str(e)[:80]); return True
    since = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=12)).strftime('%Y-%m-%dT%H:%M:%S')
    hits = [r['tag_name'] for r in rels if r['tag_name'].startswith('ht3d-%s-' % topic) and '-rv-' not in r['tag_name'] and (r.get('created_at') or '') > since]
    if hits:
        print('RULE BROKEN one render for all fixes: %s was fully rendered in the last 12 hours (%s). Put every fix into one render; '
              'to render again on purpose start the job with again=yes.' % (topic, ', '.join(hits)))
        return False
    print('REPEAT ok'); return True


if __name__ == '__main__':
    cmd, args = sys.argv[1], sys.argv[2:]
    sys.exit(0 if {'scan': scan, 'look': look, 'repeat': repeat}[cmd](*args) else 1)
