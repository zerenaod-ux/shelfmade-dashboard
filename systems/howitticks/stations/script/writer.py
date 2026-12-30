"""How It Ticks WRITER (2026-12-27, hand-off build 2). Station: Script. The system writes a new film by itself.

WHY. Until today every How It Ticks script and every 3D scene was written by Claude in a chat. On 2026-12-27 the film
queue held 4 films that were not made yet, for a channel that posts 2 a day. Owner, by voice, 5:21 PM CT that day:
"make sure the handoff is close." From now a film is written here, with the free AI chain the other channels already
use (systems/shared/ai.py), and nothing it writes is trusted: every answer is CHECKED by code, the problems are sent back
to the writer, and a film that still fails after its tries is not made (the job prints HT WRITER BROKEN and goes on to
the next topic next time).

ONE RUN (workflow ht-write.yml, also by hand with a topic):
  1. SETTLE the films written before: read their look-check runs; a film whose look passed is marked `look_passed`
     (content-engine's delivery job then puts it in the render queue by itself), a refused one is marked with its reason.
  2. PICK the next topic from data/howitticks/topic-bank.json that has no script yet (at most MAX_PER_DAY new films a day,
     and none while WAITING_MAX films still wait for their look check).
  3. SCRIPT: the AI writes title, 7 to 9 beats, keyword, ending. Checked: word count (rules.yml script_words_min/max),
     no question opener, whole beats with unique names, and every rule of tools/ht3d_variety.py. A second AI call is a
     strict engineer who lists false statements; any false statement is a problem. Up to SCRIPT_TRIES tries.
  4. SCENE: the AI writes motion_modal/scenes/<topic>.scene.json in the parts language (ht3d_parts.py; the language text
     and the light_switch film are given as the example). Checked by ht3d_parts.check: the same dry run the render job
     runs. Up to SCENE_TRIES tries, each with the exact problems of the try before.
  5. WRITE the three files and the record data/howitticks/written.json. The workflow commits them and starts a look-only
     check. The owner still approves every film on its review card before it is posted.

Not decided by the AI: the visual idea (a camera idea the last 5 films did not use, picked here) and the file names.
Report lines: "HT WRITER WROTE <topic> ...", "HT WRITER BROKEN: ...", "HT WRITER idle: ...".
"""
import datetime, json, os, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools')); sys.path.insert(0, str(ROOT / 'motion_modal' / 'scenes')); sys.path.insert(0, str(ROOT / 'systems' / 'shared'))
import ht3d_variety as V          # noqa: E402
import ht3d_parts as P            # noqa: E402
import ht3d_camplan as C          # noqa: E402

BANK = ROOT / 'data' / 'howitticks' / 'topic-bank.json'
WRITTEN = ROOT / 'data' / 'howitticks' / 'written.json'
SCRIPTS = ROOT / 'scripts' / 'ht3d'
SCENES = ROOT / 'motion_modal' / 'scenes'
SCRIPT_TRIES, SCENE_TRIES = 6, 6      # 4 script tries were too few for the small free model (run 52188954498: 103, 143, 116, 168 words)
FAILS_MAX = 3                          # a topic that could not be written this many times is left alone
MAX_PER_DAY, WAITING_MAX = 2, 3
QUESTION = re.compile(r"^\s*(why|how|what|did|do|does|is|are|can|could|would|ever|have)\b", re.I)   # the same words as tools/ht3d_voice.py
PY = '"""How It Ticks 3D: %s. Made from parts: the picture is %s.scene.json (ht3d_compile.py). Written by the system (writer.py)."""\n' \
     'import os, sys\nsys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))\nfrom ht3d_compile import film\nfilm()\n'


def now(): return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def word_limits():
    t = (ROOT / 'systems' / 'howitticks' / 'rules.yml').read_text()
    g = lambda k, d: int((re.search(r'^%s:\s*(\d+)' % k, t, re.M) or [0, d])[1])
    return g('script_words_min', 140), g('script_words_max', 170)


def words(script): return sum(len(str(b.get('say', '')).split()) for b in script.get('beats', []))


def tidy_names(script):
    """Beat names are the code's job, not the AI's (live run 52189672057 lost three tries to names like 'adding_push_spring'):
    lower-case, letters digits and _, at most 16 characters, unique. The keyword's beat follows its beat."""
    beats = script.get('beats')
    if not isinstance(beats, list): return script
    seen = set(); kw = script.get('keywords') if isinstance(script.get('keywords'), list) else []
    for i, b in enumerate(beats):
        if not isinstance(b, dict): continue
        old = str(b.get('action', '')); n = re.sub(r'[^a-z0-9]+', '_', old.lower()).strip('_')[:16].strip('_') or 'beat%d' % (i + 1)
        if not n[0].isalpha(): n = ('b_' + n)[:16]
        while n in seen: n = (n[:13] + '_%d' % (i + 1))[:16]
        seen.add(n); b['action'] = n
        for k in kw:
            if isinstance(k, dict) and k.get('beat') == old: k['beat'] = n
    return script


