"""SHARED AI CALLER (2026-12-20, 4:30 PM CT): one free-model chain for every system, with a record of what answered.

Why: on 2026-12-20 the free Gemini quota of GEMINI_API_KEY ran out (HTTP 429 on every flash model). A MindLore build wrote one
story and then timed out retrying (run 50675291801), ShelfMade's labs ran on local rules, How It Ticks lab steps waited 25 min.
GEMINI_API_KEY2 and GEMINI_API_KEY3 existed as secrets but only two script jobs passed them; every other caller saw one key.

Chain, FREE ONLY, in this order, each tried only if its key is in the environment:
  GEMINI_API_KEY, GEMINI_API_KEY2, GEMINI_API_KEY3   (Google AI Studio free tier, flash models the key itself lists)
  then llm.py's list: GROQ, CEREBRAS, OPENROUTER (':free' models only), MISTRAL, then the keyless LLM7 and OVH services.
A provider that answers 429 is marked EXHAUSTED for the rest of this run and skipped (no 25-minute waits on a dead quota).
Every call prints one line: "AI ANSWERED BY <provider> <model> (<label>)" or "AI FELL BACK: <label> ..." or
"AI RAN ON LOCAL RULES ONLY: <label> ...", and is added to the JSON file named by $AI_USAGE_FILE (if set), so a job can keep it.

  ask_text(system, prompt, label='...') -> str      ask_json(system, prompt, label='...') -> dict
  both raise AIUnanswered when nothing answered; callers keep their local rules then.
  status() -> {provider: 'ok' | 'exhausted' | 'cooling' | 'error ...' | 'no key'} for this run.
  2026-12-21: a 429 that says per DAY marks a provider 'exhausted' for the run; any other 429 (per minute) only pauses it
  for 65 s ('cooling'), because one burst of calls was making a whole 75-min run write with no AI at all."""
import json, os, re, sys, time, urllib.error, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GEMINI_KEYS = ('GEMINI_API_KEY', 'GEMINI_API_KEY2', 'GEMINI_API_KEY3')
GAP = float(os.environ.get('AI_GAP_S', '2'))
STATE = {}          # provider -> 'ok' | 'exhausted' | 'error ...'
_models = {}
_ok = set()       # models that answered in this run
_cool = {}        # 2026-12-21: provider -> time a per-MINUTE 429 lets it try again (a per-day 429 is 'exhausted' for the run)
_busy = {}        # 2026-12-21: model -> time it last answered 503 or timed out; skipped on every key for 10 minutes
_dayout = {}      # 2026-12-21 9:00 AM CT: (key env, model) -> True once THAT model's per-day quota on THAT key is gone
_last = [0.0]


class AIUnanswered(Exception):
    pass


def _log(rec):
    print(rec['line'], flush=True)
    f = os.environ.get('AI_USAGE_FILE')
    if not f: return
    try:
        p = Path(f); d = json.loads(p.read_text()) if p.exists() else {'calls': []}
        d['calls'].append({k: v for k, v in rec.items() if k != 'line'}); d['state'] = dict(STATE)
        p.write_text(json.dumps(d, indent=1))
    except Exception:
        pass


def _space():
    d = time.time() - _last[0]
    if _last[0] and d < GAP: time.sleep(GAP - d)
    _last[0] = time.time()


def _gemini_models(env, key):
    if env in _models: return _models[env]
    out = []
    try:
        req = urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/models?pageSize=200', headers={'x-goog-api-key': key})
        ms = [m['name'].split('/')[-1] for m in json.load(urllib.request.urlopen(req, timeout=45)).get('models', [])
              if 'generateContent' in m.get('supportedGenerationMethods', [])]
        out = [m for m in ms if 'flash' in m and not any(x in m for x in ('image', 'tts', 'audio', 'live', 'embedding', 'thinking', 'omni'))]
        # 2026-12-21 4:30 AM CT: full models first, newest version first, the 'latest' alias after them, lite last. Why: ai-quota
        # detail run 50774014091 showed the full Gemini model was NOT out of quota after the reset: gemini-flash-latest answered
        # HTTP 503 "high demand" or timed out on all 3 keys, and the old order (latest alias first, top 3 only) fell straight to
        # gemini-flash-lite-latest, so the MindLore series test (run 50767749600) wrote on lite. gemini-2.5-flash and -pro now
        # answer 404 "no longer available to new users"; gemini-3-flash-preview answered OK on all 3 keys.
        def _ver(m): return [-int(x) for x in re.findall(r'\d+', m)[:2]] or [0]
        out.sort(key=lambda m: ('lite' in m, 'latest' in m, 'preview' in m or 'exp' in m, _ver(m)))
    except Exception as e:
        STATE[env] = 'error model list: %s' % str(e)[:60]
    out = [m for m in out if 'lite' not in m][:6] + [m for m in out if 'lite' in m][:1]   # six full models, then one lite as the last resort
    _models[env] = out or ['gemini-flash-latest', 'gemini-3-flash-preview', 'gemini-flash-lite-latest']
    return _models[env]


