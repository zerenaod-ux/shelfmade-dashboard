"""RENDER GATE for How It Ticks 3D (owner 2026-12-19: "strong rules that this would not happen again ... why is it just
written, not deployed?"). Three checks that run INSIDE the render job, so they do not depend on anyone remembering:

  scan <scene.py>                 before anything renders: the scene must not BUILD a person or a hand
                                  (owner 2026-12-15: "don't put a person"). Reads the names the scene gives its parts.
  look <frames dir> <script.json> [render log]   after a few test frames on the real renderer, before the full render:
                                  brightness (average luma, 0 to 255) must reach the line; a vision model is asked
                                  whether any person, hand or face is visible. A full render starts only if this passes.
                                  Since 2026-12-22, for films under the new rules: brightness line 115 after the
                                  exposure is set, colour must not be washed out, and the camera must really push in
                                  on the key part and pull back at the end (read from the render log).
  expose <frames dir> [stops]     prints the exposure the film should render with, from the measured test frames.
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
# 2026-12-22 (owner after garage door, differential, pull starter: brightness and picture "not impressive"). Those three
# measured 141, 103 and 90 (average luma of the film, ffmpeg signalstats YAVG, 0 to 255). The target of 115 was only
# printed on the review card; the stop line was 50, so 90 passed. For every film under the new rules (a script with
# visual_idea) the look check now SETS the exposure from the measured frames and the line is enforced.
BRIGHT_TARGET = 130     # what the look check steers the 8 test frames to
BRIGHT_LINE = 115       # new-rule films: under this after the exposure is set, the render does not start
SAT_LINE = 12           # new-rule films: average colour saturation (signalstats SATAVG, 0 to 255) of the test frames. The three weak films measured 9, 4 and 23; the first look-v2 checks on 2026-12-22 measured 16 to 26
PUSH_MIN, PULL_MIN = 1.8, 1.4   # camera: the key push-in and the final pull-back, as size-on-screen ratios (ht3d_camplan.py)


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


def edges(png):
    """How crisp a frame is: the average of its edge picture (ffmpeg sobel), 0 to 255. A soft frame has weak edges."""
    out = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(png), '-vf', 'format=gray,sobel,signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-', '-f', 'null', '-'],
                         capture_output=True, text=True).stdout
    v = [float(l.split('=')[1]) for l in out.splitlines() if 'YAVG=' in l]
    return v[0] if v else None


def sat(png):
    out = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(png), '-vf', 'signalstats,metadata=print:key=lavfi.signalstats.SATAVG:file=-', '-f', 'null', '-'],
                         capture_output=True, text=True).stdout
    v = [float(l.split('=')[1]) for l in out.splitlines() if 'SATAVG=' in l]
    return v[0] if v else None


def stops_for(avg, target=BRIGHT_TARGET):
    """Exposure change, in stops, that should bring an average luma of `avg` to the target. 0 when it is already within
    8 of it. MEASURED on the real renderer with look v2 on 2026-12-22: +0.5 stops moved the garage door from 98 to 119
    and +0.4 stops moved the differential from 104 to 116, so one stop is worth about 36 luma near the target. (The
    first version assumed a doubling curve, set +0.4 for the differential and landed at 116, just over the line.)"""
    if not avg or abs(avg - target) <= 8: return 0.
    return round(max(-1.5, min(2.0, (target - avg) / 36.)), 2)


def expose(frames_dir, current='0'):
    """Prints ONE number: the exposure (stops) the film should render with, from the test frames already in the folder
    (rendered at `current` stops). The look job renders the frames again with it before the gate judges them."""
    vals = [luma(f) for f in sorted(Path(frames_dir).glob('*.png'))]; vals = [v for v in vals if v is not None]
    try: cur = float(current or 0)
    except ValueError: cur = 0.
    if not vals: print(cur); return True
    avg = sum(vals) / len(vals)
    print(round(cur + stops_for(avg), 2))
    sys.stderr.write('EXPOSE average %.0f at %.2f stops, target %d -> %.2f stops\n' % (avg, cur, BRIGHT_TARGET, cur + stops_for(avg)))
    return True


def camera_check(log):
    """Reads the line the scene prints (ht3d_build.move_cam): CAMERA CHECK ... push_in=x2.14 pull_back=x1.70. Returns
    (ok or None when the line is not there, text)."""
    try: txt = Path(log).read_text(errors='replace')
    except OSError: return None, 'no render log'
    m = re.search(r'CAMERA CHECK idea=(\S+) key_beat=(\S+) push_in=x([\d.]+) pull_back=x([\d.]+)', txt)
    if not m: return None, 'the scene printed no CAMERA CHECK line'
    push, pull = float(m.group(3)), float(m.group(4))
    return (push >= PUSH_MIN and pull >= PULL_MIN), 'idea %s, push-in x%.2f on beat %s (line x%.1f), final pull-back x%.2f (line x%.1f)' % (
        m.group(1), push, m.group(2), PUSH_MIN, pull, PULL_MIN)


def people_in(frames, question=None, raw=False):
    """Ask a vision model. Returns (True/False/None, text). None = could not ask; that never stops a render by itself."""
    key = os.environ.get('GEMINI_API_KEY', '').strip()
    if not key: return None, 'no GEMINI_API_KEY'
    parts = []
    for f in frames[:8]:
        jpg = Path(str(f) + '.jpg')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(f), '-vf', 'scale=360:-2', '-q:v', '5', str(jpg)], check=False)
        if jpg.exists(): parts.append({'inline_data': {'mime_type': 'image/jpeg', 'data': base64.b64encode(jpg.read_bytes()).decode()}})
    parts.append({'text': question or ('These are frames of a 3D film about a machine. Is ANY human or part of a human visible in ANY frame: a person, hand, '
                          'finger, arm, face, body or a cartoon version of one? The hands of a clock do not count. Answer JSON only: '
                          '{"people": true or false, "where": "which frame and what, empty if none"}')})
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
            if raw: return j, model
            return bool(j.get('people')), '%s (%s)' % (str(j.get('where', ''))[:160], model)
        except Exception as e:
            last = '%s %s' % (model, str(e)[:60])
    return None, 'vision model unavailable: ' + last


VIEWER_LINE = 6    # 2026-12-27. My choice, not a measured line: set after the first two films made from parts were looked at by
                   # eye (light_switch read clearly as a switch; the writer's first stapler was grey blocks on a floor). The scores
                   # the judge really gives are printed for every film; move the line when a few are known.


def viewer_judge(frames, sc):
    """For films made from parts (and so for every film the writer writes): can a viewer tell what this is?
    Returns (score 1 to 10 or None when it could not be asked, why). None never stops a film."""
    q = ('These are 8 frames, in order, of a short 3D video titled "%s". The narration starts: "%s". Judge as a first-time viewer, strictly. '
         'Score 1 to 10: can you tell what machine this is from the pictures, is the machine large and clear in the picture (not a small thing on an empty floor), '
         'do the parts look like a built mechanism (connected, different colours) and not loose grey blocks? 10 = clearly this machine and good to watch, '
         '5 = some frames read, most do not, 1 = unrecognisable. Answer JSON only: {"score": <number>, "why": "<the two biggest faults, or what is good, under 40 words>"}'
         % (str(sc.get('title', ''))[:80], str((sc.get('beats') or [{}])[0].get('say', ''))[:160]))
    j, model = people_in(frames, question=q, raw=True)
    if not isinstance(j, dict):
        return None, str(model)
    try: return float(j.get('score')), '%s (%s)' % (str(j.get('why', ''))[:240], model)
    except (TypeError, ValueError): return None, 'no score in the answer (%s)' % model


def look(frames_dir, script, log=''):
    # 2026-12-26: the same judgement as before, and it now also says WHAT is broken in a small file (LOOK_JSON=<path>), so
    # the look job's self-repair (tools/ht3d_repair.py) knows whether it is colour, brightness, the camera or people.
    # No line was changed.
    res = {'ok': False, 'broken': [], 'brightness': None, 'brightness_line': None, 'saturation': None, 'saturation_line': SAT_LINE}
    def out(ok):
        res['ok'] = bool(ok)
        if os.environ.get('LOOK_JSON'):
            try: Path(os.environ['LOOK_JSON']).write_text(json.dumps(res))
            except OSError as e: print('LOOK result file not written:', e)
        return ok
    frames = sorted(Path(frames_dir).glob('*.png'))
    if not frames: print('LOOK FAILED: no test frames were rendered'); res['broken'].append('no frames'); return out(False)
    sc = json.loads(Path(script).read_text())
    new_rules = bool(sc.get('visual_idea')) and not sc.get('style_test')    # films written under the 2026-12-22 rules
    need = float(sc.get('look_min_brightness', BRIGHT_LINE if new_rules else DARK_STOP))   # a scene may set its own line
    vals = [(f.name, luma(f)) for f in frames]; vals = [(n, v) for n, v in vals if v is not None]
    avg = sum(v for _, v in vals) / len(vals)
    res['brightness'], res['brightness_line'] = round(avg, 1), need
    print('LOOK brightness (average luma, 0 to 255): ' + ', '.join('%s %.0f' % (n, v) for n, v in vals) + ' | average %.0f, line %.0f' % (avg, need))
    ok = avg >= need
    if not ok: print('RULE BROKEN brightness: average %.0f is under the line %.0f' % (avg, need)); res['broken'].append('brightness')
    sv = [x for x in (sat(f) for f in frames) if x is not None]
    if sv:
        savg = sum(sv) / len(sv); res['saturation'] = round(savg, 1)
        print('LOOK colour (average saturation, 0 to 255): %.0f, line %d%s' % (savg, SAT_LINE, '' if new_rules else ' (not enforced for this film)'))
        if new_rules and savg < SAT_LINE: print('RULE BROKEN colour: the picture is washed out, saturation %.0f is under %d' % (savg, SAT_LINE)); ok = False; res['broken'].append('colour')
    # 2026-12-27 (owner: the doorbell film was blurred). Printed for every look check so a line can be set from real numbers;
    # NOT a stop yet: no number exists for a film made with the lens blur off. Do not invent the line.
    ev = [(f.name, edges(f)) for f in frames]; ev = [(n, v) for n, v in ev if v is not None]
    if ev:
        res['sharpness'] = round(sum(v for _, v in ev) / len(ev), 2)
        print('LOOK sharpness (average edge strength, sobel, 0 to 255): ' + ', '.join('%s %.1f' % x for x in ev) + ' | average %.1f (measured, no line yet)' % res['sharpness'])
    if log:
        cok, why = camera_check(log)
        print('LOOK camera:', {True: 'ok', False: 'TOO FLAT', None: 'not checked'}[cok], '|', why)
        if new_rules and cok is not True: print('RULE BROKEN camera: every film needs a clear push-in on the key part and a pull-back to the whole machine'); ok = False; res['broken'].append('camera')
    ppl, why = people_in(frames)
    print('LOOK people check:', {True: 'PEOPLE SEEN', False: 'none seen', None: 'not checked'}[ppl], '|', why)
    if ppl: print('RULE BROKEN no people, no hands:', why); ok = False; res['broken'].append('people')
    # 2026-12-27: films made from parts (scene file next to the scene) get a viewer's judgement too. The writer's first film
    # passed every measured gate after the colour repair and was still loose grey blocks (look-only 52191771678).
    topic = Path(script).stem
    if (Path(__file__).resolve().parent.parent / 'motion_modal' / 'scenes' / (topic + '.scene.json')).is_file():
        score, why = viewer_judge(frames, sc); res['viewer'] = score
        print('LOOK viewer check: %s | %s' % ('not checked' if score is None else 'score %.0f of 10, line %d' % (score, VIEWER_LINE), why))
        if score is not None and score < VIEWER_LINE:
            print('RULE BROKEN viewer: a first-time viewer scores it %.0f of 10 (line %d): %s' % (score, VIEWER_LINE, why)); ok = False; res['broken'].append('viewer')
    print('LOOK', 'ok' if ok else 'FAILED')
    return out(ok)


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
    # 2026-12-24: also refuse a second full render of a topic while an OLDER one is still running. pocket_knife was
    # started twice on Dec 24 (runs 51480301819 at 01:13 UTC and 51486148820 at 01:51 UTC, 38 minutes apart) and both
    # rendered the whole film: the release check above only sees FINISHED renders. Look checks do not count.
    twin = running_twin(topic)
    if twin:
        print('RULE BROKEN one render for all fixes: %s is already rendering in run %s. This run stops; nothing is lost.' % (topic, twin))
        return False
    print('REPEAT ok'); return True


def running_twin(topic, runs=None, me=None):
    """Id of an older full render of `topic` that is still queued or running, or None."""
    me = str(me or os.environ.get('GITHUB_RUN_ID', ''))
    if runs is None:
        try:
            runs = []
            for st in ('in_progress', 'queued'):
                runs += json.loads(subprocess.run(['gh', 'api', 'repos/%s/actions/workflows/ht3d-film-cpu.yml/runs?status=%s&per_page=30'
                                                   % (os.environ.get('GITHUB_REPOSITORY', 'zerenaod-ux/shelfmade-dashboard'), st)],
                                                  capture_output=True, text=True, timeout=60).stdout or '{}').get('workflow_runs', [])
        except Exception as e:
            print('REPEAT running twin not checked:', str(e)[:80]); return None
    mine = [r for r in runs if str(r.get('id')) == me]
    my_time = (mine[0].get('created_at') if mine else None) or '9999'
    for r in runs:
        title = (r.get('display_title') or '').strip()
        if str(r.get('id')) == me or 'look check' in title: continue
        if title == 'ht3d-film-cpu %s' % topic and (r.get('created_at') or '') < my_time: return r.get('id')
    return None


if __name__ == '__main__':
    cmd, args = sys.argv[1], sys.argv[2:]
    sys.exit(0 if {'scan': scan, 'look': look, 'repeat': repeat, 'expose': expose}[cmd](*args) else 1)
