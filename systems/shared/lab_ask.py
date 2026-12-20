"""LAB ASK (2026-12-20, 4:00 PM CT): one way for every lab (title lab, opening lab) to ask a free model, that never degrades in silence.

Why: on 2026-12-20 both live ShelfMade builds (runs 50680838653, 50684110458) got HTTP 429 from every free model in llm.py,
so the title lab kept the writer's title and the opening lab ran on local rules only, and nothing but a buried log line said so.
(Superseded 2026-12-20 4:25 PM CT by systems/shared/ai.py, which this module now calls: one AI path.) How It Ticks had already solved this (systems/howitticks/stations/script/opening_lab.py): Gemini first (the service is asked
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


class LabUnanswered(Exception):
    pass


def _space():
    d = time.time() - _last[0]
    if _last[0] and d < GAP: time.sleep(GAP - d)
    _last[0] = time.time()


def _shared(system, prompt, temperature, max_tokens, label='lab'):
    """2026-12-20 4:25 PM CT: ONE AI path. Every lab call goes through systems/shared/ai.py (Gemini keys 1 to 3, then the free
    providers in llm.py, used-up ones skipped, one log line per call). This module keeps only spacing, the second try and the record."""
    root = Path(__file__).resolve().parents[2]
    if str(root) not in sys.path: sys.path.insert(0, str(root))
    from systems.shared import ai
    try:
        return ai.ask_json(system, prompt, label=label, temperature=temperature, max_tokens=max_tokens), 'shared ai'
    except Exception as e:
        STATS['errors'].append('shared ai: ' + str(e)[:120])
    return None, None


def _again(system, prompt, temperature, max_tokens, label='lab'):
    """One more try after WAIT_LAST seconds (a free quota often frees a slot within the minute)."""
    time.sleep(WAIT_LAST)
    return _shared(system, prompt, temperature, max_tokens, label)


def make(label, temperature=0.8, max_tokens=900, gemini=None, fallback=None):
    """Returns ask(system, prompt) for one lab. label names the lab in the log ('title lab', 'opening lab')."""
    def ask(system, prompt):
        STATS['calls'] += 1
        _space()
        for f in (gemini or (lambda s, p, te, mx: _shared(s, p, te, mx, label)), fallback or (lambda s, p, te, mx: _again(s, p, te, mx, label))):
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
