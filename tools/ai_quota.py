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