def _gemini(env, system, prompt, json_mode, temperature, max_tokens):
    key = os.environ.get(env, '').strip()
    # 2026-12-21 4:50 AM CT: Gemini 3 models think before answering and the thinking counts against maxOutputTokens. Doodles
    # series test 50775056804 (gemini-3-flash-preview) got 8 cut-off answers for part 2 that were not valid JSON ("'NoneType'
    # object has no attribute 'group'"), so the run scored 0 without one real draft. Room for thinking plus the answer;
    # unused tokens cost nothing on the free tier.
    cfg = {'temperature': temperature, 'maxOutputTokens': min(65536, max(max_tokens * 4, 16000))}
    if json_mode: cfg['responseMimeType'] = 'application/json'
    body = json.dumps({'contents': [{'role': 'user', 'parts': [{'text': (system + '\n\n' if system else '') + prompt}]}],
                       'generationConfig': cfg}).encode()
    hit429 = False
    ms_all = _gemini_models(env, key)
    for model in ms_all:
        if _dayout.get((env, model)): continue                  # this model's day is over on this key; the others may still answer
        if time.time() - _busy.get(model, 0) < 600 and 'lite' not in model: continue   # busy a moment ago on another key: do not wait on it again
        try:
            req = urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent' % model, body,
                                         {'Content-Type': 'application/json', 'x-goog-api-key': key})
            d = json.load(urllib.request.urlopen(req, timeout=90 if model in _ok else 50))   # a model not yet seen answering gets 50 s
            c0 = (d.get('candidates') or [{}])[0]
            t = ''.join(p.get('text', '') for p in ((c0.get('content') or {}).get('parts') or []) if not p.get('thought'))
            if c0.get('finishReason') == 'MAX_TOKENS': print('AI CUT OFF: %s %s stopped at the token limit' % (env, model), flush=True); continue
            if t.strip():
                _ok.add(model); ms = _models[env]   # 2026-12-21: the model that answered goes first for the rest of this run (ai-quota run 50775052839:
                if ms and ms[0] != model and model in ms: ms.remove(model); ms.insert(0, model)   # key 1 needed 91.6 s to get past busy models)
                return t, model
            continue                                            # empty answer (safety or thinking only): try the next model
        except urllib.error.HTTPError as e:
            if e.code == 429:
                try: body429 = e.read().decode('utf-8', 'replace')
                except Exception: body429 = ''
                if 'PerDay' in body429 or 'per day' in body429.lower():   # the day's quota for THIS model on this key is gone
                    _dayout[(env, model)] = True; print('AI DAY QUOTA: %s %s per-day limit reached' % (env, model), flush=True)
                else: _cool[env] = time.time() + 65                                   # a per-minute limit: back in about a minute
                continue
            if e.code in (500, 502, 503, 504):
                _busy[model] = time.time(); time.sleep(3); continue
            if e.code == 404: continue                          # 2026-12-21: retired model ("no longer available to new users"): try the next
            STATE[env] = 'error HTTP %s' % e.code; return None, None
        except Exception as e:
            if 'timed out' in str(e): _busy[model] = time.time(); continue                  # 2026-12-21: gemini-flash-latest timed out on keys 2 and 3 under load: next model
            STATE[env] = 'error %s' % str(e)[:60]; return None, None
    # 2026-12-21 9:00 AM CT: a per-day 429 on ONE model used to mark the whole key 'exhausted' for the run, so a key whose other
    # models were only busy (503) at that moment was never tried again. ShelfMade daily run 50817151780 logged "GEMINI:used up"
    # on all 3 keys from its first call. Now a key is 'exhausted' only when every one of its models has hit its per-day limit.
    if ms_all and all(_dayout.get((env, m)) for m in ms_all): STATE[env] = 'exhausted'
    elif _cool.get(env, 0) > time.time(): STATE[env] = 'cooling'
    else: STATE[env] = 'error no answer (busy or retired models)'
    return None, None


