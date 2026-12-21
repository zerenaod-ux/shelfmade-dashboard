"""AI QUOTA PROBE (2026-12-20): asks every free provider in systems/shared/ai.py one tiny question and writes which ones answer.
Output docs/app/status/ai-quota.json: {"at": ..., "providers": {name: "ok <model>" | "exhausted" | "error ..." | "no key"}}.
STATUS-NOW shows it as one line, so a check-in sees at once which free quotas are used up today. Read only: changes nothing."""
import json, os, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'systems' / 'shared'))
import ai, llm

out = {}
names = list(ai.GEMINI_KEYS) + [e for e, _, _ in llm.PROVIDERS]
for env in names:
    has = bool(os.environ.get(env, '').strip()) or env in llm.KEYLESS_KEYS
    if not has: out[env] = 'no key'; continue
    f = ai._gemini if env in ai.GEMINI_KEYS else ai._openai
    ai.STATE.pop(env, None)
    t0 = time.time()
    try:
        t, model = f(env, '', 'Reply with the single word: ok', False, 0.0, 20)
    except Exception as e:
        t, model = None, None; ai.STATE[env] = 'error %s' % str(e)[:60]
    out[env] = ('ok %s (%.1f s)' % (model, time.time() - t0)) if t else ai.STATE.get(env, 'error no answer')
    print(env, '->', out[env], flush=True)
doc = {'at': time.strftime('%Y-%m-%dT%H:%MZ', time.gmtime()), 'providers': out}
p = ROOT / 'docs/app/status/ai-quota.json'; p.parent.mkdir(parents=True, exist_ok=True)
p.write_text(json.dumps(doc, indent=1) + '\n')
print('AI QUOTA', json.dumps(doc))

# 2026-12-21 4:00 AM CT: DETAIL mode (AI_QUOTA_DETAIL=1). The one-line probe hid WHY the full Gemini flash model was out
# after the 08:00 UTC reset (MindLore series test run 50767749600 ran on flash-lite only). For each Gemini key this asks each
# flash model once and prints Google's own 429 text: the quota id (per minute or per day), the limit and the model. Key values
# are never printed; keys are named 1, 2, 3. Also lists the free writing models Groq and OpenRouter offer right now.
if os.environ.get('AI_QUOTA_DETAIL') == '1':
    import urllib.request, urllib.error
    for env in ai.GEMINI_KEYS:
        key = os.environ.get(env, '').strip()
        if not key: print('DETAIL', env, 'no key'); continue
        try:
            req = urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/models?pageSize=200', headers={'x-goog-api-key': key})
            names = [m['name'].split('/')[-1] for m in json.load(urllib.request.urlopen(req, timeout=45)).get('models', [])
                     if 'generateContent' in m.get('supportedGenerationMethods', [])]
        except Exception as e:
            print('DETAIL', env, 'model list error', str(e)[:120]); continue
        flash = [m for m in names if 'flash' in m or 'pro' in m]
        print('DETAIL', env, 'models listed:', ', '.join(sorted(flash))[:900])
        for model in ['gemini-flash-latest', 'gemini-2.5-flash', 'gemini-3-flash-preview', 'gemini-2.5-pro', 'gemini-flash-lite-latest']:
            if model not in names: print('DETAIL', env, model, 'NOT LISTED for this key'); continue
            body = json.dumps({'contents': [{'role': 'user', 'parts': [{'text': 'Reply with the single word: ok'}]}],
                               'generationConfig': {'maxOutputTokens': 20}}).encode()
            try:
                r = urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent' % model, body,
                                           {'Content-Type': 'application/json', 'x-goog-api-key': key})
                json.load(urllib.request.urlopen(r, timeout=60)); print('DETAIL', env, model, 'OK')
            except urllib.error.HTTPError as e:
                txt = e.read().decode('utf-8', 'replace')
                try:
                    err = json.loads(txt)['error']; viol = []
                    for d in err.get('details', []):
                        for v in d.get('violations', []) or []:
                            viol.append('%s limit=%s %s' % (v.get('quotaId'), v.get('quotaValue'), (v.get('quotaDimensions') or {}).get('model', '')))
                        if d.get('retryDelay'): viol.append('retry in ' + d['retryDelay'])
                    print('DETAIL', env, model, 'HTTP', e.code, err.get('status'), '|', err.get('message', '')[:220].replace(key, '<key>'), '|', '; '.join(viol))
                except Exception:
                    print('DETAIL', env, model, 'HTTP', e.code, txt[:200].replace(key, '<key>'))
            except Exception as e:
                print('DETAIL', env, model, 'error', str(e)[:100])
            time.sleep(2)
    for env, base, prefs in llm.PROVIDERS[:3]:
        key = os.environ.get(env, '').strip()
        if not key: continue
        try:
            ms = [m['id'] for m in llm._req(base + '/models', key).get('data', [])]
            if 'openrouter' in base: ms = [m for m in ms if m.endswith(':free')]
            print('DETAIL', env, 'models:', ', '.join(sorted(ms))[:1200])
        except Exception as e:
            print('DETAIL', env, 'model list error', str(e)[:100])
