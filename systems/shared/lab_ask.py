"""LAB ASK (2026-12-20, 4:00 PM CT): one way for every lab (title lab, opening lab) to ask a free model, that never degrades in silence.

Why: on 2026-12-20 both live ShelfMade builds (runs 50680838653, 50684110458) got HTTP 429 from every free model in llm.py,
so the title lab kept the writer's title and the opening lab ran on local rules only, and nothing but a buried log line said so.
How It Ticks had already solved this (systems/howitticks/stations/script/opening_lab.py): Gemini first (the service is asked
which flash models the key can use), then the llm.py fallbacks. This module does the same for every brand, with:
  - spacing: at least GAP seconds between two calls of one build, so a lab's 2 to 4 calls don't burst a free quota;
  - retries: on 429/5xx, wait and try once more per model; then the next model; then llm.py; then llm.py once more after WAIT_LAST s;
  - a record: STATS says which model answered each call and how many calls fell to local rules, printed as
    "LAB ANSWERED BY ..." or "LAB RAN ON LOCAL RULES ONLY: <label>" so the build log and the card say it plainly.
ask(system, prompt) -> dict (parsed JSON), or raises LabUnanswered (the labs already treat a raise as "keep the writer's")."""
import json, os, re, sys, time, urllib.error, urllib.request
from pathlib import Path

GAP = float(os.environ.get('LAB_GAP_S', '4'))
WAIT_LAST = float(os.environ.get('LAB_WAIT_LAST_S', '20'))
STATS = {'calls': 0, 'answered': 0, 'local': 0, 'by': [], 'errors': []}
_last = [0.0]
_models_cache = []


class LabUnanswered(Exception):
    pass


def _space():
    d = time.time() - _last[0]
    if _last[0] and d < GAP: time.sleep(GAP - d)
    _last[0] = time.time()


def gemini_models(key):
    if _models_cache: return _models_cache
    try:
        req = urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/models?pageSize=200', headers={'x-goog-api-key': key})
        ms = [m['name'].split('/')[-1] for m in json.load(urllib.request.urlopen(req, timeout=60)).get('models', [])
              if 'generateContent' in m.get('supportedGenerationMethods', [])]
        fl = [m for m in ms if 'flash' in m and not any(x in m for x in ('image', 'tts', 'audio', 'live', 'embedding', 'thinking'))]
        fl.sort(key=lambda m: ('latest' not in m, 'lite' in m, 'preview' in m or 'exp' in m, [-int(x) for x in re.findall(r'\d+', m)[:2]] or [0]))
        _models_cache[:] = fl[:3]
    except Exception as e:
        STATS['errors'].append('gemini model list: ' + str(e)[:80])
    if not _models_cache: _models_cache[:] = ['gemini-flash-latest', 'gemini-2.5-flash', 'gemini-2.5-flash-lite']
    return _models_cache


def _gemini(system, prompt, temperature, max_tokens):
    key = os.environ.get('GEMINI_API_KEY', '').strip()
    if not key: return None, None
    text = (system + '\n\n' if system else '') + prompt
    body = json.dumps({'contents': [{'role': 'user', 'parts': [{'text': text}]}],
                       'generationConfig': {'temperature': temperature, 'maxOutputTokens': max_tokens, 'responseMimeType': 'application/json'}}).encode()
    for model in gemini_models(key):
        for attempt in range(2):
            try:
                req = urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent' % model, body,
                                             {'Content-Type': 'application/json', 'x-goog-api-key': key})
                d = json.load(urllib.request.urlopen(req, timeout=60))
                t = ''.join(p.get('text', '') for p in d['candidates'][0]['content']['parts'])
                return json.loads(re.search(r'\{.*\}', t, re.S).group(0)), 'gemini ' + model
            except urllib.error.HTTPError as e:
                STATS['errors'].append('gemini %s HTTP %s' % (model, e.code))
                if e.code in (400, 403, 404): break
                if attempt == 0: time.sleep(8 if e.code == 429 else 4)    # 429/5xx: one patient retry on this model
            except Exception as e:
                STATS['errors'].append('gemini %s %s' % (model, str(e)[:60])); break
    return None, None


def _fallback(system, prompt, temperature, max_tokens):
    root = Path(__file__).resolve().parents[2]
    if str(root) not in sys.path: sys.path.insert(0, str(root))
    import llm
    for k in range(2):
        try:
            return llm.json_call(system, prompt, temperature=temperature, max_tokens=max_tokens), 'llm.py'
        except Exception as e:
            STATS['errors'].append('llm.py: ' + str(e)[:100])
            if k == 0: time.sleep(WAIT_LAST)
    return None, None


def make(label, temperature=0.8, max_tokens=900, gemini=_gemini, fallback=_fallback):
    """Returns ask(system, prompt) for one lab. label names the lab in the log ('title lab', 'opening lab')."""
    def ask(system, prompt):
        STATS['calls'] += 1
        _space()
        for f in (gemini, fallback):
            d, by = f(system, prompt, temperature, max_tokens)
            if d is not None:
                STATS['answered'] += 1; STATS['by'].append('%s: %s' % (label, by))
                print('LAB ANSWERED BY', by, '(%s)' % label, flush=True)
                return d
        STATS['local'] += 1
        print('LAB RAN ON LOCAL RULES ONLY:', label, '|', ' || '.join(STATS['errors'][-6:])[:500], flush=True)
        raise LabUnanswered('%s: no model answered (%s)' % (label, (STATS['errors'][-1] if STATS['errors'] else 'no key')))
    return ask


def summary():
    return {'calls': STATS['calls'], 'answered': STATS['answered'], 'local_only': STATS['local'], 'by': STATS['by'][-6:]}