def _openai(env, system, prompt, json_mode, temperature, max_tokens):
    sys.path.insert(0, str(ROOT))
    import llm
    base, prefs = next(((b, p) for e, b, p in llm.PROVIDERS if e == env), (None, None))
    key = os.environ.get(env, '').strip() or llm.KEYLESS_KEYS.get(env, '')
    try:
        models = llm._models(env, base, prefs, key)
    except Exception as e:
        STATE[env] = 'error model list: %s' % str(e)[:60]; return None, None
    hit429 = False
    for model in models:
        msgs = ([{'role': 'system', 'content': system}] if system else []) + [{'role': 'user', 'content': prompt}]
        body = {'model': model, 'messages': msgs, 'temperature': temperature, 'max_tokens': max_tokens}
        if json_mode: body['response_format'] = {'type': 'json_object'}
        for attempt in (0, 1):
            try:
                t = llm._req(base + '/chat/completions', key, body)['choices'][0]['message']['content']
                if t and t.strip(): return t, model
                break
            except urllib.error.HTTPError as e:
                if e.code == 400 and json_mode and attempt == 0: body.pop('response_format', None); continue
                if e.code == 429:
                    try: b = e.read().decode('utf-8', 'replace').lower()
                    except Exception: b = ''
                    if 'per day' in b or 'daily' in b or 'tokens per day' in b or 'rpd' in b: hit429 = True
                    else: _cool[env] = time.time() + 65   # 2026-12-21: most 429s here are per-minute limits, not the day's quota
                break
            except Exception:
                break
    STATE[env] = 'exhausted' if hit429 else ('cooling' if _cool.get(env, 0) > time.time() else STATE.get(env, 'error no answer'))
    return None, None


def providers():
    """The chain for this run: (env name, caller), keys present only. AI_SKIP (comma list of env names) treats those as used up:
    for drills and for proving the fallback works."""
    sys.path.insert(0, str(ROOT))
    import llm
    skip = {s.strip() for s in os.environ.get('AI_SKIP', '').split(',') if s.strip()}
    for s in skip: STATE[s] = 'exhausted'
    out = [(e, _gemini) for e in GEMINI_KEYS if os.environ.get(e, '').strip()]
    out += [(e, _openai) for e, _, _ in llm.PROVIDERS if os.environ.get(e, '').strip() or e in llm.KEYLESS_KEYS]
    return out


def ask_text(system, prompt, label='ai', json_mode=False, temperature=0.8, max_tokens=4000):
    _space(); tried = []
    for env, f in providers():
        if STATE.get(env) == 'exhausted':
            tried.append(env.replace('_API_KEY', '') + ':used up'); continue
        if _cool.get(env, 0) > time.time():   # 2026-12-21: MindLore test 50775060660 marked EVERY provider "used up" for the rest
            tried.append(env.replace('_API_KEY', '') + ':per-minute limit'); continue   # of a 75-min run after per-minute 429s;
        if STATE.get(env) == 'cooling': STATE.pop(env, None)                            # ai-quota 23 min later found all of them answering
        t, model = f(env, system, prompt, json_mode, temperature, max_tokens)
        tried.append(env.replace('_API_KEY', '') + ':' + STATE.get(env, 'no answer'))
        if t:
            STATE[env] = 'ok'
            name = env.replace('_API_KEY', '').replace('KEYLESS_', '')
            fell = len(tried) > 1
            _log({'label': label, 'by': name, 'model': model, 'fell_back': fell, 't': time.strftime('%Y-%m-%dT%H:%MZ', time.gmtime()),
                  'line': ('AI FELL BACK: %s answered by %s %s after %s' % (label, name, model, ', '.join(tried[:-1]))) if fell
                          else 'AI ANSWERED BY %s %s (%s)' % (name, model, label)})
            return t
    _log({'label': label, 'by': None, 'fell_back': True, 't': time.strftime('%Y-%m-%dT%H:%MZ', time.gmtime()),
          'line': 'AI RAN ON LOCAL RULES ONLY: %s | %s' % (label, ', '.join(tried) or 'no key in this job')})
    raise AIUnanswered('%s: no free model answered (%s)' % (label, ', '.join(tried) or 'no key'))


def parse(t):
    t = re.sub(r'^```(?:json)?|```$', '', t.strip(), flags=re.M).strip()
    try: return json.loads(t)
    except ValueError:
        m = re.search(r'\{.*\}', t, re.S)
        if not m: raise ValueError('the answer was not JSON (%d characters, starts %r)' % (len(t), t[:60]))   # 2026-12-21: was a bare NoneType error
        return json.loads(m.group(0))


def ask_json(system, prompt, label='ai', **kw):
    return parse(ask_text(system, prompt, label=label, json_mode=True, **kw))


def status():
    out = {}
    for env, _ in providers(): out[env] = STATE.get(env, 'not tried')
    return out