def script_problems(topic, script, ledger):
    """Every broken rule of a script, as plain sentences the writer can act on."""
    out = []; beats = script.get('beats')
    if not isinstance(beats, list) or not 7 <= len(beats) <= 9: return ['"beats" must be a list of 7 to 9 beats']
    names = [str(b.get('action', '')) for b in beats]
    for b in beats:
        if not re.fullmatch(r'[a-z][a-z0-9_]{1,15}', str(b.get('action', ''))): out.append('beat name %r must be 2 to 16 lower-case letters, digits or _' % b.get('action'))
        if len(str(b.get('say', '')).split()) < 6: out.append('beat %s: its line is shorter than 6 words' % b.get('action'))
    if len(set(names)) != len(names): out.append('two beats have the same name')
    lo, hi = word_limits(); n = words(script)
    if not lo <= n <= hi: out.append('the script has %d words; it must have %d to %d (cut or add about %d)' % (n, lo, hi, (lo + hi) // 2 - n))
    if QUESTION.match(str(beats[0].get('say', ''))): out.append('the first line opens with a question word; open by SAYING the surprising thing')
    # 2026-12-30: was 3 to 9 words. The booking rule (content-engine ce_publisher.title_ok) is How or Why first, 4 to 8 words: roller
    # blind's 9-word title was approved by the owner and then skipped at every YouTube and Buffer booking.
    _t = str(script.get('title', '')).split()
    if not (4 <= len(_t) <= 8 and _t[0] in ('How', 'Why')): out.append('"title" must start with How or Why and be 4 to 8 words (the booking rule)')
    kw = script.get('keywords') or []
    if not (isinstance(kw, list) and len(kw) == 1 and kw[0].get('beat') in names and kw[0].get('word')):
        out.append('"keywords" must be one entry {"beat": <a beat name>, "word": <the part\'s name>} for the beat that names the key part')
    elif str(kw[0]['word']).lower() not in str(next(b for b in beats if b['action'] == kw[0]['beat'])['say']).lower():
        out.append('the keyword %r is not said in its beat %s' % (kw[0]['word'], kw[0]['beat']))
    if len(str(script.get('description', '')).split()) < 20: out.append('"description" must explain the mechanism in at least 20 words')
    return out + V.problems(topic, script, ledger)


def free_idea(ledger):
    """A camera idea the last 5 films did not use (never one that needs lens blur: SHARP v1 turned it off)."""
    used = [r.get('visual_idea') for r in ledger[-5:]]
    # 2026-12-27, first live run (52188954498): all four were in the last 5 films, the fallback was a used one, and the stapler
    # script was refused four times for an idea the AI never chose. rack_focus is last: since SHARP v1 it moves the camera
    # like any film and changes no focus. start_macro is never picked: it opens close, against "the whole machine first".
    for idea in ('hero_orbit', 'top_down', 'macro_flyby', 'slow_motion', 'rack_focus'):
        if idea not in used: return idea
    return next(i for i in ('hero_orbit', 'top_down', 'macro_flyby', 'slow_motion', 'rack_focus') if i != (used or [None])[-1])


SCRIPT_SYSTEM = """You write the narration for "How It Ticks": 45 second vertical videos that show, with a simple 3D model, how one everyday machine works.
Voice: plain spoken English, short sentences, present tense, said to "you". No jokes, no hype, no "let's dive in".
Shape (the build style): start from the simplest version of the machine, show it FAIL, add one part that fixes it, show the next failure, add the next part. Each part earns its place. 7 to 9 beats.
Rules:
- The FIRST line says the surprising thing about the machine at once. It never starts with Why, How, What, Did, Do, Does, Is, Are, Can, Could, Would, Ever or Have.
- %d to %d words in all, so with 8 beats each line is 18 to 21 words. Count them. A script that is too short or too long is thrown away.
- Every statement must be true physics and true engineering. Use the real name of the key part once ("It's called ...").
- No people, hands, fingers or faces are shown, so never describe one doing something on screen. "You" may push or pull.
- One plain everyday comparison at most ("like a bent ruler").
- The LAST line is one whole sentence that lands the idea. Never "which is why" or "that's why". Its type, ending_type, is one of: payoff_image, number, consequence, twist_back, notice_next_time, contrast.
Answer with ONE JSON object and nothing else:
{"title": "Why a ... (4 to 8 words, starts with How or Why)", "beats": [{"action": "short_snake_name", "say": "the line"}, ...], "keywords": [{"beat": "<beat that names the key part>", "word": "<the name, as said>"}], "description": "30 to 60 words explaining the mechanism for the video description", "ending_type": "<one type>"}"""

JUDGE_SYSTEM = """You are a strict mechanical engineer checking a short script about how an everyday machine works. List every statement that is false or misleading as physics or engineering. Simplifications that stay true are fine. A comparison or figure of speech ("like a hammer", "it bites") is NOT a false statement; judge only claims about how the machine works. IMPORTANT: the script BUILDS the machine step by step. It first describes a simpler, unfinished version and shows it fail ("push a plain wire through paper and it falls out"), then adds the part that fixes it. A line about an unfinished version is true when that unfinished version really would behave that way; do not call it false because the finished machine behaves differently (live run 52191066081 lost five tries to that). Answer with ONE JSON object: {"false": ["<the statement> - <what is wrong, in a few words>", ...]}. An empty list means every statement is true."""

SCENE_SYSTEM = """You describe a simple 3D model of an everyday machine as JSON, for a 45 second video. A program builds it from your description, works out every camera from your sizes, and REFUSES it when a rule is broken. You get the rules, one complete example, and the narration. A first-time viewer must recognise the machine from the picture alone: build its real outer shape (body, arm, handle, housing) and not just blocks, mount every part on something (nothing floats in the air, parts rest on the base or on each other), and make the first beat show a complete, recognisable simple version. Build the machine from few, clear parts (10 to 22) with true proportions, in metres, z up, the floor at z = 0, the viewer on the -y side. Keep everything within about 0.15 m. Give the parts strong, different colours: the floor and the back wall must be clearly coloured, and at least three part materials must be strongly coloured (red, orange, yellow, green, blue), never grey on grey. Every beat of the narration needs an entry: "about" names the part that beat talks about, and "moves" shows what the line says (a part that is added in a beat gets an "appear" move in that beat and no part appears before its beat). No people, hands or fingers, and no part named after one. Two parts must not share the same space: when you need the same thing in two shapes (a straight staple and a bent one), place both and list each in the other's "touches", show one with "appear" and take the other away with "hide". A see-through part ("cover": true) must use a material of kind "xray". Answer with ONE JSON object in exactly the language below and nothing else.

THE LANGUAGE AND WHAT IS CHECKED:
%s

A COMPLETE EXAMPLE (the film "Why a Light Switch Snaps"):
%s"""


def language_text():
    doc = P.__doc__; return doc[doc.index('THE SCENE FILE'):]


def write_script(row, ledger, ask, say=print):
    lo, hi = word_limits(); last = None; prev = None; idea = free_idea(ledger)
    banned = [r.get('ending_type') for r in ledger[-1:]]; keys = sorted({r.get('key') for r in ledger[-10:] if r.get('key')})
    base = ('Machine: %s. What must be explained: %s. Do not use ending_type %s. The last sentence must not start with any of: %s.'
            % (row['machine'], row['fact'], ', '.join(map(str, banned)) or '(any is fine)', '; '.join(keys) or '(none)'))
    for i in range(SCRIPT_TRIES):
        try: s = ask(SCRIPT_SYSTEM % (lo, hi), base + ('' if not last else '\nYour last answer broke these rules. Keep what was good, fix every problem, and send the whole JSON again:\n- ' + '\n- '.join(last[:12])
                                                    + ('' if not prev else '\nYour last answer was (%d words):\n%s' % (words(prev), json.dumps({k: prev.get(k) for k in ('title', 'beats', 'keywords', 'description', 'ending_type')}, ensure_ascii=False)))),
                     'ht-writer script %s try %d' % (row['topic'], i + 1))
        except Exception as e: last = ['no usable answer (%s)' % str(e)[:120]]; say('  script try %d: %s' % (i + 1, last[0])); continue
        if not isinstance(s, dict): last = ['the answer was not one JSON object']; continue
        s = {'topic': row['topic'], 'title': s.get('title'), 'style': 'build', 'beats': s.get('beats'), 'keywords': s.get('keywords'), 'description': s.get('description'),
             'ending_type': s.get('ending_type'), 'visual_idea': idea}
        s = tidy_names(s); prev = s
        last = script_problems(row['topic'], s, ledger)
        if not last:
            try: false = (ask(JUDGE_SYSTEM, 'Machine: %s.\nScript:\n%s' % (row['machine'], '\n'.join(b['say'] for b in s['beats'])), 'ht-writer facts %s try %d' % (row['topic'], i + 1)) or {}).get('false') or []
            except Exception as e: false = []; say('  fact check did not answer (%s); the script goes on unchecked by the judge' % str(e)[:80]); s['fact_check'] = 'not answered'
            if false: last = ['a strict engineer says this is false, rewrite it true: ' + str(x)[:200] for x in false[:6]]
            else: s.setdefault('fact_check', 'no false statement found by the judge')
        say('  script try %d: %d words, %s' % (i + 1, words(s), 'ok' if not last else '%d problems: %s' % (len(last), ' | '.join(last[:3])[:300])))
        if not last: return s, i + 1
    return None, last


def write_scene(row, script, ask, say=print):
    example = json.dumps(P.load('light_switch'), indent=1); last = None; prev = None
    system = SCENE_SYSTEM % (language_text(), example)
    base = ('Machine: %s. %s\nThe narration, beat by beat (your "order" must be exactly these beat names, in this order):\n%s\nThe key part is named in beat "%s".'
            % (row['machine'], row['fact'], '\n'.join('%s: %s' % (b['action'], b['say']) for b in script['beats']), script['keywords'][0]['beat']))
    for i in range(SCENE_TRIES):
        try: sc = ask(system, base + ('' if not last else '\nThe program refused your last scene. Keep what was good, fix every problem, and send the whole JSON again:\n- ' + '\n- '.join(last[:14])
                                      + ('' if not isinstance(prev, dict) else '\nYour last scene was:\n' + json.dumps(prev, ensure_ascii=False)[:14000])), 'ht-writer scene %s try %d' % (row['topic'], i + 1))
        except Exception as e: last = ['no usable answer (%s)' % str(e)[:120]]; say('  scene try %d: %s' % (i + 1, last[0])); continue
        prev = sc
        try: last = P.check(sc, script, row['topic']) if isinstance(sc, dict) else ['the answer was not one JSON object']
        except Exception as e: last = ['the scene could not be read: %s. Follow the language exactly.' % str(e)[:160]]
        if not last and not 6 <= len(sc.get('parts', [])) <= 30: last = ['use 10 to 22 parts (you used %d)' % len(sc.get('parts', []))]
        say('  scene try %d: %s' % (i + 1, 'ok, %d parts' % len(sc['parts']) if not last else '%d problems: %s' % (len(last), ' | '.join(last[:3])[:300])))
        if not last:
            sc['note'] = 'Written by the system (systems/howitticks/stations/script/writer.py) on %s, try %d. Check before any render: python3 tools/ht3d_dry_run.py %s' % (now()[:10], i + 1, row['topic'])
            return sc, i + 1
    return None, last


def load_written():
    try: return json.loads(WRITTEN.read_text())
    except (OSError, ValueError): return {'note': 'Films written by the system (systems/howitticks/stations/script/writer.py). Kept by the ht-write job; never edit by hand. '
                                                  'state: look_started, look_passed (content-engine queues it), look_refused, write_failed.', 'films': []}


def settle(written, runs_of, say=print):
    """Read the look-check run of every film still waiting. runs_of(topic) -> newest look-only run {'status','conclusion','id'} or None."""
    for f in written['films']:
        if f.get('state') != 'look_started': continue
        r = runs_of(f['topic'])
        if not r or r.get('status') != 'completed': continue
        f['look_run'] = r.get('id'); f['settled'] = now()
        if r.get('conclusion') == 'success':
            # 2026-12-27: the rules can get stricter between the writing and the look check (they did the same evening: the first
            # stapler passed its look check after a colour repair, then the dry run got a colour check it fails). A film is
            # only passed on when it STILL passes today's dry run.
            try: late = P.check(P.load(f['topic']), json.loads(Path(P.script_path(f['topic'])).read_text()), f['topic'])
            except Exception as e: late = ['its files could not be read: %s' % str(e)[:100]]
            if late:
                f['state'] = 'write_failed'; f['fails'] = f.get('fails', 0) + 1; f['reason'] = 'passed its look check (run %s) but fails today\'s dry run: %s' % (r.get('id'), ' | '.join(late[:3])[:300])
                say('HT WRITER BROKEN: %s passed its look check but fails today\'s dry run; it will be written again' % f['topic']); continue
            f['state'] = 'look_passed'; say('HT WRITER: %s passed its look check (run %s); content-engine will queue it' % (f['topic'], r.get('id')))
        else: f['state'] = 'look_refused'; f['reason'] = 'look-only run %s ended %s' % (r.get('id'), r.get('conclusion')); say('HT WRITER BROKEN: %s was refused by its look check (run %s)' % (f['topic'], r.get('id')))
    return written


def pick(bank, written, today):
    done = {f['topic'] for f in written['films'] if f.get('state') != 'write_failed' or f.get('fails', 1) >= FAILS_MAX}
    if sum(1 for f in written['films'] if f.get('state') == 'look_started') >= WAITING_MAX: return None, 'idle: %d films still wait for their look check' % WAITING_MAX
    if sum(1 for f in written['films'] if str(f.get('at', '')).startswith(today) and f.get('state') != 'write_failed') >= MAX_PER_DAY: return None, 'idle: %d films written today already' % MAX_PER_DAY
    for row in bank.get('topics', []):
        again = any(f['topic'] == row['topic'] and f.get('state') == 'write_failed' for f in written['films'])   # its old files may still lie there
        if row['topic'] in done or ((SCRIPTS / (row['topic'] + '.json')).exists() and not again): continue
        return row, None
    return None, 'BROKEN: the topic bank is used up (data/howitticks/topic-bank.json); add machines'


def write_film(row, ledger, ask, say=print):
    """Returns (record, files) where files = {path: text}; files is empty when the film could not be written."""
    rec = {'topic': row['topic'], 'machine': row['machine'], 'at': now()}
    script, n = write_script(row, ledger, ask, say)
    if script is None: rec.update(state='write_failed', reason='script: ' + ' | '.join(n[:4])[:500]); return rec, {}
    scene, m = write_scene(row, script, ask, say)
    if scene is None: rec.update(state='write_failed', reason='scene: ' + ' | '.join(m[:4])[:500]); return rec, {}
    script['note_written'] = 'Written by the system on %s (writer.py): script on try %d, scene on try %d. The owner approves the film on its review card.' % (now()[:10], n, m)
    rec.update(state='look_started', title=script['title'], words=words(script), script_tries=n, scene_tries=m, parts=len(scene['parts']), visual_idea=script['visual_idea'], ending_type=script['ending_type'])
    files = {SCRIPTS / (row['topic'] + '.json'): json.dumps(script, indent=2, ensure_ascii=False) + '\n',
             SCENES / (row['topic'] + '.scene.json'): json.dumps(scene, indent=1, ensure_ascii=False) + '\n',
             SCENES / (row['topic'] + '.py'): PY % (script['title'].lower(), row['topic'])}
    return rec, files


def gh_runs_of(topic):
    out = subprocess.run(['gh', 'run', 'list', '-w', 'ht3d-film-cpu.yml', '-L', '60', '--json', 'databaseId,status,conclusion,displayTitle'], capture_output=True, text=True).stdout
    for r in json.loads(out or '[]'):
        if r.get('displayTitle', '').strip() == 'ht3d-film-cpu %s (look check)' % topic: return {'id': r['databaseId'], 'status': r['status'], 'conclusion': r['conclusion']}
    return None


def main(argv):
    import ai
    ask = lambda system, prompt, label: ai.ask_json(system, prompt, label=label, temperature=.7, max_tokens=8000)
    written = settle(load_written(), gh_runs_of)
    bank = json.loads(BANK.read_text()); want = argv[1] if len(argv) > 1 and argv[1] else None
    if want:
        row = next((r for r in bank['topics'] if r['topic'] == want), None); why = None if row else 'BROKEN: topic %s is not in the bank' % want
    else: row, why = pick(bank, written, now()[:10])
    wrote = ''
    if row is None: print('HT WRITER ' + why)
    else:
        print('HT WRITER writes %s (%s)' % (row['topic'], row['machine']))
        rec, files = write_film(row, V.load_ledger(), ask)
        before = next((f for f in written['films'] if f['topic'] == row['topic']), None)
        if rec.get('state') == 'write_failed': rec['fails'] = (before or {}).get('fails', 0) + 1
        written['films'] = [f for f in written['films'] if f['topic'] != row['topic']] + [rec]
        for p, text in files.items(): p.write_text(text)
        if files: wrote = row['topic']; print('HT WRITER WROTE %s: "%s", %d words, %d parts, script try %d, scene try %d' % (row['topic'], rec['title'], rec['words'], rec['parts'], rec['script_tries'], rec['scene_tries']))
        else: print('HT WRITER BROKEN: %s could not be written. %s' % (row['topic'], rec['reason']))
    WRITTEN.parent.mkdir(parents=True, exist_ok=True); WRITTEN.write_text(json.dumps(written, indent=1, ensure_ascii=False) + '\n')
    if os.environ.get('GITHUB_OUTPUT'): open(os.environ['GITHUB_OUTPUT'], 'a').write('wrote=%s\n' % wrote)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
