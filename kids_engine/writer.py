"""Geary Town episode writer and script checks (2026-12-15).

Rules (docs/KIDS-CHANNEL-PLAN.md section 7, kids_engine/bible.json "rules"):
  * one lesson, said at least 3 times; 2 to 3 questions to the viewer (beats with "ask": true get a 2 s pause);
  * short sentences (at most 8 words), simple words, kind behavior, nothing scary;
  * every episode is a NEW combination of problem, place, helpers and lesson. The uniqueness check compares a new
    script with the last 30 episodes and rejects repeats (YouTube's 2026 rule on repetitive, templated content).

Usage:
  python -m kids_engine.writer check kids_engine/episodes/ep001.json      # validate one script
  python -m kids_engine.writer new --type color --lesson red            # draft a new script with the free LLM (llm.py)
"""
import argparse, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BIBLE = json.loads((HERE / 'bible.json').read_text())
EPISODES = HERE / 'episodes'
NUM = {'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10}


def sentences(text):
    return [s.strip() for s in re.split(r'(?<=[.!?])\s+', text.strip()) if s.strip()]


def words(text):
    return re.findall(r"[A-Za-z']+", text.lower())


def check(ep, recent=None):
    """Return a list of problems (empty = the script passes)."""
    R = BIBLE['rules']; out = []
    beats = ep.get('beats') or []
    if not beats: return ['no beats']
    speakers = set(BIBLE['voices'])
    for b in beats:
        if b.get('speaker') not in speakers: out.append(f"{b.get('action')}: unknown speaker {b.get('speaker')}")
        for s in sentences(b.get('say', '')):
            n = len(words(s))
            if n > R['max_words_per_sentence']: out.append(f"{b['action']}: sentence has {n} words (max {R['max_words_per_sentence']}): {s}")
        low = b.get('say', '').lower()
        for w in R['banned']:
            if re.search(r'\b' + re.escape(w) + r'\b', low): out.append(f"{b['action']}: banned word '{w}'")
    actions = [b.get('action') for b in beats]
    if len(actions) != len(set(actions)): out.append('beat actions must be unique')
    lesson = (ep.get('lesson') or '').lower()
    said = sum(len(re.findall(r'\b' + re.escape(lesson) + r'\b', b.get('say', '').lower())) for b in beats) if lesson else 0
    if said < R['lesson_repeats']: out.append(f"lesson '{lesson}' said {said} times (need {R['lesson_repeats']})")
    asks = sum(1 for b in beats if b.get('ask'))
    lo, hi = R['questions']
    if not lo <= asks <= hi: out.append(f'{asks} questions to the viewer (need {lo} to {hi})')
    for b in beats:
        if b.get('ask') and not b.get('say', '').strip().endswith('?'): out.append(f"{b['action']}: ask beat must end with '?'")
    for k in ('id', 'title', 'badge', 'type', 'lesson', 'problem', 'place', 'helpers'):
        if not ep.get(k): out.append(f'missing {k}')
    for a, b in ep.get('shorts', []):
        if a not in actions or b not in actions or actions.index(a) > actions.index(b): out.append(f'bad short window {a}..{b}')
    out += unique_problems(ep, recent)
    return out


def combo(ep):
    return (ep.get('problem', '').lower(), ep.get('place', '').lower(), tuple(sorted(h.lower() for h in ep.get('helpers', []))),
            ep.get('lesson', '').lower())


def recent_episodes(exclude_id=None, n=30):
    eps = []
    for p in sorted(EPISODES.glob('ep*.json')):
        try: e = json.loads(p.read_text())
        except ValueError: continue
        if e.get('id') != exclude_id: eps.append(e)
    return eps[-n:]


def unique_problems(ep, recent=None):
    """A new episode may share at most 2 of the 4 parts (problem, place, helpers, lesson) with any of the last 30,
    never the same problem, and its lines may not overlap an older script by more than 35 percent."""
    recent = recent_episodes(ep.get('id')) if recent is None else recent
    out = []; mine = combo(ep); my_lines = {b.get('say', '').lower().strip() for b in ep.get('beats', [])}
    for old in recent:
        oc = combo(old); same = sum(1 for a, b in zip(mine, oc) if a == b)
        if mine[0] and mine[0] == oc[0]: out.append(f"same problem as {old.get('id')}: {mine[0]}")
        elif same > 2: out.append(f"too close to {old.get('id')}: {same} of 4 parts match")
        old_lines = {b.get('say', '').lower().strip() for b in old.get('beats', [])}
        if my_lines and len(my_lines & old_lines) / len(my_lines) > .35: out.append(f"lines repeat {old.get('id')} too much")
    return out


SYSTEM = ("You write gentle 3 to 4 minute episodes for Geary Town, a 3D kids show for ages 2 to 5. Characters: "
          + '; '.join(f'{k}: {v}' for k, v in BIBLE['characters'].items())
          + ". Rules: one lesson said at least 3 times; 2 or 3 questions to the viewer (ask beats end with '?', the next beat"
          " answers warmly); every sentence at most 8 words, present tense, simple words; kind, safe, nothing scary, no brands;"
          " a clear beginning, middle and end; finish with a happy dance and 'Bye bye! See you in Geary Town!'."
          " Return JSON: {id, slug, title, badge (3 or 4 words), type, lesson, problem, place, helpers, beats:[{action, speaker,"
          " say, hold, ask?, sfx?}], shorts:[[from_action,to_action],[...]]}. hold = seconds of action after the line (0 to 6)."
          " Use 34 to 42 beats. speakers: " + ', '.join(BIBLE['voices']) + '.')


def draft(kind, lesson, place=None, helpers=None, ep_id=None, tries=3):
    import llm  # the shared free writer (Groq, Cerebras, OpenRouter, Gemini) used by the other systems
    recent = recent_episodes(); used = [combo(e) for e in recent]
    prompt = (f"Episode type: {kind}. Lesson word: {lesson}. Place: {place or 'pick one of ' + ', '.join(BIBLE['places'])}. "
              f"Helpers: {', '.join(helpers or []) or 'pick 1 or 2'}. Do NOT reuse any of these (problem, place, helpers, lesson):"
              f" {json.dumps(used)}. id: {ep_id or 'ep%03d' % (len(recent) + 1)}.")
    last = None
    for _ in range(tries):
        ep = llm.json_call(SYSTEM, prompt + ('' if not last else f' Fix these problems: {last}'))
        last = check(ep, recent)
        if not last: return ep
    raise SystemExit('draft failed the checks: ' + '; '.join(last))


def main(argv=None):
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest='cmd', required=True)
    c = sub.add_parser('check'); c.add_argument('path')
    n = sub.add_parser('new'); n.add_argument('--type', required=True); n.add_argument('--lesson', required=True)
    n.add_argument('--place'); n.add_argument('--helpers', default=''); n.add_argument('--id')
    a = ap.parse_args(argv)
    if a.cmd == 'check':
        ep = json.loads(Path(a.path).read_text()); probs = check(ep)
        print('OK' if not probs else '\n'.join(probs)); return 0 if not probs else 1
    ep = draft(a.type, a.lesson, a.place, [h for h in a.helpers.split(',') if h], a.id)
    p = EPISODES / f"{ep['id']}.json"; p.write_text(json.dumps(ep, indent=1)); print('WROTE', p); return 0


if __name__ == '__main__':
    sys.exit(main())
